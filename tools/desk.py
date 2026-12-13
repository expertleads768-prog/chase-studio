#!/usr/bin/env python3
"""desk — rozana naye uploads khud pakdo (RSS, koi bot-block nahi).

  python tools/desk.py scan                 # pichhle 7 din ke naye uploads
  python tools/desk.py scan --days 30 --limit 50
  python tools/desk.py report               # desk ka record

Kyun RSS: ustad ke guide (Phase 5) ke mutabiq YouTube GitHub Actions ke IP ko block karta hai,
magar RSS chalti hai. Hum channel_id library/raw/*.json se lete hain (pehle backfill se aaya hua).
Naye video ka duration/views yt-dlp se (sirf naye IDs, is liye tez).

Output: library/videos.csv mein naye rows + library/desk-log.json
"""
import argparse, collections, json, os, re, subprocess, sys, time, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

GOOD = re.compile(r'(pursuit|chase|chases|dashcam|elude|eluding|evad|felony|spike|pit\b|helicopter|air unit'
                  r'|trooper|hit and run|wrong way|high speed|flee|fled|fleeing|running from|run from'
                  r'|traffic stop|stop sticks|grappler|boxed in|roadblock|cruiser|patrol car)', re.I)
BAD = re.compile(r'\b(psa|press conference|memorial|funeral|graduation|academy|recruit|ceremony|award'
                 r'|promotion|retirement|swearing|news|interview|explainer|roleplay|gta|roblox)\b', re.I)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015',
      'media': 'http://search.yahoo.com/mrss/'}


def channel_ids():
    """raw/*.json se handle → channel_id."""
    out = {}
    for f in os.listdir(C.RAW) if os.path.isdir(C.RAW) else []:
        if not f.endswith('.json'):
            continue
        try:
            d = json.load(open(os.path.join(C.RAW, f), encoding='utf-8'))
        except Exception:
            continue
        cid = d.get('channel_id') or d.get('id')
        if cid and str(cid).startswith('UC'):
            out[f[:-5]] = cid
    return out


def rss(cid, timeout=20):
    url = f'https://www.youtube.com/feeds/videos.xml?channel_id={cid}'
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def parse(xml):
    out = []
    try:
        root = ET.fromstring(xml)
    except Exception:
        return out
    for e in root.findall('a:entry', NS):
        vid = e.findtext('yt:videoId', default='', namespaces=NS)
        title = (e.findtext('a:title', default='', namespaces=NS) or '').strip()
        pub = (e.findtext('a:published', default='', namespaces=NS) or '')[:10]
        views = ''
        for st in e.findall('media:group/media:community/media:statistics', NS):
            views = st.get('views') or ''
        if vid:
            out.append({'video_id': vid, 'title': title, 'published': pub, 'views': views})
    return out


def meta_for(ids):
    """naye IDs ka duration/views (ek yt-dlp call)."""
    if not ids:
        return {}
    urls = [f'https://www.youtube.com/watch?v={i}' for i in ids]
    cmd = ['yt-dlp', '--skip-download', '--dump-json', '--no-warnings', '--socket-timeout', '20'] + urls
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1800)
    out = {}
    for line in (p.stdout or '').splitlines():
        if not line.startswith('{'):
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        out[j.get('id')] = {'duration': int(j.get('duration') or 0),
                            'views': j.get('view_count') or 0,
                            'upload_date': j.get('upload_date') or ''}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', nargs='?', default='scan')
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--dry', action='store_true', help='kuch na likho, sirf dikhao')
    ap.add_argument('--all', action='store_true', help='chase filter na lagao (sab uploads ka metadata)')
    a = ap.parse_args()

    log = C.load_json(os.path.join(C.LIB, 'desk-log.json'), []) or []
    if a.cmd == 'report':
        for r in log[-15:]:
            print(f"{r.get('at','')}  channels {r.get('channels',0):>4}  new {r.get('new',0):>3}  "
                  f"chase {r.get('chase',0):>3}  ({r.get('secs',0):.0f}s)")
        print(f'total runs: {len(log)} | total new: {sum(r.get("new", 0) for r in log)}')
        return 0

    t0 = time.time()
    ids = channel_ids()
    if a.limit:
        ids = dict(list(ids.items())[:a.limit])
    if not ids:
        print('channel_id nahi mile — pehle backfill chalao (raw/*.json se IDs aati hain)'); return 1
    print(f'{len(ids)} channels ka RSS ...')

    def one(kv):
        handle, cid = kv
        try:
            return handle, parse(rss(cid))
        except Exception:
            return handle, []

    entries = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for handle, rows in ex.map(one, ids.items()):
            for r in rows:
                r['handle'] = handle
            entries += rows

    cutoff = time.strftime('%Y-%m-%d', time.gmtime(time.time() - a.days * 86400))
    fresh = [e for e in entries if (e['published'] or '') >= cutoff]
    print(f'{len(entries)} entries, {len(fresh)} pichhle {a.days} din ke')

    have = {r['video_id'] for r in C.load_csv(C.VIDEOS)}
    new = [e for e in fresh if e['video_id'] not in have]
    print(f'{len(new)} totally naye (library mein nahi)')

    # shorts aur metadata-fail rows library mein nahi daalte (dashcam chase long-form hoti hai)
    cand = [e for e in new if GOOD.search(e['title']) and not BAD.search(e['title'])
            and '#short' not in e['title'].lower()] if not a.all else new
    print(f'{len(cand)} chase-candidate (metadata sirf inke liye)')

    src = {r['handle']: r for r in C.load_csv(C.SOURCES)}
    meta = meta_for([e['video_id'] for e in cand]) if cand else {}

    rows = C.load_csv(C.VIDEOS)
    added = chase = 0
    for e in cand:
        m = meta.get(e['video_id'], {})
        s = src.get('@' + e['handle'], {}) or src.get(e['handle'], {})
        title = e['title']
        is_chase = bool(GOOD.search(title)) and not BAD.search(title)
        dur = int(m.get('duration') or 0)
        rows.append({
            'channel': s.get('name', e['handle']), 'handle': '@' + e['handle'],
            'channel_type': s.get('type', ''), 'state': s.get('state', ''),
            'video_id': e['video_id'], 'title': title,
            'url': f'https://www.youtube.com/watch?v={e["video_id"]}',
            'duration_sec': dur, 'upload_date': (m.get('upload_date') and
                f"{m['upload_date'][:4]}-{m['upload_date'][4:6]}-{m['upload_date'][6:8]}") or e['published'],
            'views': m.get('views') or 0, 'is_chase': int(is_chase), 'duration_ok': int(240 <= dur <= 3600),
        })
        added += 1
        chase += int(is_chase)

    if added and not a.dry:
        C.save_csv(C.VIDEOS, rows, ['channel', 'handle', 'channel_type', 'state', 'video_id', 'title', 'url',
                                    'duration_sec', 'upload_date', 'views', 'is_chase', 'duration_ok'])
    rec = {'at': time.strftime('%Y-%m-%d %H:%M'), 'channels': len(ids), 'entries': len(entries),
           'fresh': len(fresh), 'new': added, 'chase': chase, 'secs': round(time.time() - t0, 1)}
    if not a.dry:
        log.append(rec)
        C.save_json(os.path.join(C.LIB, 'desk-log.json'), log)
    print(f"+{added} naye rows (+{chase} chase) | {rec['secs']}s")
    print('ab: python tools/build_index.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
