# PARITY — ustad ki `court-studio` vs hamari `chase-studio`

Har knob ka muqabla (inventory: `docs/USTAD-INVENTORY.md` §10 ke 40 points).
Status: ✅ barabar/better · 🟡 kaam karta hai magar adhoora · ❌ abhi nahi · ➖ chase mein zaroorat nahi.

## 0. Numbers

| Cheez | Ustad (court) | Hum (chase) | Farq |
|---|---|---|---|
| Source channels (discovered) | 36 | **1,559** | 43x |
| Source channels (use=yes) | 36 | **544** (agency + FOIA) | 15x |
| Videos ka data | 10,981 | **42,802** | 3.9x |
| Usable chase clips (index) | 10,673 transcripts | **8,943** | 0.84x |
| A/B tier clips | 81 | **634** (A95 + B539) | **7.8x** |
| Har row par score + tier | ✅ 24 cols | ✅ 28 cols | better |
| Competitor corpus | 3,017 videos | **7,060** | 2.3x |
| Analog per row | 10,673 | 8,942 | barabar |
| Templates | 34 (T14+B5+S15) | **32 (`T01–T32`)** + student S-series (32/32 `preview.jpg`, 8/8 viral `sample.mp4`, `ALL-VIRAL-TEMPLATES.jpg`) | ✅ |
| Tools | 18 py (~2,400 L) + desk (~1,100 L) | **42 py** (portable `config.env` + license-wired) | ✅ |
| Daily desk | ✅ RSS→InnerTube→site | ✅ `desk.py` + `desk_site.py` (`desk/site/index.html`) | ✅ |

## 1. 40 knobs

