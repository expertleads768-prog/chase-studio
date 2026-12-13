#!/usr/bin/env python3
"""enrich — un-tagged clips ki DESCRIPTION se tags nikaalo (spike / dirt / helicopter / night …).

  python tools/enrich.py --limit 200            # 200 clips ki description laao + tags
  python tools/enrich.py --untagged --limit 500
  python tools/enrich.py --report

Kyun: library ke ~49% clips ka title generic hota hai ("Pursuit", "State Police 05/12") → koi theme
nahi milta aur woh kisi lane mein nahi aate. Description mein asal detail hoti hai
("spike strip", "helicopter", "dirt road", "wrong way", "stolen").

Output: library/descriptions/<id>.json (cache) + library/desc_tags.csv (video_id, tags)
        → build_index inhein themes mein mila deta hai.
"""
import argparse, csv, json, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

DESC = os.path.join(C.LIB, 'descriptions')
TAGS = os.path.join(C.LIB, 'desc_tags.csv')

EXTRA = {
    'spike': r'spike|stop[- ]?stick|grappler|tire deflat',
    'helicopter': r'helicopter|\bair unit|air support|\bflir\b|aerial|aircraft|chopper',
    'rural': r'dirt|gravel|\bfield\b|off[- ]?road|pasture|corn|ranch|farm road|county road',
    'wrongway': r'wrong[- ]?way|oncoming',
    'stolen': r'stolen|carjack',
    'motorcycle': r'motorcycl|dirt bike|atv|sport bike',
    'night': r'\bnight\b|midnight|\d{1,2}\s?am\b',
    'pit': r'\bpit\b|p\.i\.t|tactical vehicle intervention|\btvi\b|rammed',
    'foot': r'foot|bail(ed)? out|ran from',
    'gun': r'shots? fired|gun|armed',
    'truck': r'semi|18[- ]?wheeler|truck',
}


def fetch_descriptions(ids):
    out = {}
    CH = 20
    for i in range(0, len(ids), CH):
        chunk = ids[i:i + CH]
        urls = [f'https://www.youtube.com/watch?v={v}' for v in chunk]
        cmd = ['yt-dlp', '--skip-download', '--dump-json', '--no-warnings', '--socket-timeout', '20',
               '--extractor-args', 'youtube:player_client=web_embedded'] + urls
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        except subprocess.TimeoutExpired:
            print(f'  chunk {i} timeout — skip', flush=True)
            continue
        for line in (p.stdout or '').splitlines():
            if not line.startswith('{'):
                continue
            try:
                j = json.loads(line)
            except Exception:
                continue
            out[j.get('id')] = j.get('description') or ''
        print(f'  {i + len(chunk)}/{len(ids)} fetched', flush=True)
    return out


def tags_of(desc):
    d = desc or ''
    tags = [k for k, rx in EXTRA.items() if re.search(rx, d, re.I)]
    return tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=100)
    ap.add_argument('--untagged', action='store_true', help='sirf woh clips jinke themes khali hain')
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    os.makedirs(DESC, exist_ok=True)

    if a.report:
        have = len(os.listdir(DESC))
        rows = C.load_csv(TAGS)
        print(f'descriptions cached: {have} | desc_tags rows: {len(rows)}')
        return 0

    idx = C.load_csv(C.INDEX)
    have = {f[:-5] for f in os.listdir(DESC) if f.endswith('.json')}
    if a.untagged:
        pool = [r for r in idx if not (r['themes'] or '').strip() and r['video_id'] not in have]
    else:
        pool = [r for r in idx if r['video_id'] not in have]
    pool = pool[:a.limit]
    if not pool:
        print('sab clips ki description maujood hai'); return 0
    print(f'{len(pool)} clips ki description laa rahe hain …')
    got = fetch_descriptions([r['video_id'] for r in pool])

    rows = {r['video_id']: r for r in C.load_csv(TAGS)}
    added = 0
    for vid, desc in got.items():
        C.save_json(os.path.join(DESC, vid + '.json'), {'id': vid, 'desc': desc[:4000]})
        t = tags_of(desc)
        rows[vid] = {'video_id': vid, 'tags': '|'.join(t)}
        added += 1
    C.save_csv(TAGS, list(rows.values()))
    print(f'{added} descriptions saved, desc_tags ab {len(rows)} rows')

    # jhalak: kitne clips ko naye tags mile
    new_tagged = sum(1 for v, d in got.items() if tags_of(d))
    print(f'inmein se {new_tagged} ko kam az kam 1 tag mila')
    return 0


if __name__ == '__main__':
    sys.exit(main())
