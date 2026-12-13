# EuroVista — исходники сайта euro-vista.net

Сайт статический (GitHub Pages, ветка main, корень). Опубликованная версия лежит в корне репозитория, исходники — здесь.

Сборка: `cd source && python3 build.py` → папка `dist/`, её содержимое копируется в корень репозитория.

- `PRELAUNCH` в `build.py`: при True на всех страницах noindex. Сейчас False — сайт открыт для поиска.
- `src/home.ru.html` — шаблон главной; украинский перевод главной — в `build.py` (UA_HOME)
- `content.py`, `posts_*.py` — статьи блога (RU + UA)
- `images.py` + `src/img/` — фото статей и alt-тексты
- `legal.py` — Datenschutzerklärung
- `src/fonts/`, `src/fonts.css` — шрифты Manrope и Unbounded, подключены локально
- `mapsrc/` — генератор карты Европы (`npm i && node build.mjs ru|uk`, затем скопировать map.*.svg в src/)
- Ссылка на Telegram-группу: константа `TELEGRAM_URL` в скрипте внизу `src/home.ru.html`
