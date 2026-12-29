# AGENTS.md — Read This First (Any AI Agent: Antigravity / Claude Code / Cursor)

**Read `START-HERE-ANTIGRAVITY.md` and `CLAUDE.md` before doing anything.**
This repo is **100% portable, license-free, and self-contained** — it works from any folder on any PC.

## Quick Commands
- `python -X utf8 tools/daily_refresh.py --days 14` — Pull brand-new police-chase cases from 267+ verified agency/FOIA channels, re-score `library/index.csv`, dedupe, audit, and update `library/FRESH-CASES-REPORT.md` + `desk/site/index.html`.
- `python -X utf8 tools/channels.py list` — Show all 10 channels + fresh A/B clip supply.
- `python -X utf8 tools/find_clip.py stats` — Library stats (`9,010+` verified agency/FOIA clips).
- `python -X utf8 tools/fetch_batch.py <dir> "c1:<id>,..."` — Download raw footage + 4×4 visual contact sheets.
- `python -X utf8 tools/master_builder.py <spec.json>` — Full 10/10 GPU NVENC video build + audio mastering + QC sheet + Whisper verify + automatic scratch cleanup.
- `python -X utf8 tools/viral_thumb.py` — Generate 16 viral 2026 thumbnail styles (`A/B/C` per video).
- `setup_daily_task.bat` — One-click Windows Task Scheduler setup for daily 8:00 AM automatic fresh-cases refresh.
