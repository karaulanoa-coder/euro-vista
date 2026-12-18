"""Ежедневные новости EuroVista: Gemini ищет, пишет (RU + UA) и рисует картинку.

Запуск: python source/news/gemini_news.py  (из корня репозитория)
Нужна переменная окружения GEMINI_API_KEY.
Результат: source/news/items/<id>.json и source/src/img/news/<id>-1600.webp / -800.webp
Сборку и публикацию делает GitHub Actions (.github/workflows/news.yml).
"""
import base64, datetime as dt, io, json, os, re, sys, time
import xml.etree.ElementTree as ET
import requests
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))          # source/news
ITEMS = os.path.join(ROOT, "items")
IMG = os.path.join(ROOT, "..", "src", "img", "news")
API = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
KEY = os.environ.get("GEMINI_API_KEY", "")

# Модели: первая доступная из списка. Можно переопределить через переменные окружения.
TEXT_MODELS = [m for m in os.environ.get("GEMINI_TEXT_MODELS", "gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3.5-flash-lite").split(",") if m]
IMAGE_MODELS = [m for m in os.environ.get("GEMINI_IMAGE_MODELS", "gemini-3.1-flash-image,gemini-3.1-flash-lite-image,gemini-2.5-flash-image").split(",") if m]

MAX_ITEMS = 2
MIN_ITEMS = 1

# RSS — дополнительные кандидаты к поиску Google (если лента недоступна, она просто пропускается)
FEEDS = [
    "https://www.tagesschau.de/index~rss2.xml",
    "https://rss.dw.com/rdf/rss-ru-all",
    "https://rss.dw.com/rdf/rss-ukr-all",
    "https://www.swr.de/swraktuell/baden-wuerttemberg/index~rss2.xml",
]

# Слова и обороты, которых в тексте быть не должно (ИИ-штампы и канцелярит).
STOP_RU = ["уникальн", "незабываем", "неповторим", "волшебн", "сказочн", "окунитесь", "погрузитесь", "в самом сердце",
           "откройте для себя", "не просто", "стоит отметить", "важно отметить", "следует отметить", "в заключение",
           "подводя итог", "таким образом", "в рамках", "является", "осуществля", "данный", "данная", "данное",
           "широкий спектр", "играет важную роль", "ключев", "эксклюзивн", "идеальн", "бесшовн", "на сегодняшний день",
           "в современном мире", "не секрет", "давайте", "!"]
STOP_UK = ["унікальн", "незабутн", "неповторн", "чарівн", "казков", "зануртеся", "у самому серці", "відкрийте для себе",
           "не просто", "варто зазначити", "важливо зазначити", "слід зазначити", "на завершення", "підсумовуючи",
           "таким чином", "в рамках", "у рамках", "являється", "здійсню", "даний", "дана", "дане", "широкий спектр",
           "відіграє важливу роль", "ключов", "ексклюзивн", "ідеальн", "на сьогоднішній день", "у сучасному світі",
           "не секрет", "давайте", "!"]

