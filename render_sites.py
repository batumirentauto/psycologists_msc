import json, html, re
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
SITES = BASE / "sites"

enriched = json.loads((BASE / "psychologists_enriched_20.json").read_text(encoding="utf-8"))
lead_map = {l["slug"]: l for l in enriched["leads"]}

content_files = [
    SITES / "content_01_05.json",
    SITES / "content_06_10.json",
    SITES / "content_11_15.json",
    SITES / "content_16_20.json",
]

all_content = []
for cf in content_files:
    all_content.extend(json.loads(cf.read_text(encoding="utf-8")))

assert len(all_content) == 20, f"Expected 20 content objects, got {len(all_content)}"

def esc(s):
    return html.escape(str(s or ""), quote=True)

def phone_digits(p):
    if not p:
        return ""
    # Take first phone if separated by /
    first = p.split("/")[0].strip()
    d = re.sub(r"\D", "", first)
    if len(d) == 11 and d.startswith("8"):
        d = "7" + d[1:]
    return d if len(d) == 11 else ""

def clean_tg_handle(tg):
    if not tg:
        return ""
    m = re.search(r"@([A-Za-z0-9_]{4,})", tg)
    if m:
        return m.group(1)
    m2 = re.search(r"t\.me/([A-Za-z0-9_]{4,})", tg)
    if m2:
        return m2.group(1)
    return ""

def build_messenger_buttons(lead):
    btns = []
    tg_handle = clean_tg_handle(lead.get("telegram", ""))
    wa_digits = phone_digits(lead.get("whatsapp", "") or lead.get("phone", ""))
    ph_digits = phone_digits(lead.get("phone", ""))

    if tg_handle:
        btns.append(f'<a class="btn-msg tg" href="https://t.me/{tg_handle}" target="_blank" rel="noopener noreferrer">Написать в Telegram (@{esc(tg_handle)})</a>')
    elif ph_digits and "telegram" in (lead.get("telegram", "") or "").lower():
        btns.append(f'<a class="btn-msg tg" href="https://t.me/+{ph_digits}" target="_blank" rel="noopener noreferrer">Написать в Telegram</a>')

    if wa_digits:
        btns.append(f'<a class="btn-msg wa" href="https://wa.me/{wa_digits}" target="_blank" rel="noopener noreferrer">Написать в WhatsApp</a>')

    if ph_digits:
        first_phone = lead["phone"].split("/")[0].strip()
        btns.append(f'<a class="btn-msg" href="tel:+{ph_digits}">Позвонить: {esc(first_phone)}</a>')

    if not btns and lead.get("profile_urls"):
        u = lead["profile_urls"][0]
        btns.append(f'<a class="btn-msg" href="{esc(u)}" target="_blank" rel="noopener noreferrer">Профиль специалиста</a>')

    return "\n            ".join(btns)

def build_contact_lines(lead):
    lines = []
    if lead.get("phone"):
        first_phone = lead["phone"].split("/")[0].strip()
        pd = phone_digits(first_phone)
        if pd:
            lines.append(f'<p><strong>Телефон / мессенджеры:</strong> <a href="tel:+{pd}" style="color:white;text-decoration:underline">{esc(first_phone)}</a></p>')
    tg_handle = clean_tg_handle(lead.get("telegram", ""))
    if tg_handle:
        lines.append(f'<p><strong>Telegram для записи:</strong> <a href="https://t.me/{tg_handle}" target="_blank" rel="noopener noreferrer" style="color:white;text-decoration:underline">@{esc(tg_handle)}</a></p>')
    if lead.get("email"):
        lines.append(f'<p><strong>Электронная почта:</strong> <a href="mailto:{esc(lead["email"])}" style="color:white;text-decoration:underline">{esc(lead["email"])}</a></p>')
    lines.append(f'<p><strong>Формат и локация:</strong> {esc(lead["metro_or_address"])}</p>')
    lines.append(f'<p><strong>Стоимость сессии:</strong> {esc(lead["price_details"])}</p>')
    return "\n            ".join(lines)

