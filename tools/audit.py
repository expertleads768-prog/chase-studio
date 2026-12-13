#!/usr/bin/env python3
"""audit — library par rule audit (CLAUDE.md §4 ke khilaf koi cheez bachi hai?).

  python tools/audit.py            # report
  python tools/audit.py --fix      # jo auto-fix ho sakta hai woh karo (index se rows nikaalo)

Checks:
  1. index mein compiler/media/junk channel? (HARD rule: kabhi nahi)
  2. sources.csv mein use=yes par banned type?
  3. TV-news jaise naam jo galti se agency/foia type ho gaye?
  4. title mein news/live-stream patterns?
  5. same video_id do dafa?
  6. har plan (videos/*/plan.json) ke clips ka channel type
"""
import argparse, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

NEWSY = re.compile(r'\b(breaking|live stream|livestream|full press|news conference|exclusive interview'
                   r'|caught on camera|compilation|best of|top \d+)\b', re.I)
VIDEOS_DIR = r'D:\YT videos\Police Chase\videos'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fix', action='store_true')
    a = ap.parse_args()

    idx = C.load_csv(C.INDEX)
    srcs = C.load_csv(C.SOURCES)
    probs = []

    # 1) banned types index mein
    bad = [r for r in idx if (r.get('channel_type') or '') in ('compiler', 'media', 'junk')]
    probs.append(('index: compiler/media/junk rows', len(bad),
                  sorted({r['channel'] for r in bad})[:5]))

    # 2) sources use=yes par banned type
    bad2 = [r for r in srcs if r.get('use') == 'yes' and r.get('type') in ('compiler', 'media', 'junk')]
    probs.append(('sources: use=yes but banned type', len(bad2),
                  sorted({r['name'] for r in bad2})[:5]))

    # 3) TV-news jaisa naam magar type agency/foia
    sus = [r for r in srcs if r.get('use') == 'yes' and r.get('type') in ('agency', 'foia')
           and re.search(r'\b(tv|news|abc|cbs|nbc|fox|wsb|katv|wspa|wyff|13wmaz)\b', r['name'], re.I)]
    probs.append(('sources: news-naam wale use=yes', len(sus), [r['name'] for r in sus][:6]))

    # 4) index titles newsy
    newsy = [r for r in idx if NEWSY.search(r.get('title', '') or '')]
    probs.append(('index: newsy/compilation titles', len(newsy),
                  [r['title'][:60] for r in newsy][:4]))

    # 5) duplicate video_id
    seen, dups = set(), 0
    for r in idx:
        if r['video_id'] in seen:
            dups += 1
        seen.add(r['video_id'])
    probs.append(('index: duplicate video_id rows', dups, []))

    # 6) plans ke channels
    plan_issues = []
    for p in glob.glob(os.path.join(VIDEOS_DIR, '*', 'plan.json')):
        try:
            pl = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        for c in pl.get('clips', []):
            if (c.get('channel_type') or '') in ('compiler', 'media', 'junk'):
                plan_issues.append((os.path.basename(os.path.dirname(p)), c.get('channel')))
    probs.append(('plans: banned channel ka clip', len(plan_issues), plan_issues[:5]))

    print(f'{"check":46} {"count":>6}  examples')
    print('-' * 100)
    for name, n, ex in probs:
        flag = 'OK ' if n == 0 else '!! '
        print(f'{flag}{name:43} {n:>6}  {str(ex)[:44]}')
    total = sum(n for _, n, _ in probs)
    print(f'\n{"CLEAN" if total == 0 else "ISSUES: " + str(total)} · index rows {len(idx):,} · sources {len(srcs):,}')

    if a.fix and bad:
        keep = [r for r in idx if (r.get('channel_type') or '') not in ('compiler', 'media', 'junk')]
        C.save_csv(C.INDEX, keep)
        print(f'fix: {len(idx) - len(keep)} rows index se nikale · ab {len(keep):,}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