STYLE = """Ты редактор новостей сайта EuroVista (euro-vista.net). EuroVista организует групповые поездки по Европе
для русскоязычных и украиноязычных жителей Баден-Вюртемберга (Германия). Читатели: люди, которые живут в Германии,
многие из Украины, в том числе со статусом временной защиты (§24 AufenthG).

Темы новостей (только то, что практически полезно читателю):
- поездки из Германии и по Европе: забастовки и изменения в Deutsche Bahn и авиакомпаниях, правила въезда, Шенген,
  EES/ETIAS, границы, билеты и проездные (Deutschlandticket), дороги, погода, которая ломает поездки;
- события и праздники в Баден-Вюртемберге и соседних странах, куда можно съездить;
- жизнь украинцев в Германии: §24, Ausländerbehörde, Jobcenter, пособия, документы, поездки в Украину и обратно.
Не пиши о войне, политике и криминале, если у новости нет прямых практических последствий для читателя.

Как писать:
- Живой разговорный язык, как пишет хороший журналист для своих. Короткие абзацы по 2–3 предложения.
- Первое предложение сразу говорит, что произошло и кого это касается. Без вступлений и общих слов.
- Конкретика: даты, города, суммы, сроки, названия. Только факты из найденных источников. Ничего не придумывай:
  ни цифр, ни цитат, ни деталей. Если факта нет в источнике, не пиши его.
- Один короткий блок «Что это значит для вас» с практическим советом, только если совет реальный.
- Без штампов и канцелярита: никаких «уникальный», «незабываемый», «стоит отметить», «важно отметить», «является»,
  «осуществляет», «данный», «в рамках», «таким образом», «в заключение», «ключевой», «не просто X, а Y».
- Без восклицательных знаков, риторических вопросов, эмодзи и обращений «давайте».
- Ссылки в тексте не ставь. Если новость о правилах (законы, §24, пособия, документы), назови источник словами:
  «по данным BAMF», «как сообщило правительство Германии».
- Украинская версия пишется естественным украинским языком, а не дословным переводом, без русизмов.
- Объём: 180–380 слов в каждой версии. HTML только из тегов <p>, <h2>, <ul>, <li>, <b>.
"""

SCHEMA_HINT = """Верни ТОЛЬКО JSON без пояснений, массив из 1–2 объектов:
[{
 "category": "travel" | "events" | "ukrainians",
 "is_rules": true | false,              // true, если новость о правилах/законах/пособиях/документах для украинцев
 "source_urls": ["https://..."],        // первоисточники, по которым написан текст
 "source_names": ["..."],
 "slug_ru": "latinica-cherez-defis",    // 3–7 слов транслитом, без даты
 "slug_uk": "latynka-cherez-defis",
 "ru": {"title": "...", "lead": "1–2 предложения", "seo_title": "до 60 знаков", "desc": "до 155 знаков", "html": "<p>...</p>"},
 "uk": {"title": "...", "lead": "...", "seo_title": "...", "desc": "...", "html": "<p>...</p>"},
 "image_prompt": "English prompt for an editorial photo illustration of the topic",
 "image_alt": {"ru": "...", "uk": "..."}
}]"""


def log(*a):
    print(dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%S"), *a, flush=True)


def call(model, body, timeout=180):
    r = requests.post(API.format(m=model), params={"key": KEY}, json=body, timeout=timeout)
    if r.status_code != 200:
        msg = r.text
        try:
            err = r.json().get("error", {})
            msg = err.get("message", "")[:200]
            for d in err.get("details", []):
                for v in d.get("violations", []):
                    msg += f" | {v.get('quotaId','')} {v.get('quotaValue','')}"
        except Exception:
            msg = msg[:300]
        raise RuntimeError(f"{model}: HTTP {r.status_code} {msg}")
    return r.json()


GROUNDED = {"ok": True}


def call_text(body):
    last = None
    variants = [body]
    if "tools" in body:  # если поиск Google недоступен на этом тарифе — пробуем без него
        variants.append({k: v for k, v in body.items() if k != "tools"})
    for attempt, b in enumerate(variants):
        for m in TEXT_MODELS:
            try:
                j = call(m, b)
                parts = j["candidates"][0]["content"]["parts"]
                return "".join(p.get("text", "") for p in parts), m
            except Exception as e:  # модель недоступна — пробуем следующую
                last = e; log("text model failed:", e)
        if attempt == 0 and len(variants) > 1:
            log("retrying without google_search")
            GROUNDED["ok"] = False
    raise RuntimeError(f"no text model worked: {last}")


def fetch_feeds():
    out = []
    for url in FEEDS:
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "EuroVistaNewsBot/1.0"})
            root = ET.fromstring(r.content)
            for it in list(root.iter("{http://purl.org/rss/1.0/}item")) + list(root.iter("item")):
                t = (it.findtext("title") or it.findtext("{http://purl.org/rss/1.0/}title") or "").strip()
                l = (it.findtext("link") or it.findtext("{http://purl.org/rss/1.0/}link") or "").strip()
                if t and l:
                    out.append(f"- {t} ({l})")
        except Exception as e:
            log("feed skipped:", url, e)
    return out[:120]


