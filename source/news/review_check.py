"""Быстрая проверка новостей за день: штампы, правила, картинки.
Запуск из корня репозитория: python3 source/news/review_check.py [YYYY-MM-DD]
"""
import datetime as dt, json, os, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("g", os.path.join(HERE, "gemini_news.py"))
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)

day = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).date().isoformat()
items = [f for f in sorted(os.listdir(g.ITEMS)) if f.startswith(day) and f.endswith(".json")]
print(f"Новости за {day}: {len(items)}")
for f in items:
    n = json.load(open(os.path.join(g.ITEMS, f)))
    ru = g.stop_hits(n["ru"]["title"] + n["ru"]["lead"] + n["ru"]["html"], g.STOP_RU)
    uk = g.stop_hits(n["uk"]["title"] + n["uk"]["lead"] + n["uk"]["html"], g.STOP_UK)
    img = os.path.join(HERE, "..", "src", "img", n["image"] + "-1600.webp")
    print(f"\n— {f}\n  RU: {n['ru']['title']}\n  UA: {n['uk']['title']}\n  категория: {n['category']}"
          f" | правила для украинцев: {'ДА — сверить с источниками' if n.get('is_rules') else 'нет'}"
          f"{' | ПОИСК БЫЛ НЕДОСТУПЕН — сверить ВСЕ факты' if n.get('grounded') is False else ''}"
          f" | картинка: {'сгенерирована' if n.get('image_generated') else 'запасная'} {'OK' if os.path.exists(img) else 'НЕТ ФАЙЛА'}"
          f" | проверено: {n.get('reviewed')}")
    print(f"  штампы RU: {ru or '—'}\n  штампы UA: {uk or '—'}")
    if n.get("is_rules"):
        print("  источники:", *n.get("source_urls", []), sep="\n    ")
