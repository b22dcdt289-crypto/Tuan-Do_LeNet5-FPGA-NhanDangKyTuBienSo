# Kịch bản demo bảo vệ đồ án — 3 phút

**Nguyễn Minh Tuấn và Lê Bá Độ · PTIT**

## Chuẩn bị trước khi trình bày

- Mở [README chính](../README.md) trên nhánh `main`.
- Mở sẵn hai waveform trong Vivado XSim 2019.1. Có thể sử dụng [ảnh CNN có chú thích](../mo_phong_rtl_20261124/minh_hoa_waveform/waveform_chu_thich_truc_tiep/cnn_full_simulation.png) và [ảnh FC2, FC3, Argmax](../mo_phong_rtl_20261124/minh_hoa_waveform/waveform_chu_thich_truc_tiep/fc23_argmax_simulation.png) trên GitHub.
- Nếu dùng Vivado trên Windows, từ thư mục `mo_phong_rtl_20261124` chạy lần lượt:

```powershell
.\MO_WAVEFORM.ps1 -Topic cnn_full_simulation
.\MO_WAVEFORM.ps1 -Topic fc23_argmax_simulation
```

## Tiến trình demo

| Thời gian | Màn hình | Tín hiệu và số liệu cần chỉ |
| :--- | :--- | :--- |
| 0:00–0:30 | GitHub → Kiến trúc | 28×28, INT8, 8 nhánh MAC, 30 lớp |
| 0:30–1:30 | `cnn_full_simulation` | `chunks`, `active_layer`, `done`, 50.910 chu kỳ, 50 MHz |
| 1:30–2:05 | `fc23_argmax_simulation` | `valid`, `logit_idx`, `pred`, `done` |
| 2:05–2:45 | GitHub → kết quả tỉa Conv2 và tự tách ký tự | MAC giảm 34,43%, đánh giá OCR và khớp nguyên biển |
| 2:45–3:00 | GitHub → Dữ liệu VNLP | 37.297 ảnh, GitHub Release |

### 0:00–0:30 · Giới thiệu kiến trúc

Mở mục [Kiến trúc](../README.md#kiến-trúc) và chỉ luồng xử lý.

> Kính thưa hội đồng, đồ án của nhóm em tối ưu bộ tăng tốc LeNet-5 trên FPGA cho bài toán nhận dạng ký tự biển số. Sau khi tách ký tự, hệ thống đưa từng ảnh xám 28×28 vào lõi LeNet-K3. Lõi sử dụng số nguyên INT8 và 8 nhánh nhân–cộng song song để tính điểm cho 30 lớp ký tự.

### 0:30–1:30 · Waveform toàn bộ CNN

Chiếu [waveform CNN](../mo_phong_rtl_20261124/minh_hoa_waveform/waveform_chu_thich_truc_tiep/cnn_full_simulation.png). Chỉ mốc nạp xong dữ liệu, thời điểm bắt đầu Conv2 và xung `done`.

> Ảnh 28×28 có 784 pixel, được nạp thành 49 khối, mỗi khối 16 pixel. Sau khi nạp xong, lõi thực hiện các tầng tích chập, pooling và kết nối đầy đủ. Tín hiệu done đánh dấu lúc kết quả đã sẵn sàng. Lõi CNN mất 50.910 chu kỳ. Với clock 50 MHz, mỗi chu kỳ dài 20 nano giây, tương ứng 1,0182 mili giây cho một ký tự. Đây là độ trễ lõi CNN trong mô phỏng. Khâu chụp ảnh, tách ký tự và truyền UART nằm ngoài khoảng đo này.

### 1:30–2:05 · FC3 và Argmax

Chuyển sang [waveform FC2, FC3 và Argmax](../mo_phong_rtl_20261124/minh_hoa_waveform/waveform_chu_thich_truc_tiep/fc23_argmax_simulation.png). Chỉ lần lượt `valid`, `logit_idx`, `pred` và `done`.

> Khi valid lên 1, đầu ra mang một điểm lớp và logit_idx cho biết điểm đó thuộc lớp nào. Sau khi xử lý 30 điểm, Argmax chọn lớp có điểm cao nhất. Ở mẫu đang chiếu, pred trả về mã lớp 4. Bộ mô phỏng đạt 11 trên 11 bài kiểm tra. Riêng bài CNN, cả 810 điểm lớp của 27 vector đều khớp với tham chiếu NumPy.

### 2:05–2:45 · Đánh đổi khi tỉa kênh

Quay lại [bảng đánh đổi](../README.md#đánh-đổi-khi-tỉa-kênh-conv2) và [bảng kết quả tự tách ký tự](../README.md#độ-chính-xác-khi-tự-tách-ký-tự).

> Trong thí nghiệm phần mềm, khi giảm Conv2 từ 16 xuống 8 kênh, số phép nhân–cộng mỗi ký tự giảm từ 418.200 xuống 274.200, tức giảm 34,43%. Độ chính xác ký tự trên tập validation giảm 0,21 điểm phần trăm. Với bài kiểm thử biển hai hàng, mô hình đạt 96,48% trên crop ký tự tham chiếu. Khi pipeline phải tự tách ký tự, tỷ lệ khớp nguyên biển còn 29,00%. Kết quả này cho thấy phân đoạn ký tự là khâu cần cải thiện.

### 2:45–3:00 · Dữ liệu và kết thúc

Cuộn đến [Dữ liệu VNLP](../README.md#dữ-liệu-vnlp) và chỉ [GitHub Release](https://github.com/b22dcdt289-crypto/Tuan-Do_LeNet5-FPGA-NhanDangKyTuBienSo/releases/tag/vnlp-dataset).

> Mã RTL, testbench và waveform có trên GitHub. Bộ dữ liệu VNLP có 37.297 ảnh, kèm hướng dẫn tải, ghép và kiểm tra tệp. Em xin kết thúc phần demo và sẵn sàng trả lời câu hỏi của hội đồng.

## Số liệu để trả lời câu hỏi

- 50.910 chu kỳ chia cho 50 MHz bằng 1,0182 ms mỗi ký tự, theo mô phỏng lõi LeNet-K3.
- 27 vector × 30 lớp = 810 logit được đối chiếu với NumPy. Phép đối chiếu xác nhận tính tương đương số học của RTL với tham chiếu.
- Mô hình student tỉa Conv2 giảm 34,43% MAC và 39,76% số tham số trong thí nghiệm phần mềm. Waveform đang trình bày dùng kiến trúc LeNet-K3 INT8 với 16 kênh Conv2.
- Độ chính xác crop ký tự và tỷ lệ khớp toàn bộ chuỗi biển đo hai giai đoạn khác nhau của hệ thống.

[Chứng cứ và cấu hình mô phỏng](../mo_phong_rtl_20261124/README.md) · [Log kết quả XSim](../mo_phong_rtl_20261124/results/suite_results.json)
