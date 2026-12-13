# USTAD INVENTORY — `court-studio` read file-by-file (1:1 replication brief for `chase-studio`)

**Reference repo (read-only):** `D:\YT videos\Judge\court-studio`
**Audited:** 13 Dec 2026 · **Every file opened** except `.git/`, `node_modules/`, and binary media
(`.jpg/.mp4/.png/.gz` bodies) — those are inventoried by path/size only.
**Purpose:** hand another agent an exact, number-bearing map of the ustad repo so a police-chase
studio can be built to the same standard (or better) without re-reading it.

> Convention: **"not in files"** = the thing is referenced by some doc/script but does not exist in the
> repo. Exact paths, numbers and commands are quoted verbatim.

---

## 0. Repo at a glance

| Folder / file | What it is | Size evidence |
|---|---|---|
| `CLAUDE.md` | Agent operating instructions (root) | 65 lines, 4,669 B |
| `README.md` | Student-facing front door | 51 lines, 2,847 B |
| `UPDATES.md` | Update policy (optional vs teacher autopilot) | 49 lines |
| `TEST-ON-NEW-PC.md` | 11-step install + end-to-end test script | 170 lines |
| `tools/` | 4 maintainer/student CLI scripts | find_case 203 L, license 171 L, update 46 L, pack_library 48 L |
| `library/` | 10,981 court recordings: `index.csv` + 35 transcript shards + 3 audit CSVs | index.csv 5.18 MB, 10,982 lines |
| `desk/` | Daily-update pipeline + static student site | 12 modules, 691 transcripts, 66 channels |
| `niche/` | Niche research: playbook, B-roll breakdown, 14-competitor report, 10 CSVs, judge sources | REPORT.md 255 L, competitor_videos.csv 1.29 MB |
| `studio/` | Video factory: 34 templates, 14 tools, 5 docs, 6 example projects | largest tool beats.py 403 L |
| `thumbnail-gpt/` | Node + Playwright app that drives the user's ChatGPT for thumbnails | thumb.js 360 L, gen_one.js 116 L, open.js 48 L |
| `.gitignore` | Splits "shipped" vs "student-local" files | 32 lines |
| `LICENSE` | **not in files** (no licence file at repo root) |
| `.github/workflows/` | **not in files** (removed — `UPDATES.md` explains why) |

Media inventory (binary, not read): 34 template `sample.mp4` + 34 `preview.jpg` + 34 `bg.jpg`,
`studio/templates/ALL-TEMPLATES.jpg` (1.34 MB) and `ALL-BROLL-TEMPLATES.jpg` (493 KB),
`desk/site/assets/preview.png` (214 KB), `niche/competitors/thumb_contact_sheet.jpg` (587 KB),
`library/transcripts/*.jsonl.gz` (35 shards, 8.2 MB largest = `1stdistrictcourtofappealsh542.jsonl.gz`).

Scale claims vs measured reality (quote both):

| Claim (README/CLAUDE) | Measured in files |
|---|---|
| "10,981 public court recordings" | `index.csv` = **10,981 data rows** ✔ |
| "36 judge/court channels" | `coverage-report.csv` = **36 rows**; `index.csv` has **34 unique `channel` values**; `desk/channels.yml` = **66 channel entries** |
| "14 competitor channels, 3,017 videos" | `competitor_videos.csv` = **3,017 rows** ✔ |
| "34 templates (T01–T14, B01–B05, S01–S15)" | **34 folders**, each with 4 files ✔ |
| "19 templates" (`TEST-ON-NEW-PC.md`, `README.md` step 4) | 14 T + 5 B = 19 ✔ (S-series is student-local, gitignored) |

---

## 1. Root docs — the rules and the flow they encode

### 1.1 `CLAUDE.md` (root, 65 lines)

The whole contract in one page. Rules it encodes:

- **"Student ko commands chalane ko mat kaho — tum chalao."** The agent runs every command; the
  student only answers questions.
- Folder map: `library/` (10,981 recordings, 36 channels), `desk/` (new uploads, optional),
  `niche/` (breakdown), `studio/` (14 layout + 5 research templates, voice, captions, render).
- **License is HARD:** every tool asks for a key, `python3 tools/license.py activate <KEY>`,
  one key = one PC. "License code ko kabhi edit, bypass ya disable mat karo."
- **Updates are optional:** `python3 tools/update.py` (5–15 min), never run unasked;
  library is not in the repo — it downloads on activation; `python3 tools/license.py library` if missing.
- Search verbs (section 1) with exact examples:
  `topics`, `search --topic "sovereign" --n 8`, `search --judge simpson --topic bond`,
  `search --text "living man" --n 8`, `suggest --n 8`, `hot <id>`, `show <id> --from 10:00 --to 20:00`,
  `use <id>`.
- Output contract: give the student **5–8 options** (title, judge/channel, length, topic, `why`,
  competitor `like:` views) and then **recommend one** with a one-line reason.
- Niche truth stated as a hard input: **"cop / civil-rights courtroom conflict ~12× views**,
  outburst/contempt and sovereign citizen good, plain sentencing saturated."
- Pipeline (section 2) for a video: `fetch.py <project> "<url>" --section A B` → `cases.py <project> --all`
  → (studio/CLAUDE.md) layout → script → voice → build → render.
- Output quality rules: auto-captions mishear names → confirm against the Whisper transcript + video,
  else say "the judge"/"the defendant"; **only official court/judge feeds**; competitor footage/narration
  never reused; skip "DO NOT RECORD", minors, victims, sealed cases; never commit `config.env`.

### 1.2 `README.md` (51 lines)

- Elevator pitch: library + desk + niche + studio in one repo; `![templates](studio/templates/ALL-TEMPLATES.jpg)`.
- Student flow: `git clone https://github.com/naveedpcworld-droid/court-studio.git` → `claude` →
  license key → plain-language prompts ("Judge Simpson ki koi sovereign citizen wali video do",
  "cop ke against koi achha case dhoondo", "mujhe suggest karo kya banaun",
  "is case pe T05 template mein 10 min ki video banao").
- Deps: `python3, ffmpeg, yt-dlp, faster-whisper, edge-tts`; B-templates need free keys in
  `studio/config.env` (from `config.env.example`).
- Folder table + rights paragraph (public feeds only; competitors = metadata/analysis only).

### 1.3 `UPDATES.md` (49 lines) — three-mode update policy

1. **Do nothing** — clone and use, the library works offline.
2. **Autopilot** — the teacher's system pulls new court videos **every 6 hours**; the student's tools
   re-check the licence roughly **every ~12 hours** and silently download only changed files.
   Force it with `python3 tools/license.py library`.
3. **Own-machine update (optional)** — `python3 tools/update.py` / `--max-new 20`; only `desk/data/`
   changes; new rows show as tier `NEW` in `find_case.py`; runs on home internet because YouTube
   sometimes blocks GitHub's datacenter IPs.
- **GitHub Actions auto-update is gone** ("band hai") because the library is no longer public.
- Template fixes arrive by `git pull`; **student templates `S01-…`, projects and `config.env` are never
  touched by a pull**; conflict → rebuild the changed T/B template as an S-template.
- Worked example of making a template:
  `python3 tools/new_template.py "red court" --from T02 --set accent=#E53935 caption.position=below
  caption.style=box --bg meri_photo.jpg --project <project>` → `S01-red-court` + `preview.jpg`.

### 1.4 `TEST-ON-NEW-PC.md` (170 lines) — the acceptance test

Rules: record every test PASS/FAIL/SKIPPED with exact error; fix code and re-run; **never `git push`**;
**look at every image produced — "file exists" is not a pass**; run long steps in background;
total ~1–1.5 hours; only stop to ask the user for (a) licence key, (b) ChatGPT login, (c) optional keys.

Steps and their PASS criteria (these are the real numbers to replicate):

| # | Step | Command(s) | PASS looks like |
|---|---|---|---|
| 0 | Install | `winget install --id Git.Git / Python.Python.3.12 / OpenJS.NodeJS.LTS / Gyan.FFmpeg / Google.Chrome`; `brew install git python node ffmpeg yt-dlp`; `pip install -U yt-dlp faster-whisper edge-tts pillow numpy pyyaml youtube-transcript-api trafilatura pypdf` (+`opencv-python` optional) | `ffmpeg -filters` contains ` ass ` and ` drawbox ` |
| 1 | Repo + licence | `git clone …`; `python3 tools/license.py activate CS-XXXX-XXXX-XXXX`; `status` | `library/index.csv` + **35 files** in `library/transcripts/`; "✅ activated on this PC" |
| 2 | Library search | `topics`, `search --topic sovereign --n 5`, `search --judge simpson --n 5`, `search --text "i do not consent" --n 5`, `suggest --n 5`, `hot abVO4pMscUQ`, `show abVO4pMscUQ --from 1:28:00 --to 1:30:00` | topics ≈ **24**; text search hits 5+ videos in seconds; `hot` prints `fetch.py … --section` lines |
| 3 | Update | `python3 tools/update.py --max-new 3` | ends `done. daily-desk videos now: N`; only `desk/data/`, `desk/site/data/` changed |
| 4 | Fetch + transcribe | `fetch.py graves-test "<url>" --section 4920 6180`; `cases.py graves-test --all`; `layout.py graves-test` | `src.mp4` ≈ 21 min; open `layout_check.jpg`, red box covers the Zoom picture not the black bars |
| 5 | Script + voice | copy example `script.json`; `voice.py --test edge "…"`; `voice.py graves-test` | 6 blocks (hook, p1–p4, outro), **~175 s** total narration |
| 6 | Build all templates | `build.py graves-test --template T02 --dry`; then `build.py`+`render.py --still 120` for **T01..T14 and B01..B05** | dry run prints ≈ **14:00** (13:30–14:30); 19 preview stills opened |
| 7 | Render | `render.py --template T02 --sample 60`, `T07 --sample 60`, `T02` | samples 60 s with sound+captions; final ≈ 14 min; **first 36 s = 3 highlights with "COMING UP…"** |
| 8 | Beats (offline) | `python3 -c "…beats.render(dict(type='doc', …)); beats.render(dict(type='charge', …))"` | doc card shows yellow marker over "not later than 48 hours"; nothing shakes |
| 9 | Thumbnail | `thumbnail.py graves-test frames --at 520 545 600 615 625 800`; `make --left … --right … --text "CORPORATE FICTION?!" --highlight "FICTION?!" --sub "JUDGE SAYS NO"`; `fix "…"` | both photos **attached before the prompt is sent**; `thumbs/thumb_1.jpg` = 1920×1080; same two real people; text spelled exactly |
| 10 | Student flow | fresh chat: "Judge Perkins ki koi sovereign citizen wali video dhoondo…" | agent uses `find_case.py`, not web search; 5–8 options with reasons |
| 11 | Report | write `TEST-REPORT.md` | PC specs, table step/PASS/FAIL/time, every bug + fix, `git status`, paths of final + 2 samples + thumbs + 19 previews |

---

## 2. `tools/*.py` — the four CLIs

### 2.1 `tools/find_case.py` (203 lines) — library search

Bootstrapping: `import license as _lic; _lic.require()` (one key = one PC) and, if
`library/index.csv` is missing, `_lic.sync_library()` — the library lives on the teacher's server.

```
python3 tools/find_case.py topics
python3 tools/find_case.py judges
python3 tools/find_case.py search --topic "sovereign" [--n 20] [--min-minutes 5] [--all]
python3 tools/find_case.py search --judge simpson --topic bond
python3 tools/find_case.py search --channel <handle> --text "living man"
python3 tools/find_case.py search --text "i do not consent"
python3 tools/find_case.py suggest --n 10
python3 tools/find_case.py hot <video_id>
python3 tools/find_case.py show <video_id> --from 12:30 --to 20:00
python3 tools/find_case.py use <video_id>
```

Key logic worth copying exactly:

- **`load()` = two-source union.** Reads `library/index.csv`, then appends every video from
  `desk/data/index.json` that is not already present, has `transcript_status == "ok"` and
  `publish_transcript != False`. Those rows get `tier='NEW'`, `score='3'`,
  `shard='desk:data/transcripts/<id>.json'`, `themes` from `topic_labels`, `cop='1'` if
  `cop_misconduct` in topics, `outburst='1'` if `contempt` in topics.
- **`LIFT` (niche weighting, "median-view lift vs channel baseline")** — 10 entries:
  `Cop misconduct / civil rights: 3.0`, `Outburst / contempt: 2.2`, `Sovereign citizen: 1.8`,
  `Pro se / self-represented: 1.6`, `Murder / homicide: 1.4`, `Child abuse / children: 1.3`,
  `Eviction / housing: 1.3`, `DUI / drunk driving: 1.2`, `Family / custody: 1.2`, `Sentencing: 0.8`.
