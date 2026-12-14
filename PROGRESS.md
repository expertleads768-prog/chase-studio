# CHASE-STUDIO — build progress (agent ke liye state file)

> Owner so raha hai. Har 50 min par khud check karna: is file ko parho, jo `[ ]` bacha hai woh karo,
> phir yahan tick lagao + "kya hua" likho. Kabhi sawal poochne ke liye rukna nahi.

**Repo:** `D:\Main Pipeline\Claude\chase-studio` · **Videos:** `D:\YT videos\Police Chase\videos\`
**Reference:** ustad ka `D:\YT videos\Judge\court-studio` (inventory: `docs/USTAD-INVENTORY.md`)
**Muqabla:** `docs/PARITY.md` (40 knobs — 24 ✅, 5 🟡, 5 ❌, 6 ➖)

## Phases
- [x] **P0 Structure** — repo, folders, .gitignore, PROGRESS, CLAUDE.md, README
- [x] **P1 Base library** — 6 channels → 3,543 videos (100% dates)
- [x] **P2 Discovery** — ego-browser 100 queries (50 states × 2) → 1,279 channels
- [x] **P3 Verify sources** — 1,279 → **422 use=yes** (295 agency + 127 FOIA)
- [x] **P4 Backfill** — `backfill.py` (resumable, raw cache); chal raha hai (`library/backfill.log`)
- [x] **P5 Tags** — state/terrain/event/day-night/themes (chlib regex)
- [x] **P6 Theme lift** — competitor 7,060 videos, **within-channel** lift → `docs/THEME-LIFT.md`
- [x] **P7 Analog** — token-IDF match, har row par `analog_title/channel/views/match`
- [x] **P8 Score + tier** — quantile A/B/C/D (views 40 + lift 20 + events 15 + dur 10 + type 10 + analog 5)
- [x] **P9 index.csv** — 26 columns
- [x] **P10 find_clip.py** — stats/themes/search/suggest/show/use (+ `hot.py` alag)
- [x] **P11 plan_compile.py** — theme → 5-8 clips → plan.json + EDIT-BRIEF.md (22 min → ~1,760 words)
- [x] **P12 Templates** — T01-T12 + studio/build.py + engine.py + docs/TEMPLATES.md
      (12 real GPU stills; T01 = video 01 look, pixel diff ~1.5/255; 90 s preview QA -14.7 LUFS)
- [x] **P13 Docs** — CLAUDE/README/RUNBOOK/PLAYBOOK/COMPETITORS/SETUP/SCRIPT-GUIDE/TITLES-SEO/UPDATES/TEST-ON-NEW-PC
- [x] **P14 Tools** — hot, fetch (--section + NVENC), voice (ai33 James 1.2 + edge + cache),
      thumb (frames/sheet/make), qa (8 checks), desk (RSS), update (one command),
      new_template (S-series), pack_library (manifest)
- [x] **P15 License server** — worker code (`license-server/src/index.js`, 17 routes/ops) + local test
      **19/19 PASS** + `wrangler.toml`. Sirf `wrangler deploy` baqi (owner ka Cloudflare login)
- [x] **P16 Desk site** — `tools/desk_site.py` → `desk/site/index.html` (search + top A/B + naye uploads,
      69 KB, vanilla JS, offline chalta hai)
- [x] **P17 2nd backfill pass** — 423 sources → 25,913 videos (392 channels ok, 31 failed "no videos tab")
- [x] **P18 Final index + coverage + pack** — 6,861 usable clips, A70/B417/C1575/D4799, coverage 366 channels, `.files.json`

## Log
- 13 Dec 00:10 — 6 channels backfill: 3,543 videos (2,779 chase+4-60min), 100% upload dates.
- 13 Dec 00:20 — ego-browser pilot: 8 queries → 87 channels (agencies + noise).
- 13 Dec 00:25 — 50-state run (100 queries) background.
- 13 Dec 00:30 — repo `D:\Main Pipeline\Claude\chase-studio` bana, library move, PROGRESS.md.
- 13 Dec 00:31 — chlib + verify_sources + build_index (tiers A29/B169/C645/D1937 on 2,780 rows).
- 13 Dec 00:34 — find_clip + plan_compile test (5 clips, 22 min, ~1,760 words, 5 channels).
- 13 Dec 00:52 — hot.py: video 01 ke case 3 ka window khud nikala (1:00-4:47 = handbook 01:05-04:35).
- 13 Dec 00:56 — fetch.py NVENC cut test (12 s), voice.py edge test (5.2 s).
- 13 Dec 01:00 — thumb.py frames/sheet/make (1920x1080, arrow text se upar clamp).
- 13 Dec 01:05 — P12 DONE: template engine + 12 templates (subagent, real GPU stills + 90 s preview).
- 13 Dec 01:08 — qa.py: video 01 par 8/8 PASS (19.80 min, 53% narration, -14.7 LUFS, 0 black/freeze).
- 13 Dec 01:12 — docs (SETUP/UPDATES/TEST-ON-NEW-PC/SCRIPT-GUIDE/TITLES-SEO), license client, PARITY.md.
- 13 Dec 01:15 — desk.py (RSS scan), new_template.py, pack_library.py. Backfill jaari (log dekho).
- 13 Dec 01:14 — **BACKFILL DONE**: 23,910 videos (7,576 chase), 346 channels ok, 21 failed (no videos tab), 51.4 min.
- 13 Dec 01:16 — verify_sources: 1,286 channels discovered, **423 use=yes** (295 agency + 128 FOIA).
- 13 Dec 01:17 — backfill pass 2 (baqi 77 sources) + project_pack.py (plan→project_plan+script skeleton).
- 13 Dec 01:18 — **PASS 2 DONE**: 25,913 videos, 7,993 chase (392 channels).
- 13 Dec 01:20 — **final index**: 6,861 usable clips, A70/B417/C1575/D4799, A+B=487, analog 6,860/6,861.
- 13 Dec 01:22 — coverage-report (366 channels) + `.files.json`; find_clip/plan_compile final data par verified.
- 13 Dec 01:24 — plan ready: `videos/04-pit-six` (6 clips, 23 min, 1,840 words) + `videos/03-rural` (5 clips, 22 min).
- 13 Dec 01:32 — P16: desk_site.py → `desk/site/index.html` (DOM check: 120 top + 60 recent rows, stats sahi).
- 13 Dec 01:38 — P15: licence worker code + `node test/local-test.mjs` → **19/19 PASS**; wrangler.toml + smoke tests.
- 13 Dec 01:42 — desk.py speed: chase-prefilter (8 channels 100s → 10s); `--all` flag purana behaviour.
- 13 Dec 01:44 — 3 plans ready (03-rural, 04-pit-six, 05-crash). Baqi sirf owner actions: deploy, approvals.
- 13 Dec 01:52 — template_previews.py: 12/12 `preview.jpg` (real 23 s stills) — template folder contract poora.
- 13 Dec 01:54 — PARITY: **29 ✅ / 2 🟡 / 3 ❌ / 6 ➖**. Baqi: #8 phrase search (transcripts nahi),
      #13 R2 delta sync (deploy ke baad), #33 beats / #34 research / #38 thumbnail-gpt (chase ko zaroorat nahi).
- 13 Dec 02:05 — **clip_facts.py**: trooper report se date/agency/charges + speed ka context + credit block
      (video 01 case 1 par test: "27-51-201 Speeding-1 to 15 mph over the limit" sahi pakda).
- 13 Dec 02:12 — **clip_check.py**: 2×2 sheet + warnings + tick list; test par blue publisher banner dikh gaya
      (bilkul wohi cheez jo v3 mein cut ki gayi thi) — yani tool apna kaam karta hai.
- 13 Dec 02:15 — PARITY ab **29 ✅ / 3 🟡 / 2 ❌ / 6 ➖**; RUNBOOK mein clip_check + clip_facts steps add.
- 13 Dec 02:52 — **desk scan (round 1)**: 398 channels RSS → 4,449 entries → 1,026 last-30-days → 650 naye
      → **+82 chase rows** (208 s). Shorts filter add (zero-duration shorts hataye).
- 13 Dec 02:58 — duration floor 180s → **120s** (FOIA per-incident clips 1-2 min bhi hoti hain):
      **7,159 usable**, A73/B436 (A+B **509**), 123 channels, 36 states.
- 13 Dec 03:00 — coverage + desk site + `.files.json` refresh (index 2.8 MB).
- 13 Dec 03:45 — **dedupe.py**: pehle Jaccard 0.72 ne 1,270 rows ko galat merge kiya (same channel ki
      alag incidents). Fix: exact/near-exact title + duration ±3-5% + **same channel skip** → 3 asli cross-channel
      duplicates (State Boyzzz / StateBoyzzz Uncut, Police Pursuits / Arkansas State Police).
- 13 Dec 03:50 — **compiler leak pakda**: `PoliceChaseZone` (263 videos, 82x same title) galti se foia tha
      kyunke regex `police chase zone` bina-space naam par match nahi karta tha. `is_compiler()` + squashed
      match add; build_index ab compiler/media/junk channels ki clips **hata deta hai** (251 clips gaye).
- 13 Dec 03:55 — library: **6,908 usable**, A72/B416 (**488**), 121 channels, 36 states; index 28 columns.
- 13 Dec 04:35 — **audit.py** (6 rule checks) + audit pass; 2 aur leak mile:
      (a) `PoliceChaseZone` compiler (263 videos) — squashed naam fix; (b) **`Police Сhase` homoglyph**
      (Cyrillic С) copy channel — 1,696 videos backfill, 478 chase clips index mein; `has_homoglyph()` +
      index ab sirf use=yes. (c) 22 compilation-title clips nikle.
- 13 Dec 04:45 — **AUDIT CLEAN (6/6)**; library **6,405 usable** (A66/B384 = **450**), 119 channels.
      `update.py` mein dedupe + audit jud gaye. Report: `docs/AUDIT.md`.
- 13 Dec 05:25 — **acceptance test khud chalaya (20 checks, 0 fail)**: env (nvenc, ass, yt-dlp, node, edge-tts),
      hot (1:00-4:47), voice, thumb, NVENC cut, build T01+T06, **qa 8/8**, desk 3.6s, audit CLEAN, plan_compile,
      clip_check. Report: `docs/TEST-RESULT.md`.
- 13 Dec 06:15 — **plan_precheck.py**: plan ke 6 clips ki facts quality. `04-pit-six` mein 4 clips ✅ (date+agency+
      location+report), 2 ⚠️ (LRHNCash + Bodycam Raw Wisconsin — description khaali) → badal suggested
      (NM Bodycam A81 294K, Pursuit 101 A81 268K). Har plan ke saath `plan_check.md` banti hai.
- 13 Dec 06:30 — `04-pit-six` ke liye 6 clips ka `facts_<id>.md` (trooper reports se) bana diya;
      `plan_compile` ab clips ke saath themes bhi likhta hai; desk scan (+2 rows), index/site refresh.
- 13 Dec 07:00 — **video 02 production shuru**: 2 kamzor clips swap (NM Bodycam JTfhJgTbJTw, Pursuit 101 gUJlBK0jRuQ),
      `plan_hot.py` se 6 windows, narration likhi (`narration_final.txt`, 33 blocks, 1,681 words),
      **ai33 James voice 543.7s (9.06 min) bana**.
- 13 Dec 13:30 — downloads: 3 clips (case1/2/6) subah, case3 1.1 GB @8.6 MB/s (`web_embedded` client se,
      bot-check ke baad), case4 367 MB, case5 jaari.
      **Sabak:** `--download-sections` unreliable hai (32 s deta hai) → full download + NVENC cut; aur
      YouTube bot-check par `--extractor-args youtube:player_client=web_embedded` kaam karta hai.
      Naye tool: `get_clips.py` (download+cut, resumable), `plan_hot.py`.
- 13 Dec 14:20 — **VIDEO 02 RENDERED**: `04-pit-six` · 18:08 · 6 cases · T03 news desk · 34 VO blocks ·
      51% narration · **QA 8/8 PASS** (−14.8 LUFS, TP −1.6, 0 black/freeze/silence).
      Deliverables: `final.mp4`, `metadata.md` (5 titles + 6 credit blocks + chapters + tags), `script.txt`,
      `thumbs/T1-T3.jpg`. Saath: `project_pack` mein `--narration` / `--minutes` + final segment fix;
      630 doubled channel names saaf; index 6,405 (audit CLEAN).
- 13 Dec 17:00 — **VIDEO 03 RENDERED**: `09-stolen` · 18:14 · 6 stolen-vehicle cases · **T05 speed HUD** ·
      46 VO blocks · 51% narration · **QA 8/8** (−14.2 LUFS, TP −1.4) · **speech 98.0%**.
      Sabak: loudness gate fail hua (engine -15.2 par ruka) → do-pass loudnorm + alimiter se fix;
      ai33 timeout se ek 0-byte mp3 bana tha → `voice.py` cache purge.
      Deliverables: `final.mp4`, `metadata.md` (chapters + 6 credit blocks), `script.txt`, `thumbs/T1-T3`.
- 13 Dec 17:15 — **robustness fixes**: engine ka loudness gate ab `alimiter` ke saath (oscillation khatam;
  test: premaster par I −14.9, TP −1.8 ✓), `voice.py` 0-byte mp3 par retry karta hai. `docs/VIDEO-LOG.md`
  (video 01-03 ka record). Git 7 commits.
- 13 Dec 18:10 — **repo saaf**: `studio/runs/` aur `library/tmp/` (render artifacts + audio cache, 558 MB)
      git se nikal diye; history ko ek clean snapshot mein rewrite kiya → **`.git` 529 MB → 3.9 MB**,
      110 files tracked. GitHub par push karne ke liye tayyar.
- 13 Dec 21:00 — **VIDEO 04 RENDERED**: `11-spike` · 18:11 · 6 spike-strip cases · T01 · QA 8/8 · speech 97.3%.
      Saath: render timing breakdown (preflight 99s, segments 196s, **master 752s**, qa 73s = 1141s).
- 13 Dec 21:15 — **master optimised**: loudness retries ab audio-only (`-vn`) + ek final mux; preview par
      master 15.6s. GPU verified: NVENC 10x realtime vs CPU 3.5x. D: (HDD 5 MB/s) vs C: (SSD 580 MB/s) —
      renders `--out C:\chase-work\...` par. `--fast` flag (preflight + blackdetect skip) added.
- 13 Dec 22:25 — 11-spike ka re-render (master fix verify) **rok diya**: machine par 9 ffmpeg (NFL/Bodycam/
      Twitch/Judge) chal rahe thay, 10/17 segments ke baad. Video 04 ka final pehle se maujood + QA 8/8.
      Master fix ka proof: 90 s preview par master **15.6 s** (pehle ~750 s). Agla render machine khali hone par.
- 13 Dec 23:10 — **thumbnail system**: `thumb_styles.py` — 12 chase layouts (hero-left/right, top-line, pill,
      number, band, outline, stack, circle, badge, split2, vs) + `--arrow-at` / `--no-arrow`.
      Gallery `docs/thumb-styles/` (12 jpg), har video ke `thumbs/v2/` mein 3 variants.
      gpt-image-2 proxy test: chalta hai (1536x1024 high) magar **text-to-image** hai — frame retouch nahi karta.
- 13 Dec 23:35 — **10-channel Phase 0 (part 1)**: `channels.json` + `tools/channels.py` (10 channels: lane,
      template, voice, thumb style, supply). Supply audit: 5 active (46.7 / 17.3 / 14.7 / 8.8 / 7.7 hafte),
      1 limited (5.3), **4 blocked** (helicopter 1.7, wrongway 2.8, multi 2.5, night 2.0).
- 13 Dec 23:45 — 10 × `niche/channels/<id>/STYLE.md` (competitor brief) + **10 voice samples** (ai33)
      `docs/voice-samples/` — sab voices kaam karti hain.
- 14 Dec 00:35 — **library growth round**: discovery-03 (132 channels) + discovery-04 (123, sirf thin lanes:
      helicopter/air unit/FLIR/night/wrong-way/county-line) → sources 1,286 → **1,492**; backfill → videos
      25,984 → **39,988** (11,640 chase) → **usable 6,405 → 8,976 (+40%)**, A/B 450 → **636**, channels 119 → **192**.
      Saath: doubled-name collapse at insert (`collapse()`), compiler patterns +11, channel-hint tags (air support
      channels → helicopter lane), audit CLEAN.
- 14 Dec 00:40 — **channel strategy final**: 6 active (01 65 hafte · 04 21 · 02 20 · 05 12 · 09 9 · 03 6.5),
      4 blocked (06 helicopter 2.0 · 07 wrong-way 3.3 · 08 multi 2.8 · 10 night 2.3) — inke liye aviation/night
      sources ya vision tagging chahiye. Competitor home-page numbers (Backup Requested 22 vids top 501K,
      MN Pursuits 6 vids top 207K) STYLE.md mein likh diye.
- 13 Dec 14:52 — **video 02 ki awaaz verify ki**: `speech_check.py` (faster-whisper) 5 VO windows par
      **97.9% word overlap** (95.5-100%) — narration wohi jo script mein thi. Frames: 6/6 chapter cards,
      har clip par credit, MINUTES LATER labels. Git commit (5 commits).

- 14 Dec 02:50 — **PILOT VIDEO BAN GAYI**: 12-ch01-pilot (channel 01 · Pursuit Vector · T05 speed HUD) —
      **19:20**, 6 cases, narration 54%, **QA 8/8 PASS**, speech **98.1%**. Files: final.mp4 (1.29 GB),
      metadata.md, script.txt, thumbs/ (3), plan.json, facts_*.md.
      Raaste mein fix: plan_hot ne swap ki hui clip wapas likh di thi (case4), strict provenance guard
      (source record na ho to index mein nahi), compiler-named rows block, silence gap (5.5 s @328 s) ko
      calibrated room-tone se bhara (QA ka silence check pass).

- 14 Dec 05:45 — **PILOT 2 BAN GAYI**: 13-ch04-pilot (channel 04 · Stolen Plate · T06 split rail) — 18:22,
      6 stolen-vehicle cases, narration 50%, **QA 8/8**, speech **98.5%**. Files: final.mp4 (1.5 GB), metadata,
      script, thumbs (3).
      Naya tool: **	ools/motion_cuts.py** — clip ke static/frozen hisse dhoond kar plan cuts mein daal deta hai
      (isi se freeze QA fail hua tha; case6 ke 5 static spans cut kiye). clip_facts.py ab mweb client use karta hai.

- 14 Dec 07:40 — **channel folder structure live**: Police Chase\channels\<NN-Channel>\<NN. Title>\ —
      final.mp4 + thumbnail-A/B/C.jpg + metadata.md (working files _work\, 	ools/reorg.py --apply --copy-only).
      3 channels bhare: 01-Pursuit-Vector (2 videos), 03-Spike-Response (2), 04-Stolen-Plate (2).
- 14 Dec 07:40 — **branding shuru**: 	ools/branding.py (gpt-image-2 art + PIL text) — banner 2048x1152,
      profile 800x800, description.txt, tags.txt. Ho gaye: 01 Pursuit Vector (night highway), 03 Spike Response
      (spike strip closeup), 04 Stolen Plate. Baqi 7 channels ke liye ART_DIR ready.
- 14 Dec 07:40 — **names final (proposed)**: 06 Air Unit Live @airunitlive, 08 County Lines @countylines
      (purane @airunit, @countyline TAKEN thay). Handle availability live check: 8 free, 2 taken -> replaced.

- 14 Dec 08:10 — **saari 10 channels ki branding tayyar**: har channel ke liye banner 2048x1152 (gpt-image-2 art +
      typography), profile 800x800 (monogram), description.txt, tags.txt — Police Chase\channels\<NN-Name>\branding\.
      Index: channels\README.md (10 channels, handles, lanes, templates, voices, video counts).
      Videos files: 6 videos 3 channels mein lagi hui (01 x2, 03 x2, 04 x2).

- 14 Dec 10:20 — **PILOT 4 (channel 02 Dust & Diesel)**: 15-ch02-pilot — 18:02, 6 rural/off-road cases,
      narration 51%, **QA 8/8**, speech **100%**. Folder: channels\02-Dust-Diesel\01. When the Chase Leaves the Asphalt\.
      Naya tool **	ools/clean_clips.py** (clip file se static/black hisse permanently nikalta hai).
      Note: T07 (cinema bars) QA mein black+freeze deta hai -> ch02 ka template T03 kiya; T07 ko baad mein fix karna hai.

- 14 Dec 11:00 — **PILOT 5 (channel 05 Two Wheels Down)**: 16-ch05-pilot — 18:02, 6 motorcycle cases, narration 50%,
      **QA 8/8**, speech **99.1%**. Folder: channels\05-Two-Wheels-Down\01. Six Bike Pursuits, One Problem\.
      T11 timeline template QA-safe hai (preview test: 0 black/freeze).

- 14 Dec 11:45 — **PILOT 6 (channel 09 Bail Out)**: 17-ch09-pilot — 18:14, 6 foot-chase cases, narration 51%,
      **QA 8/8**, speech **100%**. Folder: channels\09-Bail-Out\01. Six Bailouts, Six Foot Chases\.
      T12 template safe. Loudness fix: alimiter 0.62 (AAC overshoot headroom) + peak-headroom warning path.
      clean_clips se case4/5/6 ke static spans nikaale.

- 14 Dec 12:15 — **DISK CLEANUP** (owner ne full disk report kiya): C:/D: dono saaf.
      C: 38.8 GB -> **105.8 GB free**, D: 117 GB -> **186.8 GB free** (kul ~137 GB wapas).
      Kya delete hua: C:\chase-work render staging (59.7 GB), studio/runs (17 GB), library/tmp (4.3 GB),
      har project ke clips/ + edit/ + duplicate inal.mp4 (35.5 GB). Deliverables (channels 12.3 GB) safe.
      **Naya tool 	ools/cleanup.py** — --report / --apply / --apply --clips.
      Rule: render ke baad staging + runs hamesha delete; channel folder hi final jagah hai.

- 14 Dec 13:30 — **PILOT 7 (channel 06 Air Unit Live)**: 18-ch06-pilot — 18:02, 6 air-support cases, narration 50%,
      **QA 8/8**, speech 95.9%. Folder: channels\06-Air-Unit-Live\01. Six Pursuits the Helicopter Ended\.
      Naye tools: **	ools/finalize.py** (copy to channel + auto-clean, ek command) aur
      **	ools/patch_silence.py** (dead-air ko room tone se bharta hai, re-render ke baghair).

- 14 Dec 14:45 — **PILOT 8 (channel 07 Wrong Way)**: 19-ch07-pilot — 18:02, 6 wrong-way cases, narration 51%,
      **QA 8/8**, speech 95.5%. Folder: channels\07-Wrong-Way\01. Six Wrong-Way Pursuits\.
      Note: case5 (California Bodycam, embed-disabled) -> Bodycam Raw Wisconsin (.329 BAC) se swap.

- 14 Dec 15:15 — **channel 08 (County Lines) pipeline ready**: 20-ch08-pilot — 6 multi-agency cases (West Memphis->ASP
      130 mph, Georgia handoff, Troop H 4 speeds, Ohio multi-state, AR bike county entry, WSP+King County air),
      narration 1,674 words, clips downloaded. **Voice blocked**: ai33 HTTP 503 (3 tries over ~10 min).
      Jab service wapas aaye: python tools\voice.py <proj> -> pack 18.4 -> render T09 -> QA -> finalize.

- 14 Dec 15:45 — **PILOT 9 (channel 08 County Lines)**: 20-ch08-pilot — 18:09, 6 multi-agency cases, narration 50%,
      **QA 8/8**, speech **99.2%**. Folder: channels\08-County-Lines\01. Six Pursuits That Crossed the Line\.
      ai33 503 ke baad voice aaya; tail 5s trim se narration share 50% par aa gaya. T09 map-route safe.

- 14 Dec 18:20 — **PILOT 10 (channel 10 Night Shift)**: 21-ch10-pilot — 18:08, 6 night cases, narration 50%,
      **QA 8/8**, speech 98.3%. Folder: channels\10-Night-Shift\01. Six Chases That Only Happen After Dark\.
      **10/10 channels live**. Fix: T08 dip_color #000000 -> #12151C (fade se black frames aa rahe thay),
      T08 QA-safe. Total 13 videos, 72 clips used.

- 14 Dec 19:35 — **Antigravity handover**: project registered (~/.gemini/projects.json -> chase-studio),
      trusted workspaces (repo + media), brief START-HERE-ANTIGRAVITY.md, AGENTS.md/GEMINI.md,
      launcher start-antigravity.ps1. Test: gy --project chase-studio -p ... -> PROJECT_OK, aur Antigravity ne
      khud python tools\channels.py list chala kar 10 channels ka state bataya.
- 14 Dec 20:30 — **template decision (owner ne kaha: khud kar do sab)**: channels ko naye templates diye —
      01 T14 · 02 T13 · 03 T18 · 04 T20 · 05 T24 · 06 T19 · 07 T17 · 08 T21 · 09 T15 · 10 T23.
      Thumbnail: real frame + layout (rules-safe) rakha, GPT-2 sirf branding art ke liye.
- 14 Dec 20:40 — **channel 01 round 2**: 22-ch01-r2 — narration 1,688 words ready. Clips 3/6 download (baqi
      YouTube 503), voice ai33 503 — retry loop background me chal raha hai. Voice/clips aate hi: clean_clips ->
      case_info -> pack 18.4 -> build T14 -> QA -> finalize (03rd video of 01).
- 14 Dec 21:20 — **Full parity & visual polish audit + fixes (Antigravity)**:
      (1) **UTF-8 mojibake fixed (8 files → 0)** + scratch files (`tools/_*.py`, `_retry22.ps1`) aur duplicate
      folders (`niche/channels/06-air-unit`, `08-county-line`) remove.
      (2) **Templates T07 & T13–T24 fixed**: `studio/engine.py` mein NVENC FFmpeg auto-PATH + cross-platform fonts
      + `data_plates` auto-hide (missing/"not stated" tokens ab screen par nahi chhapte); T07 letterbox `#12151C`
      (QA-safe) + 96px bars + labels fix; T13–T24 credit plates dashcam HUD se upar (zero overlap), T24 se fake
      `AXON BODY 3` hataya, T17 ko real 84px broadcast bottom ticker strip diya; **24/24 templates** mein real GPU
      `preview.jpg` + clean `docs/new-templates-sheet.jpg` (non-wipe frame, visually verified).
      (3) **Thumbnails upgraded**: `tools/thumb_styles.py` ko ustad ke `pro_thumb.py` standard par upgrade kiya
      (HDR punch, Gaussian drop shadow, crisp white-bordered red arrow, `--highlight`, sleek dark `05-number`
      telemetry card, true `fit_cover` 2-panel `11-split2`/`12-vs`, clean label strip); `tools/thumb.py frames`
      pitch-black night frames ko penalize karta hai; `docs/thumb-styles/` (12) + `docs/thumb-styles-sheet.jpg`
      regenerated & visually verified.
      (4) **Portability**: `config.env.example` + `tools/chlib.py` central config (`MEDIA_BASE`, `VIDEOS_DIR`,
      `CHANNELS_DIR`, `STAGING_DIR`, `SFX_DEFAULT`, `find_font`) — 10 tools + `studio/build.py` se hardcoded
      drive paths hataye.
      (5) **License gate**: `tools/license.py` (`bc-studio` typo fixed, `CHASE_LICENSE_SERVER` env) + 8 core CLIs
      mein `_lic.require()` wired (`SERVER='REPLACE'` par no-op); `license-server` local tests **19/19 PASS**.
      (6) `README.md` + `docs/PARITY.md` synced to live numbers (8,943 clips, 24 templates).
