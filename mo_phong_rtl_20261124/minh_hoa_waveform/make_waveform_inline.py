from __future__ import annotations

import base64
import html
import io
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_vivado_screenshot_diagrams as common

HERE = Path(__file__).resolve().parent
RAW = HERE / 'screenshots_raw_vivado'
OUT = HERE / 'waveform_chu_thich_truc_tiep'
FONT = 'C:/Windows/Fonts/arial.ttf'
BOLD = 'C:/Windows/Fonts/arialbd.ttf'
COLORS = ['#ffe550', '#00dff3', '#f07dfa', '#63ed86']


def wrap(draw, text, f, width):
    result, line = [], ''
    for word in text.split():
        test = (line + ' ' + word).strip()
        if line and draw.textlength(test, font=f) > width:
            result.append(line)
            line = word
        else:
            line = test
    if line:
        result.append(line)
    return result


def time_str(ps):
    return f'{ps / 1_000_000:,.3f} µs'


def arrow(draw, x0, y0, x1, y1, color):
    draw.line((x0, y0, x1, y1), fill=color, width=2)
    angle = math.atan2(y1-y0, x1-x0)
    size = 11
    pts = [(x1,y1), (x1-size*math.cos(angle-0.48), y1-size*math.sin(angle-0.48)),
           (x1-size*math.cos(angle+0.48), y1-size*math.sin(angle+0.48))]
    draw.polygon(pts, fill=color)


