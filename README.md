# 🚨 Chase Studio

Police chase (US dashcam / helicopter) niche ka **poora system ek jagah** — ustad ke `court-studio` ke pattern par,
magar chase ke liye: clip-level window, watermark check, vision-free tags, aur 12 templates.

| Cheez | Kitna |
|---|---|
| Source channels discover | **1,286** → **423 use=yes** (295 agency + 128 FOIA) |
| Videos ka data | **25,982** (398 channels scanned; 7,995 chase-flagged) |
| Index | **6,405 usable chase clips**, 119 channels, 36 states — **28 columns**: score 0-100, tier **A/B/C/D** (A66 · B384 · C1488 · D4467), terrain/event/day-night, theme lift, **competitor analog + views**, `dupe_of`/`unique` |
| Competitor corpus | 7,060 chase/mixed videos (poora 28,867) |
| Templates | **T01-T12** (`studio/templates/`), ek engine (`studio/engine.py`) |
| Tools | 17 (neeche) |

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
`D:\YT videos\Police Chase\videos\<NN-slug>\` — `final.mp4`, `script.txt`, `prompts.txt`, `metadata.md`, `images/`