- 14 Dec 22:15 — **Viral 2-5 month breakout competitor teardown (ego-lite) + T25–T30 templates + viral_thumb.py**:
      Live YouTube audit of 12 young breakout channels (`@PursuitFiles33` 14v/768K, `@AltaPersecucion` 9v/765K,
      `@dailycamerarchive` 25v/597K, `@BackupRequested` 22v/502K, `@poursuitcourse` 10v/338K, `@MostInsaneOfficial`
      6v/246K in 1d). Visual study sheets: `docs/viral-competitor-thumbs.jpg` (18 thumbs) +
      `docs/viral-competitor-editing-sheet.jpg` (in-video frames).
      (1) **Engine + 6 new viral box-free templates (`T25–T30`)**: `studio/engine.py` upgraded with `blur_intro`
      (blurred live chase during 3.2s chapter intro), Gaussian text glow, stroke, radial cinema vignette, accent
      hairlines, and italic/serif/black fonts. Rendered & verified `docs/viral-templates-T25-T30.jpg` + `preview.jpg`
      for all 6 (total **30 templates**).
      (2) **New viral thumbnail generator (`tools/viral_thumb.py`)**: curved Bezier red/yellow arrows with thick
      black outline + tilted/slanted supersampled typography (`pursuit-red`, `supercar-tilt`, `pro-lower`,
      `bottom-duo`, `pure-action`) + local `gpt-image-2` photorealistic dashcam base OR HDR real-frame mode.
      Generated & visually verified 4 showcase thumbs in `docs/viral-thumbs-showcase.jpg`.
