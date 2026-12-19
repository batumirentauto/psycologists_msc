import json, csv, hashlib, subprocess
from pathlib import Path

BASE = Path("/Users/workpc/Documents/психологи мск")
ASSETS = BASE / "assets"

# Explicitly whitelisted visually verified photos per psychologist (zero memes/cards/collages/wrong faces!)
VERIFIED_PHOTOS = {
    "daria-lyapkalo": ["b17_1.jpg"],
    "yulia-lobanova": ["b17_1.jpg", "taplink_1.jpg"],
    "anna-bychkova": ["b17_1.jpg"],
    "sergey-krichevskiy": ["b17_1.jpg", "b17_2.jpg"],
    "anton-yastrebov": ["b17_1.jpg"],
    "oleg-surkov": ["b17_1.jpg"],
    "valeria-perekrestova": ["b17_1.jpg"],
    "alena-blischenko": ["b17_1.jpg"],
    "elena-ipatova": ["b17_1.jpg"],
    "tatyana-egorova": ["b17_1.jpg"],
    "anastasia-kozhevnikova": ["b17_1.jpg"],
    "anna-mokhova": ["b17_1.jpg", "b17_2.jpg"],
    "irina-agapova": ["b17_1.jpg"],
    "andrey-novozhenin": ["b17_1.jpg"],
    "sergey-khoma": ["ya_2_banner.jpg", "ya_1_portrait.jpg"],
    "maria-mitrofanova": ["tg_og_masha_mitrofanova.jpg", "tg_og_mitrofanova_masha.jpg"],
    "ksenia-dubrovina": ["b17_1.jpg", "taplink_1.jpg"],
    "alexey-zhakun": ["b17_1.jpg"],
    "anastasia-eliseeva": ["tg_4.jpg", "tg_6.jpg", "tg_2.jpg", "tg_3.jpg"],
    "yulia-alimova": ["taplink_1.jpg"],
}

# Add newly extracted b17 profiles for #01, #03, #12, #14
extra_b17 = {
    "daria-lyapkalo": {
        "url": "https://www.b17.ru/d_lyapkalo/",
        "last_seen": "была сегодня",
        "price_text": "Личный приём: от 8 000 ₽ | Онлайн: от 3 000 ₽",
        "education_items": [
            "РГПУ им. А.И. Герцена (2001–2006)",
            "ИПК «Новый век» — Психологическое консультирование, 1200 ч. (2018)",
            "ИПК «Новый век» — Когнитивно-поведенческая терапия, 640 ч. (2017)",
            "ИПК «Новый век» — Арт-терапия, Групповая динамика, Архетипы психики (2016–2017)"
        ],
        "about_excerpt": "Вхожу в ТОП-3 лучших психологов по версии B17. Опытный психолог, супервизор, системный семейный терапевт. Помогаю справиться даже с самой сложной проблемой в отношениях с партнёром, выстроить личные границы и самооценку.",
        "reviews_sample": [
            {"author": "Регина Хабибуллина", "date": "16 декабря 2026", "text": "Терапевтическая группа для людей в созависимых отношениях. Спасибо вам большое — тема не теряет актуальности, и ваша работа помогает взглянуть на отношения трезво и бережно."},
            {"author": "Анжелика", "date": "13 декабря 2026", "text": "На семейной терапии вы помогли мне пройти через шок от предательства, вернуть желание жить дальше и сохранить семью. Ваша поддержка без осуждения помогла нам найти силы."}
        ]
    },
    "anna-bychkova": {
        "url": "https://www.b17.ru/annabcareer/",
        "last_seen": "была вчера",
        "price_text": "Личный приём в Москве: 7 000 ₽ | Онлайн: от 3 000 ₽",
        "experience_years": "17 лет опыта в HR (ex-HRD в IT), психолог КПТ, карьерный коуч ICF",
        "education_items": [
            "МПГУ — Педагогика и психология (2002–2007)",
            "Ассоциация КПТ — Базовый курс когнитивно-поведенческой психотерапии, 311 ч. (2025)",
            "Московская школа практической психологии — Практики карьерного консультирования, 272 ч. (2022)",
            "Academy 5 Prism — International Level Coaching (Level 1 ICF), 76 ч. (2023)",
            "Международный Эриксоновский университет коучинга — Командный коучинг (2023)"
        ],
        "about_excerpt": "Карьерный коуч, психолог КПТ, эксперт по профессиональному развитию и самоопределению, ex-HRD в IT (17 лет в HR). Помогаю преодолеть кризисы в отношениях с работой, перфекционизм и выгорание.",
        "reviews_sample": [
            {"author": "Камила Алдиярова", "date": "6 октября 2026", "text": "Анна помогла мне как коуч сформулировать карьерные цели, обозначили мои сильные стороны как специалиста и как личности и куда точно не нужно двигаться."},
            {"author": "Мария", "date": "17 июня 2026", "text": "Являясь клиентом психоаналитика более 5 лет, с Анной я смогла чётко и структурно решить профессиональный запрос. Анна точно нашла своё призвание!"},
            {"author": "Марта", "date": "3 мая 2026", "text": "Обращалась к Анне за профориентацией для смены карьеры. Провели анализ личности, определили сильные стороны, ценности и мотивацию."}
        ]
    },
    "anna-mokhova": {
        "url": "https://www.b17.ru/mohova_anna/",
        "last_seen": "была 10 дней назад",
        "price_text": "Онлайн и очно: 7 000 ₽ (50 мин) | Парная: 9 000 ₽ (50 мин) | Супервизия: 5 000 ₽",
        "experience_years": "Практикует с 2006 года (20 лет стажа), член РПО, кандидат в ISTFP",
        "education_items": [
            "РГГУ — Психолог, преподаватель психологии (2001–2006)",
            "Международный Институт Расстройств Личности — Психотерапия, фокусированная на переносе (ТФП), 256 ч. (2025)",
            "Институт Расстройств Личности — Введение в ТФП, дидактический уровень, 72 ч. (2023)",
            "Член Российского психологического общества (РПО), кандидат в ISTFP; супервизии у Лоры Лирад и Веро Штайнер",
            "Автор книги «Ты не одна. Как забыть одиночество и найти счастье внутри себя» (изд. «Питер»)"
        ],
        "about_excerpt": "Психоаналитический психолог, ТФП-терапевт, ведущая терапевтических групп, супервизор. Практикую с 2006 года. Член РПО и Русскоязычного общества терапии, фокусированной на переносе.",
        "reviews_sample": []
    },
    "andrey-novozhenin": {
        "url": "https://www.b17.ru/novozhenin_andrey/",
        "last_seen": "был 5 дней назад",
        "price_text": "Личный приём в Москве: 5 000 ₽ | Онлайн: от 5 000 ₽ (семейные/медиация до 20 000 ₽)",
        "education_items": [
            "Программа профессиональной переподготовки «Медиация: споры, конфликты, право, бизнес», 600 ч. (2019)",
            "Психолого-педагогическая помощь, 540 ч. (2022)",
            "Теория и практика психологического консультирования в сексологии, 144 ч. (2022)"
        ],
        "about_excerpt": "Как сохранить бизнес, отношения и себя, когда ставки слишком высоки. Не даю пустых советов «как правильно жить» и лозунгов про «будь сильным» — работаю на стратегию, спокойствие и решение конфликта.",
        "reviews_sample": [
            {"author": "Ксения", "date": "28 июля 2025", "text": "Когда мы обратились к Андрею Юрьевичу, в семье был полный разлад, и казалось, что без суда и громких скандалов не обойтись. Результат выше всех похвал!"},
            {"author": "Ульяна", "date": "27 июля 2025", "text": "Обратилась к психологу-медиатору в очень сложный период, когда казалось, что найти общий язык с близким человеком невозможно. Сразу почувствовала поддержку и понимание."},
            {"author": "Татьяна", "date": "27 июля 2025", "text": "Выражаю искреннюю благодарность за профессиональную и эффективную помощь в урегулировании имущественного спора. Удалось достичь взаимовыгодного решения."}
        ]
    }
}

