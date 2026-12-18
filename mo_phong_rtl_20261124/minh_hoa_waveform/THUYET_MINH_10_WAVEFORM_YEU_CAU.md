# Thuyết minh 10 waveform mô phỏng RTL mới nhất

Các hình PNG riêng, chú thích được dựng từ chuyển trạng thái của VCD Vivado XSim 2019.1. Mỗi dấu cam có một mốc và lời giải thích bên dưới.

**Kết quả chạy:** 11/11 testbench PASS; 27/27 vector CNN khớp tham chiếu số nguyên. Đây là mô phỏng RTL chức năng.

**Lưu ý tên đề mục:** `kernel_transform_simulation` là đóng gói ROM 8 lane; `inputtransform_simulation` là nạp 49 chunk và đổi U8→INT8; `input_conv2_6_tile_simulation` là sáu cửa sổ tích chập 3×3 trực tiếp. RTL hiện tại chưa triển khai Winograd. Average Pool 2×2 là tầng pooling đang dùng trong CNN.

## 1. AvgPool 2×2 — Average Pool 2×2 đang dùng trong CNN

![Average Pool 2×2 đang dùng trong CNN](hinh_chu_thich/05_average_pool_current.png)

**Waveform:** [`05_average_pool_current.png`](hinh_chu_thich/05_average_pool_current.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **Đọc bốn phần tử:** Ví dụ mỗi phần tử bằng 120.
2. **Tổng bốn phần tử:** 120+120+120+120=480.
3. **Ghi giá trị trung bình:** (480+2) >>>2 =120.
4. **Cửa sổ tiếp theo:** pool_idx tăng; pool_tap về 0.

### Diễn giải
Bộ gộp đọc bốn vị trí theo pool_tap=0,1,2,3. Hai trạng thái P_READ và P_ACC xử lý độ trễ RAM đồng bộ. Trong cửa sổ đầu tiên, cả bốn giá trị bằng 120 nên pool_sum=480 và pool_result=120.
Công thức RTL là (pool_sum+2)>>>2, dùng dịch phải số học. Với tổng âm, quy tắc làm tròn này phải được tái hiện đúng trong phần mềm. Pool1 giảm 26×26×6 xuống 13×13×6; Pool2 lấy 5×5×16 từ 11×11×16, bỏ hàng/cột lẻ cuối.

**Đối chiếu:** Mỗi mẫu kiểm tra 1.014 giá trị Pool1 và 400 giá trị Pool2. Average Pool và Max Pool cho phép toán khác nhau.

### Lời thuyết minh
Đây là Average Pooling thực sự của mô hình. State 8 đọc RAM, state 9 cộng vào pool_sum, state 10 ghi giá trị trung bình. Ở ví dụ đang đánh dấu, tổng là 480 và kết quả ghi là 120 theo công thức (sum+2)>>>2. Sau khi ghi, bộ điều khiển đặt lại tổng và chỉ số tap để xử lý cửa sổ tiếp theo.

## 2. output_simulation — Đầu ra Conv1 và ghi bản đồ đặc trưng

![Đầu ra Conv1 và ghi bản đồ đặc trưng](hinh_chu_thich/04_output_simulation.png)

**Waveform:** [`04_output_simulation.png`](hinh_chu_thich/04_output_simulation.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **MAC của kernel 3×3:** 9 tap cho mỗi đầu ra.
2. **Bắt đầu SAVE:** Lần lượt chốt các lane.
3. **Kênh 5 tại cùng tọa độ:** Địa chỉ 5×676=3.380.
4. **Sang pixel tiếp theo:** ox tăng; nạp bias và MAC mới.

### Diễn giải
Conv1 nhận ảnh 28×28, kernel 3×3 không padding nên tạo 26×26×6=4.056 giá trị. Khi state=SAVE và output_id<6, bộ tích lũy được dịch theo shifts[0], giới hạn chỉ số rồi qua Tanh LUT để ghi INT8.
Các bản đồ được lưu theo kênh: output_addr=output_id×676+oy×26+ox. SAVE duyệt tám lane, nhưng Conv1 chỉ ghi sáu lane hợp lệ; lane 6 và 7 không tạo kênh bổ sung.

**Đối chiếu:** Toàn bộ 4.056 giá trị Conv1 của mỗi mẫu được so sánh với tham chiếu. Chỉ đọc activated_value như dữ liệu ghi khi state=SAVE và output_id<6.

### Lời thuyết minh
Sau chín chu kỳ tích lũy, bộ điều khiển chuyển sang SAVE để ghi kết quả từng kênh. Cùng một tọa độ ảnh, sáu giá trị đầu ra được lưu ở sáu vùng địa chỉ theo kênh. Sau đó ox tăng và bộ tính toán chuyển sang cửa sổ 3×3 tiếp theo. Giá trị ghi đã qua hàm kích hoạt Tanh và lượng tử hóa về INT8.

## 3. kernel_transform_simulation — Bố trí kernel cho tám nhánh MAC

![Bố trí kernel cho tám nhánh MAC](hinh_chu_thich/03_kernel_transform_simulation.png)

**Waveform:** [`03_kernel_transform_simulation.png`](hinh_chu_thich/03_kernel_transform_simulation.png)  
**Phạm vi:** Đóng gói ROM 8 lane; chưa có Winograd Kernel Transform

### Giải thích bốn chú thích
1. **Một từ ROM 64 bit:** 8 trọng số INT8 song song.
2. **Tích lũy theo tap:** 54 tap =6×3×3 cho Conv2.
3. **Đổi nhóm đầu ra:** Nhóm 0 → nhóm 1.
4. **Bắt đầu MAC nhóm mới:** Bias riêng cho mỗi đầu ra.

### Diễn giải
Trọng số được bố trí lại ngoại tuyến từ dạng output-major thành từ 64 bit. Mỗi byte ứng với một kênh đầu ra; tám nhánh dùng cùng một pixel đầu vào trong một chu kỳ MAC.
issued_tap phát địa chỉ đọc ROM, consumed_tap theo dõi mẫu thực sự được tích lũy sau độ trễ đọc. Với Conv2, một đầu ra cần 54 tích số. Sau một nhóm tám đầu ra, output_group đổi và ROM cung cấp bộ trọng số của nhóm tiếp theo.

**Đối chiếu:** 7.773 từ trọng số và 33 từ bias được kiểm tra với cách đóng gói độc lập. kernel_map_ok=1 biểu thị phép kiểm tra đó đã qua.

### Lời thuyết minh
Kernel ở đây được sắp xếp lại để khai thác tám bộ nhân cộng đồng thời. Cùng một mẫu đầu vào được nhân với tám trọng số khác nhau, nên FPGA tính tám kênh đầu ra song song. Waveform thể hiện địa chỉ tap, từ trọng số 64 bit và tổng tích lũy. Đây là thay đổi cách lưu ROM, không phải phép biến đổi Winograd.

## 4. inputtransform_simulation — Nạp ảnh và chuyển pixel U8 sang INT8

![Nạp ảnh và chuyển pixel U8 sang INT8](hinh_chu_thich/02_inputtransform_simulation.png)

**Waveform:** [`02_inputtransform_simulation.png`](hinh_chu_thich/02_inputtransform_simulation.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **Nhận một chunk:** 128 bit =16 pixel U8.
2. **Đổi dạng pixel:** Ví dụ 255 → 127.
3. **Hoàn thành chunk 0:** chunks_loaded tăng lên 1.
4. **Nạp chunk tiếp theo:** Chỉ số chunk tăng tuần tự.

### Diễn giải
Đường host đưa 128 bit dữ liệu và metadata vào bộ đồng bộ. Khi nhận đúng chunk_index kế tiếp, LOAD ghi lần lượt 16 pixel. Địa chỉ ảnh là chunk_index×16+write_pos; không có nhãn ký tự trong gói đầu vào.
Phép chuyển của RTL: pixel<128 thì trừ 127, còn lại trừ 128. Vì vậy 0→−127, 127→0, 128→0, 255→127. Đây là quy tắc đã dùng để lượng tử hóa mô hình, cần giữ đúng khi đối chiếu Python.

**Đối chiếu:** 27×784=21.168 pixel INT8 và 27 digest đã được đối chiếu. Đây là đổi dạng dữ liệu và nạp bộ đệm, chưa phải Winograd Input Transform.

### Lời thuyết minh
Ở hình này, load_busy cho biết FPGA đang ghi một khối dữ liệu. write_pos chạy từ 0 đến 15, sau đó chunks_loaded tăng một đơn vị. Khi đủ 49 khối, ảnh 28×28 đã được nạp hoàn chỉnh. Giá trị ảnh được đổi sang số có dấu trước khi đưa vào phép nhân tích chập; digest dùng để kiểm tra tính toàn vẹn của đúng ảnh đã nhận.

## 5. post_processing_simulation — Hiệu chỉnh xác suất Top 3 và nhận từ chối

![Hiệu chỉnh xác suất Top 3 và nhận từ chối](hinh_chu_thich/10_post_processing_simulation.png)

**Waveform:** [`10_post_processing_simulation.png`](hinh_chu_thich/10_post_processing_simulation.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **Tạo trọng số exp:** Từ 30 logit của CNN.
2. **Chuẩn hóa Q15:** Dùng bộ chia tuần tự.
3. **Hiệu chỉnh và xếp Top 3:** Tra ma trận nhầm lẫn.
4. **Chấp nhận ký tự 4:** p1=32.151/32.768≈98,12%.

### Diễn giải
Bộ hậu xử lý tạo phân bố Q15 bằng bảng exp và phép chia số nguyên. Sau đó lấy confidence_bin, tra support/blend và trộn phân bố với ma trận nhầm lẫn. Cuối cùng áp dụng ràng buộc vị trí chữ/số rồi xếp ba lớp có điểm cao nhất.
Mẫu ký tự đầu tiên: raw=4, bin=5, support=216, blend=9.830; Top-3 là 4/0/1 với Q15 lần lượt 32.151/21/21. character_accepted=1 nhưng plate_accepted=0 vì mới xử lý vị trí 0; quyết định cả biển chỉ hình thành tại vị trí 7.

**Đối chiếu:** Bài UART kiểm tra 480 xác suất Q15, đủ Top-3, metadata, nhận/từ chối, 16 ký tự hợp lệ và một gói CRC sai. Q15 không phải tỷ lệ đúng đo trên tập ảnh.

### Lời thuyết minh
Đây là bước biến điểm CNN thành quyết định có ngưỡng tin cậy. FPGA chuẩn hóa các điểm, hiệu chỉnh theo thống kê nhầm lẫn rồi chọn Top-3 phù hợp vị trí trên biển. Ở ví dụ này, lớp 4 có độ tin cậy sau hiệu chỉnh khoảng 98,12% nên ký tự được nhận. Cờ cả biển vẫn bằng không vì chưa xử lý đủ tám ký tự.

## 6. input_conv2_6_tile_simulation — Sáu cửa sổ đầu vào của Conv2

![Sáu cửa sổ đầu vào của Conv2](hinh_chu_thich/07_input_conv2_6_tile_simulation.png)

**Waveform:** [`07_input_conv2_6_tile_simulation.png`](hinh_chu_thich/07_input_conv2_6_tile_simulation.png)  
**Phạm vi:** Sáu cửa sổ 3×3 của tích chập trực tiếp; không phải tile Winograd

### Giải thích bốn chú thích
1. **Conv2 nhận dữ liệu Pool1:** Kích thước 13×13×6.
2. **Chuyển kênh sau 9 tap:** ic: 0→1, rồi đến 5.
3. **Quét cửa sổ 3×3:** kx chạy nhanh hơn ky.
4. **Đủ 54 tích số:** 6 kênh ×9 tap.

### Diễn giải
Mỗi đầu ra Conv2 lấy sáu cửa sổ 3×3 từ sáu kênh Pool1. ic chọn kênh, kx/ky chọn vị trí trong cửa sổ. Địa chỉ đọc là ic×169+(oy+ky)×13+ox+kx. Một mẫu đi qua RAM đồng bộ trước khi trở thành operand.
Mỗi hàng window_ch chứa 9 byte INT8 dưới dạng 18 chữ số hex. Byte thấp nhất là vị trí tap 0; cửa sổ chỉ có ý nghĩa tại tọa độ Conv2 hợp lệ. Sáu cửa sổ không có nghĩa là sáu ảnh hay sáu ký tự.

**Đối chiếu:** Đầu ra Conv2 của cả 27 mẫu khớp tham chiếu, qua đó kiểm tra cả cách chọn sáu kênh và quét kernel.

### Lời thuyết minh
Conv2 trộn thông tin từ cả sáu bản đồ của tầng trước. Với mỗi vị trí đầu ra, FPGA lần lượt đọc chín phần tử của kênh 0, sau đó chuyển sang kênh 1 và tiếp tục đến kênh 5. Tổng cộng có 54 tích số cho mỗi kênh đầu ra. Các hàng cửa sổ cho phép kiểm tra dữ liệu mà bộ địa chỉ đang cung cấp.

## 7. output_conv2_2group_simulation — Hai nhóm đầu ra tạo 16 kênh Conv2

![Hai nhóm đầu ra tạo 16 kênh Conv2](hinh_chu_thich/08_output_conv2_2group_simulation.png)

**Waveform:** [`08_output_conv2_2group_simulation.png`](hinh_chu_thich/08_output_conv2_2group_simulation.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **Nhóm 0 ghi kênh 0–7:** output_id=8×group+lane.
2. **Chuyển sang nhóm 1:** Nạp bias/weight mới.
3. **Nhóm 1 ghi kênh 8–15:** Tám nhánh MAC được dùng lại.
4. **Ghi kênh 15:** Địa chỉ =15×121+oy×11+ox.

### Diễn giải
Conv2 có 16 kênh đầu ra, còn phần cứng có tám nhánh MAC. Vì vậy một tọa độ (ox,oy) được xử lý hai lần theo group_id=0 và 1. Công thức output_id=8×group_id+save_lane tạo các chỉ số 0–15.
Kết quả mỗi nhóm được chốt qua SAVE và Tanh LUT. Bộ nhớ dùng thứ tự CHW: mỗi kênh chiếm 11×11=121 vị trí. Sau khi hoàn tất hai nhóm, bộ điều khiển mới tiến sang tọa độ ảnh tiếp theo.

**Đối chiếu:** 1.936 giá trị Conv2 mỗi mẫu được đối chiếu, gồm đủ cả hai nhóm đầu ra.

### Lời thuyết minh
Waveform này chứng minh 16 kênh được tính bằng hai nhóm tám kênh, không phải 16 bộ nhân độc lập. Khi group_id bằng 0, các lane ghi kênh 0 đến 7. Sau đó mạch nạp trọng số của nhóm 1 để ghi kênh 8 đến 15. Việc dùng lại tám nhánh giúp kiểm soát tài nguyên phần cứng.

## 8. fc23_argmax_simulation — FC2 FC3 và lựa chọn lớp bằng Argmax

![FC2 FC3 và lựa chọn lớp bằng Argmax](hinh_chu_thich/09_fc23_argmax_simulation.png)

**Waveform:** [`09_fc23_argmax_simulation.png`](hinh_chu_thich/09_fc23_argmax_simulation.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **FC2: 120→84:** Có Tanh và lượng tử hóa.
2. **FC3: 84→30:** Xuất điểm INT32 chưa softmax.
3. **Cập nhật cực đại:** Lớp 4 đạt logit 116.235.
4. **Chốt kết quả Argmax:** Đọc pred=4 tại done=1.

### Diễn giải
active_layer=3 là FC2, còn active_layer=4 là FC3. FC2 có 84 đầu ra qua Tanh. FC3 có 30 logit signed INT32; khi logit_valid=1, logit_index xác định lớp ứng với logit_data.
Argmax so sánh logit mới với best_score và cập nhật pred khi lớn hơn. Nếu bằng nhau, phép so sánh > giữ lớp xuất hiện trước. Logit 116.235 là điểm số nguyên của lớp 4, không phải phần trăm xác suất.

**Đối chiếu:** 810 logit và 27 kết quả Argmax khớp tham chiếu. Xác suất và nhận/từ chối được tính ở bộ hậu xử lý tiếp theo.

### Lời thuyết minh
Ở cuối mạng, FC3 đưa ra điểm của 30 lớp. Argmax theo dõi điểm cao nhất bằng best_score và lưu chỉ số lớp vào pred. Mẫu đang minh họa có lớp 4 đạt điểm cao nhất. pred có thể đổi trong khi mạch đang quét điểm; chỉ khi done lên một thì mới dùng nó như kết quả cuối cùng.

## 9. cnn_full_simulation — Toàn bộ quá trình suy luận một ký tự

![Toàn bộ quá trình suy luận một ký tự](hinh_chu_thich/01_cnn_full_simulation.png)

**Waveform:** [`01_cnn_full_simulation.png`](hinh_chu_thich/01_cnn_full_simulation.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **Bắt đầu tính toán:** 49 chunk đã nạp xong.
2. **Conv2 bắt đầu:** Sau Conv1 và Pool1.
3. **FC3 xuất logit:** Chỉ đọc điểm khi valid=1.
4. **Kết quả hợp lệ:** pred=4; 50.910 chu kỳ.

### Diễn giải
Ảnh 28×28 gồm 784 pixel được nạp thành 49 khối, mỗi khối 16 pixel. active_layer=0, 1, 2, 3, 4 tương ứng Conv1, Conv2, FC1, FC2, FC3. Hai tầng Pool chạy trong state=P_READ/P_ACC/P_WRITE và giữ nguyên chỉ số layer của tầng Conv trước đó.
Mốc bắt đầu tính toán là 19.99 µs; xung done xuất hiện tại 1038.19 µs. Độ trễ lõi là 1018.20 µs, bằng 50.910 chu kỳ ×20 ns. pred=4 chỉ được kết luận khi done=1.

**Đối chiếu:** Bài kiểm thử đầy đủ: 27 mẫu, 206.280 giá trị Conv/Pool/FC và 810 logit khớp tham chiếu. Hình chỉ phóng một mẫu.

### Lời thuyết minh
Đây là waveform tổng thể của một ký tự. Sau khi bộ đệm đủ 784 pixel, bộ điều khiển lần lượt thực hiện hai tầng tích chập, hai tầng gộp và ba tầng kết nối đầy đủ. FC3 phát 30 điểm phân loại; Argmax chọn chỉ số lớp 4. Xung done xác nhận kết quả đã hoàn thành. Thời gian này là độ trễ lõi CNN, chưa cộng truyền UART và hậu xử lý.

## 10. scheduler_simulation — Lịch điều khiển đọc RAM MAC và ghi kết quả

![Lịch điều khiển đọc RAM MAC và ghi kết quả](hinh_chu_thich/11_scheduler_simulation.png)

**Waveform:** [`11_scheduler_simulation.png`](hinh_chu_thich/11_scheduler_simulation.png)  
**Phạm vi:** RTL đang triển khai

### Giải thích bốn chú thích
1. **INIT → BIAS → PRIME:** Chuẩn bị dữ liệu đọc đồng bộ.
2. **MAC tiêu thụ tap đã đọc:** Phát tap kế tiếp song song.
3. **SAVE duyệt tám lane:** Conv1 chỉ ghi lane 0–5.
4. **ADVANCE rồi INIT:** Chuyển sang cửa sổ kế tiếp.

### Diễn giải
Scheduler điều phối thứ tự INIT, BIAS, PRIME, MAC, SAVE và ADVANCE. PRIME đáp ứng độ trễ đọc ROM/RAM một chu kỳ; MAC dùng dữ liệu đã đọc trong khi phát địa chỉ của tap tiếp theo.
SAVE chốt từng lane, còn ADVANCE quyết định đổi nhóm, đổi tọa độ, sang Pool hoặc chuyển layer. done vẫn bằng 0 ở đoạn phóng này vì mạng mới đang chạy Conv1. Bộ kiểm tra còn chạy hai lần suy luận liên tiếp để kiểm tra việc khởi động lại.

**Đối chiếu:** Kiểm tra giới hạn tap/nhóm, đủ 784 pixel và 7.640 đầu ra mỗi mẫu, cùng hai lần suy luận liên tiếp.

### Lời thuyết minh
Scheduler là mạch điều khiển của bộ gia tốc. Nó không trực tiếp nhận diện ký tự mà đảm bảo phép đọc bộ nhớ, nhân cộng và ghi kết quả diễn ra đúng thứ tự. PRIME tạo thời gian cho dữ liệu RAM có hiệu lực. Hai bộ đếm issued_tap và consumed_tap tách việc phát địa chỉ khỏi việc sử dụng dữ liệu, tránh lấy sai phần tử do độ trễ bộ nhớ.
