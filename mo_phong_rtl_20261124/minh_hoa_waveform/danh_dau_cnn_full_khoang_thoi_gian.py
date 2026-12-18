from pathlib import Path
import base64
import xml.etree.ElementTree as E
from PIL import Image

out=Path(__file__).with_name('cnn_full_khoang_thoi_gian_truc_tiep.drawio')
source1=Path(r'C:\Users\OS\AppData\Local\Temp\codex-clipboard-34a2610c-5e24-48f7-ab48-60dde9c05061.png')
source2=Path(r'C:\Users\OS\AppData\Local\Temp\codex-clipboard-bc988219-2f9f-4c07-a562-1b51f655a7f9.png')
doc=E.Element('mxfile',host='app.diagrams.net')
def page(name,w,h):
 d=E.SubElement(doc,'diagram',name=name);m=E.SubElement(d,'mxGraphModel',dx=str(w),dy=str(h),page='1',pageWidth=str(w),pageHeight=str(h),background='#ffffff');r=E.SubElement(m,'root');E.SubElement(r,'mxCell',id='0');E.SubElement(r,'mxCell',id='1',parent='0');return r
def v(r,id,value,x,y,w,h,style):
 c=E.SubElement(r,'mxCell',id=id,value=value,style=style,vertex='1',parent='1');E.SubElement(c,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
def original(r,id,path,x,y,w,h):
 raw=base64.b64encode(path.read_bytes()).decode('ascii');v(r,id,'',x,y,w,h,'shape=image;aspect=fixed;imageAspect=0;image=data:image/png,'+raw+';')
def label(r,id,x,y,w,h,value,color):
 v(r,id,value,x,y,w,h,f'rounded=1;arcSize=10;whiteSpace=wrap;html=0;fillColor=#ffffff;strokeColor={color};strokeWidth=2;fontColor={color};fontFamily=Arial;fontSize=15;fontStyle=1;align=center;verticalAlign=middle;')
def line(r,id,x1,y1,x2,y2,color,arrow=True):
 c=E.SubElement(r,'mxCell',id=id,edge='1',parent='1',style=f'edgeStyle=none;strokeColor={color};strokeWidth=2;endArrow={"block" if arrow else "none"};endFill=1;');g=E.SubElement(c,'mxGeometry',relative='1',**{'as':'geometry'});E.SubElement(g,'mxPoint',x=str(x1),y=str(y1),**{'as':'sourcePoint'});E.SubElement(g,'mxPoint',x=str(x2),y=str(y2),**{'as':'targetPoint'})

# User's annotated 0–28 ms overview; original screenshot is embedded unchanged.
r=page('01 Toan canh 27 mau',1580,860)
s=1.7;ix=20;iy=180
original(r,'overview_goc',source1,ix,iy,896*s,363*s)
v(r,'heading','CNN FULL · THỜI GIAN TOÀN CẢNH',25,10,1000,36,'text;html=0;fontFamily=Arial;fontSize=21;fontStyle=1;fontColor=#1e3f5b;align=left;')
overview=[(40,220,'Mẫu 0\n≈ 0–1,038 ms','#d68c18',0.52),(330,240,'Mẫu 1\n≈ 1,038–2,077 ms','#168d9b',1.56),(700,300,'Mô phỏng 27 ảnh ký tự\n0–28,032 ms','#2b71b5',13.8),(1100,310,'Mẫu 26 kết thúc\n≈ 28,031 ms','#a34c9b',28.0)]
for i,(x,w,t,c,ms) in enumerate(overview):
 label(r,'overview_tag_'+str(i),x,58,w,58,t,c)
 target=ix+(235+23.5*ms)*s
 line(r,'overview_arrow_'+str(i),x+w/2,116,target,iy+68*s,c)
for name,a,b,c in [('sample0',0,1.0382,'#d68c18'),('sample1',1.0382,2.0764,'#168d9b'),('sample26',26.9934,28.0314,'#a34c9b')]:
 x=ix+(235+23.5*a)*s;width=(b-a)*23.5*s
 v(r,'overview_mark_'+name,'',round(x,2),round(iy+71*s,2),round(width,2),round(262*s,2),f'rounded=0;fillColor=none;strokeColor={c};strokeWidth=2;')

# The earlier screenshot is a more detailed view of the same simulation run.
r=page('02 Chi tiet mau 0',1640,1160)
ix=20;iy=170
original(r,'detail_goc',source2,ix,iy,1586,926)
v(r,'detail_heading','CHI TIẾT MẪU 0 · MỐC THỜI GIAN TÍNH THEO ms',25,8,1400,32,'text;html=0;fontFamily=Arial;fontSize=20;fontStyle=1;fontColor=#1e3f5b;align=left;')
stages=[('Nạp',0,.020,'#d68c18'),('Conv1',.020,.304,'#1976bc'),('Pool1',.304,.486,'#228c5a'),('Conv2',.486,.806,'#8c53b2'),('Pool2',.806,.878,'#d86b27'),('FC1',.878,1.001,'#168d9b'),('FC2',1.001,1.031,'#b34c71'),('FC3',1.031,1.038,'#687cb5')]
for i,(name,start,end,color) in enumerate(stages):
 label(r,'stage_label_'+str(i),25+i*200,55,190,68,f'{name}\n{start:.3f} – {end:.3f} ms'.replace('.',','),color)
 # Mark the scheduler/layer signal rows, retaining the original waveform image.
 xx=ix+169+500*start;ww=max(3,500*(end-start))
 v(r,'stage_interval_'+str(i),'',round(xx,2),iy+160,round(ww,2),48,f'rounded=0;fillColor=none;strokeColor={color};strokeWidth=2;')
v(r,'detail_note','Các ô màu đánh dấu khoảng thời gian; Pool được nhận biết thêm bằng scheduler_state.',25,128,1550,28,'text;html=0;fontFamily=Arial;fontSize=14;fontColor=#4c657b;align=left;')
E.ElementTree(doc).write(out,encoding='utf-8',xml_declaration=True)
print(out)
