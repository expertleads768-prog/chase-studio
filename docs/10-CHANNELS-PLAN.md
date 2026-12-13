# 10-CHANNEL PLAN — police chase content par 10 channels

> Base: ustad ka court-studio model (1 library → many channels), bodycam ke 10-channel matrix ka tareeqa,
> aur hamara `chase-studio` (6,405 clips, 12 templates, 12 thumbnail styles, 30 tools).

## 1. Model (ek library, 10 channels)

```
chase-studio/library (6,405 clips, 450 A/B)
        │
        ├── channel 01 ── theme lane ── template ── voice ── thumbnail style
        ├── channel 02 ── …
        └── channel 10 ── …
                  │
        shared used.json  (ek clip kisi bhi channel par dobara nahi)
```

**Har channel ka faisla 5 cheezon se hota hai:**
1. **Theme lane** — library se kaunse clips (tags filter)
2. **Editing template** — T01-T12
3. **Voice** — ai33 (James + 9 aur)
4. **Thumbnail style** — hamare 12 layouts + gpt-image-2 retouch
5. **Competitor set** — 2-3 channels jinke home page se style seekhi jayegi

## 2. Master matrix (10 channels)

| # | Channel (suggested) | Theme lane (library filter) | Template | Voice (ai33) | Len | Thumbnail style | Competitor to study |
|---|---|---|---|---|---|---|---|
| 01 | **Pursuit Vector** | `pit` + `highway` | T05 speed HUD | James (locked) | 18-22 | `05-number` (speed) | Backup Requested, Blueflash |
| 02 | **Dust & Diesel** | `rural` + `crash` | T07 cinema bars | Brian | 18-22 | `04-pill` | Alta Persecucion, Knox Moto |
| 03 | **Spike Response** | `spike` | T01 classic | George | 16-20 | `05-number` (spiked) | MOST WANTED US |
| 04 | **Stolen Plate** | `stolen` | T06 split rail | Liam | 16-20 | `06-band` | Most Dangerous |
| 05 | **Two Wheels Down** | `motorcycle` | T11 timeline | Chris | 15-18 | `01-hero-left` | Knox Moto |
| 06 | **Air Unit** | `helicopter` + `night` | T10 AIR UNIT | Roger | 15-20 | `03-top-line` | MN Pursuits |
| 07 | **Wrong Way** | `wrongway` | T03 news desk | Eric | 15-18 | `09-circle` | COP PURSUITS |
| 08 | **County Line** | `multi` + `city` | T09 map route | Callum | 16-20 | `02-hero-right` | Police Chase Zone |
| 09 | **Bail Out** | `foot` + `gun` (no gore) | T12 debrief | Sarah | 15-18 | `08-stack-left` | Police Chase Zone |
| 10 | **Night Shift** | `night` + `city` | T08 night mode | Adam | 16-20 | `07-outline` | Blueflash |

> Handle sirf suggest hain — owner khud claim karega (jaise bodycam matrix mein hai).

## 3. Har video ka workflow (13 step, ~4-6 ghante wall clock)

| # | Step | Tool | Kaun |
|---|---|---|---|
| 1 | Lane se 6 clips chuno | `find_clip.py suggest --theme <lane>` | main |
| 2 | Facts check + weak clip swap | `plan_precheck.py` | main |
| 3 | Action window | `plan_hot.py` | main |
| 4 | Download + NVENC cut | `get_clips.py --connections 48` | main |
| 5 | Facts (report se) | `clip_facts.py` | main |
| 6 | Narration (1,650-1,800 w) | main (facts se) | main |
| 7 | Voice | `voice.py` (per-channel voice) | main |
| 8 | Plan pack (length + chapters) | `project_pack.py --minutes 18.5` | main |
| 9 | Render | `build.py --template <T> --full --out C:\chase-work` | main |
| 10 | QA | `qa.py` + `speech_check.py` | main |
| 11 | Thumbnail: real frame → gpt-image-2 light retouch → typography | `thumb.py` + `image-gen` + `thumb_styles.py` | main |
| 12 | Metadata (titles/chapters/credits/tags) | main | main |
| 13 | **Review + upload** | — | **owner** |

## 4. Hafta ka rhythm

- **Har channel = hafta mein 1 video** → 10 videos/week
- Batch: **Mon-Tue** plan + download (10 channels × 6 clips = 60 clips), **Wed-Thu** script/voice, **Fri** render (serial, ~6 min each = 1 ghanta), **Sat** thumbnails + metadata, **Sun** owner review
- Shared `used.json` — koi clip 2 channels par nahi

## 5. Supply ka hisaab (asli constraint)

```
10 channels × 1 video/week × 6 clips = 60 clips/week
A/B pool 450            → 7.5 hafte
A/B + C (450+1,488)     → 32 hafte
Kul 6,405               → ~2 saal
```
**7.5 hafte baad A/B khatam** → tab tak library barhani hogi:
- aur channels discover (ego-browser, ~1 ghanta / 100 channels)
- competitor corpus 7,060 → 28,867 (analog better)

## 6. Phases

**Phase 0 — setup (1 din, main)**
1. `channels.json` — 10 channels ka registry (lane, template, voice, thumbnail style, cadence)
2. Per-channel **competitor sheet** — 3 competitors ka top 20 videos, titles, views, thumbnails → `niche/channels/<ch>/STYLE.md`
3. Voice test — 10 voices ka 1-1 sample (owner sun kar approve kare)
4. Thumbnail pipeline test — 1 real frame → gpt-image-2 retouch → typography (owner dekhe)

**Phase 1 — pilot (2 channels, 2 videos each)** — 1 hafte
- Ch 01 (PIT) aur Ch 03 (Spike) — dono ke 2-2 videos
- Owner review → jo galat ho woh rule ban kar docs mein jaye

**Phase 2 — scale (10 channels)** — hafte 2 se
- 10 videos/week, shared library, serial renders

## 7. Thumbnail pipeline (gpt-image-2, jaise competitors)

```
final.mp4 → thumb.py frames (sharpness+daylight) → best 2 frames
   → image-gen skill (local model-router proxy, gpt-image-2):
        "light retouch only: sharpen, lift shadows, keep real footage look — no new objects"
   → thumb_styles.py make --style <per-channel style> --text "<1-2 words>" --arrow-at x,y
   → 320×180 par check (text padhna chahiye)
```
Rules: koi fake scene nahi (owner ka rule), real frame hi, text wahi jo video mein ho.

## 8. Owner se 4 faisle (start se pehle)
1. **10 channel names/handles** — main suggest karunga, claim tum karoge
2. **Voices** — 10 samples sun kar approve
3. **Rights** — "not stated by uploader" par tumhara faisla (video 01 abhi hold par hai)
4. **Cadence** — 10/week ya shuru mein 4-5/week

## 9. Kya main abhi kar sakta hoon (bina tumhare)
- `channels.json` + 10 competitor sheets + 10 voice samples + 1 thumbnail pipeline test
- Phir Ch 01 aur 03 ke 4 pilot videos
