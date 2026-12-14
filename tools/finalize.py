#!/usr/bin/env python3
"""finalize — video ko channel folder mein daalo aur saaf karo (ek command).

  python tools/finalize.py <project> --channel "01-Pursuit-Vector" --title "02. PIT at Night"
  python tools/finalize.py <project> --channel ... --title ... --keep-clips   # clips na delete karo
  python tools/finalize.py <project> --dry-run                                # sirf plan dikhao

Kya karta hai:
  1. project/final.mp4  ->  channels/<channel>/<title>/final.mp4
  2. project/thumbs/*   ->  thumbnail-A.jpg / -B / -C  (3 sabse acche)
  3. project/metadata.md -> metadata.md
  4. cleanup: C:\\chase-work, studio/runs, library/tmp, project ke clips/ + edit/ + duplicate final.mp4
"""
import argparse, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

BASE = C.MEDIA_BASE
CH_ROOT = C.CHANNELS_DIR
STAGING = C.STAGING_DIR


def size(p):
    t = 0
    for root, _, files in os.walk(p):
        for f in files:
            try:
                t += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return t


def pick_thumbs(project):
    tdir = os.path.join(project, 'thumbs')
    if not os.path.isdir(tdir):
        return []
    t = [f for f in sorted(os.listdir(tdir))
         if f.lower().endswith(('.jpg', '.png')) and not f.startswith('src') and not f.startswith('chk')
         and f not in ('sheet.jpg', 'sheet2.jpg')]
    return [os.path.join(tdir, f) for f in t[:3]]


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
    ap.add_argument('project')
    ap.add_argument('--channel', required=True, help='channels/<channel>/ folder, e.g. 01-Pursuit-Vector')
    ap.add_argument('--title', required=True, help='video folder, e.g. "02. PIT at Night"')
    ap.add_argument('--keep-clips', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    proj = os.path.abspath(a.project)
    final = os.path.join(proj, 'final.mp4')
    meta = os.path.join(proj, 'metadata.md')
    thumbs = pick_thumbs(proj)
    dest = os.path.join(CH_ROOT, a.channel, a.title)

    print('project :', proj)
    print('final   :', 'ok' if os.path.exists(final) else 'MISSING', final)
    print('metadata:', 'ok' if os.path.exists(meta) else 'MISSING')
    print('thumbs  :', len(thumbs), [os.path.basename(t) for t in thumbs])
    print('dest    :', dest)
    if a.dry_run:
        return 0
    if not os.path.exists(final):
        print('final.mp4 nahi mila — pehle render karo'); return 1

    os.makedirs(dest, exist_ok=True)
    shutil.copy2(final, os.path.join(dest, 'final.mp4'))
    for i, t in enumerate(thumbs):
        shutil.copy2(t, os.path.join(dest, f'thumbnail-{chr(65 + i)}.jpg'))
    if os.path.exists(meta):
        shutil.copy2(meta, os.path.join(dest, 'metadata.md'))
    print('placed  :', os.listdir(dest))

    freed = wipe(STAGING) + wipe(os.path.join(C.ROOT, 'studio', 'runs')) + wipe(os.path.join(C.LIB, 'tmp'))
    if not a.keep_clips:
        for sub in ('clips', 'edit'):
            p = os.path.join(proj, sub)
            if os.path.exists(p):
                freed += size(p)
                shutil.rmtree(p, ignore_errors=True)
        if os.path.exists(final):
            freed += os.path.getsize(final)
            os.remove(final)
    print(f'cleaned : {freed / 1e9:.1f} GB free')
    try:
        probe_dir = STAGING if os.path.exists(STAGING) else os.path.dirname(STAGING) or C.ROOT
        u = shutil.disk_usage(probe_dir)
        print(f'staging disk free {u.free / 1e9:.1f} GB')
    except OSError:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
