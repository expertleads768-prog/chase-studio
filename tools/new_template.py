#!/usr/bin/env python3
"""new_template — student/owner apna template banao (built-in ko chhede bagair).

  python tools/new_template.py --from T01 --name "red frame, captions below" --set accent=#E31E24
  python tools/new_template.py --from T05 --list        # kya kya badal sakte ho

Naya folder: studio/templates/S01-<slug>/  (S-series = student, gitignored)
`based_on` field record hota hai taake pata rahe kis template se bana.
"""
import argparse, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

TPL = os.path.join(C.STUDIO, 'templates')


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40] or 'custom'


def next_s():
    os.makedirs(TPL, exist_ok=True)
    nums = [int(m.group(1)) for d in os.listdir(TPL)
            if (m := re.match(r'S(\d+)-', d))]
    return f'S{(max(nums) + 1 if nums else 1):02d}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='src', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('--set', nargs='*', default=[], help='dot.path=value')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()

    src = os.path.join(TPL, a.src)
    sj = os.path.join(src, 'style.json')
    if not os.path.exists(sj):
        alts = [d for d in os.listdir(TPL) if d.lower().startswith(a.src.lower())]
        if alts:
            src = os.path.join(TPL, alts[0]); sj = os.path.join(src, 'style.json')
        else:
            print('template nahi mila:', a.src); return 1

    style = json.load(open(sj, encoding='utf-8'))
    if a.list:
        def walk(d, pre=''):
            for k, v in d.items():
                if isinstance(v, dict):
                    walk(v, pre + k + '.')
                else:
                    print(f'{pre}{k} = {v!r}')
        walk(style); return 0

    for kv in a.set:
        if '=' not in kv:
            continue
        path, val = kv.split('=', 1)
        try:
            val = json.loads(val)
        except Exception:
            pass
        cur = style
        parts = path.split('.')
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = val

    code = next_s()
    dst = os.path.join(TPL, f'{code}-{slug(a.name)}')
    shutil.copytree(src, dst, dirs_exist_ok=True)
    style['name'] = a.name
    style['based_on'] = os.path.basename(src)
    style['student'] = True
    json.dump(style, open(os.path.join(dst, 'style.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    with open(os.path.join(dst, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(f'# {a.name}\n\n`based_on: {os.path.basename(src)}` · student template ({code})\n')
    print(f'banaya: {dst}\n  based_on: {os.path.basename(src)}\n  badla: {a.set or "kuch nahi"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
