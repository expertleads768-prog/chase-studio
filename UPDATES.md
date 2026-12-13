# UPDATES — library taaza rakhne ke 3 tareeqe

Library do hisson mein hai:
1. **Code + tools** (git) — `tools/`, `studio/`, `docs/`, `niche/`
2. **Data** (`library/`) — sources.csv, videos.csv, index.csv, competitor_videos.csv

## Mode A — kuch nahi (default)
Repo jaisa hai waisa. Library purani rahegi, magar sab chalta rahega.

## Mode B — khud update karo (recommended)
```bash
python tools/update.py            # naye channels + naye uploads + index + coverage
python tools/update.py --index-only
```
Resumable hai: `library/raw/<handle>.json` cache ki wajah se sirf naye channels fetch hote hain.
20-30 min (250+ channels) — pehli dafa; baad mein 5-10 min.

## Mode C — schedule par (roz)
Windows Task Scheduler (owner apni marzi se):
```
schtasks /create /tn "chase-studio update" /sc daily /st 05:00 ^
  /tr "cmd /c cd /d \"D:\Main Pipeline\Claude\chase-studio\" && python tools\update.py >> library\update.log 2>&1"
```
(AGENTS.md rule: desktop `.bat` banao hi nahi — schedule seedha command chalawe.)

## Kya update hota hai
| File | Kaise |
|---|---|
| `library/sources.csv` | naye discovery/snowball channels (verify_sources) |
| `library/videos.csv` | naye uploads (backfill, dedupe by video_id) |
| `library/index.csv` | score/tier/analog dobara (build_index) |
| `library/coverage-report.csv` | kaun kitna de raha hai (update.py) |

## Kya NAHI hota
- `library/used.json` (tumhara ledger) — chhua nahi jata.
- Template/edited files — git pull se overwrite nahi (student ke S-templates gitignored).
