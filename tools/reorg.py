#!/usr/bin/env python3
"""reorg — videos ko channel-wise folders mein lagao (final.mp4 + 3 thumbs + metadata.md).

Structure:
  D:\\YT videos\\Police Chase\\channels\\<NN-Channel Name>\\<NN. Video Title>\\
        final.mp4
        thumbnail-A.jpg / thumbnail-B.jpg / thumbnail-C.jpg
        metadata.md
  working files  ->  D:\\YT videos\\Police Chase\\_work\\<slug>\\   (delete-safe archive)

  python tools/reorg.py --plan          # sirf dikhao
  python tools/reorg.py --apply
"""
import argparse, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

BASE = r'D:\YT videos\Police Chase'
CH_ROOT = os.path.join(BASE, 'channels')
WORK_ROOT = os.path.join(BASE, '_work')

# slug -> (channel number+name, video title)
MAP = {
    '01-highway-exits': ('02-Dust-and-Diesel', '01. Highway to Dirt'),
    '04-pit-six': ('01-Pursuit-Vector', '01. Six Ways a PIT Ends'),
    '09-stolen': ('04-Stolen-Plate', '01. Six Stolen Cars, Six Endings'),
    '11-spike': ('03-Spike-Response', '01. Six Spike Strips, Six Endings'),
    '12-ch01-pilot': ('01-Pursuit-Vector', '02. PIT at Night: 120 MPH'),
    '13-ch04-pilot': ('04-Stolen-Plate', '02. LoJack to Highway Foot Chase'),
    '14-ch03-pilot': ('03-Spike-Response', '02. Truckers and a Double TVI'),
}
THUMB_NAMES = ['thumbnail-A.jpg', 'thumbnail-B.jpg', 'thumbnail-C.jpg']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--copy-only', action='store_true', help='original videos ko chhero nahi, sirf copy karo')
    a = ap.parse_args()
    src_root = os.path.join(BASE, 'videos')
    rows = []
    for slug, (chan, title) in MAP.items():
        src = os.path.join(src_root, slug)
        final = os.path.join(src, 'final.mp4')
        if not os.path.exists(final):
            alt = os.path.join(src, 'edit', 'full_v3.mp4')
            final = alt if os.path.exists(alt) else None
        thumbs = []
        tdir = os.path.join(src, 'thumbs')
        if os.path.isdir(tdir):
            thumbs = sorted([f for f in os.listdir(tdir) if f.lower().endswith(('.jpg', '.png')) and not f.startswith('src')])
        rows.append((slug, chan, title, final, thumbs, os.path.exists(os.path.join(src, 'metadata.md'))))

    for slug, chan, title, final, thumbs, meta in rows:
        print(f"{slug:18} -> channels/{chan}/{title}")
        print(f"   final: {'ok' if final else 'MISSING'} | thumbs: {len(thumbs)} | metadata: {'ok' if meta else 'MISSING'}")
        if not final:
            continue
        if a.apply:
            dest = os.path.join(CH_ROOT, chan, re.sub(r'[<>:"/\\|?*]', '-', title))
            os.makedirs(dest, exist_ok=True)
            shutil.copy2(final, os.path.join(dest, 'final.mp4'))
            for i, t in enumerate(thumbs[:3]):
                shutil.copy2(os.path.join(src_root, slug, 'thumbs', t), os.path.join(dest, THUMB_NAMES[i]))
            m = os.path.join(src_root, slug, 'metadata.md')
            if os.path.exists(m):
                shutil.copy2(m, os.path.join(dest, 'metadata.md'))
            # working files archive
            wdest = os.path.join(WORK_ROOT, slug)
            if not a.copy_only and not os.path.exists(wdest):
                shutil.move(src, wdest)
            print('   moved')
    if a.apply:
        print('\ndone. channel rooys:', os.path.join(CH_ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
