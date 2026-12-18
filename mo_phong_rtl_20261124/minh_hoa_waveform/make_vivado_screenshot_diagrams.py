from __future__ import annotations

import base64
import html
import io
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = HERE / "screenshots_raw_vivado"
OUT = HERE / "vivado_screenshot_diagram"
WAVE_CONFIGS = ROOT / "waveconfigs"

SCREENSHOTS = {
    "average_pool_current": "average_pool_current.jpg",
    "output_simulation": "output_simulation.jpg",
    "kernel_transform_simulation": "kernel_transform_simulation.jpg",
    "inputtransform_simulation": "inputtransform_simulation.jpg",
    "post_processing_simulation": "post_processing_simulation.jpg",
    "input_conv2_6_tile_simulation": "input_conv2_6_tile_simulation.jpg",
    "output_conv2_2group_simulation": "output_conv2_2group_simulation.jpg",
    "fc23_argmax_simulation": "fc23_argmax_simulation.jpg",
    "cnn_full_simulation": "cnn_full_simulation.jpg",
    "scheduler_simulation": "scheduler_simulation.jpg",
}

DETAIL_ZOOMS_FS = {
    # The original overview compressed the initial scheduler activity into a few pixels.
    "scheduler_simulation": (19_700_000_000, 20_700_000_000),
    # Extend the existing post-processing window to include the final accept decision.
    "post_processing_simulation": (3_930_000_000_000, 3_961_000_000_000),
}

POST_VISIBLE_SIGNALS = {
    "clk",
    "control_state[4:0]",
    "score_valid",
    "score_index[4:0]",
    "score_data[31:0]",
    "class_index[4:0]",
    "exp_sum[20:0]",
    "support_q[15:0]",
    "blend_q[15:0]",
    "adjusted_probability_q[15:0]",
    "top1_class[4:0]",
    "top1_probability[15:0]",
    "character_accepted",
}

PANEL_CROP = (732, 120, 1575, 674)
PLOT_X_LEFT = 214
PLOT_X_RIGHT = 827
ROW_ZERO_Y = 252
ROW_STEP_Y = 22.35
SCALE = 1.36
IMAGE_X = 570
IMAGE_Y = 64
PAGE_WIDTH = 1730
PAGE_HEIGHT = 860
CARD_X = 22
CARD_W = 520
CARD_H = 148
CARD_YS = (91, 259, 427, 595)
COLORS = ("#43d6f4", "#f5c451", "#d989ff", "#78dc9c")

FONT_PATH = Path("C:/Windows/Fonts/arial.ttf")
FONT_BOLD_PATH = Path("C:/Windows/Fonts/arialbd.ttf")

