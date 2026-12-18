from pathlib import Path
import json,hashlib,zipfile
from PIL import Image,ImageOps,ImageDraw,ImageFont
from vcd_data import VCD
R=Path(__file__).resolve().parent
def main():
    v=VCD(R/'vcd/average_pool_current.vcd');t=v.when('scheduler_state',10)
    assert v.get('pool_sum').at(t,True)==480 and v.get('pool_result').at(t,True)==120
    v=VCD(R/'vcd/fc23_argmax_simulation.vcd');t=v.when('done',1)
    assert v.get('pred').at(t)==4 and v.get('dut/best_score').at(t,True)==116235
    v=VCD(R/'vcd/cnn_full_simulation.vcd');delta=v.when('done',1)-v.when('scheduler_state',2)
    assert delta==50910*20000
    v=VCD(R/'vcd/post_processing_simulation.vcd');t=v.when('dut/control_state',16)
    for key,value in [('dut/raw_class',4),('dut/top1_class',4),('dut/top1_probability',32151),('dut/top2_probability',21),('dut/top3_probability',21),('dut/support_q',216),('dut/blend_q',9830),('dut/character_accepted',1),('dut/plate_accepted',0)]:assert v.get(key).at(t)==value,(key,value)
    original=json.loads((R.parent/'results/suite_results.json').read_text())
    for row in original:assert hashlib.sha256((R.parent/row['waveform']).read_bytes()).hexdigest()==row['waveform_sha256']
    assert len(list((R/'hinh_chu_thich').glob('*.png')))==12
    assert len(list((R/'hinh_chu_thich').glob('*.svg')))==12
    pages=sorted((R/'output/pdf').glob('QA_page-*.png'));assert len(pages)==15,len(pages)
    font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',17)
    qa=R/'output/pdf/QA_contacts';qa.mkdir(exist_ok=True)
    for k in range(0,len(pages),4):
        sheet=Image.new('RGB',(1800,1320),'#d8e0e8');d=ImageDraw.Draw(sheet)
        for j,p in enumerate(pages[k:k+4]):
            im=Image.open(p).convert('RGB');im.thumbnail((890,627));x=(j%2)*900+5;y=(j//2)*660+27;sheet.paste(im,(x,y));d.text((x,y-22),f'Trang {k+j+1}',font=font,fill='black')
        sheet.save(qa/f'contact_{k//4+1}.png')
    (R/'KIEM_TRA_CHU_THICH.json').write_text(json.dumps({'numerical_examples_match_vcd':True,'all_11_original_wdb_sha256_unchanged':True,'annotated_figures':12,'detailed_vcd_figures':11,'pdf_pages':15},indent=2))
    readme='''# Bộ hình và thuyết minh waveform

Mở `output/pdf/GIAI_THICH_WAVEFORM_LENET_FPGA.pdf` để đọc tài liệu 15 trang.
Mở `GIAI_THICH_WAVEFORM.html` để xem giải thích chi tiết trong trình duyệt, có liên kết đến từng khối.

`hinh_chu_thich/` chứa 12 bộ hình PNG/SVG/PDF: ảnh Vivado gốc có bốn dấu đánh số, và 11 hình timing chi tiết được dựng trực tiếp từ dữ liệu VCD. PNG có thể chèn vào Word/PowerPoint; SVG giữ phần chữ và đường nét dạng vector để chỉnh tiếp.

Các mốc đánh số màu cam trên từng hình tương ứng lời giải thích bên dưới. Khoảng bus tô đặc biểu thị các chuyển trạng thái quá nhanh ở mức phóng hiện tại, không phải một giá trị hằng. Thời gian và giá trị không bị thay đổi khi dựng hình.

Mô hình hiện tại: LeNet-K3 INT8, 8 nhánh MAC, Average Pooling. Max Pool là bài tham chiếu. Các mục transform chưa phải Winograd. Số liệu khớp RTL/Python không phải độ chính xác biển thật.

Các ví dụ số và SHA-256 của 11 waveform gốc đã kiểm tra trong `KIEM_TRA_CHU_THICH.json`. Tệp VCD nguồn ở thư mục `vcd` của bản làm việc, không cần thiết để mở bộ hình đã đóng gói.
'''
    (R/'HUONG_DAN_SU_DUNG.md').write_text(readme,encoding='utf-8')
    archive=R/'BO_HINH_VA_THUYET_MINH_WAVEFORM.zip'
    with zipfile.ZipFile(archive,'a',zipfile.ZIP_DEFLATED) as z:
        for p in [R/'HUONG_DAN_SU_DUNG.md',R/'KIEM_TRA_CHU_THICH.json']:z.write(p,p.relative_to(R))
    print('PASS: 12 figure sets, 15 PDF pages, numeric annotations verified, original WDBs unchanged.')
if __name__=='__main__':main()
