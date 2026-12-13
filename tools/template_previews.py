#!/usr/bin/env python3
"""template_previews — har template ke run se ek still utha kar preview.jpg banao.

  python tools/template_previews.py --runs "studio/runs/01-highway-exits"

Ustad ke template folder contract ka hissa: har template ke andar `preview.jpg` ho, taake
student contact sheet ke bajaye folder khol kar bhi dekh sake.
"""
import argparse, glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', default=os.path.join(C.STUDIO, 'runs', '01-highway-exits'))
    ap.add_argument('--width', type=int, default=1280)
    a = ap.parse_args()
    from PIL import Image

    runs = os.path.abspath(a.runs)
    made, skipped = 0, []
    for d in sorted(os.listdir(runs)):
        run = os.path.join(runs, d)
        # runs folder "T03" hai, template folder "T03-news-desk" — prefix se match karo
        matches = [t for t in os.listdir(os.path.join(C.STUDIO, 'templates'))
                   if t == d or t.startswith(d + '-')]
        if not matches:
            continue
        tpl = os.path.join(C.STUDIO, 'templates', matches[0])
        if not os.path.isdir(run) or not os.path.isdir(tpl):
            continue
        pngs = [p for p in glob.glob(os.path.join(run, '**', '*.png'), recursive=True)
                if os.sep + 'plates' + os.sep not in p]
        if not pngs:
            skipped.append(d); continue

        def rank(p):
            # ~23 s wali still (chapter card) sab se achi preview hoti hai
            m = re.search(r'_(\d+(?:\.\d+)?)s\.png$', p)
            t = float(m.group(1)) if m else 9999
            return (0 if abs(t - 23) < 1.5 else 1, abs(t - 23))
        pick = sorted(pngs, key=rank)[0]
        im = Image.open(pick).convert('RGB')
        if im.width > a.width:
            im = im.resize((a.width, round(im.height * a.width / im.width)), Image.LANCZOS)
        out = os.path.join(tpl, 'preview.jpg')
        im.save(out, quality=88)
        made += 1
        print(f'{d:22} <- {os.path.basename(pick):34} -> preview.jpg')
    print(f'\n{made} previews bane' + (f' | skip: {skipped}' if skipped else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
