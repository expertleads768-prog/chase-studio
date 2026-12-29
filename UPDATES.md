# UPDATES — Automatic Daily Fresh Cases & GitHub Sync

Chase Studio keeps your clip library fresh automatically — **no license server required**.

---

## 1. Fastest Way for Friends / Collaborators (`tools/sync.py`)

If the main PC pushes daily fresh cases to GitHub (`origin/main`), run **1 command** (or ask your AI agent *"sync fresh cases"*):

```bash
python -X utf8 tools/sync.py
```

- Pulls the latest `library/index.csv`, `library/videos.csv`, `library/FRESH-CASES-REPORT.md`, `desk/site/index.html`, and any engine/template upgrades.
- **Zero merge conflicts:** automatically preserves your local `library/used.json` so your used-clip ledger is never overwritten.

---

## 2. Independent Automatic Daily Refresh on Your Own PC (Windows)

Double-click **`setup_daily_task.bat`** once.

- Registers a silent Windows Scheduled Task (**`ChaseStudio-DailyDesk`**) running every day at **8:00 AM** (with `StartWhenAvailable`, so if the PC was asleep/off at 8 AM, it catches up automatically when turned on).
- Scans all **267+ active verified agency & FOIA channels** using your home internet (YouTube RSS + automatic `yt-dlp --flat-playlist` fallback if RSS returns `503`), rebuilds `library/index.csv`, runs `dedupe.py` + `audit.py` (6/6 hygiene gate), updates `desk/site/index.html`, and writes `library/FRESH-CASES-REPORT.md`.

To run a manual refresh anytime (Windows / Mac / Linux):
```bash
python -X utf8 tools/daily_refresh.py --days 14
```

---

## 3. Maintainer Mode (Auto-Push Daily Cases to GitHub)

On the maintainer's PC (with SSH push access to `origin/main`), add `--git-push`:
```bash
python -X utf8 tools/daily_refresh.py --days 14 --git-push
```
Every morning after passing the 6/6 hygiene audit, updated `library/` and `desk/site/` files are committed and pushed to GitHub automatically (`library/used.json` and `config.env` are never touched).

---

## What Never Gets Overwritten
- `config.env` (gitignored — your API keys & paths stay private)
- `library/used.json` (protected by `tools/sync.py`)
- Your rendered videos and custom templates
