#!/usr/bin/env python3
"""Regenerate the video lists on the site from data/videos.json.

Writes the HTML between these marker comments (everything else is left alone):
  public/videos/index.html   <!-- videos:long -->   <!-- videos:shorts -->
  public/index.html          <!-- home:feature -->  <!-- home:long -->  <!-- home:shorts -->

data/videos.json          what is on YouTube (rewritten by the weekly refresh)
data/video-overrides.json hand-curated titles, descriptions and local covers (never rewritten)

Usage: python3 scripts/build_videos.py [--check]
--check exits 1 if the pages would change (nothing is written).
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
SHORTS_ON_VIDEOS_PAGE = 24
SHORTS_ON_HOME = 8
LONG_ON_HOME_GRID = 2  # under the big feature card

MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def clean_title(t: str) -> str:
    t = re.sub(r"\s#\S+", "", t)            # hashtags
    t = re.sub(r"[\U0001F300-\U0001FAFF☀-➿️]", "", t)  # emoji
    return re.sub(r"\s+", " ", t).strip(" |")


def looks_untitled(t: str) -> bool:
    # Uploads that went out with the default date title, e.g. "9 October 2026"
    return bool(re.fullmatch(r"\d{1,2} [A-Za-z]+ \d{4}", t.strip()))


def minutes(iso: str) -> int:
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return round(h * 60 + mi + s / 60)


def nice_date(iso: str) -> str:
    y, mo, d = iso[:10].split("-")
    return f"{int(d)} {MONTHS[int(mo) - 1]} {y}"


def load():
    data = json.loads((ROOT / "data/videos.json").read_text(encoding="utf-8"))
    ov = json.loads((ROOT / "data/video-overrides.json").read_text(encoding="utf-8"))

    def prep(items):
        out, seen = [], set()
        for v in sorted(items, key=lambda v: v["published"], reverse=True):
            o = ov.get(v["id"], {})
            if o.get("hide"):
                continue
            title = o.get("title") or clean_title(v["title"])
            if not o.get("title") and looks_untitled(v["title"]):
                continue
            key = title.casefold()
            if key in seen:  # same video uploaded twice: keep the newest-listed once
                continue
            seen.add(key)
            out.append({**v, "title": title, "desc": o.get("desc", ""), "img": o.get("img")})
        return out

    return prep(data["long"]), prep(data["shorts"])


def long_thumb(v, prefix):
    if v["img"]:
        return f'<img src="{prefix}{v["img"]}" alt="Miniatura: {html.escape(v["title"])}" loading="lazy" width="1280" height="714">'
    vid = v["id"]
    return (f'<img src="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg" '
            f'onerror="this.onerror=null;this.src=\'https://i.ytimg.com/vi/{vid}/hqdefault.jpg\'" '
            f'alt="Miniatura: {html.escape(v["title"])}" loading="lazy" width="1280" height="720">')


def meta(v):
    parts = [nice_date(v["published"])]
    if minutes(v.get("duration", "")):
        parts.append(f'{minutes(v["duration"])} min')
    return " · ".join(parts)


def long_card(v, prefix):
    t = html.escape(v["title"])
    desc = f'\n    <p class="muted">{html.escape(v["desc"])}</p>' if v["desc"] else ""
    return f'''<a class="card ep-card" href="https://www.youtube.com/watch?v={v["id"]}" rel="noopener" target="_blank">
  <div class="thumb">{long_thumb(v, prefix)}</div>
  <div class="ep-body">
    <p class="eyebrow ep-meta">{meta(v)}</p>
    <h3>{t}</h3>{desc}
    <span class="link">Ver en YouTube</span>
  </div>
</a>'''


def feature_card(v, prefix):
    t = html.escape(v["title"])
    desc = (f'\n        <p class="muted" style="margin:0">{html.escape(v["desc"])}</p>' if v["desc"] else "")
    img = long_thumb(v, prefix).replace(' loading="lazy"', "")
    return f'''<a class="card ep-feature" href="https://www.youtube.com/watch?v={v["id"]}" rel="noopener" style="text-decoration:none" target="_blank">
      <div class="thumb">{img}</div>
      <div class="ep-body card-pad">
        <p class="eyebrow ep-meta">{meta(v)}</p>
        <h3>{t}</h3>{desc}
        <span class="link">Ver en YouTube</span>
      </div>
    </a>'''


def short_card(v, prefix):
    if v["img"]:
        img = f'<img src="{prefix}{v["img"]}" alt="" loading="lazy" width="540" height="960">'
    else:
        img = f'<img src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="" loading="lazy" width="540" height="960">'
    return f'''<a class="short" href="https://www.youtube.com/shorts/{v["id"]}" rel="noopener" target="_blank">
  <div class="cover">{img}</div>
  <span>{html.escape(v["title"])}</span>
</a>'''


def replace_block(text, name, body, path):
    pat = re.compile(rf"(<!-- {name} -->)(.*?)(<!-- /{name} -->)", re.S)
    if not pat.search(text):
        sys.exit(f"Marker <!-- {name} --> not found in {path}")
    return pat.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text, count=1)


def main():
    check = "--check" in sys.argv
    longs, shorts = load()
    if not longs or not shorts:
        sys.exit("No videos loaded; refusing to empty the pages.")

    pages = {
        PUBLIC / "videos/index.html": {
            "videos:long": "\n".join(long_card(v, "../") for v in longs),
            "videos:shorts": "\n".join(short_card(v, "../") for v in shorts[:SHORTS_ON_VIDEOS_PAGE]),
        },
        PUBLIC / "index.html": {
            "home:feature": feature_card(longs[0], ""),
            "home:long": "\n".join(long_card(v, "") for v in longs[1:1 + LONG_ON_HOME_GRID]),
            "home:shorts": "\n".join(short_card(v, "") for v in shorts[:SHORTS_ON_HOME]),
        },
    }
    changed = []
    for path, blocks in pages.items():
        old = path.read_text(encoding="utf-8")
        new = old
        for name, body in blocks.items():
            new = replace_block(new, name, body, path)
        if new != old:
            changed.append(path.relative_to(ROOT))
            if not check:
                path.write_text(new, encoding="utf-8")
    print(f"{len(longs)} long videos, {len(shorts)} Shorts "
          f"({min(len(shorts), SHORTS_ON_VIDEOS_PAGE)} shown). Latest: {longs[0]['title']}")
    print("Changed: " + (", ".join(map(str, changed)) or "nothing"))
    if check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
