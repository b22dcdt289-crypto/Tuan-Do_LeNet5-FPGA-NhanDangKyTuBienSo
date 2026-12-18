# Bộ hình và thuyết minh waveform

Mở `output/pdf/GIAI_THICH_WAVEFORM_LENET_FPGA.pdf` để đọc tài liệu 15 trang.
Mở `GIAI_THICH_WAVEFORM.html` để xem giải thích chi tiết trong trình duyệt, có liên kết đến từng khối.

`hinh_chu_thich/` chứa 12 bộ hình PNG/SVG/PDF: ảnh Vivado gốc có bốn dấu đánh số, và 11 hình timing chi tiết được dựng trực tiếp từ dữ liệu VCD. PNG có thể chèn vào Word/PowerPoint; SVG giữ phần chữ và đường nét dạng vector để chỉnh tiếp.

Các mốc đánh số màu cam trên từng hình tương ứng lời giải thích bên dưới. Khoảng bus tô đặc biểu thị các chuyển trạng thái quá nhanh ở mức phóng hiện tại, không phải một giá trị hằng. Thời gian và giá trị không bị thay đổi khi dựng hình.

Mô hình hiện tại: LeNet-K3 INT8, 8 nhánh MAC, Average Pooling. Max Pool là bài tham chiếu. Các mục transform chưa phải Winograd. Số liệu khớp RTL/Python không phải độ chính xác biển thật.

Các ví dụ số và SHA-256 của 11 waveform gốc đã kiểm tra trong `KIEM_TRA_CHU_THICH.json`. Tệp VCD nguồn ở thư mục `vcd` của bản làm việc, không cần thiết để mở bộ hình đã đóng gói.