- **`HEAT` lexicon** — 36 keys, weight 1–4: `contempt 4, sovereign 4, jurisdiction 3, interrupt 3,
  stop talking 4, shut up 4, outrageous 4, ridiculous 3, nonsense 3, disrespect 4, lying 3, liar 4,
  yell 3, handcuff 4, remand 3, take him into custody 4, into custody 2, revoke 2, bond revoked 3,
  i do not consent 4, living man 4, no contact 2, escape 2, body cam 3, bodycam 3, dashcam 3,
  probable cause 2, lawsuit 2, sanction 3, prison 1, years in 1, deputy 1`.
- **`niche_score(r)`** = `round(score * max(LIFT.get(theme,1.0)) + 2*(outburst==1) + 2*(cop==1), 1)`.
- **`hot_windows(lines, top=3, win=600)`** — sliding 600 s window stepped 60 s, heat = Σ count(word)×weight,
  windows must be ≥ `win*0.8` apart, returns top 3 with the literal next command
  `fetch.py <project> "<url>" --section <start> <end>`.
- **`search --text`** streams the gzip shard once, groups rows by `shard`, prints hit count and
  `jump: <url>&t=<first_hit>s`.
- **`suggest`** sorts by niche score then keeps at most **one video per (channel_handle, first theme)**
  so results are spread out; excludes ids in `library/used.json`.
- `hms()` formatting; `parse_t()` accepts `H:MM:SS`, `M:SS` or seconds; `match()` requires
  `has_transcript == 'yes'`, `--min-minutes` default **5**.

### 2.2 `tools/license.py` (171 lines) — one key = one PC

```
python3 tools/license.py activate CS-XXXX-XXXX-XXXX   # binds this PC, then syncs library
python3 tools/license.py status
python3 tools/license.py library [--force]
```

- Server: `COURT_LICENSE_SERVER` env or default
  `https://court-studio-license.naveedpcworld.workers.dev`; endpoints `/activate`, `/check`, `/library`.
- `RECHECK = 12*3600`, `OFFLINE_GRACE = 30*86400` (30 days offline works).
- State file `~/.court-studio/license.json` = `{key, device, ok_at, name}`.
- `device_id()` = `sha256("court-studio|<machine id>|<os>")[:40]`; machine id from
  `IOPlatformUUID` (mac), `HKLM\SOFTWARE\Microsoft\Cryptography\MachineGuid` (Windows),
  `/etc/machine-id` (Linux), fallback `uuid.getnode()`.
- `_call()` sends `{key, device, host}`; **HTTP ≥500 or 429 is treated as "server busy", never as a
  refusal** (raise → retry/offline path). `activate()` retries **4×** with `sleep 5*(i+1)`.
- `sync_library()`: POST `/library` with `file=manifest.json` (retries **8×** for Cloudflare edge lag),
  diff against `library/.files.json` (sha256 per path), download only changed files to `.part`,
  verify sha256, `os.replace`, unpack `tarfile` when `f['unpack']`, print percent per file.
- `require()` — called at the top of every tool: no key → exit with the activate command; wrong device →
  "Ye license kisi aur PC ka hai"; `time.time() - ok_at < RECHECK` → pass; else POST `/check`;
  offline → grace; then **autopilot `sync_library()`** wrapped in try/except.
- `if 'REPLACE' in SERVER: return` — the escape hatch before the worker is deployed.

### 2.3 `tools/update.py` (46 lines) — optional own-machine update

```
python3 tools/update.py [--max-new 40] [--channel "@handle"]
```

- `_lic.require()` first; auto-`pip install` any of `PyYAML / yt-dlp / youtube-transcript-api` that
  fails to import (fallback `--user --break-system-packages`).
- Runs, in `desk/` cwd: `python -m pipeline.ingest --max-new N [--channel X]` →
  `pipeline.refresh --limit 30` → `pipeline.build_site`; then prints
  `done. daily-desk videos now: <len(index.json.videos)>`; exits with ingest's return code.

### 2.4 `tools/pack_library.py` (48 lines) — maintainer packer

```
python3 tools/pack_library.py <court-transcript-library dir>
```

- Inputs: `<SRC>/catalog.csv` and `<SRC>/competitor-analysis/analysis/original_opportunities.csv`
  (joined on `video_id`); per-video transcript file `catalog.csv.transcript_file`.
- Output: `library/index.csv` (one row per video, same 24 columns as §8.1) and
  `library/transcripts/<channel_handle>[-N].jsonl.gz`, **new shard every 40 MB**
  (`LIMIT = 40*1024*1024`), `gzip compresslevel=9`, each line `{"id": <video id>, "t": [[sec, text], …]}`.
- Timestamp parser: `^\[(\d+(?::\d+){1,2})\]\s*(.*)` → seconds. Rows with no transcript get
  `has_transcript='no'` and empty `shard`. Final print: `N videos, M with transcripts, K shards`.

---

## 3. `studio/tools/*.py` — the video factory (14 files)

### 3.1 `common.py` (193 lines) — paths, encoders, geometry, length policy

- Constants: `W, H, FPS = 1920, 1080, 30`; `STUDIO/TEMPLATES/PROJECTS` paths;
  **hardcoded GPU path** `D:\Tools\ffmpeg-nvenc\bin` prepended to `PATH` if it exists.
- `h264_args(bitrate='8M')`: macOS → `h264_videotoolbox -b:v`; Windows + that dir →
  `h264_nvenc -preset p4 -rc vbr -cq 22 -b:v 8M -maxrate 16M -bufsize 24M -pix_fmt yuv420p
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv`; else
  `libx264 -preset veryfast -crf 20`.
- `whisper_device()` → registers pip CUDA/cuDNN DLL dirs, `ctranslate2.get_cuda_device_count()>0`
  ⇒ `('cuda','float16')`, else `('cpu','int8')`.
- `load_template(tid)` accepts `T3` or `T3-american-flag` (normaliser compares letter + stripped zeros).
- `geom(t)` — legacy frame geometry: `cw=cam_w (default 900)`, `ch=cw*9/16`, `gap`, caption
  `band=170`, `position on|below|above`, frame `style lines|outer|box`, `thickness`, `divider`.
- **`target_len(hearing_sec)` — the owner's length rule (critical):**
  `m<=20 → 100%`; `20<m<=60 → 1-(m-20)/40*0.33` (60 min ⇒ 67% = 40 min);
  `60<m<=120 → 0.67-(m-60)/60*0.15` (120 min ⇒ 62 min);
  `m>120 → (62+(m-120)*0.25) min`.
  Docstring: *"never shrink a long hearing to 8-10 min."*
- Helpers: `proj_dir`, `run`, `dur` (ffprobe), `video_size`, `load_json/save_json`,
  `hexcol`, `filt_path` (ffmpeg filter path escaping `C\:/x`), `cat_path` (concat list),
  `tool_cmd` (CLI or `python -m` fallback for `yt-dlp`, `edge-tts`).
- `_lic.require()` runs on import — every studio tool is licence-gated.

### 3.2 `fetch.py` (58 lines) — step 1: source + transcript

```
python3 tools/fetch.py <project> <youtube-url|local-file> [--model small.en]
python3 tools/fetch.py <project> <url> --section 600 1200
```

- yt-dlp metadata print: `%(title)s\t%(channel)s\t%(view_count)s\t%(duration)s` → `source.txt`
  (plus a line `section A-B s of the original` when clipped).
- Download: `-f bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]/b --merge-output-format mp4`;
  `--download-sections *A-B --force-keyframes-at-cuts` when `--section`.
- Transcribe: `faster_whisper.WhisperModel(model, device, compute_type)` with
  `word_timestamps=True, vad_filter=True`; default model **`small.en`** ("~10–15 min per hour of audio",
  `base.en` ≈ 2× faster); progress every 50 segments.
- Writes `src_full.mp4`, `tx_full.json` (`[{s,e,t,w:[[start,end,word],…]}]`), `transcript_full.txt`
  (`[MM:SS.s] text`), `source.txt`. Prints next command.

### 3.3 `cases.py` (96 lines) — step 2: split a long stream into cases

```
python3 tools/cases.py <project>              # list cases -> cases.json + cases.txt
python3 tools/cases.py <project> --pick 3     # cut case 3
python3 tools/cases.py <project> --range 612 1490
python3 tools/cases.py <project> --all
```

- `CALL` regex (docket-call boundaries): `(state|people|commonwealth|city|county|united states|
  government)( of x)? (versus|vs|v) <Name>` **or** `case number|case no|in the matter of|file number|
  next case|next matter|next up|calling the case|calling the matter` **or** `\d{2}[- ](cr|cf|cm|gf|tr|fh|ct|dv|sc|cv)[- ]\d{2,}`.
- `HEAT` = 35 conflict words (contempt, custody, jail, remand, warrant, revoke, sovereign, jurisdiction,
  outrageous, interrupt, stop talking, deputy, handcuff, bond, sentence, years, prison, lying, liar,
  disrespect, arrest, attorney of fact, living man, trust, consent, ridiculous, nonsense,
  probation violation, no contact, victim, escape, take him, cuff, shut, yell).
- `--min-gap 45` (seconds) between accepted case calls; start of each case = `s['s'] - 1.0`.
- `cases.txt` header: `N case(s) found in X min`, a SHORTLIST (≥3 min, by heat, top 8), then per case
  `CASE n  M:SS - M:SS (x min, y words, heat h)` + opening + up to 8 hot lines.
- `cut(st,en)` → ffmpeg `-ss/-to` + `h264_args('10M')` + `aac 192k` → `src.mp4`, re-based `tx.json`,
  `transcript.txt` (`[%7.1f] text`), `case.json` (`{from,to}`).

### 3.4 `layout.py` (257 lines) — step 3: find camera tiles, verify by eye

```
python3 tools/layout.py <project>
```

- Samples `fps=1`, scaled to **960×540 gray** via rawvideo pipe; numpy + `scipy.ndimage`.
- `tiles_of(frame)`: mask `>20`, row/col fill profiles, `segs_where`, `change_points(jump=0.3/0.25)`,
  `split_by`, and `seam_split()` (recursive split on straight median edges at 1/3, 1/2, 2/3 —
  "real camera rarely has such a full-width line"; thresholds `D[k]>14`, `score>6`, depth 4).
- Handles three worlds: pure black-bordered Zoom grids; edge-to-edge touching tiles; a single camera
  filling the frame (then `full_frame` trim of uploader text: `y0 ≥ SH*0.08`, `x0 ≥ SW*0.04`,
  `x1 ≤ SW*0.96`). Main pair = the row that holds two similarly sized tiles (`good()`: width ≥0.3W,
  height ratio 0.8–1.25); everything else becomes PiP, max **9 tiles**, main pair first.
- Signature quantised to 40 px, merged if a segment is <4 frames; layouts reused when every tile edge
  within `0.04*W`; `inset = 0.015` per side; output sizes rounded **down to even** (`//2*2`).
- **Active speaker from the Zoom green border**: `green_score()` checks the thin band just outside a
  tile's top/bottom edge (`G>60`, `G-max(R,B)>30`), `max(sc) > 0.35` ⇒ that tile is speaking; flicker
  <3 s merged; `speakers` kept only if ≥2 distinct tiles were active.
- Writes `layout.json`
  `{size:[SW,SH], layouts:{L0:{tiles:[[x,y,w,h],…]}}, modes:[[layout_id,start,end],…], speakers:[[start,end,tile],…]}`
  and `layout_check.jpg` — one frame per layout, red boxes + `L0: n tile(s), x min on screen`.
- Prints per-layout minutes, `active speaker known for x min (n switches)`, `CHECK: …layout_check.jpg`,
  `NEXT: write script.json, then python3 tools/voice.py`.

### 3.5 `layouts.py` (225 lines) — 9 layout families → 1920×1080 slots

`plan(T, n, mode) -> {slots:[{tile,rect,zoom,border,shadow,label}], boxes:[(x,y,w,h,color)],
texts:[{key,x,y,an,size,color,box}], bg:'image'|'blur', cap:{y,align,x}}`.
`n` = number of camera tiles, `mode = 'normal' | 'vo'` (narration moments).

