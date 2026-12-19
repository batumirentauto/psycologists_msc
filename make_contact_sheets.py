import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/Users/workpc/Documents/психологи мск")
QA = BASE / "qa_photos"
QA.mkdir(exist_ok=True)
data = json.loads((BASE / "psychologists_enriched_20.json").read_text(encoding="utf-8"))

def make_sheet(leads_slice, out_path):
    cell_w, cell_h = 220, 250
    cols = 5
    rows = len(leads_slice)
    sheet = Image.new("RGB", (cols * cell_w + 270, rows * cell_h + 20), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
        font_sm = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 11)
    except Exception:
        font = ImageFont.load_default()
        font_sm = font

    for r, l in enumerate(leads_slice):
        y = r * cell_h + 10
        draw.line([(0, y - 5), (sheet.width, y - 5)], fill=(200, 200, 200), width=1)
        label = f"#{l['id']:02d}\n{l['name']}\n({l['source_group']})"
        draw.multiline_text((10, y + 20), label, fill=(20, 20, 20), font=font)
        for c, p in enumerate(l["local_photos"][:cols]):
            x = 270 + c * cell_w
            try:
                im = Image.open(p["path"]).convert("RGB")
                im.thumbnail((cell_w - 16, cell_h - 42))
                sheet.paste(im, (x + 8, y + 24))
                cap = f"{p['filename']} ({p['width']}x{p['height']})"
                draw.text((x + 8, y + 4), cap, fill=(60, 60, 60), font=font_sm)
            except Exception as e:
                draw.text((x + 8, y + 40), f"ERR: {e}", fill=(200, 0, 0), font=font_sm)
    sheet.save(out_path, quality=88)
    print(f"Saved {out_path} ({sheet.width}x{sheet.height})")

make_sheet(data["leads"][:10], QA / "sheet_01_10.jpg")
make_sheet(data["leads"][10:], QA / "sheet_11_20.jpg")
