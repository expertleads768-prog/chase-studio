#!/usr/bin/env python3
"""discover — competitor videos ki descriptions se naye SOURCE channels nikaalo ("snowball").

  python tools/discover.py --channels 20 --per 12
  python tools/discover.py --only "Blueflash"

Kyun: FOIA uploaders (State Boyzzz type) khud ko promote nahi karte. Magar compilers unka credit
description mein dete hain ("Source: ..."). Yeh un links ko uthata hai.

Output: library/snowball.csv  (name, handle, url, seen_in, n, kind)
        → phir `python tools/verify_sources.py` isay sources.csv mein mila deta hai.
"""
import argparse, collections, json, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

URL_RE = re.compile(r'(?:https?://)?(?:www\.)?(?:youtube\.com|youtu\.be)/'
                    r'(@[\w.\-]+|channel/UC[\w\-]{10,}|c/[\w\-]+|user/[\w\-]+)', re.I)
SKIP = re.compile(r'(youtube\.com/(?:watch|shorts|playlist|results|redirect)|/hashtag/)', re.I)


def norm(u):
    m = URL_RE.search(u or '')
    if not m:
        return ''
    tail = m.group(1)
    if tail.startswith('@') or tail.startswith('channel/') or tail.startswith('c/') or tail.startswith('user/'):
        return 'https://www.youtube.com/' + tail
    return ''


def desc_of(urls):
    """per video description (ek hi yt-dlp call, urls ek saath)."""
    cmd = ['yt-dlp', '--skip-download', '--dump-json', '--no-warnings', '--socket-timeout', '20',
           '--retries', '1'] + urls
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    out = []
    for line in (p.stdout or '').splitlines():
        line = line.strip()
        if not line.startswith('{'):
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        out.append((j.get('id'), j.get('channel'), j.get('uploader'), j.get('description') or ''))
    return out, (p.stderr or '')[-300:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--channels', type=int, default=20)
    ap.add_argument('--per', type=int, default=12)
    ap.add_argument('--only', default='')
    a = ap.parse_args()

    comp = C.load_csv(C.COMP_VIDEOS)
    by_ch = collections.defaultdict(list)
    for r in comp:
        if r.get('video_id') and r.get('channel'):
            by_ch[r['channel']].append(r['video_id'])
    ranked = sorted(by_ch.items(), key=lambda kv: -len(kv[1]))
    if a.only:
        ranked = [(c, v) for c, v in ranked if a.only.lower() in c.lower()]
    ranked = ranked[:a.channels]

    known = {r['handle'].lower() for r in C.load_csv(C.SOURCES)}
    found = collections.defaultdict(lambda: {'name': '', 'n': 0, 'seen': set(), 'kind': ''})

    for ch, vids in ranked:
        urls = [f'https://www.youtube.com/watch?v={v}' for v in vids[:a.per]]
        try:
            rows, err = desc_of(urls)
        except Exception as ex:
            print(f'FAIL {ch}: {str(ex)[:70]}')
            continue
        for _id, cname, uploader, desc in rows:
            for m in URL_RE.finditer(desc):
                u = norm(m.group(0))
                if not u:
                    continue
                h = u.split('youtube.com/')[-1]
                if h.lower() in known or h.lower() == ch.lower().replace(' ', ''):
                    continue
                k = h.lower()
                found[k]['name'] = found[k]['name'] or h
                found[k]['n'] += 1
                found[k]['seen'].add(ch)
        print(f'{ch}: {len(rows)} descriptions, running total new={len(found)}')
        time.sleep(1)

    rows = []
    for k, v in sorted(found.items(), key=lambda kv: -kv[1]['n']):
        name = v['name'].lstrip('@')
        kind = 'agency' if C.AGENCY_RE.search(name) else ('media' if C.MEDIA_RE.search(name)
                else ('compiler' if C.COMPILER_RE.search(name) else 'foia?'))
        rows.append({'name': name, 'handle': v['name'], 'url': f'https://www.youtube.com/{v["name"]}',
                     'seen_in': '|'.join(sorted(v['seen'])[:6]), 'n_mentions': v['n'], 'kind': kind})
    C.save_csv(os.path.join(C.LIB, 'snowball.csv'), rows)
    print(f'\nsnowball.csv: {len(rows)} naye channels')
    for r in rows[:15]:
        print(f"  {r['n_mentions']:>3}x  {r['kind']:9} {r['handle']:32} seen in {r['seen_in'][:60]}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
