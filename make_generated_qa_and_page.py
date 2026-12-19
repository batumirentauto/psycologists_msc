import json, hashlib, html
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/Users/workpc/Documents/психологи мск")
GEN = BASE / "generated"
QA = BASE / "qa_photos"
data = json.loads((BASE / "psychologists_enriched_20.json").read_text(encoding="utf-8"))
leads = data["leads"]

# 1. Verify all 60 generated files exist & unique MD5
md5s = set()
for l in leads:
    slug = l["slug"]
    for slot in ("hero.jpg", "standing.jpg", "quote.jpg"):
        p = GEN / slug / slot
        assert p.exists() and p.stat().st_size > 10000, f"Missing/tiny: {p}"
        h = hashlib.md5(p.read_bytes()).hexdigest()
        assert h not in md5s, f"Duplicate MD5: {p}"
        md5s.add(h)
print(f"VERIFIED: 60/60 studio portraits present, all unique MD5 ({len(md5s)}).")

# 2. Build 2 QA contact sheets (Original | Hero | Standing | Quote) for visual inspection
def make_qa_sheet(slice_leads, out_path):
    col_w, row_h = 260, 260
    left_w = 230
    sheet = Image.new("RGB", (left_w + 4 * col_w, len(slice_leads) * row_h + 36), (246, 244, 242))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
        font_sm = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 12)
    except Exception:
        font = ImageFont.load_default()
        font_sm = font

    headers = ["Исходник", "Hero (куб + рука)", "Standing (в полный рост)", "Quote (скамья)"]
    for ci, h_txt in enumerate(headers):
        draw.text((left_w + ci * col_w + 10, 8), h_txt, fill=(115, 22, 43), font=font)

    for r, l in enumerate(slice_leads):
        y = 34 + r * row_h
        draw.line([(0, y - 4), (sheet.width, y - 4)], fill=(210, 205, 200), width=1)
        draw.multiline_text((10, y + 20), f"#{l['id']:02d}\n{l['name']}\n({l['source_group']})", fill=(25, 25, 25), font=font)
        slug = l["slug"]
        paths = [
            Path(l["primary_photo"]),
            GEN / slug / "hero.jpg",
            GEN / slug / "standing.jpg",
            GEN / slug / "quote.jpg",
        ]
        for ci, p in enumerate(paths):
            im = Image.open(p).convert("RGB")
            w, h = im.size
            im.thumbnail((col_w - 16, row_h - 30))
            sheet.paste(im, (left_w + ci * col_w + 8, y + 20))
            draw.text((left_w + ci * col_w + 8, y + 2), f"{w}x{h}", fill=(90, 90, 90), font=font_sm)
    sheet.save(out_path, quality=88)
    print(f"Saved {out_path}")

make_qa_sheet(leads[:10], QA / "generated_qa_01_10.jpg")
make_qa_sheet(leads[10:], QA / "generated_qa_11_20.jpg")

