#!/usr/bin/env python3
"""pack_library — library ko ship karne layak banao (manifest + coverage + shards).

  python tools/pack_library.py                # library/.files.json + coverage + index check
  python tools/pack_library.py --shards 40    # index.csv ko 40 MB shards mein (bara ho to)

Kyun: ustad ne library ko R2 par rakha tha aur client sirf badli hui files leta hai (sha256 diff).
Yahan wohi manifest banta hai — baad mein license/R2 lage to seedha kaam aayega.
"""
import argparse, csv, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

SHIP = ['index.csv', 'sources.csv', 'coverage-report.csv', 'competitor_videos.csv', 'theme.json']


def sha(path, buf=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shards', type=int, default=0)
    a = ap.parse_args()

    files = {}
    for name in SHIP:
        p = os.path.join(C.LIB, name)
        if os.path.exists(p):
            files[f'library/{name}'] = sha(p)
    for name in ('used.json', 'raw'):
        pass
    # niche + docs bhi (chhote hain, magar student ko chahiye)
    for sub in ('niche', 'docs'):
        d = os.path.join(C.ROOT, sub)
        if os.path.isdir(d):
            for root, _, fs in os.walk(d):
                for f in fs:
                    if f.endswith(('.md', '.json')):
                        p = os.path.join(root, f)
                        files[os.path.relpath(p, C.ROOT).replace('\\', '/')] = sha(p)
    C.save_json(os.path.join(C.LIB, '.files.json'), files)

    idx = C.INDEX
    mb = os.path.getsize(idx) / 1e6 if os.path.exists(idx) else 0
    print(f'.files.json: {len(files)} files | index.csv {mb:.1f} MB')
    if a.shards and mb > 0:
        rows = C.load_csv(idx)
        per = max(1, len(rows) // a.shards)
        outdir = os.path.join(C.LIB, 'shards')
        os.makedirs(outdir, exist_ok=True)
        for i in range(0, len(rows), per):
            n = i // per
            C.save_csv(os.path.join(outdir, f'index-{n:02d}.csv'), rows[i:i + per])
        print(f'shards: {len(os.listdir(outdir))} files in library/shards/')
    return 0


if __name__ == '__main__':
    sys.exit(main())
