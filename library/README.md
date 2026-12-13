# LIBRARY — data ka hissa (kya hai, kya matlab)

## 4 files
| File | Kya | Rows |
|---|---|---|
| `sources.csv` | channels: naam, type (agency / foia / media / compiler / junk), state, use | 1,286 |
| `videos.csv` | har video ka metadata: title, duration, date, views, chase flag | 25,984 |
| `index.csv` | **kaam ki library**: score, tier, tags, analog, dupe — sirf chase + approved channels | 6,405 |
| `competitor_videos.csv` | 7,060 competitor chase/mixed videos (theme lift + analog ke liye) | 7,060 |

Plus: `coverage-report.csv` (kaun kitna de raha hai), `used.json` (tumhara ledger), `theme-lift.json`,
`raw/` (yt-dlp ka cache — git mein nahi), `facts/` (clip_facts ka cache).

## index.csv ke columns (28)
| Column | Matlab |
|---|---|
| `score` (0-100) | views percentile 40 + theme lift 20 + events 15 + duration 10 + channel type 10 + analog 5 |
| `tier` A/B/C/D | quantile: A top 1%, B 6%, C 23%, D baqi |
| `terrain` / `event` / `daynight` | title se tags (highway, rural, city, pit, spike, helicopter, night…) |
| `themes` | sab tags ka union (`\|` se alag) |
| `theme_lift` | is theme ki within-channel lift (4.95x = rural) |
| `analog_title` / `analog_channel` / `analog_views` | "is jaisa competitor video, itne views" |
| `analog_match` | token-IDF match score |
| `suggested_title` | draft title ("When …" formula) — **footage se verify karo** |
| `dupe_of` / `unique` | ek hi chase 2 channels par ho to duplicate mark |
| `state` | agency ka state (channel se) |

## Rules
- **Sirf `use=yes` channels** index mein aate hain (compiler/media/junk kabhi nahi).
- Compilation titles ("Top 10", "… Compilation") skip.
- Duration 120-3600 s (2 min se 1 ghanta).
- Library khud update hoti hai: `python tools/update.py` (verify → backfill → index → dedupe → audit).

## Kabhi na karo
- `index.csv` haath se edit (agli update par chala jayega).
- `used.json` delete (phir wohi clips dobara suggest honge).
- `raw/` git mein daalna (GBs ka cache hai).
