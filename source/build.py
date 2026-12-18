"""Сборка сайта EuroVista: RU (корень) и UA (/ua/), главная + блог.
Запуск: python3 build.py  ->  папка dist/
"""
import email.utils, datetime
import os, re, shutil, json

SRC, OUT = "src", "dist"
MAPS = {"ru": "src/map.ru.svg", "uk": "src/map.uk.svg"}  # карта собирается в mapsrc/ (node build.mjs ru|uk)
SITE = "https://euro-vista.net"
INDEXNOW_KEY = "f6a33462d59e4d4154e6e4477c69f8f3"   # ключ IndexNow (Яндекс, Bing): файл <ключ>.txt в корне сайта
PRELAUNCH = False  # домен euro-vista.net подключён 13.12.2026

T = {
 "ru": dict(skip="Перейти к содержанию", home="EuroVista — на главную", menu="Открыть меню", navl="Основное меню",
            how="Как мы путешествуем", next="Ближайшая поездка", trips="Наши поездки", blog="Блог", news="Новости", faq="Вопросы",
            join="Вступить в группу", langl="Язык сайта", foot="Групповые поездки из Баден-Вюртемберга",
            legal="Юридическая информация", crumbs="Хлебные крошки", main="Главная", read="Читать статью",
            min="мин чтения", example="пример", draft="тема в работе", back="Все статьи"),
 "uk": dict(skip="Перейти до змісту", home="EuroVista — на головну", menu="Відкрити меню", navl="Основне меню",
            how="Як ми подорожуємо", next="Найближча поїздка", trips="Наші поїздки", blog="Блог", news="Новини", faq="Питання",
            join="Вступити до групи", langl="Мова сайту", foot="Групові поїздки з Баден-Вюртемберга",
            legal="Юридична інформація", crumbs="Навігаційний ланцюжок", main="Головна", read="Читати статтю",
            min="хв читання", example="приклад", draft="тема в роботі", back="Усі статті"),
}
PFX = {"ru": "", "uk": "ua/"}

TG = '<svg class="tg" aria-hidden="true"><use href="#ic-tg"/></svg>'
LOGO = ('<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><path d="M2 28 L12 12 L18 20 L23 13 L32 28 Z" fill="#17324D"/>'
        '<path d="M12 12 L15 16.5 L9.5 16 Z" fill="#EEF3F8"/><circle cx="26" cy="7" r="3.5" fill="#F2B632"/></svg>')


def rel(lang, depth):
    """Путь от текущей страницы до корня сайта."""
    return "../" * (depth + (1 if lang == "uk" else 0))


def header(lang, R, page, other_href, on_home):
    t = T[lang]
    h = "" if on_home else f"{R}{PFX[lang]}index.html"
    cur = ' aria-current="page"'
    ru_a = f'<a href="{other_href if lang=="uk" else "#"}" lang="ru" hreflang="ru"{cur if lang=="ru" else ""}>RU</a>'
    uk_a = f'<a href="{other_href if lang=="ru" else "#"}" lang="uk" hreflang="uk"{cur if lang=="uk" else ""}>UA</a>'
    blog_cur = cur if page.startswith("blog") else ""
    news_cur = cur if page.startswith("news") else ""
    return f'''<header class="top" id="top">
  <div class="wrap">
    <a class="logo" href="{h}#hero" aria-label="{t["home"]}">{LOGO}<span>Euro<b>Vista</b></span></a>
    <div class="lang" role="navigation" aria-label="{t["langl"]}">{ru_a}{uk_a}</div>
    <button class="burger" id="burger" aria-label="{t["menu"]}" aria-expanded="false" aria-controls="nav">
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
    </button>
    <nav class="nav" id="nav" aria-label="{t["navl"]}">
      <a class="l" href="{h}#how">{t["how"]}</a>
      <a class="l" href="{R}{PFX[lang]}news/index.html"{news_cur}>{t["news"]}</a>
      <a class="l" href="{R}{PFX[lang]}blog/index.html"{blog_cur}>{t["blog"]}</a>
      <a class="l" href="{h}#faq">{t["faq"]}</a>
      <a class="btn btn-main" href="#telegram" data-telegram>{TG}{t["join"]}</a>
    </nav>
  </div>
</header>'''


def hreflang(path_ru, path_uk):
    return (f'<link rel="alternate" hreflang="ru" href="{SITE}/{path_ru}">\n'
            f'<link rel="alternate" hreflang="uk" href="{SITE}/{path_uk}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}/{path_ru}">')


SPRITE = open(f"{SRC}/home.ru.html").read()
SPRITE = re.search(r'<svg width="0" height="0".*?</svg>\n', SPRITE, re.S).group(0)
SCRIPT = re.search(r'<script>\n// Ссылка на Telegram.*?</script>', open(f"{SRC}/home.ru.html").read(), re.S).group(0)


