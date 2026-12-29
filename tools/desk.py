#!/usr/bin/env python3
"""desk — rozana naye uploads khud pakdo (RSS + automatic yt-dlp flat-playlist fallback).

  python tools/desk.py scan                      # auto: tries RSS, falls back to yt-dlp if 503
  python tools/desk.py scan --active-only        # sirf active chase-producing channels (tez!)
  python tools/desk.py scan --mode ytdlp --days 21
  python tools/desk.py report                    # desk ka record

Output: library/videos.csv mein naye rows + library/desk-log.json
"""
import argparse, collections, json, os, re, subprocess, sys, time, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

GOOD = re.compile(r'(pursuit|chase|chases|dashcam|elude|eluding|evad|felony|spike|pit\b|helicopter|air unit'
                  r'|trooper|hit and run|wrong way|high speed|flee|fled|fleeing|running from|run from'
                  r'|traffic stop|stop sticks|grappler|boxed in|roadblock|cruiser|patrol car|tvi\b)', re.I)
BAD = re.compile(r'\b(psa|press conference|memorial|funeral|graduation|academy|recruit|ceremony|award'
                 r'|promotion|retirement|swearing|news|interview|explainer|roleplay|gta|roblox|compilation)\b', re.I)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015',
      'media': 'http://search.yahoo.com/mrss/'}


def channel_registry(active_only=False):
    """raw/*.json + sources.csv + coverage-report.csv se verified channel list."""
    src_rows = C.load_csv(C.SOURCES)
    approved_handles = set()
    approved_names = {}
    src_by_key = {}
    for r in src_rows:
        if (r.get('use') or '').strip().lower() not in ('yes', '1', 'true'):
            continue
        if (r.get('type') or '').strip().lower() not in ('foia', 'agency', 'official'):
            continue
        h = (r.get('handle') or '').strip().lstrip('@').lower()
        nm = (r.get('name') or '').strip().lower()
        if h:
            approved_handles.add(h)
            src_by_key[h] = r
        if nm:
            approved_names[nm] = r
            src_by_key[nm] = r

    cov_chase = {}
    cov_path = os.path.join(C.LIB, 'coverage-report.csv')
    if os.path.exists(cov_path):
        for r in C.load_csv(cov_path):
            cov_chase[(r.get('channel') or '').strip().lower()] = int(r.get('chase_videos') or 0)

    out = []
    for f in sorted(os.listdir(C.RAW)) if os.path.isdir(C.RAW) else []:
        if not f.endswith('.json'):
            continue
        handle = f[:-5]
        try:
            d = json.load(open(os.path.join(C.RAW, f), encoding='utf-8'))
        except Exception:
            continue
        cid = d.get('channel_id') or d.get('id')
        if not (cid and str(cid).startswith('UC')):
            continue
        ch_name = (d.get('channel') or d.get('uploader') or d.get('title') or handle).strip()
        src = src_by_key.get(handle.lower()) or src_by_key.get(ch_name.lower())
        if not src:
            # Skip banned / unapproved channels
            continue
        n_chase = cov_chase.get(src.get('name', ch_name).lower(), 0)
        if active_only and n_chase < 1:
            continue
        out.append({
            'handle': handle,
            'cid': cid,
            'name': src.get('name') or ch_name,
            'type': src.get('type') or '',
            'state': src.get('state') or '',
            'chase_count': n_chase,
        })
    # Sort highest-yield chase channels first
    out.sort(key=lambda x: (-x['chase_count'], x['name'].lower()))
    return out


def channel_ids():
    """Backward-compatible handle -> channel_id map."""
    return {c['handle']: c['cid'] for c in channel_registry(active_only=False)}


def rss(cid, timeout=15):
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
            out.append({'video_id': vid, 'title': title, 'published': pub, 'views': views, 'duration': 0})
    return out