| # | Knob | Ustad | Hum | Status |
|---|---|---|---|---|
| 1 | Agent contract (`CLAUDE.md`) | 65 L | `CLAUDE.md` (rules + commands + gates) | ✅ |
| 2 | Env contract | `studio/docs/SETUP.md` | `studio/docs/SETUP.md` + `TEST-ON-NEW-PC.md` | ✅ |
| 3 | Update policy | `UPDATES.md` (3 modes) | `UPDATES.md` (3 modes + Task Scheduler) | ✅ |
| 4 | Acceptance test | `TEST-ON-NEW-PC.md` 11 steps | `TEST-ON-NEW-PC.md` 12 steps + PASS numbers | ✅ |
| 5 | Search CLI 7 verbs | `find_case.py` | `find_clip.py` (stats/themes/search/suggest/show/use) + `hot.py` alag | ✅ |
| 6 | Niche lift | `LIFT` dict (hand) | `docs/THEME-LIFT.md` (data se, within-channel) | ✅ better |
| 7 | Salience lexicon + windows | `HEAT` + `hot_windows(600/60)` | `hot.py` — audio energy + change + silence penalty (numpy) | ✅ (ASR ke bagair) |
| 8 | Phrase search | `search --text` (transcripts) | `search --text` (title/tags) | 🟡 (chase mein transcript nahi) |
| 9 | Anti-repeat ledger | `used.json` + `use` | `used.json` + `use` | ✅ |
| 10 | Index schema | 24 cols | 26 cols (+state/terrain/event/daynight/analog_match) | ✅ better |
| 11 | Sharded transcripts | 35 shards / 137 MB | ➖ (koi ASR nahi) — `pack_library.py --shards` index ke liye | ➖ |
| 12 | Coverage honesty | `coverage-report.csv` | `coverage-report.csv` (update.py banata hai) | ✅ |
| 13 | Manifest + delta sync | `.files.json` + `sync_library()` | `.files.json` (`pack_library.py`); sync client maujood | 🟡 server baqi |
| 14 | Licence gate | Worker + client | client wired in 8 core CLIs (`_lic.require()`) + **worker code + local test 19/19**; Cloudflare deploy baqi | ✅ (deploy baqi) |
| 15 | One-command updater | `tools/update.py` | `tools/update.py` (verify→backfill→index→coverage) | ✅ |
| 16 | Library packer | `pack_library.py` | `pack_library.py` (manifest + shards) | ✅ |
| 17 | Download only window | `fetch.py --section` | `fetch.py --section` (yt-dlp + NVENC local cut) | ✅ |
| 18 | Local ASR | faster-whisper | ➖ (dashcam mein bolne wala nahi; radio keywords baad mein) | ➖ |
| 19 | Incident splitter | `cases.py` (docket call) | `hot.py` + `plan_compile.py` (5-8 clips/theme) | ✅ (chase version) |
| 20 | Camera-tile detection | `layout.py` (Zoom grid) | ➖ (single dashcam) — `studio/engine.py` frames | ➖ |
| 21 | Active-tile detection | green border | ➖ | ➖ |
| 22 | Layout family engine | `layouts.py` 9 families | `studio/engine.py` **32 templates (`T01–T32`)**, blur intro, glowing text, tactical reticle/circle, photo cards | ✅ |
| 23 | Template folder contract | `template.json`+bg+preview+sample | `style.json` + `README.md` + **`preview.jpg`** (32/32) + **`sample.mp4`** (8/8 viral `T25–T32`) + `ALL-VIRAL-TEMPLATES.jpg` | ✅ |
| 24 | Student template maker | `new_template.py` | `new_template.py` (S-series, based_on) | ✅ |
| 25 | Script contract | `script.json` | `project_pack.py` → `script.md` skeleton + `edit/project_plan.json`; `script_check.py` gate | ✅ |
| 26 | Length policy | `target_len()` (source-derived) | **18-25 min hard**, 80 wpm, 50-60% narration | ✅ (chase policy) |
| 27 | Length gate | `!! TOO SHORT` | `tools/qa.py` → `!! TOO SHORT` / `!! TOO LONG` + narration band | ✅ |
| 28 | Narration over moving footage | 0.5× slow-mo + mute | source audio -12 dB duck under VO, footage moves (chase rule) | ✅ better |
| 29 | Caption/plate engine | ASS karaoke | plates Pillow se (credit/card/labels), `captions: off` | ✅ |
| 30 | Loudness | `-14 LUFS / -1.5` | same, verified -14.7 on video 01 + preview | ✅ |
| 31 | Preview outputs | `--still`, `--sample` | `studio/build.py --still`, 90 s preview | ✅ |
| 32 | Voice abstraction + cache | edge/ai33/11labs + cache | `tools/voice.py` (ai33 James 1.2 + edge fallback + hash cache) | ✅ |
| 33 | Card/beat renderer | `beats.py` 13 types | ❌ (chase ko zaroorat nahi; legal-explainer ho to baad mein) | ❌ |
| 34 | Research + source log | `research.py` (Serper/wiki/Pexels) | `clip_facts.py` (description se date/agency/location/speed/charges + credit block draft); web/news research nahi | 🟡 |
| 35 | Auto B-roll | `autobroll.py` | ❌ (chase footage already moving) | ➖ |
| 36 | Thumbnail frame picker | `thumbnail.py frames` | `tools/thumb.py frames` + sheet (sharpness/brightness) | ✅ |
| 37 | Deterministic compositor | `pro_thumb.py` | `tools/viral_thumb.py` (**16 viral 2026 templates** + curved Bezier arrows + `gpt-image-2` base, `docs/ALL-VIRAL-THUMBNAILS.jpg`) + `thumb_styles.py` (12) | ✅ |
| 38 | ChatGPT thumbnail app | `thumbnail-gpt/` | ❌ (owner ka light-retouch workflow manual) | ❌ |
| 39 | Title/SEO formulas | `TITLES-SEO.md` | `studio/docs/TITLES-SEO.md` (chase formulas + credits) | ✅ |
| 40 | Daily desk | `desk/` RSS→InnerTube→site | `tools/desk.py` (RSS + chase prefilter) + `desk_site.py` (static dashboard) | ✅ |

**Score: ✅ 29 · 🟡 3 · ❌ 2 · ➖ 6** (40 mein)

## 2. Jo abhi bhi missing hai (order of value)
1. **Daily desk** (#40) — 422 channels ke naye uploads khud aayein. Bina iske hum `update.py` par hain (manual/scheduled).
2. **`beats.py`** (#33) — "was this chase legal" explainers ke liye cards. Abhi nahi chahiye.
3. **`research.py`** (#34) — news/article/footage research. Abhi nahi chahiye.
4. **thumbnail-gpt** (#38) — owner light-retouch workflow se kaam chal raha hai.
5. **Licence server deploy** (#14) — client ready, worker baqi.
6. **`script.json` builder** (#25) — abhi `plan.json` + EDIT-BRIEF hai; writer `script.md` likhta hai.

## 3. Jahan hum ustad se aage hain
- **Source discovery apne aap** (`verify_sources.py`: ego-browser 100 queries + bodycam 608 + snowball).
- **Score/tier data se** (quantile A/B/C/D) — ustad ke tier ka formula file mein nahi tha.
- **Analog matching** token-IDF se (7,060 competitor videos), har row par.
- **`hot.py`** bina ASR (audio energy + change + silence) — 30-40 min video par ~10 s.
- **12 templates** ek engine se, har ek ka apna card/frame/transition/end + data-gated gauge/minimap
  (verified data na ho to slot skip — koi invented speed/route nahi).
- **`qa.py`** ek hi command mein 8 checks (length/narration/loudness/black/freeze/silence) — video 01 par 8/8 PASS.
