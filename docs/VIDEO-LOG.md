# VIDEO LOG — jo videos ban chuki hain

| # | Slug | Theme | Template | Length | Cases | Narration | QA | Speech | Files |
|---|---|---|---|---|---|---|---|---|---|
| 01 | `01-highway-exits` | highway → dirt/off-road | — (original hand edit, `build_edit.py`) | 19:48 | 5 | 1,687 w · 53% | 8/8 | — | `final` = `edit/full_v3.mp4` |
| 02 | `04-pit-six` | PIT / endgame | **T03 news desk** | **18:08** | 6 | 1,751 w · 51% | **8/8** | **97.9%** | `final.mp4`, `metadata.md`, `script.txt`, `thumbs/` |
| 03 | `09-stolen` | stolen vehicles | **T05 speed HUD** | **18:14** | 6 | 1,747 w · 51% | **8/8** | **98.0%** | `final.mp4`, `metadata.md`, `script.txt`, `thumbs/` |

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

## Sabak (dono videos se)
1. **`--download-sections` unreliable** — 32 s de deta hai. Full download + NVENC cut karo (`get_clips.py`).
2. **YouTube bot-check**: `--extractor-args youtube:player_client=web_embedded` + `-N 48-60` chalta hai.
3. **Loudness gate**: engine ka gain loop oscillate karta tha → ab har pass par `alimiter=limit=0.82` (fix ho gaya).
4. **0-byte mp3** (ai33 timeout) render tod deta hai → `voice.py` ab size check karke dobara TTS karta hai.
5. **`project_pack --minutes`** se video length VO ke hisaab se set karo (18-25 band, 50-60% narration).
6. **Named channels** `Pursuit 101 Pursuit 101` type duplicates 630 channels mein thay — saaf ho gaye.