| Family | Key geometry (px) |
|---|---|
| `_strip` | 2 cams side by side: `cw=cam_w(900)`, `ch=cw*9/16`, `gap`, centred; 3rd tile → PiP at 34% of right cam, inset 16 px; frame styles lines/outer/box; caption y from `cap.inset` |
| `_news` | footage box `40,40,1300,731`; right CASE FILE panel `1370,40,510,737` at `#0B1426@0.88`; ticker `0,800,1920,92` + accent block `0,800,300,92`; 2nd cam PiP `440×248` inside footage; text keys `panel_head, case_title, court, charge, judge, ticker_tag, title` |
| `_spotlight` | main `50,90,1360,765`, right column `1450,90,420,236` stacked (up to 3), 1-cam variant `240,70,1440,810` |
| `_fullbleed` | 1 cam = `0,0,1920,1080`; 2 cams = `0,0,956,H` + `964,0,956,H` with 8 px accent divider; 3rd `760,40,400,225`; caption scrim `0,H-230,1920,230 @0.35` |
| `_cinema` | letterbox bars `top=138`, height `804` (≈2.39:1); 2 cams `954` each, 12 px black divider; 3rd cam `1460,168,420,236` |
| `_bigpip` | cam0 full screen; cam1 `1150,590,720,405`; cam2 `1390,60,480,270`; caption scrim `0,H-200,1120,200 @0.45` |
| `_gallery` | grid inside `60,40,1800,840`, cols 1/2/3 for n≤1/≤4/else, 24 px gutters, 16:9 cells, name tags bottom-left |
| `_versus` | halves `0,0,950,H` + `970,0,950,H`, 20 px gap, colour bars, plate rows `y=10..96`, VS badge `900,470,120,120` |
| `_lawpanel` | footage `40,70,1240,698`; white notes panel `1310,70,570,698`; text keys `panel_head`,`note` |

`FAMILIES` dict keys: `strip, news, spotlight, fullbleed, cinema, bigpip, gallery, versus, lawpanel`.

### 3.6 `voice.py` (141 lines) — step 5: narrator + word timings

```
python3 tools/voice.py <project> [--provider edge|ai33|elevenlabs]
python3 tools/voice.py --test ai33 "Testing one two"   # -> <temp>/voice_test.mp3
```

- Provider resolution: CLI `--provider` → `script.json.voice_provider` → `config.env VOICE_PROVIDER` → `edge`.
- `edge` (FREE, default): `edge-tts --voice en-US-BrianMultilingualNeural --rate +0% --text … --write-media`;
  retries 4×, last attempt forces `en-US-BrianMultilingualNeural`; needs `edge-tts >= 7.3` (older = HTTP 403).
  Other valid names quoted: `en-US-AndrewMultilingualNeural`, `en-US-AvaMultilingualNeural`.
- `ai33`: multipart POST `https://api.ai33.pro/v3/text-to-speech` (`xi-api-key`), poll
  `/v3/task/<id>` every 3 s up to **120×**, then download `metadata.audio_url`.
- `elevenlabs`: `POST https://api.elevenlabs.io/v1/text-to-speech/<voice>?output_format=mp3_44100_128`,
  body `{text, model_id: ELEVENLABS_MODEL|eleven_multilingual_v2, voice_settings:{stability:0.5,
  similarity_boost:0.75, speed}}`.
- Caching: `vo/<id>.mp3` + `vo/<id>.mp3.txt` containing `sig = "<provider>|<voice>|<text>"` — unchanged
  text is never re-synthesised ("Text badla? Sirf voice.py dobara chalao").
- Then Whisper `small.en` on each block → `vo_tx.json` = `{block_id: [[start,end,word],…]}` (caption timing).
- Prints `N voice blocks, Xs of narration (provider)`.

### 3.7 `build.py` (316 lines) — step 6: timeline assembly

```
python3 tools/build.py <project> --template T05        # -> project_T05.json
python3 tools/build.py <project> --template T05 --dry  # length estimate only
```

- **Crops once per unique tile**: `crop=<w>:<h>:<x>:<y>,scale=1600:-2` (landscape) or `scale=-2:900`
  (portrait), `-hwaccel cuda -c:v h264_nvenc -preset p1 -cq 20`; filenames `crop_<md5[:8]>.mp4`;
  audio extracted once to `audio.m4a` (`aac 192k`).
- Overlay model (RVE-style): every overlay has `id, type, from(frames), durationInFrames, row, left,
  top, width, height, rotation`. Rows: caption 1, text 2, shape 3, video 5, shadow 6, sound 7,
  narration sound 8, music 9, background image 9.
- `place()` per slot: fit = `cover` when `force_cover` or aspect ratio within 0.8–1.25, else `contain`
  (renderer adds blurred fill); `zoom`, `gray` (when `vo_style in ('bw','focus_bw')`), border boxes,
  name tags from `script.json.labels` / `labels_default`.
- Timeline: **highlights montage (2–4 clips, real audio, `cold_tag` on the first) → hook narration →
  hearing segments cut at each commentary `at` → outro**. During every narration the footage that
  leads up to that moment plays at **0.5×** with court audio muted (`footage(t, src_end - dd*0.5,
  src_end, speed=0.5, mode='vo')`), or the template's `vo_style: focus` punches one camera full screen.
- Cutting: `skip` ranges removed; `keep` inverted into skips automatically; `auto_trim` (default 2.5 s)
  splits silence gaps > threshold to `[p1+0.4, n0-0.4]`; `clip()` plays court audio only and collects
  word-level captions from `tx.json`.
- B-roll beats (if template `broll: true` and `vo[].beats`): beat starts from the narration word in
  `bt['at']` via `word_time()`, forced ≥2.5 s apart, first beat at 0; `court` beats replay footage
  slowed; other beats render through `beats.render()` with auto `hl_at` when the highlight phrase is
  spoken; `frame` beats take a still from `src.mp4` at `t`/`tile`.
- Captions: sort all words, group with `max_words` from the template (default 4) or a >0.6 s gap,
  min duration 400 ms, per-word `startMs/endMs` → karaoke data. Caption position per moment stored in
  `zones` (layout changes move captions).
- Output `project_<tid>.json` = `{overlays, durationInFrames, fps, width, height, template}`.
- **Length gate** printed every run:
  `template <id>: final length M:SS (n commentary blocks + hook/outro, k cuts)` then
  `hearing X min -> target Y min (script target_min | default rule)`; if `t < tg*0.9` →
  `!! TOO SHORT by N min … Do NOT ship a N-min video for a M-min hearing`; if `t > tg*1.25` →
  `!! LONGER than target … cut dead parts with 'skip'`.
- Optional `T['music']` → `assets/music/<file>` bed at `music_vol` (default 0.12) with 0.8 s fade-in /
  1.2 s fade-out. **`studio/assets/music/` is not in files** and no shipped template has a `music` key.

### 3.8 `render.py` (199 lines) — step 7: MP4 / still / sample

```
python3 tools/render.py <project> --template T05
python3 tools/render.py <project> --template T05 --still 95   # -> preview_T05.jpg
python3 tools/render.py <project> --template T05 --sample 45  # -> sample_T05.mp4
```

- Groups overlays by `from` frame, composes each group back-to-front by `row`: background image →
  `drawbox` shapes (supports `#RRGGBB@alpha`) → video layers with `setpts=(PTS-STARTPTS)/speed`,
  optional `crop` zoom, `hue=s=0` for B&W, `contain` = blurred ¼-res fill (`boxblur=6:1`,
  `eq=brightness=-0.15`) behind a `force_original_aspect_ratio=decrease` letterbox.
- Segments → `concat` demuxer (`-c copy`), then audio: per sound `aresample=48000`, optional `volume`,
  `afade`, `adelay`, all into
  `amix=inputs=N:normalize=0:dropout_transition=0, loudnorm=I=-14:TP=-1.5:LRA=11`.
- Text layer → **ASS** (libass) burned in: styles `Cap` (from template caption dict) and `Txt`
  (`text_font`, default Arial Black); colours converted to `&H00BBGGRR&`; alignment `\an2` centre or
  `\an1` left; caption styles **karaoke** (whole line, current word coloured), **box** (BorderStyle 3 +
  `box_pad`), **pop** (one word, `\fscx70\fscy70\t(0,90,…)100` bounce); `upper` default true;
  `zones` choose the y/x per moment.
- Final mux: `h264_args('8M') -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart`.
- Cleans up the `_seg_*` directory, prints `DONE <path>`.

### 3.9 `beats.py` (403 lines) — B-roll card renderer (PIL → ffmpeg pipe)

13 beat types (docstring + code): `doc`, `article`, `photo`, `frame`, `collage`, `title`,
`definition`, `quote`, `timeline`, `charge`, `checklist`, `broll` (video), `court`.

- Fonts resolved from `FONT_DIRS` (mac + `C:/Windows/Fonts` + linux) with a name→file map
  (Arial Black, Arial, Georgia, Courier New, Times New Roman, Impact, Marker), cached.
- Cards: `card_doc` in 4 skins (`paper`, `dark`, `typewriter`, `clipping`), `card_article` (fake browser
  chrome with 3 traffic-light dots + URL pill), `card_photo` (`clean`/`polaroid`/`tv`).
- Highlight sweep: phrase spans matched case/punctuation-insensitively, revealed left-to-right with
  `prog = ease((t-hl0)/clamp(0.8..2.2, dur*0.35))`, drawn as a **multiply** blend so ink stays dark;
  once `prog>=1` the still frame is cached (`_static_fr`) instead of recomputing.
- **Stillness rule (owner):** cards/photo beats do NOT zoom/pan — only opacity/element animation;
  stock `broll` clips play (`-stream_loop -1`, optional `hue=s=0`, `noise=alls=12:allf=t`,
  letterbox drawbox) with a lower-third caption ("SOURCE: <channel>").
- `Writer` pipes raw rgb24 frames into ffmpeg at 30 fps using `h264_args()`.
- `finish()` applies optional film grain + vignette (precomputed ¼-res mask, GaussianBlur 40) +
  letterbox bars (`0.128*H`).

### 3.10 `research.py` (214 lines) — real material + a source log

```
python3 tools/research.py <p> web     "Texas Code of Criminal Procedure article 14.06"
python3 tools/research.py <p> news    "Byron Laws DWI Harris County"
python3 tools/research.py <p> wiki    "Gerstein v. Pugh"
python3 tools/research.py <p> images  "Harris County Criminal Justice Center" --n 6
python3 tools/research.py <p> broll   "police officer paperwork" [--n 3]
python3 tools/research.py <p> newsclip "Byron Laws verdict"     # 20 s from 8 s, real news only
python3 tools/research.py <p> frames  120 245 610
python3 tools/research.py <p> sources                          # -> research/SOURCES.md
```

- Keys from `studio/config.env`: `SERPER_API_KEY` (2,500 free searches), `PEXELS_API_KEY`;
  `wiki` + `frames` work with no keys.
- `web`/`news` → `https://google.serper.dev/{search|news}`, saves full text of the first **4** results
  with `trafilatura` (PDFs via `pypdf`, first 60 pages) into `research/text/<kind>-<slug>-<n>.txt`
  with URL on line 1.
- `images` → serper images; rejects `imageWidth < 700`, payload `< 40 000` bytes, and any URL matching
  `BAD_IMG` (alamy/dreamstime/shutterstock/gettyimages/istockphoto/123rf/vecteezy/pond5/a&e/youtube/
  ytimg/pinterest/tiktok/facebook/instagram/wallpaper).
- `newsclip` → `yt-dlp --flat-playlist -J ytsearchN:<q>`, keeps channels matching `NEWS_RX`
  (news|abc|cbs|nbc|fox|cnn|msnbc|pbs|npr|wxyz|wdiv|wjbk|ksdk|kare|wfaa|khou|ktla|…|reuters|AP|inside edition|court tv)
  and **rejecting** `COURT_RX` (court cam|court watch|courtroom alice|audit|osg|lone wolf|people in court|
  court lines|law&crime|trial world|bodycam…). Clip length 20 s starting at 8 s; still `.jpg` at 5 s for review.
- `broll` → Pexels `/videos/search`, file width 1280–1920, duration ≥4 s; falls back to images when no key.
- Everything logged in `research/sources.json` (`{kind,title,url,image,credit,file}`) and summarised to
  `research/SOURCES.md` (text links + image/b-roll credits).

### 3.11 `autobroll.py` (122 lines) — mandatory moving B-roll for B-templates

```
python3 tools/autobroll.py <project> [--news] [--force]
```

- Reads `script.json`; backs it up to `script.before-autobroll.json`.
- Per `vo` block: `broll_q` = 2–4 **places/things** queries (never people); `news_q` once per project.
- Beat count `n = max(3, round(narration_seconds/5))` → **~1 beat per 5 s**;
  pattern cycles `['broll','court','photo','broll','news','collage','broll','court','photo']`;
  `court` beats step backwards `t = src_t - 8*ci`; hand-written non-moving beats (doc/charge/timeline…)
  are kept and inserted after the first beat.
- Writes `script.json` back, renders `research/broll_sheet.jpg` (5 columns, 384×216 thumbs, labels
  `block:index type`) — the human/agent must look at it and delete wrong clips, then `--force` rerun.

### 3.12 `thumbnail.py` (199 lines) — frames → ChatGPT thumbnail

