# Waveform Vivado với chú thích trực tiếp

Mũi tên và khung màu đặt trên ảnh chụp Vivado. Các chú thích mô tả những mốc của bài mô phỏng tương ứng.

## Toàn bộ quá trình suy luận một ký tự

![Toàn bộ quá trình suy luận một ký tự](cnn_full_simulation.png)

1. **Bắt đầu tính toán** — `active_layer[2:0]` tại 19.990 µs. 49 chunk đã nạp xong.
2. **Conv2 bắt đầu** — `active_layer[2:0]` tại 486.430 µs. Sau Conv1 và Pool1.
3. **FC3 phát logit đầu tiên** — `valid` tại 1,032.250 µs. Đọc logit khi valid = 1.
4. **Kết quả hợp lệ** — `done` tại 1,038.190 µs. pred=4; 50.910 chu kỳ.

Ảnh 28×28 gồm 784 pixel được nạp thành 49 khối, mỗi khối 16 pixel. active_layer=0, 1, 2, 3, 4 tương ứng Conv1, Conv2, FC1, FC2, FC3. Hai tầng Pool chạy trong state=P_READ/P_ACC/P_WRITE và giữ nguyên chỉ số layer của tầng Conv trước đó.

Mốc bắt đầu tính toán là 19.99 µs; xung done xuất hiện tại 1038.19 µs. Độ trễ lõi là 1018.20 µs, bằng 50.910 chu kỳ ×20 ns. pred=4 chỉ được kết luận khi done=1.

**Đối chiếu:** Bài kiểm thử đầy đủ: 27 mẫu, 206.280 giá trị Conv/Pool/FC và 810 logit khớp tham chiếu. Hình chỉ phóng một mẫu.

## Nạp ảnh và chuyển pixel U8 sang INT8

![Nạp ảnh và chuyển pixel U8 sang INT8](inputtransform_simulation.png)

> Mục này đổi pixel U8 sang INT8 và nạp 49 chunk × 16 pixel; đây không phải Winograd Input Transform.

1. **Nhận một chunk** — `load_busy` tại 0.310 µs. 128 bit =16 pixel U8.
2. **Đổi dạng pixel** — `loaded_int8[7:0]` tại 0.330 µs. Ví dụ 255 → 127.
3. **Hoàn thành chunk 0** — `chunks[6:0]` tại 0.630 µs. chunks_loaded tăng lên 1.
4. **Nạp chunk tiếp theo** — `load_busy` tại 0.710 µs. Chỉ số chunk tăng tuần tự.

Đường host đưa 128 bit dữ liệu và metadata vào bộ đồng bộ. Khi nhận đúng chunk_index kế tiếp, LOAD ghi lần lượt 16 pixel. Địa chỉ ảnh là chunk_index×16+write_pos; không có nhãn ký tự trong gói đầu vào.

Phép chuyển của RTL: pixel<128 thì trừ 127, còn lại trừ 128. Vì vậy 0→−127, 127→0, 128→0, 255→127. Đây là quy tắc đã dùng để lượng tử hóa mô hình, cần giữ đúng khi đối chiếu Python.

**Đối chiếu:** 27×784=21.168 pixel INT8 và 27 digest đã được đối chiếu. Đây là đổi dạng dữ liệu và nạp bộ đệm, chưa phải Winograd Input Transform.

## Bố trí kernel cho tám nhánh MAC

![Bố trí kernel cho tám nhánh MAC](kernel_transform_simulation.png)

> Mục này đóng gói trọng số ROM thành 8 lane × INT8 trong một từ 64 bit; đây không phải Winograd Kernel Transform.

1. **Một từ ROM 64 bit** — `kernel_lanes[63:0]` tại 486.490 µs. 8 trọng số INT8 song song.
2. **Tích lũy theo tap** — `consumed_tap[9:0]` tại 486.670 µs. 54 tap =6×3×3 cho Conv2.
3. **Đổi nhóm đầu ra** — `output_group[4:0]` tại 487.750 µs. Nhóm 0 → nhóm 1.
4. **Bắt đầu MAC nhóm mới** — `lane0_accum[31:0]` tại 487.830 µs. Bias riêng cho mỗi đầu ra.

