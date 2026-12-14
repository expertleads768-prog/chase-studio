#!/usr/bin/env python3
"""thumb — real frame chuno + deterministic thumbnail banao (koi AI account nahi chahiye).

  python tools/thumb.py frames <video> --n 12 --out package/frames
  python tools/thumb.py sheet  <frames_dir>                    # contact sheet (khud dekhne ke liye)
  python tools/thumb.py make   <frame.jpg> --text "STUCK" --sub "IN THE MUD" --out thumb.jpg --arrow right
  python tools/thumb.py make   <frame.jpg> --text "90" --sub "MPH" --style number --out thumb.jpg

Formula (36 top videos se, handbook 6.10): ek bada hero vehicle (frame ka 40-60%), daylight,
1-2 BADE lafz, ek red arrow. AI "recreate" nahi — sirf real frame + halka retouch.
"""
import argparse, glob, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

FONT_PATHS = [
    r'C:\Windows\Fonts\ariblk.ttf', r'C:\Windows\Fonts\impact.ttf',
    r'C:\Windows\Fonts\seguibl.ttf', r'C:\Windows\Fonts\arialbd.ttf',
    '/System/Library/Fonts/Supplemental/Arial Black.ttf', '/Library/Fonts/Arial Black.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
]
AMBER = (255, 176, 0, 255)
WHITE = (245, 245, 242, 255)
RED = (227, 30, 36, 255)


def _pil():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
    return Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