def footer(lang, R):
    t = T[lang]
    return f'''<footer class="site-foot">
    <div class="wrap">
      <a class="logo" href="{R}{PFX[lang]}index.html"><span>Euro<b>Vista</b></span></a>
      <span>{t["foot"]}</span>
      <nav aria-label="{t["legal"]}">
        <a href="{R}{PFX[lang]}news/index.html">{t["news"]}</a>
        <a href="{R}{PFX[lang]}blog/index.html">{t["blog"]}</a>
        <a href="#telegram" data-telegram>Telegram</a>
        <a href="{R}impressum.html">Impressum</a>
        <a href="{R}datenschutz.html">Datenschutz</a>
      </nav>
    </div>
  </footer>'''


def shell(lang, R, title, desc, alt, other_href, page, body, schema, og_type="website"):
    t = T[lang]
    return f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#17324D">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="{"ru_RU" if lang=="ru" else "uk_UA"}">
{alt}
<link rel="icon" href="{R}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{R}fonts/manrope-cyrillic-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{R}fonts/unbounded-cyrillic-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{R}assets/site.css">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body class="sub">
<a class="skip" href="#main">{t["skip"]}</a>
{SPRITE}{header(lang, R, page, other_href, False)}
<main id="main" class="plain">
{body}
</main>
{footer(lang, R)}
{SCRIPT}
</body>
</html>
'''


# ---------- главная ----------
UA_HOME = [
 ('<html lang="ru">', '<html lang="uk">'),
 ('Групповые поездки из Баден-Вюртемберга на русском языке — EuroVista', 'Групові поїздки Європою з Баден-Вюртемберга — EuroVista'),
 ('EuroVista организует групповые поездки по Европе для русскоязычных жителей Баден-Вюртемберга. Направления объявляем в Telegram-группе, дорогу, жильё и программу берём на себя.',
  'EuroVista організовує групові поїздки Європою для жителів Баден-Вюртемберга. Напрямки оголошуємо в Telegram-групі, дорогу, житло та програму беремо на себе.'),
 ('EuroVista — групповые поездки из Баден-Вюртемберга', 'EuroVista — групові поїздки з Баден-Вюртемберга'),
 ('Поездки по Европе в русскоязычной группе. Выезд из Баден-Вюртемберга.', 'Поїздки Європою в групі. Виїзд із Баден-Вюртемберга.'),
 ('content="ru_RU"', 'content="uk_UA"'),
 ('"description":"Групповые поездки по Европе для русскоязычных жителей Баден-Вюртемберга"', '"description":"Групові поїздки Європою для жителів Баден-Вюртемберга"'),
 ('"availableLanguage":"ru"', '"availableLanguage":["uk","ru"]'),
 ('Перейти к содержанию', 'Перейти до змісту'),
 ('<i aria-hidden="true"></i>Выезд из Баден-Вюртемберга', '<i aria-hidden="true"></i>Виїзд із Баден-Вюртемберга'),
 ('Групповые поездки по&nbsp;Европе <em>на&nbsp;русском языке</em>', 'Групові поїздки Європою <em>разом з&nbsp;EuroVista</em>'),
 ('Новые направления объявляем в&nbsp;Telegram-группе. Вы записываетесь, а&nbsp;дорогу, жильё и&nbsp;программу мы берём на&nbsp;себя.',
  'Нові напрямки оголошуємо в&nbsp;Telegram-групі. Ви записуєтеся, а&nbsp;дорогу, житло та&nbsp;програму ми беремо на&nbsp;себе.'),
 ('Вступить в группу', 'Вступити до групи'),
 ('Как мы путешествуем. <span class="muted">Четыре шага от объявления до дороги.</span>', 'Як ми подорожуємо. <span class="muted">Чотири кроки від оголошення до дороги.</span>'),
 ('Как мы путешествуем', 'Як ми подорожуємо'),
 ('<h3>Объявляем направление</h3><p>В&nbsp;группе появляется пост: куда едем, даты, что входит в&nbsp;поездку.</p>',
  '<h3>Оголошуємо напрямок</h3><p>У&nbsp;групі з’являється пост: куди їдемо, дати, що входить у&nbsp;поїздку.</p>'),
 ('<h3>Вы записываетесь</h3><p>Пишете в&nbsp;группе или в&nbsp;личные сообщения. Места закрепляются по&nbsp;порядку записи.</p>',
  '<h3>Ви записуєтеся</h3><p>Пишете в&nbsp;групі або в&nbsp;особисті повідомлення. Місця закріплюються в&nbsp;порядку запису.</p>'),
 ('<h3>Мы всё организуем</h3><p>Заказываем автобус или покупаем авиабилеты, бронируем жильё, составляем программу.</p>',
  '<h3>Ми все організовуємо</h3><p>Замовляємо автобус або купуємо авіаквитки, бронюємо житло, складаємо програму.</p>'),
 ('<h3>Едем вместе</h3><p>Группа собирается в&nbsp;Баден-Вюртемберге и&nbsp;отправляется в&nbsp;путь.</p>',
  '<h3>Їдемо разом</h3><p>Група збирається в&nbsp;Баден-Вюртемберзі й&nbsp;вирушає в&nbsp;дорогу.</p>'),
 ('aria-label="Что входит в организацию"', 'aria-label="Що входить до організації"'),
 ('<strong>Автобус</strong><span>для поездок по&nbsp;Европе</span>', '<strong>Автобус</strong><span>для поїздок Європою</span>'),
 ('<strong>Авиабилеты</strong><span>для дальних направлений</span>', '<strong>Авіаквитки</strong><span>для далеких напрямків</span>'),
 ('<strong>Жильё</strong><span>бронируем на&nbsp;всю группу</span>', '<strong>Житло</strong><span>бронюємо на&nbsp;всю групу</span>'),
 ('<strong>Программа</strong><span>маршрут по&nbsp;дням</span>', '<strong>Програма</strong><span>маршрут по&nbsp;днях</span>'),
 ('Ближайшая поездка. <span class="muted">Анонс выходит в&nbsp;группе.</span>', 'Найближча поїздка. <span class="muted">Анонс виходить у&nbsp;групі.</span>'),
 ('Направление, даты и&nbsp;стоимость публикуем в&nbsp;Telegram-группе первыми. Вступите, чтобы не&nbsp;пропустить запись.',
  'Напрямок, дати та&nbsp;вартість публікуємо в&nbsp;Telegram-групі першими. Вступайте, щоб не&nbsp;пропустити запис.'),
 ('aria-label="Билет ближайшей поездки"', 'aria-label="Квиток найближчої поїздки"'),
 ('<span class="t-city q">Анонс в группе</span>', '<span class="t-city q">Анонс у групі</span>'),
 ('<span class="t-label">Даты</span><b>Скоро</b>', '<span class="t-label">Дати</span><b>Незабаром</b>'),
 ('<b>Автобус или самолёт</b>', '<b>Автобус або літак</b>'),
 ('<span class="t-label">Язык</span><b>Русский</b>', '<span class="t-label">Мова</span><b data-assumed>Українська, російська</b>'),
 ('Наши поездки. <span class="muted">Где группа уже побывала.</span>', 'Наші поїздки. <span class="muted">Де група вже побувала.</span>'),
 ('По&nbsp;каждой поездке короткий рассказ и&nbsp;фотографии участников.', 'Про&nbsp;кожну поїздку коротка розповідь і&nbsp;фотографії учасників.'),
 ('>Фото поездки<', '>Фото поїздки<'),
 ('<span class="example">пример</span>', '<span class="example">приклад</span>'),
 ('Швейцарские Альпы', 'Швейцарські Альпи'), ('3 дня · автобус', '3 дні · автобус'), ('4 дня · автобус', '4 дні · автобус'),
 ('<h3>Эльзас', '<h3>Ельзас'), ('<h3>Венеция', '<h3>Венеція'),
 ('Частые вопросы. <span class="muted">Если ответа нет, спросите в&nbsp;группе.</span>', 'Часті питання. <span class="muted">Якщо відповіді немає, запитайте в&nbsp;групі.</span>'),
 ('<summary>Как записаться на поездку?</summary><p>Вступите в&nbsp;нашу Telegram-группу. Когда выходит анонс, напишите под ним или в&nbsp;личные сообщения, и&nbsp;мы закрепим за&nbsp;вами место.</p>',
  '<summary>Як записатися на поїздку?</summary><p>Вступіть до&nbsp;нашої Telegram-групи. Коли виходить анонс, напишіть під ним або в&nbsp;особисті повідомлення, і&nbsp;ми закріпимо за&nbsp;вами місце.</p>'),
 ('<summary>Откуда выезжает группа?</summary><p data-assumed>Сбор группы проходит в&nbsp;Баден-Вюртемберге. Точное место и&nbsp;время отправления указываем в&nbsp;анонсе каждой поездки.</p>',
  '<summary>Звідки виїжджає група?</summary><p data-assumed>Збір групи відбувається в&nbsp;Баден-Вюртемберзі. Точне місце й&nbsp;час відправлення вказуємо в&nbsp;анонсі кожної поїздки.</p>'),
 ('<summary>Можно поехать одному?</summary><p data-assumed>Да. Многие участники приезжают сами и&nbsp;знакомятся уже в&nbsp;дороге.</p>',
  '<summary>Чи можна поїхати самому?</summary><p data-assumed>Так. Багато учасників приїжджають самі й&nbsp;знайомляться вже в&nbsp;дорозі.</p>'),
 ('<summary>Как проходит оплата?</summary><p data-assumed>Порядок оплаты и&nbsp;сроки указываем в&nbsp;анонсе поездки. Уточнить детали можно в&nbsp;личных сообщениях.</p>',
  '<summary>Як відбувається оплата?</summary><p data-assumed>Порядок оплати й&nbsp;терміни вказуємо в&nbsp;анонсі поїздки. Уточнити деталі можна в&nbsp;особистих повідомленнях.</p>'),
 ('<summary>Что будет, если я не смогу поехать?</summary><p data-assumed>Условия отмены зависят от&nbsp;поездки: от&nbsp;того, что уже забронировано и&nbsp;оплачено. Они указаны в&nbsp;анонсе.</p>',
  '<summary>Що буде, якщо я не зможу поїхати?</summary><p data-assumed>Умови скасування залежать від&nbsp;поїздки: від&nbsp;того, що вже заброньовано й&nbsp;оплачено. Вони вказані в&nbsp;анонсі.</p>'),
 ('Telegram-группа EuroVista. <span class="muted" style="color:#9DB4CC">Все анонсы появляются там первыми.</span>',
  'Telegram-група EuroVista. <span class="muted" style="color:#9DB4CC">Усі анонси з’являються там першими.</span>'),
 ('Вступайте, чтобы видеть новые направления и&nbsp;успевать записаться.', 'Вступайте, щоб бачити нові напрямки й&nbsp;встигати записатися.'),
 ('aria-label="Место для фото группы"', 'aria-label="Місце для фото групи"'),
 ('Заменить на фото из поездки', 'Замінити на фото з поїздки'),
 ('<span>Групповые поездки из Баден-Вюртемберга</span>', '<span>Групові поїздки з Баден-Вюртемберга</span>'),
 ('aria-label="Юридическая информация"', 'aria-label="Юридична інформація"'),
 ('>Блог</a>', '>Блог</a>'),
]


def build_home(lang):
    s = open(f"{SRC}/home.ru.html").read()
    R = rel(lang, 0)
    if lang == "uk":
        for a, b in UA_HOME:
            assert a in s, f"не найдено: {a[:70]}"
            s = s.replace(a, b)
    other = "ua/index.html" if lang == "ru" else "../index.html"
    s = s.replace("{{CSS}}", f'<link rel="stylesheet" href="{R}assets/site.css">')
    s = s.replace("{{HREFLANG}}", hreflang("", "ua/"))
    s = s.replace("{{HEADER}}", header(lang, R, "home", other, True))
    s = s.replace("{{MAP}}", open(MAPS[lang]).read())
    s = s.replace("<body>", '<body class="home">', 1)
    s = s.replace('{R}blog/', 'blog/').replace("{R}", R)
    s = re.sub(r'<link rel="icon" href="data:[^"]*">', f'<link rel="icon" href="{R}assets/favicon.svg" type="image/svg+xml">', s)
    return s


# ---------- блог ----------
MONTHS = {"ru": ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"],
          "uk": ["січня","лютого","березня","квітня","травня","червня","липня","серпня","вересня","жовтня","листопада","грудня"]}
def fdate(d, lang):
    y, m, dd = d.split("-")
    return f"{int(dd)}&nbsp;{MONTHS[lang][int(m)-1]} {y}"

from content import POSTS, BLOG  # тексты статей
from images import IMAGES, AI_NOTE

def _img(lang, R, p):
    return IMAGES.get(p["slug"]["ru"])

def card_media(p, lang, R):
    im = _img(lang, R, p)
    if not im:
        return f'<div class="ph {p["tone"]}"><svg class="scene"><use href="#{p["scene"]}"/></svg></div>'
    k = im["key"]
    return (f'<div class="ph"><img src="{R}assets/img/{k}-cover-800.webp" srcset="{R}assets/img/{k}-cover-800.webp 800w, {R}assets/img/{k}-cover-1600.webp 1600w" '
            f'sizes="(max-width:760px) 100vw, 600px" width="800" height="450" loading="lazy" decoding="async" alt="{im["cover"][lang]}"></div>')

def cover_media(p, lang, R, c):
    im = _img(lang, R, p)
    if not im:
        return f'<div class="art-cover ph {p["tone"]}"><svg class="scene"><use href="#{p["scene"]}"/></svg><span class="chip">{c["chip"]}</span></div>'
    k = im["key"]
    return (f'<div class="art-cover ph"><img src="{R}assets/img/{k}-cover-1600.webp" srcset="{R}assets/img/{k}-cover-800.webp 800w, {R}assets/img/{k}-cover-1600.webp 1600w" '
            f'sizes="(max-width:1240px) 100vw, 1200px" width="1600" height="900" fetchpriority="high" decoding="async" alt="{im["cover"][lang]}"></div>')

def with_inline(p, lang, R, html):
    im = _img(lang, R, p)
    if not im:
        return html
    k = im["key"]
    fig = (f'<figure class="art-fig"><img src="{R}assets/img/{k}-2-1200.webp" width="1200" height="675" loading="lazy" decoding="async" alt="{im["second"][lang]}"></figure>\n')
    parts = html.split("<h2>")
    if im.get("after"):
        idx = next((i for i, t in enumerate(parts) if i and t.startswith(im["after"][lang])), 2)
        parts[idx] = parts[idx] + fig
        html = "<h2>".join(parts)
    elif len(parts) > 3:
        parts[2] = parts[2] + fig
        html = "<h2>".join(parts)
    else:
        html = fig + html
    return html

def build_blog_index(lang):
    t, b = T[lang], BLOG[lang]
    R = rel(lang, 1)
    cards = []
    for p in POSTS:
        c = p[lang]
        cards.append(f'''<a class="post{' feat' if p.get('feat') else ''}" href="{p['slug'][lang]}.html">
        {card_media(p, lang, R)}
        <div class="post-body"><p class="meta">{c['tag']} · {fdate(p['date'], lang)} · {p['mins']} {t['min']}</p><h2>{c['title']}</h2><p>{c['lead']}</p><span class="more">{t['read']}</span></div>
      </a>''')
    drafts = "".join(f'<li><span class="example">{t["draft"]}</span>{d}</li>' for d in b["drafts"])
    body = f'''<section class="page-head">
  <div class="wrap">
    <nav class="crumbs" aria-label="{t['crumbs']}"><a href="../index.html">{t['main']}</a><span aria-hidden="true">/</span><span>{t['blog']}</span></nav>
    <h1>{b['h1']}</h1>
    <p class="lead">{b['lead']}</p>
  </div>