def render_page(c, lead):
    slug = c["slug"]
    h = c["hero"]
    cl = c["clarity"]
    sc = c["scenarios"]
    df = c["difference"]
    st = c["stages"]
    pr = c["principles"]
    qb = c["quote_band"]
    cr = c["credentials"]
    pb = c["publications"]
    fq = c["faq"]
    ct = c["cta"]
    ft = c["footer"]

    ch = pb.get("channel_invite", {})
    ch_banner = ""
    ch_cta_box = ""
    if ch.get("show") and ch.get("url"):
        ch_banner = f'''
        <div class="channel-banner reveal">
          <div>
            <small>Авторский Telegram-канал · {esc(ch["handle"])}</small>
            <h3>{esc(ch["title"])}</h3>
            <p>{esc(ch["desc"])}</p>
          </div>
          <a class="btn primary" href="{esc(ch["url"])}" target="_blank" rel="noopener noreferrer">Подписаться на канал</a>
        </div>'''
        ch_cta_box = f'''
          <div class="tg-channel-box">
            <small>Telegram-канал специалиста</small>
            <p>{esc(ch["desc"])}</p>
            <a class="tg-channel-link" href="{esc(ch["url"])}" target="_blank" rel="noopener noreferrer">Перейти в канал {esc(ch["handle"])} →</a>
          </div>'''

    defs_html = "\n          ".join(
        f'<div class="definition-row"><dt>{esc(d["term"])}</dt><dd>{esc(d["desc"])}</dd></div>'
        for d in cl["definitions"]
    )
    usecases_html = "\n          ".join(
        f'<article class="usecase reveal"><small>{esc(x["tag"])}</small><h3>{esc(x["title"])}</h3><p>{esc(x["desc"])}</p></article>'
        for x in sc["cards"]
    )
    left_diff = "\n              ".join(
        f'<li><strong>{esc(x["label"])}</strong> {esc(x["text"])}</li>'
        for x in df["left_items"]
    )
    right_diff = "\n              ".join(
        f'<li><strong>{esc(x["label"])}</strong> {esc(x["text"])}</li>'
        for x in df["right_items"]
    )
    steps_html = "\n            ".join(
        f'<div class="capability"><b>{esc(x["title"])}</b>{esc(x["text"])}</div>'
        for x in st["steps"]
    )
    tools_html = "\n            ".join(f'<span>{esc(t)}</span>' for t in st["tools"])
    principles_html = "\n            ".join(
        f'<div class="principle"><b>{esc(x["num"])}</b><span><b>{esc(x["bold"])}</b> {esc(x["text"])}</span></div>'
        for x in pr["items"]
    )
    creds_html = "\n          ".join(
        f'<article class="outcome"><small>{esc(x["tag"])}</small><h3>{esc(x["title"])}</h3><p>{esc(x["desc"])}</p><strong>{esc(x["footer"])}</strong></article>'
        for x in cr["cards"]
    )
    pubs_html = "\n          ".join(
        f'<div class="knowledge-card reveal"><small>{esc(x["tag"])}</small><h3>{esc(x["title"])}</h3><p>{esc(x["desc"])}</p></div>'
        for x in pb["cards"]
    )
    faq_html = "\n          ".join(
        f'<details><summary>{esc(x["q"])}</summary><p>{esc(x["a"])}</p></details>'
        for x in fq["items"]
    )
    cats_html = "\n                ".join(f'<option>{esc(opt)}</option>' for opt in ct["form_categories"])
    hero_pts = "\n            ".join(f'<li>{esc(p)}</li>' for p in h["points"])

    return f'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(c["page_title"])}</title>
  <meta name="description" content="{esc(c["meta_description"])}">
  <meta name="author" content="{esc(lead["name"])}">
  <meta name="theme-color" content="#73162b">
  <meta property="og:title" content="{esc(c["page_title"])}">
  <meta property="og:description" content="{esc(c["meta_description"])}">
  <meta property="og:type" content="website">
  <meta property="og:image" content="/generated/{slug}/hero.jpg">
  <link rel="stylesheet" href="/sites/shared/styles.css?v=3">