def recent_titles(days=21):
    seen = []
    if not os.path.isdir(ITEMS):
        return seen
    for f in sorted(os.listdir(ITEMS))[-60:]:
        try:
            j = json.load(open(os.path.join(ITEMS, f)))
            seen.append(f'{j["date"]}: {j["ru"]["title"]} | ' + " ".join(j.get("source_urls", [])[:2]))
        except Exception:
            pass
    return seen


def research(today, feeds, seen):
    q = f"""Сегодня {today}. Найди в Google свежие новости (за последние 48 часов, либо анонсы ближайших 2 недель)
по темам ниже и выбери 3–5 лучших кандидатов для сайта EuroVista. Для каждого: что произошло, ключевые факты
(даты, суммы, правила), кого касается, ссылки на первоисточники. Предпочитай официальные источники
(Bundesregierung, BAMF, Arbeitsagentur, Deutsche Bahn, Land Baden-Württemberg, EU) и крупные СМИ.

{STYLE}

Уже опубликовано (не повторяй эти темы):
{chr(10).join(seen) or "—"}

Заголовки из RSS-лент (можно использовать как подсказки):
{chr(10).join(feeds) or "—"}"""
    body = {"contents": [{"role": "user", "parts": [{"text": q}]}], "tools": [{"google_search": {}}]}
    text, m = call_text(body)
    log("research by", m, len(text), "chars")
    return text


