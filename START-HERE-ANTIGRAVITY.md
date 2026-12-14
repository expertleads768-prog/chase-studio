# START HERE — chase-studio on Antigravity

> Ye file Antigravity agent ke liye hai. Isay pehle parhna, phir kaam shuru karna.
> Repo: `D:\Main Pipeline\Claude\chase-studio` · Media: `D:\YT videos\Police Chase`

## 1. Ye kya hai
Police-chase niche ka **10-channel faceless YouTube network**. Har video 18-25 min, 6 real cases,
English narration (ai33 James voice), koi music/captions nahi. System ustad ke `court-studio` jaisa hai:
library → clip selection → plan → download → script → voice → render → QA → metadata → channel folder.

**Ab tak:** 10 channels, 13 videos, 24 templates, 11.6k-line tooling, 20 docs.

## 2. Folders (sab kuch yahan hai)
| Path | Kya |
|---|---|
| `D:\Main Pipeline\Claude\chase-studio` | repo: tools (40+), studio engine, templates (24), docs, niche, library (csv metadata) |
| `D:\YT videos\Police Chase\channels\<NN-Channel>\` | **deliverables**: `branding/` + har video folder (`final.mp4`, `thumbnail-A/B/C.jpg`, `metadata.md`) |
| `D:\YT videos\Police Chase\videos\<slug>\` | working project (plan.json, narration_final.txt, audio/vo, clips/) |
| `D:\YT videos\Police Chase\template-hooks\` | T13–T24 hook demo videos + jpg |
| `D:\YT videos\Police Chase\Last Known Lane\` | purana channel (2 videos, hand edit) |
| `D:\YT videos\Police Chase\_work\` | archive (agar hai) |

Docs parho: `PROGRESS.md` (latest state), `docs\RUNBOOK.md` (commands), `docs\LEARNINGS.md` (gotchas),
`docs\DELIVERABLES.md`, `docs\10-CHANNELS-PLAN.md`, `docs\SPEED-AND-COST.md`,
`channels\README.md` (10 channels ka index), `niche\channels\*\STYLE.md` (per-channel brief).

## 3. HARD RULES (todna mana hai)
1. Sirf **original source** (agency/FOIA uploader). TV news, compilers, doosre channel ka edit kabhi nahi.
2. Watermark **crop/cover/blur nahi**.
3. Har clip par `Source: <uploader> · Case N` + description me poora credit block.
4. **Jhoot nahi** — na speed, na route, na outcome. Jo source me nahi: "not stated by uploader".
5. Arrest ≠ guilt — "alleged / charges". Court outcome alag.
6. Minors/bystanders blur; plates/addresses protect.
7. **No captions, no music** (sirf CC0 room tone / SFX).
8. **NVENC only** (CPU encode kabhi nahi), −14 LUFS, TP ≤ −1.5.
9. Har video apna theme/angle; same title repeat nahi.
10. AI thumbnail me **fake scene nahi** — real frame + text.

**Owner gates (khud aage mat barho):** channel banane, voice lock (James 1.2), download approval (already broad),
preview O, upload — sab owner ke paas.

## 4. Pipeline (command order)
```powershell
cd "D:\Main Pipeline\Claude\chase-studio"
python tools\find_clip.py stats                          # library state
python tools\channels.py list                             # 10 channels + supply
python tools\plan_compile.py --theme pit --n 6 --minutes 18.2 --slug 25-ch01-v3
python tools\plan_precheck.py "<videos\project>"          # facts coverage
python tools\plan_hot.py "<project>" --len 300            # action window per clip
python tools\get_clips.py "<project>" --connections 24    # download + NVENC cut (full → cut)
python tools\clip_facts.py <id> --save --out "<project>"  # facts from description
# narration_final.txt likho (## CASE n), phir:
python tools\case_info.py "<project>"                     # data rows (agency/date/speed/charges/report/source)
python tools\voice.py "<project>"                         # 48 blocks ~5 min
python tools\clean_clips.py "<project>" --apply           # static spans remove (pre-render!)
python tools\project_pack.py "<project>" --narration "<project>\narration_final.txt" --minutes 18.4
python studio\build.py "<project>" --template T17 --full --fast --out "C:\chase-work\<slug>"
python tools\qa.py "C:\chase-work\<slug>\full.mp4" --manifest "<project>\audio\vo\manifest.json"
python tools\speech_check.py "<project>\final.mp4" --timeline "C:\chase-work\<slug>\timeline_T17.json" --n 3
python tools\thumb_styles.py make <frame> --style 04-pill --text "SPIKED" --out t.jpg
python tools\finalize.py "<project>" --channel "01-Pursuit-Vector" --title "03. Title"
```
`finalize.py` = channel folder me copy + **auto cleanup** (C:\chase-work, studio\runs, library\tmp, project clips/).
`build.py` preview (no --full) = 90s, scaled. QA only full render par.

## 5. Numbers / formulas (seekh kar likhe gaye)
- **Word target:** `words ≈ minutes × 0.51 × 195` → 18.2 min = **~1,650-1,700 words** (27-29 blocks, 55-70 words each).
- **VO seconds ≈ words / 194** (James 1.2 speed).
- **Timing:** `project_pack --minutes 18.5` → final ~1,090-1,100 s (~18.2 min). Length QA 18-25 min; narration share 50-60% — dono ek saath tight hain: VO ≥ 540 s zaroori hai.
- **Render:** 6-10 min (NVENC). Total per video ~1-1.5 h (download 15-25 min, voice 4-6 min).
- **Disk:** renders C: par (`C:\chase-work`), final deliverables `channels\` me. D: HDD slow, C: SSD tez.
  **C_work full na ho** — finalize auto-clean karta hai.

## 6. Gotchas (jo hum ne mehnat se seekhe)
- **ai33 (TTS)**: HTTP 503 aata hai — `voice.py` dobara chalao (cache hit; 1-2 dafa 60-120s ruk kar). Voice locked: James `EkK5I93UQWFDigLMpZcX`, speed 1.2.
- **yt-dlp bot-check**: `--extractor-args youtube:player_client=web_embedded` (default) / `mweb`. Kuch videos embed-disabled — swap kar do (plan array change).
- **plan_hot** kuch clips ka window nahi de (embed fail) → `plan.json` me `window` manually `[120,420]` ya similar.
- **plan_compile --n** requires ≥3 clips; picks used.json ko skip karta hai.
- **clean_clips** pehle chalao → freeze QA fails hat gaye (static footage). `motion_cuts.py` cuts in-plan alternative.
- **Loudness**: engine master ab `alimiter=limit=0.62` + peak-headroom warning; silent gaps ke liye `patch_silence.py`.
- **Templates QA**: T07 (black bars) aur T08 (dip #000000 → #12151C fix) special hain. Naye template ka **preview QA** pehle lo (90s, 2 min).
- **case_info**: side-panel/data-plates ke liye — `tools/case_info.py`, facts JSON se.
- **Thumbnails**: `tools/thumb_styles.py` 12 layouts + `--arrow-at x,y`. gpt-image-2 sirf **branding art** (banner/pfp) ke liye — frame retouch nahi karta (proxy endpoint text-to-image hai).
- **Auto-cleanup**: finalize ke baghair disk bhar jata hai (60 GB+ staging).
- **PowerShell**: heredoc nahi; python one-liner me quotes todo — **temp .py file** banao. `cd "D:\Main Pipeline\Claude\chase-studio"`.

## 7. Library (state)
`library\index.csv` = 8,943 usable clips · 636 A/B · 192 channels · sources 1,559 (use=yes 544) · videos.csv 42,802.
Tags: themes (`pit spike helicopter motorcycle stolen wrongway multi foot night highway rural city` …). `used.json` = 72 used.
Lane supply: 01 65 hafte · 04 22 · 02 20 · 05 11.5 · 09 10 · 03 6.7 · 07 3.7 · 08 3.2 · 06 2.8 · 10 2.7.

## 8. Channels (10) — `channels.json`
| id | Name | Handle | Lane | Template | Voice |
|---|---|---|---|---|---|
| 01 | Pursuit Vector | @pursuitvector | pit+highway | T14 | James |
| 02 | Dust & Diesel | @dustanddiesel | rural+crash | T13 | Brian |
| 03 | Spike Response | @spikeresponse | spike | T18 | George |
| 04 | Stolen Plate | @stolenplate | stolen | T20 | Liam |
| 05 | Two Wheels Down | @twowheelsdown | motorcycle | T24 | Chris |
| 06 | Air Unit Live | @airunitlive | helicopter+night | T19 | Roger |
| 07 | Wrong Way | @wrongwayfiles | wrongway | T17 | Eric |
| 08 | County Lines | @countylines | multi+city | T21 | Callum |
| 09 | Bail Out | @bailout | foot+gun | T15 | Sarah |
| 10 | Night Shift | @nightshiftpursuit | night+city | T23 | Adam |

Handles live-check: 8 free, 2 taken (`@airunit`, `@countyline` → replaced). Branding: `channels\*\branding\`.

**Videos (13):** 01: 04-pit-six + 12-ch01-pilot · 02: 15-ch02-pilot · 03: 11-spike + 14-ch03-pilot ·
04: 09-stolen + 13-ch04-pilot · 05: 16-ch05-pilot · 06: 18-ch06-pilot · 07: 19-ch07-pilot ·
08: 20-ch08-pilot · 09: 17-ch09-pilot · 10: 21-ch10-pilot.
(+ `Last Known Lane` channel: 01 highway-exits, 02 PIT — hand edit.)

## 9. Templates (24)
- **T01–T12** purane (used: T01, T03, T05, T06, T08, T09, T10, T11, T12; unused: T02, T04, T07).
- **T13–T24** naye (competitor research se) — hook demos: `template-hooks\T13…T24.mp4`, sheet `docs\new-templates-sheet.jpg`.
  T13 Raw Feed · T14 GPS Pro · T15 Agency Plate · T16 Trooper Mark · T17 News Ticker · T18 Case File Card ·
  T19 FLIR Air Unit · T20 Split Data · T21 Map Route · T22 Timeline Strip · T23 Night Ops · T24 Bodycam HUD.
- Naya engine feature: **`data_plates`** — `{agency} {date} {speed} {charges} {report} {source} {case}` tokens.
- **T06/T20 panel** bhara hua (case_info rows).

## 10. Baqi kaam / pending decisions (owner ke jawab ka intezar)
1. **Template approval**: owner `template-hooks\` dekh kar batayega kaunse approve (T13–T24). Uske baad purani
   13 videos re-render karni hain usi template se (ya naye channel ke liye use).
2. **Thumbnail**: owner ne GPT-2 (gpt-image-2) se competitor-style thumbnails maange; hamara system real frame +
   typography (rules-safe). Decision pending: (A) real frame + layout, (B) AI full thumb (rules ke khilaf).
3. **Rights**: sab clips "not stated by uploader" — publish se pehle owner ka faisla.
4. **Channel 01 round 2**: `videos\22-ch01-r2` — narration ho gayi, clips delete ho chuke (cleanup); plan
   do saaf clips (yCzUragIKUs embed-disabled) replace karne hain; phir voice + render.

## 11. Owner ke rules (working style)
- Roman Urdu me baat; jawab chhote + tables.
- **Commands khud chalao** — owner ko koi script run karne ko mat kaho.
- Owner permission se hi aage barho (preview/upload/channel/voice).
- Kaam ke baad `PROGRESS.md` update karo.
- Cost/speed: GPU NVENC, ek video ~1-1.5h; bahut sara waqt narration word-count loop me jata hai — target se likho.

## 12. Key docs map
`PROGRESS.md` · `docs\RUNBOOK.md` · `docs\LEARNINGS.md` · `docs\DELIVERABLES.md` · `docs\10-CHANNELS-PLAN.md` ·
`docs\SPEED-AND-COST.md` · `docs\VIDEO-LOG.md` · `docs\THEME-LIFT.md` · `docs\PARITY.md` · `docs\AUDIT.md` ·
`docs\new-templates-sheet.jpg` · `docs\competitor-editing-sheet.jpg` · `docs\templates-used-sheet.jpg` ·
`docs\thumb-styles\` · `niche\COMPETITORS.md` · `channels\README.md`.

## 13. Antigravity me kholne ka tareeqa
```powershell
cd "D:\Main Pipeline\Claude\chase-studio"
agy --project chase-studio --add-dir "D:\YT videos\Police Chase" --prompt-interactive "START-HERE-ANTIGRAVITY.md parho aur batado state kya hai"
```
Ya `start-antigravity.ps1` chalao (isi folder me).

## 14. Latest decisions (14 Dec, owner ne kaha "khud kar do sab")
- **Template mapping (new):** 01 T14 · 02 T13 · 03 T18 · 04 T20 · 05 T24 · 06 T19 · 07 T17 · 08 T21 · 09 T15 · 10 T23.
  Hook demos: 	emplate-hooks\T13-T24.mp4. Purani 13 videos abhi purane templates par hain (re-render pending).
- **Thumbnail:** real frame + layout (rules-safe) — GPT-2 sirf branding art ke liye.
- **Channel 01 round 2 — project ideos\22-ch01-r2:** narration 1,688 words ready, clips 3/6, voice pending.
  YouTube + ai33 dono 503 de rahe thay (14 Dec 20:00-21:00). Aage: get_clips (baqi 3) -> oice -> clean_clips --apply
  -> case_info -> project_pack --minutes 18.4 -> uild --template T14 --full --fast -> qa -> inalize.py
  --channel "01-Pursuit-Vector" --title "03. Six PITs That Ended It" (title badal sakte ho).
- **Antigravity setup:** project chase-studio registered + trusted; launcher start-antigravity.ps1;
  headless me command chalane ke liye --dangerously-skip-permissions chahiye (warna permission auto-deny hoti hai).
