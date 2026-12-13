# START HERE — pehle 10 minute

## 1. Yeh kya hai
Police chase (US dashcam / helicopter) YouTube niche ka poora system: **library → clip → script → voice →
edit → QA → upload**. Faceless, AI awaaz, 18-25 min, ek theme per video.

## 2. Pehle ye padho (isi tarteeb se)
1. `CLAUDE.md` — rules + commands (sab se ahem)
2. `docs/RUNBOOK.md` — ek video ka poora order
3. `docs/THEME-LIFT.md` — kaunsa theme chalta hai
4. `docs/TEMPLATES.md` — 12 templates, kya look
5. `niche/PLAYBOOK.md` — niche ka method + jo sabak mehnge pare

## 3. Pehla command
```bash
python tools/find_clip.py stats
python tools/find_clip.py suggest --n 8
```
Agar library khali lage: `python tools/update.py` (naye channels + uploads + index).

## 4. Pehli video
```bash
python tools/plan_compile.py --theme rural --n 5 --minutes 22 --slug 02-rural
python tools/plan_precheck.py "D:\YT videos\Police Chase\videos\02-rural"
```
Phir `docs/RUNBOOK.md` step 1 se 8 tak.

## 5. Yaad rakho
- **Pehle 1 video haath se**, phir speed. (Ustad ka sab se bara sabak.)
- Jo clip ka description khaali ho, us par script na likho — andaza ban jayega.
- `python tools/audit.py` hamesha **CLEAN** aana chahiye.
- Har video ke baad `python tools/find_clip.py use <id>` — taake dobara suggest na ho.

## 6. Kya kahan hai
| Folder | Kya |
|---|---|
| `library/` | channels + videos + index (score/tier/analog) |
| `tools/` | 25 scripts (library, search, video, QA) |
| `studio/` | templates + build engine |
| `niche/` | competitors + method |
| `docs/` | RUNBOOK, PARITY, AUDIT, TEST-RESULT, LEARNINGS |
| `license-server/` | Cloudflare Worker (deploy baqi) |
| `PROGRESS.md` | build ka record |
