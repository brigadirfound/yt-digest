"""Вытаскивает расшифровки YouTube-роликов по ссылкам или поисковым запросам.

Примеры:
  python yt_digest.py "https://youtu.be/XXXX" "https://www.youtube.com/watch?v=YYYY"
  python yt_digest.py -q "как залить трафик в тг канал" -n 10
  python yt_digest.py -f links.txt

Результат: transcripts/<id>.txt (шапка с названием/каналом + текст с таймкодами)
и transcripts/index.tsv со списком.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import requests
from youtube_transcript_api import YouTubeTranscriptApi

OUT = Path(__file__).parent / "transcripts"
HDR = {"Accept-Language": "ru,en;q=0.8", "User-Agent": "Mozilla/5.0"}
ID_RE = re.compile(r"(?:v=|youtu\.be/|shorts/|embed/)([\w-]{11})")


def video_id(s: str) -> str | None:
    s = s.strip()
    if re.fullmatch(r"[\w-]{11}", s):
        return s
    m = ID_RE.search(s)
    return m.group(1) if m else None


SORTS = {
    "rel": "EgIQAQ==",        # по релевантности, только видео
    "views": "CAMSAhAB",      # по просмотрам
    "views_year": "CAMSBAgFEAE",  # по просмотрам, за этот год
}
VIEWS = {}  # id -> «12 тыс. просмотров»


def search(query: str, n: int, sort: str = "rel", min_views: int = 0) -> list[str]:
    r = requests.get("https://www.youtube.com/results",
                     params={"search_query": query, "sp": SORTS[sort]},
                     headers=HDR, timeout=20)
    ids = []
    for chunk in r.text.split('"videoRenderer":')[1:]:
        m = re.match(r'\{"videoId":"([\w-]{11})"', chunk)
        if not m or m.group(1) in ids:
            continue
        vc = re.search(r'"viewCountText":\{"simpleText":"([^"]+)"', chunk[:20000])
        views_txt = vc.group(1) if vc else ""
        digits = int(re.sub(r"\D", "", views_txt) or 0)
        if min_views and digits < min_views:
            continue
        VIEWS[m.group(1)] = views_txt
        ids.append(m.group(1))
    return ids[:n]


def meta(vid: str) -> dict:
    try:
        r = requests.get("https://www.youtube.com/oembed",
                         params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"},
                         timeout=15)
        j = r.json()
        return {"title": j.get("title", ""), "channel": j.get("author_name", "")}
    except Exception:
        return {"title": "", "channel": ""}


def fmt(t: float) -> str:
    t = int(t)
    return f"{t // 60:02d}:{t % 60:02d}"


def fetch(vid: str, api: YouTubeTranscriptApi) -> str:
    tr = api.fetch(vid, languages=["ru", "en", "uk"])
    lines, buf, start = [], [], 0.0
    for sn in tr:  # склеиваем в абзацы по ~30 секунд
        if not buf:
            start = sn.start
        buf.append(sn.text.replace("\n", " "))
        if sn.start - start >= 30:
            lines.append(f"[{fmt(start)}] " + " ".join(buf))
            buf = []
    if buf:
        lines.append(f"[{fmt(start)}] " + " ".join(buf))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("links", nargs="*")
    ap.add_argument("-q", "--query", action="append", default=[])
    ap.add_argument("-n", type=int, default=8, help="сколько роликов брать на запрос")
    ap.add_argument("-f", "--file")
    ap.add_argument("-s", "--sort", default="rel", choices=list(SORTS), help="rel | views | views_year")
    ap.add_argument("--min-views", type=int, default=0, help="отсекать ролики с меньшим числом просмотров")
    a = ap.parse_args()

    items = list(a.links)
    if a.file:
        items += [l for l in Path(a.file).read_text(encoding="utf-8").splitlines() if l.strip()]
    ids = [v for v in (video_id(x) for x in items) if v]
    for q in a.query:
        found = search(q, a.n, a.sort, a.min_views)
        print(f"поиск «{q}»: {len(found)} роликов")
        ids += found
    ids = list(dict.fromkeys(ids))

    OUT.mkdir(exist_ok=True)
    idx = OUT / "index.tsv"
    api = YouTubeTranscriptApi()
    for vid in ids:
        dst = OUT / f"{vid}.txt"
        if dst.exists():
            print(f"{vid}: уже есть")
            continue
        m = meta(vid)
        try:
            text = fetch(vid, api)
            status = "ok"
        except Exception as e:
            text, status = "", f"нет субтитров ({type(e).__name__})"
        if text:
            dst.write_text(f"# {m['title']}\nКанал: {m['channel']}\nhttps://youtu.be/{vid}\n\n{text}\n",
                           encoding="utf-8")
        with idx.open("a", encoding="utf-8") as f:
            f.write(f"{vid}\t{status}\t{VIEWS.get(vid, '')}\t{m['channel']}\t{m['title']}\n")
        print(f"{vid}: {status} | {VIEWS.get(vid, '')} | {m['channel']} | {m['title'][:70]}")
        time.sleep(1.5)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
