import json, csv, hashlib, subprocess
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
ASSETS = BASE / "assets"

base_data = json.loads((BASE / "psychologists_moscow_20.json").read_text(encoding="utf-8"))
b17_list = json.loads((BASE / "raw_facts" / "b17_facts.json").read_text(encoding="utf-8"))
b17_map = {x["slug"]: x for x in b17_list}
tg_map = json.loads((BASE / "raw_facts" / "tg_taplink_facts.json").read_text(encoding="utf-8"))

def get_dims(p: Path):
    out = subprocess.check_output(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(p)], text=True)
    w = int([l.split(":")[1].strip() for l in out.splitlines() if "pixelWidth" in l][0])
    h = int([l.split(":")[1].strip() for l in out.splitlines() if "pixelHeight" in l][0])
    return w, h

global_md5 = set()
enriched_leads = []

for lead in base_data["leads"]:
    slug = lead["slug"]
    b17 = b17_map.get(slug, {})
    tg = tg_map.get(slug, {})

    # Merge verified b17 fields (Single Source of Truth)
    if b17:
        lead["b17_url"] = b17["url"]
        if b17["url"] not in lead["profile_urls"]:
            lead["profile_urls"] = [b17["url"]] + [u for u in lead["profile_urls"] if "b17.ru" not in u]
        lead["last_seen_b17"] = b17.get("last_seen", "")
        lead["activity_status"] = "verified_active_2026"
        if b17.get("last_seen"):
            lead["activity_evidence"] = f"b17.ru: {b17['last_seen']} | " + lead.get("activity_evidence", "")
        lead["price_details"] = b17.get("price_text") or lead["price_details"]
        lead["experience"] = b17.get("experience_years") or lead["experience"]
        if b17.get("education_items"):
            lead["education_items"] = b17["education_items"]
        if b17.get("about_excerpt"):
            lead["about_excerpt"] = b17["about_excerpt"]
        if b17.get("reviews_sample"):
            lead["reviews_sample"] = b17["reviews_sample"]
        c = b17.get("contacts", {})
        if c.get("phone") and not lead.get("phone"):
            lead["phone"] = c["phone"]
        if c.get("phone") and slug == "irina-agapova":
            lead["phone"] = f"{lead['phone']} / {c['phone']}"
        if c.get("metro"):
            lead["metro_or_address"] = f"Москва ({c['metro']})"
    else:
        lead["education_items"] = [lead["education"]]
        lead["about_excerpt"] = tg.get("tg_description") or ""
        lead["reviews_sample"] = []

    if tg:
        lead["tg_description"] = tg.get("tg_description", "")
        lead["tg_posts_sample"] = tg.get("tg_posts", [])[:6]
        if not lead.get("about_excerpt") and lead["tg_posts_sample"]:
            lead["about_excerpt"] = lead["tg_posts_sample"][0][:400]

    # Collect & QA local photos
    folder = ASSETS / slug
    photos = []
    if folder.exists():
        # Sort priority: b17_1 first (studio portrait), then largest pixel area
        candidates = []
        for f in sorted(folder.iterdir()):
            if not f.is_file() or f.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            w, h = get_dims(f)
            if max(w, h) < 300:
                continue  # skip tiny 160x160 thumbs
            md5 = hashlib.md5(f.read_bytes()).hexdigest()
            if md5 in global_md5:
                continue  # enforce zero duplicate photos
            global_md5.add(md5)
            prio = 0 if f.name.startswith("b17_1") else (1 if f.name.startswith("b17_") else 2)
            candidates.append((prio, -(w * h), {
                "filename": f.name,
                "path": str(f),
                "width": w,
                "height": h,
                "md5": md5
            }))
        candidates.sort(key=lambda x: (x[0], x[1]))
        photos = [c[2] for c in candidates]

    lead["local_photos"] = photos
    lead["primary_photo"] = photos[0]["path"] if photos else None
    enriched_leads.append(lead)

# Verify 20/20 have at least 1 high-res unique local photo!
missing_photos = [l["slug"] for l in enriched_leads if not l["local_photos"]]
assert len(enriched_leads) == 20
assert not missing_photos, f"Missing photos for: {missing_photos}"

out_json = BASE / "psychologists_enriched_20.json"
out_json.write_text(json.dumps({
    "meta": {
        "total": 20,
        "all_have_highres_photos": True,
        "total_unique_highres_photos": sum(len(l["local_photos"]) for l in enriched_leads),
        "reference": "https://mediators-production.up.railway.app/salam/ru.html"
    },
    "leads": enriched_leads
}, ensure_ascii=False, indent=2), encoding="utf-8")

# Also refresh CSV for Pasha with updated contacts & b17 URLs
csv_path = BASE / "psychologists_moscow_20.csv"
fieldnames = [
    "id", "name", "source_group", "price_details", "website_status",
    "activity_status", "activity_evidence", "metro_or_address", "title",
    "phone", "telegram", "telegram_channel", "whatsapp", "profile_urls",
    "photo_count", "primary_photo", "sales_angle"
]
with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for l in enriched_leads:
        row = {k: l.get(k, "") for k in fieldnames}
        row["profile_urls"] = " | ".join(l["profile_urls"])
        row["photo_count"] = len(l["local_photos"])
        w.writerow(row)

print(f"OK! 20/20 psychologists enriched. Total unique high-res (>=300px) photos: {sum(len(l['local_photos']) for l in enriched_leads)}")
for l in enriched_leads:
    p0 = l["local_photos"][0]
    print(f"  #{l['id']:02d} {l['name']:<36} | photos={len(l['local_photos'])} (main {p0['width']}x{p0['height']}) | reviews={len(l.get('reviews_sample',[]))} | edu={len(l.get('education_items',[]))} | tg_posts={len(l.get('tg_posts_sample',[]))}")