def font(size, bold=True):
    Image, _, ImageFont, _, _ = _pil()
    for p in FONT_PATHS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def frames(video, n, outdir):
    import subprocess
    Image, _, _, _, _ = _pil()
    from PIL import ImageStat, ImageFilter
    os.makedirs(outdir, exist_ok=True)
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', video], capture_output=True, text=True)
    dur = float((p.stdout or '0').strip() or 0)
    if dur <= 0:
        print('duration nahi mili'); return 1
    picks, scored = [], []
    # 5% se 95% ke darmiyan, evenly + thoda jitter
    for i in range(n):
        t = dur * 0.05 + (dur * 0.9) * (i / max(n - 1, 1))
        f = os.path.join(outdir, f'f{i:02d}.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', video,
                        '-frames:v', '1', '-vf', 'scale=640:-2', f], capture_output=True)
        if not os.path.exists(f):
            continue
        im = Image.open(f).convert('L')
        sharp = ImageStat.Stat(im.filter(ImageFilter.FIND_EDGES)).stddev[0]
        bright = ImageStat.Stat(im).mean[0]
        # Center hero zone (middle 50%) sharpness + brightness — reject pitch-black empty night roads
        cw, ch = im.size
        center = im.crop((cw // 4, ch // 4, (cw * 3) // 4, (ch * 3) // 4))
        c_sharp = ImageStat.Stat(center.filter(ImageFilter.FIND_EDGES)).stddev[0]
        c_bright = ImageStat.Stat(center).mean[0]
        if bright < 28 or c_bright < 22:
            b_mult = 0.12
        elif 48 <= bright <= 205:
            b_mult = 1.0
        else:
            b_mult = 0.55
        score = (sharp * 0.4 + c_sharp * 0.6) * b_mult
        scored.append((score, f, t, sharp, bright))
    scored.sort(reverse=True)
    keep = scored[:min(6, len(scored))]
    print(f'{len(scored)} frames nikale, top 6:')
    for s, f, t, sh, br in keep:
        print(f'  {C.hms(t):>8}  sharp {sh:5.1f}  bright {br:5.1f}  {os.path.basename(f)}')
    C.save_json(os.path.join(outdir, 'frames.json'),
                [{'file': os.path.basename(f), 't': t, 'sharp': round(sh, 1), 'bright': round(br, 1)}
                 for s, f, t, sh, br in keep])
    return 0


def sheet(frames_dir, out=None):
    Image, ImageDraw, _, _, _ = _pil()
    files = sorted([f for f in glob.glob(os.path.join(frames_dir, 'f*.jpg'))])
    if not files:
        print('frames nahi mile'); return 1
    cols, th_w = 3, 640
    th_h = 360
    rows = math.ceil(len(files) / cols)
    sh = Image.new('RGB', (cols * th_w, rows * th_h), (20, 22, 26))
    d = ImageDraw.Draw(sh)
    for i, f in enumerate(files):
        im = Image.open(f).convert('RGB').resize((th_w, th_h))
        x, y = (i % cols) * th_w, (i // cols) * th_h
        sh.paste(im, (x, y))
        d.text((x + 8, y + 8), os.path.basename(f), font=font(22), fill=(255, 255, 255))
    out = out or os.path.join(frames_dir, 'sheet.jpg')
    sh.save(out, quality=88)
    print('wrote', out)
    return 0


def make(frame, text, sub, out, arrow='right', style='word', arrow_at='', hero=None):
    Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance = _pil()
    W, H = 1920, 1080
    im = Image.open(frame).convert('RGB')
    # cover crop
    sc = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
    left = (im.width - W) // 2
    top = (im.height - H) // 2
    im = im.crop((left, top, left + W, top + H))

    # halka retouch: contrast + saturation + sharpness (real footage jaisa lagna chahiye)
    im = ImageEnhance.Contrast(im).enhance(1.10)
    im = ImageEnhance.Color(im).enhance(1.12)
    im = ImageEnhance.Sharpness(im).enhance(1.25)

    # vignette / bottom gradient (text padhne ke liye)
    grad = Image.new('L', (1, H), 0)
    for y in range(H):
        grad.putpixel((0, y), int(150 * max(0, (y - H * 0.45) / (H * 0.55)) ** 1.5))
    grad = grad.resize((W, H))
    dark = Image.new('RGB', (W, H), (8, 9, 11))
    im = Image.composite(dark, im, grad.point(lambda v: int(v * 0.75)))

    d = ImageDraw.Draw(im, 'RGBA')
    main = (text or '').strip().upper()
    sub = (sub or '').strip().upper()

    text_top = 1080 - 640
    if style == 'number':
        fs = 560
        f_main = font(fs)
        tw = d.textlength(main, font=f_main)
        # amber block + huge number
        pad = 34
        d.rectangle([70, H - 640, 70 + tw + pad * 2, H - 640 + fs + pad], fill=AMBER)
        d.text((70 + pad, H - 640 + pad * 0.4), main, font=f_main, fill=(20, 20, 20, 255))
        if sub:
            f_sub = font(150)
            d.text((86, H - 640 + fs + pad + 26), sub, font=f_sub, fill=WHITE,
                   stroke_width=8, stroke_fill=(0, 0, 0, 255))
    else:
        fs = 250 if len(main) <= 12 else 190 if len(main) <= 18 else 140
        while True:
            f_main = font(fs)
            tww = d.textlength(main, font=f_main)
            if tww <= W - 180 or fs <= 90:
                break
            fs -= 8
        y = H - 300 - fs
        text_top = y
        d.text((90, y), main, font=f_main, fill=WHITE, stroke_width=12, stroke_fill=(0, 0, 0, 255))
        if sub:
            f_sub = font(int(fs * 0.48))
            d.text((96, y + fs + 10), sub, font=f_sub, fill=AMBER, stroke_width=9, stroke_fill=(0, 0, 0, 255))

    # red arrow (7-point, seedha) — head `--arrow-at x,y` (0-1) par, dum frame ke kinare se
    if arrow in ('right', 'left', 'at'):
        hx, hy = 0.80, 0.42
        if arrow_at:
            try:
                hx, hy = [float(v) for v in arrow_at.split(',')]
            except Exception:
                pass
        if arrow == 'left':
            hx = 0.22
        ax, ay = int(W * hx), int(H * hy)
        L, HW, TW = 300, 92, 34
        ay = min(ay, max(120, text_top - HW - 16))
        s = -1.0 if hx > 0.5 else 1.0
        L, HW, TW = 300, 92, 34
        pts = [(ax, ay), (ax + s * L * 0.45, ay - HW), (ax + s * L * 0.45, ay - TW),
               (ax + s * L, ay - TW), (ax + s * L, ay + TW), (ax + s * L * 0.45, ay + TW),
               (ax + s * L * 0.45, ay + HW)]
        d.polygon(pts, fill=RED)

    im.save(out, quality=92)
    print('wrote', out)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['frames', 'sheet', 'make'])
    ap.add_argument('arg')
    ap.add_argument('--n', type=int, default=12)
    ap.add_argument('--out', default='')
    ap.add_argument('--text', default='')
    ap.add_argument('--sub', default='')
    ap.add_argument('--arrow', default='right', choices=['right', 'left', 'none'])
    ap.add_argument('--style', default='word', choices=['word', 'number'])
    ap.add_argument('--arrow-at', default='', help='head position 0-1, e.g. 0.55,0.60')
    a = ap.parse_args()
    if a.cmd == 'frames':
        out = a.out or os.path.join(os.path.dirname(a.arg), 'frames')
        return frames(a.arg, a.n, out)
    if a.cmd == 'sheet':
        return sheet(a.arg, a.out or None)
    return make(a.arg, a.text, a.sub, a.out or 'thumb.jpg', a.arrow, a.style, a.arrow_at)


if __name__ == '__main__':
    sys.exit(main())

