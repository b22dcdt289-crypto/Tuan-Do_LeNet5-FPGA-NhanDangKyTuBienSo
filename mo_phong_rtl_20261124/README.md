# Mô phỏng RTL LeNet-K3 trên Vivado XSim

Snapshot ngày 24/11/2026 từ dự án DE10-Lite dùng lõi LeNet-K3 INT8 với 8 nhánh MAC. Mã RTL và ROM đi kèm giá trị SHA-256 trong [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json).

## Kết quả kiểm tra

- 11/11 waveform được tạo từ mô phỏng thực chạy trên Vivado XSim 2019.1.
- CNN: 27/27 vector qua kiểm tra; 206.280 giá trị Conv/Pool/FC, 21.168 pixel sau chuyển U8→INT8, 810 logit INT32 và 27 digest đều khớp tham chiếu NumPy.
- Kiểm tra bố trí ROM: 7.773 từ trọng số 64-bit và 33 từ bias 256-bit khớp bố trí độc lập từ ROM gốc.
- UART: 16 ký tự hợp lệ từ hai chuỗi đầu vào, một gói CRC sai, tổng 17 phản hồi. Kiểm tra CRC phản hồi, thứ tự vị trí, digest, 480 xác suất chuẩn hóa Q15, ba lớp Top-3 và xác suất tương ứng, metadata hiệu chỉnh, quyết định từng ký tự và quyết định cả chuỗi.
- Max Pool tham chiếu: 256 bộ dữ liệu signed INT8, gồm cực trị -128/127 và trường hợp bằng nhau, kiểm tra cả valid.

Đây là kiểm tra tương đương số học giữa RTL và mô hình tham chiếu, không phải phép đo độ chính xác đọc biển thực tế. Không dùng nhãn đúng làm đầu vào DUT. Kết quả RTL ở mức chức năng, chưa phải mô phỏng sau định tuyến có SDF.

## Các waveform

| Đề mục | Nội dung đúng với RTL | Kết quả |
|---|---|---|
| max_pool | separate signed Max Pool reference; not integrated | PASS |
| output_simulation | Conv1 output / Tanh / feature map write | PASS |
| kernel_transform_simulation | offline 8-lane ROM packing; no Winograd transform | PASS |
| inputtransform_simulation | U8-to-INT8 and 49 chunks x 16 pixels | PASS |
| post_processing_simulation | complete UART / calibration / Top3 / accept / reject / bad CRC | PASS |
| input_conv2_6_tile_simulation | six input channel windows of 3x3; direct convolution | PASS |
| output_conv2_2group_simulation | two groups x eight output channels = sixteen Conv2 channels | PASS |
| fc23_argmax_simulation | FC2 120-to-84 / FC3 84-to-30 / signed argmax | PASS |
| cnn_full_simulation | 27 vectors / every intermediate tensor / 810 logits | PASS |
| scheduler_simulation | actual load / convolution / pooling / FC FSM; repeated inference | PASS |
| average_pool_current | deployed signed average pooling with (sum+2) >>> 2 | PASS |

Mỗi đề mục có tệp `.wdb`, cấu hình `.wcfg`, Tcl chạy lại và log riêng. Tất cả nằm trong `waveforms/`, `waveconfigs/`, `scripts/`, `logs/`.

## Kiến trúc thực đang được mô phỏng

28×28×1 U8 → INT8 → Conv1 3×3, 6 kênh, 26×26 → Tanh LUT → Average Pool 2×2, 13×13×6 → Conv2 3×3, 16 kênh, 11×11 → Tanh LUT → Average Pool 2×2, 5×5×16 → FC1 400→120 → Tanh LUT → FC2 120→84 → Tanh LUT → FC3 84→30 → Argmax → hiệu chỉnh Q15 theo ma trận nhầm lẫn → Top-3 → nhận/từ chối → gói UART có CRC16.

`max_pool` là mô-đun tham chiếu bổ sung, **chưa nối vào CNN hiện tại**. Waveform `average_pool_current` là bộ gộp đang triển khai, dùng `(sum + 2) >>> 2` cho số có dấu.

`kernel_transform_simulation` quan sát bố trí lại trọng số thành 8 lane và các địa chỉ đọc ROM. `inputtransform_simulation` quan sát biến đổi U8→INT8 và nạp 49 khối ×16 pixel. **RTL này chưa có Winograd Input Transform, Kernel Transform hay Output Transform.** Sáu tile trong đề mục Conv2 ở đây là sáu cửa sổ 3×3 của sáu kênh đầu vào; hai nhóm đầu ra là 2×8=16 kênh.

## Thời gian tính toán từ RTL, clock 50 MHz

| Giai đoạn | Chu kỳ | Thời gian |
|---|---:|---:|
| Conv1 và Tanh | 14.196 | 283,92 µs |
| Pool1 | 9.126 | 182,52 µs |
| Conv2 và Tanh | 15.972 | 319,44 µs |
| Pool2 | 3.600 | 72,00 µs |
| FC1 và Tanh | 6.180 | 123,60 µs |
| FC2 và Tanh | 1.452 | 29,04 µs |
| FC3 và Argmax | 384 | 7,68 µs |
| Tổng lõi CNN | 50.910 | 1.018,20 µs/ký tự |

Bộ đếm trong phản hồi UART gồm thêm các chu kỳ điều khiển khởi động, trả 50.914 chu kỳ trong bài kiểm tra này. Các thời gian trên chưa cộng chụp ảnh, đọc SD, JPEG, tiền xử lý, truyền nhận và hậu xử lý. `results/*phase_events.csv` chứa mốc từng tầng, `results/cnn_full_simulation_core_samples.csv` chứa từng mẫu.

## Mở và chạy lại trên Windows

Cài Vivado 2019.1. Nếu `vivado.bat` chưa có trong `PATH`, đặt `VIVADO_BIN` trỏ đến thư mục `bin` của bản cài. Chạy từ thư mục mô phỏng.

```powershell
.\MO_WAVEFORM.ps1 -Topic cnn_full_simulation
```

Dùng `-Topic all` để mở 11 waveform, hoặc thay bằng tên mục như `fc23_argmax_simulation`. XSim mở tệp `.wdb` và cấu hình `.wcfg` đã ghi sẵn. Có thể xem hình chú thích trên GitHub khi chưa cài Vivado. [Bộ hình và thuyết minh](minh_hoa_waveform/HUONG_DAN_SU_DUNG.md)

Dùng Python 3 để biên dịch và kiểm tra lại từ RTL, ROM, testbench và vector có sẵn.

```powershell
python run_suite.py
python finalize_suite.py
```

`run_suite.py` lưu waveform và log vào thư mục tương ứng. `finalize_suite.py` kiểm tra SHA-256 của snapshot, xác nhận 27 mẫu tham chiếu và lưu cấu hình mở waveform. `prepare_suite.py` và `build_testbench.py` ghi lại cách tạo snapshot từ dữ liệu nguồn của nhóm. Hai bước này cần cây nguồn gốc trên máy phát triển.

[Log XSim](logs/) · [Kết quả kiểm chứng](results/suite_results.json) · [Chu kỳ theo tầng](results/cnn_full_simulation_phase_events.csv) · [SHA-256 của RTL và ROM](SOURCE_MANIFEST.json)
