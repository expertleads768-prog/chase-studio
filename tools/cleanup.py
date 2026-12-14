#!/usr/bin/env python3
"""cleanup — disk saaf rakho: render staging, runs aur clips delete karo, deliverables chhodo.

  python tools/cleanup.py --report          # kya kya jagah le raha hai
  python tools/cleanup.py --apply           # staging + runs + tmp clear
  python tools/cleanup.py --apply --clips   # project clips bhi delete (final channels mein hai)

Rules:
  C:\\chase-work\\*            render staging      -> always delete (final copy ho chuki hoti hai)
  studio/runs/*             render artifacts   -> always delete
  library/tmp/*             audio/partials     -> always delete
  videos/<slug>/clips|edit  ~300 MB per video  -> --clips ke saath
  videos/<slug>/final.mp4   duplicate of channels copy -> --clips ke saath
"""
import argparse, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

BASE = r'D:\YT videos\Police Chase'
STAGING = r'C:\chase-work'


def size(path):
    t = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                t += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return t


def report():
    rows = [('C staging', STAGING), ('studio/runs', os.path.join(C.ROOT, 'studio', 'runs')),
            ('library/tmp', os.path.join(C.LIB, 'tmp')), ('videos (working)', os.path.join(BASE, 'videos')),
            ('channels (deliverable)', os.path.join(BASE, 'channels'))]
    for name, p in rows:
        print(f'{name:24} {(size(p) / 1e9) if os.path.exists(p) else 0:8.1f} GB   {p}')
    for d in ('C', 'D'):
        try:
            u = shutil.disk_usage(d + ':\\')
            print(f'{d}: free {u.free / 1e9:.1f} GB / {u.total / 1e9:.1f} GB')
        except OSError:
            pass


def wipe(path):
    if not os.path.exists(path):
        return 0
    n = size(path)
    for item in os.listdir(path):
        p = os.path.join(path, item)
        try:
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        except OSError as e:
            print('  skip', p, e)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--clips', action='store_true')
    a = ap.parse_args()
    if a.report or not a.apply:
        report()
        return 0
    freed = wipe(STAGING) + wipe(os.path.join(C.ROOT, 'studio', 'runs')) + wipe(os.path.join(C.LIB, 'tmp'))
    print(f'staging/runs/tmp: {freed / 1e9:.1f} GB free')
    if a.clips:
        vroot = os.path.join(BASE, 'videos')
        f2 = 0
        for d in os.listdir(vroot):
            proj = os.path.join(vroot, d)
            if not os.path.isdir(proj):
                continue
            for sub in ('clips', 'edit'):
                p = os.path.join(proj, sub)
                if os.path.exists(p):
                    f2 += size(p)
                    shutil.rmtree(p, ignore_errors=True)
            f = os.path.join(proj, 'final.mp4')
            if os.path.exists(f):
                f2 += os.path.getsize(f)
                os.remove(f)
        print(f'project clips/finals: {f2 / 1e9:.1f} GB free (channel copies safe hain)')
    report()
    return 0


if __name__ == '__main__':
    sys.exit(main())