</section>
<section class="posts-sec">
  <div class="wrap">
    <div class="posts">{''.join(cards)}</div>
    <div class="drafts"><h3>{b['drafts_h']}</h3><ul>{drafts}</ul></div>
  </div>
</section>'''
    other = "../ua/blog/index.html" if lang == "ru" else "../../blog/index.html"
    schema = {"@context": "https://schema.org", "@type": "Blog", "name": f"EuroVista — {t['blog']}", "inLanguage": lang}
    return shell(lang, R, b["title"], b["desc"], hreflang("blog/", "ua/blog/"), other, "blog", body, schema)


def build_post(lang, p):
    t, c = T[lang], p[lang]
    R = rel(lang, 1)
    other_slug = p["slug"]["uk" if lang == "ru" else "ru"]
    other = f"../ua/blog/{other_slug}.html" if lang == "ru" else f"../../blog/{other_slug}.html"
    body = f'''<article class="article">
  <header class="art-head">
    <div class="wrap narrow">
      <nav class="crumbs" aria-label="{t['crumbs']}"><a href="../index.html">{t['main']}</a><span aria-hidden="true">/</span><a href="index.html">{t['blog']}</a></nav>
      <p class="meta">{c['tag']} · <time datetime="{p['date']}">{fdate(p['date'], lang)}</time> · {p['mins']} {t['min']}</p>
      <h1>{c['title']}</h1>
      <p class="lead">{c['lead']}</p>
    </div>
    <div class="wrap">{cover_media(p, lang, R, c)}</div>
  </header>
  <div class="wrap narrow prose">
    {with_inline(p, lang, R, c['html'])}
    <aside class="art-cta">
      <h2>{c['cta_h']}</h2>
      <p>{c['cta_p']}</p>
      <a class="btn btn-main" href="#telegram" data-telegram>{TG}{t['join']}</a>
    </aside>
    <p class="back"><a href="index.html">← {t['back']}</a></p>
  </div>