def revised(item):
    item = dict(item)
    item['marks'] = [m.copy() for m in item['marks']]
    if item['name'] in ('cnn_full_simulation', 'fc23_argmax_simulation'):
        idx = 2 if item['name'] == 'cnn_full_simulation' else 1
        item['marks'][idx][0] = 1_032_250_000
        item['marks'][idx][2] = 'FC3 phát logit đầu tiên'
        item['marks'][idx][3] = 'Đọc logit khi valid = 1'
    if item['name'] == 'post_processing_simulation':
        item['marks'][2][0] = 3_955_890_000
        item['marks'][3][0] = 3_956_210_000
    if item['name'] == 'input_conv2_6_tile_simulation':
        item['marks'][3] = [487_530_000, 'dut/issued_tap', 'Phát tap cuối', 'Tap 53 trong tổng 54 tap']
    return item


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = json.loads((HERE/'noi_dung_chu_thich.json').read_text(encoding='utf8'))
    items = [revised(i) for i in items if i['name'] in common.SCREENSHOTS]
    details = common.create_detail_configs()
    guide = ['# Waveform Vivado với chú thích trực tiếp\n\n',
             'Mũi tên và khung màu đặt trên ảnh chụp Vivado. Các chú thích mô tả những mốc của bài mô phỏng tương ứng.\n\n']
    for item in items:
        name = item['name']
        configs = details.get(name, common.WAVE_CONFIGS / f'{name}.wcfg')
        input_detail = RAW / 'inputtransform_simulation_detail.jpg'
        if name == 'inputtransform_simulation' and input_detail.exists():
            configs = common.WAVE_CONFIGS / 'inputtransform_simulation_detail.wcfg'
        signals, t0, t1 = common.load_wave_config(configs)
        maxfile = RAW / f'{name}_maximized.jpg'
        if name == 'scheduler_simulation' and not maxfile.exists():
            maxfile = RAW / 'scheduler_maximized.jpg'
        maximized = maxfile.exists()
        source = maxfile if maximized else (input_detail if name == 'inputtransform_simulation' and input_detail.exists() else RAW/common.SCREENSHOTS[name])
        im = Image.open(source).convert('RGB')
        left, top, right = (27,120,1575) if maximized else (732,120,1575)
        if maximized:
            # Find the persistent white column dividers, whose positions depend on the WCFG.
            dividers = [x for x in range(100, 1000) if all(min(im.getpixel((x,y))) > 185 for y in (255,280,305,330,355,380,405,430,455,480))]
            if not dividers:
                raise RuntimeError(f'Cannot locate signal/value divider in {source}')
            plot_left_abs = max(dividers) + 1
            divider_groups = []
            for x in dividers:
                if not divider_groups or x > divider_groups[-1][-1] + 1:
                    divider_groups.append([x])
                else:
                    divider_groups[-1].append(x)
            name_right_abs = min(divider_groups[-2]) if len(divider_groups) >= 2 else plot_left_abs-80
        else:
            plot_left_abs = 946
            name_right_abs = 861
        y_last = 252 + 22.35*(len(signals)-1)
        if not maximized:
            y_last = min(y_last, 620)
        # Retain a shallow black strip for labels and crop the rest of the blank pane.
        label_top = int(y_last + 38)
        bottom = label_top + 88
        source_bottom = min(bottom, 887 if maximized else 650)
        cropped_source = im.crop((left,top,right,source_bottom))
        crop = Image.new('RGB', (right-left,bottom-top), 'black')
        crop.paste(cropped_source, (0,0))
        scale = 1700/crop.width
        canvas = crop.resize((1700, round(crop.height*scale)), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(canvas)
        plot_x = (plot_left_abs-left)*scale
        # The WCFG span covers 613 px before panel maximization. Maximization reveals more time.
        px_per_fs = 613*scale/(t1-t0)
        if maximized and name == 'cnn_full_simulation':
            # Zoomed in Vivado after opening the saved WCFG: actual ticks are
            # 100 µs apart and 100 screen pixels apart in this capture.
            px_per_fs = scale / 1_000_000_000
        yrow = lambda idx: (252+22.35*idx-top)*scale
        ylabels = (label_top-top)*scale
        ftitle = ImageFont.truetype(BOLD, max(17, round(11*scale)))
        fdetail = ImageFont.truetype(FONT, max(14, round(9*scale)))
        cell = (canvas.width-plot_x-12)/4
        svg_parts=[]
        guide.append(f'## {item["title"]}\n\n![{item["title"]}]({name}.png)\n\n')
        if name in common.SCOPE_NOTES:
            guide.append(f'> {common.SCOPE_NOTES[name]}\n\n')
        for k,(time_ps, sig, title, detail) in enumerate(item['marks']):
            color=COLORS[k]
            row=common.row_index(signals,sig)
            yy=yrow(row)
            x=(plot_left_abs-left)*scale+(time_ps*1000-t0)*px_per_fs
            # Thin colored frame identifies the matching name, like the reference.
            box_l=8*scale
            box_r=(name_right_abs-left-3)*scale
            draw.rectangle((box_l,yy-10*scale,box_r,yy+10*scale),outline=color,width=2)
            cx=plot_x+(k+0.5)*cell
            anchor_y=ylabels+4
            arrow(draw,cx,anchor_y,x,yy,color)
            draw.ellipse((x-5,yy-5,x+5,yy+5), fill=color, outline='black',width=1)
            lines=wrap(draw,title,ftitle,cell-12)[:2]
            for j,line in enumerate(lines):
                draw.text((cx-draw.textlength(line,font=ftitle)/2,ylabels+6+j*(ftitle.size+2)),line,font=ftitle,fill=color,stroke_width=2,stroke_fill='black')
            detail_lines=wrap(draw,detail,fdetail,cell-12)[:2]
            ydetail=ylabels+9+len(lines)*(ftitle.size+2)
            for j,line in enumerate(detail_lines):
                draw.text((cx-draw.textlength(line,font=fdetail)/2,ydetail+j*(fdetail.size+1)),line,font=fdetail,fill=color,stroke_width=2,stroke_fill='black')
            tm=time_str(time_ps)
            ytm=ydetail+len(detail_lines)*(fdetail.size+1)+2
            draw.text((cx-draw.textlength(tm,font=fdetail)/2,ytm),tm,font=fdetail,fill=color,stroke_width=2,stroke_fill='black')
            # The SVG retains image and individually editable graphic elements.
            svg_parts.append(f'<rect x="{box_l}" y="{yy-10*scale}" width="{box_r-box_l}" height="{20*scale}" fill="none" stroke="{color}" stroke-width="2"/>')
            svg_parts.append(f'<line x1="{cx}" y1="{anchor_y}" x2="{x}" y2="{yy}" stroke="{color}" stroke-width="2" marker-end="url(#{k})"/>')
            for j,line in enumerate(lines):
                svg_parts.append(f'<text x="{cx}" y="{ylabels+ftitle.size+6+j*(ftitle.size+2)}" text-anchor="middle" font-weight="bold" font-size="{ftitle.size}" fill="{color}">{html.escape(line)}</text>')
            for j,line in enumerate(detail_lines):
                svg_parts.append(f'<text x="{cx}" y="{ydetail+fdetail.size+j*(fdetail.size+1)}" text-anchor="middle" font-size="{fdetail.size}" fill="{color}">{html.escape(line)}</text>')
            svg_parts.append(f'<text x="{cx}" y="{ytm+fdetail.size}" text-anchor="middle" font-size="{fdetail.size}" fill="{color}">{html.escape(tm)}</text>')
            guide.append(f'{k+1}. **{title}** — `{signals[row]}` tại {tm}. {detail}.\n')
        guide.append('\n')
        for paragraph in item.get('explain', []):
            guide.append(paragraph + '\n\n')
        if item.get('checks'):
            guide.append('**Đối chiếu:** ' + item['checks'] + '\n\n')
        canvas.save(OUT/f'{name}.png', optimize=True)
        base=io.BytesIO(); crop.resize(canvas.size, Image.Resampling.LANCZOS).save(base,format='JPEG',quality=95)
        defs=''.join(f'<marker id="{k}" markerWidth="9" markerHeight="9" refX="8" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="{c}"/></marker>' for k,c in enumerate(COLORS))
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas.width}" height="{canvas.height}" viewBox="0 0 {canvas.width} {canvas.height}"><defs>{defs}</defs><image width="100%" height="100%" href="data:image/jpeg;base64,{base64.b64encode(base.getvalue()).decode()}"/><g font-family="Arial,sans-serif" paint-order="stroke" stroke="black" stroke-width="2" stroke-linejoin="round">'+''.join(svg_parts)+'</g></svg>'
        (OUT/f'{name}.svg').write_text(svg,encoding='utf8')
        print(name, 'maximized' if maximized else 'cropped', canvas.size)
    (OUT/'GIAI_THICH_TUNG_HINH.md').write_text(''.join(guide),encoding='utf8')


if __name__ == '__main__':
    main()
