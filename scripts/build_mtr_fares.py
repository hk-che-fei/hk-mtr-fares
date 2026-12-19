#!/usr/bin/env python3
"""Fetch MTR official fare CSV and build a compact JSON matrix for the 車費 web app.

Output mtr-fares.json:
  {"d": "YYYY-MM-DD" (HK date built), "srcModified": <CSV Last-Modified or null>,
   "ids": [station ids in app order], "mtr": [[adult Octopus fare x10, ...], ...]}
Fares are integers of HK$ x10 (e.g. 199 = $19.9), matching the app snapshot format.
"""
import csv
import io
import json
import sys
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

CSV_URL = "https://opendata.mtr.com.hk/data/mtr_lines_fares.csv"

# Station ids in the exact order used by the 車費 app snapshot (95 heavy-rail stations).
STATION_IDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
               21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38,
               39, 40, 41, 42, 43, 48, 49, 50, 51, 52, 53, 54, 55, 57, 64, 65, 67, 68,
               69, 71, 72, 73, 74, 75, 76, 78, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89,
               90, 91, 92, 93, 94, 96, 97, 98, 99, 100, 101, 102, 103, 111, 114, 115,
               116, 117, 118, 119, 120]


def main() -> int:
    req = urllib.request.Request(CSV_URL, headers={"User-Agent": "Mozilla/5.0 hk-che-fei mtr-fares updater"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
        last_modified = resp.headers.get("Last-Modified")
    text = raw.decode("utf-8-sig")
    idx = {sid: i for i, sid in enumerate(STATION_IDS)}
    n = len(STATION_IDS)
    matrix = [[0] * n for _ in range(n)]
    found = 0
    for row in csv.DictReader(io.StringIO(text)):
        try:
            src = idx.get(int(row["SRC_STATION_ID"]))
            dest = idx.get(int(row["DEST_STATION_ID"]))
            fare = float(row["OCT_ADT_FARE"])
        except (KeyError, TypeError, ValueError):
            continue
        if src is None or dest is None:
            continue
        matrix[src][dest] = round(fare * 10)
        found += 1

    # Validation: refuse to publish a broken/partial matrix.
    if found < 8000:
        print(f"FAIL: only {found} fare rows matched", file=sys.stderr)
        return 1
    zeros = [(a, b) for a in range(n) for b in range(n) if a != b and matrix[a][b] == 0]
    # Central<->Hong Kong and Tsim Sha Tsui<->East Tsim Sha Tsui are $0 walk interchanges.
    if len(zeros) > 10:
        print(f"FAIL: {len(zeros)} zero off-diagonal fares", file=sys.stderr)
        return 1
    admiralty, tai_po_market = idx[2], idx[72]
    if not (100 <= matrix[admiralty][tai_po_market] <= 400):
        print("FAIL: Admiralty->Tai Po Market fare out of sane range", file=sys.stderr)
        return 1

    out = {
        "d": datetime.now(ZoneInfo("Asia/Hong_Kong")).strftime("%Y-%m-%d"),
        "srcModified": last_modified,
        "ids": STATION_IDS,
        "mtr": matrix,
    }
    with open("mtr-fares.json", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"OK rows={found} zeros={len(zeros)} Admiralty->TaiPoMarket={matrix[admiralty][tai_po_market]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
