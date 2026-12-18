"""Draw annotated timing figures from real VCD transitions; never alter RTL data."""
from pathlib import Path
from bisect import bisect_right
import json,math,textwrap,subprocess,html,csv,zipfile
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing,Line,Rect,String,Polygon,Circle,Image as GImage
from reportlab.graphics import renderPDF,renderSVG
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4,landscape
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from vcd_data import VCD,Signal

R=Path(__file__).resolve().parent
POPPLER=Path(r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\native\poppler\Library\bin\pdftoppm.exe')
for name,f in [('Arial','arial.ttf'),('ArialBold','arialbd.ttf'),('Mono','consola.ttf')]:pdfmetrics.registerFont(TTFont(name,str(Path(r'C:\Windows\Fonts')/f)))
NAVY='#142E4C';BLUE='#1464B4';INK='#23364D';MUTED='#52687C';ORANGE='#C85B12';GRID='#DCE5ED'
STATE={0:'IDLE',1:'LOAD',2:'INIT',3:'BIAS',4:'PRIME',5:'MAC',6:'SAVE',7:'ADV',8:'P_READ',9:'P_ACC',10:'P_WRITE',11:'FINISH'}
POST={0:'RX',1:'CHUNK',2:'COMPLETE',3:'START',4:'INFER',5:'ABORT',6:'EXP_R',7:'EXP_C',8:'NORM_I',9:'DIV',10:'NORM_C',11:'BIN',12:'META_R',13:'META_C',14:'POST_R',15:'POST_C',16:'DECIDE',17:'SUM',18:'SORT'}

def col(x):return colors.HexColor(x)
def derived(src,shift,bits,name):
    s=Signal(name,bits)
    for t,v in zip(src.times,src.values):s.add(t,'x' if v is None else bin((v>>shift)&((1<<bits)-1))[2:])
    return s
def row(sig,label=None,fmt='dec',mapping=None):return {'sig':sig,'label':label or sig,'fmt':fmt,'mapping':mapping}
def first(v,state,after=0):return v.when('scheduler_state',state,after)
def snippets(v):
    return {k:v.get(k) for k in ['active_layer','scheduler_state']}

def cases():
    vs={p.stem:VCD(p) for p in (R/'vcd').glob('*.vcd')}
    C=[]
    def add(name,title,lo,hi,rows,marks,explain,speech,checks,note='RTL đang triển khai',bands=None):
        C.append(dict(name=name,title=title,lo=lo,hi=hi,rows=rows,marks=marks,explain=explain,speech=speech,checks=checks,note=note,bands=bands or [],v=vs[name]))
    v=vs['cnn_full_simulation'];begin=first(v,2);finish=v.when('done',1)
    bands=[(begin,303910000,'Conv1'),(303910000,486430000,'Pool1'),(486430000,805870000,'Conv2'),(805870000,877870000,'Pool2'),(877870000,1001470000,'FC1'),(1001470000,1030510000,'FC2'),(1030510000,finish,'FC3')]
    add('cnn_full_simulation','Toàn bộ quá trình suy luận một ký tự',0,1040000000,
      [row('chunks','chunks_loaded'),row('load_busy'),row('active_layer'),row('scheduler_state','state',mapping=STATE),row('valid','logit_valid'),row('pred','pred [4:0]'),row('done'),row('dut/cycles','cycles'),row('checked_values')],
      [(begin,'active_layer','Bắt đầu tính toán','49 chunk đã nạp xong'),(486430000,'active_layer','Conv2 bắt đầu','Sau Conv1 và Pool1'),(1030510000,'valid','FC3 xuất logit','Chỉ đọc điểm khi valid=1'),(finish,'done','Kết quả hợp lệ','pred=4; 50.910 chu kỳ')],
      ['Ảnh 28×28 gồm 784 pixel được nạp thành 49 khối, mỗi khối 16 pixel. active_layer=0, 1, 2, 3, 4 tương ứng Conv1, Conv2, FC1, FC2, FC3. Hai tầng Pool chạy trong state=P_READ/P_ACC/P_WRITE và giữ nguyên chỉ số layer của tầng Conv trước đó.',
       f'Mốc bắt đầu tính toán là {begin/1e6:.2f} µs; xung done xuất hiện tại {finish/1e6:.2f} µs. Độ trễ lõi là {(finish-begin)/1e6:.2f} µs, bằng 50.910 chu kỳ ×20 ns. pred=4 chỉ được kết luận khi done=1.'],
      'Đây là waveform tổng thể của một ký tự. Sau khi bộ đệm đủ 784 pixel, bộ điều khiển lần lượt thực hiện hai tầng tích chập, hai tầng gộp và ba tầng kết nối đầy đủ. FC3 phát 30 điểm phân loại; Argmax chọn chỉ số lớp 4. Xung done xác nhận kết quả đã hoàn thành. Thời gian này là độ trễ lõi CNN, chưa cộng truyền UART và hậu xử lý.',
      'Bài kiểm thử đầy đủ: 27 mẫu, 206.280 giá trị Conv/Pool/FC và 810 logit khớp tham chiếu. Hình chỉ phóng một mẫu.',bands=bands)

    v=vs['inputtransform_simulation'];load=v.when('load_busy',1);complete=v.when('chunks',1);second=next(t for t,x in v.get('load_busy').changes(complete+1,v.end) if x==1)
    add('inputtransform_simulation','Nạp ảnh và chuyển pixel U8 sang INT8',200000,1150000,
      [row('load_busy'),row('chunks','chunks_loaded'),row('dut/chunk_latch','chunk_index'),row('dut/write_pos','write_pos [3:0]'),row('dut/load_addr','load_addr'),row('loaded_int8','pixel INT8','signed'),row('digest','input_digest','hex')],
      [(load,'load_busy','Nhận một chunk','128 bit =16 pixel U8'),(load+20000,'loaded_int8','Đổi dạng pixel','Ví dụ 255 → 127'),(complete,'chunks','Hoàn thành chunk 0','chunks_loaded tăng lên 1'),(second,'load_busy','Nạp chunk tiếp theo','Chỉ số chunk tăng tuần tự')],
      ['Đường host đưa 128 bit dữ liệu và metadata vào bộ đồng bộ. Khi nhận đúng chunk_index kế tiếp, LOAD ghi lần lượt 16 pixel. Địa chỉ ảnh là chunk_index×16+write_pos; không có nhãn ký tự trong gói đầu vào.',
       'Phép chuyển của RTL: pixel<128 thì trừ 127, còn lại trừ 128. Vì vậy 0→−127, 127→0, 128→0, 255→127. Đây là quy tắc đã dùng để lượng tử hóa mô hình, cần giữ đúng khi đối chiếu Python.'],
      'Ở hình này, load_busy cho biết FPGA đang ghi một khối dữ liệu. write_pos chạy từ 0 đến 15, sau đó chunks_loaded tăng một đơn vị. Khi đủ 49 khối, ảnh 28×28 đã được nạp hoàn chỉnh. Giá trị ảnh được đổi sang số có dấu trước khi đưa vào phép nhân tích chập; digest dùng để kiểm tra tính toàn vẹn của đúng ảnh đã nhận.',
      '27×784=21.168 pixel INT8 và 27 digest đã được đối chiếu. Đây là đổi dạng dữ liệu và nạp bộ đệm, chưa phải Winograd Input Transform.')

    v=vs['kernel_transform_simulation'];mac=first(v,5,486430000);change=v.when('output_group',1,486430000)
    add('kernel_transform_simulation','Bố trí kernel cho tám nhánh MAC',486430000,489450000,
      [row('output_group'),row('dut/issued_tap','issued_tap'),row('dut/consumed_tap','consumed_tap'),row('kernel_lanes','weight_q [63:0]','hex'),row('kernel_lane0','weight lane 0','signed'),row('kernel_lane7','weight lane 7','signed'),row('lane0_accum','accum lane 0','signed'),row('kernel_map_ok')],
      [(mac,'kernel_lanes','Một từ ROM 64 bit','8 trọng số INT8 song song'),(mac+180000,'dut/consumed_tap','Tích lũy theo tap','54 tap =6×3×3 cho Conv2'),(change,'output_group','Đổi nhóm đầu ra','Nhóm 0 → nhóm 1'),(change+80000,'lane0_accum','Bắt đầu MAC nhóm mới','Bias riêng cho mỗi đầu ra')],
      ['Trọng số được bố trí lại ngoại tuyến từ dạng output-major thành từ 64 bit. Mỗi byte ứng với một kênh đầu ra; tám nhánh dùng cùng một pixel đầu vào trong một chu kỳ MAC.',
       'issued_tap phát địa chỉ đọc ROM, consumed_tap theo dõi mẫu thực sự được tích lũy sau độ trễ đọc. Với Conv2, một đầu ra cần 54 tích số. Sau một nhóm tám đầu ra, output_group đổi và ROM cung cấp bộ trọng số của nhóm tiếp theo.'],
      'Kernel ở đây được sắp xếp lại để khai thác tám bộ nhân cộng đồng thời. Cùng một mẫu đầu vào được nhân với tám trọng số khác nhau, nên FPGA tính tám kênh đầu ra song song. Waveform thể hiện địa chỉ tap, từ trọng số 64 bit và tổng tích lũy. Đây là thay đổi cách lưu ROM, không phải phép biến đổi Winograd.',
      '7.773 từ trọng số và 33 từ bias được kiểm tra với cách đóng gói độc lập. kernel_map_ok=1 biểu thị phép kiểm tra đó đã qua.',note='Đóng gói ROM 8 lane; chưa có Winograd Kernel Transform')

    v=vs['output_simulation'];save=first(v,6)
    add('output_simulation','Đầu ra Conv1 và ghi bản đồ đặc trưng',19970000,20850000,
      [row('scheduler_state','state',mapping=STATE),row('dut/ox','ox'),row('dut/oy','oy'),row('active_output','output_id'),row('feature_write_address','output_addr'),row('activated_value','Tanh output INT8','signed'),row('checked_values')],
      [(20050000,'scheduler_state','MAC của kernel 3×3','9 tap cho mỗi đầu ra'),(save,'active_output','Bắt đầu SAVE','Lần lượt chốt các lane'),(save+100000,'feature_write_address','Kênh 5 tại cùng tọa độ','Địa chỉ 5×676=3.380'),(20410000,'dut/ox','Sang pixel tiếp theo','ox tăng; nạp bias và MAC mới')],
      ['Conv1 nhận ảnh 28×28, kernel 3×3 không padding nên tạo 26×26×6=4.056 giá trị. Khi state=SAVE và output_id<6, bộ tích lũy được dịch theo shifts[0], giới hạn chỉ số rồi qua Tanh LUT để ghi INT8.',
       'Các bản đồ được lưu theo kênh: output_addr=output_id×676+oy×26+ox. SAVE duyệt tám lane, nhưng Conv1 chỉ ghi sáu lane hợp lệ; lane 6 và 7 không tạo kênh bổ sung.'],
      'Sau chín chu kỳ tích lũy, bộ điều khiển chuyển sang SAVE để ghi kết quả từng kênh. Cùng một tọa độ ảnh, sáu giá trị đầu ra được lưu ở sáu vùng địa chỉ theo kênh. Sau đó ox tăng và bộ tính toán chuyển sang cửa sổ 3×3 tiếp theo. Giá trị ghi đã qua hàm kích hoạt Tanh và lượng tử hóa về INT8.',
      'Toàn bộ 4.056 giá trị Conv1 của mỗi mẫu được so sánh với tham chiếu. Chỉ đọc activated_value như dữ liệu ghi khi state=SAVE và output_id<6.')

    v=vs['average_pool_current'];write=first(v,10);sum4=v.get('pool_sum').at(write,True);out=v.get('pool_result').at(write,True)
    add('average_pool_current','Average Pool 2×2 đang dùng trong CNN',303890000,304310000,
      [row('scheduler_state','state',mapping={k:str(k) for k in STATE}),row('dut/pool_tap','pool_tap'),row('dut/pool_addr','pool_addr'),row('dut/a_q','pixel đã đọc','signed'),row('pool_sum','pool_sum','signed'),row('pool_result','pool_result INT8','signed'),row('dut/pool_idx','pool_idx')],
      [(303930000,'dut/a_q','Đọc bốn phần tử','Ví dụ mỗi phần tử bằng 120'),(write,'pool_sum','Tổng bốn phần tử','120+120+120+120=480'),(write+20000,'dut/pool_idx','Ghi giá trị trung bình','(480+2) >>>2 =120'),(304110000,'dut/pool_tap','Cửa sổ tiếp theo','pool_idx tăng; pool_tap về 0')],
      [f'Bộ gộp đọc bốn vị trí theo pool_tap=0,1,2,3. Hai trạng thái P_READ và P_ACC xử lý độ trễ RAM đồng bộ. Trong cửa sổ đầu tiên, cả bốn giá trị bằng 120 nên pool_sum={sum4} và pool_result={out}.',
       'Công thức RTL là (pool_sum+2)>>>2, dùng dịch phải số học. Với tổng âm, quy tắc làm tròn này phải được tái hiện đúng trong phần mềm. Pool1 giảm 26×26×6 xuống 13×13×6; Pool2 lấy 5×5×16 từ 11×11×16, bỏ hàng/cột lẻ cuối.'],
      'Đây là Average Pooling thực sự của mô hình. State 8 đọc RAM, state 9 cộng vào pool_sum, state 10 ghi giá trị trung bình. Ở ví dụ đang đánh dấu, tổng là 480 và kết quả ghi là 120 theo công thức (sum+2)>>>2. Sau khi ghi, bộ điều khiển đặt lại tổng và chỉ số tap để xử lý cửa sổ tiếp theo.',
      'Mỗi mẫu kiểm tra 1.014 giá trị Pool1 và 400 giá trị Pool2. Average Pool và Max Pool cho phép toán khác nhau.')

    v=vs['max_pool']
    add('max_pool','Max Pool 2×2 tham chiếu với số có dấu',40000,220000,
      [row('clk'),row('a','a INT8','signed'),row('b','b INT8','signed'),row('c','c INT8','signed'),row('d','d INT8','signed'),row('valid_in'),row('maximum','maximum INT8','signed'),row('valid_out')],
      [(60000,'a','Đặt bộ dữ liệu âm','−128, −127, −126, −125'),(70000,'maximum','Cạnh lên chốt kết quả','max=−125; valid_out=1'),(110000,'maximum','Kiểm tra cực trị','127, −128, 0, 126 →127'),(150000,'maximum','Bốn giá trị bằng nhau','0, 0, 0, 0 →0')],
      ['Mô-đun tham chiếu so sánh a với b, c với d rồi chọn giá trị lớn hơn của hai kết quả. Kết quả và valid_out được chốt tại cạnh lên clock. Testbench đổi dữ liệu tại cạnh xuống nên cạnh chốt kế tiếp cách thời điểm đặt dữ liệu 10 ns.',
       'Tất cả đầu vào phải đọc theo signed INT8. Ví dụ bit 10000011 là −125, không phải 131. Max Pool chọn phần tử lớn nhất; nó không cộng và chia như Average Pool.'],
      'Hình này minh họa nguyên lý Max Pool với dữ liệu có dấu và tín hiệu valid. Bộ bốn số âm cho kết quả −125, cho thấy mạch so sánh signed hoạt động đúng. Bài kiểm tra cũng có giá trị cực đại và trường hợp bằng nhau. Mô-đun này hiện là bài tham chiếu riêng; CNN trên kit vẫn dùng Average Pool.',
      '256 trường hợp qua kiểm tra dữ liệu và valid. Bài này chưa được nối vào đường suy luận CNN hiện tại.',note='Bài tham chiếu riêng; không phải tầng Pool đang chạy trên kit')

    v=vs['input_conv2_6_tile_simulation'];mac=first(v,5,486430000)
    rs=[row('dut/ic','kênh vào ic'),row('dut/kx','kx'),row('dut/ky','ky'),row('input_sample','operand INT8','signed')]
    packed=v.get('conv2_six_windows')
    for k in range(6):rs.append(row(derived(packed,k*72,72,f'window{k}'),f'window_ch{k} [71:0]','hex'))
    add('input_conv2_6_tile_simulation','Sáu cửa sổ đầu vào của Conv2',486430000,487950000,rs,
      [(mac,'input_sample','Conv2 nhận dữ liệu Pool1','Kích thước 13×13×6'),(mac+180000,'dut/ic','Chuyển kênh sau 9 tap','ic: 0→1, rồi đến 5'),(mac+540000,'dut/kx','Quét cửa sổ 3×3','kx chạy nhanh hơn ky'),(mac+1040000,'input_sample','Đủ 54 tích số','6 kênh ×9 tap')],
      ['Mỗi đầu ra Conv2 lấy sáu cửa sổ 3×3 từ sáu kênh Pool1. ic chọn kênh, kx/ky chọn vị trí trong cửa sổ. Địa chỉ đọc là ic×169+(oy+ky)×13+ox+kx. Một mẫu đi qua RAM đồng bộ trước khi trở thành operand.',
       'Mỗi hàng window_ch chứa 9 byte INT8 dưới dạng 18 chữ số hex. Byte thấp nhất là vị trí tap 0; cửa sổ chỉ có ý nghĩa tại tọa độ Conv2 hợp lệ. Sáu cửa sổ không có nghĩa là sáu ảnh hay sáu ký tự.'],
      'Conv2 trộn thông tin từ cả sáu bản đồ của tầng trước. Với mỗi vị trí đầu ra, FPGA lần lượt đọc chín phần tử của kênh 0, sau đó chuyển sang kênh 1 và tiếp tục đến kênh 5. Tổng cộng có 54 tích số cho mỗi kênh đầu ra. Các hàng cửa sổ cho phép kiểm tra dữ liệu mà bộ địa chỉ đang cung cấp.',
      'Đầu ra Conv2 của cả 27 mẫu khớp tham chiếu, qua đó kiểm tra cả cách chọn sáu kênh và quét kernel.',note='Sáu cửa sổ 3×3 của tích chập trực tiếp; không phải tile Winograd')

    v=vs['output_conv2_2group_simulation'];s0=first(v,6,486430000);g1=v.when('output_group',1,486430000);s1=first(v,6,g1)
    add('output_conv2_2group_simulation','Hai nhóm đầu ra tạo 16 kênh Conv2',486430000,489500000,
      [row('scheduler_state','state',mapping=STATE),row('output_group','group_id'),row('dut/save_lane','save_lane'),row('active_output','output_id'),row('feature_write_address','output_addr'),row('lane0_accum','accum lane 0','signed'),row('activated_value','Tanh output INT8','signed')],
      [(s0,'active_output','Nhóm 0 ghi kênh 0–7','output_id=8×group+lane'),(g1,'output_group','Chuyển sang nhóm 1','Nạp bias/weight mới'),(s1,'active_output','Nhóm 1 ghi kênh 8–15','Tám nhánh MAC được dùng lại'),(s1+140000,'feature_write_address','Ghi kênh 15','Địa chỉ =15×121+oy×11+ox')],
      ['Conv2 có 16 kênh đầu ra, còn phần cứng có tám nhánh MAC. Vì vậy một tọa độ (ox,oy) được xử lý hai lần theo group_id=0 và 1. Công thức output_id=8×group_id+save_lane tạo các chỉ số 0–15.',
       'Kết quả mỗi nhóm được chốt qua SAVE và Tanh LUT. Bộ nhớ dùng thứ tự CHW: mỗi kênh chiếm 11×11=121 vị trí. Sau khi hoàn tất hai nhóm, bộ điều khiển mới tiến sang tọa độ ảnh tiếp theo.'],
      'Waveform này chứng minh 16 kênh được tính bằng hai nhóm tám kênh, không phải 16 bộ nhân độc lập. Khi group_id bằng 0, các lane ghi kênh 0 đến 7. Sau đó mạch nạp trọng số của nhóm 1 để ghi kênh 8 đến 15. Việc dùng lại tám nhánh giúp kiểm soát tài nguyên phần cứng.',
      '1.936 giá trị Conv2 mỗi mẫu được đối chiếu, gồm đủ cả hai nhóm đầu ra.')

    v=vs['fc23_argmax_simulation'];end=v.when('done',1);fc3=v.when('active_layer',4);predchange=v.when('pred',4,fc3)
    add('fc23_argmax_simulation','FC2 FC3 và lựa chọn lớp bằng Argmax',1001400000,1038500000,
      [row('active_layer'),row('output_group','group_id'),row('valid','logit_valid'),row('logit_idx','logit_index'),row('logit','logit INT32','signed'),row('dut/best_score','best_score INT32','signed'),row('pred','pred'),row('done')],
      [(1001470000,'active_layer','FC2: 120→84','Có Tanh và lượng tử hóa'),(fc3,'valid','FC3: 84→30','Xuất điểm INT32 chưa softmax'),(predchange,'dut/best_score','Cập nhật cực đại','Lớp 4 đạt logit 116.235'),(end,'done','Chốt kết quả Argmax','Đọc pred=4 tại done=1')],
      ['active_layer=3 là FC2, còn active_layer=4 là FC3. FC2 có 84 đầu ra qua Tanh. FC3 có 30 logit signed INT32; khi logit_valid=1, logit_index xác định lớp ứng với logit_data.',
       'Argmax so sánh logit mới với best_score và cập nhật pred khi lớn hơn. Nếu bằng nhau, phép so sánh > giữ lớp xuất hiện trước. Logit 116.235 là điểm số nguyên của lớp 4, không phải phần trăm xác suất.'],
      'Ở cuối mạng, FC3 đưa ra điểm của 30 lớp. Argmax theo dõi điểm cao nhất bằng best_score và lưu chỉ số lớp vào pred. Mẫu đang minh họa có lớp 4 đạt điểm cao nhất. pred có thể đổi trong khi mạch đang quét điểm; chỉ khi done lên một thì mới dùng nó như kết quả cuối cùng.',
      '810 logit và 27 kết quả Argmax khớp tham chiếu. Xác suất và nhận/từ chối được tính ở bộ hậu xử lý tiếp theo.')

    v=vs['post_processing_simulation'];start=v.when('dut/control_state',6);norm=v.when('dut/control_state',8);sort=v.when('dut/control_state',18);dec=v.when('dut/control_state',16)
    add('post_processing_simulation','Hiệu chỉnh xác suất Top 3 và nhận từ chối',start-100000,dec+140000,
      [row('dut/control_state','control_state',mapping={k:str(k) for k in POST}),row('dut/raw_class','raw_class'),row('dut/class_index','class_index'),row('dut/confidence_bin','confidence_bin'),row('dut/top1_class','top1_class'),row('dut/top1_probability','top1 Q15'),row('dut/top2_probability','top2 Q15'),row('dut/character_accepted','character_accepted'),row('dut/plate_accepted','plate_accepted')],
      [(start,'dut/control_state','Tạo trọng số exp','Từ 30 logit của CNN'),(norm,'dut/class_index','Chuẩn hóa Q15','Dùng bộ chia tuần tự'),(sort,'dut/top1_probability','Hiệu chỉnh và xếp Top 3','Tra ma trận nhầm lẫn'),(dec,'dut/character_accepted','Chấp nhận ký tự 4','p1=32.151/32.768≈98,12%')],
      ['Bộ hậu xử lý tạo phân bố Q15 bằng bảng exp và phép chia số nguyên. Sau đó lấy confidence_bin, tra support/blend và trộn phân bố với ma trận nhầm lẫn. Cuối cùng áp dụng ràng buộc vị trí chữ/số rồi xếp ba lớp có điểm cao nhất.',
       'Mẫu ký tự đầu tiên: raw=4, bin=5, support=216, blend=9.830; Top-3 là 4/0/1 với Q15 lần lượt 32.151/21/21. character_accepted=1 nhưng plate_accepted=0 vì mới xử lý vị trí 0; quyết định cả biển chỉ hình thành tại vị trí 7.'],
      'Đây là bước biến điểm CNN thành quyết định có ngưỡng tin cậy. FPGA chuẩn hóa các điểm, hiệu chỉnh theo thống kê nhầm lẫn rồi chọn Top-3 phù hợp vị trí trên biển. Ở ví dụ này, lớp 4 có độ tin cậy sau hiệu chỉnh khoảng 98,12% nên ký tự được nhận. Cờ cả biển vẫn bằng không vì chưa xử lý đủ tám ký tự.',
      'Bài UART kiểm tra 480 xác suất Q15, đủ Top-3, metadata, nhận/từ chối, 16 ký tự hợp lệ và một gói CRC sai. Q15 không phải tỷ lệ đúng đo trên tập ảnh.')

    v=vs['scheduler_simulation'];s=first(v,6)
    add('scheduler_simulation','Lịch điều khiển đọc RAM MAC và ghi kết quả',19970000,20850000,
      [row('scheduler_state','state',mapping=STATE),row('dut/issued_tap','issued_tap'),row('dut/consumed_tap','consumed_tap'),row('dut/save_lane','save_lane'),row('output_group','group_id'),row('dut/ox','ox'),row('dut/cycles','cycles'),row('done')],
      [(19990000,'scheduler_state','INIT → BIAS → PRIME','Chuẩn bị dữ liệu đọc đồng bộ'),(20050000,'dut/consumed_tap','MAC tiêu thụ tap đã đọc','Phát tap kế tiếp song song'),(s,'dut/save_lane','SAVE duyệt tám lane','Conv1 chỉ ghi lane 0–5'),(20410000,'dut/ox','ADVANCE rồi INIT','Chuyển sang cửa sổ kế tiếp')],
      ['Scheduler điều phối thứ tự INIT, BIAS, PRIME, MAC, SAVE và ADVANCE. PRIME đáp ứng độ trễ đọc ROM/RAM một chu kỳ; MAC dùng dữ liệu đã đọc trong khi phát địa chỉ của tap tiếp theo.',
       'SAVE chốt từng lane, còn ADVANCE quyết định đổi nhóm, đổi tọa độ, sang Pool hoặc chuyển layer. done vẫn bằng 0 ở đoạn phóng này vì mạng mới đang chạy Conv1. Bộ kiểm tra còn chạy hai lần suy luận liên tiếp để kiểm tra việc khởi động lại.'],
      'Scheduler là mạch điều khiển của bộ gia tốc. Nó không trực tiếp nhận diện ký tự mà đảm bảo phép đọc bộ nhớ, nhân cộng và ghi kết quả diễn ra đúng thứ tự. PRIME tạo thời gian cho dữ liệu RAM có hiệu lực. Hai bộ đếm issued_tap và consumed_tap tách việc phát địa chỉ khỏi việc sử dụng dữ liệu, tránh lấy sai phần tử do độ trễ bộ nhớ.',
      'Kiểm tra giới hạn tap/nhóm, đủ 784 pixel và 7.640 đầu ra mỗi mẫu, cùng hai lần suy luận liên tiếp.')
    return C

class Scene:
    def __init__(self,w,h):self.w=w;self.h=h;self.d=Drawing(w,h)
    def rect(self,x,y,w,h,fill,stroke=None,sw=1):self.d.add(Rect(x,self.h-y-h,w,h,fillColor=col(fill) if fill else None,strokeColor=col(stroke) if stroke else None,strokeWidth=sw))
    def line(self,x1,y1,x2,y2,color=GRID,sw=1,dash=None):
        a=Line(x1,self.h-y1,x2,self.h-y2,strokeColor=col(color),strokeWidth=sw)
        if dash:a.strokeDashArray=dash
        self.d.add(a)
    def text(self,x,y,s,size=16,color=INK,bold=False,anchor='start',font=None):self.d.add(String(x,self.h-y,s,fontName=font or ('ArialBold' if bold else 'Arial'),fontSize=size,fillColor=col(color),textAnchor=anchor))
    def circle(self,x,y,r,color=ORANGE):self.d.add(Circle(x,self.h-y,r,fillColor=col(color),strokeColor=None))
    def polygon(self,pts,fill,stroke=BLUE):self.d.add(Polygon([z for x,y in pts for z in (x,self.h-y)],fillColor=col(fill),strokeColor=col(stroke),strokeWidth=1.3))

def wrap(s,width,font='Arial',size=14):
    out=[];cur=''
    for word in s.split():
        nxt=(cur+' '+word).strip()
        if cur and pdfmetrics.stringWidth(nxt,font,size)>width:out.append(cur);cur=word
        else:cur=nxt
    if cur:out.append(cur)
    return out
def fmtval(value,sig,fmt,mapping):
    if value is None:return 'X'
    if fmt=='signed' and value>=(1<<(sig.width-1)):value-=1<<sig.width
    if mapping:return mapping.get(value,str(value))
    if fmt=='hex':return f'{value:0{math.ceil(sig.width/4)}X}'
    return str(value)

def figure(case,index):
    rows=case['rows'];n=len(rows);W=1200;H=211+n*35;S=Scene(W,H);left=238;right=1172;top=116;bottom=top+n*35
    lo,hi=case['lo'],case['hi'];v=case['v'];X=lambda t:left+(t-lo)*(right-left)/(hi-lo)
    S.rect(0,0,W,H,'#FFFFFF');S.rect(0,0,W,65,NAVY)
    S.text(25,29,f'{index:02d}  {case["title"]}',23,'#FFFFFF',True)
    S.text(25,52,case['note'],14,'#D8E7F5')
    S.text(25,89,'Tín hiệu / giá trị',15,MUTED,True)
    unit=1000 if hi-lo<3000000 else 1000000;unitname='ns' if unit==1000 else 'µs'
    for k in range(7):
        t=lo+(hi-lo)*k/6;x=X(t);S.line(x,top-12,x,bottom,GRID,.8)
        S.text(x,top-19,f'{t/unit:,.2f}'.replace(',',' '),13,MUTED,anchor='middle')
    S.text(right,83,f'Thời gian tuyệt đối ({unitname})',13,MUTED,anchor='end')
    # Broad phase bands help distinguish long calculations in the overview.
    palette=['#EAF3FF','#F0EDFB','#E6F5F4','#FFF3E0','#EAF3FF','#F0EDFB','#E6F5F4']
    for bi,(a,b,label) in enumerate(case['bands']):
        a=max(lo,a);b=min(hi,b)
        if b>a:
            S.rect(X(a),top-10,X(b)-X(a),bottom-top+10,palette[bi%len(palette)])
            if X(b)-X(a)>45:S.text((X(a)+X(b))/2,top-2,label,12,MUTED,True,'middle')
    row_y={}
    for ri,item in enumerate(rows):
        sig=item['sig'] if isinstance(item['sig'],Signal) else v.get(item['sig']);yc=top+ri*35+17;row_y[item['sig'].name if isinstance(item['sig'],Signal) else item['sig']]=yc
        S.line(20,yc+17,right,yc+17,GRID,.6);S.text(23,yc+5,item['label'],15,INK,False)
        changes=[(lo,sig.at(lo))]+[(t,a) for t,a in sig.changes(lo+1,hi) if t>lo]+[(hi,None)]
        if sig.width==1:
            prev=None
            for (t,value),(end,_) in zip(changes,changes[1:]):
                x1,x2=X(t),X(end);yy=yc-8 if value==1 else yc+8
                if value is None:S.rect(x1,yc-9,max(.3,x2-x1),18,'#FDE9E9');S.text((x1+x2)/2,yc+5,'X',12,'#B52B2B',anchor='middle') if x2-x1>25 else None;prev=None;continue
                if prev is not None:S.line(x1,prev,x1,yy,BLUE,1.5)
                S.line(x1,yy,x2,yy,BLUE,1.6);prev=yy
        else:
            seg=list(zip(changes,changes[1:]));j=0
            while j<len(seg):
                (t,value),(end,_)=seg[j];x1,x2=X(t),X(end);ww=x2-x1;j+=1
                if ww<2:
                    # Collapse subpixel bus transitions into a visible activity band,
                    # without inventing or dropping their occupied time interval.
                    while j<len(seg) and X(seg[j][1][0])-X(seg[j][0][0])<2:
                        x2=X(seg[j][1][0]);j+=1
                    S.rect(x1,yc-9,max(.3,x2-x1),18,'#C9DEF3',BLUE,.7)
                    if x2-x1>120:S.text((x1+x2)/2,yc+4,'biến đổi nhanh',12,MUTED,anchor='middle')
                    continue
                fill='#EAF3FF' if value is not None else '#FDE9E9';edge=BLUE if value is not None else '#B52B2B';bevel=min(4,ww/3)
                S.polygon([(x1,yc),(x1+bevel,yc-9),(x2-bevel,yc-9),(x2,yc),(x2-bevel,yc+9),(x1+bevel,yc+9)],fill,edge)
                txt=fmtval(value,sig,item['fmt'],item['mapping'])
                if pdfmetrics.stringWidth(txt,'Arial',13)+12<ww:S.text((x1+x2)/2,yc+4.5,txt,13,INK,anchor='middle')
    for mi,(t,key,head,sub) in enumerate(case['marks']):
        xx=X(t);yy=row_y.get(key,top+17);S.line(xx,top-7,xx,bottom,ORANGE,1,[3,3]);S.circle(xx,yy,10);S.text(xx,yy+4,str(mi+1),12,'#FFFFFF',True,'middle')
        x=24+mi*294;y=bottom+26;S.circle(x+10,y+1,9);S.text(x+10,y+5,str(mi+1),11,'#FFFFFF',True,'middle')
        textlines=wrap(head,256,'ArialBold',14)+wrap(sub,256,'Arial',13)
        for li,line in enumerate(textlines[:3]):S.text(x+27,y+5+li*17,line,14 if li==0 else 13,INK,li==0)
    S.text(24,H-12,f'XSim 2019.1 | {case["name"]}.vcd | Giá trị/thời gian lấy từ VCD; vùng tô đặc biểu thị chuyển nhanh.',11,MUTED)
    out=R/'hinh_chu_thich'/f'{index:02d}_{case["name"]}';renderPDF.drawToFile(S.d,str(out.with_suffix('.pdf')));renderSVG.drawToFile(S.d,str(out.with_suffix('.svg')))
    subprocess.run([str(POPPLER),'-singlefile','-scale-to','2400','-png',str(out.with_suffix('.pdf')),str(out)],check=True,capture_output=True)
    return out

def native_figure():
    import base64,xml.etree.ElementTree as ET
    original=R.parent/'CNN_FULL_VIVADO.png'
    S=Scene(1600,1184);S.rect(0,0,1600,1184,'#FFFFFF');S.rect(0,0,1600,90,NAVY)
    S.text(26,38,'Ảnh Vivado gốc có đánh dấu các vị trí cần thuyết minh',27,'#FFFFFF',True)
    S.text(26,68,'Ảnh nền giữ nguyên; chú thích vector bổ sung. Các hình chi tiết tiếp theo lấy đúng dữ liệu VCD.',18,'#D8E7F5')
    S.d.add(GImage(0,1184-90-954,1600,954,path=str(original)))
    points=[(269,334,'Vùng nạp ảnh','chunks / load_busy'),(558,313,'Chuyển sang Conv2','active_layer từ 0 sang 1'),(890,516,'Xuất điểm lớp','valid cho phép đọc logit'),(899,606,'Hoàn tất mẫu đầu','done=1; đọc pred')]
    for i,(x,y,title,sub) in enumerate(points,1):
        S.circle(x,y+90,13);S.text(x,y+95,str(i),15,'#FFFFFF',True,'middle')
        xx=25+(i-1)*395;yy=1081;S.circle(xx+13,yy,12);S.text(xx+13,yy+5,str(i),15,'#FFFFFF',True,'middle')
        S.text(xx+34,yy+5,title,19,INK,True);S.text(xx+34,yy+32,sub,16,MUTED)
    S.text(26,1162,'Các nhãn 1–4 ở ảnh gốc là vị trí quan sát. Độ trễ và giá trị chi tiết phải đọc bằng con trỏ hoặc từ dữ liệu VCD.',16,MUTED)
    out=R/'hinh_chu_thich/00_VIVADO_CNN_anh_goc_danh_dau';renderPDF.drawToFile(S.d,str(out.with_suffix('.pdf')));renderSVG.drawToFile(S.d,str(out.with_suffix('.svg')))
    tree=ET.parse(out.with_suffix('.svg'))
    for elem in tree.iter():
        if elem.tag.endswith('image'):
            elem.set('{http://www.w3.org/1999/xlink}href','data:image/png;base64,'+base64.b64encode(original.read_bytes()).decode())
    tree.write(out.with_suffix('.svg'),encoding='utf-8',xml_declaration=True)
    subprocess.run([str(POPPLER),'-singlefile','-scale-to','2400','-png',str(out.with_suffix('.pdf')),str(out)],check=True,capture_output=True)
    return out

PAGE=landscape(A4)
BODY=ParagraphStyle('body',fontName='Arial',fontSize=10.5,leading=14.2,textColor=col(INK),spaceAfter=6)
def para(c,text,x,y,width,style=BODY):
    p=Paragraph(html.escape(text).replace('\n','<br/>'),style);w,h=p.wrap(width,1000);p.drawOn(c,x,y-h);return y-h-7
def footer(c,page):
    w,h=PAGE;c.setStrokeColor(col(GRID));c.line(25,24,w-25,24);c.setFont('Arial',8);c.setFillColor(col(MUTED));c.drawString(25,13,'LeNet INT8 8 nhánh MAC | XSim 2019.1 | Giải thích waveform phục vụ báo cáo đồ án');c.drawRightString(w-25,13,str(page))
def heading(c,title,subtitle=None):
    w,h=PAGE;c.setFillColor(col(NAVY));c.setFont('ArialBold',20);c.drawString(25,h-34,title)
    if subtitle:c.setFont('Arial',10);c.setFillColor(col(MUTED));c.drawString(25,h-52,subtitle)
    return h-69
def report(C,files,native):
    out=R/'output/pdf/GIAI_THICH_WAVEFORM_LENET_FPGA.pdf';c=canvas.Canvas(str(out),pagesize=PAGE);c.setTitle('Giải thích và đánh dấu waveform LeNet FPGA');w,h=PAGE;page=1
    y=heading(c,'Giải thích và đánh dấu waveform LeNet FPGA','Tài liệu thuyết minh cho bản RTL LeNet-K3 INT8 6/16/120/84/30 đang được kiểm tra')
    for p in [
      'Tài liệu gồm 11 hình waveform có đánh số và lời thuyết minh, dựng trực tiếp từ dữ liệu VCD xuất bởi Vivado XSim. Bạn có thể chèn các tệp PNG vào báo cáo hoặc dùng SVG để chỉnh vị trí chú thích. Các điểm số, mốc thời gian và chuỗi trạng thái được lấy từ mô phỏng; hình không tự thêm hay sửa giá trị tín hiệu.',
      'Bản RTL này dùng tích chập 3×3 trực tiếp, Tanh LUT và Average Pooling 2×2. Max Pool là bài tham chiếu tách riêng. Các tên inputtransform và kernel_transform lần lượt chỉ khâu chuyển U8→INT8/nạp ảnh và bố trí trọng số theo tám lane; chưa có biến đổi Winograd.',
      'Kết quả xác minh: 27 mẫu CNN, 206.280 giá trị trung gian/đầu ra, 21.168 pixel INT8, 810 logit và 27 digest khớp tham chiếu. Bài UART nhận 16 gói ký tự hợp lệ và từ chối một gói sai CRC. Đây là bằng chứng tương đương số học; không được gọi là độ chính xác nhận diện biển thực tế 100%.',
      'Lõi CNN mất 50.910 chu kỳ tại 50 MHz, tương đương 1.018,20 µs cho một ký tự. Bộ đếm phản hồi UART bao gồm thêm chu kỳ điều khiển nên trả 50.914. Tốc độ cả hệ thống còn phụ thuộc đọc SD, giải mã JPEG, tiền xử lý, truyền nhận và hậu xử lý.'
    ]:y=para(c,p,25,y,w-50)
    y-=6;c.setFillColor(col(NAVY));c.setFont('ArialBold',13);c.drawString(25,y,'Thứ tự trình bày đề xuất');y-=20
    for i,a in enumerate(C,1):c.setFont('Arial',10);c.setFillColor(col(INK));c.drawString(35,y,f'{i:02d}  {a["title"]}');y-=17
    footer(c,page);c.showPage();page+=1
    y=heading(c,'Quy tắc đọc waveform','Đọc từ thời gian, điều kiện valid, giá trị dữ liệu rồi mới kết luận đúng sai')
    sections=[('Trục thời gian và clock','Các hình chi tiết dùng ns, các hình dài dùng µs. Đó là thời gian mô phỏng tuyệt đối, không phải thời gian chờ trên máy tính. Clock 50 MHz có chu kỳ 20 ns. Độ trễ một khối = thời điểm kết thúc trừ thời điểm bắt đầu; số chu kỳ = độ trễ/20 ns.'),
      ('Đường một bit và bus nhiều bit','Đường một bit dùng mức thấp/cao cho 0/1. Bus nhiều bit được vẽ bằng ô mang giá trị. Vùng thay đổi quá nhanh được giữ nguyên các cạnh nhưng không ghi chồng chữ. X màu đỏ nghĩa là chưa xác định; dữ liệu chỉ được dùng khi điều kiện valid hoặc state tương ứng cho phép.'),
      ('Số có dấu và mã hex','Tài liệu vẽ pixel, trọng số, bộ tích lũy và logit dưới dạng thập phân có dấu khi phù hợp. Ví dụ FFh trên INT8 là −1, không phải 255. Mã hex dài ở từ ROM và cửa sổ chỉ là cách hiển thị nhiều byte, không phải một giá trị xác suất.'),
      ('Đánh số màu cam','Mỗi hình có bốn dấu đánh số. Đường nét đứt chỉ thời điểm; vòng tròn đặt vào hàng tín hiệu cần giải thích. Phần chú thích dưới hình nói việc gì xảy ra tại dấu đó. Hãy trình bày theo thứ tự 1→4, rồi nêu tiêu chí đã kiểm tra.'),
      ('Điều kiện kết quả hợp lệ','Không lấy pred khi done=0; không lấy logit khi logit_valid=0. Chỉ coi activated_value là dữ liệu ghi khi state=SAVE và output_id nằm trong số kênh hợp lệ. Ký tự được nhận không đồng nghĩa cả biển được nhận; plate_accepted chỉ hoàn tất tại vị trí cuối.'),
      ('Điểm mô hình và độ chính xác','Logit là điểm số signed INT32. Q15/32768 cho độ tin cậy biểu diễn bởi bộ hậu xử lý. Độ chính xác của tập kiểm thử = số dự đoán đúng/số mẫu có nhãn, là một phép thống kê khác. Hai khái niệm này không được dùng thay nhau.')]
    for title,text in sections:
        c.setFont('ArialBold',12);c.setFillColor(col(NAVY));c.drawString(25,y,title);y-=17;y=para(c,text,25,y,w-50)-5
    footer(c,page);c.showPage();page+=1
    y=heading(c,'Vị trí cần đánh dấu trên ảnh Vivado gốc','Bốn điểm quan sát trên mẫu suy luận đầu tiên; dữ liệu waveform được giữ nguyên')
    from PIL import Image
    im=Image.open(native.with_suffix('.png'));iw,ih=im.size;fw=w-50;fh=fw*ih/iw
    if fh>420:fw*=420/fh;fh=420
    c.drawImage(str(native.with_suffix('.png')),25,y-fh,width=fw,height=fh);y-=fh+9
    side_x=25+fw+18;side_y=h-77;side_w=w-side_x-25
    for label,text in [('1  Nạp đầu vào','Quan sát chunks và load_busy. Mỗi ảnh cần đủ 49 khối ×16 pixel.'),('2  Sang Conv2','active_layer đổi 0→1 sau khi hoàn thành Conv1 và Pool1.'),('3  Logit hợp lệ','Chỉ đọc điểm của lớp tại các chu kỳ valid=1.'),('4  Hoàn thành','done=1 xác nhận pred. Mốc đang đánh dấu thuộc mẫu đầu tiên.')]:
        c.setFont('ArialBold',11);c.setFillColor(col(NAVY));c.drawString(side_x,side_y,label);side_y-=17
        side_y=para(c,text,side_x,side_y,side_w)-14
    y=para(c,'Trong Vivado, một số bus đang hiển thị hex và các đoạn chuyển nhanh được nén theo mức phóng. Các hình phía sau phóng từng khối và biểu diễn số có dấu/thập phân khi cần, để bạn giải thích rõ phép toán. Việc đổi cách hiển thị không thay đổi bit dữ liệu.',25,y,w-50)
    footer(c,page);c.showPage();page+=1
    for idx,(a,f) in enumerate(zip(C,files),1):
        y=heading(c,f'{idx:02d}  {a["title"]}',a['note'])
        from PIL import Image
        im=Image.open(f.with_suffix('.png'));iw,ih=im.size;fw=w-50;fh=fw*ih/iw
        if fh>340:fw*=340/fh;fh=340
        c.drawImage(str(f.with_suffix('.png')),25,y-fh,width=fw,height=fh);y-=fh+9
        c.setFont('ArialBold',11);c.setFillColor(col(NAVY));c.drawString(25,y,'Cách giải thích khi báo cáo');y-=15
        y=para(c,a['speech'],25,y,w-50)
        y=para(c,'Đối chiếu: '+a['checks'],25,y,w-50,ParagraphStyle('small',parent=BODY,fontSize=9.2,leading=12))
        assert y>29,(a['name'],y)
        footer(c,page);c.showPage();page+=1
    y=heading(c,'Ý nghĩa tín hiệu và các câu hỏi thường gặp','Phần bổ sung cho trao đổi kỹ thuật với giảng viên')
    for title,text in [('Mã active_layer','0=Conv1; 1=Conv2; 2=FC1; 3=FC2; 4=FC3. Pool1 và Pool2 được phân biệt bằng state gộp, không có active_layer riêng.'),('Mã state của lõi','0 IDLE; 1 LOAD; 2 INIT; 3 BIAS; 4 PRIME; 5 MAC; 6 SAVE; 7 ADVANCE; 8 POOL_READ; 9 POOL_ACC; 10 POOL_WRITE; 11 FINISH.'),('Mã control_state ở hình hậu xử lý','6/7 đọc/chốt bảng exp; 8 khởi tạo chuẩn hóa; 9 chia tuần tự 32 bước; 10 chốt Q15; 11 chọn bin; 12/13 đọc metadata; 14/15 đọc và nhân hiệu chỉnh; 17 cộng; 18 xếp hạng; 16 chốt quyết định.'),('Vì sao issued_tap và consumed_tap khác nhau','Bộ nhớ đọc đồng bộ có độ trễ. issued_tap là mẫu đang được yêu cầu; consumed_tap đếm mẫu đã tới ngõ vào MAC. Không được buộc hai giá trị luôn bằng nhau.'),('Vì sao 6 kênh đầu vào nhưng 16 kênh đầu ra','Mỗi kernel Conv2 có 6×3×3 trọng số và trộn cả sáu kênh đầu vào. Có 16 bộ kernel như vậy. Tám lane xử lý theo hai nhóm để tạo đủ 16 kênh.'),('Vì sao pred=4 chưa chắc đã được nhận','Argmax luôn có thể chọn lớp lớn nhất kể cả khi ảnh khó đọc. Bộ hậu xử lý còn kiểm tra độ tin cậy, khoảng cách Top1-Top2, support khi đổi lớp và ràng buộc vị trí. Có thể từ chối dù đã có pred.'),('Ngưỡng nhận và ví dụ Top 3','Ngưỡng Top1 là Q15≥23.593, chênh Top1-Top2≥9.831. Nếu lớp sau hiệu chỉnh khác raw_class thì support phải ≥20. Ví dụ 4/0/1 có Q15 32.151/21/21 tương ứng khoảng 98,1171%/0,0641%/0,0641%; tổng Top-3 không nhất thiết bằng 100%.'),('Vì sao mô phỏng khớp vẫn có thể đọc sai ảnh thật','Mô phỏng này kiểm tra phần cứng thực hiện đúng phép tính của mô hình số nguyên. Khả năng đọc ảnh thật phụ thuộc dữ liệu train/test, cắt ký tự, nét ảnh và độ khác biệt miền dữ liệu. Ngoài ra, mô phỏng RTL chức năng chưa chứng minh timing sau định tuyến.')]:
        c.setFont('ArialBold',11);c.setFillColor(col(NAVY));c.drawString(25,y,title);y-=16;y=para(c,text,25,y,w-50)-3
    assert y>29,y
    footer(c,page);c.showPage();c.save();return out

def web(C,files,native):
    chunks=['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Giải thích waveform LeNet FPGA</title><style>body{font:17px/1.65 Arial,sans-serif;color:#23364d;max-width:1250px;margin:35px auto;padding:0 28px}h1,h2,h3{color:#142e4c}section{border-top:1px solid #cbd8e4;padding:25px 0;break-inside:avoid}img{width:100%;height:auto}.note{background:#fff4e6;padding:12px 18px;border-left:4px solid #c85b12}.say{background:#edf4fb;padding:16px}nav a{display:inline-block;margin:4px 10px}code{font-size:.9em}p{margin:.7em 0}</style><h1>Giải thích và đánh dấu waveform LeNet FPGA</h1><p>Các hình bên dưới được dựng từ dữ liệu VCD thực của Vivado XSim, giữ nguyên giá trị và thời gian mô phỏng. Mỗi hình có bốn mốc đánh số, diễn giải chi tiết và lời thuyết minh.</p><p class="note">RTL hiện tại dùng Average Pool và tích chập trực tiếp. Max Pool là bài tham chiếu; các mục transform chưa phải Winograd. Bit-accurate không đồng nghĩa độ chính xác đọc biển thực tế.</p><nav>']
    for i,a in enumerate(C,1):chunks.append(f'<a href="#{a["name"]}">{i:02d}. {html.escape(a["title"])}</a>')
    chunks.append('</nav><section><h2>Ảnh Vivado gốc có đánh dấu</h2><img src="hinh_chu_thich/'+native.name+'.svg" alt="Ảnh Vivado gốc có bốn vị trí đánh dấu"></section>')
    for i,(a,f) in enumerate(zip(C,files),1):
        chunks.append(f'<section id="{a["name"]}"><h2>{i:02d}. {html.escape(a["title"])}</h2><p>{html.escape(a["note"])}</p><img src="hinh_chu_thich/{f.name}.svg" alt="Waveform có đánh số"><h3>Đọc các mốc trên hình</h3><ol>')
        for _,_,head,sub in a['marks']:chunks.append(f'<li><b>{html.escape(head)}</b>: {html.escape(sub)}</li>')
        chunks.append('</ol>')
        for s in a['explain']:chunks.append('<p>'+html.escape(s)+'</p>')
        chunks.append('<h3>Đoạn thuyết minh có thể sử dụng</h3><p class="say">'+html.escape(a['speech'])+'</p><p><b>Đối chiếu:</b> '+html.escape(a['checks'])+'</p></section>')
    chunks.append('</html>');(R/'GIAI_THICH_WAVEFORM.html').write_text('\n'.join(chunks),encoding='utf-8')

def main():
    (R/'hinh_chu_thich').mkdir(exist_ok=True);(R/'output/pdf').mkdir(parents=True,exist_ok=True)
    C=cases();files=[];native=native_figure()
    for i,a in enumerate(C,1):files.append(figure(a,i));print('Figure',i,a['name'],flush=True)
    pdf=report(C,files,native);web(C,files,native)
    meta=[{k:v for k,v in a.items() if k not in ('v','rows')} for a in C]
    (R/'noi_dung_chu_thich.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    archive=R/'BO_HINH_VA_THUYET_MINH_WAVEFORM.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in [pdf,R/'GIAI_THICH_WAVEFORM.html',R/'noi_dung_chu_thich.json']+list((R/'hinh_chu_thich').glob('*')):z.write(p,p.relative_to(R))
    print(json.dumps({'figures':len(C),'pdf':str(pdf),'zip':str(archive)},ensure_ascii=False))
if __name__=='__main__':main()
