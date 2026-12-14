# 🚨 Chase Studio

Police chase (US dashcam / helicopter) niche ka **poora system ek jagah** — ustad ke `court-studio` ke pattern par,
magar chase ke liye: clip-level window, watermark check, vision-free tags, aur **32 templates (`T01–T32`, including 8 viral 2026 box-free templates `T25–T32` with `sample.mp4`)**.

| Cheez | Kitna |
|---|---|
| Source channels discover | **1,559** → **544 use=yes** (agency + FOIA) |
| Videos ka data | **42,802** |
| Index | **8,943 usable chase clips**, 200 channels, 36 states — **28 columns**: score 0-100, tier **A/B/C/D** (A95 · B539 · C2053 · D6256), terrain/event/day-night, theme lift, **competitor analog + views**, `dupe_of`/`unique` |
| Competitor corpus | 7,060 chase/mixed videos (poora 28,867) |
| Templates | **32 (`T01–T32`)** (`studio/templates/`, **32/32 `preview.jpg`**, **8/8 viral `T25–T32` `sample.mp4`**, `ALL-VIRAL-TEMPLATES.jpg`), ek engine (`studio/engine.py`) |
| Thumbnails | `tools/viral_thumb.py` (**6 viral 2026 styles**: `pro-lower`, `pursuit-red`, `supercar-tilt`, `bottom-duo`, `split-vanish`, `pure-action` + curved Bezier arrows + `gpt-image-2`) + `thumb_styles.py` (12) |
| Channels | **10 channels** (`channels.json`) — branding + pilot videos ready |
| Config / Portability | `config.env.example` (relative defaults on new PC; local `config.env` gitignored) |
| Tools | **40+ CLIs** (license-gated via `tools/license.py` when server deployed) |

## Kaise chalta hai
```
sources.csv ─verify─▶ channels ─backfill─▶ videos.csv ─build_index─▶ index.csv
                                    │                                   │
                          competitor corpus                  find_clip ─┴─▶ plan_compile
                          (theme lift + analog)                          │
                                              fetch --section ─▶ script ─▶ voice ─▶ studio/build.py ─▶ qa.py
```

## Tools (14)
| Tool | Kaam |
|---|---|
| `verify_sources.py` | discovery + bodycam + handbook + snowball → `sources.csv` (agency/foia/media/compiler) |
| `backfill.py` | 422 channels ki saari videos (metadata, dates, views) — resumable |
| `build_index.py` | tags + theme lift + competitor analog + score/tier → `index.csv` |
| `find_clip.py` | stats / themes / search / suggest / show / use |
| `plan_compile.py` | theme → 5-8 clips → `plan.json` + `EDIT-BRIEF.md` |
| `plan_precheck.py` | plan ke clips ki **facts quality** (date/agency/location/report) + kamzor clips ke badal |
| `hot.py` | lambi video ke andar action window (audio energy, ASR ke bagair) |
| `fetch.py` | sirf window download/kaato (`--section`), NVENC local cut |
| `voice.py` | ai33 James 1.2 (edge fallback) + word timings + cache |
| `thumb.py` | frames → sheet → deterministic thumbnail (1920×1080, arrow) |
| `clip_check.py` | clip use karne se pehle: 2×2 sheet + warnings (watermark/banner/dark) + tick list |
| `clip_facts.py` | description se facts (date/agency/location/speed context/charges) + credit block draft |
| `desk_site.py` | static dashboard `desk/site/index.html` (search + top A/B + naye) |
| `template_previews.py` | har template ke andar `preview.jpg` |
| `qa.py` | 8 checks: length 18-25, narration 50-60%, -14 LUFS, black/freeze/silence |
| `speech_check.py` | final video ki awaaz transcribe karke script se milata hai (VO overlap %) |
| `script_check.py` | words, cold open, banned words, legal wording, credits |
| `desk.py` | rozana naye uploads (RSS, koi bot-block nahi) |
| `update.py` | ek command: sources → videos → index → **dedupe** → coverage |
| `dedupe.py` | ek hi chase jo 2 channels par hai → `dupe_of`/`unique` (suggest/plan isay skip karte hain) |
| `audit.py` | 6 rule checks (compiler/media/junk, homoglyph naam, compilation titles, duplicate id, plans) |
| `new_template.py` / `pack_library.py` | student S-templates / ship manifest |

## Quick start
```bash
python tools/find_clip.py stats
python tools/find_clip.py suggest --n 8
python tools/plan_compile.py --theme rural --n 5 --minutes 22 --slug 03-rural
python studio/build.py "D:\YT videos\Police Chase\videos\03-rural" --template T03 --still 120
```

## Rules
`CLAUDE.md` §4 (10 hard rules): original source only, watermark never touched, source credit on every clip,
no invented speed/route/outcome, arrest ≠ guilt, no captions, no music, NVENC only, -14 LUFS.

## Docs
`docs/RUNBOOK.md` (step 0 → upload) · `docs/THEME-LIFT.md` · `docs/TEMPLATES.md` · `docs/PARITY.md` (ustad vs hum,
40 knobs) · `docs/AUDIT.md` (rule audit) · `docs/TEST-RESULT.md` (20 checks, 0 fail) · `docs/USTAD-INVENTORY.md` · `PROGRESS.md`

## Videos
`config.env` mein `CHASE_MEDIA_DIR` set karo (default: `D:\YT videos\Police Chase` agar maujood ho, warna `./projects/`).
Deliverables: `channels\<NN-Name>\<NN. Title>\` (`final.mp4`, `thumbnail-A/B/C.jpg`, `metadata.md`).