Trọng số được bố trí lại ngoại tuyến từ dạng output-major thành từ 64 bit. Mỗi byte ứng với một kênh đầu ra; tám nhánh dùng cùng một pixel đầu vào trong một chu kỳ MAC.

issued_tap phát địa chỉ đọc ROM, consumed_tap theo dõi mẫu thực sự được tích lũy sau độ trễ đọc. Với Conv2, một đầu ra cần 54 tích số. Sau một nhóm tám đầu ra, output_group đổi và ROM cung cấp bộ trọng số của nhóm tiếp theo.

**Đối chiếu:** 7.773 từ trọng số và 33 từ bias được kiểm tra với cách đóng gói độc lập. kernel_map_ok=1 biểu thị phép kiểm tra đó đã qua.

## Đầu ra Conv1 và ghi bản đồ đặc trưng

![Đầu ra Conv1 và ghi bản đồ đặc trưng](output_simulation.png)

1. **MAC của kernel 3×3** — `scheduler_state[4:0]` tại 20.050 µs. 9 tap cho mỗi đầu ra.
2. **Bắt đầu SAVE** — `active_output[7:0]` tại 20.230 µs. Lần lượt chốt các lane.
3. **Kênh 5 tại cùng tọa độ** — `feature_write_address[12:0]` tại 20.330 µs. Địa chỉ 5×676=3.380.
4. **Sang pixel tiếp theo** — `ox[4:0]` tại 20.410 µs. ox tăng; nạp bias và MAC mới.

Conv1 nhận ảnh 28×28, kernel 3×3 không padding nên tạo 26×26×6=4.056 giá trị. Khi state=SAVE và output_id<6, bộ tích lũy được dịch theo shifts[0], giới hạn chỉ số rồi qua Tanh LUT để ghi INT8.

Các bản đồ được lưu theo kênh: output_addr=output_id×676+oy×26+ox. SAVE duyệt tám lane, nhưng Conv1 chỉ ghi sáu lane hợp lệ; lane 6 và 7 không tạo kênh bổ sung.

**Đối chiếu:** Toàn bộ 4.056 giá trị Conv1 của mỗi mẫu được so sánh với tham chiếu. Chỉ đọc activated_value như dữ liệu ghi khi state=SAVE và output_id<6.

## Average Pool 2×2 đang dùng trong CNN

![Average Pool 2×2 đang dùng trong CNN](average_pool_current.png)

> Average Pool 2×2 là phép gộp đang được nối trong CNN. Max Pool là mô-đun tham chiếu riêng.

1. **Đọc bốn phần tử** — `a_q[7:0]` tại 303.930 µs. Ví dụ mỗi phần tử bằng 120.
2. **Tổng bốn phần tử** — `pool_sum[10:0]` tại 304.070 µs. 120+120+120+120=480.
3. **Ghi giá trị trung bình** — `pool_idx[10:0]` tại 304.090 µs. (480+2) >>>2 =120.
4. **Cửa sổ tiếp theo** — `pool_tap[1:0]` tại 304.110 µs. pool_idx tăng; pool_tap về 0.

Bộ gộp đọc bốn vị trí theo pool_tap=0,1,2,3. Hai trạng thái P_READ và P_ACC xử lý độ trễ RAM đồng bộ. Trong cửa sổ đầu tiên, cả bốn giá trị bằng 120 nên pool_sum=480 và pool_result=120.

Công thức RTL là (pool_sum+2)>>>2, dùng dịch phải số học. Với tổng âm, quy tắc làm tròn này phải được tái hiện đúng trong phần mềm. Pool1 giảm 26×26×6 xuống 13×13×6; Pool2 lấy 5×5×16 từ 11×11×16, bỏ hàng/cột lẻ cuối.

