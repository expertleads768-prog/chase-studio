#!/usr/bin/env python3
"""update — ek command mein library taaza (sources → videos → index).

  python tools/update.py                 # sab (naye channels + naye uploads + index)
  python tools/update.py --index-only    # sirf index dobara
  python tools/update.py --limit 50      # backfill ko 50 channels tak

Kya karta hai:
  1. verify_sources.py  — discovery/snowball ki nayi channels sources.csv mein
  2. backfill.py        — use=yes channels ke naye uploads (raw cache ki wajah se sirf naye fetch)
  3. build_index.py     — tags + lift + analog + score/tier
  4. coverage report    — library/coverage-report.csv (kaun kitna de raha hai)
"""
import argparse, csv, os, subprocess, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

HERE = os.path.dirname(os.path.abspath(__file__))


def step(name, args):
    print(f'\n=== {name}')
    p = subprocess.run([sys.executable] + args, cwd=os.path.dirname(HERE))
    if p.returncode != 0:
        print(f'!! {name} fail (exit {p.returncode}) — aage barh rahe hain')


def coverage():
    vids = C.load_csv(C.VIDEOS)
    src = {r['name']: r for r in C.load_csv(C.SOURCES)}
    per = {}
    for v in vids:
        c = v.get('channel', '')
        d = per.setdefault(c, {'n': 0, 'chase': 0, 'views': 0, 'dates': 0})
        d['n'] += 1
        d['chase'] += int(v.get('is_chase') or 0)
        d['views'] += int(v['views']) if str(v.get('views') or '').isdigit() else 0
        d['dates'] += 1 if v.get('upload_date') else 0
    rows = []
    for c, d in sorted(per.items(), key=lambda kv: -kv[1]['chase']):
        s = src.get(c, {})
        rows.append({'channel': c, 'type': s.get('type', ''), 'state': s.get('state', ''),
                     'videos': d['n'], 'chase_videos': d['chase'],
                     'chase_pct': round(100 * d['chase'] / max(d['n'], 1)),
                     'with_date': d['dates'], 'total_views': d['views'],
                     'avg_views': d['views'] // max(d['n'], 1)})
    C.save_csv(os.path.join(C.LIB, 'coverage-report.csv'), rows)
    t = Counter()
    for v in vids:
        t['videos'] += 1
        t['chase'] += int(v.get('is_chase') or 0)
        t['usable'] += int(v.get('is_chase') or 0) * int(v.get('duration_ok') or 0)
    print(f"coverage-report.csv: {len(rows)} channels | videos {t['videos']:,} | chase {t['chase']:,} | usable {t['usable']:,}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--index-only', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    if not a.index_only:
        step('verify_sources', [os.path.join(HERE, 'verify_sources.py')])
        args = [os.path.join(HERE, 'backfill.py')]
        if a.limit:
            args += ['--limit', str(a.limit)]
        step('backfill', args)
    step('build_index', [os.path.join(HERE, 'build_index.py')])
    step('dedupe', [os.path.join(HERE, 'dedupe.py')])
    step('audit', [os.path.join(HERE, 'audit.py')])
    coverage()
    print('\ndone — `python tools/find_clip.py stats` se check karo')
    return 0


if __name__ == '__main__':
    sys.exit(main())
