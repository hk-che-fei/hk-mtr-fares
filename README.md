# hk-mtr-fares

Daily mirror of MTR heavy-rail adult Octopus fares for the 車費 web app
(https://hk-che-fei.surge.sh/).

- Source: MTR official open data CSV
  https://opendata.mtr.com.hk/data/mtr_lines_fares.csv
  (the CSV has no CORS header, so browsers cannot fetch it directly;
  this repo republishes it as JSON via GitHub Pages, which does send CORS headers)
- `mtr-fares.json`: `{"d": build date (HKT), "srcModified": CSV Last-Modified,
  "ids": [95 station ids in app order], "mtr": [[fare x10]]}`
- Updated daily by GitHub Actions. Fares are MTR's published data; this is an
  unofficial mirror.
