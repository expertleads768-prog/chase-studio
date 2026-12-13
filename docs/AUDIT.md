# AUDIT — 13 Dec 2026 (rules ke khilaf kuch bacha hai?)

`python tools/audit.py` chalaya gaya. 6 checks, har ek CLAUDE.md §4 ke HARD rules se.

## Nateeja: **CLEAN** (6/6 OK)

| Check | Nateeja |
|---|---|
| index mein compiler/media/junk channel | ✅ 0 |
| sources mein use=yes par banned type | ✅ 0 |
| TV-news naam wale use=yes | ✅ 0 |
| newsy/compilation titles | ✅ 0 |
| duplicate video_id | ✅ 0 |
| plans mein banned channel ka clip | ✅ 0 |

## Jo mila aur theek hua (is audit ne 3 cheezein pakdeen)

### 1. `PoliceChaseZone` — compiler, library mein ghusa hua tha (263 videos)
Naam bina space ka tha (`PoliceChaseZone`), hamara regex `police chase zone` likhta tha → match nahi hua,
aur woh **foia** ban kar backfill ho gaya. 82 videos ka **same title** ("Tragic! Police Dashcam Moments…").
**Fix:** `is_compiler()` ab squashed naam par bhi match karta hai. Index se 251 clips nikle.

### 2. `Police Сhase` — homoglyph copy channel (Cyrillic "С")
Naam mein Cyrillic `С` tha (normal Latin `C` jaisa dikhta hai) — copy networks ka classic trick.
1,696 videos backfill ho gayi thin, 478 chase clips index mein aa gayi thin, views 138-1,000 (yani views bhi
asli nahi). **Fix:** `has_homoglyph()` → type `unknown` → `use=review` (auto use nahi), aur index ab sirf
**use=yes** channels ki clips leta hai. 478 clips nikle.

### 3. Compilation titles (22 clips)
"Pit Maneuver (Compilation)", "Pursuit Compilation 2026" — doosron ki footage ka jod, ek incident nahi.
**Fix:** `COMPILATION_TITLE` regex → index skip.

## Library ka asar
| | Audit se pehle | Ab |
|---|---|---|
| Usable clips | 6,908 | **6,405** |
| A/B | 488 | **450** |
| Channels | 121 | **119** |
| Duplicates | 3 | 3 (cross-channel) |

**479 clips nikalna = faida, nuqsan nahi.** Woh clips ya compiler ki thin, ya copy-network ki, ya compilation —
yani bilkul wohi cheezein jinki wajah se COPCAM (181K subs) aur DashCam Files (193K) wipe hue:
"reused footage with little change" aur doosron ka watermark.

## Dobara chalane ka tareeqa
```bash
python tools/update.py            # verify → backfill → index → dedupe → coverage
python tools/audit.py             # CLEAN aana chahiye
```
`update.py` mein dedupe aur audit dono jud gaye hain — agar kabhi koi channel ghalat classify ho,
agli update par audit `!!` dikha dega.
