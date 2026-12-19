from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/Users/workpc/Documents/психологи мск")
ASSETS = BASE / "assets"
QA = BASE / "qa_photos"

rows_spec = [
    ("#01 Ляпкало Дарья", "daria-lyapkalo", ["b17_1.jpg", "b17_2.jpg", "b17_3.jpg"]),
    ("#03 Бычкова Анна", "anna-bychkova", ["b17_1.jpg", "tg_1.jpg"]),
    ("#12 Мохова Анна", "anna-mokhova", ["b17_1.jpg", "b17_2.jpg", "tg_1.jpg"]),
    ("#14 Новоженин Андрей", "andrey-novozhenin", ["b17_1.jpg", "tg_1.jpg"]),
    ("#15 Хома Сергей", "sergey-khoma", ["ya_2_banner.jpg", "ya_1_portrait.jpg"]),
    ("#16 Митрофанова Мария", "maria-mitrofanova", ["tg_3.jpg", "tg_1.jpg"]),
    ("#20 Алимова Юлия", "yulia-alimova", ["taplink_1.jpg", "tg_1.jpg"]),
]

cell_w, cell_h = 260, 270
cols = 3
sheet = Image.new("RGB", (cols * cell_w + 250, len(rows_spec) * cell_h + 20), (245, 245, 245))
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
    font_sm = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 11)
except Exception:
    font = ImageFont.load_default()
    font_sm = font

for r, (label, slug, files) in enumerate(rows_spec):
    y = r * cell_h + 10
    draw.line([(0, y - 5), (sheet.width, y - 5)], fill=(200, 200, 200), width=1)
    draw.multiline_text((10, y + 20), f"{label}\n({slug})", fill=(20, 20, 20), font=font)
    for c, fname in enumerate(files):
        p = ASSETS / slug / fname
        x = 250 + c * cell_w
        if p.exists():
            im = Image.open(p).convert("RGB")
            w, h = im.size
            im.thumbnail((cell_w - 16, cell_h - 42))
            sheet.paste(im, (x + 8, y + 24))
            draw.text((x + 8, y + 4), f"{fname} ({w}x{h})", fill=(50, 50, 50), font=font_sm)
        else:
            draw.text((x + 8, y + 40), f"MISSING: {fname}", fill=(200, 0, 0), font=font_sm)

out = QA / "sheet_fixed_7.jpg"
sheet.save(out, quality=90)
print(f"Saved {out} ({sheet.width}x{sheet.height})")
