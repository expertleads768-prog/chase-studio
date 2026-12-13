# TEST ON A NEW PC — paste prompt + acceptance checks

> **13 Dec 2026: ye poora test isi machine par khud chala liya gaya — 20/20 pass, 0 fail.**
> Nateeja: `docs/TEST-RESULT.md`. Naye PC par sirf dobara verify karna hai.

> Naye PC par repo clone karke Claude ko yeh paste karo. Har step ka **PASS number** diya hai —
> jo match na kare, wahi toota hai.

## Paste prompt (Claude ke liye)
```
Repo: D:\Main Pipeline\Claude\chase-studio (ya jahan clone kiya).
1. studio/docs/SETUP.md ke checks chalao aur output dikhao.
2. python tools/find_clip.py stats — library load ho rahi hai?
3. python tools/update.py --index-only — index ban raha hai?
4. python tools/hot.py "D:\YT videos\Police Chase\videos\01-highway-exits\clips\case2_setup.mp4" --win 60
5. python tools/voice.py --test "Chase test." --edge
6. python tools/thumb.py frames <koi clip> --n 6  →  phir sheet →  image KHUD dekho
7. python tools/fetch.py --local <raw mp4> --section 1:00 1:10 --out tmp/cut.mp4
8. python studio/build.py "D:\YT videos\Police Chase\videos\01-highway-exits" --template T01 --plan-only
Har step ka nateeja table mein likho: PASS/FAIL + number. FAIL ho to SETUP.md ka "Na ho to" section.
Koi cheez "probably theek hai" mat likho — chala kar dikhao.
```

## Acceptance numbers (video 01 baseline)
| # | Check | PASS |
|---|---|---|
| 1 | python | 3.10+ |
| 2 | ffmpeg | `h264_nvenc` + `ass` filter dono |
| 3 | yt-dlp | latest, `--flat-playlist` chalta hai |
| 4 | index | rows > 2,000, tiers A/B/C/D charon maujood |
| 5 | hot | koi window milta hai (0 nahi) |
| 6 | voice (edge) | mp3 bane, duration > 1 s |
| 7 | thumb frames | 6 frames + `frames.json` |
| 8 | thumb make | 1920×1080 jpg, text clip nahi hota |
| 9 | fetch local | NVENC cut, audio+video dono |
| 10 | build --plan-only | timeline print, 0 crash |
| 11 | loudness (jab render ho) | I -14.7 ±0.5, TP ≤ -1.5 |
| 12 | QA | 0 black, 0 frozen, 0 silence > 1.5 s |

## "Khud dekho" rule
Steps 6 aur 9 ke baad **image/video khud dekho**. Numbers theek hote hue bhi frame galat ho sakta hai
(crop, plate position, watermark dhakna) — yeh sirf aankh pakadti hai.
