# Giải thích hình waveform chụp từ Vivado

Mỗi PNG ghép ảnh chụp waveform XSim thật với các hộp chú thích dạng diagram. Mũi tên xác định hàng tín hiệu; huy hiệu số trùng màu đánh dấu thời điểm tương ứng trên hàng đó. SVG là bản diagram có thể chỉnh sửa. Ảnh gốc nằm trong `../screenshots_raw_vivado/`.

Ảnh dùng các WDB hiện có trong lần chạy mới nhất; hai cấu hình chi tiết riêng cho scheduler và hậu xử lý mở rộng/thu hẹp thang thời gian để chứa đủ mốc.

## Phạm vi thuật ngữ

- AvgPool 2×2 là phép gộp đang được CNN dùng; Max Pool là bài tham chiếu riêng.
- `kernel_transform` đóng gói trọng số thành 8 lane × INT8, không phải Winograd Kernel Transform.
- `inputtransform` đổi U8→INT8 và nạp 49 chunk × 16 pixel, không phải Winograd Input Transform.
- `input_conv2_6_tile` quan sát sáu cửa sổ/kênh trực tiếp của Conv2, không phải sáu tile Winograd.

## Toàn bộ quá trình suy luận một ký tự (`cnn_full_simulation`)

![Toàn bộ quá trình suy luận một ký tự](cnn_full_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/cnn_full_simulation.jpg) · [SVG diagram](./cnn_full_simulation_annotated.svg)

1. **Bắt đầu tính toán** — `active_layer[2:0]`, tại **19.990 µs**. 49 chunk đã nạp xong
2. **Conv2 bắt đầu** — `active_layer[2:0]`, tại **486.430 µs**. Sau Conv1 và Pool1
3. **FC3 xuất logit** — `valid`, tại **1,030.510 µs**. Chỉ đọc điểm khi valid=1
4. **Kết quả hợp lệ** — `done`, tại **1,038.190 µs**. pred=4; 50.910 chu kỳ

## Nạp ảnh và chuyển pixel U8 sang INT8 (`inputtransform_simulation`)

![Nạp ảnh và chuyển pixel U8 sang INT8](inputtransform_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/inputtransform_simulation.jpg) · [SVG diagram](./inputtransform_simulation_annotated.svg)

> **Phạm vi:** Mục này đổi pixel U8 sang INT8 và nạp 49 chunk × 16 pixel; đây không phải Winograd Input Transform.

1. **Nhận một chunk** — `load_busy`, tại **0.310 µs**. 128 bit =16 pixel U8
2. **Đổi dạng pixel** — `loaded_int8[7:0]`, tại **0.330 µs**. Ví dụ 255 → 127
3. **Hoàn thành chunk 0** — `chunks[6:0]`, tại **0.630 µs**. chunks_loaded tăng lên 1
4. **Nạp chunk tiếp theo** — `load_busy`, tại **0.710 µs**. Chỉ số chunk tăng tuần tự

## Bố trí kernel cho tám nhánh MAC (`kernel_transform_simulation`)

![Bố trí kernel cho tám nhánh MAC](kernel_transform_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/kernel_transform_simulation.jpg) · [SVG diagram](./kernel_transform_simulation_annotated.svg)

> **Phạm vi:** Mục này đóng gói trọng số ROM thành 8 lane × INT8 trong một từ 64 bit; đây không phải Winograd Kernel Transform.

1. **Một từ ROM 64 bit** — `kernel_lanes[63:0]`, tại **486.490 µs**. 8 trọng số INT8 song song
2. **Tích lũy theo tap** — `consumed_tap[9:0]`, tại **486.670 µs**. 54 tap =6×3×3 cho Conv2
3. **Đổi nhóm đầu ra** — `output_group[4:0]`, tại **487.750 µs**. Nhóm 0 → nhóm 1
4. **Bắt đầu MAC nhóm mới** — `lane0_accum[31:0]`, tại **487.830 µs**. Bias riêng cho mỗi đầu ra

## Đầu ra Conv1 và ghi bản đồ đặc trưng (`output_simulation`)

![Đầu ra Conv1 và ghi bản đồ đặc trưng](output_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/output_simulation.jpg) · [SVG diagram](./output_simulation_annotated.svg)

1. **MAC của kernel 3×3** — `scheduler_state[4:0]`, tại **20.050 µs**. 9 tap cho mỗi đầu ra
2. **Bắt đầu SAVE** — `active_output[7:0]`, tại **20.230 µs**. Lần lượt chốt các lane
3. **Kênh 5 tại cùng tọa độ** — `feature_write_address[12:0]`, tại **20.330 µs**. Địa chỉ 5×676=3.380
4. **Sang pixel tiếp theo** — `ox[4:0]`, tại **20.410 µs**. ox tăng; nạp bias và MAC mới

## Average Pool 2×2 đang dùng trong CNN (`average_pool_current`)

![Average Pool 2×2 đang dùng trong CNN](average_pool_current_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/average_pool_current.jpg) · [SVG diagram](./average_pool_current_annotated.svg)

> **Phạm vi:** Average Pool 2×2 là phép gộp đang được nối trong CNN. Max Pool là mô-đun tham chiếu riêng.

