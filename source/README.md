# EuroVista — исходники сайта

Сайт статический. Опубликованная версия лежит в корне репозитория, исходники — здесь.

Сборка: `cd source && python3 build.py` → папка `dist/`, её содержимое копируется в корень репозитория.

- `PRELAUNCH = True` в `build.py` — на всех страницах noindex, пока не подключён домен euro-vista.net. После подключения: поставить False, вернуть файл CNAME.
- `src/home.ru.html` — шаблон главной, украинский перевод главной — в `build.py` (UA_HOME)
- `content.py`, `posts_*.py` — статьи блога (RU + UA)
- `images.py` + `src/img/` — фото статей и alt-тексты
- `legal.py` — Datenschutzerklärung
- `mapsrc/` — генератор карты Европы (`npm i && node build.mjs ru|uk`, затем скопировать map.*.svg в src/)
- Ссылка на Telegram-группу: константа `TELEGRAM_URL` в скрипте внизу `src/home.ru.html`
