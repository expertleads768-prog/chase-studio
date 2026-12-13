#!/usr/bin/env python3
"""backfill — sources.csv ke channels se SAARI videos ka metadata (koi download nahi).

  python tools/backfill.py                  # sources.csv mein use=yes sab (agency+foia)
  python tools/backfill.py --type agency,foia
  python tools/backfill.py --only Police --force
  python tools/backfill.py --limit 20       # test

Resumable: har channel ka raw JSON library/raw/<handle>.json mein rehta hai; dobara skip hota hai.
Output: library/videos.csv (purani rows + nayi, video_id par dedupe).
"""
import argparse, json, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

GOOD = re.compile(r'(pursuit|chase|chases|dashcam|elude|eluding|evad|felony|spike|pit\b|helicopter|air unit'
                  r'|trooper|hit and run|wrong way|high speed|flee|fled|fleeing|running from|run from'
                  r'|traffic stop|stop sticks|grappler|boxed in|roadblock|cruiser|patrol car)', re.I)
BAD = re.compile(r'\b(psa|press conference|memorial|funeral|graduation|academy|recruit|ceremony|award'
                 r'|promotion|retirement|swearing|news|interview|explainer|roleplay|gta|roblox)\b', re.I)

COLS = ['channel', 'handle', 'channel_type', 'state', 'video_id', 'title', 'url', 'duration_sec',
        'upload_date', 'views', 'is_chase', 'duration_ok']

LOG = os.path.join(C.LIB, 'backfill.log')


def log(msg):
    line = time.strftime('%H:%M:%S ') + str(msg)
    print(line, flush=True)
    os.makedirs(C.LIB, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def fetch(handle, timeout=1800):
    url = handle if handle.startswith('http') else f'https://www.youtube.com/{handle}'
    if 'youtube.com/@' in url and not url.rstrip('/').endswith('/videos'):
        url = url.rstrip('/') + '/videos'
    cmd = ['yt-dlp', '--flat-playlist', '--dump-single-json', '--no-warnings',
           '--extractor-args', 'youtubetab:approximate_date',
           '--socket-timeout', '20', '--retries', '2', '--playlist-end', '3000', url]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=timeout)
    if p.returncode != 0:
        tail = (p.stderr or '').strip().splitlines()[-2:]
        raise RuntimeError(' '.join(tail) or f'yt-dlp exit {p.returncode}')
    return json.loads(p.stdout)


def date_of(e):
    d = e.get('upload_date')
    if d and re.fullmatch(r'\d{8}', str(d)):
        return f'{d[0:4]}-{d[4:6]}-{d[6:8]}'
    ts = e.get('release_timestamp') or e.get('timestamp')
    return time.strftime('%Y-%m-%d', time.gmtime(int(ts))) if ts else ''


def rows_for(src, data):
    out = []
    for e in (data.get('entries') or []):
        vid = e.get('id')
        if not vid:
            continue
        title = (e.get('title') or '').strip()
        dur = int(e.get('duration') or 0)
        is_chase = bool(GOOD.search(title)) and not BAD.search(title)
        out.append({
            'channel': src['name'], 'handle': src['handle'], 'channel_type': src['type'],
            'state': src.get('state', ''), 'video_id': vid, 'title': title,
            'url': f'https://www.youtube.com/watch?v={vid}',
            'duration_sec': dur, 'upload_date': date_of(e),
            'views': e.get('view_count') or 0, 'is_chase': int(is_chase),
            'duration_ok': int(240 <= dur <= 3600),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--type', default='agency,foia', help='kaunse types (comma)')
    ap.add_argument('--only', default=None)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()

    types = {t.strip() for t in a.type.split(',') if t.strip()}
    sources = [r for r in C.load_csv(C.SOURCES) if r.get('use') == 'yes' and r.get('type') in types]
    if a.only:
        sources = [r for r in sources if a.only.lower() in (r['name'] + r['handle']).lower()]
    if a.limit:
        sources = sources[:a.limit]
    log(f'== {len(sources)} channels queued')

    old = C.load_csv(C.VIDEOS)
    have = {r['video_id'] for r in old}
    rows = list(old)
    done, fail = 0, []
    t0 = time.time()
    for i, src in enumerate(sources, 1):
        h = src['handle']
        raw = os.path.join(C.RAW, re.sub(r'[^\w.\-]', '_', h) + '.json')
        data = None
        if os.path.exists(raw) and not a.force:
            try:
                data = json.load(open(raw, encoding='utf-8'))
            except Exception:
                data = None
        if data is None:
            try:
                data = fetch(h)
            except Exception as ex:
                fail.append((h, str(ex)[:80]))
                log(f'[{i}/{len(sources)}] FAIL {h}: {str(ex)[:90]}')
                continue
            os.makedirs(C.RAW, exist_ok=True)
            with open(raw, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)
        new = rows_for(src, data)
        added = 0
        for r in new:
            if r['video_id'] in have:
                continue
            have.add(r['video_id'])
            rows.append(r)
            added += 1
        done += 1
        log(f'[{i}/{len(sources)}] {src["name"]}: {len(new)} videos, +{added} new, '
            f'chase {sum(int(r["is_chase"] or 0) for r in new)}')
        if i % 10 == 0:
            C.save_csv(C.VIDEOS, rows, COLS)

    C.save_csv(C.VIDEOS, rows, COLS)
    log(f'DONE {done} ok, {len(fail)} failed | total {len(rows)} '
        f'| chase {sum(int(r["is_chase"] or 0) for r in rows)} | {(time.time()-t0)/60:.1f} min')
    if fail:
        log('FAILED: ' + ', '.join(h for h, _ in fail[:20]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
