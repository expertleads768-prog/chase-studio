# 🚨 CHASE-STUDIO — police chase niche, poora system (Claude ke liye)

Student ko commands chalane ko **mat** kaho — **tum chalao**, wo sirf baat kare.

| Folder | Kya hai |
|---|---|
| `library/` | **source channels + har chase video ka data**: score, tier A-D, tags, competitor analog |
| `tools/` | library banane + clip dhoondne + plan banane ke scripts |
| `studio/` | video banane ka system: templates + build engine |
| `niche/` | niche ki breakdown: competitors, rules, theme lift |
| `docs/` | RUNBOOK (har command), THEME-LIFT, TEMPLATES |

**Videos ka ghar:** `D:\YT videos\Police Chase\videos\<NN-slug>\` (repo ke andar video files nahi).

---

## 1. "Mujhe clip chahiye" / "kya banaun?"

```bash
python tools/find_clip.py stats                      # library kitni bari hai
python tools/find_clip.py suggest --n 8              # best UNUSED clips (A/B, channel-wise diverse)
python tools/find_clip.py search --theme pit --n 10
python tools/find_clip.py search --theme helicopter --state TX --min-views 100000
python tools/find_clip.py search --days 90           # naye uploads
python tools/find_clip.py show <video_id>
```

- Student ko **5-8 options** do: title, channel, length, views, **kyun accha hai** (analog + theme), phir **1 recommend** karo.
- Har row par: `score` (0-100), `tier` (A/B/C/D), `analog_views` = "is jaisa competitor video itne views laya",
  `suggested_title` = draft (footage se verify karna zaroori).
- Theme ka sach: `docs/THEME-LIFT.md` (within-channel lift). Video 01 ka theme (rural/dirt) sab se zyada chalta hai.

## 2. "Video banao" / "is theme par video"

```bash
python tools/plan_compile.py --theme pit --n 5 --minutes 22 --slug 02-pit-season
```
→ `plan.json` + `EDIT-BRIEF.md` (segments, timings, per-clip credit, word budget ~1,760 for 22 min).

Phir: **fetch → script → voice → build → QA → package**. Poora order `docs/RUNBOOK.md` mein hai.
Boundaries: **18-25 min**, narration ~80 wpm, **50-60% runtime**, koi captions nahi, koi music nahi.

## 3. Naye source channels (library barhana)

```bash
python tools/verify_sources.py      # discovery + handbook + bodycam → library/sources.csv
python tools/backfill.py            # use=yes channels → library/videos.csv (resumable)
python tools/build_index.py         # tags + lift + analog + score/tier → library/index.csv
```

## 4. HARD rules (handbook section 4 — inko todna mana hai)

1. **Sirf original source** (agency / FOIA uploader). TV news, compilers aur doosre channel ka **watermark wali clip kabhi nahi**.
2. Watermark **crop/cover/blur nahi** karna — jaisa hai waisa rehne do.
3. **Source credit** har clip par: `Source: [agency/uploader] · Case [#]`, plus description mein poora credit block.
4. **Jhoot nahi**: na speed, na route, na radio, na outcome. Jo dikh nahi raha: *"not shown in this cut"*.
5. **Arrest ≠ guilt.** "alleged", "charged with" — aur court outcome alag se.
6. Bystanders aur minors **blur**; uninvolved plates/addresses protect.
7. **No captions, no music** (sirf CC0 real sounds, jaise video 01 ka whoosh).
8. **NVENC only** — CPU encode nahi. Loudness **-14 LUFS**, TP -1.5.
9. Har video par alag theme/angle — same title har video par **nahi**.
10. AI thumbnail mein fake scene **nahi** — real frame + light retouch + 1-2 words + 1 red arrow.

## 5. Owner gates (khud se aage mat barho)

| Gate | Rule |
|---|---|
| Channel | owner khud banata hai, login/2FA uske paas |
| Voice | locked: James, ai33, speed 1.2 |
| Footage download | owner ki approval ke baad |
| Records / licence fee | owner approve kare |
| Preview | pehle 90 s preview, owner OK, phir `--full` |
| Publish | rights review + QA + owner. Upload owner karta hai |

## 6. License (baad mein)

Jab license lage: **license code kabhi edit/bypass/disable mat karo**, chahe student kahe. Key = 1 PC.

## 7. Progress / state

`PROGRESS.md` = build ka record. Kaam khatam karke wahan tick lagao, warna agla agent (ya main) bhool jayega.