1. **Đọc bốn phần tử** — `a_q[7:0]`, tại **303.930 µs**. Ví dụ mỗi phần tử bằng 120
2. **Tổng bốn phần tử** — `pool_sum[10:0]`, tại **304.070 µs**. 120+120+120+120=480
3. **Ghi giá trị trung bình** — `pool_idx[10:0]`, tại **304.090 µs**. (480+2) >>>2 =120
4. **Cửa sổ tiếp theo** — `pool_tap[1:0]`, tại **304.110 µs**. pool_idx tăng; pool_tap về 0

## Sáu cửa sổ đầu vào của Conv2 (`input_conv2_6_tile_simulation`)

![Sáu cửa sổ đầu vào của Conv2](input_conv2_6_tile_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/input_conv2_6_tile_simulation.jpg) · [SVG diagram](./input_conv2_6_tile_simulation_annotated.svg)

> **Phạm vi:** ‘6 tile’ ở đây là sáu cửa sổ/kênh đầu vào Conv2 được quét trực tiếp, không phải sáu tile Winograd.

1. **Conv2 nhận dữ liệu Pool1** — `input_sample[7:0]`, tại **486.490 µs**. Kích thước 13×13×6
2. **Chuyển kênh sau 9 tap** — `ic[3:0]`, tại **486.670 µs**. ic: 0→1, rồi đến 5
3. **Quét cửa sổ 3×3** — `kx[1:0]`, tại **487.030 µs**. kx chạy nhanh hơn ky
4. **Đủ 54 tích số** — `input_sample[7:0]`, tại **487.530 µs**. 6 kênh ×9 tap

## Hai nhóm đầu ra tạo 16 kênh Conv2 (`output_conv2_2group_simulation`)

![Hai nhóm đầu ra tạo 16 kênh Conv2](output_conv2_2group_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/output_conv2_2group_simulation.jpg) · [SVG diagram](./output_conv2_2group_simulation_annotated.svg)

1. **Nhóm 0 ghi kênh 0–7** — `active_output[7:0]`, tại **487.570 µs**. output_id=8×group+lane
2. **Chuyển sang nhóm 1** — `output_group[4:0]`, tại **487.750 µs**. Nạp bias/weight mới
3. **Nhóm 1 ghi kênh 8–15** — `active_output[7:0]`, tại **488.890 µs**. Tám nhánh MAC được dùng lại
4. **Ghi kênh 15** — `feature_write_address[12:0]`, tại **489.030 µs**. Địa chỉ =15×121+oy×11+ox

## FC2 FC3 và lựa chọn lớp bằng Argmax (`fc23_argmax_simulation`)

![FC2 FC3 và lựa chọn lớp bằng Argmax](fc23_argmax_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/fc23_argmax_simulation.jpg) · [SVG diagram](./fc23_argmax_simulation_annotated.svg)

1. **FC2: 120→84** — `active_layer[2:0]`, tại **1,001.470 µs**. Có Tanh và lượng tử hóa
2. **FC3: 84→30** — `valid`, tại **1,030.510 µs**. Xuất điểm INT32 chưa softmax
3. **Cập nhật cực đại** — `best_score[31:0]`, tại **1,032.350 µs**. Lớp 4 đạt logit 116.235
4. **Chốt kết quả Argmax** — `done`, tại **1,038.190 µs**. Đọc pred=4 tại done=1

## Hiệu chỉnh xác suất Top 3 và nhận từ chối (`post_processing_simulation`)

![Hiệu chỉnh xác suất Top 3 và nhận từ chối](post_processing_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/post_processing_simulation.jpg) · [SVG diagram](./post_processing_simulation_annotated.svg)

1. **Tạo trọng số exp** — `control_state[4:0]`, tại **3,934.150 µs**. Từ 30 logit của CNN
2. **Chuẩn hóa Q15** — `class_index[4:0]`, tại **3,935.350 µs**. Dùng bộ chia tuần tự
3. **Hiệu chỉnh và xếp Top 3** — `top1_probability[15:0]`, tại **3,955.870 µs**. Tra ma trận nhầm lẫn
4. **Chấp nhận ký tự 4** — `character_accepted`, tại **3,958.210 µs**. p1=32.151/32.768≈98,12%

## Lịch điều khiển đọc RAM MAC và ghi kết quả (`scheduler_simulation`)

![Lịch điều khiển đọc RAM MAC và ghi kết quả](scheduler_simulation_annotated.png)

[Ảnh Vivado gốc](../screenshots_raw_vivado/scheduler_simulation.jpg) · [SVG diagram](./scheduler_simulation_annotated.svg)

1. **INIT → BIAS → PRIME** — `scheduler_state[4:0]`, tại **19.990 µs**. Chuẩn bị dữ liệu đọc đồng bộ
2. **MAC tiêu thụ tap đã đọc** — `consumed_tap[9:0]`, tại **20.050 µs**. Phát tap kế tiếp song song
3. **SAVE duyệt tám lane** — `save_lane[2:0]`, tại **20.230 µs**. Conv1 chỉ ghi lane 0–5
4. **ADVANCE rồi INIT** — `ox[4:0]`, tại **20.410 µs**. Chuyển sang cửa sổ kế tiếp

