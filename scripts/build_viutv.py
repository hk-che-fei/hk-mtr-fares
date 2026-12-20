#!/usr/bin/env python3
"""Fetch ViuTV Ch.99 EPG, extract NBA games, write viutv.json.

Runs daily on GitHub Actions. If the EPG cannot be fetched or no NBA
game parses, the existing viutv.json is kept untouched (stale games are
filtered out by date in the app) so a parser break never wipes good data.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import date, datetime, timezone

EPG_URL = "https://viu.tv/epg/99"
OUT = os.path.join(os.path.dirname(__file__), "..", "viutv.json")

ZH_TEAMS = [
    ("ATL", ["老鷹", "鷹隊"]), ("BOS", ["塞爾特人"]), ("BKN", ["籃網"]),
    ("CHA", ["黃蜂"]), ("CHI", ["公牛"]), ("CLE", ["騎士"]),
    ("DAL", ["獨行俠"]), ("DEN", ["金塊"]), ("DET", ["活塞"]),
    ("GSW", ["勇士"]), ("HOU", ["火箭"]), ("IND", ["溜馬"]),
    ("LAC", ["快艇"]), ("LAL", ["湖人"]), ("MEM", ["灰熊"]),
    ("MIA", ["熱火"]), ("MIL", ["公鹿"]), ("MIN", ["木狼", "灰狼"]),
    ("NOP", ["鵜鶘"]), ("NYK", ["紐約人", "尼克"]), ("OKC", ["雷霆"]),
    ("ORL", ["魔術"]), ("PHI", ["76人", "七六人"]), ("PHX", ["太陽"]),
    ("POR", ["拓荒者"]), ("SAC", ["帝王", "國王"]), ("SAS", ["馬刺"]),
    ("TOR", ["速龍", "暴龍"]), ("UTA", ["爵士"]), ("WAS", ["巫師"]),
]


def zh_to_abbr(text):
    for abbr, keys in ZH_TEAMS:
        if any(k in text for k in keys):
            return abbr
    return None


def parse_epg(html, today=None):
    today = today or date.today()
    text = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"[ \t]+", " ", text)
    games = []
    for m in re.finditer(r"(\d{1,2})月(\d{1,2})日([\s\S]*?)(?=\d{1,2}月\d{1,2}日|$)", text):
        month, day, body = int(m.group(1)), int(m.group(2)), m.group(3)
        nba = re.search(r"NBA[^\n]*\n?\s*([^\n]{2,30}?)\s*對\s*([^\n]{2,30})", body)
        if not nba:
            continue
        a, b = zh_to_abbr(nba.group(1)), zh_to_abbr(nba.group(2))
        if not a or not b:
            continue
        year = today.year + (1 if month < today.month - 6 else 0)
        games.append({"date": f"{year}-{month:02d}-{day:02d}", "teams": [a, b]})
    return games


def main():
    req = urllib.request.Request(EPG_URL, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
    except Exception as e:
        print(f"EPG fetch failed ({e}); keeping existing viutv.json")
        return 0
    games = parse_epg(html)
    if not games:
        print("No NBA game parsed from EPG; keeping existing viutv.json")
        return 0
    # Keep still-future games from the previous file that fall outside
    # the current EPG window.
    today = date.today().isoformat()
    try:
        with open(OUT) as f:
            old = json.load(f).get("games", [])
    except Exception:
        old = []
    seen = {(g["date"], tuple(sorted(g["teams"]))) for g in games}
    for g in old:
        key = (g["date"], tuple(sorted(g["teams"])))
        if g["date"] >= today and key not in seen:
            games.append(g)
            seen.add(key)
    games = [g for g in games if g["date"] >= today]
    games.sort(key=lambda g: g["date"])
    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": EPG_URL,
        "games": games,
    }
    with open(OUT, "w") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"Wrote {len(games)} ViuTV NBA game(s): {games}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