</article>'''
    schema = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": c["title"], "description": c["desc"],
              "inLanguage": lang, "datePublished": p["date"], "publisher": {"@type": "Organization", "name": "EuroVista"}}
    alt = hreflang(f"blog/{p['slug']['ru']}.html", f"ua/blog/{p['slug']['uk']}.html")
    out = shell(lang, R, c["seo_title"], c["desc"], alt, other, "blog-post", body, schema, "article")
    im = IMAGES.get(p["slug"]["ru"])
    if im:
        out = out.replace('<meta property="og:type" content="article">', f'<meta property="og:type" content="article">\n<meta property="og:image" content="{SITE}/assets/img/{im["key"]}-cover-1600.webp">', 1)
    return out


# ---------- новости ----------
NEWS_DIR = "news/items"
NEWS_T = {
 "ru": dict(title="Новости для путешествий и жизни в Германии — EuroVista", h1="Новости",
            lead="Коротко о том, что важно для поездок из Баден-Вюртемберга и для жизни в Германии: транспорт, правила въезда, события, новости для украинцев.",
            desc="Новости EuroVista: поездки из Германии, правила въезда, Deutsche Bahn, события в Баден-Вюртемберге и новости для украинцев в Германии.",
            cat={"travel": "Поездки", "events": "События", "ukrainians": "Украинцам в Германии"}, all="Все новости",
            cta_h="Хотите ездить с группой?", cta_p="Новые направления мы объявляем в&nbsp;Telegram-группе."),
 "uk": dict(title="Новини для подорожей і життя в Німеччині — EuroVista", h1="Новини",
            lead="Коротко про те, що важливо для поїздок із Баден-Вюртемберга та для життя в Німеччині: транспорт, правила в’їзду, події, новини для українців.",
            desc="Новини EuroVista: поїздки з Німеччини, правила в’їзду, Deutsche Bahn, події в Баден-Вюртемберзі та новини для українців у Німеччині.",
            cat={"travel": "Поїздки", "events": "Події", "ukrainians": "Українцям у Німеччині"}, all="Усі новини",
            cta_h="Хочете їздити з групою?", cta_p="Нові напрямки ми оголошуємо в&nbsp;Telegram-групі."),
}

def load_news():
    items = []
    if os.path.isdir(NEWS_DIR):
        for f in sorted(os.listdir(NEWS_DIR)):
            if f.endswith(".json"):
                try:
                    items.append(json.load(open(os.path.join(NEWS_DIR, f))))
                except Exception as e:
                    print("news skipped:", f, e)
    items.sort(key=lambda n: (n["date"], n["id"]), reverse=True)
    return items

def news_url(n, lang):
    return f'{n["date"]}-{n["slug"][lang]}.html'

def esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def news_img(n, lang, R, big=False):
    k = n["image"]; alt = esc(n.get("image_alt", {}).get(lang, n[lang]["title"]))
    if big:
        return (f'<div class="art-cover ph"><img src="{R}assets/img/{k}-1600.webp" srcset="{R}assets/img/{k}-800.webp 800w, {R}assets/img/{k}-1600.webp 1600w" '
                f'sizes="(max-width:1240px) 100vw, 1200px" width="1600" height="900" fetchpriority="high" decoding="async" alt="{alt}"></div>')
    return (f'<div class="ph"><img src="{R}assets/img/{k}-800.webp" width="800" height="450" loading="lazy" decoding="async" alt="{alt}"></div>')

def build_news_index(lang, items):
    t, nt = T[lang], NEWS_T[lang]; R = rel(lang, 1)
    cards = "".join(f'''<a class="post" href="{news_url(n, lang)}">
        {news_img(n, lang, R)}
        <div class="post-body"><p class="meta">{nt["cat"].get(n["category"], "")} · {fdate(n["date"], lang)}</p><h2>{n[lang]["title"]}</h2><p>{n[lang]["lead"]}</p></div>
      </a>''' for n in items)
    empty = "" if items else '<p class="lead">Скоро здесь появятся первые новости.</p>' if lang == "ru" else '<p class="lead">Незабаром тут з’являться перші новини.</p>'
    body = f'''<section class="page-head">
  <div class="wrap">
    <nav class="crumbs" aria-label="{t['crumbs']}"><a href="../index.html">{t['main']}</a><span aria-hidden="true">/</span><span>{nt['h1']}</span></nav>
    <h1>{nt['h1']}</h1>
    <p class="lead">{nt['lead']}</p>
  </div>