</head>
<body>
  <header class="nav">
    <div class="wrap">
      <a class="brand" href="#top" aria-label="{esc(c["brand_short"])} — {esc(c.get("brand_role", "Психолог"))}">
        <span class="brand-name">{esc(c["brand_short"])}</span>
        <span class="brand-role">{esc(c.get("brand_role", "Психолог · Москва"))}</span>
      </a>
      <nav class="links" aria-label="Навигация по сайту">
        <a href="#about">Подход</a>
        <a href="#scenarios">Запросы</a>
        <a href="#principles">Принципы</a>
        <a href="#credentials" class="nav-secondary">Образование</a>
        <a href="#faq" class="nav-secondary">Вопросы</a>
        <a class="nav-cta" href="#start">Записаться</a>
      </nav>
    </div>
  </header>

  <main id="top">
    <section class="hero">
      <div class="hero-bg">
        <picture>
          <img src="/generated/{slug}/hero.jpg" width="1248" height="832" fetchpriority="high" decoding="async" alt="{esc(lead["name"])}">
        </picture>
      </div>
      <div class="wrap">
        <div class="hero-copy">
          <h1 class="eyebrow hero-eyebrow">{esc(h["eyebrow"])}</h1>
          <p class="hero-title">{esc(h["title_line1"])}<br><span>{esc(h["title_line2"])}</span></p>
          <p class="hero-lead">{esc(h["lead"])}</p>
          <ul class="hero-points">
            {hero_pts}
          </ul>
          <div class="actions">
            <a class="btn primary" href="#start">{esc(h["cta_primary"])}</a>
            <a class="btn" href="#scenarios">{esc(h["cta_secondary"])}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="clarity feature-auto" id="about">
      <div class="wrap clarity-grid">
        <div class="reveal">
          <div class="eyebrow">{esc(cl["eyebrow"])}</div>
          <h2>{esc(cl["title_line1"])}<br><span>{esc(cl["title_line2"])}</span></h2>
          <p class="clarity-lead">{esc(cl["lead"])}</p>
        </div>
        <dl class="definition reveal">
          {defs_html}
        </dl>
      </div>
    </section>

    <section class="usecases feature-auto" id="scenarios">
      <div class="wrap">
        <div class="usecases-head reveal">
          <div>
            <div class="eyebrow">{esc(sc["eyebrow"])}</div>
            <h2 class="section-title">{esc(sc["title"])}</h2>
          </div>
          <p>{esc(sc["lead"])}</p>
        </div>
        <div class="usecase-grid">
          {usecases_html}
        </div>
      </div>
    </section>

    <section class="difference feature-auto" id="difference">
      <div class="wrap">
        <div class="difference-head reveal">
          <div>
            <div class="eyebrow">{esc(df["eyebrow"])}</div>
            <h2 class="section-title">{esc(df["title"])}</h2>
          </div>
          <p>{esc(df["lead"])}</p>
        </div>
        <div class="difference-grid reveal">
          <div class="diff-col court">
            <h3>{esc(df["left_title"])}</h3>
            <ul>
              {left_diff}
            </ul>
          </div>
          <div class="diff-col mediator">
            <h3>{esc(df["right_title"])}</h3>
            <ul>
              {right_diff}
            </ul>
          </div>
        </div>
      </div>
    </section>

    <section class="framework feature-auto" id="stages">
      <div class="wrap framework-grid">
        <div class="framework-copy reveal">
          <div class="eyebrow">{esc(st["eyebrow"])}</div>
          <h2 class="section-title">{esc(st["title"])}</h2>
          <p>{esc(st["lead"])}</p>
          <div class="capabilities">
            {steps_html}
          </div>
        </div>
        <div class="framework-map reveal">
          <div class="system-label">{esc(st["arch_label"])}</div>
          <div class="system-node telegram-node">
            <strong>{esc(st["node1_title"])}</strong>
            <span>{esc(st["node1_sub"])}</span>
          </div>
          <div class="system-line"></div>
          <div class="system-node">
            <strong>{esc(st["node2_title"])}</strong>
            <span>{esc(st["node2_sub"])}</span>
          </div>
          <div class="system-tools">
            {tools_html}
          </div>
        </div>
      </div>
    </section>

    <section class="trust feature-auto" id="principles">
      <div class="trust-grid">
        <div class="trust-image">
          <img src="/generated/{slug}/standing.jpg" width="864" height="1152" loading="lazy" decoding="async" alt="{esc(lead["name"])} — принципы работы">
        </div>
        <div class="trust-copy reveal">
          <div class="eyebrow">{esc(pr["eyebrow"])}</div>
          <h2 class="section-title">{esc(pr["title"])}</h2>
          <p>{esc(pr["lead"])}</p>
          <div class="principles">
            {principles_html}
          </div>
        </div>
      </div>
    </section>

    <section aria-labelledby="author-principle" class="portrait-band feature-auto">
      <h2 class="sr-only" id="author-principle">{esc(lead["name"])}</h2>
      <div class="photo">
        <img alt="{esc(lead["name"])}" decoding="async" height="1248" loading="lazy" src="/generated/{slug}/quote.jpg" width="832">
      </div>
      <div class="wrap">
        <div class="portrait-copy reveal">
          <blockquote>
            {esc(qb["quote_line1"])}<br>{esc(qb["quote_line2"])}
            <span>{esc(qb["quote_accent"])}</span>
          </blockquote>
          <p>{esc(qb["body"])}<br><br><b>{esc(qb["signature_name"])}</b><br>{esc(qb["signature_role"])}</p>
        </div>
      </div>
    </section>

    <section class="outcomes feature-auto" id="credentials">
      <div class="wrap">
        <div class="outcomes-head reveal">
          <div>
            <div class="eyebrow">{esc(cr["eyebrow"])}</div>
            <h2 class="section-title">{esc(cr["title"])}</h2>
          </div>
          <p>{esc(cr["lead"])}</p>
        </div>
        <div class="outcome-grid reveal">
          {creds_html}
        </div>
      </div>
    </section>

    <section class="knowledge feature-auto" id="publications">
      <div class="wrap">
        <div class="knowledge-head reveal">
          <div>
            <div class="eyebrow">{esc(pb["eyebrow"])}</div>
            <h2 class="section-title">{esc(pb["title"])}</h2>
          </div>
          <p>{esc(pb["lead"])}</p>
        </div>
        <div class="knowledge-grid">
          {pubs_html}
        </div>
        {ch_banner}
      </div>
    </section>

    <section class="faq feature-auto" id="faq">
      <div class="wrap faq-grid">
        <div class="faq-intro reveal">
          <div class="eyebrow">{esc(fq["eyebrow"])}</div>
          <h2 class="section-title">{esc(fq["title"])}</h2>
          <p>{esc(fq["lead"])}</p>
        </div>
        <div class="faq-list reveal">
          {faq_html}
        </div>
      </div>
    </section>

    <section class="cta" id="start">
      <div class="wrap cta-grid">
        <div class="reveal">
          <div class="eyebrow" style="color:var(--rose)">{esc(ct["eyebrow"])}</div>
          <h2>{esc(ct["title"])}</h2>
          <p class="cta-intro">{esc(ct["lead"])}</p>
          <div class="messenger-actions">
            {build_messenger_buttons(lead)}
          </div>
          {ch_cta_box}
          <div style="margin-top:26px;font-size:.88rem;color:rgba(255,255,255,.76);line-height:1.7">
            {build_contact_lines(lead)}
          </div>
        </div>

        <form class="lead-form reveal" id="lead-form">
          <div class="form-row">
            <div class="field">
              <label for="name">Ваше имя</label>
              <input id="name" name="name" required placeholder="Анна Смирнова">
            </div>
            <div class="field">
              <label for="phone">Телефон или Telegram</label>
              <input id="phone" name="phone" required placeholder="+7 (999) 123-45-67 или @username">
            </div>
          </div>
          <div class="form-row">
            <div class="field">
              <label for="format">Удобный формат</label>
              <select id="format" name="format">
                <option>Очно в Москве</option>
                <option>Онлайн (видеосессия)</option>
                <option>Пока не определился(лась)</option>
              </select>
            </div>
            <div class="field">
              <label for="category">Основной запрос</label>
              <select id="category" name="category">
                {cats_html}
              </select>
            </div>
          </div>
          <div class="field">
            <label for="context">Коротко о ситуации (по желанию)</label>
            <textarea id="context" name="context" placeholder="Напишите пару строк о вашем запросе и удобном времени для связи..."></textarea>
          </div>
          <p class="form-status" id="form-status"></p>
          <button class="btn primary" type="submit">Отправить заявку на консультацию</button>
        </form>
      </div>
    </section>
  </main>

  <footer>
    <div class="wrap">
      <div>
        <strong>{esc(ft["title"])}</strong>
        <p style="margin:4px 0 0;font-size:.74rem">{esc(ft["subtitle"])}</p>
      </div>
      <div class="meta">
        <p style="margin:0">{esc(ft["disclaimer"])}</p>
        <time datetime="2026">© 2026 {esc(lead["name"])} · Частная психологическая практика в Москве</time>
      </div>
    </div>
  </footer>

  <script>
    const observer = new IntersectionObserver((entries) => {{
      entries.forEach((entry) => {{
        if (entry.isIntersecting) {{
          entry.target.classList.add('visible');
          observer.unobserve(entry.target);
        }}
      }});
    }}, {{ threshold: 0.05, rootMargin: '0px 0px 50px 0px' }});

    document.querySelectorAll('.reveal').forEach((el) => {{
      const rect = el.getBoundingClientRect();
      if (rect.top < window.innerHeight && rect.bottom > 0) {{
        el.classList.add('visible');
      }} else {{
        observer.observe(el);
      }}
    }});

    const leadForm = document.getElementById('lead-form');
    const formStatus = document.getElementById('form-status');
    leadForm.addEventListener('submit', (e) => {{
      e.preventDefault();
      leadForm.reset();
      formStatus.textContent = {json.dumps(ct["success_msg"], ensure_ascii=False)};
      formStatus.className = 'form-status success';
    }});
  </script>
  <script>
  (function() {{
    try {{
      var params = new URLSearchParams(window.location.search);
      if (params.get('preview') === '1' || localStorage.getItem('pasha_ignore_visits') === '1') return;
      var slug = {json.dumps(slug)};
      var k = 'psy_v_' + slug;
      if (sessionStorage.getItem(k)) return;
      sessionStorage.setItem(k, '1');
      var payload = JSON.stringify({{ slug: slug, path: window.location.pathname }});
      if (navigator.sendBeacon) {{
        navigator.sendBeacon('/api/visit', new Blob([payload], {{ type: 'application/json' }}));
      }} else {{
        fetch('/api/visit', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: payload, keepalive: true }}).catch(function(){{}});
      }}
    }} catch(e) {{}}
  }})();
  </script>
