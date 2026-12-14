#!/usr/bin/env python3
"""verify_sources — ego-browser discovery + handbook + bodycam library ko ek saaf sources.csv mein.

  python tools/verify_sources.py

Kya karta hai:
  1. teen jagah se channels uthata hai: discovery-01.json, discovery-02.jsonl, bodycam sources.csv
  2. type classify: agency / foia / media / compiler / junk / unknown
  3. dedupe (handle), state nikalta hai
  4. library/sources.csv likhta hai (sirf agency+foia default "use karo", baqi flagged)

Rule (handbook section 3): TV news, compilers, aur doosre channel ka watermark = kabhi nahi.
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

DISCOVERY_DIR = os.environ.get('CHASE_DISCOVERY_DIR', os.path.expanduser(r'~\ego\chase-sources-20261213'))
BODYCAM_LIB = os.environ.get('CHASE_BODYCAM_LIB', '')

# handbook section 3 — confirmed, hand-verified
CONFIRMED = [
    ('Police Pursuits', '@PolicePursuits', 'foia', 'AR', 'AR trooper dashcam + trooper report in description; used in video 01'),
    ('Arkansas Chases', '@ArkansasChases', 'foia', 'AR', 'used in video 01 (case 3)'),
    ('MO Chases', '@MOChases', 'foia', 'MO', 'FOIA / Sunshine Law, credits department; used in video 01 (cases 4-5)'),
    ('State Boyzzz', '@StateBoyzzz', 'foia', 'GA', 'legally obtained through FOIA and open records'),
    ('LRHNCash', '@LRHNCash', 'foia', 'AR', 'Arkansas; origin not confirmed (handbook)'),
    ('Arkansas State Police', '@ArkansasStatePolice', 'agency', 'AR', 'official agency channel'),
]


def norm_handle(url):
    u = (url or '').strip().rstrip('/')
    if not u:
        return ''
    m = re.search(r'youtube\.com/(@[\w.\-]+)', u)
    if m:
        return m.group(1)
    m = re.search(r'youtube\.com/channel/([\w\-]+)', u)
    if m:
        return 'channel/' + m.group(1)
    return ''


def collapse(name):
    """'Police Chase Network Police Chase Network' -> 'Police Chase Network'"""
    name = re.sub(r'\s+', ' ', (name or '')).strip()
    parts = name.split()
    if len(parts) % 2 == 0:
        h = len(parts) // 2
        if parts[:h] == parts[h:]:
            return ' '.join(parts[:h])
    return name


def classify(name, handle):
    s = f'{name} {handle}'
    if C.JUNK_RE.search(s):
        return 'junk'
    if C.has_homoglyph(name):              # Cyrillic/Greek se "Police Chase" jaisa dikhne wala naam
        return 'unknown'
    if C.is_compiler(name, handle):        # squashed naam bhi (PoliceChaseZone)
        return 'compiler'
    if C.AGENCY_RE.search(name):
        return 'agency'
    if C.MEDIA_RE.search(name):
        return 'media'
    if C.FOIA_RE.search(s):
        return 'foia'
    return 'unknown'


def collect():
    out = {}   # handle -> record

    def add(name, url, origin, subs=''):
        h = norm_handle(url)
        if not h:
            return
        name = collapse(name)
        if h in out:
            if len(name) > len(out[h]['name']) and not out[h]['name']:
                out[h]['name'] = name
            return
        out[h] = {'name': name, 'handle': h, 'url': f'https://www.youtube.com/{h}',
                  'origin': origin, 'subs_hint': subs, 'subs': '', 'videos': '',
                  'type': classify(name, h), 'state': C.state_of(name) or C.state_of(h),
                  'verified': 0, 'use': '', 'notes': ''}

    # 1) handbook confirmed
    for name, handle, typ, st, note in CONFIRMED:
        add(name, f'https://www.youtube.com/{handle}', 'handbook')
        out[handle]['type'] = typ
        out[handle]['state'] = st
        out[handle]['notes'] = note
        out[handle]['verified'] = 1
        out[handle]['use'] = 'yes'

    # 2) bodycam library (already on disk, 608 channels)
    for r in C.load_csv(BODYCAM_LIB):
        typ = (r.get('type') or '').strip()
        add(r.get('name', ''), r.get('url', ''), 'bodycam')
        h = norm_handle(r.get('url', ''))
        if h and h in out and typ:
            mapped = {'agency': 'agency', 'raw': 'foia', 'media': 'media'}.get(typ)
            # hamari apni classify (news/compiler/homoglyph) ko bodycam ki type override na kare
            if C.has_homoglyph(out[h]['name']):
                out[h]['notes'] = (out[h]['notes'] + ' | homoglyph naam — verify').strip(' |')
            elif mapped and out[h]['type'] not in ('compiler', 'media', 'junk'):
                out[h]['type'] = mapped
            elif mapped == 'media' and out[h]['type'] not in ('compiler', 'junk'):
                out[h]['type'] = 'media'
            if r.get('subs'):
                out[h]['subs'] = str(r['subs'])
            if r.get('videos'):
                out[h]['videos'] = str(r['videos'])
            if r.get('note'):
                out[h]['notes'] = (out[h]['notes'] + ' | ' + r['note']).strip(' |')

    # 3) ego discovery round 1
    p1 = os.path.join(DISCOVERY_DIR, 'discovery-01.json')
    if os.path.exists(p1):
        for blk in json.load(open(p1, encoding='utf-8')):
            for it in blk.get('items', []):
                add(it.get('name', ''), it.get('href', ''), 'discovery')
                h = norm_handle(it.get('href', ''))
                if h and h in out:
                    out[h]['notes'] = (out[h]['notes'] + f' | query: {blk.get("q","")}').strip(' |')

    # 4) ego discovery round 2 (jsonl)
    for line in open(os.path.join(DISCOVERY_DIR, 'discovery-02.jsonl'), encoding='utf-8'):
        try:
            blk = json.loads(line)
        except Exception:
            continue
        for it in blk.get('items', []):
            add(it.get('name', ''), it.get('href', ''), 'discovery')
            h = norm_handle(it.get('href', ''))
            if h and h in out:
                out[h]['notes'] = (out[h]['notes'] + f' | query: {blk.get("q","")}').strip(' |')

    # 4b) ego discovery round 3 (jsonl)
    p3 = os.path.join(DISCOVERY_DIR, 'discovery-03.jsonl')
    if os.path.exists(p3):
        for line in open(p3, encoding='utf-8'):
            try:
                blk = json.loads(line)
            except Exception:
                continue
            for it in blk.get('items', []):
                add(it.get('name', ''), it.get('href', ''), 'discovery')
                h = norm_handle(it.get('href', ''))
                if h and h in out:
                    out[h]['notes'] = (out[h]['notes'] + f' | q3: {blk.get("q","")}').strip(' |')

    # 4c) ego discovery round 4 (thin lanes)
    p4 = os.path.join(DISCOVERY_DIR, 'discovery-04.jsonl')
    if os.path.exists(p4):
        for line in open(p4, encoding='utf-8'):
            try:
                blk = json.loads(line)
            except Exception:
                continue
            for it in blk.get('items', []):
                add(it.get('name', ''), it.get('href', ''), 'discovery')
                h = norm_handle(it.get('href', ''))
                if h and h in out:
                    out[h]['notes'] = (out[h]['notes'] + f' | q4: {blk.get("q","")}').strip(' |')

    # 4d) ego discovery round 5 (aviation / night / wrong-way)
    p5 = os.path.join(DISCOVERY_DIR, 'discovery-05.jsonl')
    if os.path.exists(p5):
        for line in open(p5, encoding='utf-8'):
            try:
                blk = json.loads(line)
            except Exception:
                continue
            for it in blk.get('items', []):
                add(it.get('name', ''), it.get('href', ''), 'discovery')

    # 5) snowball (competitor descriptions se mile source channels)
    snow = os.path.join(C.LIB, 'snowball.csv')
    for r in C.load_csv(snow):
        add(r.get('name', ''), r.get('url', ''), 'snowball')
        h = norm_handle(r.get('url', ''))
        if h and h in out:
            n = r.get('n_mentions', '')
            seen = (r.get('seen_in', '') or '')[:40]
            out[h]['notes'] = (out[h]['notes'] + f' | mentioned {n}x by {seen}').strip(' |')

    # use decision
    for h, r in out.items():
        if not r['use']:
            if r['type'] in ('agency', 'foia'):
                r['use'] = 'yes'
            elif r['type'] in ('media', 'compiler', 'junk'):
                r['use'] = 'no'
            else:
                r['use'] = 'review'
    return out


def main():
    rows = collect()
    # agency pehle, phir foia, phir review
    order = {'agency': 0, 'foia': 1, 'unknown': 2, 'media': 3, 'compiler': 4, 'junk': 5}
    rows = sorted(rows.values(), key=lambda r: (order.get(r['type'], 9), r['name'].lower()))
    n = C.save_csv(C.SOURCES, rows)
    cnt = {}
    for r in rows:
        cnt[r['type']] = cnt.get(r['type'], 0) + 1
    print(f'sources.csv: {n} channels')
    print('by type:', dict(sorted(cnt.items(), key=lambda kv: -kv[1])))
    print('use=yes:', sum(1 for r in rows if r['use'] == 'yes'))
    print('use=review:', sum(1 for r in rows if r['use'] == 'review'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
