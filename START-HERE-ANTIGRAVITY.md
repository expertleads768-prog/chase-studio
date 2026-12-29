# START HERE — Chase Studio (Antigravity & Any New Chat / PC)

> Read this file + `CLAUDE.md` first before starting any task.
> **100% Portable & License-Free** — works from any folder on any Windows/Mac/Linux PC.

## 1. Current System Status
- **Library:** **9,010+ verified police-chase clips** from 267+ active agency & FOIA channels (`library/index.csv`, `tools/audit.py` CLEAN 6/6).
- **Daily Auto-Refresh:** `tools/daily_refresh.py` (RSS + automatic `yt-dlp --flat-playlist` fallback when YouTube returns `503`) updates `library/index.csv`, `library/FRESH-CASES-REPORT.md`, and `desk/site/index.html`. Double-click `setup_daily_task.bat` on any new Windows PC to schedule it silently at **8:00 AM daily**.
- **Video Engine (`studio/engine.py` + `tools/master_builder.py`):**
  - Pure GPU-VRAM story cutting (`-hwaccel cuda -hwaccel_output_format cuda` + `scale_cuda`, ~10.8× realtime).
  - CUDA `320×180` black/freeze detection (~24× realtime).
  - O(1) CC0 cabin-ambience silence gap-fill (`amix=inputs=2`, `0` dropouts) + Attempt-1 calibrated broadcast mastering (`-14 LUFS / <= -1.5 dBTP`).
  - 30fps transparent RGBA animated **Typewriter `CASE 1..5` cards** + bundled real CC0 SFX (`studio/assets/sfx/`).
  - **32 templates (`T01–T32`)**, including the 8 flagship 2026 viral templates **`T25–T32`**.
  - **16 viral 2026 thumbnail templates** (`tools/viral_thumb.py`, showcase in `docs/ALL-VIRAL-THUMBNAILS.jpg`).

## 2. First-Time Setup on a New PC (3 Minutes)
1. Install **Python 3.10+**, **FFmpeg** (with NVIDIA NVENC support on GPU PCs), and Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `config.env.example` → `config.env` and add your `AI33_KEY` (or leave blank to use free `edge-tts` automatically). Optionally set `CHASE_MEDIA_DIR` and `CHASE_STAGING_DIR`.
3. Run the 1-command readiness check:
   ```bash
   python -X utf8 tools/doctor.py
   ```
4. *(Windows)* Double-click **`setup_daily_task.bat`** to turn on automatic daily 8:00 AM fresh-cases updates on your own PC — **OR** run `python -X utf8 tools/sync.py` anytime to pull daily fresh cases directly from GitHub with zero `used.json` conflicts.
5. Open this folder in **Antigravity / Claude Code / Cursor** and simply tell the agent: *"Make a new video for Channel 01"* — the agent reads `CLAUDE.md` + `docs/SPEC-SCHEMA.md` and runs the entire pipeline automatically!

## 3. 10-Channel Blueprint (`niche/channels/channels.json`)

| ID | Channel | Lane | Viral Template | Voice (ai33) | Primary Thumbnail Style |
|---|---|---|---|---|---|
| 01 | Pursuit Vector | pit+highway | `T25` | James (`EkK5I93UQWFDigLMpZcX`) | `01-pursuit-red` |
| 02 | Dust & Diesel | rural+crash | `T27` | Brian (`nPczCjzI2devNBz1zQrb`) | `16-pure-action` |
| 03 | Spike Response | spike | `T28` | George (`JBFqnCBsd6RMkjVDRZzb`) | `02-supercar-tilt` |
| 04 | Stolen Plate | stolen | `T26` | Liam (`TX3LPaxmHKxFdv7VOQHJ`) | `03-pro-lower` |
| 05 | Two Wheels Down | motorcycle | `T32` | Chris (`iP95p4xoKVk53GoZ742B`) | `10-split-vanish` |
| 06 | Air Unit Live | helicopter+night | `T29` | Roger (`CwhRBWXzGAHq8TQ4Fs17`) | `03-pro-lower` |
| 07 | Wrong Way | wrongway | `T31` | Eric (`cjVigY5qzO86Huf0OWal`) | `01-pursuit-red` |
| 08 | County Lines | multi+city | `T30` | Callum (`N2lVS1w4EtoT3dr4eOWO`) | `04-bottom-duo` |
| 09 | Bail Out | foot+gun | `T32` | Sarah (`EXAVITQu4vr4xnSDxMaL`) | `03-pro-lower` |
| 10 | Night Shift | night+city | `T29` | Adam (`pNInz6obpgDQGcFmaJgB`) | `04-bottom-duo` |

## 4. Standard Production Loop
```bash
# 1. Refresh fresh cases & check unused clips
python -X utf8 tools/daily_refresh.py --days 14
python -X utf8 tools/find_clip.py suggest --n 12

# 2. Download 6 candidate clips + 4x4 visual contact sheets
python -X utf8 tools/fetch_batch.py "<staging>/_ep01_full" "c1:<id1>,c2:<id2>,c3:<id3>,c4:<id4>,c5:<id5>,c6:<id6>"

# 3. Visually inspect map_c1..c6.jpg -> drop weak/uncaptured clip -> write spec_ep01.json -> render!
python -X utf8 tools/master_builder.py spec_ep01.json

# 4. Inspect _ep01_master_qc.jpg -> generate 3 viral thumbnails (A/B/C) -> verify!
python -X utf8 tools/audit.py
```

See `CLAUDE.md` for all hard rules, `docs/SPEC-SCHEMA.md` + `docs/spec.example.json` for exact `spec.json` syntax, `docs/COMMENTARY-RULES.md` for script rules, and `docs/RUNBOOK.md` for individual tool flags.
