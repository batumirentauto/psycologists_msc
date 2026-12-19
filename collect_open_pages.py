import urllib.request, re, hashlib, json
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
ASSETS = BASE / "assets"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    return urllib.request.urlopen(req, timeout=15).read()

def save_img(url, path):
    try:
        data = fetch(url)
        if len(data) < 5000:
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return {"path": str(path), "bytes": len(data), "md5": hashlib.md5(data).hexdigest(), "url": url}
    except Exception as e:
        return None

targets = [
    ("sergey-khoma", "https://psiholog-sergey-khoma.clients.site"),
    ("oleg-surkov", "https://psynavigator.ru/psychologists/1284"),
    ("alena-blischenko", "https://psy-practice.com/collectors/blischenko_alena_viktorovna/"),
]

out = {}
for slug, url in targets:
    try:
        html = fetch(url).decode("utf-8", errors="ignore")
        imgs = sorted(set(re.findall(r"https?://[^\s\"'<>]+\.(?:jpg|jpeg|png|webp)", html)))
        # Filter out obvious icons/logos
        good_imgs = [u for u in imgs if not any(k in u.lower() for k in ["favicon", "logo", "icon", "sprite", "svg", "metrica", "vk.com/rtrg"])]
        saved = []
        for idx, u in enumerate(good_imgs[:6], 1):
            ext = u.split(".")[-1].split("?")[0][:4]
            info = save_img(u, ASSETS / slug / f"web_{idx}.{ext}")
            if info:
                saved.append(info)
        out[slug] = {"source_url": url, "images": saved}
        print(f"{slug}: found {len(good_imgs)} candidate imgs, saved {len(saved)}")
    except Exception as e:
        print(f"{slug}: ERROR {e}")

(BASE / "raw_facts" / "open_pages_facts.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