</section>
<section class="posts-sec news-list"><div class="wrap">{empty}<div class="posts">{cards}</div></div></section>'''
    other = "../ua/news/index.html" if lang == "ru" else "../../news/index.html"
    schema = {"@context": "https://schema.org", "@type": "CollectionPage", "name": nt["h1"], "inLanguage": lang}
    return shell(lang, R, nt["title"], nt["desc"], hreflang("news/", "ua/news/"), other, "news", body, schema)

def news_body(n, lang, R):
    html = n[lang]["html"]
    k = n.get("body_image")
    if not k:
        return html
    alt = esc(n.get("body_image_alt", {}).get(lang, n[lang]["title"]))
    fig = (f'<figure class="art-fig"><img src="{R}assets/img/{k}-1200.webp" width="1200" height="675" loading="lazy" '
           f'decoding="async" alt="{alt}"></figure>')
    i = html.rfind("<h2")
    if i <= 0:
        i = html.find("</p>") + 4 if "</p>" in html else len(html)
    return html[:i] + fig + html[i:]


def build_news_item(lang, n):
    t, nt, c = T[lang], NEWS_T[lang], n[lang]; R = rel(lang, 1)
    o = "uk" if lang == "ru" else "ru"
    other = f"../ua/news/{news_url(n, o)}" if lang == "ru" else f"../../news/{news_url(n, o)}"
    body = f'''<article class="article">
  <header class="art-head">
    <div class="wrap narrow">
      <nav class="crumbs" aria-label="{t['crumbs']}"><a href="../index.html">{t['main']}</a><span aria-hidden="true">/</span><a href="index.html">{nt['h1']}</a></nav>
      <p class="meta">{nt["cat"].get(n["category"], "")} · <time datetime="{n['date']}">{fdate(n['date'], lang)}</time></p>
      <h1>{c['title']}</h1>
      <p class="lead">{c['lead']}</p>
    </div>
    <div class="wrap">{news_img(n, lang, R, big=True)}</div>
  </header>
  <div class="wrap narrow prose">
    {news_body(n, lang, R)}
    <aside class="art-cta">
      <h2>{nt['cta_h']}</h2>
      <p>{nt['cta_p']}</p>
      <a class="btn btn-main" href="#telegram" data-telegram>{TG}{t['join']}</a>
    </aside>
    <p class="back"><a href="index.html">← {nt['all']}</a></p>
  </div>