def ytdlp_latest(cid, max_items=12, timeout=35):
    """Fetch latest N uploads from channel /videos tab via yt-dlp flat-playlist (immune to RSS 503)."""
    url = f'https://www.youtube.com/channel/{cid}/videos'
    cmd = ['yt-dlp', '--flat-playlist', '--playlist-end', str(max_items),
           '--dump-json', '--no-warnings', '--socket-timeout', '15', url]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    except Exception:
        return []
    out = []
    for line in (p.stdout or '').splitlines():
        if not line.startswith('{'):
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        vid = j.get('id') or ''
        if not vid or len(vid) != 11:
            continue
        dur = int(j.get('duration') or 0)
        out.append({
            'video_id': vid,
            'title': (j.get('title') or '').strip(),
            'published': '',
            'views': int(j.get('view_count') or 0),
            'duration': dur,
        })
    return out


def meta_for(ids):
    """Fetch exact upload_date/duration/views for truly brand-new IDs in safe chunks of 20."""
    if not ids:
        return {}
    out = {}
    chunk = 20
    for i in range(0, len(ids), chunk):
        batch = ids[i:i + chunk]
        urls = [f'https://www.youtube.com/watch?v={x}' for x in batch]
        cmd = ['yt-dlp', '--skip-download', '--ignore-errors', '--dump-json',
               '--no-warnings', '--socket-timeout', '20'] + urls
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
        except Exception:
            continue
        for line in (p.stdout or '').splitlines():
            if not line.startswith('{'):
                continue
            try:
                j = json.loads(line)
            except Exception:
                continue
            out[j.get('id')] = {
                'duration': int(j.get('duration') or 0),
                'views': int(j.get('view_count') or 0),
                'upload_date': j.get('upload_date') or '',
            }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', nargs='?', default='scan')
    ap.add_argument('--days', type=int, default=14)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--mode', choices=['auto', 'rss', 'ytdlp'], default='auto')
    ap.add_argument('--active-only', action='store_true', help='sirf active chase-producing channels (tez)')
    ap.add_argument('--per-channel', type=int, default=10, help='yt-dlp mode: latest N uploads per channel')
    ap.add_argument('--dry', action='store_true', help='kuch na likho, sirf dikhao')
    ap.add_argument('--all', action='store_true', help='chase filter na lagao')
    a = ap.parse_args()

    log = C.load_json(os.path.join(C.LIB, 'desk-log.json'), []) or []
    if a.cmd == 'report':
        for r in log[-15:]:
            print(f"{r.get('at','')}  mode={r.get('mode','rss'):5s}  channels {r.get('channels',0):>4}  "
                  f"new {r.get('new',0):>3}  chase {r.get('chase',0):>3}  ({r.get('secs',0):.0f}s)")
        print(f'total runs: {len(log)} | total new: {sum(r.get("new", 0) for r in log)}')
        return 0

    t0 = time.time()
    chans = channel_registry(active_only=a.active_only)
    if a.limit:
        chans = chans[:a.limit]
    if not chans:
        print('approved channels nahi mile — pehle backfill chalao'); return 1

    mode = a.mode
    if mode == 'auto':
        # Quick 3-channel RSS health probe so 503 throttling never silently yields 0 results
        rss_ok = 0
        for c in chans[:3]:
            try:
                if parse(rss(c['cid'], timeout=10)):
                    rss_ok += 1
            except Exception:
                pass
        if rss_ok >= 2:
            mode = 'rss'
        else:
            mode = 'ytdlp'
            print(f'[RSS probe {rss_ok}/3 OK -> YouTube RSS throttled, auto-switching to yt-dlp flat-playlist!]', flush=True)

    print(f'{len(chans)} verified channels scan ({mode}, workers={a.workers}) ...', flush=True)

    def one(c):
        try:
            if mode == 'rss':
                rows = parse(rss(c['cid']))
            else:
                rows = ytdlp_latest(c['cid'], max_items=a.per_channel)
            return c, rows
        except Exception:
            return c, []

    entries = []
    ok_ch = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for c, rows in ex.map(one, chans):
            if rows:
                ok_ch += 1
            for r in rows:
                r['_ch'] = c
            entries += rows

    cutoff = time.strftime('%Y-%m-%d', time.gmtime(time.time() - a.days * 86400))
    have = {r['video_id'] for r in C.load_csv(C.VIDEOS)}

    if mode == 'rss':
        fresh = [e for e in entries if (e['published'] or '') >= cutoff]
    else:
        # yt-dlp flat-playlist doesn't return exact date until meta_for; filter by unseen + duration first
        fresh = [e for e in entries if e['video_id'] not in have and (e['duration'] == 0 or e['duration'] >= 120)]

    new = [e for e in fresh if e['video_id'] not in have]
    # Deduplicate video_id within same scan
    seen_new = set()
    uniq_new = []
    for e in new:
        if e['video_id'] not in seen_new:
            seen_new.add(e['video_id'])
            uniq_new.append(e)

    cand = [e for e in uniq_new if GOOD.search(e['title']) and not BAD.search(e['title'])
            and '#short' not in e['title'].lower()] if not a.all else uniq_new

    print(f'channels responded: {ok_ch}/{len(chans)} | entries: {len(entries)} | unseen: {len(uniq_new)} | chase-candidates: {len(cand)}', flush=True)

    meta = meta_for([e['video_id'] for e in cand]) if cand else {}

    rows = C.load_csv(C.VIDEOS)
    added = chase = 0
    for e in cand:
        c = e['_ch']
        m = meta.get(e['video_id'], {})
        title = e['title']
        is_chase = bool(GOOD.search(title)) and not BAD.search(title)
        dur = int(m.get('duration') or e.get('duration') or 0)
        if dur < 120:
            continue
        ud = m.get('upload_date') or ''
        pub_str = f"{ud[:4]}-{ud[4:6]}-{ud[6:8]}" if len(ud) == 8 else (e.get('published') or time.strftime('%Y-%m-%d'))
        if mode == 'ytdlp' and len(ud) == 8 and pub_str < cutoff:
            # Still add unseen historical chase gems (up to 90 days) so library never misses them,
            # or skip if older than 180 days so we don't bloat with ancient re-fetches
            cutoff_180 = time.strftime('%Y-%m-%d', time.gmtime(time.time() - 180 * 86400))
            if pub_str < cutoff_180:
                continue
        rows.append({
            'channel': c['name'],
            'handle': '@' + c['handle'].lstrip('@'),
            'channel_type': c['type'],
            'state': c['state'],
            'video_id': e['video_id'],
            'title': title,
            'url': f'https://www.youtube.com/watch?v={e["video_id"]}',
            'duration_sec': dur,
            'upload_date': pub_str,
            'views': int(m.get('views') or e.get('views') or 0),
            'is_chase': int(is_chase),
            'duration_ok': int(120 <= dur <= 3600),
        })
        added += 1
        chase += int(is_chase)

    if added and not a.dry:
        C.save_csv(C.VIDEOS, rows, ['channel', 'handle', 'channel_type', 'state', 'video_id', 'title', 'url',
                                    'duration_sec', 'upload_date', 'views', 'is_chase', 'duration_ok'])
    rec = {'at': time.strftime('%Y-%m-%d %H:%M'), 'mode': mode, 'channels': len(chans),
           'responded': ok_ch, 'entries': len(entries), 'fresh': len(uniq_new),
           'new': added, 'chase': chase, 'secs': round(time.time() - t0, 1)}
    if not a.dry:
        log.append(rec)
        C.save_json(os.path.join(C.LIB, 'desk-log.json'), log)
    print(f"+{added} naye rows (+{chase} chase) | mode={mode} | {rec['secs']}s", flush=True)
    print('ab: python tools/build_index.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