SCOPE_NOTES = {
    "average_pool_current": "Average Pool 2×2 là phép gộp đang được nối trong CNN. Max Pool là mô-đun tham chiếu riêng.",
    "kernel_transform_simulation": "Mục này đóng gói trọng số ROM thành 8 lane × INT8 trong một từ 64 bit; đây không phải Winograd Kernel Transform.",
    "inputtransform_simulation": "Mục này đổi pixel U8 sang INT8 và nạp 49 chunk × 16 pixel; đây không phải Winograd Input Transform.",
    "input_conv2_6_tile_simulation": "‘6 tile’ ở đây là sáu cửa sổ/kênh đầu vào Conv2 được quét trực tiếp, không phải sáu tile Winograd.",
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD_PATH if bold else FONT_PATH
    return ImageFont.truetype(str(path), size=size)


def normalized_signal(name: str) -> str:
    return re.sub(r"\[.*?\]", "", name.split("/")[-1])


def create_detail_configs() -> dict[str, Path]:
    result: dict[str, Path] = {}
    for name, (start_fs, end_fs) in DETAIL_ZOOMS_FS.items():
        source = WAVE_CONFIGS / f"{name}.wcfg"
        target = WAVE_CONFIGS / f"{name}_detail.wcfg"
        root = ET.parse(source).getroot()
        zoom = root.find("zoom_setting")
        if zoom is None:
            raise RuntimeError(f"Missing zoom_setting in {source}")
        zoom.find("ZoomStartTime").set("time", f"{start_fs}fs")
        zoom.find("ZoomEndTime").set("time", f"{end_fs}fs")
        if name == "post_processing_simulation":
            for obj in list(root.findall("wvobject")):
                short = obj.find("obj_property[@name='ElementShortName']")
                if short is None or short.text not in POST_VISIBLE_SIGNALS:
                    root.remove(obj)
            root.find("WVObjectSize").set("size", str(len(root.findall("wvobject"))))
        ET.indent(root, space="   ")
        ET.ElementTree(root).write(target, encoding="UTF-8", xml_declaration=True)
        result[name] = target
    return result


def load_wave_config(path: Path) -> tuple[list[str], int, int]:
    root = ET.parse(path).getroot()
    zoom = root.find("zoom_setting")
    start = int(zoom.find("ZoomStartTime").get("time").removesuffix("fs"))
    end = int(zoom.find("ZoomEndTime").get("time").removesuffix("fs"))
    signals = []
    for obj in root.findall("wvobject"):
        short = obj.find("obj_property[@name='ElementShortName']")
        signals.append(short.text if short is not None else obj.attrib.get("fp_name", "?"))
    return signals, start, end


def wrap_by_width(draw: ImageDraw.ImageDraw, text: str, used_font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if current and draw.textlength(trial, font=used_font) > max_width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines or [""]


def format_us(time_fs: int) -> str:
    value = time_fs / 1_000_000_000
    return f"{value:,.3f} µs"


def row_index(signals: list[str], marked: str) -> int:
    target = normalized_signal(marked)
    for index, signal in enumerate(signals):
        if normalized_signal(signal) == target:
            return index
    raise RuntimeError(f"Could not find marked signal {marked!r} in wave config: {signals}")


def draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: str, width: int = 3) -> None:
    mid_x = end[0] - 24
    draw.line((start, (mid_x, start[1]), (mid_x, end[1]), end), fill=color, width=width, joint="curve")
    # Filled arrow head at the signal row, just to the left of the signal label.
    x, y = end
    draw.polygon(((x, y), (x - 13, y - 7), (x - 13, y + 7)), fill=color)


def create_svg(path: Path, crop_jpg: bytes, img_w: int, img_h: int, title: str, meta: str, marks: list[dict]) -> None:
    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_WIDTH}" height="{PAGE_HEIGHT}" viewBox="0 0 {PAGE_WIDTH} {PAGE_HEIGHT}">',
        '<rect width="100%" height="100%" fill="#0b1220"/>',
        '<style>text{font-family:Arial,sans-serif;fill:#f5f7fb}.muted{fill:#b7c3d6}</style>',
        f'<text x="24" y="36" font-size="21" font-weight="700">{html.escape(title)}</text>',
        f'<text x="24" y="57" font-size="12" class="muted">{html.escape(meta)}</text>',
        f'<image x="{IMAGE_X}" y="{IMAGE_Y}" width="{img_w}" height="{img_h}" href="data:image/jpeg;base64,{base64.b64encode(crop_jpg).decode("ascii")}"/>',
        f'<rect x="{IMAGE_X}" y="{IMAGE_Y}" width="{img_w}" height="{img_h}" fill="none" stroke="#cbd5e1" stroke-width="2"/>',
    ]
    for i, mark in enumerate(marks):
        color = COLORS[i % len(COLORS)]
        card_y = CARD_YS[i]
        pieces.append(f'<rect x="{CARD_X}" y="{card_y}" width="{CARD_W}" height="{CARD_H}" rx="12" fill="#111d31" stroke="{color}" stroke-width="2"/>')
        pieces.append(f'<circle cx="{CARD_X + 28}" cy="{card_y + 28}" r="15" fill="{color}"/>')
        pieces.append(f'<text x="{CARD_X + 28}" y="{card_y + 34}" font-size="16" font-weight="700" text-anchor="middle" fill="#0b1220">{i + 1}</text>')
        pieces.append(f'<text x="{CARD_X + 54}" y="{card_y + 33}" font-size="16" font-weight="700">{html.escape(mark["title"])}</text>')
        row_y = mark["row_y"]
        start = (CARD_X + CARD_W, card_y + CARD_H // 2)
        end = (IMAGE_X + 7, row_y)
        mid_x = end[0] - 24
        pieces.append(f'<path d="M {start[0]} {start[1]} H {mid_x} V {end[1]} H {end[0]}" fill="none" stroke="{color}" stroke-width="3"/>')
        pieces.append(f'<path d="M {end[0]} {end[1]} l -13 -7 v 14 z" fill="{color}"/>')
        for line_num, line in enumerate(mark["body_lines"]):
            pieces.append(f'<text x="{CARD_X + 20}" y="{card_y + 63 + 18 * line_num}" font-size="14" class="muted">{html.escape(line)}</text>')
        pieces.append(f'<text x="{CARD_X + 20}" y="{card_y + 105}" font-size="12" fill="{color}">Signal: {html.escape(mark["signal_short"])}</text>')
        pieces.append(f'<text x="{CARD_X + 20}" y="{card_y + 130}" font-size="13" font-weight="700">t = {html.escape(mark["time_label"])}</text>')
        mx, my = mark["marker_xy"]
        pieces.append(f'<line x1="{mx}" y1="{my - 10}" x2="{mx}" y2="{my + 10}" stroke="{color}" stroke-width="2"/>')
        pieces.append(f'<circle cx="{mx}" cy="{my}" r="11" fill="#0b1220" stroke="{color}" stroke-width="3"/>')
        pieces.append(f'<text x="{mx}" y="{my + 4}" font-size="10" font-weight="700" text-anchor="middle" fill="{color}">{i + 1}</text>')
    pieces.append(f'<text x="{IMAGE_X}" y="{PAGE_HEIGHT - 11}" font-size="11" class="muted">Mũi tên chỉ hàng tín hiệu; huy hiệu cùng số đánh dấu thời điểm theo thang XSim. Ảnh waveform gốc được giữ nguyên.</text>')
    pieces.append('</svg>')
    path.write_text("\n".join(pieces), encoding="utf-8")


def render_one(item: dict, config_path: Path) -> tuple[Path, list[dict]]:
    name = item["name"]
    screenshot_path = RAW / SCREENSHOTS[name]
    if not screenshot_path.exists():
        raise FileNotFoundError(screenshot_path)
    signals, start_fs, end_fs = load_wave_config(config_path)
    screenshot = Image.open(screenshot_path).convert("RGB")
    crop = screenshot.crop(PANEL_CROP)
    crop_bytes_io = io.BytesIO()
    crop.save(crop_bytes_io, format="JPEG", quality=96)
    crop_jpg = crop_bytes_io.getvalue()
    img_w, img_h = round(crop.width * SCALE), round(crop.height * SCALE)

    canvas = Image.new("RGB", (PAGE_WIDTH, PAGE_HEIGHT), "#0b1220")
    draw = ImageDraw.Draw(canvas)
    title_font = font(21, True)
    meta_font = font(12)
    draw.text((24, 13), item["title"], font=title_font, fill="#f5f7fb")
    zoom_text = f"Vivado XSim • WDB: {name}.wdb • cửa sổ {format_us(start_fs)} – {format_us(end_fs)}"
    draw.text((24, 42), zoom_text, font=meta_font, fill="#b7c3d6")
    enlarged = crop.resize((img_w, img_h), Image.Resampling.LANCZOS)
    canvas.paste(enlarged, (IMAGE_X, IMAGE_Y))
    draw.rectangle((IMAGE_X, IMAGE_Y, IMAGE_X + img_w - 1, IMAGE_Y + img_h - 1), outline="#cbd5e1", width=2)

    marks: list[dict] = []
    for i, mark in enumerate(item["marks"]):
        time_ps, signal, label, detail = mark
        time_fs = int(time_ps) * 1000
        if not start_fs <= time_fs <= end_fs:
            raise RuntimeError(f"{name}: event {label!r} at {format_us(time_fs)} falls outside visible zoom {format_us(start_fs)}..{format_us(end_fs)}")
        index = row_index(signals, signal)
        y_full = ROW_ZERO_Y + ROW_STEP_Y * index
        y = round(IMAGE_Y + (y_full - PANEL_CROP[1]) * SCALE)
        x_full = PLOT_X_LEFT + (time_fs - start_fs) / (end_fs - start_fs) * (PLOT_X_RIGHT - PLOT_X_LEFT)
        x = round(IMAGE_X + x_full * SCALE)
        time_label = format_us(time_fs)
        signal_short = signals[index]
        body_lines = wrap_by_width(draw, detail, font(14), CARD_W - 42)
        mark_info = {
            "title": label,
            "detail": detail,
            "signal": signal,
            "signal_short": signal_short,
            "time_label": time_label,
            "row_index": index,
            "row_y": y,
            "marker_xy": (x, y),
            "body_lines": body_lines[:2],
        }
        marks.append(mark_info)

        card_y = CARD_YS[i]
        color = COLORS[i % len(COLORS)]
        draw.rounded_rectangle((CARD_X, card_y, CARD_X + CARD_W, card_y + CARD_H), radius=12, fill="#111d31", outline=color, width=2)
        draw.ellipse((CARD_X + 13, card_y + 13, CARD_X + 43, card_y + 43), fill=color)
        num_font = font(16, True)
        num_bbox = draw.textbbox((0, 0), str(i + 1), font=num_font)
        draw.text((CARD_X + 28 - (num_bbox[2] - num_bbox[0]) / 2, card_y + 18), str(i + 1), font=num_font, fill="#0b1220")
        title_font_card = font(16, True)
        draw.text((CARD_X + 54, card_y + 17), mark_info["title"], font=title_font_card, fill="#f5f7fb")
        body_font = font(14)
        body_lines = mark_info["body_lines"]
        for line_num, line in enumerate(body_lines[:2]):
            draw.text((CARD_X + 20, card_y + 52 + 19 * line_num), line, font=body_font, fill="#b7c3d6")
        sig_font = font(12)
        draw.text((CARD_X + 20, card_y + 105), f"Signal: {signal_short}", font=sig_font, fill=color)
        time_font = font(13, True)
        draw.text((CARD_X + 20, card_y + 130), f"t = {time_label}", font=time_font, fill="#f5f7fb")

        arrow_start = (CARD_X + CARD_W, card_y + CARD_H // 2)
        arrow_end = (IMAGE_X + 7, y)
        draw_arrow(draw, arrow_start, arrow_end, color)
        mx, my = x, y
        draw.line((mx, my - 10, mx, my + 10), fill=color, width=2)
        draw.ellipse((mx - 11, my - 11, mx + 11, my + 11), fill="#0b1220", outline=color, width=3)
        number_box = draw.textbbox((0, 0), str(i + 1), font=font(10, True))
        draw.text((mx - (number_box[2] - number_box[0]) / 2, my - (number_box[3] - number_box[1]) / 2 - 1), str(i + 1), font=font(10, True), fill=color)

    footer = "Mũi tên chỉ hàng tín hiệu; huy hiệu cùng số đánh dấu thời điểm theo thang XSim. Ảnh waveform gốc được giữ nguyên."
    draw.text((IMAGE_X, PAGE_HEIGHT - 24), footer, font=font(11), fill="#b7c3d6")
    OUT.mkdir(parents=True, exist_ok=True)
    png_path = OUT / f"{name}_annotated.png"
    svg_path = OUT / f"{name}_annotated.svg"
    canvas.save(png_path, optimize=True)
    create_svg(svg_path, crop_jpg, img_w, img_h, item["title"], zoom_text, marks)
    return png_path, marks


def write_gallery(items: list[dict], rendered: dict[str, list[dict]]) -> None:
    cards = []
    for item in items:
        name = item["name"]
        raw = SCREENSHOTS[name]
        annotations = []
        for idx, mark in enumerate(rendered[name]):
            annotations.append(
                f'<li><b>{idx + 1}. {html.escape(mark["title"])}</b> — '
                f'<code>{html.escape(mark["signal_short"])}</code>, {html.escape(mark["time_label"])}. '
                f'{html.escape(mark["detail"])}</li>'
            )
        note = SCOPE_NOTES.get(name, "")
        scope = f'<p class="scope">{html.escape(note)}</p>' if note else ""
        cards.append(
            f'<section id="{html.escape(name)}"><h2>{html.escape(item["title"])}</h2>{scope}'
            f'<img src="{name}_annotated.png" alt="{html.escape(item["title"])} waveform có chú thích">'
            f'<p><a href="../screenshots_raw_vivado/{html.escape(raw)}">Ảnh Vivado gốc</a> · '
            f'<a href="{name}_annotated.svg">SVG diagram chỉnh sửa được</a></p>'
            f'<ol>{"".join(annotations)}</ol></section>'
        )
    page = f'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vivado XSim — 10 waveform có chú thích</title>
<style>
body{{margin:0;background:#0b1220;color:#eef3fa;font:16px/1.55 Arial,sans-serif}}
header{{padding:28px max(24px,calc((100vw - 1500px)/2));background:#101b2f;border-bottom:1px solid #334155}}
main{{max-width:1500px;margin:auto;padding:10px 24px 60px}}
section{{padding:28px 0 40px;border-bottom:1px solid #334155}}
h1,h2{{line-height:1.2}}h2{{margin:0 0 8px}}
img{{display:block;width:100%;height:auto;border:1px solid #64748b;border-radius:8px;margin:18px 0}}
a{{color:#6ee7ff}}code{{color:#93c5fd}}.scope{{color:#fbbf24;margin:0}}
li{{margin:8px 0}}.intro{{color:#cbd5e1;max-width:1000px}}
</style></head><body>
<header><h1>10 waveform Vivado XSim có chú thích diagram</h1>
<p class="intro">Ảnh bên dưới là waveform chụp trực tiếp trong Vivado; mũi tên chỉ hàng tín hiệu, huy hiệu số đánh dấu thời điểm tương ứng. Mỗi mục có ảnh gốc, SVG chỉnh sửa được và phần giải thích từng nhãn.</p></header>
<main>{''.join(cards)}</main></body></html>'''
    (OUT / "index.html").write_text(page, encoding="utf-8")


def write_bundle() -> Path:
    archive = OUT / "VIVADO_WAVEFORM_DIAGRAMS.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=7) as zf:
        for path in sorted(OUT.iterdir()):
            if path.is_file() and path != archive:
                zf.write(path, f"Vivado_Waveform_Diagrams/diagrams/{path.name}")
        for screenshot in SCREENSHOTS.values():
            path = RAW / screenshot
            zf.write(path, f"Vivado_Waveform_Diagrams/screenshots_raw_vivado/{screenshot}")
        for config in ("post_processing_simulation_detail.wcfg", "scheduler_simulation_detail.wcfg"):
            path = WAVE_CONFIGS / config
            zf.write(path, f"Vivado_Waveform_Diagrams/waveconfigs/{config}")
        zf.write(Path(__file__), "Vivado_Waveform_Diagrams/make_vivado_screenshot_diagrams.py")
    return archive


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    details = create_detail_configs()
    manifest = json.loads((HERE / "noi_dung_chu_thich.json").read_text(encoding="utf-8"))
    wanted = set(SCREENSHOTS)
    items = [item for item in manifest if item["name"] in wanted]
    if len(items) != len(wanted):
        raise RuntimeError(f"Expected {len(wanted)} requested simulations; found {len(items)}")

    explanations = [
        "# Giải thích hình waveform chụp từ Vivado\n\n",
        "Mỗi PNG ghép ảnh chụp waveform XSim thật với các hộp chú thích dạng diagram. Mũi tên xác định hàng tín hiệu; huy hiệu số trùng màu đánh dấu thời điểm tương ứng trên hàng đó. SVG là bản diagram có thể chỉnh sửa. Ảnh gốc nằm trong `../screenshots_raw_vivado/`.\n\n",
        "Ảnh dùng các WDB hiện có trong lần chạy mới nhất; hai cấu hình chi tiết riêng cho scheduler và hậu xử lý mở rộng/thu hẹp thang thời gian để chứa đủ mốc.\n\n",
        "## Phạm vi thuật ngữ\n\n",
        "- AvgPool 2×2 là phép gộp đang được CNN dùng; Max Pool là bài tham chiếu riêng.\n",
        "- `kernel_transform` đóng gói trọng số thành 8 lane × INT8, không phải Winograd Kernel Transform.\n",
        "- `inputtransform` đổi U8→INT8 và nạp 49 chunk × 16 pixel, không phải Winograd Input Transform.\n",
        "- `input_conv2_6_tile` quan sát sáu cửa sổ/kênh trực tiếp của Conv2, không phải sáu tile Winograd.\n\n",
    ]
    rendered: dict[str, list[dict]] = {}
    for item in items:
        name = item["name"]
        config = details.get(name, WAVE_CONFIGS / f"{name}.wcfg")
        png_path, marks = render_one(item, config)
        rendered[name] = marks
        explanations.append(f"## {item['title']} (`{name}`)\n\n")
        explanations.append(f"![{item['title']}]({png_path.name})\n\n")
        explanations.append(f"[Ảnh Vivado gốc](../screenshots_raw_vivado/{SCREENSHOTS[name]}) · [SVG diagram](./{name}_annotated.svg)\n\n")
        if name in SCOPE_NOTES:
            explanations.append(f"> **Phạm vi:** {SCOPE_NOTES[name]}\n\n")
        for i, mark in enumerate(marks):
            explanations.append(
                f"{i + 1}. **{mark['title']}** — `{mark['signal_short']}`, tại **{mark['time_label']}**. {mark['detail']}\n"
            )
        explanations.append("\n")
        print(f"{png_path.name} | {len(marks)} callouts | config={config.name}")
    (OUT / "GIAI_THICH_TUNG_HINH.md").write_text("".join(explanations), encoding="utf-8")
    write_gallery(items, rendered)
    archive = write_bundle()
    print(f"Generated {len(items)} PNG diagrams and editable SVGs in {OUT}")
    print(f"Bundle: {archive} ({archive.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