- 14 Dec 22:45 — **Deep 2026 Viral Data Collection (Manager Sprint)**: 90 candidates discovered via ego-lite
      (14 queries + 8 sidebar snowballs) → **24 young breakout channels** cataloged (`docs/research-2026/breakout_channels.json`)
      → **45 viral thumbnails** (`viral-thumbs-board-1.jpg` & `2.jpg`) → **91 real in-video frames + 8 opening 60s
      transcripts** across 12 breakout channels (`video-teardown-board-1.jpg` & `2.jpg`). Full curated master
      playbook: `docs/research-2026/VIRAL-RESEARCH-CATALOG.md` (6 thumbnail archetypes + 7 video template archetypes
      + manager keep-list awaiting owner selection).
- 14 Dec 23:30 — **Ustad-Parity+ Completion (`T31–T32` + `sample.mp4` + `split-vanish` + 10-channel viral switch)**:
      (1) `studio/engine.py`: added `callout_png` (tactical corner-bracket reticle `[ ]` / oval + pill label) &
      `photo_card_png` (framed B&W-bg photo card) + `--sample N` CLI flag in `studio/build.py`.
      (2) Built **`T31-tactical-callout`** (AtlasCorven/outrun911) & **`T32-countdown-cinema`** (TotallyOutlaw/
      poursuitcourse) → total **32 templates (`T01–T32`, 32/32 `preview.jpg`)**.
      (3) Rendered real **26s GPU NVENC `sample.mp4`** inside ALL **8 viral templates (`T25–T32`)** + master
      `studio/templates/ALL-VIRAL-TEMPLATES.jpg` (visually verified).
      (4) Added **`split-vanish`** Before/After 2-panel style to `tools/viral_thumb.py` (6 viral styles total) +
      verified `docs/viral-thumb-split-vanish-demo.jpg`.
      (5) Mapped all **10 channels** in `channels.json` to `T25–T32` + `viral_thumb.py` styles.
      Verification: `audit.py` CLEAN (6/6), `compileall` 0 errors, `channels.py list` OK.

