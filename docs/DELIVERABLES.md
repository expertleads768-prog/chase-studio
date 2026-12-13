# DELIVERABLES — jo bana, kahan hai

Sab kuch `D:\YT videos\Police Chase\videos\<slug>\` mein. Har folder mein: `final.mp4`, `metadata.md`,
`script.txt`, `thumbs/` (3 options), `plan.json`, `facts_*.md`.

## Videos

| # | Folder | Length | QA | Speech | Template | Theme | Upload status |
|---|---|---|---|---|---|---|---|
| 01 | `01-highway-exits` (`edit/full_v3.mp4`) | 19:48 | 8/8 | — | original hand edit | highway → dirt | **hold** (rights review) |
| 02 | `04-pit-six` | 18:06 | **8/8** | 97.9% | T03 news desk | PIT / endgame | ready for review |
| 03 | `09-stolen` | 18:12 | **8/8** | 98.0% | T05 speed HUD | stolen vehicles | ready for review |
| 04 | `11-spike` | 18:12 | **8/8** | 97.3% | T01 classic dashcam | spike strip / TVI | ready for review |

Titles, chapters, credit blocks, tags, disclaimer — har video ke `metadata.md` mein (5 titles each).

## Thumbnails
| Video | Options |
|---|---|
| 02 | `No Way Out` · `Spiked` · `Stolen / Won't Stop` |
| 03 | `Stolen / And Running` · `Pit Failed` · `Stolen Audi` |
| 04 | `On The Rims` · `Spiked` · `Spike Then TVI` |

## Tumhare 4 kaam har video par
1. **Dekho** (18 min) — tone, pace, narration
2. **Rights review** — har case "not stated by uploader" hai
3. **Thumbnail** chuno
4. **Upload** + `python tools/find_clip.py use <id>` (clips already marked)

## System
`D:\Main Pipeline\Claude\chase-studio` — library 6,405 clips (450 A/B), 30 tools, 12 templates,
16 docs (`RUNBOOK`, `VIDEO-LOG`, `LEARNINGS`, `PARITY`, `AUDIT`, `TEMPLATES`…).
