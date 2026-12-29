# CHASE-STUDIO — Complete Police Chase YouTube Studio (Agent Operating Contract)

> **Rule #1:** Never ask the user to run terminal commands — **you run every command yourself**. The user only picks topics/channels or approves major choices.
> **Portable & License-Free:** No license key required. Works from any folder on any PC. All 5 real recorded CC0 SFX files are bundled in `studio/assets/sfx/`.

---

## 1. Repo Map

| Folder / File | Purpose |
|---|---|
| `library/` | **9,010+ verified agency & FOIA police-chase clips** (`index.csv`, `sources.csv`, `used.json`, `FRESH-CASES-REPORT.md`) |
| `tools/` | Complete CLI suite: `doctor.py`, `sync.py`, `daily_refresh.py`, `desk.py`, `find_clip.py`, `channels.py`, `fetch_batch.py`, `master_builder.py`, `viral_thumb.py`, `qa.py`, `audit.py` |
| `studio/` | GPU NVENC render engine (`engine.py`, `build.py`), **32 templates (`T01–T32`, viral showcase `T25–T32`)**, and bundled real CC0 SFX (`studio/assets/sfx/`) |
| `desk/site/index.html` | Offline visual dashboard of newest uploads & top Tier A/B cases |
| `niche/` & `docs/` | Competitor research, viral thumbnail contact sheets (`docs/ALL-VIRAL-THUMBNAILS.jpg`), commentary rules (`docs/COMMENTARY-RULES.md`), `RUNBOOK.md` |
| `setup_daily_task.bat` | One-click Windows Task Scheduler setup (`ChaseStudio-DailyDesk`, daily 8:00 AM silent refresh) |

Media output defaults to `./projects` on a fresh PC (or set `CHASE_MEDIA_DIR` in `config.env`).

---

## 2. Daily Fresh Cases System (Automatic)

```bash
python -X utf8 tools/daily_refresh.py --days 14
```
- Scans all verified active agency & FOIA channels (RSS with automatic `yt-dlp --flat-playlist` fallback if YouTube throttles RSS `503`).
- Re-scores `library/index.csv` (A/B/C/D tiers), runs `dedupe.py` + `audit.py` (6/6 hygiene gate), refreshes `desk/site/index.html` and `library/FRESH-CASES-REPORT.md`.
- On Windows, run `setup_daily_task.bat` once to automate this silently every day at **8:00 AM**.

---

## 3. 10/10 Master Viral Benchmark Production Method (MANDATORY)

Every full-length video (`28–40 min`, `1920×1080 30fps yuv420p`) follows the proven viral benchmark:

1. **Pick 5–6 Fresh Unused Agency/FOIA Clips** (never in `library/used.json`, zero TV news, zero vlogs, zero compilations, zero unresolved escapes).
2. **Download & Visual-Map First:**
   ```bash
   python -X utf8 tools/fetch_batch.py "<staging>\_<tag>_full" "c1:<id>,c2:<id>,c3:<id>,c4:<id>,c5:<id>,c6:<id>"
   ```
   - **Visually inspect EVERY `map_cN.jpg` contact sheet** before writing the spec! Drop any clip that has no clear capture/PIT/takedown, is a compilation, or is off-lane. Watch out for Natural State Transparency (NST) photo outros at the very end (~last 35–45s).
3. **Write `spec_<tag>.json`** (follow exact schema in **`docs/SPEC-SCHEMA.md`** & **`docs/spec.example.json`**):
   - **5 complete stories**, each structured with **Continuous Capture Bridge** (30–60s unbroken `1.0x` lead-up straight into the PIT/spike/takedown/arrest!), **`1.3x` cruising ramps** for long highway stretches, and **`1.0x` real-time climax + arrest**.
   - **Hook-First 3-Clip Montage (`0:00–0:20`):** `mute_source: true` + continuous narrator Cold Open + real CC0 `car_pass` bed & `whoosh` sting.
   - **Single 30fps Animated Typewriter `CASE 1..5` Cards (`T25–T32`)** + real CC0 keyboard tick SFX + spoken `"Case one." .. "Case five."`
   - **End-of-Case Charges / Outcomes:** Factual charges/outcomes strictly from official agency descriptions (never fabricate facts!).
   - **Audio Mix:** Smooth voice-triggered `sidechaincompress` ducking (`attack=75ms, release=420ms`), O(1) CC0 cabin-ambience gap-fill (`0` silence dropouts `< -38 dB`), broadcast **`-14 LUFS / <= -1.5 dBTP`**.
4. **Render on GPU NVENC (Pure GPU VRAM Cutting + CUDA 320×180 Scans):**
   ```bash
   python -X utf8 tools/master_builder.py "<spec.json>"
   ```
   - Automatically cuts on GPU VRAM (`-hwaccel cuda -hwaccel_output_format cuda`), generates AI33 voiceovers (with 14-attempt 503 backoff), renders on `h264_nvenc`, masters audio, writes `final.mp4` + `metadata.md`, updates `library/used.json`, generates the 15-tile `_<tag>_master_qc.jpg`, runs Whisper Hook + `Case 1..5` verification, and **auto-cleans all heavy scratch/raw folders**.
5. **Visually Inspect the 15-Tile QC Sheet (`_<tag>_master_qc.jpg`)** before marking done!
6. **Generate 3 Viral Thumbnails (`thumbnail-A/B/C.jpg`)** via `tools/viral_thumb.py` matching each channel's signature style (`01-pursuit-red`, `02-supercar-tilt`, `03-pro-lower`, `04-bottom-duo`, `10-split-vanish`, `16-pure-action`, etc.) and visually QC every thumbnail!

---

## 4. HARD RULES (Never Violate)

1. **Original agency / FOIA sources only** — zero TV news rips, zero compilations, zero duplicates across videos.
2. **Never crop, cover, or blur** source watermarks; credit every case on-screen (`Source: <uploader> · Case N`) and in `metadata.md`.
3. **Never fabricate** speeds, charges, names, or outcomes — only state verified facts from the official report/footage. Arrest ≠ guilt (`"alleged"`, `"charged with"`).
4. **Real recorded CC0 SFX only** (bundled in `studio/assets/sfx/`) — never synthetic oscillator/noise beeps, no background music, no burned captions.
5. **GPU NVENC only** (`h264_nvenc` + `-hwaccel cuda`), max 1 GPU render at a time, and **immediately delete scratch/temp files** after QC passes so disk never fills up.
6. **Never commit `config.env` or API keys.**
