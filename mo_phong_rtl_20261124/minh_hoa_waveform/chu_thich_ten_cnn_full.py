from pathlib import Path
from PIL import Image
import base64
import xml.etree.ElementTree as ET

source=Path(r'C:\Users\OS\AppData\Local\Temp\codex-clipboard-670af2f7-acc4-49b8-9adf-e92a4436b509.png')
out=Path(__file__).with_name('cnn_full_chu_thich_ngan_ten_tin_hieu.drawio')
w,h=Image.open(source).size
root=ET.Element('mxfile',host='app.diagrams.net')
page=ET.SubElement(root,'diagram',name='CNN full - chú thích tên')
model=ET.SubElement(page,'mxGraphModel',dx=str(w),dy=str(h),page='1',pageWidth=str(w),pageHeight=str(h),background='#ffffff')
cells=ET.SubElement(model,'root');ET.SubElement(cells,'mxCell',id='0');ET.SubElement(cells,'mxCell',id='1',parent='0')

def vertex(id,value,style,x,y,width,height):
 c=ET.SubElement(cells,'mxCell',id=id,value=value,style=style,vertex='1',parent='1')
 ET.SubElement(c,'mxGeometry',x=str(x),y=str(y),width=str(width),height=str(height),**{'as':'geometry'})

encoded=base64.b64encode(source.read_bytes()).decode('ascii')
vertex('original_screenshot','','shape=image;aspect=fixed;imageAspect=0;image=data:image/png,'+encoded+';',0,0,w,h)
rows=[
 ('clk',127,'Clock 50 MHz','#d18b00'),
 ('sample',150,'Chỉ số mẫu','#c55821'),
 ('scheduler',172,'Trạng thái FSM','#7950a8'),
 ('layer',194,'Tầng đang xử lý','#087fa5'),
 ('chunks',217,'Số chunk đã nạp','#b76a0b'),
 ('load',239,'Đang nạp chunk','#008b9b'),
 ('input',262,'Dữ liệu vào MAC','#247ac4'),
 ('group',284,'Nhóm đầu ra','#bd5a19'),
 ('active',307,'Chỉ số đầu ra','#b76a0b'),
 ('activated',329,'Đầu ra Tanh LUT','#8a4bb4'),
 ('sum',351,'Tổng pooling','#ca7900'),
 ('pool',374,'Kết quả pooling','#008a5a'),
 ('valid',397,'Logit hợp lệ','#098151'),
 ('idx',419,'Chỉ số lớp','#1676b5'),
 ('logit',442,'Điểm lớp INT32','#b35656'),
 ('pred',465,'Lớp dự đoán','#914caf'),
 ('done',487,'Hoàn tất mẫu','#087e59'),
 ('cycles',510,'Số chu kỳ lõi','#bc6e0b'),
 ('checked',532,'TB: giá trị kiểm','#2c7d9b'),
 ('loaded',555,'TB: pixel đã nạp','#328857')]
for id,y,label,color in rows:
 vertex('outline_'+id,'','rounded=0;fillColor=none;strokeColor='+color+';strokeWidth=1.3;',20,y-9,150,18)
 vertex('label_'+id,label,'rounded=0;whiteSpace=wrap;html=0;fillColor='+color+';strokeColor='+color+';fontColor=#ffffff;fontFamily=Arial;fontSize=11;fontStyle=1;align=center;verticalAlign=middle;',197,y-9,137,18)
 c=ET.SubElement(cells,'mxCell',id='arrow_'+id,edge='1',parent='1',style='edgeStyle=none;strokeColor='+color+';strokeWidth=1.4;endArrow=block;endFill=1;')
 g=ET.SubElement(c,'mxGeometry',relative='1',**{'as':'geometry'})
 ET.SubElement(g,'mxPoint',x='197',y=str(y),**{'as':'sourcePoint'})
 ET.SubElement(g,'mxPoint',x='170',y=str(y),**{'as':'targetPoint'})

ET.ElementTree(root).write(out,encoding='utf-8',xml_declaration=True)
print(out)