```
python3 tools/thumbnail.py <project> frames [--at 520 545 600]
python3 tools/thumbnail.py <project> make --left thumbs/frames/c0_04.jpg --right thumbs/frames/c1_09.jpg \
        --text "CORPORATE FICTION?!" --highlight "FICTION?!" --sub "JUDGE SAYS NO" [--arrow right] [--style split|single|reaction]
python3 tools/thumbnail.py <project> fix "make the red arrow bigger…"
```

- `frames`: samples the hearing, step `max(2.0, duration/180)`; crops up to the first 3 tiles per layout;
  score = `sharpness * (1 + 25*face_area_ratio) * (1 or 0.3 if no face model)`; OpenCV Haar cascade if
  `cv2` present, else sharpness only; picks 6 per camera (spacing 15 s; with `--at`, all with 1 s spacing);
  writes `thumbs/frames/c<k>_<nn>.jpg` + `thumbs/sheet.jpg` (4 columns, labelled with `t=` seconds).
- `make`: ensures the Node app (`npm install`, `node open.js`, CDP port from
  `thumbnail-gpt/config.json` else **9334**, waits 40 s); builds a long prompt (layout split/single/reaction,
  "Keep each person's real face … upscale and restore", "Big bold UPPERCASE text … white letters, the word
  X in bright yellow, thick black outline", red arrow, "Spell every word exactly as written"); requires
  **both photos attached before sending**; saves `thumbs/last_prompt.txt`; runs `gen_one.js --ref … --out …`;
  crops to 1920×1080 → `thumbs/thumb_N.jpg` (quality 93).
- `fix`: `thumb.js --change "<note>"` in the same chat → next `thumb_N.jpg`.

### 3.13 `pro_thumb.py` (268 lines) — deterministic competitor-grade compositor (**no CLI**)

Library module (imported/used ad hoc), 1920×1080 output, Windows font paths
`C:\Windows\Fonts\ariblk.ttf`, `impact.ttf`, `seguibl.ttf`. Functions:

- `enhance_photo_gpt2()` → local model-router `POST http://127.0.0.1:8317/v1/images/edits`
  (`model gpt-image-2`, `size 1536x1024`, `quality high`, key from `MODEL_ROUTER_KEY` or
  `~/cli-proxy-api/config.yaml`); prompt forbids AI text; falls back to PIL LANCZOS + sharpness 1.35
  + contrast 1.12.
- `make_2panel_base()`, `make_3panel_zoom()` (3 vertical frames + centred matte-black quote box, exact
  "@LawBackfires 123K style").
- `_add_gradient(top/bottom/left)`, `_draw_styled_line()` (auto-shrink 104→52 px, stroke 10–12,
  soft shadow layer, black stroke), `_draw_red_arrow()` (7-point polygon, white 6 px outline),
  `render_audit_top()`, `render_audit_left()`, `render_split_clean()` (lower-third + red pill banner).

### 3.14 `new_template.py` (66 lines) — student S-templates

```
python3 tools/new_template.py "red court" --from T02 \
  --set accent=#E53935 caption.position=below caption.style=box frame.color=#E53935 \
  --bg my_background.jpg --project <any project with src.mp4> [--at 60]
```

- Name = `S{max(existing S numbers)+1:02d}-<slug>`; copies `bg.jpg` + any `.png/.ttf/.otf` from the base
  template; `template.json` = base minus `dir/id`, plus `name` and **`based_on`**.
- `--set key=value` with dot paths into nested dicts; values parsed as JSON when possible.
- `--bg` → `ImageOps.fit(..., (1920,1080)).save(bg.jpg, quality=92)`; `--project` → runs
  `build.py <p> --template S0N` then `render.py … --still <at>` and copies the preview into the
  template folder as `preview.jpg`.
- Prints `use it: python3 tools/build.py <project> --template S0N`.

---

## 4. `studio/docs/*.md` — the hard rules and numbers

### 4.1 `SCRIPT-GUIDE.md` (73 lines)

Reference `script.json`:

```json
{"title": "...", "voice": "en-US-BrianMultilingualNeural",
 "cold_open": [51.3, 66.6], "hearing": [1.4, 531.0],
 "skip": [[369.5, 446.5]], "auto_trim": 2.5,
 "vo": [{"id":"hook","broll":16.0,"text":"..."},
        {"id":"p1","at":67.8,"text":"..."},
        {"id":"p2","at":124.7,"text":"..."},
        {"id":"outro","broll":448.0,"text":"..."}]}
```

Field meanings: `cold_open` = hottest 15–30 s (never the ending); `hearing` = docket call → ruling;
`highlights` = hook montage of 2–4 moments, each 4–10 s, total 15–30 s; `skip`/`keep` = length control;
`auto_trim` = silence threshold (0 = off); `info` = T05 panel/ticker fields (`case_title, court, charge,
judge`); `labels` per layout id or `labels_default`; `outro` after the ruling.

Writing rules with numbers: **hook 60–80 words (~25 s)** = who → what → judge's reaction → tease →
**"Let's get into it."**; **commentary block 70–110 words (~25–35 s)** = what happened (1–2 lines) + why
it is wrong/right (1–2 lines) + what comes next; **outro 70–100 words** = ruling + one-line verdict +
comment question; 3rd person, judge by name, numbers spelled out ("thirty-three days"), only transcript
facts, light roasting.

Pacing table: final length *hearing-driven* — `≤20 min → all`, `30 min → ~25 min`, **`1 h → at least 40 min`**,
`1.5 h → ~50 min`, **`2 h → ~1 h`**, `3 h → ~75 min`, or `target_min`; **narration share 25–40%** of final
(Verdictly/CourtroomAlice ~25–30%, Audit the Court ~43%); a commentary block every **2–3 min**, 25–40 s
(60–100 s for B-templates); one court clip **1–4 min**, never 5+ without a break; cut case numbers,
scheduling, "unmute yourself", other people's cases, silence; keep the claim, the judge's answer, the
conflict peak, the ruling, the last lecture. Block counts: `20 min ≈ hook + 7 + outro`, `40 min ≈ 14`,
`60 min ≈ 20`.

### 4.2 `TEMPLATES.md` (43 lines)

- Template folder = `template.json` + `bg.jpg` (1920×1080) + `preview.jpg` + `sample.mp4`.
- Structure comes from a **layout family** in `tools/layouts.py`; families table documents 8 of the 9
  (`lawpanel` is used by B04/S11 but **not in the table** — doc gap).
- Full `template.json` field list with defaults: `name, best_for, layout, bg, frame{style,color,thickness},
  divider{color}, cam_w, gap, shadow, accent, force_cover, vo_style (bw|focus|null), vo_focus_tile, vo_tag,
  cold_tag, name_tags, tag_size, tag_color, text_font, caption{style,position,font,size,color,highlight,
  outline,outline_w,shadow,upper,max_words,box_color,box_pad}`.
- Caption styles: **karaoke** (line, spoken word highlighted), **box** (solid box behind the line),
  **pop** (one big word at a time with a bounce).
- New templates: `new_template.py` → `S01-…`, gitignored ("git pull se kabhi nahi takrata"); a genuinely
  new structure = write a new family function and add it to `FAMILIES`.

### 4.3 `TITLES-SEO.md` (56 lines) — "verified 2026-11-02", data = 13 channels × 60 latest videos

| Channel | Avg views | Top title |
|---|---|---|
| AudittheCourt | 373K | "When a Cop's Testimony IMMEDIATELY Backfires in Court!" (1.5M) |
| Verdictly | 141K | "Squatter Thinks She Can KEEP A $1M Home… Gets MASSIVE Reality Check!" (3.1M) |
| CourtroomAlice | 44K | "Sovereign Citizen REFUSES To Remove His Hat—MASSIVE Mistake" (1.0M) |
| Judge_Reacts | 13K | "Judge OBLITERATES SovCit's Identity Game—Then Threatens a Warrant!" |

7 title formulas (CAPS on 1–3 power words), power-word list (TAUNTS, MOCKS, REFUSES, MASSIVE, BRUTAL,
INSTANT, DESTROYS, OBLITERATES, ERUPTS, EXPLODES, SHUTS DOWN, REALITY CHECK, BACKFIRES),
**title 55–75 characters**, judge name if known, never lie. Then a description template with
`⏱️ Chapters` (0:00 cold open, 0:15 setup, blocks, ruling), fair-use source line, hashtags;
**15–20 tags** with a sample list; thumbnail idea (left = defendant's strangest frame, right = judge's
serious frame, **2–4 words**, red arrow, 16:9); pinned comment = one question.

### 4.4 `SETUP.md` (30 lines)

`python3 --version` (3.9+), `ffmpeg -hide_banner -filters | grep -E " ass "` (libass required),
`yt-dlp --version`, `python3 -c "import faster_whisper, numpy, PIL"`, `edge-tts --version` (**7.3+**).
Mac `brew install ffmpeg yt-dlp` + `pip3 install -U faster-whisper edge-tts pillow numpy`;
Windows `winget install Gyan.FFmpeg yt-dlp.yt-dlp` + pip. Notes: first transcription downloads the
whisper model (~500 MB); hardware encode on macOS (videotoolbox) vs libx264; fonts Arial Black + Impact;
YouTube bot-check workaround `--cookies-from-browser chrome`.

### 4.5 `RESEARCH-BROLL.md` (76 lines)

- B-template table (B01 Case File Explainer, B02 Newsroom Investigation, B03 Evidence Board, B04 Law Class,
  B05 Documentary) with look + when to use.
- Research first: 3–6 questions from the transcript (charge? statute? Supreme Court case? local process?
  lawsuit/news? outcome?). Commands mirror `research.py`.
- **HARD rules:** document beat `text` copied **word-for-word** from `research/text/`; every image looked at
  (right place / right person) else delete; defendant photos never sourced from the internet — use `frame`
  beats; no `article` beat without a real news result; description must carry SOURCES.md links + stock credits.
- Beat schema example (`title`/`doc`/`court` with `at`), rules: first beat at 0, every beat ≥ ~2.5 s,
  the highlighted phrase must also be spoken, 2–5 beats per block, last beat usually `court`.
- Extra script fields: `focus: [[src_start, src_end, tile]]`, `notes: [[src_time, text]]` (B04 panel),
  `info` (B02), `labels_default`.
- Narration style: legal explainer, **4–5 blocks, 60–100 s each**, facts → law → this case, opinion low.
- Auto B-roll is mandatory for B videos: `broll_q` (2–4 places/things), optional `news_q`,
  `autobroll.py --news`, look at `research/broll_sheet.jpg`, news only from real outlets, clip ≤ ~15 s,
  images still, no music.

---

## 5. `studio/templates/` — the 34 templates

Every folder holds exactly **4 files**: `template.json`, `bg.jpg`, `preview.jpg`, `sample.mp4`
(45 s example). Root extras: `ALL-TEMPLATES.jpg` (1.34 MB contact sheet the agent shows the student),
`ALL-BROLL-TEMPLATES.jpg` (493 KB).

**A template definition = `template.json` only.** Fields actually used across the 34 files:
`name, best_for, layout, bg, frame{style,color,thickness}, divider{color}, cam_w, gap, shadow, accent,
force_cover, name_tags, tag_size, left_color, right_color, text_font, panel_head, ticker_tag, cold_tag,
tag_color, vo_style, vo_focus_tile, vo_tag, broll, speaker_follow, skin{...}, caption{...}`.
`skin` (only B01–B05 and S02/S08/S11/S12/S15) configures the beat renderer: `bg, bg_blur, bg_dim, doc,
doc_tilt, doc_closeup, photo, photo_bw, film, letterbox, vignette, title_style, accent, highlight,
title_fg, card_bg, card_fg, card_mute, charge_bar, charge_label, quote_font, font, font_bold`.

### 5.1 T-series — 14 layout templates (the shipped look menu)

| # | Folder | layout | caption (style / pos / size / highlight) | special |
|---|---|---|---|---|
| T01 | `T01-classic-strip` | strip | karaoke / on / 50 / #FFE600 | white `lines` frame, divider, cam_w 900 gap 8 |
| T02 | `T02-wood-gold` | strip | karaoke / **below** / 64 | gold `outer` #D4AF37 th 6, `cold_tag "COMING UP..."`, tag #FFC93C |
| T03 | `T03-flag-boxes` | strip | karaoke / below / 76 Impact | `box` frames th 6, cam_w 860 **gap 40**, `shadow: true`, highlight #FF2D2D |
| T04 | `T04-noir-breakdown` | strip | box / below / 50 | `vo_style bw`, `vo_tag "BREAKDOWN"`, red #E50914 lines |
| T05 | `T05-news-desk` | news | box / on / 44 | CASE FILE panel + ticker `COURT`, accent #E8B21E, name_tags |
| T06 | `T06-spotlight` | spotlight | karaoke / below / 58 | accent #FFFFFF, tags size 26, highlight #00E0FF |
| T07 | `T07-full-bleed` | fullbleed | **pop** / on / **120 Impact** | force_cover, outline_w 7, tags 34 |
| T08 | `T08-cinema` | cinema | karaoke / on / 46 Georgia | force_cover, `vo_style bw`, `cold_tag "COMING UP"` #C9A227, `upper:false`, max_words 6 |
| T09 | `T09-big-pip` | bigpip | karaoke / on / 58 | force_cover, tags, max_words 5 |
| T10 | `T10-zoom-gallery` | gallery | karaoke / on / 52 | accent #3A4A63, tags 24 |
| T11 | `T11-paper-cards` | strip | box / below / 50, text #111111 | `box` frames th **12**, cam_w 850 **gap 50**, shadow, yellow box #FFD84D |
| T12 | `T12-focus-commentary` | strip | karaoke / on / 54 | `vo_style focus`, `vo_focus_tile 1`, `vo_tag "COMMENTARY"` |
| T13 | `T13-versus` | versus | karaoke / on / 72 Impact | force_cover, left #1E6BFF / right #E52222 |
| T14 | `T14-minimal-black` | strip | karaoke / on / 52 | `frame.style none`, cam_w **948**, gap 12 |

### 5.2 B-series — 5 research/B-roll templates (all `broll: true`)

| # | Folder | layout | skin signature | notes |
|---|---|---|---|---|
| B01 | `B01-case-file` | strip | paper docs, `doc_tilt -2.5`, marker #FFE14D, `speaker_follow`, `vo_style bw` | **captions OFF** (`caption.off: true`), `cold_tag "CASE FILE"` |
| B02 | `B02-newsroom` | news | dark doc cards, `photo tv`, accent #D7263D, `ticker_tag "COURT WATCH"` | box captions 44 |
| B03 | `B03-evidence-board` | spotlight | typewriter docs, polaroids, Courier New, captions below 58 | tag #FFE97A |
| B04 | `B04-law-class` | lawpanel | white notes panel, `panel_head "THE LAW"`, blue #1565C0 | captions box 44 on yellow |
| B05 | `B05-documentary` | cinema | `film, letterbox, vignette, photo_bw`, `title_style chapter`, Georgia, doc `clipping` + `doc_closeup` | captions karaoke 44, `upper:false`, max_words 6 |

### 5.3 S-series — 15 student/clone templates (all gitignored, `based_on` visible in some)

`S01-muted-on-zoom` (strip, focus vo, cyan frame #00E5FF, tag COMMENTARY) ·
`S02-officer-overruled` (clone of B01 with red frame #FF3B30, captions off) ·
`S03-boyd-bench-daily` (T02 clone, tag "187TH COURT") ·
`S04-writ-of-eviction` (news, ticker "EVICTION COURT") ·
`S05-strawman-shattered` (strip lines #FF6B35, vo bw, tag BREAKDOWN) ·
`S06-14a-gavel-live` (spotlight, tag "14A DISTRICT") ·
`S07-252nd-bench-live` (cinema, Georgia, tag "252ND COURT") ·
`S08-sanctioned-counsel` (B05 clone, tag "LEGAL BRIEF") ·
`S09-suspended-on-zoom` (bigpip, tag "TRAFFIC COURT") ·
`S10-midwest-gavel-live` (fullbleed pop 120 Impact, tag "COUNTY BENCH") ·
`S11-bylaw-verdict` (B04 clone, "THE LAW") ·
`S12-alimony-exposed` (B03 clone) ·
`S13-plea-rejected` (versus, Impact 72, tag "PLEA GAMBLE") ·
`S14-bryant-gavel-live` (T03 clone, `id` field present) ·
`S15-fleischer-bench-live` (B02 clone, "COURT WATCH").
Note: some S files carry a stray `"id"` key (S11, S12, S14) — harmless because `common.load_template()`
overwrites `id` with the folder name.

### 5.4 How `new_template.py` creates an S-template (exact sequence)

1. `--from` (default `T01`) → `load_template()`; scan `templates/S*` for the largest number.
2. `tid = f"S{max+1:02d}-{slug}"` (slug = lowercase, non-alnum → `-`, max unlimited, fallback `my-style`).
3. `os.makedirs(templates/<tid>)`; copy `bg.jpg` and every `.png/.ttf/.otf` from the base folder.
4. `template.json` = base minus `dir/id`; sets `name`, `based_on`; applies `--set` dot-paths (JSON-typed).
5. `--bg` → fit to 1920×1080 JPEG quality 92, `t['bg'] = 'bg.jpg'`.
6. `--project` → `build.py <p> --template S0N`, `render.py … --still <at>` (default 60) →
   copies `preview_S0N.jpg` → `templates/<tid>/preview.jpg`.
7. Prints the exact `build.py` command to use it.

---

## 6. `desk/` — the daily-update system

### 6.1 Pipeline modules (all in `desk/pipeline/`, run as `python -m pipeline.<name>`)

| Module | Lines | Purpose / key logic |
|---|---|---|
| `__init__.py` | 1 | docstring only |
| `config.py` | 66 | `@dataclass Settings(timezone="UTC", max_new_per_channel=5, max_total_new=40, backfill_new_channels=0, transcript_languages=["en"], public_site=True)`; `Channel(name, handle, source_tier, rights_status, public, publish_transcript, judge="", court="", notes="", channel_id="", monitor=True, link_only=False)`; `load_config()` parses `channels.yml` (`settings:` + `channels:`), permissive defaults |
| `utils.py` | 131 | `USER_AGENT` (Chrome 126 + `CourtTranscriptSystem/1.0`), `now_utc()`, `atomic_write_json` (mkstemp + `os.replace`), `read_json`, `http_get` (4 retries, `2.5*(i+1)` s), `run_cmd` (timeout → code 124, missing binary → 127), `normalize_space`, `strip_html`, `parse_duration` (`H:MM:SS`/`M:SS`/int), `parse_views` (`1.2K|3,400|2M`), `parse_published` (5 formats), `slugify` |
| `resolve.py` | 57 | `resolve_channel_id(handle)` fetches the channel page and regexes `"externalId":"(UC[\w-]{22})"`, `"channelId":"…"`, `channel/(UC…)`; `fetch_rss(channel_id)` parses Atom (`yt:videoId`, `title`, `published`) + `media:group` description/thumbnail; returns `{id,title,published,description,thumbnail,url}` |
| `innertube.py` | 86 | The provider that survives datacenter IPs: `POST https://www.youtube.com/youtubei/v1/get_panel`, `clientVersion "2.20261029.11.00"`, `panelId "PAmodern_transcript_view"`, params = base64(`AA 09 0F 0A 0B` + videoId + `18 01`); walks JSON for `transcriptSegmentViewModel`, text = `simpleText` or joined `runs`; no end times → `end = next start` (last +4.0 s, min +1.0) |
| `transcripts.py` | 215 | `vtt_seconds`, `clean_caption_text` (strip tags/HTML/`{\…}`), `parse_vtt`, **`dedupe_rolling`** (collapse YouTube rolling repeats: equal / prefix / superset), then the fallback chain `innertube → supadata → yt-dlp → youtube-transcript-api`; `_from_supadata` (job poll 30×2 s, offsets in ms), `_from_ytdlp` (`--sub-langs "en.*,en,<langs>" --sub-format vtt`), `_from_api` (new + legacy API); returns `{status, source, language, segments, text, segment_count, error}` |
| `classify.py` | 118 | `JUDGE_RE = \bJudge\s+([A-Z][a-zA-Z'’.-]+( …)?)`, `JUDGE_STOP` = 34 verbs/nouns so "Judge DESTROYS" is not a name; `CASE_RE` for `State of X v. Name`; `topic_scores` (title repeated **4×**, body first **12,000** chars); top **6** topics; `extract_stage` (first match of 7), `extract_outcome` (7 patterns, captures e.g. "sentenced to …"), docket detection (`docket|personal meeting room|morning docket`); confidence `0.35 +0.2 topics +0.15 judge +0.15 body>500 +0.1 outcome`, cap `0.95`; `classifier: "rules-v1"` |
| `taxonomy.py` | 102 | **15 categories** with regex lists + `why` blurb: `cop_misconduct, sovereign_citizen, dui, domestic_violence, child_abuse, assault, weapons, drugs, theft_fraud, probation, bond, sentencing, family_custody, traffic, mental_health`; `STAGE_PATTERNS` (sentencing, plea, bond, trial, arraignment, appeal, hearing); `OUTCOME_PATTERNS` (sentenced, bond set, guilty, dismissed, acquitted, probation, jail) |
| `store.py` | 66 | JSON store rooted at `desk/`: `data/index.json`, `data/state.json`, `data/channels.json`, `data/transcripts/<id>.json`; `upsert_video` merges + sorts by `(published, id)` desc; `save_transcript` returns `data/transcripts/<id>.json` |
| `ingest.py` | 193 | CLI `--config --root --channel --max-new --backfill --dry-run`; per channel: cache/`resolve_channel_id` → `fetch_rss` → new entries → `yt-dlp --dump-single-json` metadata (timeout 150 s) → `build_record()` (33 fields, see §6.4) → `store.upsert_video` + `state.processed[id]=now`; rights gate: `no_recording_order` → `blocked_rights`, `commentary_internal_only`/`unknown` → `restricted`; logs `DONE added=N total=N` |
| `refresh.py` | 60 | `--limit 10` default; retries public+`publish_transcript` rows whose `transcript_status != ok`; on success re-classifies the 13 derived fields and saves |
| `build_site.py` | 110 | filters `public and publish_transcript and transcript_status=="ok"`, sorted newest first; copies transcripts into `site/data/transcripts/`; writes `index.json`, `stats.json` (videos/transcripts/channels/topics/latest_date/generated_at), `channels.json`, `digest.json` (**first 20**), `external_channels.json` (**link_only** channels), `feed.xml` (RSS, **first 50**, `why` as description) |

### 6.2 `channels.yml` (622 lines) — the rights registry

`settings:` block = `timezone UTC, max_new_per_channel 5, max_total_new 40, backfill_new_channels 3,
transcript_languages ["en"], public_site true`. **66 channel entries**, header comments define
`source_tier` (official_court / official_judge / licensed_media / commentary) and `rights_status`
(public_court_feed | licensed | live_only | no_recording_order | commentary_internal_only | unknown).

Measured distribution: `official_court 40, commentary 17, official_judge 5, licensed_media 4`;
`public_court_feed 43, commentary_internal_only 17, licensed 4, live_only 1, no_recording_order 1`;
`public: true` 44 / `false` 22; `link_only: true` 4 (COURT TV, Law&Crime Network, Courtroom View Network,
Law&Crime Trials — all `licensed`, `public: false`). The no-record entry is
`Jeff. Co. Criminal District Court (no record)` → `no_recording_order`, `public: false`, never transcribed.

Example entry shape:
```yaml
- name: Judge Stephanie Boyd
  handle: "@judgestephanieboyd4233"
  source_tier: official_judge
  rights_status: public_court_feed
  public: true
  publish_transcript: true
  judge: "Judge Stephanie Boyd"
  court: "187th District Court, Bexar County, Texas"
  notes: "Judge-run docket archive. Verify court recording/reuse policy before publishing clips."
```

### 6.3 `desk/data/*.json`

| File | Size | Contents (measured) |
|---|---|---|
| `data/index.json` | 2.67 MB | `{generated_at: "2026-12-10T18:24:49+00:00", videos: [1305], channels: [58]}` — the **private** index incl. restricted rows |
| `data/state.json` | 62.7 KB | `{processed: {<video id>: <iso ts>} (1306), last_run}` — dedupe ledger |
| `data/channels.json` | 9.3 KB | 58 resolved handles → `{id: UC…, name, resolved_at}` |
| `data/transcripts/<id>.json` | 691 files | `{id, title, language, source, fetched_at, segments:[{start,end,text}], text}` |
| `site/data/index.json` | 1.16 MB | **public** subset: 691 videos, each + `duration_fmt`, `published_date`, `transcript_url` |
| `site/data/transcripts/` | 691 files | exact copies of the public transcripts |
| `site/data/stats.json` | 599 B | `videos 691, transcripts 691, channels 35, topics{…15…}, latest_date "2026-12-10T00:00:00+00:00"` |
| `site/data/digest.json` | 33.5 KB | first 20 public videos |
| `site/data/feed.xml` | 15.7 KB | RSS 2.0, 50 items |
| `site/data/external_channels.json` | 1.0 KB | 4 link-only licensed channels with `note` |

### 6.4 One record (33 fields, from `ingest.build_record`)

`id, title, channel_id, channel_handle, channel_name, source_tier, rights_status, public,
publish_transcript, published, duration, views, url, thumbnail, description, transcript_status,
transcript_source, transcript_path, transcript_segments, format, topics[], primary_topic,
primary_topic_label, topic_labels[], judge, court, stage, outcome, case_name, why, confidence,
classifier, processed_at`.

### 6.5 Static site (`desk/site/`)

`index.html` (stats strip `s-videos / s-transcripts / s-channels / s-latest`, search box, sort
newest/oldest/views, topic chips, card grid, external-channels panel, rights note) · `video.html`
(id from query, meta grid Judge/Court/Published/Duration/Stage/Views, "Why it matters", outcome signal,
`[h:mm:ss]` transcript) · `digest.html` (newest 20 from `digest.json`) · `assets/app.js` (75 lines:
fetch index+stats, 12 topic chips, client filter/sort, cap 300 cards) · `assets/video.js` (38 lines) ·
`assets/style.css` (3.9 KB) · `assets/preview.png` (214 KB) · plus `scripts/run_local.sh`
(venv → pip → `ingest --max-new 5` → `build_site` → `http.server 8765 -d site`),
`requirements.txt` (`PyYAML>=6.0.2`, `yt-dlp>=2025.1.15`, `youtube-transcript-api>=1.0.0`, `pytest>=8.0.0`),
`pytest.ini` (`pythonpath=.`, `testpaths=tests`), `.env.example`
(`YOUTUBE_API_KEY`, `OPENAI_API_KEY`, `ENABLE_ASR=0`, `SUPADATA_API_KEY`), `.gitignore` (media + `.env`),
3 tests (`test_classify.py` sovereign+judge, `test_utils.py` duration/views/date, `test_vtt.py` parse+dedupe).

### 6.6 End-to-end data flow and what runs on a schedule

```
channels.yml (66 channels, rights flags)
   → resolve @handle → UC… (cached data/channels.json, 58)
   → YouTube RSS  https://www.youtube.com/feeds/videos.xml?channel_id=UC…
   → new video ids (not in data/index.json and not in data/state.json.processed)
   → yt-dlp --dump-single-json (title, duration, views, upload_date, thumbnail, description)
   → captions: InnerTube get_panel → Supadata → yt-dlp VTT → youtube-transcript-api
   → data/transcripts/<id>.json {segments, text}
   → classify_video (rules-v1): topics[6], judge, court, stage, outcome, case_name, why, confidence
   → data/index.json (all) + data/state.json (processed)   [atomic writes]
   → build_site: public ∧ publish_transcript ∧ ok → site/data/{index,stats,channels,digest}.json
                 + site/data/transcripts/ + feed.xml + external_channels.json
   → static site (GitHub Pages / any static host)
   → tools/find_case.py reads BOTH library/index.csv and desk/data/index.json (tier NEW)
```

Schedule as documented (not as files): `desk/README.md` — GitHub Actions **every 6 hours + manual**,
then `pipeline.refresh --limit 50` to retry caption gaps, commit + Pages deploy;
`UPDATES.md` — the teacher's system pulls new videos **every 6 h**, student tools re-check the licence
~every **12 h** and download only changed files. **`.github/workflows/update.yml` is not in files**
(UPDATES.md states the GitHub auto-update was removed).

---

## 7. `niche/` — the research layer

### 7.1 `niche/PLAYBOOK.md` (220 lines) — "analysis date 2026-11-02"

- One-line formula: original hearing → transcript → ChatGPT hook + 5 commentary paragraphs with
  timeline → Clipchamp "Brian Multilingual (UK)" voice → CapCut 2-camera layout → auto captions
  (white + yellow current word) → 1080p. "No music, no SFX, no memes, no zoom effects."
- Original source channels table with avg views / avg length / best-for: `@courtwatchers 78K/54 min`,
  `@GavelGazers 70K/19 min`, `@peopleincourt 49K/29 min`, `@CourtCamTV911 44K/15 min`,
  `@OSGCourtWatch 30K/20 min`, `@CreedenceandMikey 7K/16 min`, `@LoneWolfUsul 4K/40 min`.
- Topic counts across 13 channels / 780 titles: **Sovereign citizen 180** ≫ cop/police 53 > sentence 29 >
  bond 22 > probation 20 > contempt 15 > squatter 14 > custody/eviction/DUI.
- Repeat judges: **J. Cedric Simpson (54-A Lansing), McNally, West, Boyd, Stevens**.
- Case-selection rule: one clear conflict + one clear payoff; source **15–30 min** (style video: 27:21
  source → 29:52 final).
- Competitor table (Audit the Court 373K/32 min, Verdictly 141K/12 min, CourtroomAlice 44K/16 min,
  Judge_Reacts 13K/25 min, GavelCases 7K/42 min, CourtLines 3.5K/23 min).
- Structure: `0:00–0:15/0:35` cold open (+"COMING UP…") → `~0:17–0:55` narrator hook (4–5 lines,
  20–30 s, ends "Let's get into it.") → raw hearing → commentary interjection every **~3–6 min**
  (15–40 s) → ruling + recap. Hook/interjection examples quoted word-for-word from Verdictly/CourtroomAlice.
- Layout rule: 16:9, two camera feeds side by side, themed background, small captions strip below,
  commentary = one camera full screen, own watermark.
- CapCut recipe with numbers: duplicate ×3 tracks, crop 4:3 judge (scale ~67%) left, courtroom right,
  defendant Zoom tile PiP scale ~34%, mute duplicate audio, "Create compound clip"; commentary voice
  inserted at the timeline point, underlying court piece split + **speed 0.5×** + muted; background
  image 1920×1080, white top/bottom line PNGs, vertical divider PNG (rotate 90°, scale ~38%);
  auto captions UPPERCASE, System font size ~7–10, white + yellow active word, shadow 79% opacity /
  blur ~28% / stroke ~13, 2–4 words per line; export 1080P H.264 mp4 30 fps.
- Clipchamp voice: UK English, Brian Multilingual, one paragraph per file, export audio-only .m4a
  `voice1..voice5` (lengths in the reference video: 33/33/33/37/43 s + hook ~25 s).
- Final checklist (7 boxes) and notes: competitors average 12–30 min; no B-roll in this style.

### 7.2 `niche/BROLL-STYLE-BREAKDOWN.md` (82 lines)

Frame-by-frame of "This is What Happens When You Hire the RIGHT Attorney for the Job!" — Audit the Court,
**16:54, 1.68M views, 3 Feb 2026**, original hearing 10:38, **254 frames every 4 s** analysed.

- Numbers: original 10:38 → edit 16:54; **~9:30 of 10:38 (≈90%)** of court footage kept in the same order;
  **4 narration blocks ≈ 7.3 min ≈ 43%** of the video; **~57% court / 43% narration**; ~20 document shots;
  ~25 speaker-follow cuts (every 5–20 s); 4 B&W freezes; ~10 stock shots 4–8 s; **no captions**;
  light orchestral bed only under narration.
- Structure timeline table (0:00 logo + disclaimer, 0:05–1:57 setup narration, 1:57–4:46 court,
  4:46–6:39 DIMS narration, 6:39–10:05 court, 10:05–11:20 lawsuit narration, 11:20–14:02 court ruling,
  14:02–16:24 aftermath, 16:24–16:54 outro).
- 10 techniques (real documents with marker highlight sweeps, speaker-follow from the Zoom green border,
  B&W freeze, stock B-roll, location footage, definition card, framed hearing still instead of a mugshot,
  branding, no captions/no SFX).
- Section 4 maps all of it onto a future **T15** template + pipeline (`research.py` sources incl.
  CourtListener/Justia/Cornell LII, beat types, document renderer, Pexels B-roll, speaker-follow,
  `vo_style: bw`, music bed, 4–5 long legal-explainer blocks). **T15 does not exist in files.**

### 7.3 `niche/competitors/` — REPORT.md + 10 data files

`REPORT.md` (255 lines) headline numbers: **3,017 long-form videos · 2,998 transcripts · 14 channels ·
17.3M transcript words**. Six findings, all quantified:

1. **Cop / civil-rights conflict is the winning genre**: 43 of the top 100 videos vs only 148 of 3,017
   titles (4.9%); cop/police titles = **11.8× median views, 14.7× views/day**.
2. Judge-brand channels are volume machines on a few livestream courts: **Boyd 544 titles, Raquel West 457,
   Stevens 100, Fleischer 81, Simpson 70, Oakley 68**.
3. Generic sentencing overused: 28.9% of titles, **0.75×** baseline, only 9% of the top 100.
4. Sovereign citizen = volume, not lift: 16.4% of titles, **0.91×** median.
5. Titles are specific, front-loaded: **all-caps 70/100, exclamation 51/100, named authority/cop 42/100**.
6. Thumbnails are quote cards + faces: **56/60** had overlay text; grammar = 3–6 word white/yellow caps
   quote + red arrow + two-panel split + close-up reaction.

Also: channel-archetype table (Audit the Court 90 videos / median 393K / max 3.3M … Juris Dictum 159 /
71 / 17K), theme frequency + lift table (cop 11.42×, sentencing 0.75×, sovereign 0.91×, traffic 2.08×,
weapons 1.15×, domestic 1.08×, child 1.03× …), judge table, **top 15 videos by views** (max 3.3M,
lengths 4:26–46:43), **fastest-rising by views/day** (176,000/day top), what the top 100 share,
title-feature lift table (Cop/police 11.78× / 14.69×, exclamation 1.34×, 2+ caps 1.28×, prison/years 0.76×,
number 0.71×), 5 winning title patterns, thumbnail OCR word frequencies (this 15, the 10, you 9, what 9…),
library match stats (**10,673 scored, trial 7,738, appellate 2,935, A 8, B 73, C 590, A+B 81 = 0.8%,
C-or-better 671 = 6.3%**, cop 195, sovereign 170, sentence 1750, case marker 888, competitor-brand judge 15),
richest original channels table (Hernando 1,888 transcripts / 59 A+B), judge-gap table (Boyd 544 competitor
titles vs 0 original mentions), 10 concrete case dossiers with quotes + timestamps, how to turn one hearing
into a video (6 steps), what to do next (6 items), appendix file list.

| File | Rows | Columns (header verbatim) |
|---|---|---|
| `competitor_videos.csv` (1.29 MB) | 3,017 | `channel,handle,title,video_id,url,duration,views,views_per_day,published,transcript_status,words,title_themes,judges_title,primary_judge,case_markers,thumbnail,transcript_txt` |
| `top_original_opportunities.csv` (188 KB) | 300 | `score,tier,channel,channel_handle,court_type,video_id,video_title,url,duration,published,words,primary_judge,judges,themes,title_themes,case_marker,sentence_years,sentence_label,bond_amount,outburst,cop,guilty,victim_family,judge_star,reasons,analog_channel,analog_title,analog_views,analog_url,suggested_title,hook_snippet` |
| `case_dossiers.csv` / `top_case_dossiers.csv` (identical, 40 KB each) | 80 | `case_score,tier,source_channel,source_judge,source_video,source_url,timestamp,case_name,defendant,charge_themes,sentence_years,bond,reasons,quote,mode,competitor_analog,competitor_views,competitor_channel` |
| `theme_gaps.csv` | 24 | `theme,competitor_videos,competitor_share_pct,competitor_median_views,competitor_lift,original_videos,original_share_pct,opportunity_score` |
| `judge_overlap.csv` | 50 | `judge,competitor_videos,competitor_median_views,original_transcript_mentions,status` |
| `channel_opportunities.csv` | 34 | `channel,transcripts,trial_level,high_potential_A,medium_potential_B,avg_score,top_candidate` |
| `opportunity_summary.json` | — | `{original_transcripts 10673, trial_level 7738, appellate 2935, tier_A 8, tier_B 73, tier_C 590, with_cop 195, with_sentence 1750, with_sovereign 170, with_case_marker 888, with_competitor_judge 15, top_original_judges[[name,count]…20]}` (top: Hitzemann 1028, Sean Perkins 986, Shannon Holmes 429 …) |
| `thumb_contact_sheet.jpg` (587 KB) | — | top-20 thumbnail visual reference |

Missing but referenced in REPORT.md's appendix (**not in files**): `catalog.csv`, `data/channels.csv`,
`data/themes.csv`, `data/title_features.csv`, `data/judges.csv`, `data/top_absolute.csv`,
`data/top_videos.csv`, `thumb_ocr.tsv`.

### 7.4 `niche/judge-sources/`

- `JUDGE_LIVE_SOURCES.md` (94 lines) — the key discovery: judges are not "on Zoom" publicly; the court
  broadcasts the Zoom room to YouTube Live ("<Name>'s Personal Meeting Room"), and **past live streams are
  under `/streams`, not `/videos`** ("that is why some channels look like they have only 5 videos when they
  actually have 1,800"). Verified table with archive sizes (Boyd **1,814 streams / 1,252 unique titles**,
  Oakley **492**, 252nd/West **10–11**, Simpson **5**, McNally **2**, Hernando **1,902 / 1,901 long-form**,
  Middleton **74**, 36th network **~4,000+**, Stevens **DO NOT RECORD**, Fleischer = county CourtStream, no
  YouTube backlog, Tiffany unresolved). Add order (Boyd → Oakley → 252nd live-only → skip the rest),
  do-not-add list of commentary/clip channels (`@JudgeFleischerTV` 631k, `@Vikkyscourtwatch` 16.5k,
  `@FleischerFiles` 18.5k …), a 7-step "find any judge's source" procedure, and the Tiffany problem
  (5 candidate judges, none in the competitor set).
- `judge-live-sources.csv` — 11 rows × 7 columns
  `judge,court,channel,url,videos,status,recommend`.
- `AUTOMATED_TRANSCRIPT_SYSTEM.md` (288 lines) — architecture/build plan: 9-stage pipeline diagram;
  three source classes with rights statuses (`public_court_feed, licensed, live_only_no_archive,
  no_recording_order, commentary_internal_only, unknown_do_not_publish`); legal gate ("monitor everything;
  publish only what is explicitly cleared"); registry fields; upload detection (RSS poll every **10–15 min**,
  WebSub, Data API 10,000 units/day, never `search.list`; `/streams` too); transcript acquisition
  (captions first, else `faster-whisper large-v3` + custom vocabulary + delete audio; never LLM-rewrite);
  JSON extraction schema (17 fields) with controlled taxonomy + `taxonomy_version`; storage schema
  (channels, videos, transcripts, transcript_segments, cases, video_topics, judges, courts, subscriptions,
  digest_runs) + Postgres/pgvector/S3/Meilisearch/Redis; student views + 6–7 am digest; recommended stack;
  6-week MVP plan; cost model (cost ∝ hours of audio); "what to do this week" 8 steps; 5 questions for the owner.

---

## 8. `library/` — the shipped corpus

### 8.1 `index.csv` — 10,981 rows × **24 columns**

(The brief says 23; the header has 24 fields — 23 excluding the last pointer `shard`, or 22 content fields
plus ids. Listed in file order:)

| # | Column | Example / meaning |
|---|---|---|
| 1 | `video_id` | `cv2XARHDyks` |
| 2 | `channel` | `36th District Court` |
| 3 | `channel_handle` | `36thdistrictcourt66` (no `@`) |
| 4 | `title` | `WC CR533 - Chief Judge William C. McConico's Personal Meeting Room` |
| 5 | `url` | `https://www.youtube.com/watch?v=cv2XARHDyks` |
| 6 | `duration` | `3:13:52` / `40:12` |
| 7 | `published` | `Streamed 5 yr ago` (raw YouTube label) |
| 8 | `views` | `4.9k` |
| 9 | `words` | `21658` transcript word count |
| 10 | `has_transcript` | `yes` / `no` |
| 11 | `score` | `4` opportunity score (0–10) |
| 12 | `tier` | `A` best → `D` (measured: A 8, B 73, C 590, D 10,002, blank 308) |
| 13 | `court_type` | `Trial-level` (7,738) / `Appellate` (2,935) / blank (308) |
| 14 | `judges` | `William McConico` (`|`-separated) |
| 15 | `themes` | `Weapons|Probation / parole|Cop misconduct / civil rights|Sentencing|Plea` |
| 16 | `sentence_years` | `18` (0 when unknown) |
| 17 | `bond_amount` | `200` (0 when unknown) |
| 18 | `cop` | `1`/`0` cop-misconduct flag |
| 19 | `outburst` | `1`/`0` contempt flag |
| 20 | `reasons` | `sentence 18y|case id|violent/child/domestic` |
| 21 | `suggested_title` | `Defendant SENTENCES — 18 YEARS!` |
| 22 | `competitor_analog` | `Man Led 127 MPH INSANE Police Chase With Gun And Juvenile In Car …` |
| 23 | `analog_views` | `1700` |
| 24 | `shard` | `36thdistrictcourt66.jsonl.gz` (or `desk:data/transcripts/<id>.json` for NEW rows) |

Topic distribution (24 labels, whole library): Sentencing 5,821 · Cop misconduct/civil rights 4,523 ·
Traffic/license 4,076 · Plea 3,589 · Bond/bail 3,251 · Probation/parole 3,188 · Assault/violence 2,562 ·
Child abuse/children 1,916 · Domestic/relationship 1,863 · Drugs 1,858 · Theft/fraud 1,472 · Weapons 1,037 ·
Family/custody 786 · DUI 742 · Eviction/housing 562 · Murder/homicide 532 · Mental health 466 ·
Arson/fire 382 · Sexual offense 327 · Outburst/contempt 243 · Animal cruelty 235 · Sovereign citizen 170 ·
Pro se 124 · Kidnapping 44.

`transcripts/<channel>.jsonl.gz` — one JSON per line
`{"id": "<video id>", "t": [[seconds, "caption text"], …]}`; 35 shards, generated 3 Nov 2026 per
`library/README.md`; `find_case.py` streams the shard and matches the line prefix.

### 8.2 `coverage-report.csv` — 36 rows × 9 columns

`Channel,Handle,Channel URL,Long-form recordings,Transcripts available,No caption on YouTube,Pending,Words,
Channel total label` — per-channel audit. Totals: **10,981 long-form / 10,673 transcripts / 308 no caption
/ 0 pending / 78,925,682 words**. Biggest rows: CTRM 434 1,069 (1,064 transcripts, 16.79 M words),
36th District Court 885 (843), CTRM 133 449, CTRM 234 365. Zero-row channels exist (CTRM 339).

### 8.3 `missing-transcripts.csv` — 308 rows × 9 columns

`Channel,Video title,Video ID,Video URL,Duration,Published,Status,Reason,Checked` — every row
`Status = "Not available on YouTube"`; `Reason` **304× "No transcript segments returned"**, 4× "Transcript";
`Checked = 02 Nov 2026`. This is the honest "what we do not have" file.

### 8.4 `library/.files.json` — manifest of what the client already has

`{ "<repo-relative path>": "<sha256>" }` for **40 entries**: `library/index.csv`,
`library/coverage-report.csv`, `library/missing-transcripts.csv`, **35 `library/transcripts/*.jsonl.gz`**,
and `desk-data.tar.gz` (the packed `desk/data/` payload, downloaded with `"unpack": true`, extracted to the
repo root then deleted). Purpose: `license.sync_library()` only downloads files whose sha256 differs →
"nayi files khud download kar lete hain (sirf jo badli hain)". It also lets `find_case.py` trigger the
first download when `library/index.csv` is absent.

### 8.5 `library/used.json`

Per-student ledger of videos already turned into a video; **currently `["3MCzVMiTglE"]`**; gitignored;
written by `find_case.py use <id>`; `suggest`/`search` skip those ids unless `--all`.

### 8.6 `library/README.md` (14 lines)

Restates: files are downloaded after activation, links + transcripts only (no video);
`index.csv` field list; transcript line format; coverage/missing files; `used.json`; source = public YouTube
auto-captions collected **3 Nov 2026**; newer uploads come from `../desk/data/`.

---

## 9. `thumbnail-gpt/` — the Node/ChatGPT thumbnail app

**Purpose:** drive the user's own logged-in ChatGPT (chatgpt.com) through a dedicated Playwright Chrome and
return a 16:9 thumbnail file. Trigger name `@thumbnail-gpt`; it is deliberately separate from the older
"Flow" tool (`@thumbnail`, CDP **9333**), this one uses CDP **9334**.

| File | Lines | Role |
|---|---|---|
| `package.json` | 12 | `thumbnail-tool-chatgpt`, `playwright ^1.62.1`, script `open` |
| `config.example.json` | 3 | `{"port": 9334}`; real `config.json` is gitignored (**not in files**) |
| `open.js` | 48 | Browser **holder**: `launchPersistentContext(browser/chatgpt, {headless:false, channel:'chrome', viewport:null, acceptDownloads:true, args:[… '--remote-debugging-port=<port>']})`, deletes `SingletonLock/Cookie/Socket/lockfile`, opens `chatgpt.com`, writes `.cgpt.port`, prints "login in THIS window (not your own Chrome)" |
| `gen_one.js` | 116 | **One clean-chat image**: `connectOverCDP` → `goto chatgpt.com/?model=auto` → dismiss popups → wait ≤40 s for a *visible* composer (`#prompt-textarea`, contenteditable, textarea) → attach refs by ranking hidden `input[type=file]` (prefer `multiple` + `accept=image/*`, skip camera input) and verify attachment thumbnails grew → type prompt → send loop (button `[data-testid=send-button]` / `#composer-submit-button` / Enter) until the composer empties → poll **130 × 3 s** for a new assistant `<img>` with `naturalWidth ≥ 600` and `estuary|oaiusercontent` src → `fetch` → blob → base64 → write file. stdout is machine-readable: `SAVED <path>` / `NOIMG <reply>` / `ERR <msg>` |
| `thumb.js` | 360 | **Main driver**: flags `--ref` (repeatable), `--change`, `--out`, `--prompt-file`, `--prefix`, `--keep-ratio`, `--new-chat`, `--grab`; appends "— 16:9 wide landscape YouTube thumbnail composition." to every prompt; `enableCreateImage()` (main-area "Create an image or sticker" chip → composer "Create image" state, fallback via `+` menu; **never** sidebar recents); `addPhotos()` via `+` → "Add photos & files" `filechooser` (UI path is primary because ChatGPT has 4 hidden file inputs and the wrong one silently fails), fallback direct `setInputFiles`; `clickSend`; progress polling using both the **API** path (`/api/auth/session` accessToken → `/backend-api/conversation/<id>` → `image_asset_pointer` → `/backend-api/files/<id>/download`) and DOM scan across all chatgpt tabs; writes `out/thumb_<ts>.<ext>`, copies to `--out`, prints `SAVED`; exit codes `1` generic, `2` no image/timeout, `3` refs not attached, `4` create-image mode off, `5` ChatGPT limit hit (regex on "You've reached … image generations … upgrade to Plus") |
| `README.md` | 3,763 B | Student setup: `npm install` → `node open.js` → user logs in → `done`; usage `@thumbnail-gpt <idea>`; refs; download to `out/`; privacy list (`browser/`, `config.json`, `.cgpt.port`, `out/`, `refs/`) |
| `CLAUDE.md` | 3,757 B | Technical spec: HARD rules (create-image mode ON via `+`, 16:9 in every prompt, refs via `+`, self-judge and correct, one profile), wiring (selectors, `connectOverCDP`, result imgs on `oaiusercontent`/`blob:` ≥512 px, correction in the same chat) |
| `out/.gitkeep`, `refs/.gitkeep` | 0 | keep empty dirs |
| `node_modules/` | — | playwright + playwright-core present (installed) |

Flow end to end: `open.js` (holder, persistent profile, login once) → `thumb.js` (mode → refs → prompt →
send → poll API/DOM → save `out/` + `--out`) → `thumbnail.py make` crops to 1920×1080 and renames
`thumbs/thumb_N.jpg` → the agent **looks at it** → `thumb.js --change` for corrections.

---

## 10. CHECKLIST — 40 knobs to replicate

Legend: **M** = must-have for a chase studio, **O** = optional / later.
"court-studio" column = the file that implements the knob today.

**Read this table against `chase-studio/CLAUDE.md` — the chase spec deliberately overrides five ustad
defaults.** Copy the *mechanism*, not the default value:

| Ustad default | Chase rule (`chase-studio/CLAUDE.md` + HARD rules) |
|---|---|
| Karaoke/box captions ON in every template | **No captions at all.** Keep the ASS layer for source credits / lower-thirds (`Source: [agency] · Case [#]`) |
| Optional music bed (`T['music']`) | **No music**; only CC0 real sounds (e.g. a whoosh) |
| Length curve `target_len()` (up to 75 min) | **18–25 min hard**, narration ~80 wpm, **50–60% of runtime** narration → word budget ≈ **1,760 for 22 min** |
| Whisper `small.en` locally, any encoder | **NVENC only**, loudness **-14 LUFS / TP -1.5** (same as `render.py`) |
| Thumbnail = AI-restyled real faces | Real frame + light retouch + **1–2 words + 1 red arrow**, never a fake scene |

| # | Area | What exists in court-studio (file path) | Why it matters for a chase niche | M/O |
|---|---|---|---|---|
| 1 | Agent contract | `CLAUDE.md` (65 L): agent runs everything, gives 5–8 options + a recommendation, only official feeds, never bypass licence | Same operating model: chase sources are long, the agent must search → pick → clip, not the user | M |
| 2 | Environment contract | `README.md`, `studio/docs/SETUP.md`: python3, ffmpeg **with libass**, yt-dlp, faster-whisper, edge-tts ≥7.3, Arial Black + Impact | Identical toolchain; `ass` filter is what burns captions | M |
| 3 | Update policy | `UPDATES.md` (3 modes: none / teacher autopilot 6 h / own `update.py`) | 250+ chase channels means the library must refresh without re-shipping 20k rows | M |
| 4 | Acceptance test | `TEST-ON-NEW-PC.md` (11 steps, PASS numbers, "look at every image") | Only guard that catches a silently broken crop/caption/render on the new repo | M |
| 5 | Source finder CLI | `tools/find_case.py` verbs `topics/judges/search/suggest/hot/show/use` | `find_clip.py` must expose the same 7 verbs (`search/theme/suggest/use/hot/show`) over 15–20k rows | M |
| 6 | Niche lift table | `find_case.py` `LIFT` (10 themed multipliers 3.0 → 0.8) | Chase needs its own lift table from 28,867 competitor videos (cop-chase vs wrong-way vs PIT vs foot chase) | M |
| 7 | Salience lexicon | `find_case.py` `HEAT` (36 terms, weight 1–4) driving `hot_windows()` 600 s/60 s | Chase equivalent: `pit`, `spike strip`, `wrong way`, `stolen`, `rammed`, `bailout`, `foot pursuit`, `taser`, `crash` — same math finds the 90 s that matters | M |
| 8 | Phrase search + jump links | `find_case.py search --text "i do not consent"` → `&t=<sec>s` | Finds the quote that makes the title ("I'm not resisting") and links straight to it | M |
| 9 | Anti-repeat ledger | `library/used.json` + `use` command + `--all` override | Prevents the same chase being scripted twice across 200 videos | M |
| 10 | Library index schema | `library/index.csv` — 24 columns incl `score`, `tier A–D`, `themes`, `sentence_years`, `competitor_analog`, `analog_views` | Chase rows need **extra** columns (state, agency, cam type dashcam/bodycam, terrain, day/night, chase length, outcome) on the same skeleton | M |
| 11 | Sharded transcript store | `library/transcripts/*.jsonl.gz` (35 shards, 40 MB shard cap, `{"id","t":[[sec,text]]}`) | 15–20k transcripts at ~1–3 MB each need sharding to stay cloneable | M |
| 12 | Coverage honesty | `library/coverage-report.csv` (36 rows, 78.9 M words), `missing-transcripts.csv` (308 rows) | Before promising volume, show exactly which channels/cams have no captions or no audio at all | M |
| 13 | Manifest + partial sync | `library/.files.json` + `license.sync_library()` (sha256 diff, `.part`, tar unpack) | Ship a 20k-row library once, then only deltas — independent of whether you license it | O |
| 14 | Licence gate | `tools/license.py` (device hash, 12 h recheck, 30 d grace, 4×/8× retries, HTTP 5xx = offline) | Only if the chase studio is sold per-PC like the ustad's; otherwise skip and keep the manifest | O |
| 15 | One-command updater | `tools/update.py` → `pipeline.ingest --max-new N` → `refresh --limit 30` → `build_site` | Same one button for chase ingestion (no args = sane caps) | M |
| 16 | Library packer | `tools/pack_library.py` (catalog + opportunities CSV → `index.csv` + 40 MB shards) | Turns the Phase-P9 chase CSV into the shippable library in one run | M |
| 17 | Download only the window | `studio/tools/fetch.py --section A B` (`--download-sections *A-B`, keyframes at cuts) | Chase sources are 1–3 h streams; you need 6–15 min around the pursuit, not 3 GB | M |
| 18 | Local ASR + word timing | `fetch.py` faster-whisper `small.en` (`--model base.en` for speed) → `tx_full.json` with word times | Captions and beat sync depend on word timestamps; police radio audio may need `medium.en` | M |
| 19 | Incident splitter | `studio/tools/cases.py` (`CALL` regex, 35-word `HEAT`, `--min-gap 45`, `--pick/--range/--all`) | Splits a multi-incident dashcam/compilation upload into individual pursuits with a heat ranking | M |
| 20 | Camera-tile detection + visual check | `studio/tools/layout.py` (XY-cut + seam split + `layout_check.jpg` + hand-editable `layout.json`) | Dashcam/bodycam compilations are 1–4 independent panels; a wrong crop ruins the whole video | M |
| 21 | Active-tile detection | `layout.py` `green_score()` / `speakers[]` (Zoom green border, ≥0.35, flicker <3 s) | Keep the *contract* (`speakers: [[start,end,tile]]`), swap the detector (chase: audio energy or motion, not Zoom) | O |
| 22 | Layout family engine | `studio/tools/layouts.py` `plan()` + 9 families with hard-coded rects | 12–14 chase templates reuse 5–6 families (split dashcam/bodycam, PIP map, full-bleed, vs, news desk) | M |
| 23 | Template folder contract | `studio/templates/*/` = `template.json` + `bg.jpg` + `preview.jpg` + `sample.mp4`; 2 contact sheets | 34 templates exist because each is a *browsable* folder; the agent shows the contact sheet and the student picks by eye | M |
| 24 | Student template maker | `studio/tools/new_template.py` (`--from`, `--set dot.path=value`, `--bg`, `--project` → `preview.jpg`, `based_on`) | Lets the student say "red frame, captions below" without touching the shipped templates | M |
| 25 | Script contract | `studio/docs/SCRIPT-GUIDE.md` + `script.json` (`cold_open/highlights/hearing/skip/keep/auto_trim/vo[].at/broll/info/labels`) | The single JSON that drives build/render/voice; hook 60–80 words, blocks 70–110 words, outro 70–100 | M |
| 26 | Length policy | `studio/tools/common.py target_len()` (≤20 min→100%, 60→40, 120→62 min) | The ustad curve must be **replaced**: chase is fixed **18–25 min** with narration ≈80 wpm and **50–60% runtime** (≈1,760 words for 22 min), so the gate has to check *minutes + word share*, not source-derived minutes | M |
| 27 | Length gate | `build.py --dry` prints target and `!! TOO SHORT` / `!! LONGER than target` (>0.9× / >1.25×) | Same guard, new bounds: fail under 18 min, fail over 25 min, and fail if narration share leaves the 50–60% band | M |
| 28 | Narration over slow-mo | `build.py narration()`: preceding footage at **0.5×** + court audio muted during every VO, `vo_style bw/focus` | With 50–60% narration, this device carries most of the runtime; chase needs it under every VO so the pursuit keeps moving while the narrator talks | M |
| 29 | Caption engine | `render.py` ASS writer + template `caption{}` (karaoke/box/pop, `max_words` 4, `zones` per layout moment, `outline_w`, `shadow`) | Chase ships **no captions** — but reuse the same ASS path for the mandatory per-clip source credit, lower-thirds and blur call-outs; build a `captions: off` switch instead of deleting the engine | M |
| 30 | Loudness normalisation | `render.py` `amix … loudnorm=I=-14:TP=-1.5:LRA=11`, AAC 192k | Sirens + radio + narration will clip without it | M |
| 31 | Cheap preview outputs | `render.py --still <sec>` → `preview_T05.jpg`, `--sample <sec>` → `sample_T05.mp4` | The agent must *see* a frame before paying for a 15-min render | M |
| 32 | Voice abstraction + caching | `studio/tools/voice.py` (edge free `en-US-BrianMultilingualNeural` default, ai33, elevenlabs, per-block cache by `provider|voice|text`, `vo_tx.json`) | Keep the abstraction and the cache, change the lock: chase voice is **James via ai33 at speed 1.2** (owner-locked), so `VOICE_PROVIDER=ai33` + a fixed voice id becomes the default and `edge` the fallback | M |
| 33 | Card/beat renderer | `studio/tools/beats.py` (13 beat types, skins, marker highlight sweep, still-only rule) | Chase explainers need "law/charge/timeline" cards when talking about policy or charges | O |
| 34 | Research + source log | `studio/tools/research.py` (serper web/news, wiki, images, Pexels b-roll, news clips via yt-dlp, `sources.json` → `SOURCES.md`) | Required only for the "was this chase legal" explainer format; also feeds the description credits | O |
| 35 | Auto B-roll mixer | `studio/tools/autobroll.py` (`broll_q`, `news_q`, ~1 beat/5 s, moving-first pattern, `broll_sheet.jpg`) | Chase footage is already moving, so mostly unnecessary — but the *pattern* is useful for map/press/victim-interview beats | O |
| 36 | Thumbnail frame picker | `studio/tools/thumbnail.py frames` (face area + sharpness score, `--at` exact seconds, `sheet.jpg`) | Needs chase-tuned scoring (vehicle visibility, motion blur, lights) but the pipeline is identical | M |
| 37 | Deterministic thumbnail compositor | `studio/tools/pro_thumb.py` (2/3-panel, gradients, auto-shrink headline, 7-point red arrow, 1920×1080) | Works with **no AI account**; guarantees legible text and a straight arrow on every thumbnail | M |
| 38 | ChatGPT thumbnail app | `thumbnail-gpt/open.js` + `gen_one.js` + `thumb.js` (CDP 9334, create-image mode, refs via `+`, API asset download, corrections) | Optional: only if the student has a ChatGPT image account; requires both photos attached or it refuses to send | O |
| 39 | Title/SEO formulas | `studio/docs/TITLES-SEO.md` (7 formulas, power words, 55–75 chars, description+chapters, 15–20 tags, pinned question) + per-video `upload.md` in `studio/projects/_example-graves-highlights/upload.md` | Chase titles need the same 2-part `[trigger] — [consequence]!` shape plus a chaptered description | M |
| 40 | Daily pipeline + static site | `desk/` (channels.yml rights flags, RSS, InnerTube captions, `rules-v1` classifier, `build_site`) | Optional if you curate chase sources by hand, but the RSS→captions→classify→site loop is exactly how to keep 250+ channels fresh | O |

---

## 11. Gaps, contradictions and "not in files" (fix these in the clone, don't copy them)

1. `.github/workflows/update.yml` — referenced by `desk/README.md`, **absent** (auto-update removed per
   `UPDATES.md`). A chase studio that wants scheduled ingest must add it back.
2. `studio/assets/music/` — `build.py` builds `MUSIC` from `<templates>/../assets/music/<file>`; the folder
   is **absent** and no shipped template defines `music`. The "music bed" capability is effectively dead code.
3. `thumbnail-gpt/config.json` — only `config.example.json` exists; default port 9334 is used.
4. `T15` (B-roll / legal-explainer engine) — described in `niche/BROLL-STYLE-BREAKDOWN.md` §4 but
   **never built** (the work became B01–B05 + `beats.py`).
5. `studio/docs/TEMPLATES.md` families table lists **8** families; `layouts.py` has **9** (`lawpanel`
   undocumented), and `template.json` fields used in practice (`broll`, `speaker_follow`, `skin`,
   `panel_head`, `ticker_tag`, `left_color/right_color`) are only partly documented.
6. `studio/START-HERE.md` still says "template (T1-T6)" and `studio/CLAUDE.md` line 5 says "6 ready
   templates" — both stale (34 exist). Treat `CLAUDE.md`'s tables as authoritative.
7. `desk/README.md` claims "36 channels" behaviour and `library/README.md` "10,981"; the private
   `desk/data/index.json` only holds **1,305** new videos from **58** resolved channels — the desk is a
   delta feed, not a full mirror. Keep that separation in the clone.
8. `niche/competitors/REPORT.md` appendix lists `catalog.csv`, `data/*.csv`, `thumb_ocr.tsv` — **not in files**;
   only the 9 CSVs/JSON/sheet in §7.3 exist.
9. `pro_thumb.py` hard-codes Windows font paths (`C:\Windows\Fonts\{ariblk,impact,seguibl}.ttf`) and
   `common.py` hard-codes `D:\Tools\ffmpeg-nvenc\bin` — non-portable; make both configurable in the clone.
10. `library/index.csv` has **24** columns, not 23 (see §8.1); `published` is a raw YouTube label
    (`Streamed 5 yr ago`) in the library but ISO in `desk/data` — normalise this in the chase index.
11. Licence handling assumes a Cloudflare Worker (`court-studio-license.naveedpcworld.workers.dev`);
    the `'REPLACE' in SERVER` short-circuit is the only "no licence" mode. For Phase 7 in chase-studio,
    port `bodycam-studio`'s proven client instead of rewriting it.
12. `desk/pipeline` has **no ASR** (`desk/README.md` "What is not automated") — caption-less videos stay
    `no_captions` (308 in the snapshot). Chase bodycam/dashcam audio is often music-only or silent, so plan
    for a large `no_transcript` share and score those rows on metadata only.
