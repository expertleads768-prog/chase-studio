# RUNBOOK — ek video, step 0 se upload tak

Har step ka ek hi maqsad hai; jo step skip karna ho, likh kar skip karo (warna baad mein pata nahi chalta).

## 0. Theme + plan
```bash
python tools/find_clip.py themes                 # kaunsa theme chalta hai
python tools/plan_compile.py --theme <theme> --n 5 --minutes 22 --slug 02-<theme>
```
Output: `D:\YT videos\Police Chase\videos\02-<theme>\plan.json` + `EDIT-BRIEF.md`.
- Clips **5-8**, har clip alag channel se (diversity), `gun` theme default bahar (owner tone rule).
- Word budget: **80 wpm × runtime** (~1,760 for 22 min), narration runtime ka **50-60%**.

## 0b. Project pack (clips + skeleton script)
```bash
python tools/plan_precheck.py <project>        # facts quality: kaun clip kamzor hai + badal
python tools/hot.py <URL>                       # clip ke andar action window (H:MM:SS-H:MM:SS)
python tools/fetch.py --url <URL> --section 1:00 4:47 --out "…\clips\case1_main.mp4"
python tools/project_pack.py "D:\YT videos\Police Chase\videos\02-<theme>"
```
`project_pack.py` banata hai:
- `edit/project_plan.json` — engine ka segment plan (case starts, transitions, montage, credits)
- `script.md` — **exact structure** (`### Chapter N — Place / date`, `[CASE N | src 0:00]`, phir narration paragraphs)
- `script_voice.txt` — wohi paragraphs (voice blocks inhi se bante hain, 1:1)

**Rule:** har paragraph ~85 words; paragraph **kam/zyada mat karo** (VO block = paragraph).

## 1. Footage download (sirf plan ke clips)
Owner approval ke baad, har clip: **h264** (AV1 nahi — Quadro T2000 decode nahi karta), guest cookies,
`-N 16`. Sirf action window (hot.py se) — poori video nahi.
```bash
yt-dlp --cookies <guest_cookies.txt> -f "bv*[vcodec^=avc1][height<=1080]+ba/b" -N 16 \
  --merge-output-format mp4 <URL>
```
Har file check: audio length = video length, 0 decode errors.

## 2. Footage review
- **`python tools/clip_check.py <clip> --out check/case1`** → 2×2 sheet + `check.md` (warnings + tick list).
  **Sheet khud dekho:** doosre channel ka watermark? publisher banner? bystanders/minors?
  Watermark mila to **clip phenko** (crop/blur mana hai).
- **`python tools/clip_facts.py <url> --out <project>`** → `facts_<id>.md`: date, agency, location,
  speed numbers ka **context**, charges, description ke report lines + **credit block draft**.
  Jo "not stated" hai, video mein bhi claim na karo.
- Contact sheet banao (3 frames per clip), **khud dekho**: kya clip mein woh cheez dikh rahi hai jo title kehta hai?
- Intro/outro/map/banner hisse **kaat do**.
- Jo dikh nahi raha: script mein *"not shown in this cut"*, report se outcome.
- Bystanders/minors flag karo (blur list).

## 3. Script
- Cold open (22 s): action pehle, outcome spoiler nahi.
- Har case: setup → radio → outcome → **1-2 line analysis** (decision, na kirdaar ki tareef).
- "alleged" / "charged with" — arrest ≠ guilt.
- Length: 18-25 min video → **1,500-1,800 words**.
- Manager check: facts, tone, "not shown" wording, koi invented speed/route.

## 4. Voice
James (ai33), speed **1.2**, blocks mein split, `manifest.json` (word timings).
```bash
# video 01 ka pattern: 59 blocks → audio/vo/NN.mp3 + manifest.json
```

## 5. Build
```bash
# render SSD par karo (D: 5400rpm HDD hai — contention mein 5 MB/s), final baad mein copy
python studio/build.py <project> --template T01 --plan-only
python studio/build.py <project> --template T01 --still 120 --out "C:\chase-work\<slug>"
python studio/build.py <project> --template T01 --out "C:\chase-work\<slug>"                # 90 s preview
python studio/build.py <project> --template T01 --full --out "C:\chase-work\<slug>"         # owner OK ke baad
# jaldi chahiye (preflight + final blackdetect skip): --fast
```
- NVENC only (`gpu_strict = true`), 1080p30, yuv420p, AAC 48k 192k.
- Loudness: master stage audio-only retries + ek mux → **I -14 LUFS, TP -1.5**.
- Render se pehle `Get-Process ffmpeg` dekho: koi doosra project render kar raha ho to tumhara 3-5x slow hoga.

## 6. QA (do hisse)
| Check | Hadd |
|---|---|
| Length | 18-25 min |
| Loudness | I -14.7 ± 0.5, TP ≤ -1.5 |
| Black frames | 0 |
| Frozen frames | 0 (transition bhi moving footage) |
| Silence > 1.5 s | 0 |
| Chapters | pehla 0:00, video se match |
| Voice overlap | 0 |
| Visual | plates subject ko na dhakein; credits sahi case ke; watermark saaf dikhe |

Fail → fix → dobara naapo. Ek fix round, phir final measurement.

## 7. Package
- **Titles**: "When ..." formula, 40-60 chars, promise pehle 5 lafzon mein, 1-2 CAPS.
- **Thumbnail**: real frame + light gpt-image-2 retouch, hero 40-60%, 1-2 words, 1 red arrow; 320×180 par check.
- **Description**: hook line, chapters 0:00 se, har case ka credit block, sound credits, disclaimer, 3 hashtags, 15 tags.
- **Rights**: reuse basis har case ke liye — "unknown" ho to owner likhit risk approve kare.

## 8. Upload (owner)
Owner upload karta hai. Uske baad: `find_clip.py use <video_id>` (taake dobara suggest na ho), lessons
`docs/LEARNINGS.md` mein.
