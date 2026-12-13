#!/usr/bin/env python3
"""channels — 10 channel registry (lane, template, voice, thumbnail style, cadence).

  python tools/channels.py list
  python tools/channels.py show 03
  python tools/channels.py suggest 03          # is lane ke best unused clips
  python tools/channels.py ready               # kis channel ke paas kitna A/B supply hai

Registry: channels.json (repo root). Lane = index.csv ke themes filter.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

REG = os.path.join(C.ROOT, 'channels.json')

DEFAULT = [
    {'id': '01', 'name': 'Pursuit Vector', 'handle': '@pursuitvector', 'lane': ['pit', 'highway'],
     'template': 'T05', 'voice': 'James', 'voice_id': 'EkK5I93UQWFDigLMpZcX', 'thumb': '05-number',
     'minutes': 18.5, 'status': 'active', 'note': 'PIT + highway endings'},
    {'id': '02', 'name': 'Dust & Diesel', 'handle': '@dustanddiesel', 'lane': ['rural', 'crash'],
     'template': 'T07', 'voice': 'Brian', 'voice_id': 'nPczCjzI2devNBz1zQrb', 'thumb': '04-pill',
     'minutes': 18.5, 'status': 'active', 'note': 'dirt / off-road / field chases'},
    {'id': '03', 'name': 'Spike Response', 'handle': '@spikeresponse', 'lane': ['spike'],
     'template': 'T01', 'voice': 'George', 'voice_id': 'JBFqnCBsd6RMkjVDRZzb', 'thumb': '05-number',
     'minutes': 17.0, 'status': 'limited', 'note': 'spike strips / TVI (5 hafte supply)'},
    {'id': '04', 'name': 'Stolen Plate', 'handle': '@stolenplate', 'lane': ['stolen'],
     'template': 'T06', 'voice': 'Liam', 'voice_id': 'TX3LPaxmHKxFdv7VOQHJ', 'thumb': '06-band',
     'minutes': 17.0, 'status': 'active', 'note': 'stolen vehicles'},
    {'id': '05', 'name': 'Two Wheels Down', 'handle': '@twowheelsdown', 'lane': ['motorcycle'],
     'template': 'T11', 'voice': 'Chris', 'voice_id': 'iP95p4xoKVk53GoZ742B', 'thumb': '01-hero-left',
     'minutes': 16.0, 'status': 'active', 'note': 'motorcycle / dirt bike'},
    {'id': '06', 'name': 'Air Unit', 'handle': '@airunit', 'lane': ['helicopter', 'night'],
     'template': 'T10', 'voice': 'Roger', 'voice_id': 'CwhRBWXzGAHq8TQ4Fs17', 'thumb': '03-top-line',
     'minutes': 16.0, 'status': 'blocked', 'note': 'supply kam (10 A/B) — library barhao'},
    {'id': '07', 'name': 'Wrong Way', 'handle': '@wrongwayfiles', 'lane': ['wrongway'],
     'template': 'T03', 'voice': 'Eric', 'voice_id': 'cjVigY5qzO86Huf0OWal', 'thumb': '09-circle',
     'minutes': 16.0, 'status': 'blocked', 'note': 'supply kam (17 A/B)'},
    {'id': '08', 'name': 'County Line', 'handle': '@countyline', 'lane': ['multi', 'city'],
     'template': 'T09', 'voice': 'Callum', 'voice_id': 'N2lVS1w4EtoT3dr4eOWO', 'thumb': '02-hero-right',
     'minutes': 17.0, 'status': 'blocked', 'note': 'supply kam (15 A/B)'},
    {'id': '09', 'name': 'Bail Out', 'handle': '@bailout', 'lane': ['foot', 'gun'],
     'template': 'T12', 'voice': 'Sarah', 'voice_id': 'EXAVITQu4vr4xnSDxMaL', 'thumb': '08-stack-left',
     'minutes': 16.0, 'status': 'active', 'note': 'foot bailouts (gun = sirf bina gore)'},
    {'id': '10', 'name': 'Night Shift', 'handle': '@nightshiftpursuit', 'lane': ['night', 'city'],
     'template': 'T08', 'voice': 'Adam', 'voice_id': 'pNInz6obpgDQGcFmaJgB', 'thumb': '07-outline',
     'minutes': 17.0, 'status': 'blocked', 'note': 'supply kam (12 A/B)'},
]


def load():
    if os.path.exists(REG):
        return json.load(open(REG, encoding='utf-8'))
    C.save_json(REG, DEFAULT)
    return DEFAULT


def lane_rows(ch):
    rows = [r for r in C.load_csv(C.INDEX) if r.get('unique', '1') != '0']
    return [r for r in rows if any(t in (r['themes'] or '').split('|') for t in ch['lane'])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', nargs='?', default='list')
    ap.add_argument('arg', nargs='?')
    a = ap.parse_args()
    chans = load()

    if a.cmd == 'list' or a.cmd == 'ready':
        print(f"{'id':>2} {'name':22} {'lane':22} {'tpl':>4} {'voice':7} {'thumb':12} {'A/B':>5} {'weeks':>6} status")
        print('-' * 108)
        for ch in chans:
            rows = lane_rows(ch)
            ab = [r for r in rows if r['tier'] in ('A', 'B')]
            print(f"{ch['id']:>2} {ch['name'][:22]:22} {'+'.join(ch['lane'])[:22]:22} {ch['template']:>4} "
                  f"{ch['voice'][:7]:7} {ch['thumb'][:12]:12} {len(ab):>5} {len(ab)/6:>6.1f} {ch['status']}")
        return 0

    if a.cmd == 'show' and a.arg:
        ch = next((c for c in chans if c['id'] == a.arg), None)
        if not ch:
            print('channel nahi mila'); return 1
        rows = lane_rows(ch)
        ab = [r for r in rows if r['tier'] in ('A', 'B')]
        print(json.dumps(ch, indent=1, ensure_ascii=False))
        print(f"clips {len(rows)} | A/B {len(ab)} | channels {len({r['channel'] for r in rows})}")
        return 0

    if a.cmd == 'suggest' and a.arg:
        ch = next((c for c in chans if c['id'] == a.arg), None)
        rows = sorted([r for r in lane_rows(ch) if r['tier'] in ('A', 'B')], key=lambda r: -float(r['score']))[:8]
        for r in rows:
            print(f"{r['tier']} {float(r['score']):.0f} {int(r['views']):>9,}v {r['channel'][:22]:22} {r['video_id']} {r['title'][:50]}")
        return 0

    print('commands: list | show <id> | suggest <id> | ready')
    return 0


if __name__ == '__main__':
    sys.exit(main())
