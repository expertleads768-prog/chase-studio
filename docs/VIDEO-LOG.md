# VIDEO LOG — jo videos ban chuki hain

| # | Slug | Theme | Template | Length | Cases | Narration | QA | Speech | Files |
|---|---|---|---|---|---|---|---|---|---|
| 01 | `01-highway-exits` | highway → dirt/off-road | — (original hand edit, `build_edit.py`) | 19:48 | 5 | 1,687 w · 53% | 8/8 | — | `final` = `edit/full_v3.mp4` |
| 02 | `04-pit-six` | PIT / endgame | **T03 news desk** | **18:08** | 6 | 1,751 w · 51% | **8/8** | **97.9%** | `final.mp4`, `metadata.md`, `script.txt`, `thumbs/` |
| 03 | `09-stolen` | stolen vehicles | **T05 speed HUD** | **18:14** | 6 | 1,747 w · 51% | **8/8** | **98.0%** | `final.mp4`, `metadata.md`, `script.txt`, `thumbs/` |
| 04 | `11-spike` | spike strip / TVI | **T01 classic dashcam** | **18:11** | 6 | 1,681 w · 52% | **8/8** | **97.3%** | `final.mp4`, `metadata.md`, `script.txt`, `thumbs/` |
| 05 | 12-ch01-pilot | PIT / highway (channel 01) | **T05 speed HUD** | **19:20** | 6 | 1,998 w · 54% | **8/8** | **98.1%** | inal.mp4, metadata.md, script.txt, 	humbs/ |

Sab `D:\YT videos\Police Chase\videos\<slug>\` mein.

## Har video ka production record (02-03)

| Step | Video 02 | Video 03 |
|---|---|---|
| Plan | `plan_compile --theme pit --n 6 --minutes 23` | `plan_compile --theme stolen --n 6` |
| Precheck | 2 clips swap (facts < 2) | 2 clips swap |
| Windows | `plan_hot --len 300` | same |
| Download | `get_clips --connections 24-60` (web_embedded client) | same |
| Facts | `clip_facts` × 6 | × 6 |
| Narration | 34 blocks | 46 blocks |
| Voice | ai33 James 1.2 · 558 s | 560 s |
| Pack | `project_pack --narration --minutes 18.5` | `--minutes 18.6` |
| Render | ~13 min NVENC | ~15 min (2 attempts) |
| QA | 8/8 · −14.8 LUFS | 8/8 · −14.2 LUFS |
| Speech | 97.9% | 98.0% |

## Render speed — asli numbers (13 Dec, video 04)

| Stage | Waqt | Note |
|---|---|---|
| preflight (black/freeze per segment) | 99 s | `--fast` se skip |
| segment renders (NVENC) | 196 s | ~11 s per segment |
| **master (loudness)** | **752 s** | har retry poora 1.3 GB video copy karta tha |
| final QA | 73 s | `--fast` se skip |
| **total** | **1141 s** | |

**Fix ke baad:** master ab audio-only retries + ek mux → 90 s preview par **15.6 s** (pehle ~60-90 s),
full video par ~1-2 min expected.

**GPU:** NVENC 60 s clip = 6.05 s (~10x realtime) vs CPU x264 veryfast 3.5x — GPU use ho rahi hai.

**Machine contention:** jab 5-9 ffmpeg (Bodycam, NFL, Twitch, Judge) saath chal rahe hon to sab 3-5x slow.
Akele chalne par 90 s preview 45 s mein banta hai.

**Disk:** D: = 5400rpm SMR HDD (contention mein 5 MB/s), C: = NVMe SSD (~580 MB/s).
Is liye: `--out "C:\chase-work\<slug>"` use karo, final baad mein D: par copy karo.

## Sabak (dono videos se)
1. **`--download-sections` unreliable** — 32 s de deta hai. Full download + NVENC cut karo (`get_clips.py`).
2. **YouTube bot-check**: `--extractor-args youtube:player_client=web_embedded` + `-N 48-60` chalta hai.
3. **Loudness gate**: engine ka gain loop oscillate karta tha → ab har pass par `alimiter=limit=0.82` (fix ho gaya).
4. **0-byte mp3** (ai33 timeout) render tod deta hai → `voice.py` ab size check karke dobara TTS karta hai.
5. **`project_pack --minutes`** se video length VO ke hisaab se set karo (18-25 band, 50-60% narration).
6. **Named channels** `Pursuit 101 Pursuit 101` type duplicates 630 channels mein thay — saaf ho gaye.
