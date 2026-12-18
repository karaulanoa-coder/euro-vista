"""Забирает готовые новости из Google Таблицы «Новости euro-vista.net — Автопостинг» (лист News).

Gemini (запланированное действие в приложении) каждый день добавляет строки со status = ready.
Скрипт читает лист как CSV (ссылка в переменной NEWS_SHEET_CSV_URL), берёт строки ready,
которых ещё нет на сайте, скачивает картинки с Google Диска и пишет source/news/items/<id>.json.
Уже опубликованные новости не трогает, поэтому правки в JSON таблица не перетирает.

Запуск из корня репозитория: python source/news/sync_news.py
"""
import csv, datetime as dt, io, json, os, re, sys
import requests
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
ITEMS = os.path.join(ROOT, "items")
IMG = os.path.join(ROOT, "..", "src", "img")          # base уже содержит news/
CSV_URL = os.environ.get("NEWS_SHEET_CSV_URL", "").strip()
FALLBACK = {"travel": "weekend-cover", "events": "christmas-cover", "ukrainians": "docs-cover"}
UA = {"User-Agent": "Mozilla/5.0 (EuroVista news sync)"}


def log(*a):
    print(dt.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def clean_html(h):
    h = h or ""
    h = re.sub(r"<a\b[^>]*>(.*?)</a>", r"\1", h, flags=re.S | re.I)        # без внешних ссылок
    h = re.sub(r"<(/?)strong>", r"<\1b>", h, flags=re.I)
    h = re.sub(r"<(/?)h3>", r"<\1h2>", h, flags=re.I)
    h = re.sub(r"</?(?!(?:p|h2|ul|li|b)\b)[a-z0-9]+[^>]*>", "", h, flags=re.I)
    h = re.sub(r"<(p|h2|ul|li|b)\s[^>]*>", r"<\1>", h, flags=re.I)
    return h.strip()


def slugify(s):
    s = re.sub(r"[^a-z0-9-]+", "-", (s or "").lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)[:70]


def drive_direct(url):
    url = (url or "").strip()
    m = re.search(r"/file/d/([\w-]+)", url) or re.search(r"[?&]id=([\w-]+)", url)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    return url


def save_image(url, base, sizes):
    """Скачивает картинку, обрезает до 16:9 и сохраняет WebP нужных ширин. True — если получилось."""
    if not url:
        return False
    try:
        r = requests.get(drive_direct(url), headers=UA, timeout=60, allow_redirects=True)
        if r.status_code != 200 or r.headers.get("content-type", "").startswith("text/html"):
            log("image not downloadable (нет доступа по ссылке?):", url, r.status_code)
            return False
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
    except Exception as e:
        log("image failed:", url, e)
        return False
    w, h = im.size
    tw, th = (w, round(w * 9 / 16)) if w * 9 / 16 <= h else (round(h * 16 / 9), h)
    left, top = (w - tw) // 2, (h - th) // 2
    im = im.crop((left, top, left + tw, top + th))
    os.makedirs(os.path.join(IMG, "news"), exist_ok=True)
    for W in sizes:
        im.resize((W, round(W * 9 / 16)), Image.LANCZOS).save(os.path.join(IMG, f"{base}-{W}.webp"), "WEBP", quality=76, method=6)
    return True


def existing_slugs():
    out = set()
    for f in os.listdir(ITEMS):
        if f.endswith(".json"):
            d = json.load(open(os.path.join(ITEMS, f), encoding="utf-8"))
            out.add(d.get("slug", {}).get("ru", ""))
            out.add(d["id"])
    return out


def main():
    if not CSV_URL:
        log("NEWS_SHEET_CSV_URL не задан — пропускаю"); return
    os.makedirs(ITEMS, exist_ok=True)
    r = requests.get(CSV_URL, headers=UA, timeout=60)
    r.raise_for_status()
    r.encoding = "utf-8"
    rows = list(csv.DictReader(io.StringIO(r.text)))
    seen = existing_slugs()
    added = 0
    for row in rows:
        row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        if row.get("status", "").lower() != "ready":
            continue
        date = row.get("date", "")[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            log("skip: bad date", row.get("date")); continue
        s_ru, s_uk = slugify(row.get("slug_ru")), slugify(row.get("slug_uk")) or slugify(row.get("slug_ru"))
        nid = f"{date}-{s_ru}"
        if not s_ru or s_ru in seen or nid in seen:
            continue
        need = ["title_ru", "lead_ru", "body_html_ru", "title_uk", "lead_uk", "body_html_uk"]
        miss = [k for k in need if not row.get(k)]
        if miss:
            log("skip", nid, "нет полей:", miss); continue
        cat = row.get("category", "travel").lower()
        cat = cat if cat in FALLBACK else "travel"
        img_ok = save_image(row.get("image_url"), f"news/{nid}", (1600, 800))
        body_ok = save_image(row.get("body_image_url"), f"news/{nid}-2", (1200,))
        item = {
            "id": nid, "date": date, "category": cat,
            "is_rules": row.get("is_rules", "").lower() in ("yes", "да", "true", "1", "так"),
            "source_urls": [u for u in re.split(r"[\s,;]+", row.get("source_url", "")) if u.startswith("http")],
            "source_names": [s for s in [row.get("source_name", "")] if s],
            "slug": {"ru": s_ru, "uk": s_uk},
            "image": f"news/{nid}" if img_ok else FALLBACK[cat],
            "image_generated": img_ok,
            "image_alt": {"ru": row.get("image_alt_ru") or row["title_ru"], "uk": row.get("image_alt_uk") or row["title_uk"]},
            "grounded": True, "reviewed": False, "from": "gemini-app",
        }
        if body_ok:
            item["body_image"] = f"news/{nid}-2"
            item["body_image_alt"] = {"ru": row.get("body_image_alt_ru") or row["title_ru"],
                                      "uk": row.get("body_image_alt_uk") or row["title_uk"]}
        for lang in ("ru", "uk"):
            item[lang] = {
                "title": row[f"title_{lang}"], "lead": row[f"lead_{lang}"],
                "seo_title": row.get(f"seo_title_{lang}") or row[f"title_{lang}"],
                "desc": row.get(f"desc_{lang}") or row[f"lead_{lang}"],
                "html": clean_html(row[f"body_html_{lang}"]),
            }
        json.dump(item, open(os.path.join(ITEMS, f"{nid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        seen.update({s_ru, nid}); added += 1
        log("added", nid, "| обложка:", "своя" if img_ok else "запасная", "| вторая картинка:", "да" if body_ok else "нет")
    log("новых новостей:", added)


if __name__ == "__main__":
    main()
