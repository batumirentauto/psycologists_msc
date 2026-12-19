import urllib.request, subprocess
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
ASSETS = BASE / "assets"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Referer": "https://www.b17.ru/"}

urls = {
    "daria-lyapkalo": [
        ("b17_1.jpg", "https://www.b17.ru/foto/users/user_213117_900.jpg"),
        ("b17_2.jpg", "https://www.b17.ru/foto/uploaded/upl_1754243216_213117_zypms.jpg"),
        ("b17_3.jpg", "https://www.b17.ru/foto/uploaded/upl_1754243897_213117_6eucn.jpg"),
    ],
    "anna-bychkova": [
        ("b17_1.jpg", "https://www.b17.ru/foto/users/user_861503_900.jpg"),
    ],
    "anna-mokhova": [
        ("b17_1.jpg", "https://www.b17.ru/foto/users/user_975399_900.jpg"),
        ("b17_2.jpg", "https://www.b17.ru/foto/uploaded/upl_1700127123_975399_xv2cb.jpg"),
    ],
    "andrey-novozhenin": [
        ("b17_1.jpg", "https://www.b17.ru/foto/users/user_1127777_900.jpg"),
    ],
    "sergey-khoma": [
        ("ya_1_portrait.jpg", "https://avatars.mds.yandex.net/get-maps-adv-crm/3695124/2a00000195d175eb10ca0d7be01b255a5b85/landing_logo"),
        ("ya_2_banner.jpg", "https://avatars.mds.yandex.net/get-maps-adv-crm/11387709/2a00000195d175eb1441b41de5bca69573b9/landing_background"),
    ],
}

for slug, items in urls.items():
    for fname, u in items:
        out = ASSETS / slug / fname
        try:
            req = urllib.request.Request(u, headers=HEADERS)
            data = urllib.request.urlopen(req, timeout=15).read()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            sips = subprocess.check_output(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(out)], text=True)
            w = [l.split(":")[1].strip() for l in sips.splitlines() if "pixelWidth" in l][0]
            h = [l.split(":")[1].strip() for l in sips.splitlines() if "pixelHeight" in l][0]
            print(f"OK {slug}/{fname}: {w}x{h} ({len(data)//1024} KB)")
        except Exception as e:
            print(f"ERR {slug}/{fname}: {e}")