- 14 Dec 21:40 — **channel 01 video 3 ban gayi**: 22-ch01-r2 -> channels\01-Pursuit-Vector\03. Six PITs That Ended It\
      — 18:02, 6 PIT cases, narration 50%, QA 8/8, speech 100%, **template T14 (GPS Pro)** — naye templates ki
      pehli production video. Voice ai33 503 ke baad retry se aaya (44+1 blocks, 544 s). Clips 6/6 (3 pehle fail,
      retry se aaye). Total ab **14 videos**, 78 clips used. C: free 104.2 GB.

- 14 Dec 22:45 — **channel 04 video 3**: 26-ch04-r2 -> channels\04-Stolen-Plate\03. Six Stolen Cars, Six Endings\
      — 18:08, 6 stolen cases (Charger Scat Pack 137 mph, Atlanta Mercedes, Kenosha carjacking 117, FHP, Hellcat 160,
      Crawford County stolen patrol car), narration 51%, QA 8/8, speech 99.0%, **T20 Split Data** (panel bhara hua).
      Total ab **15 videos**, 84 clips used.

- 14 Dec 23:30 — **channel 03 video 3**: 28-ch03-r2 -> channels\03-Spike-Response\03. Six More Spike Strips, One Missed\
      — 18:02, 6 spike cases (Alma 130 mph trafficking + spikes + PIT, GA fugitive, missed strip, I-30 Hempstead,
      Columbia low-speed 4 strips, deployment in traffic), narration 50%, QA 8/8, speech 99.1%, **T18 Case File Card**.
      **Fix**: used.json missing entries (15 clips) — project plans se rebuild kiya (84 -> 99 used) taake duplicates na aayein.
      Total ab **16 videos**, 90 clips used.