# 3. Build unified comparison HTML page (compare_portraits.html)
cards_html = []
for l in leads:
    slug = l["slug"]
    orig_rel = Path(l["primary_photo"]).relative_to(BASE).as_posix()
    extra_orig = ""
    if len(l["local_photos"]) > 1:
        p2_rel = Path(l["local_photos"][1]["path"]).relative_to(BASE).as_posix()
        extra_orig = f'<img class="orig-thumb" src="{p2_rel}" alt="Доп. фото {html.escape(l["name"])}" loading="lazy" onclick="openLightbox(this.src, this.alt)">'

    contact_parts = []
    if l.get("telegram"):
        contact_parts.append(f"TG: {html.escape(l['telegram'])}")
    if l.get("phone"):
        contact_parts.append(f"Тел: {html.escape(l['phone'])}")
    contacts_str = " · ".join(contact_parts) or "См. профиль"

    cards_html.append(f'''
    <article class="psy-row" data-group="{html.escape(l['source_group'])}">
      <div class="psy-head">
        <div>
          <span class="badge-num">#{l['id']:02d}</span>
          <span class="badge-src">{html.escape(l['source_group'])}</span>
          <h2>{html.escape(l['name'])}</h2>
          <p class="psy-meta">{html.escape(l['title'])} · <strong>{html.escape(l['price_details'])}</strong></p>
        </div>
        <div class="psy-contact">{contacts_str}</div>
      </div>
      <div class="photo-grid">
        <figure class="photo-card orig">
          <figcaption>Исходное фото</figcaption>
          <div class="img-wrap">
            <img src="{orig_rel}" alt="#{l['id']:02d} {html.escape(l['name'])} — Исходник" loading="lazy" onclick="openLightbox(this.src, this.alt)">
            {extra_orig}
          </div>
        </figure>
        <figure class="photo-card">
          <figcaption>1. Hero (куб + рука у лица)</figcaption>
          <div class="img-wrap">
            <img src="generated/{slug}/hero.jpg" alt="#{l['id']:02d} {html.escape(l['name'])} — Hero" loading="lazy" onclick="openLightbox(this.src, this.alt)">
          </div>
        </figure>
        <figure class="photo-card">
          <figcaption>2. Standing (в полный рост у куба)</figcaption>
          <div class="img-wrap">
            <img src="generated/{slug}/standing.jpg" alt="#{l['id']:02d} {html.escape(l['name'])} — Standing" loading="lazy" onclick="openLightbox(this.src, this.alt)">
          </div>
        </figure>
        <figure class="photo-card">
          <figcaption>3. Quote (на бетонной скамье)</figcaption>
          <div class="img-wrap">
            <img src="generated/{slug}/quote.jpg" alt="#{l['id']:02d} {html.escape(l['name'])} — Quote" loading="lazy" onclick="openLightbox(this.src, this.alt)">
          </div>
        </figure>
      </div>
    </article>''')

