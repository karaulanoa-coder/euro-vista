"""Сообщает Яндексу и Bing (протокол IndexNow) о новых и изменённых страницах сайта.

Запуск из корня репозитория после публикации: python source/news/indexnow.py
Какие адреса отправлять: страницы .html, изменённые с последней отправки (коммит хранится в
source/news/indexnow-last.txt). Если файла нет — отправляются все адреса из sitemap.xml.
Google IndexNow не поддерживает: он узнаёт о страницах из sitemap.xml и sitemap-news.xml.
"""
import os, re, subprocess, sys
import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
STATE = os.path.join(ROOT, "indexnow-last.txt")
SITE = "https://euro-vista.net"
HOST = "euro-vista.net"
ENDPOINTS = ["https://api.indexnow.org/indexnow", "https://yandex.com/indexnow"]


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True).stdout.strip()


def key():
    s = open(os.path.join(REPO, "source", "build.py"), encoding="utf-8").read()
    return re.search(r'INDEXNOW_KEY = "([0-9a-f]+)"', s).group(1)


def url_of(path):
    if path.startswith(("source/", ".github/")) or not path.endswith(".html"):
        return None
    name = os.path.basename(path)
    if name == "datenschutz.html" or name.startswith(("google", "yandex_")):
        return None
    return SITE + "/" + (path[:-10] if path.endswith("index.html") else path)


def main():
    head = git("rev-parse", "HEAD")
    last = open(STATE).read().strip() if os.path.exists(STATE) else ""
    if last and git("cat-file", "-t", last) == "commit":
        changed = git("diff", "--name-only", last, head).splitlines()
        urls = sorted({u for p in changed if (u := url_of(p)) and os.path.exists(os.path.join(REPO, p))})
    else:
        sm = open(os.path.join(REPO, "sitemap.xml"), encoding="utf-8").read()
        urls = re.findall(r"<loc>([^<]+)</loc>", sm)
    if not urls:
        print("IndexNow: новых адресов нет"); return
    k = key()
    body = {"host": HOST, "key": k, "keyLocation": f"{SITE}/{k}.txt", "urlList": urls[:10000]}
    ok = False
    for ep in ENDPOINTS:
        try:
            r = requests.post(ep, json=body, timeout=30)
            print(f"IndexNow {ep}: HTTP {r.status_code}, адресов: {len(urls)}")
            ok = ok or r.status_code in (200, 202)
        except Exception as e:
            print(f"IndexNow {ep}: ошибка {e}")
    for u in urls:
        print("  ", u)
    if ok:
        open(STATE, "w").write(head + "\n")


if __name__ == "__main__":
    main()
