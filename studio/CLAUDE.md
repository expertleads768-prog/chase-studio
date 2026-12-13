# STUDIO — video banane ka hissa (Claude ke liye)

Root `CLAUDE.md` ka yeh hissa sirf **video banane** ke baare mein hai. Student ko commands chalane ko
mat kaho — tum chalao.

## Ek video ka order (5 step)
```
plan.json ─▶ clips/ ─▶ script.md + script_voice.txt ─▶ audio/vo/ ─▶ studio/build.py ─▶ FINAL.mp4
```

1. **Plan** — `tools/plan_compile.py --theme <t> --n 5 --minutes 22 --slug NN-<slug>`
   → `videos/NN-<slug>/plan.json` + `EDIT-BRIEF.md`. Clips 5-8, har ek alag channel, `gun` default bahar.
2. **Precheck + footage**
   - `tools/plan_precheck.py <project>` — jis clip ka description khaali ho (facts < 2), usay badlo.
   - `tools/hot.py <URL>` → action window, phir `tools/fetch.py --section A B` (NVENC, h264).
   - `tools/clip_check.py <clip>` → sheet **khud dekho** (doosre channel ka watermark? banner?).
3. **Script** — `tools/project_pack.py <project>` se `script.md` + `script_voice.txt` skeleton.
   Har paragraph = ek VO block (~85 words). Facts sirf `facts_<id>.md` / report se. Jo dikha nahi:
   *"not shown in this cut"*. Arrest ≠ guilt. `tools/script_check.py` se gate.
4. **Voice** — `tools/voice.py <project>` (ai33 James, speed 1.2). Cache hota hai; `NN.mp3` + `manifest.json`.
5. **Build + QA**
   ```bash
   python studio/build.py <project> --template T03 --still 120   # 1 frame dekho
   python studio/build.py <project> --template T03                # 90 s preview
   python studio/build.py <project> --template T03 --full         # owner OK ke baad
   python tools/qa.py <final.mp4> --manifest <project>/audio/vo/manifest.json
   ```

## Template chunna
| Theme | Template |
|---|---|
| rural / dirt | T01, T07 (cinema), T10 |
| PIT / action | T05 (HUD), T11 (timeline) |
| helicopter | T10 (AIR UNIT) |
| multiple states | T03 (news desk), T09 (route) |
| debrief / analysis | T06 (rail), T12 (debrief) |

Har template ka `preview.jpg` hai — student ko dikhao, woh chune.

## Hard rules (root CLAUDE.md §4 se)
- Source credit har clip par: `Source: [channel] · Case [n]`.
- Watermark kabhi crop/cover/blur nahi.
- No captions, no music (sirf CC0 real sounds).
- NVENC only; loudness **-14 LUFS, TP -1.5**.
- Speed/route/outcome sirf verified report/telemetry se.
- Ek hi title har video par nahi.

## Owner gates
Download approval → preview dekhna → `--full` → upload. In teeno par ruk kar owner se confirm karo.

## Files jo banate hain
| File | Kya |
|---|---|
| `plan.json` | clips, segments, timings, word budget |
| `edit/project_plan.json` | engine ka plan (project_pack banata hai) |
| `script.md` | cued script (`### Chapter N` + `[CASE n \| src]`) |
| `script_voice.txt` | sirf narration paragraphs (= VO blocks) |
| `audio/vo/NN.mp3` + `manifest.json` | voice blocks + word timings |
| `studio/runs/<project>/<T>/` | renders (video folder ko chhedte nahi) |