page_html = f'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Сверка студийных портретов — 20 московских психологов (MiaTell)</title>
  <style>
    :root {{
      --bg: #f6f3ef;
      --surface: #ffffff;
      --burgundy: #73162b;
      --ink: #1c1917;
      --muted: #6b635e;
      --border: #e5ded7;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.45;
    }}
    header {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(255,255,255,.94);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 14px 24px;
    }}
    .wrap {{ max-width: 1480px; margin: 0 auto; }}
    .head-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    h1 {{ margin: 0; font-size: 1.25rem; color: var(--burgundy); }}
    .subtitle {{ margin: 2px 0 0; font-size: .88rem; color: var(--muted); }}
    .filters {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .filters button {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      padding: 7px 14px;
      border-radius: 999px;
      font-size: .85rem;
      cursor: pointer;
      transition: .15s;
    }}
    .filters button.active, .filters button:hover {{
      background: var(--burgundy);
      color: #fff;
      border-color: var(--burgundy);
    }}
    main {{ padding: 24px; }}
    .ref-strip {{
      background: #231216;
      color: #f7f2ee;
      border-radius: 16px;
      padding: 18px 20px;
      margin-bottom: 24px;
    }}
    .ref-strip h3 {{ margin: 0 0 12px; font-size: .95rem; font-weight: 600; color: #f2cfd7; }}
    .ref-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
    }}
    .ref-grid img {{
      width: 100%;
      height: 200px;
      object-fit: contain;
      background: #14090c;
      border-radius: 10px;
      cursor: zoom-in;
    }}
    .psy-row {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 18px 20px;
      margin-bottom: 20px;
      box-shadow: 0 2px 10px rgba(0,0,0,.03);
    }}
    .psy-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
      margin-bottom: 14px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }}
    .psy-head h2 {{
      display: inline;
      margin: 0 0 0 6px;
      font-size: 1.12rem;
    }}
    .badge-num {{
      display: inline-block;
      background: var(--burgundy);
      color: #fff;
      font-weight: 700;
      font-size: .78rem;
      padding: 3px 8px;
      border-radius: 6px;
    }}
    .badge-src {{
      display: inline-block;
      background: #f1e6e9;
      color: var(--burgundy);
      font-weight: 600;
      font-size: .76rem;
      padding: 3px 9px;
      border-radius: 999px;
      margin-left: 4px;
    }}
    .psy-meta {{ margin: 6px 0 0; font-size: .86rem; color: var(--muted); }}
    .psy-contact {{ font-size: .84rem; color: var(--muted); background: var(--bg); padding: 6px 12px; border-radius: 8px; }}
    .photo-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
    }}
    .photo-card {{
      margin: 0;
      background: #faf8f6;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px;
      display: flex;
      flex-direction: column;
    }}
    .photo-card.orig {{
      background: #fdf6f7;
      border-color: #e6c5cd;
    }}
    .photo-card figcaption {{
      font-size: .8rem;
      font-weight: 600;
      color: var(--muted);
      margin-bottom: 8px;
    }}
    .photo-card.orig figcaption {{ color: var(--burgundy); }}
    .img-wrap {{
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      height: 300px;
      background: #f0ece7;
      border-radius: 8px;
      overflow: hidden;
    }}
    .img-wrap img {{
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      cursor: zoom-in;
      transition: transform .18s ease;
    }}
    .img-wrap img:hover {{ transform: scale(1.02); }}
    .img-wrap img.orig-thumb {{
      position: absolute;
      right: 6px;
      bottom: 6px;
      width: 64px;
      height: 64px;
      object-fit: cover;
      border-radius: 6px;
      border: 2px solid #fff;
      box-shadow: 0 2px 8px rgba(0,0,0,.25);
    }}
    #lightbox {{
      position: fixed;
      inset: 0;
      background: rgba(15,10,12,.92);
      display: none;
      align-items: center;
      justify-content: center;
      flex-direction: column;
      z-index: 100;
      padding: 24px;
      cursor: zoom-out;
    }}
    #lightbox.open {{ display: flex; }}
    #lightbox img {{
      max-width: 92vw;
      max-height: 84vh;
      border-radius: 10px;
      box-shadow: 0 12px 40px rgba(0,0,0,.5);
    }}
    #lightbox p {{ color: #f5ecee; margin-top: 12px; font-size: .95rem; }}
    @media (max-width: 1100px) {{
      .photo-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 640px) {{
      .photo-grid, .ref-grid {{ grid-template-columns: 1fr; }}
      main {{ padding: 14px; }}
      .img-wrap {{ height: 260px; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="wrap head-row">
      <div>
        <h1>Сверка студийных фото (MiaTell) — 20 московских психологов</h1>
        <p class="subtitle">Исходный портрет + 3 сгенерированных фото (Hero, Standing, Quote). Клик по любому фото — крупный просмотр.</p>
      </div>
      <div class="filters">
        <button class="active" onclick="filterGroup('all', this)">Все (20)</button>
        <button onclick="filterGroup('b17.ru', this)">b17.ru (10)</button>
        <button onclick="filterGroup('Яндекс Карты', this)">Яндекс Карты (5)</button>
        <button onclick="filterGroup('Telegram', this)">Telegram (5)</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="ref-strip">
      <h3>Эталон стиля MiaTell (интерьер, кубы, бордовый пиджак, позы):</h3>
      <div class="ref-grid">
        <img src="ref_miatell/hero.jpg" alt="Эталон Hero" onclick="openLightbox(this.src, this.alt)">
        <img src="ref_miatell/standing.jpg" alt="Эталон Standing" onclick="openLightbox(this.src, this.alt)">
        <img src="ref_miatell/quote.jpg" alt="Эталон Quote" onclick="openLightbox(this.src, this.alt)">
      </div>
    </section>

    {''.join(cards_html)}
  </main>

  <div id="lightbox" onclick="closeLightbox()">
    <img id="lb-img" src="" alt="">
    <p id="lb-cap"></p>
  </div>

  <script>
    function openLightbox(src, alt) {{
      document.getElementById('lb-img').src = src;
      document.getElementById('lb-cap').textContent = alt;
      document.getElementById('lightbox').classList.add('open');
    }}
    function closeLightbox() {{
      document.getElementById('lightbox').classList.remove('open');
    }}
    document.addEventListener('keydown', (e) => {{ if (e.key === 'Escape') closeLightbox(); }});
    function filterGroup(group, btn) {{
      document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('.psy-row').forEach(row => {{
        row.style.display = (group === 'all' || row.dataset.group === group) ? '' : 'none';
      }});
    }}
  </script>
</body>
</html>'''

out_html = BASE / "compare_portraits.html"
out_html.write_text(page_html, encoding="utf-8")
print(f"Saved unified comparison page: {out_html}")
