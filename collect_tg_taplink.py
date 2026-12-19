import json, re, urllib.request, hashlib
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
ASSETS = BASE / "assets"
ASSETS.mkdir(exist_ok=True)
SCRATCH = BASE / "raw_facts"
SCRATCH.mkdir(exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    return urllib.request.urlopen(req, timeout=15).read()

def download_img(url, out_path):
    data = fetch(url)
    if len(data) < 4000:
        return None
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)
    return {"path": str(out_path), "bytes": len(data), "md5": hashlib.md5(data).hexdigest(), "url": url}

# 1. Taplink pages
taplinks = [
    ("yulia-lobanova", "https://taplink.cc/julialobanova"),
    ("ksenia-dubrovina", "https://taplink.cc/dubrovina_psy"),
]

results = {}

for slug, url in taplinks:
    try:
        html = fetch(url).decode("utf-8", errors="ignore")
        # Extract visible text snippets from JSON/HTML
        imgs = sorted(set(re.findall(r"https://taplink\.st/[^\s\"'<>]+\.(?:jpg|jpeg|png|webp)", html)))
        saved = []
        for idx, img_url in enumerate(imgs[:5], 1):
            ext = img_url.split(".")[-1].split("?")[0][:4]
            info = download_img(img_url, ASSETS / slug / f"taplink_{idx}.{ext}")
            if info:
                saved.append(info)
        # Extract text blocks from taplink JSON payload if present
        texts = re.findall(r'"(?:text|title|value|html)":"([^"]{25,600})"', html)
        clean_texts = []
        for t in texts:
            t = t.encode("utf-8").decode("unicode_escape", errors="ignore")
            t = re.sub(r"<[^>]+>", " ", t)
            t = re.sub(r"\s+", " ", t).strip()
            if t and not t.startswith("http") and t not in clean_texts:
                clean_texts.append(t)
        results[slug] = {"taplink_url": url, "images": saved, "texts": clean_texts[:25]}
        print(f"TAPLINK {slug}: {len(saved)} imgs, {len(clean_texts)} text snippets")
    except Exception as e:
        print(f"TAPLINK {slug}: ERROR {e}")

# 2. Telegram public channels
tg_map = [
    ("daria-lyapkalo", "psyprofi_liapkalo"),
    ("anna-bychkova", "AnnaBcareer"),
    ("anna-mokhova", "vnukiFreida"),
    ("andrey-novozhenin", "mediatorHR"),
    ("maria-mitrofanova", "masha_mitrofanova"),
    ("alexey-zhakun", "ekszist"),
    ("anastasia-eliseeva", "eliseyevapsy"),
    ("yulia-alimova", "julyalimova_psy"),
]

for slug, ch in tg_map:
    url = f"https://t.me/s/{ch}"
    try:
        html = fetch(url).decode("utf-8", errors="ignore")
        entry = results.setdefault(slug, {"images": [], "texts": []})
        # Channel avatar
        avatars = re.findall(r'<img[^>]+src="(https://cdn[^"]+\.jpg)"', html)
        # Post photos (background-image:url('...'))
        post_imgs = re.findall(r"background-image:url\('(https://cdn[^']+)'\)", html)
        all_urls = []
        for u in avatars[:2] + post_imgs[-8:]:
            if u not in all_urls:
                all_urls.append(u)
        saved = []
        for idx, img_url in enumerate(all_urls[:6], 1):
            info = download_img(img_url, ASSETS / slug / f"tg_{idx}.jpg")
            if info:
                saved.append(info)
        entry["images"].extend(saved)

        # Channel description + recent posts text
        desc = re.findall(r'<div class="tgme_channel_info_description">(.*?)</div>', html, re.S)
        desc_clean = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", desc[0])).strip() if desc else ""
        posts_raw = re.findall(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', html, re.S)
        posts_clean = []
        for p in posts_raw[-10:]:
            txt = re.sub(r"<br\s*/?>", "\n", p)
            txt = re.sub(r"<[^>]+>", "", txt)
            txt = re.sub(r"\n{3,}", "\n\n", txt).strip()
            if len(txt) >= 60:
                posts_clean.append(txt[:900])
        entry["tg_channel"] = f"@{ch}"
        entry["tg_description"] = desc_clean
        entry["tg_posts"] = posts_clean
        print(f"TG {slug} (@{ch}): {len(saved)} imgs, {len(posts_clean)} posts")
    except Exception as e:
        print(f"TG {slug} (@{ch}): ERROR {e}")

(SCRATCH / "tg_taplink_facts.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved raw_facts/tg_taplink_facts.json")
