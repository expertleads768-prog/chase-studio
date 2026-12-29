# Chase Studio — Automated Police-Chase YouTube Production Studio

A complete, **100% portable, license-free** faceless YouTube production studio for real police-chase agency & FOIA dashcam/bodycam documentaries — built for AI coding agents (**Antigravity**, **Claude Code**, **Cursor**) and NVIDIA GPU NVENC rendering.

![Viral Thumbnails](docs/ALL-VIRAL-THUMBNAILS.jpg)

---

## What's Inside

- **9,010+ Verified Agency & FOIA Clips** (`library/index.csv`) across 267+ active police & FOIA channels — pre-tagged by theme (`pit`, `spike`, `helicopter`, `motorcycle`, `wrongway`, `night`, `rural`, `stolen`, `foot`), scored `0–100`, tiered `A/B/C/D`, and matched to viral competitor analogs.
- **Automatic Daily Fresh-Cases System** (`tools/daily_refresh.py` + `setup_daily_task.bat`) — scans all active verified channels (YouTube RSS + automatic `yt-dlp` fallback if YouTube throttles RSS), re-scores `index.csv`, dedupes, runs the 6/6 hygiene audit, and generates `library/FRESH-CASES-REPORT.md` + offline visual dashboard `desk/site/index.html`.
- **GPU-First Video Factory** (`tools/master_builder.py` + `studio/engine.py`) — pure GPU-VRAM cutting (`-hwaccel cuda -hwaccel_output_format cuda`), CUDA `320×180` black/freeze QA, 30fps animated Typewriter `CASE 1..5` cards, voice-triggered sidechain audio ducking, O(1) CC0 cabin-ambience gap-fill (`0` silence dropouts), and broadcast `-14 LUFS / <= -1.5 dBTP` mastering.
- **32 Templates (`T01–T32`)** including 8 flagship 2026 viral styles (`T25–T32`) + **16 Viral Thumbnail Styles** (`tools/viral_thumb.py`) + **5 Bundled Real Recorded CC0 SFX** (`studio/assets/sfx/`).

---

## Quick Start on Any New PC (3 Steps)

1. **Install dependencies** (Python 3.10+, FFmpeg with NVENC if you have an NVIDIA GPU):
   ```bash
   pip install pillow faster-whisper yt-dlp edge-tts
   ```
2. **Configure your voice key:**
   - Copy `config.env.example` → `config.env`
   - Paste your `AI33_KEY` (or leave empty to use free `edge-tts`)
   - *(Optional)* Set `CHASE_MEDIA_DIR` to where you want rendered videos saved (defaults to `./projects`)
3. **Enable daily automatic fresh cases (Windows):**
   - Double-click **`setup_daily_task.bat`** (registers a silent daily 8:00 AM task)
   - Or run manually anytime: `python -X utf8 tools/daily_refresh.py --days 14`

Then open this folder in **Antigravity** or **Claude Code** — the agent automatically reads `AGENTS.md`, `CLAUDE.md`, and `START-HERE-ANTIGRAVITY.md` and handles everything end-to-end.

---

## Daily Usage Cheatsheet

```bash
python -X utf8 tools/daily_refresh.py --days 14   # Pull new cases + update report & dashboard
python -X utf8 tools/channels.py list             # Check 10-channel lanes & fresh clip supply
python -X utf8 tools/find_clip.py suggest --n 10  # Browse top unused A/B cases
python -X utf8 tools/audit.py                     # Run 6/6 library hygiene gate
```
