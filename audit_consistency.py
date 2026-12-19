import json, re, hashlib
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
SITES = BASE / "sites"
enriched = json.loads((BASE / "psychologists_enriched_20.json").read_text(encoding="utf-8"))
leads = enriched["leads"]

errors = []
all_phones = {}
all_tgs = {}
all_img_md5 = {}
surnames = {l["slug"]: l["name"].split()[0] for l in leads}

for l in leads:
    slug = l["slug"]
    page_path = SITES / slug / "index.html"
    if not page_path.exists():
        errors.append(f"[{slug}] Missing index.html")
        continue
    html_txt = page_path.read_text(encoding="utf-8")

    # 1. Zero US/Florida/placeholder leftovers
    for bad in ["Florida", "Jacksonville", "Zeina", "Салам", "Fla. Stat.", "zonus.co/api/track", "TODO", "Lorem ipsum", "undefined", "None"]:
        if bad in html_txt:
            errors.append(f"[{slug}] Forbidden leftover token: {bad}")

    # 2. Cross-company surname contamination check (ignore common surname Егорова only if matching own surname)
    own_surname = surnames[slug]
    for other_slug, other_sn in surnames.items():
        if other_slug == slug or other_sn == own_surname:
            continue
        if re.search(rf"\b{re.escape(other_sn)}\b", html_txt):
            errors.append(f"[{slug}] Contains other psychologist surname '{other_sn}' ({other_slug})")

    # 3. Check tel: uniqueness
    for tel in set(re.findall(r'href="tel:([^"]+)"', html_txt)):
        if tel in all_phones and all_phones[tel] != slug:
            errors.append(f"[{slug}] Duplicate tel:{tel} also on {all_phones[tel]}")
        all_phones[tel] = slug

    # 4. Check t.me uniqueness
    for tg in set(re.findall(r'href="https://t\.me/([^"]+)"', html_txt)):
        if tg in all_tgs and all_tgs[tg] != slug:
            errors.append(f"[{slug}] Duplicate t.me/{tg} also on {all_tgs[tg]}")
        all_tgs[tg] = slug

    # 5. Check local image paths exist and MD5 unique across all 20 sites
    for src in re.findall(r'src="([^"]+\.(?:jpg|jpeg|png|webp))"', html_txt):
        img_path = (BASE / src.lstrip("/")).resolve() if src.startswith("/") else (page_path.parent / src).resolve()
        if not img_path.exists():
            errors.append(f"[{slug}] Broken image path: {src}")
        else:
            h = hashlib.md5(img_path.read_bytes()).hexdigest()
            if h in all_img_md5:
                errors.append(f"[{slug}] Duplicate image MD5 ({src}) with {all_img_md5[h]}")
            all_img_md5[h] = f"{slug}:{src}"

if errors:
    print(f"AUDIT FAILED ({len(errors)} errors):")
    for e in errors:
        print("  -", e)
    raise SystemExit(1)
else:
    print(f"AUDIT PASSED: 0 errors across 20 sites ({len(all_img_md5)} unique images, {len(all_phones)} unique phones, {len(all_tgs)} unique Telegram links).")
