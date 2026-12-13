# PLAYBOOK — police chase niche (method, ustad ke tareeqe par)

## 0. Teen inputs (har niche ke liye)
| # | Kya | Yahan |
|---|---|---|
| 1 | Original source channels | `library/sources.csv` (agency + FOIA) — 422 use=yes |
| 2 | Competitor channels | `niche/COMPETITORS.md` (20 channels, views, style) |
| 3 | Editing style | video 01 (`videos/01-highway-exits/edit/`) + `CHANNEL_MASTER.md` |

**Sabak:** source aur competitor **kabhi mix nahi**. Competitor sirf research; footage hamesha original source se.

## 1. Format (locked)
- 5-8 asli chases, ek theme, 18-25 min, faceless, AI narration (James 1.2), **no captions, no music**.
- Har clip par credit: `Source: [agency/uploader] · Case [#]`; description mein poora block.
- Hum add karte hain: cold open, chapter cards, NEXT / MINUTES LATER, "not shown" labels,
  radio ke LET PLAY moments, end comparison.

## 2. Library ka asal kaam
Chhanni, godown nahi: 10,000 videos mein se **0.5-7%** he kaam ke hain (tier A/B).
`build_index.py` wohi karta hai — score + tier + analog.

- **Tier**: A top 1%, B 6%, C 23%, D baqi (score = views percentile 40 + theme lift 20 + events 15 +
  duration 10 + channel type 10 + analog 5).
- **Analog**: "is jaisa competitor video X views laya" — 7,060 chase/mixed competitor videos se token match.
- **Lift**: within-channel comparison (ek channel ke andar theme wali videos vs baqi) — channel size ka asar khatam.

## 3. Theme ka sach (docs/THEME-LIFT.md)
| Theme | Lift | Faisla |
|---|---|---|
| rural / dirt / field | **4.95x** | sab se zyada chalta hai (video 01 ka theme) |
| pit | 1.44x | chase karo |
| crash | 1.23x | chase karo |
| highway / city | 1.16x | theek |
| motorcycle | 1.09x | theek |
| stolen / night | ~1.0x | theek |
| gun / armed | 0.95x | tone kharab + kam views — default bahar |

> Lift sample par mabni hai (9 themes, 4+ channels). Jab library bari ho, yeh dobara chalao.

## 4. Hook + title + thumbnail (video 01 ke baad locked)
- **Hook**: action ka pehla 20 s, outcome nahi batate. "The pickup disappears into dust."
- **Title**: "When ..." formula. Misal: *They Left the Highway. The Chase Got Harder.*
- **Thumbnail**: real frame (hero vehicle 40-60%), daylight, 1-2 bade lafz, ek red arrow.
  AI "recreate" **nahi** (owner ne reject kiya) — sirf light retouch.

## 5. Quality bar (jo video 01 mein pass hua)
19:48 · -14.7 LUFS · TP -1.5 · 0 black · 0 frozen · 0 silence · 7 chapters · 59 voice blocks
(631 s = 53% runtime) · 12 LET PLAY windows · 5 CC0 whoosh.

## 6. Sabak (jo mehnga para)
1. Chapter times ≠ scene times — jo dekha nahi, uski dawa nahi.
2. Publisher banners = cut (crop nahi).
3. Frozen hold 20 s = video mar jati hai; transitions moving footage se.
4. Transition credit **agla** case batata hai, pichla nahi (v3 ka bug).
5. "8-10 min" default kabhi nahi — length hearing/footage se.
6. Ek hi title har video par = copy network = channel wipe.
