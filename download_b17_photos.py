import urllib.request, hashlib, subprocess, json
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
ASSETS = BASE / "assets"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Referer": "https://www.b17.ru/"}

b17_photos = {
    "sergey-krichevskiy": [
        "https://www.b17.ru/foto/users/user_886955_900.jpg",
        "https://www.b17.ru/foto/uploaded/upl_1729291372_886955_vd7r2.jpg",
        "https://www.b17.ru/foto/uploaded/upl_1678866386_886955_e8qwx.jpg",
    ],
    "alena-blischenko": [
        "https://www.b17.ru/foto/users/user_202677_900.jpg?v=1797457984",
        "https://www.b17.ru/foto/uploaded/upl_1663882730_202677_2n8fy.png",
        "https://www.b17.ru/foto/uploaded/upl_1663882750_202677_uy1gy.png",
    ],
    "anton-yastrebov": [
        "https://www.b17.ru/foto/users/user_1408795_900.jpg?v=1797324168",
    ],
    "oleg-surkov": [
        "https://www.b17.ru/foto/users/user_5865_900.jpg",
        "https://www.b17.ru/foto/uploaded/upl_1791126966_5865_5betw.jpg",
    ],
    "valeria-perekrestova": [
        "https://www.b17.ru/foto/users/user_1051308_900.jpg",
    ],
    "elena-ipatova": [
        "https://www.b17.ru/foto/users/user_611371_900.jpg",
    ],
    "tatyana-egorova": [
        "https://www.b17.ru/foto/users/user_1173228_900.jpg",
    ],
    "anastasia-kozhevnikova": [
        "https://www.b17.ru/foto/users/user_1317258_900.jpg",
    ],
    "irina-agapova": [
        "https://www.b17.ru/foto/users/user_720526_900.jpg",
    ],
    "yulia-lobanova": [
        "https://www.b17.ru/foto/users/user_1144976_900.jpg",
    ],
    "ksenia-dubrovina": [
        "https://www.b17.ru/foto/users/user_668442_900.jpg",
    ],
    "alexey-zhakun": [
        "https://www.b17.ru/foto/users/user_1059490_900.jpg",
    ],
}

ok, fail = 0, 0
for slug, urls in b17_photos.items():
    for idx, u in enumerate(urls, 1):
        ext = "png" if ".png" in u else "jpg"
        out = ASSETS / slug / f"b17_{idx}.{ext}"
        try:
            req = urllib.request.Request(u, headers=HEADERS)
            data = urllib.request.urlopen(req, timeout=15).read()
            if data[:4] == b"<htm" or len(data) < 4000:
                print(f"FAIL {slug} #{idx}: non-image or too small ({len(data)} bytes)")
                fail += 1
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            sips = subprocess.check_output(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(out)], text=True)
            w = [l.split(":")[1].strip() for l in sips.splitlines() if "pixelWidth" in l][0]
            h = [l.split(":")[1].strip() for l in sips.splitlines() if "pixelHeight" in l][0]
            print(f"OK {slug}/{out.name}: {w}x{h} ({len(data)//1024} KB)")
            ok += 1
        except Exception as e:
            print(f"ERR {slug} #{idx}: {e}")
            fail += 1
print(f"Done: {ok} OK, {fail} failed")