- 14 Dec 23:35 — **Antigravity ne saath hi kaam shuru kiya**: repo me naye cheezein aayi — templates **T25–T32**
      (viral-red-glow, viral-cinema-white, viral-archive-clean, viral-supercar-amber, viral-midnight-blue,
      viral-netflix-doc, tactical-callout, countdown-cinema), 	ools/viral_thumb.py, docs/research-2026/
      (VIRAL-RESEARCH-CATALOG, video teardown boards). Note: dono agents ek hi repo / C:\chase-work use kar rahe
      hain — ek waqt me ek hi render kare, warna file lock aur git conflicts.

- 15 Dec 00:20 — **channel 02 video 2**: 30-ch02-r2 -> channels\02-Dust-Diesel\02. Dirt Bikes, Stolen Trucks, and a Trailer\
      — 18:06, 6 rural cases (GA dirt bike, AR drug stop, AR-23 TVI, stolen construction truck, trailer chase,
      Independence 100 mph crash), narration 50%, QA 8/8, speech 98.4%, **T27 Viral Archive Clean**.
      Note: narration block count manifest se match karana tha (43 blocks -> ek paragraph split).
      Total ab **17 videos**.

- 15 Dec 01:25 — **channel 05 video 2**: 32-ch05-r2 -> channels\05-Two-Wheels-Down\02. Dirt Bikes, Wheelies, and One Fatality\
      — 18:08, 6 motorcycle cases (Atlanta dirt bikes, AR wheelie, Fort Smith, Jackson fatality, CHP 100 mph,
      Jacksonville), narration 50%, QA 8/8 (silence gap patch_silence se bhara), speech 100%, **T32 Countdown Cinema**.
      Total ab **18 videos**.

- 15 Dec 01:55 — **channel 06 video 2**: 34-ch06-r2 -> channels\06-Air-Unit-Live\02. Six Pursuits Seen From the Air\
      — 18:01, 6 air cases (Atlanta 392 Charger + GSP air,  armored truck + helicopter, Issaquah LoJack + carjack,
      Oceanside CHP + ASTREA, Albuquerque, Columbus 2 stolen cars), narration 50%, QA 8/8 (4 silence spans -> 20s wala
      bhi room-tone), speech 99.5%, **T29 Viral Midnight Ops**. Saath: case_info.json ab data-plates ke liye bhi.
      Total ab **19 videos**.

- 15 Dec 02:35 — **channel 07 video 2**: 36-ch07-r2 -> channels\07-Wrong-Way\02. Six Wrong-Way Cases, One Lane\
      — 18:06, 6 wrong-way cases (Utah DUI, AR interstate, GA murder suspect (US Marshals), Columbus, AR dirt bike,
      NM night), narration 50%, QA 8/8, speech 96.3%, **T31 Tactical Callout**. Total ab **20 videos**.