**Đối chiếu:** Mỗi mẫu kiểm tra 1.014 giá trị Pool1 và 400 giá trị Pool2. Average Pool và Max Pool cho phép toán khác nhau.

## Sáu cửa sổ đầu vào của Conv2

![Sáu cửa sổ đầu vào của Conv2](input_conv2_6_tile_simulation.png)

> ‘6 tile’ ở đây là sáu cửa sổ/kênh đầu vào Conv2 được quét trực tiếp, không phải sáu tile Winograd.

1. **Conv2 nhận dữ liệu Pool1** — `input_sample[7:0]` tại 486.490 µs. Kích thước 13×13×6.
2. **Chuyển kênh sau 9 tap** — `ic[3:0]` tại 486.670 µs. ic: 0→1, rồi đến 5.
3. **Quét cửa sổ 3×3** — `kx[1:0]` tại 487.030 µs. kx chạy nhanh hơn ky.
4. **Phát tap cuối** — `issued_tap[9:0]` tại 487.530 µs. Tap 53 trong tổng 54 tap.

Mỗi đầu ra Conv2 lấy sáu cửa sổ 3×3 từ sáu kênh Pool1. ic chọn kênh, kx/ky chọn vị trí trong cửa sổ. Địa chỉ đọc là ic×169+(oy+ky)×13+ox+kx. Một mẫu đi qua RAM đồng bộ trước khi trở thành operand.

Mỗi hàng window_ch chứa 9 byte INT8 dưới dạng 18 chữ số hex. Byte thấp nhất là vị trí tap 0; cửa sổ chỉ có ý nghĩa tại tọa độ Conv2 hợp lệ. Sáu cửa sổ không có nghĩa là sáu ảnh hay sáu ký tự.

**Đối chiếu:** Đầu ra Conv2 của cả 27 mẫu khớp tham chiếu, qua đó kiểm tra cả cách chọn sáu kênh và quét kernel.

## Hai nhóm đầu ra tạo 16 kênh Conv2

![Hai nhóm đầu ra tạo 16 kênh Conv2](output_conv2_2group_simulation.png)

1. **Nhóm 0 ghi kênh 0–7** — `active_output[7:0]` tại 487.570 µs. output_id=8×group+lane.
2. **Chuyển sang nhóm 1** — `output_group[4:0]` tại 487.750 µs. Nạp bias/weight mới.
3. **Nhóm 1 ghi kênh 8–15** — `active_output[7:0]` tại 488.890 µs. Tám nhánh MAC được dùng lại.
4. **Ghi kênh 15** — `feature_write_address[12:0]` tại 489.030 µs. Địa chỉ =15×121+oy×11+ox.

Conv2 có 16 kênh đầu ra, còn phần cứng có tám nhánh MAC. Vì vậy một tọa độ (ox,oy) được xử lý hai lần theo group_id=0 và 1. Công thức output_id=8×group_id+save_lane tạo các chỉ số 0–15.

Kết quả mỗi nhóm được chốt qua SAVE và Tanh LUT. Bộ nhớ dùng thứ tự CHW: mỗi kênh chiếm 11×11=121 vị trí. Sau khi hoàn tất hai nhóm, bộ điều khiển mới tiến sang tọa độ ảnh tiếp theo.

**Đối chiếu:** 1.936 giá trị Conv2 mỗi mẫu được đối chiếu, gồm đủ cả hai nhóm đầu ra.

## FC2 FC3 và lựa chọn lớp bằng Argmax

![FC2 FC3 và lựa chọn lớp bằng Argmax](fc23_argmax_simulation.png)

1. **FC2: 120→84** — `active_layer[2:0]` tại 1,001.470 µs. Có Tanh và lượng tử hóa.
2. **FC3 phát logit đầu tiên** — `valid` tại 1,032.250 µs. Đọc logit khi valid = 1.
3. **Cập nhật cực đại** — `best_score[31:0]` tại 1,032.350 µs. Lớp 4 đạt logit 116.235.
4. **Chốt kết quả Argmax** — `done` tại 1,038.190 µs. Đọc pred=4 tại done=1.