</body>
</html>'''

index_cards = []
for c in all_content:
    slug = c["slug"]
    lead = lead_map[slug]
    out_dir = SITES / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(render_page(c, lead), encoding="utf-8")
    ch_badge = f'<span class="pill tg">Канал {esc(c["publications"]["channel_invite"]["handle"])}</span>' if c["publications"].get("channel_invite", {}).get("show") else ""
    index_cards.append(f'''
      <a class="card" href="/{slug}">
        <div class="thumb"><img src="/generated/{slug}/hero.jpg" alt="{esc(lead["name"])}" loading="lazy"></div>
        <div class="body">
          <div class="top">
            <span class="num">#{lead["id"]:02d}</span>
            <span class="pill">{esc(lead["source_group"])}</span>
            {ch_badge}
          </div>
          <h2>{esc(lead["name"])}</h2>
          <p class="offer">{esc(c["hero"]["title_line1"])} — {esc(c["hero"]["title_line2"])}</p>
          <p class="meta">{esc(lead["price_details"])}</p>
        </div>
      </a>''')

index_html = f'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>20 сайтов московских психологов (стиль MiaTell)</title>
  <style>
    *{{box-sizing:border-box}}
    body{{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Inter,sans-serif;background:#f5f3ef;color:#1c1917}}
    header{{background:#73162b;color:#fff;padding:28px 24px}}
    .wrap{{max-width:1360px;margin:0 auto}}
    h1{{margin:0;font-size:1.55rem;font-weight:600}}
    header p{{margin:6px 0 0;color:rgba(255,255,255,.8);font-size:.92rem}}
    main{{padding:28px 24px 60px}}
    .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:20px}}
    .card{{background:#fff;border:1px solid #e4ddd6;border-radius:14px;overflow:hidden;text-decoration:none;color:inherit;display:flex;flex-direction:column;transition:.2s}}
    .card:hover{{transform:translateY(-3px);box-shadow:0 12px 28px rgba(115,22,43,.12);border-color:#73162b}}
    .thumb{{height:190px;background:#e8e3dc;overflow:hidden}}
    .thumb img{{width:100%;height:100%;object-fit:cover;object-position:right center}}
    .body{{padding:16px 18px 18px;display:flex;flex-direction:column;gap:8px;flex:1}}
    .top{{display:flex;flex-wrap:wrap;gap:6px;align-items:center}}
    .num{{background:#73162b;color:#fff;font-weight:700;font-size:.75rem;padding:2px 7px;border-radius:5px}}
    .pill{{background:#f3e8eb;color:#73162b;font-size:.74rem;font-weight:600;padding:2px 8px;border-radius:999px}}
    .pill.tg{{background:#e3f4fc;color:#1474a4}}
    h2{{margin:2px 0 0;font-size:1.08rem}}
    .offer{{margin:0;font-size:.86rem;color:#4a4542;line-height:1.4}}
    .meta{{margin:auto 0 0;padding-top:8px;font-size:.78rem;color:#78716c;border-top:1px solid #f0ebe6}}
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <h1>20 персональных сайтов московских психологов (стиль MiaTell · AIDA)</h1>
      <p>Кликните по любой карточке, чтобы открыть готовый сайт психолога. Также доступна <a href="../compare_portraits.html" style="color:#fff;text-decoration:underline">страница сверки всех 60 студийных портретов</a>.</p>
    </div>
  </header>
  <main class="wrap">
    <div class="grid">
      {''.join(index_cards)}
    </div>
  </main>
</body>
</html>'''

(SITES / "index.html").write_text(index_html, encoding="utf-8")
print("OK! Rendered 20 MiaTell psychologist sites + sites/index.html")
