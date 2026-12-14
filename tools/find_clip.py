#!/usr/bin/env python3
"""find_clip — chase library ka search engine (ustad ke find_case.py ka chase version).

  python tools/find_clip.py stats
  python tools/find_clip.py themes                          # theme lift table
  python tools/find_clip.py suggest --n 8                   # sab se achay unused clips (niche-weighted)
  python tools/find_clip.py search --theme pit --n 10
  python tools/find_clip.py search --theme helicopter --state TX --min-views 100000
  python tools/find_clip.py search --text "spike" --tier AB --n 10
  python tools/find_clip.py search --days 90                # naye clips
  python tools/find_clip.py show <video_id>
  python tools/find_clip.py use <video_id>                  # bana li — dobara suggest nahi

Har result: score, tier, views, "is jaisa competitor video X views", duration, URL.
"""
import argparse, json, os, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

# niche weights (handbook section 2: theme angle > copy title; ranking/analysis > raw dump)
WEIGHT = {'pit': 1.35, 'helicopter': 1.30, 'motorcycle': 1.25, 'spike': 1.20, 'truck': 1.15,
          'wrongway': 1.15, 'multi': 1.10, 'rural': 1.10, 'crash': 1.05, 'foot': 1.0,
          'gun': 0.9, 'night': 0.95, 'city': 1.0, 'highway': 1.0, 'stolen': 1.0, 'bridge': 0.95}


def load():
    rows = C.load_csv(C.INDEX)
    for r in rows:
        r['views'] = int(r['views'] or 0)
        r['score'] = float(r['score'] or 0)
        r['theme_lift'] = float(r['theme_lift'] or 0)
        r['analog_views'] = int(r['analog_views'] or 0)
        r['duration_sec'] = int(r['duration_sec'] or 0)
        r['n_themes'] = len([t for t in (r['themes'] or '').split('|') if t])
    return rows


def used():
    return set(C.load_json(C.USED, []) or [])


def why(r):
    bits = []
    if r['analog_views']:
        bits.append(f"like: {r['analog_views']:,} views ({r['analog_channel']})")
    th = [t for t in (r['themes'] or '').split('|') if t in WEIGHT][:3]
    if th:
        bits.append('theme: ' + ', '.join(th))
    if r['channel_type']:
        bits.append(r['channel_type'])
    return ' · '.join(bits)


def show_rows(rows, n, with_why=True):
    rows = rows[:n]
    if not rows:
        print('kuch nahi mila'); return
    for i, r in enumerate(rows, 1):
        print(f"{i}. [{r['tier']}] {r['score']:.0f}  {r['title'][:78]}")
        print(f"   {r['channel']} ({r['channel_type']}, {r['state'] or '-'}) · {r['duration']} · "
              f"{r['views']:,} views · {r['upload_date']}")
        if with_why and why(r):
            print(f"   {why(r)}")
        print(f"   {r['url']}")
        if r['suggested_title']:
            print(f"   draft title: {r['suggested_title']}  (footage se verify karo)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', nargs='?', default='stats')
    ap.add_argument('vid', nargs='?')
    ap.add_argument('--n', type=int, default=8)
    ap.add_argument('--theme', default='')
    ap.add_argument('--state', default='')
    ap.add_argument('--text', default='')
    ap.add_argument('--tier', default='')
    ap.add_argument('--min-views', type=int, default=0)
    ap.add_argument('--days', type=int, default=0)
    ap.add_argument('--type', default='')
    ap.add_argument('--unused-only', action='store_true', default=True)
    ap.add_argument('--allow-armed', action='store_true', help='gun/shots-fired clips bhi suggest karo')
    a = ap.parse_args()

    rows = load()
    u = used()
    if a.cmd == 'stats':
        from collections import Counter
        t = Counter(r['tier'] for r in rows)
        print(f"library: {len(rows)} usable clips | used: {len(u)}")
        print('tiers:', dict(t))
        print('with analog:', sum(1 for r in rows if r['analog_views']))
        print('channels:', len({r['channel'] for r in rows}), '| states:', len({r['state'] for r in rows if r['state']}))
        top = sorted(rows, key=lambda r: -r['views'])[:5]
        print('\ntop 5 by views:')
        show_rows(top, 5, with_why=False)
        return

    if a.cmd == 'themes':
        lift = C.load_json(C.THEMES_JSON, {}) or {}
        lf = lift.get('lift', {})
        from collections import Counter as Ct
        c = Ct()
        for r in rows:
            for th in (r['themes'] or '').split('|'):
                if th:
                    c[th] += 1
        print(f"{'theme':14} {'clips':>6} {'lift':>6}  weight")
        for th, n in c.most_common():
            print(f"{th:14} {n:6} {lf.get(th, 1.0):6.2f}  {WEIGHT.get(th,1.0):.2f}")
        return

    if a.cmd == 'show':
        for r in rows:
            if r['video_id'] == a.vid:
                for k, v in r.items():
                    print(f'{k:16} {v}')
                return
        print('video_id nahi mila'); return

    if a.cmd == 'use':
        if a.vid not in u:
            u.add(a.vid)
            C.save_json(C.USED, sorted(u))
        print(f'mark used: {a.vid} | total used {len(u)}')
        return

    # search / suggest
    sel = [r for r in rows if not (a.unused_only and r['video_id'] in u)]
    sel = [r for r in sel if r.get('unique', '1') != '0']   # cross-channel duplicate chain hatao (dedupe.py)
    if a.cmd == 'suggest':
        sel = [r for r in sel if r['tier'] in ('A', 'B')]
        if not a.allow_armed:      # owner tone rule: shots-fired clips default bahar
            sel = [r for r in sel if 'gun' not in (r['themes'] or '').split('|')]
        # diversity: ek channel se max 1
        seen, out = set(), []
        for r in sorted(sel, key=lambda r: -(r['score'] * max([WEIGHT.get(t, 1.0) for t in (r['themes'] or '').split('|') if t] or [1.0]))):
            if r['channel'] in seen:
                continue
            seen.add(r['channel'])
            out.append(r)
        print(f'suggest {len(out[:a.n])} clips (A/B, unused, channel-wise diverse):\n')
        show_rows(out, a.n)
        return

    if a.theme:
        sel = [r for r in sel if a.theme in (r['themes'] or '').split('|')]
    if a.state:
        sel = [r for r in sel if r['state'].upper() == a.state.upper()]
    if a.text:
        q = a.text.lower()
        sel = [r for r in sel if q in (r['title'] or '').lower() or q in (r['themes'] or '').lower()]
    if a.tier:
        sel = [r for r in sel if r['tier'] in a.tier.upper()]
    if a.type:
        sel = [r for r in sel if r['channel_type'] == a.type]
    if a.min_views:
        sel = [r for r in sel if r['views'] >= a.min_views]
    if a.days:
        sel = [r for r in sel if (r['age_days'] or '').isdigit() and int(r['age_days']) <= a.days]
    sel.sort(key=lambda r: -(r['score'] * max([WEIGHT.get(t, 1.0) for t in (r['themes'] or '').split('|') if t] or [1.0])))
    print(f'{len(sel)} clips mile:\n')
    show_rows(sel, a.n)


if __name__ == '__main__':
    main()