active_layer=3 là FC2, còn active_layer=4 là FC3. FC2 có 84 đầu ra qua Tanh. FC3 có 30 logit signed INT32; khi logit_valid=1, logit_index xác định lớp ứng với logit_data.

Argmax so sánh logit mới với best_score và cập nhật pred khi lớn hơn. Nếu bằng nhau, phép so sánh > giữ lớp xuất hiện trước. Logit 116.235 là điểm số nguyên của lớp 4, không phải phần trăm xác suất.

**Đối chiếu:** 810 logit và 27 kết quả Argmax khớp tham chiếu. Xác suất và nhận/từ chối được tính ở bộ hậu xử lý tiếp theo.

## Hiệu chỉnh xác suất Top 3 và nhận từ chối

![Hiệu chỉnh xác suất Top 3 và nhận từ chối](post_processing_simulation.png)

1. **Tạo trọng số exp** — `control_state[4:0]` tại 3,934.150 µs. Từ 30 logit của CNN.
2. **Chuẩn hóa Q15** — `class_index[4:0]` tại 3,935.350 µs. Dùng bộ chia tuần tự.
3. **Hiệu chỉnh và xếp Top 3** — `top1_probability[15:0]` tại 3,955.890 µs. Tra ma trận nhầm lẫn.
4. **Chấp nhận ký tự 4** — `character_accepted` tại 3,956.210 µs. p1=32.151/32.768≈98,12%.

Bộ hậu xử lý tạo phân bố Q15 bằng bảng exp và phép chia số nguyên. Sau đó lấy confidence_bin, tra support/blend và trộn phân bố với ma trận nhầm lẫn. Cuối cùng áp dụng ràng buộc vị trí chữ/số rồi xếp ba lớp có điểm cao nhất.

Mẫu ký tự đầu tiên: raw=4, bin=5, support=216, blend=9.830; Top-3 là 4/0/1 với Q15 lần lượt 32.151/21/21. character_accepted=1 nhưng plate_accepted=0 vì mới xử lý vị trí 0; quyết định cả biển chỉ hình thành tại vị trí 7.

**Đối chiếu:** Bài UART kiểm tra 480 xác suất Q15, đủ Top-3, metadata, nhận/từ chối, 16 ký tự hợp lệ và một gói CRC sai. Q15 không phải tỷ lệ đúng đo trên tập ảnh.

## Lịch điều khiển đọc RAM MAC và ghi kết quả

![Lịch điều khiển đọc RAM MAC và ghi kết quả](scheduler_simulation.png)

1. **INIT → BIAS → PRIME** — `scheduler_state[4:0]` tại 19.990 µs. Chuẩn bị dữ liệu đọc đồng bộ.
2. **MAC tiêu thụ tap đã đọc** — `consumed_tap[9:0]` tại 20.050 µs. Phát tap kế tiếp song song.
3. **SAVE duyệt tám lane** — `save_lane[2:0]` tại 20.230 µs. Conv1 chỉ ghi lane 0–5.
4. **ADVANCE rồi INIT** — `ox[4:0]` tại 20.410 µs. Chuyển sang cửa sổ kế tiếp.

Scheduler điều phối thứ tự INIT, BIAS, PRIME, MAC, SAVE và ADVANCE. PRIME đáp ứng độ trễ đọc ROM/RAM một chu kỳ; MAC dùng dữ liệu đã đọc trong khi phát địa chỉ của tap tiếp theo.

SAVE chốt từng lane, còn ADVANCE quyết định đổi nhóm, đổi tọa độ, sang Pool hoặc chuyển layer. done vẫn bằng 0 ở đoạn phóng này vì mạng mới đang chạy Conv1. Bộ kiểm tra còn chạy hai lần suy luận liên tiếp để kiểm tra việc khởi động lại.

**Đối chiếu:** Kiểm tra giới hạn tap/nhóm, đủ 784 pixel và 7.640 đầu ra mỗi mẫu, cùng hai lần suy luận liên tiếp.