</article>'''
    schema = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": c["title"], "description": c.get("desc", c["lead"]),
              "inLanguage": lang, "datePublished": n["date"], "image": f'{SITE}/assets/img/{n["image"]}-1600.webp',
              "publisher": {"@type": "Organization", "name": "EuroVista"}}
    alt = hreflang(f"news/{news_url(n, 'ru')}", f"ua/news/{news_url(n, 'uk')}")
    out = shell(lang, R, esc(c.get("seo_title") or c["title"]) + " — EuroVista", esc(c.get("desc", c["lead"])), alt, other, "news-item", body, schema, "article")
    return out.replace('<meta property="og:type" content="article">', f'<meta property="og:type" content="article">\n<meta property="og:image" content="{SITE}/assets/img/{n["image"]}-1600.webp">', 1)

def main():
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(f"{OUT}/assets"); os.makedirs(f"{OUT}/blog"); os.makedirs(f"{OUT}/ua/blog")
    shutil.copy(f"{SRC}/favicon.svg", f"{OUT}/assets/favicon.svg")
    shutil.copytree(f"{SRC}/img", f"{OUT}/assets/img")
    shutil.copytree(f"{SRC}/fonts", f"{OUT}/fonts")
    for vf in os.listdir(f"{SRC}/verify"):  # файлы подтверждения Search Console / Яндекс Вебмастера
        shutil.copy(f"{SRC}/verify/{vf}", f"{OUT}/{vf}")
    from legal import DATENSCHUTZ
    ds = shell("ru", "", "Datenschutzerklärung — EuroVista", "Datenschutzerklärung der Website EuroVista: Hosting, Server-Logfiles, keine Cookies, Ihre Rechte nach DSGVO.",
               "", "ua/index.html", "legal", DATENSCHUTZ, {"@context": "https://schema.org", "@type": "WebPage", "name": "Datenschutzerklärung", "inLanguage": "de"})
    ds = ds.replace('<meta name="description"', '<meta name="robots" content="noindex, follow">\n<meta name="description"', 1)
    open(f"{OUT}/datenschutz.html", "w").write(ds)
    # GitHub Pages: свой домен, без Jekyll, robots и карта сайта
    open(f"{OUT}/CNAME", "w").write("euro-vista.net\n")
    open(f"{OUT}/.nojekyll", "w").write("")
    open(f"{OUT}/robots.txt", "w").write(f"User-agent: *\nAllow: /\nDisallow: /source/\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/sitemap-news.xml\n")
    open(f"{OUT}/{INDEXNOW_KEY}.txt", "w").write(INDEXNOW_KEY)

    open(f"{OUT}/assets/site.css", "w").write(open(f"{SRC}/fonts.css").read() + open(f"{SRC}/base.css").read() + open(f"{SRC}/extra.css").read() + open(f"{SRC}/premium.css").read())
    for lang in ("ru", "uk"):
        base = OUT + ("/ua" if lang == "uk" else "")
        open(f"{base}/index.html", "w").write(build_home(lang))
        open(f"{base}/blog/index.html", "w").write(build_blog_index(lang))
        for p in POSTS:
            open(f"{base}/blog/{p['slug'][lang]}.html", "w").write(build_post(lang, p))
        news = load_news()
        os.makedirs(f"{base}/news", exist_ok=True)
        open(f"{base}/news/index.html", "w").write(build_news_index(lang, news))
        for n in news:
            open(f"{base}/news/{news_url(n, lang)}", "w").write(build_news_item(lang, n))
    urls = []
    for root, _, files in os.walk(OUT):
        for f in files:
            if f.endswith(".html") and f != "datenschutz.html" and not f.startswith(("google", "yandex_")):
                rel_p = os.path.relpath(os.path.join(root, f), OUT).replace("\\", "/")
                urls.append(SITE + "/" + (rel_p[:-10] if rel_p.endswith("index.html") else rel_p))
    # даты изменения: у новостей — дата новости, у лент и главной — дата последней новости
    news = load_news()
    last = news[0]["date"] if news else None
    lastmod = {}
    for n in news:
        lastmod[f"{SITE}/news/{news_url(n, 'ru')}"] = n["date"]
        lastmod[f"{SITE}/ua/news/{news_url(n, 'uk')}"] = n["date"]
    if last:
        for u in (f"{SITE}/", f"{SITE}/ua/", f"{SITE}/news/", f"{SITE}/ua/news/"):
            lastmod[u] = last
    sm = "".join(f"<url><loc>{u}</loc>" + (f"<lastmod>{lastmod[u]}</lastmod>" if u in lastmod else "") + "</url>" for u in sorted(urls))
    open(f"{OUT}/sitemap.xml", "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    # карта для Google News: только новости за последние 2 суток
    today = datetime.date.today()
    fresh = [n for n in news if (today - datetime.date.fromisoformat(n["date"])).days <= 2]
    nm = ""
    for n in fresh:
        for lang, pref in (("ru", "news"), ("uk", "ua/news")):
            nm += (f"<url><loc>{SITE}/{pref}/{news_url(n, lang)}</loc><news:news><news:publication><news:name>EuroVista</news:name>"
                   f"<news:language>{lang}</news:language></news:publication><news:publication_date>{n['date']}</news:publication_date>"
                   f"<news:title>{esc(n[lang]['title'])}</news:title></news:news></url>")
    open(f"{OUT}/sitemap-news.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                               f'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">{nm}</urlset>\n')
    # RSS-ленты новостей (для агрегаторов, Feedly, Яндекса)
    for lang, pref in (("ru", "news"), ("uk", "ua/news")):
        nt = NEWS_T[lang]
        items = "".join(
            f"<item><title>{esc(n[lang]['title'])}</title><link>{SITE}/{pref}/{news_url(n, lang)}</link>"
            f"<guid isPermaLink=\"true\">{SITE}/{pref}/{news_url(n, lang)}</guid>"
            f"<pubDate>{email.utils.format_datetime(datetime.datetime.fromisoformat(n['date'] + 'T06:00:00+03:00'))}</pubDate>"
            f"<description>{esc(n[lang]['lead'])}</description>"
            f"<enclosure url=\"{SITE}/assets/img/{n['image']}-800.webp\" type=\"image/webp\" length=\"0\"/></item>"
            for n in news[:30])
        open(f"{OUT}/{pref}/rss.xml", "w").write(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f"<title>{esc(nt['title'])}</title><link>{SITE}/{pref}/</link><description>{esc(nt['desc'])}</description>"
            f"<language>{lang}</language><atom:link href=\"{SITE}/{pref}/rss.xml\" rel=\"self\" type=\"application/rss+xml\"/>{items}</channel></rss>\n")
        for f in os.listdir(f"{OUT}/{pref}"):
            if f.endswith(".html"):
                fp = f"{OUT}/{pref}/{f}"; t = open(fp).read()
                if "application/rss+xml" not in t:
                    t = t.replace("</head>", f'<link rel="alternate" type="application/rss+xml" title="{esc(nt["title"])}" href="{SITE}/{pref}/rss.xml">\n</head>', 1)
                    open(fp, "w").write(t)
    if PRELAUNCH:
        for root, _, files in os.walk(OUT):
            for f in files:
                if f.endswith(".html"):
                    fp = os.path.join(root, f); t = open(fp).read()
                    if 'name="robots"' not in t:
                        t = t.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex, nofollow">', 1)
                    open(fp, "w").write(t)
    # проверка: в украинских страницах не должно остаться русских букв ы э ъ ё
    for root, _, files in os.walk(f"{OUT}/ua"):
        for f in files:
            txt = re.sub(r"<script.*?</script>|<!--.*?-->", "", open(os.path.join(root, f)).read(), flags=re.S)
            txt = re.sub(r"<[^>]+>", " ", txt)
            bad = sorted(set(re.findall(r"\b\w*[ыэъё]\w*\b", txt)))
            if bad: print("RU-слова в", f, bad[:15])
    print("готово:", sum(len(fs) for _, _, fs in os.walk(OUT)), "файлов")

if __name__ == "__main__":
    main()