def write(today, notes, seen):
    q = f"""Сегодня {today}. Вот подборка кандидатов с фактами и ссылками:

{notes}

{STYLE}

Выбери {MAX_ITEMS} самые полезные новости. Если по-настоящему полезная только одна, верни одну.
Не повторяй уже опубликованное:
{chr(10).join(seen) or "—"}

{SCHEMA_HINT}"""
    body = {"contents": [{"role": "user", "parts": [{"text": q}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.7}}
    text, m = call_text(body)
    log("written by", m)
    data = json.loads(text)
    return data if isinstance(data, list) else [data]


def stop_hits(text, words):
    plain = re.sub(r"<[^>]+>", " ", text).lower()
    return sorted({w for w in words if (w in plain if w == "!" else re.search(r"(?<!\w)" + re.escape(w), plain))})


def fix_style(item):
    """Если нашлись штампы — просим Gemini переписать только эти места."""
    hits = {"ru": stop_hits(item["ru"]["html"] + item["ru"]["lead"] + item["ru"]["title"], STOP_RU),
            "uk": stop_hits(item["uk"]["html"] + item["uk"]["lead"] + item["uk"]["title"], STOP_UK)}
    if not hits["ru"] and not hits["uk"]:
        return item
    log("style fix:", hits)
    q = f"""Перепиши тексты ниже так, чтобы в них не было этих слов и оборотов: RU {hits['ru']}, UK {hits['uk']}.
Смысл и факты не меняй, остальное оставь как есть. Верни тот же JSON-объект целиком.

{json.dumps(item, ensure_ascii=False)}"""
    body = {"contents": [{"role": "user", "parts": [{"text": q}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4}}
    try:
        text, _ = call_text(body)
        new = json.loads(text)
        return new if isinstance(new, dict) and "ru" in new else item
    except Exception as e:
        log("style fix failed:", e)
        return item


ALLOWED = {"p", "h2", "ul", "li", "b"}

def clean_html(h):
    h = re.sub(r"<a\b[^>]*>(.*?)</a>", r"\1", h, flags=re.S | re.I)       # без ссылок
    h = re.sub(r"<(/?)(strong)>", r"<\1b>", h)
    h = re.sub(r"</?(?!(?:p|h2|ul|li|b)\b)[a-z0-9]+[^>]*>", "", h, flags=re.I)
    h = re.sub(r"<(p|h2|ul|li|b)\s[^>]*>", r"<\1>", h)                   # без атрибутов
    return h.strip()


def slugify(s):
    s = re.sub(r"[^a-z0-9-]+", "-", (s or "").lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)[:70] or "novost"


def make_image(prompt, nid):
    full = (prompt + ". Documentary editorial photo illustration, natural light, realistic colors, 16:9, "
            "no text, no letters, no logos, no flags with emblems, no recognizable faces, no real politicians or celebrities, "
            "no watermark.")
    body = {"contents": [{"role": "user", "parts": [{"text": full}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "16:9"}}}
    for m in IMAGE_MODELS:
        for attempt in range(2):
            try:
                j = call(m, body, timeout=240)
                for p in j["candidates"][0]["content"]["parts"]:
                    d = p.get("inlineData") or p.get("inline_data")
                    if d and d.get("data"):
                        im = Image.open(io.BytesIO(base64.b64decode(d["data"]))).convert("RGB")
                        w, h = im.size; th = int(w * 9 / 16)
                        if h > th:
                            top = (h - th) // 2; im = im.crop((0, top, w, top + th))
                        os.makedirs(IMG, exist_ok=True)
                        for W, H in [(1600, 900), (800, 450)]:
                            im.resize((W, H), Image.LANCZOS).save(os.path.join(IMG, f"{nid}-{W}.webp"), "WEBP", quality=74, method=6)
                        log("image by", m)
                        return f"news/{nid}"
                raise RuntimeError("no image in response")
            except Exception as e:
                log("image failed:", m, attempt, e); time.sleep(5)
    return None


FALLBACK_IMG = {"travel": "weekend-cover", "events": "christmas-cover", "ukrainians": "docs-cover"}


def main():
    if not KEY:
        log("GEMINI_API_KEY is not set"); sys.exit(1)
    today = dt.date.today().isoformat()
    os.makedirs(ITEMS, exist_ok=True)
    if any(f.startswith(today) for f in os.listdir(ITEMS)) and not os.environ.get("FORCE"):
        log("news for today already exist, skip"); return
    seen = recent_titles()
    notes = research(today, fetch_feeds(), seen)
    items = write(today, notes, seen)[:MAX_ITEMS]
    if len(items) < MIN_ITEMS:
        log("Gemini returned nothing"); sys.exit(2)
    used = set()
    for n, it in enumerate(items, 1):
        it = fix_style(it)
        slug_ru, slug_uk = slugify(it.get("slug_ru")), slugify(it.get("slug_uk"))
        nid = f"{today}-{slug_ru}"[:80]
        if nid in used:
            nid += f"-{n}"
        used.add(nid)
        for lang in ("ru", "uk"):
            it[lang]["html"] = clean_html(it[lang]["html"])
        img = make_image(it.get("image_prompt", it["ru"]["title"]), nid)
        rec = {"id": nid, "date": today, "category": it.get("category", "travel"), "is_rules": bool(it.get("is_rules")),
               "source_urls": it.get("source_urls", []), "source_names": it.get("source_names", []),
               "slug": {"ru": slug_ru, "uk": slug_uk}, "ru": it["ru"], "uk": it["uk"],
               "image": img or FALLBACK_IMG.get(it.get("category"), "weekend-cover"), "image_generated": bool(img),
               "image_alt": it.get("image_alt", {"ru": it["ru"]["title"], "uk": it["uk"]["title"]}),
               "grounded": GROUNDED["ok"], "reviewed": False}
        with open(os.path.join(ITEMS, f"{nid}.json"), "w") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        log("saved", nid, "image:", rec["image"])


if __name__ == "__main__":
    main()
