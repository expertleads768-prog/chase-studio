#!/usr/bin/env python3
"""script_check — script ka gate (words, structure, banned phrases, credits, "not shown").

  python tools/script_check.py "D:\\YT videos\\Police Chase\\videos\\03-rural\\script.md" --minutes 22 --cases 5
  python tools/script_check.py <script.md> --plan <plan.json>     # plan se cases/minutes khud

Kya check karta hai:
  - word count vs target (80 wpm × runtime, ±10%)
  - cold open 40-60 words
  - har case ke liye place/agency/source line
  - "alleged" / "not shown" ka istemal (jahan zaroori)
  - banned: "insane", "crazy", "you won't believe", "shocking" (khaali clickbait)
  - koi speed claim bina source? (--strict)
Exit 1 = FAIL.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

BANNED = ['insane', 'you won\'t believe', 'you wont believe', 'shocking', 'crazy', 'mind blowing',
          'must watch', 'gone wrong!!']
LEGAL = ['alleged', 'charged with', 'according to the report', 'not shown', 'presumed innocent',
         'reported outcome', 'according to', 'not visible']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script')
    ap.add_argument('--minutes', type=float, default=0)
    ap.add_argument('--cases', type=int, default=0)
    ap.add_argument('--plan', default='')
    ap.add_argument('--strict', action='store_true')
    a = ap.parse_args()

    if not os.path.exists(a.script):
        print('script nahi mila'); return 2
    text = open(a.script, encoding='utf-8').read()
    # narration = script_voice.txt (agar ho) warna markdown tables/headings hata kar
    vp = os.path.join(os.path.dirname(a.script), 'script_voice.txt')
    if os.path.exists(vp):
        voice = open(vp, encoding='utf-8').read()
    else:
        voice = re.sub(r'^\s*\|.*$', '', text, flags=re.M)
        voice = re.sub(r'^#.*$', '', voice, flags=re.M)
    words = len(re.findall(r"[A-Za-z0-9']+", voice))
    body = re.sub(r'^\s*\|.*$', '', text, flags=re.M)
    body = re.sub(r'^#.*$', '', body, flags=re.M)

    mins, cases = a.minutes, a.cases
    if a.plan and os.path.exists(a.plan):
        p = json.load(open(a.plan, encoding='utf-8'))
        mins = mins or float(p.get('target_minutes') or 0)
        cases = cases or len(p.get('clips') or [])
    mins = mins or 22
    cases = cases or 5

    target = int(mins * 80)
    lo, hi = int(target * 0.9), int(target * 1.1)
    rows = []

    def add(name, val, ok, note=''):
        rows.append((name, str(val), 'PASS' if ok else 'FAIL', note))

    add('words', f'{words} (target {target} ±10%)', lo <= words <= hi, f'band {lo}-{hi}')

    # cold open: pehla paragraph
    paras = [p.strip() for p in re.split(r'\n\s*\n', voice) if p.strip()]
    first = len(re.findall(r"[A-Za-z0-9']+", paras[0])) if paras else 0
    add('cold open', f'{first} words', 25 <= first <= 90, '40-60 best')

    low = body.lower()
    hits = [b for b in BANNED if b in low]
    add('banned phrases', ', '.join(hits) or '0', not hits)

    legal = [w for w in LEGAL if w in low]
    add('legal wording', ', '.join(legal) or 'kuch nahi', len(legal) >= 1,
        'alleged / not shown / according to the report')

    n_source = len(re.findall(r'(source|agency|original footage)', low))
    add('credit lines', n_source, n_source >= cases, f'>={cases} chahiye (har case)')

    if a.strict:
        speeds = re.findall(r'\b(\d{2,3})\s?(mph|km/h)\b', low)
        add('speed claims', len(speeds), len(speeds) == 0, 'sirf verified telemetry/report se')

    fails = [r for r in rows if r[2] == 'FAIL']
    print(f'\n{a.script}\n')
    print(f"{'check':16} {'value':40} {'result':6} note")
    for n, v, s, note in rows:
        print(f'{n:16} {v[:40]:40} {s:6} {note}')
    print(f"\n{'PASS' if not fails else 'FAIL'} — {len(rows)-len(fails)}/{len(rows)}")
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
