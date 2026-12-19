import json
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path("/Users/workpc/Documents/психологи мск")
enriched = json.loads((BASE / "psychologists_enriched_20.json").read_text(encoding="utf-8"))
slugs = [l["slug"] for l in enriched["leads"]]

VIEWPORTS = [
    (375, 812),
    (390, 844),
    (768, 1024),
    (1024, 1366),
    (1280, 800),
    (1440, 900),
]

errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    for slug in slugs:
        url = f"http://127.0.0.1:8789/sites/{slug}/index.html"
        for vw, vh in VIEWPORTS:
            page.set_viewport_size({"width": vw, "height": vh})
            console_errs = []
            page.on("pageerror", lambda e: console_errs.append(str(e)))
            page.goto(url, wait_until="networkidle")
            # Scroll once so lazy images load
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(120)
            page.evaluate("window.scrollTo(0, 0)")

            res = page.evaluate("""() => {
                const vw = document.documentElement.clientWidth;
                const sw = document.documentElement.scrollWidth;
                const imgs = Array.from(document.querySelectorAll('img')).map(i => ({
                    src: i.getAttribute('src'),
                    ok: i.complete && i.naturalWidth > 0
                }));
                const brokenImgs = imgs.filter(i => !i.ok);

                // Check nav items fit cleanly inside header
                const navWrap = document.querySelector('.nav .wrap');
                const navRect = navWrap ? navWrap.getBoundingClientRect() : null;
                const navLinks = Array.from(document.querySelectorAll('.nav a')).filter(a => {
                    const cs = getComputedStyle(a);
                    return cs.display !== 'none' && cs.visibility !== 'hidden';
                });
                const navOverflow = navLinks.some(a => {
                    const r = a.getBoundingClientRect();
                    return r.right > vw + 1 || r.left < -1 || (navRect && r.height > 60);
                });

                // Check main text blocks don't overflow viewport horizontally
                const overflowEls = [];
                for (const el of document.querySelectorAll('section, h1, h2, h3, p, .btn, .channel-banner, .lead-form, .difference-grid, .knowledge-grid')) {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.right > vw + 3) {
                        overflowEls.push(el.tagName + '.' + (el.className || '') + ' right=' + Math.round(r.right) + ' vw=' + vw);
                        if (overflowEls.length >= 3) break;
                    }
                }
                return { vw, sw, brokenImgs, navOverflow, overflowEls };
            }""")

            if res["sw"] > res["vw"] + 1:
                errors.append(f"[{slug} {vw}x{vh}] Horizontal scroll: scrollWidth={res['sw']} > clientWidth={res['vw']}")
            if res["brokenImgs"]:
                errors.append(f"[{slug} {vw}x{vh}] Broken images: {res['brokenImgs']}")
            if res["navOverflow"]:
                errors.append(f"[{slug} {vw}x{vh}] Nav overflow or tall wrapped link")
            if res["overflowEls"]:
                errors.append(f"[{slug} {vw}x{vh}] Elements overflow viewport: {res['overflowEls']}")
            if console_errs:
                errors.append(f"[{slug} {vw}x{vh}] Page errors: {console_errs}")
    browser.close()

if errors:
    print(f"PLAYWRIGHT QA FAILED ({len(errors)} issues):")
    for e in errors[:30]:
        print("  -", e)
    raise SystemExit(1)
else:
    print(f"PLAYWRIGHT QA PASSED: 0 errors across {len(slugs)} sites x {len(VIEWPORTS)} viewports ({len(slugs)*len(VIEWPORTS)} checks)!")
