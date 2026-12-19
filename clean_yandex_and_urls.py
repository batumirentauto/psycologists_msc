import json, re
from pathlib import Path

SITES = Path("/Users/workpc/Documents/психологи мск/sites")

# 1. Clean content_11_15.json
p11 = SITES / "content_11_15.json"
arr11 = json.loads(p11.read_text(encoding="utf-8"))
for obj in arr11:
    slug = obj["slug"]
    if slug == "anastasia-kozhevnikova":
        obj["credentials"]["cards"][2]["desc"] = "Обучение в Институте практической психологии «ИМАТОН» по консультированию и работе с теневыми чувствами (480 ч.), регулярная личная психоаналитическая терапия и частная практика в Москве."
        obj["publications"]["cards"][3] = {
            "tag": "Авторские материалы",
            "title": "Статьи и разборы по психоанализу и коучингу",
            "desc": "Регулярные публикации о внутренних опорах, личных границах, выходе из кризисов и работе с теневыми чувствами без нарушения конфиденциальности клиентов."
        }
    elif slug == "anna-mokhova":
        obj["credentials"]["cards"][2]["desc"] = "Действительный член Российского психологического общества (РПО), кандидат в Международное общество ТФП (ISTFP), ведущая терапевтических групп и супервизор. Автор книги «Ты не одна»."
        obj["credentials"]["cards"][2]["footer"] = "Член РПО · Кандидат в ISTFP"
    elif slug == "irina-agapova":
        obj["publications"]["cards"][3] = {
            "tag": "Опыт и формат",
            "title": "Более 30 отзывов и международная практика",
            "desc": "Очный приём в центре Москвы (Сретенский бульвар, м. Тургеневская / Чистые пруды) и онлайн-сессии для клиентов по всему миру с возможностью оплаты в EUR и USD."
        }
    elif slug == "andrey-novozhenin":
        obj["hero"]["points"][2] = "Автор бизнес-канала @mediatorHR и практических разборов переговоров"
        obj["credentials"]["cards"][2]["desc"] = "Очный приём в центре Москвы (ул. Мясницкая, 24/7с3, м. Тургеневская / Чистые пруды), онлайн-сопровождение по всему миру и авторский канал @mediatorHR."
        obj["credentials"]["cards"][2]["footer"] = "Москва · ул. Мясницкая · Онлайн"
    elif slug == "sergey-khoma":
        obj["credentials"]["cards"][1]["footer"] = "ЦАО · м. Таганская / Марксистская"

p11.write_text(json.dumps(arr11, ensure_ascii=False, indent=2), encoding="utf-8")

# 2. Clean content_16_20.json (remove raw unclickable domains in prose)
p16 = SITES / "content_16_20.json"
arr16 = json.loads(p16.read_text(encoding="utf-8"))
for obj in arr16:
    slug = obj["slug"]
    if slug == "maria-mitrofanova":
        for card in obj["credentials"]["cards"]:
            card["desc"] = card["desc"].replace(" (Practik.pro)", "")
    elif slug == "alexey-zhakun":
        for card in obj["credentials"]["cards"]:
            card["desc"] = card["desc"].replace("peer-works.org", "образовательном проекте Peer Works")
            if card["footer"] == "a.zhakun@peer-works.org":
                card["footer"] = "Клинический психолог · Супервизор"

p16.write_text(json.dumps(arr16, ensure_ascii=False, indent=2), encoding="utf-8")

# Verify zero Yandex / rating 4.x / dead URLs across all 20 content files
bad_pats = [r"Яндекс", r"рейтинг\s*4\.", r"b17\.ru/", r"taplink\.cc", r"clients\.site", r"psyrus\.ru", r"Practik\.pro"]
hits = []
for fn in ["content_01_05.json", "content_06_10.json", "content_11_15.json", "content_16_20.json"]:
    txt = (SITES / fn).read_text(encoding="utf-8")
    for pat in bad_pats:
        if re.search(pat, txt, re.I):
            hits.append(f"{fn}: {pat}")
assert not hits, f"Still found: {hits}"
print("CLEANED OK: 0 Yandex/4.x/dead-URL mentions across all 20 sites!")