def get_dims(p: Path):
    out = subprocess.check_output(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(p)], text=True)
    w = int([l.split(":")[1].strip() for l in out.splitlines() if "pixelWidth" in l][0])
    h = int([l.split(":")[1].strip() for l in out.splitlines() if "pixelHeight" in l][0])
    return w, h

data = json.loads((BASE / "psychologists_enriched_20.json").read_text(encoding="utf-8"))

md5_set = set()
for lead in data["leads"]:
    slug = lead["slug"]
    # Merge extra b17 data if present
    if slug in extra_b17:
        ex = extra_b17[slug]
        lead["b17_url"] = ex["url"]
        lead["profile_urls"] = [ex["url"]] + [u for u in lead["profile_urls"] if "b17.ru" not in u]
        lead["last_seen_b17"] = ex["last_seen"]
        lead["activity_status"] = "verified_active_2026"
        lead["activity_evidence"] = f"b17.ru: {ex['last_seen']} | " + lead.get("activity_evidence", "")
        lead["price_details"] = ex["price_text"]
        if ex.get("experience_years"):
            lead["experience"] = ex["experience_years"]
        lead["education_items"] = ex["education_items"]
        lead["about_excerpt"] = ex["about_excerpt"]
        if ex.get("reviews_sample"):
            lead["reviews_sample"] = ex["reviews_sample"]

    # Apply strict visually-verified photo whitelist
    wl = VERIFIED_PHOTOS[slug]
    folder = ASSETS / slug
    photos = []
    for fname in wl:
        p = folder / fname
        assert p.exists(), f"Missing whitelisted photo: {p}"
        w, h = get_dims(p)
        md5 = hashlib.md5(p.read_bytes()).hexdigest()
        assert md5 not in md5_set, f"Duplicate MD5: {p}"
        md5_set.add(md5)
        photos.append({"filename": fname, "path": str(p), "width": w, "height": h, "md5": md5, "visually_verified": True})
    lead["local_photos"] = photos
    lead["primary_photo"] = photos[0]["path"]
    lead["photo_verified"] = True

data["meta"]["photos_visually_verified"] = True
data["meta"]["total_unique_highres_photos"] = sum(len(l["local_photos"]) for l in data["leads"])
(BASE / "psychologists_enriched_20.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

# Refresh CSV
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
    for l in data["leads"]:
        row = {k: l.get(k, "") for k in fieldnames}
        row["profile_urls"] = " | ".join(l["profile_urls"])
        row["photo_count"] = len(l["local_photos"])
        w.writerow(row)

print(f"OK! All 20/20 psychologists visually verified! Total clean portraits: {len(md5_set)} (0 duplicates).")
