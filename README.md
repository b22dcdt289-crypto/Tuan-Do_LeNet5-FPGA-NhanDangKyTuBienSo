# Tối ưu bộ tăng tốc LeNet-5 trên FPGA

**Đồ án tốt nghiệp · PTIT · Nguyễn Minh Tuấn và Lê Bá Độ**

Nhận dạng ký tự biển số xe thời gian thực bằng lượng tử hóa và xử lý dòng.

[Kịch bản demo 3 phút](docs/kich_ban_demo_3_phut.md) · [Xem mô phỏng RTL](mo_phong_rtl_20261124/README.md) · [Xem thuyết minh waveform](mo_phong_rtl_20261124/minh_hoa_waveform/output/pdf/GIAI_THICH_WAVEFORM_LENET_FPGA.pdf) · [Tải dữ liệu VNLP](#dữ-liệu-vnlp)

## Kiến trúc

Khâu tiền xử lý định vị vùng biển, hiệu chỉnh phối cảnh, tách và sắp xếp ký tự. Lõi FPGA nhận ảnh xám từng ký tự, lượng tử hóa sang INT8, chạy LeNet-K3 với 8 nhánh MAC song song và xuất điểm cho 30 lớp. Khối hậu xử lý chọn Top-3, áp dụng ngưỡng nhận hoặc từ chối rồi trả kết quả qua UART.

```text
Ảnh đầu vào → Vùng biển → Tách ký tự 28×28 → LeNet-K3 INT8 → Top-3 → Ghép chuỗi biển
```

![Waveform XSim với các mốc nạp dữ liệu, bắt đầu Conv2, xuất logit FC3 và hoàn tất suy luận](mo_phong_rtl_20261124/minh_hoa_waveform/waveform_chu_thich_truc_tiep/cnn_full_simulation.png)

*Waveform Vivado XSim. Lõi CNN hoàn tất sau 50.910 chu kỳ kể từ lúc bắt đầu tính toán.*

## Kết quả kiểm chứng

| Hạng mục | Kết quả | Điều kiện |
| :--- | ---: | :--- |
| Bộ mô phỏng RTL | **11/11 bài đạt** | Vivado XSim 2019.1 |
| Đối chiếu CNN | **27/27 vector**, 810 logit khớp | So sánh số học RTL với tham chiếu NumPy |
| Độ trễ lõi CNN | **1,0182 ms/ký tự** | 50.910 chu kỳ ở 50 MHz, tính từ lúc lõi bắt đầu đến khi có kết quả |
| Đối chiếu UART | **17 phản hồi được kiểm tra** | 16 ký tự hợp lệ và một gói CRC sai |
| Demo trên kit DE10-Lite | **48/50 ký tự**, **5/6 biển** | Demo tham chiếu 32×32 đời trước với crop ký tự nhúng sẵn |

[Bảng cấu hình và chu kỳ từng tầng](mo_phong_rtl_20261124/README.md) · [Kết quả XSim gốc](mo_phong_rtl_20261124/results/suite_results.json) · [Biên bản đo trên DE10-Lite](hardware/de10_lite_ocr/BANG_KET_QUA_TRUC_TIEP.md)

## Đánh đổi khi tỉa kênh Conv2

Thí nghiệm phần mềm trên tập validation `train(1)` so sánh mô hình teacher đầy đủ với student được tỉa số kênh đầu ra Conv2 từ 16 xuống 8.

| Chỉ số | Teacher đầy đủ | Student tỉa Conv2 | Thay đổi |
| :--- | ---: | ---: | ---: |
| Phép nhân–cộng (MAC) mỗi ký tự | 418.200 | 274.200 | **−34,43%** |
| Tham số | 63.406 | 38.198 | **−39,76%** |
| Ký tự đúng | 92,56% | 92,35% | −0,21 điểm % |
| Khớp nguyên biển | 84,87% | 84,23% | −0,64 điểm % |

Số MAC mô tả khối lượng tính toán của hai mô hình phần mềm. Độ trễ XSim ở trên đến từ thiết kế LeNet-K3 INT8 28×28 với 16 kênh Conv2. [Báo cáo thí nghiệm tỉa kênh](artifacts/channel30_cost_hard_conv2_distill_report.md)

## Độ chính xác khi tự tách ký tự

| Tập kiểm thử | Kết quả trên crop tham chiếu | Khớp nguyên biển khi tự tách ký tự |
| :--- | :--- | :--- |
| 500 vùng biển một hàng, thí nghiệm tăng cường phối cảnh | 98,59% ký tự đúng khi phân đoạn thành công | **94,20%** (471/500) |
| Vùng biển hai hàng, sau fine-tune | 96,48% ký tự đúng trên 759 biển có crop tham chiếu | **29,00%** (603/2.079) |
| 500 vùng biển một hàng, bài kiểm tra riêng của cấu hình OHEM | Độ phủ crop tham chiếu 0%. Không đủ mẫu để tính chính xác ký tự. | **0/500**. Bộ tách không trả đúng số ký tự cần thiết trên tập này. |

Các bài kiểm thử dùng vùng biển đã xác định. Tỷ lệ khớp nguyên biển tính cả trường hợp bỏ qua. Kết quả trên biển hai hàng và tập OHEM cho thấy phân đoạn ký tự là điểm cần cải thiện trước khi đánh giá trên ảnh camera đầy đủ. [Báo cáo một hàng](artifacts/mixed_frontal_1000_perspective_bestformat_v2_report.md) · [Báo cáo hai hàng](artifacts/bao_cao_lenet5_dense_bien_hai_hang.md) · [Báo cáo OHEM](artifacts/frontal1000_so_sanh_pruning_khong_pruning.md)

## Mở mô phỏng

Trên Windows với Vivado 2019.1, chạy lệnh sau để mở waveform của toàn bộ lõi CNN. Nếu Vivado chưa có trong `PATH`, đặt `VIVADO_BIN` trỏ đến thư mục `bin` của bản cài.

```powershell
cd mo_phong_rtl_20261124
.\MO_WAVEFORM.ps1 -Topic cnn_full_simulation
```

[Danh mục 11 waveform, cấu hình hiển thị và cách chạy lại bộ test](mo_phong_rtl_20261124/README.md)

## Dữ liệu VNLP

VNLP gồm **37.297 ảnh** với 19.086 ảnh biển một hàng và 18.211 ảnh biển hai hàng. Tên ảnh chứa chuỗi biển và tọa độ vùng biển. Bộ dữ liệu dùng cho nghiên cứu phi thương mại. [Nguồn VNLP và hướng dẫn trích dẫn](https://github.com/fict-labs/VNLP)

Tải `VNLP.zip.part01`, `VNLP.zip.part02` và `SHA256SUMS.txt` từ cùng một release. Hai phần ghép lại thành tệp ZIP gốc **3.708.401.334 byte**. [GitHub Release VNLP](https://github.com/b22dcdt289-crypto/Tuan-Do_LeNet5-FPGA-NhanDangKyTuBienSo/releases/tag/vnlp-dataset)

Từ thư mục tải xuống, chạy trên PowerShell với Python 3 để tạo `VNLP.zip` và kiểm tra SHA-256.

```powershell
@'
from pathlib import Path
from shutil import copyfileobj

with Path("VNLP.zip").open("xb") as archive:
    for name in ("VNLP.zip.part01", "VNLP.zip.part02"):
        with Path(name).open("rb") as part:
            copyfileobj(part, archive, length=16 * 1024 * 1024)
'@ | python -

$expected = ((Get-Content .\SHA256SUMS.txt -TotalCount 1) -split '\s+')[0]
(Get-FileHash .\VNLP.zip -Algorithm SHA256).Hash -ieq $expected
```

Kết quả `True` xác nhận tệp đã ghép khớp bản gốc.

## Mã nguồn và hồ sơ

| Nội dung | Vị trí |
| :--- | :--- |
| RTL, testbench, ROM, vector kiểm thử, waveform và log XSim | [`mo_phong_rtl_20261124/`](mo_phong_rtl_20261124/) |
| Các thiết kế và demo DE10-Lite | [`hardware/`](hardware/) |
| Checkpoint và báo cáo thí nghiệm | [`artifacts/`](artifacts/) |
| Lịch sử kết quả và lệnh tái lập các bài huấn luyện | [`docs/lich_su_thuc_nghiem.md`](docs/lich_su_thuc_nghiem.md) |
