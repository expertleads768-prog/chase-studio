#!/usr/bin/env python3
"""channel_docs — har channel ke liye niche/channels/<id>-<slug>/STYLE.md banao.

  python tools/channel_docs.py            # sab banao (jo na hon)
  python tools/channel_docs.py --force

STYLE.md = us channel ka "home page training" brief: kaunse competitors, kya copy karna hai,
kaunsa template/voice/thumbnail, length, titles ka formula, quality bar.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

# channel id -> competitors (hamare niche/COMPETITORS.md se) + unse kya seekhna hai
COMP = {
    '01': [('Backup Requested', '88 wpm, chapters, cold open on action, 8 source links'),
           ('Blueflash Pursuit', 'on-screen Source credit, speed gauge, safest packaging')],
    '02': [('Alta Persecucion', 'short dramatic lines between long raw action, real enhanced thumbs'),
           ('Knox Moto', 'single subgenre focus, host-style intro, 80 wpm')],
    '03': [('MOST WANTED US', 'story + jokes, 92 wpm, 40 min — angle titles'),
           ('Most Dangerous', 'hook montage, narrated case, radio, outcome')],
    '04': [('Most Dangerous', 'theme angle titles beat copy titles'),
           ('COP PURSUITS', 'hook line → date + place')],
    '05': [('Knox Moto', 'own watermark, State Patrol helicopter FLIR, 4.15M views')],
    '06': [('MN Pursuits', 'helicopter FLIR, own records requests')],
    '07': [('Police Chase Zone', 'ranking / analysis angle')],
    '08': [('Police Chase Zone', 'top-N structure'), ('Chase Cam Pursuits', 'what NOT to do (same title)')],
    '09': [('Police Chase Zone', 'analysis of decisions'), ('Most Dangerous', 'outcome + radio')],
    '10': [('Blueflash Pursuit', 'clean packaging, safety ticker'), ('MN Pursuits', 'night FLIR')],
}

TPL = """# {id} · {name} — channel style brief

**Handle (suggested):** `{handle}`  ·  **Status:** {status} — {note}
**Lane (library themes):** {lane}  ·  **Template:** `{template}`  ·  **Voice:** {voice}
**Thumbnail style:** `{thumb}`  ·  **Length:** {minutes} min

## Competitors (inhein home page par train karo)
{comps}

## Kya copy karna hai (method, unka content nahi)
- **Titles:** "When …" formula, 40-60 chars, promise pehle 5 lafzon mein — `studio/docs/TITLES-SEO.md`
- **Thumbnails:** real frame + 1-2 bade lafz + ek red arrow (style `{thumb}`) — `docs/thumb-styles/`
- **Pacing:** narration ~80 wpm, 50-60% runtime, LET PLAY windows action par
- **Credits:** har clip par source credit + description mein poora block

## Quality bar (video 02-04 se)
18-25 min · QA 8/8 · speech overlap >95% · −14 LUFS · 0 black/freeze

## Lane rules
- Sirf `{lane}` tags wale clips (library filter)
- 5-6 cases per video, har case alag channel se
- `gun` clips sirf bina gore/respectful framing

## Supply
{ab} A/B clips ≈ {weeks} hafte (1 video/hafta @ 6 clips)
"""


def comp_block(comps):
    return '\n'.join(f'{i+1}. **{n}** — {why}' for i, (n, why) in enumerate(comps)) or '1. (koi nahi)'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    chans = json.load(open(os.path.join(C.ROOT, 'channels.json'), encoding='utf-8'))
    rows = [r for r in C.load_csv(C.INDEX) if r.get('unique', '1') != '0']
    made = 0
    for ch in chans:
        sel = [r for r in rows if any(t in (r['themes'] or '').split('|') for t in ch['lane'])]
        ab = len([r for r in sel if r['tier'] in ('A', 'B')])
        d = os.path.join(C.NICHE, 'channels', f"{ch['id']}-{re.sub(r'[^a-z0-9]+','-',ch['name'].lower()).strip('-')}")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, 'STYLE.md')
        if os.path.exists(p) and not a.force:
            continue
        open(p, 'w', encoding='utf-8').write(TPL.format(
            id=ch['id'], name=ch['name'], handle=ch['handle'], status=ch['status'], note=ch['note'],
            lane=' / '.join(ch['lane']), template=ch['template'], voice=ch['voice'], thumb=ch['thumb'],
            minutes=ch['minutes'], comps=comp_block(COMP.get(ch['id'], [])), ab=ab, weeks=round(ab / 6, 1)))
        made += 1
    print(f'{made} STYLE.md banayi')
    return 0


if __name__ == '__main__':
    sys.exit(main())
