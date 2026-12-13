#!/usr/bin/env python3
"""thumb_styles — chase niche ke thumbnail LAYOUTS (deterministic, koi AI nahi).

Ustad ke pro_thumb.py ka tareeqa: real frame + text segments (highlight) + red arrow + gradient.
Yahan wohi 12 layouts hain, magar chase ke liye (vehicle hero, speed, dust, police lights).

  python tools/thumb_styles.py sheet <frame.jpg> --text "NO WAY OUT"           # 12 styles ek grid mein
  python tools/thumb_styles.py make <frame.jpg> --style 04-pill --text "SPIKED" --out t.jpg
  python tools/thumb_styles.py list

Rules (handbook 6.10): real frame, hero 40-60%, 1-2 BADE lafz, ek red arrow, koi fake AI scene nahi.
"""
import argparse, os, re, sys, textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

W, H = 1920, 1080
NO_ARROW = False
WHITE = (245, 245, 242)
AMBER = (255, 176, 0)
RED = (227, 30, 36)
BLACK = (12, 13, 16)
FONTS = {'black': r'C:\Windows\Fonts\ariblk.ttf', 'impact': r'C:\Windows\Fonts\impact.ttf',
         'bold': r'C:\Windows\Fonts\arialbd.ttf', 'cond': r'C:\Windows\Fonts\bahnschrift.ttf'}


def _pil():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
    return Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


def font(kind, size):
    Image, _, ImageFont, _, _ = _pil()
    p = FONTS.get(kind) or FONTS['black']
    try:
        return ImageFont.truetype(p, size)
    except Exception:
        return ImageFont.load_default()


def load(path):
    Image, _, _, _, ImageEnhance = _pil()
    im = Image.open(path).convert('RGB')
    sc = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
    l, t = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((l, t, l + W, t + H))
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im = ImageEnhance.Color(im).enhance(1.10)
    return im


def grad(im, where='bottom', h=420, alpha=200):
    im = im.copy()                     # base ko mutate na karo (warna styles ek doosre par chap jate hain)
    Image, _, _, ImageFilter, _ = _pil()
    from PIL import ImageDraw
    g = Image.new('L', (1, h), 0)
    d = ImageDraw.Draw(g)
    for y in range(h):
        a = int(alpha * (y / h) ** 1.6) if where == 'bottom' else int(alpha * (1 - y / h) ** 1.6)
        d.point((0, y), a)
    g = g.resize((W, h))
    dark = Image.new('RGB', (W, h), BLACK)
    if where == 'bottom':
        im.paste(Image.composite(dark, im.crop((0, H - h, W, H)), g), (0, H - h))
    else:
        im.paste(Image.composite(dark, im.crop((0, 0, W, h)), g), (0, 0))
    return im


def text(d, xy, s, f, fill=WHITE, stroke=10, anchor='la', shadow=True):
    if shadow:
        d.text((xy[0] + 4, xy[1] + 6), s, font=f, fill=(0, 0, 0, 220), anchor=anchor,
               stroke_width=stroke, stroke_fill=(0, 0, 0, 220))
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(s, f, d, maxw, start, floor=64):
    size = start
    while size > floor:
        ff = font('black', size)
        if d.textlength(s, font=ff) <= maxw:
            return ff, size
        size -= 8
    return font('black', floor), floor


def arrow(d, hx, hy, side='right', L=300, HW=92, TW=34, colour=RED):
    if NO_ARROW:
        return
    s = -1.0 if side == 'right' else 1.0
    pts = [(hx, hy), (hx + s * L * .45, hy - HW), (hx + s * L * .45, hy - TW),
           (hx + s * L, hy - TW), (hx + s * L, hy + TW), (hx + s * L * .45, hy + TW),
           (hx + s * L * .45, hy + HW)]
    d.polygon(pts, fill=colour)
    d.line(pts + [pts[0]], fill=(255, 255, 255), width=6, joint='curve')


# ---------------------------------------------------------------- 12 layouts
def s01_hero_left(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'bottom', 460)
    d = ImageDraw.Draw(im, 'RGBA')
    f, sz = fit(t, None, d, 1150, 250)
    text(d, (80, 700), t, f, WHITE, 12)
    if sub:
        text(d, (86, 700 + sz + 8), sub, font('black', int(sz * .42)), AMBER, 9)
    arrow(d, 1650, 380, 'right')
    return im


def s02_hero_right(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'bottom', 420)
    d = ImageDraw.Draw(im, 'RGBA')
    f, sz = fit(t, None, d, 1050, 230)
    text(d, (W - 80, 690), t, f, WHITE, 12, anchor='ra')
    if sub:
        text(d, (W - 86, 690 + sz + 8), sub, font('black', int(sz * .40)), AMBER, 9, anchor='ra')
    arrow(d, 300, 400, 'left')
    return im


def s03_top_line(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'top', 330, 215)
    d = ImageDraw.Draw(im, 'RGBA')
    f, sz = fit(t, None, d, W - 200, 150)
    text(d, (W // 2, 40), t, f, WHITE, 11, anchor='ma')
    if sub:
        text(d, (W // 2, 40 + sz + 6), sub, font('black', int(sz * .45)), AMBER, 8, anchor='ma')
    arrow(d, 1500, 520, 'right')
    return im


def s04_pill(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'bottom', 380, 170)
    d = ImageDraw.Draw(im, 'RGBA')
    f = fit(t, None, d, 1500, 170, floor=90)[0]
    sz = f.size
    tw = d.textlength(t, font=f)
    pad = 40
    y0 = H - 90 - sz - pad
    x0 = (W - tw) / 2 - pad
    d.rounded_rectangle([x0, y0, x0 + tw + pad * 2, y0 + sz + pad * 1.4], radius=16, fill=RED + (238,))
    text(d, (W / 2, y0 + pad * .7), t, f, WHITE, 5, anchor='ma')
    if sub:
        text(d, (W / 2, y0 - 96), sub.upper(), font('black', 64), WHITE, 8, anchor='ma')
    return im


def s05_number(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'top', 300, 200)
    d = ImageDraw.Draw(im, 'RGBA')
    num = re.sub(r'[^0-9]', '', sub or '') or '130'
    unit = re.sub(r'[^A-Za-z ]', '', sub or '').strip() or 'MPH'
    fnum = fit(num, None, d, 400, 340, floor=180)[0]
    tw = d.textlength(num, font=fnum)
    th = 340
    x0, y0 = 70, H - th - 190
    d.rectangle([x0, y0, x0 + tw + 90, y0 + th + 20], fill=AMBER)
    d.text((x0 + 45, y0 + 6), num, font=fnum, fill=BLACK)
    d.text((x0 + 44, y0 + th - 40), unit.upper()[:10], font=font('black', 58), fill=BLACK)
    f, sz = fit(t, None, d, 1200, 150, floor=70)[0], 150
    text(d, (W - 70, 60), t, f, WHITE, 10, anchor='ra')
    arrow(d, 1560, 520, 'right')
    return im


def s06_band(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = base.copy()
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([0, H - 330, W, H], fill=BLACK + (225,))
    d.rectangle([0, H - 338, W, H - 330], fill=AMBER)
    f, sz = fit(t, None, d, W - 160, 170)
    text(d, (80, H - 300), t, f, WHITE, 10)
    if sub:
        text(d, (W - 80, H - 90), sub, font('black', 64), AMBER, 7, anchor='ra')
    arrow(d, 1580, 300, 'right')
    return im


def s07_outline(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'bottom', 500)
    d = ImageDraw.Draw(im, 'RGBA')
    f, sz = fit(t, None, d, W - 220, 300)
    y = H - 220 - sz
    d.text((90, y), t, font=f, fill=(0, 0, 0, 0), stroke_width=14, stroke_fill=WHITE)
    d.text((90, y), t, font=f, fill=(0, 0, 0, 0), stroke_width=6, stroke_fill=RED)
    if sub:
        text(d, (96, y + sz + 4), sub, font('black', 70), AMBER, 8)
    arrow(d, 1600, 420, 'right')
    return im


def s08_stack_left(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'bottom', 620, 225)
    d = ImageDraw.Draw(im, 'RGBA')
    words = t.split()
    per = max(1, -(-len(words) // 2))
    lines = [' '.join(words[i:i + per]) for i in range(0, len(words), per)][:3] or [t]
    size, gap = 104, 118
    y = H - 110 - gap * len(lines)
    for i, ln in enumerate(lines):
        text(d, (80, y + i * gap), ln, font('black', size), WHITE if i < len(lines) - 1 else AMBER, 10)
    if sub:
        text(d, (84, max(70, y - 76)), sub, font('black', 52), (222, 222, 222), 6)
    arrow(d, 1600, 360, 'right')
    return im


def s09_circle(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = grad(base, 'bottom', 430)
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([1360, 250, 1800, 690], outline=RED, width=18)
    f, sz = fit(t, None, d, 1200, 220)
    text(d, (80, 700), t, f, WHITE, 12)
    if sub:
        text(d, (86, 700 + sz + 6), sub, font('black', int(sz * .42)), AMBER, 9)
    return im


def s10_badge(base, t, sub):
    Image, ImageDraw, *_ = _pil()
    im = base.copy()
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([0, 0, 40, H], fill=AMBER)
    d.rectangle([40, 0, 780, H], fill=BLACK + (218,))
    f = fit(t, None, d, 640, 150, floor=70)[0]
    lines = textwrap.wrap(t, width=10)[:3] or [t]
    y0 = H // 2 - (len(lines) * 120) // 2
    for i, ln in enumerate(lines):
        text(d, (90, y0 + i * 118), ln, f, WHITE, 9)
    if sub:
        text(d, (96, y0 + len(lines) * 118 + 6), sub, font('black', 60), AMBER, 7)
    arrow(d, 1560, 500, 'right')
    return im


def s11_split2(base, t, second, sub=None):
    """Do frames: left/right. (sheet mein second frame ke baghair duplicate.)"""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (W, H), BLACK)
    a = base.resize((W // 2 - 6, H))
    b = (second or base).resize((W // 2 - 6, H))
    im.paste(a, (0, 0))
    im.paste(b, (W // 2 + 6, 0))
    ImageDraw.Draw(im, 'RGBA').rectangle([W // 2 - 6, 0, W // 2 + 6, H], fill=(255, 255, 255))
    im = grad(im, 'bottom', 380)
    d = ImageDraw.Draw(im, 'RGBA')
    f, sz = fit(t, None, d, W - 200, 160)
    text(d, (W // 2, H - 300), t, f, WHITE, 10, anchor='ma')
    return im


def s12_vs(base, t, second=None):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (W, H), BLACK)
    im.paste(base.resize((W // 2, H)), (0, 0))
    im.paste((second or base).resize((W // 2, H)), (W // 2, 0))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([W // 2 - 110, H // 2 - 110, W // 2 + 110, H // 2 + 110], fill=RED + (240,))
    text(d, (W // 2, H // 2 - 10), 'VS', font('black', 110), WHITE, 8, anchor='mm')
    im = grad(im, 'bottom', 330)
    d = ImageDraw.Draw(im, 'RGBA')
    f, sz = fit(t, None, d, W - 200, 150)
    text(d, (W // 2, H - 220), t, f, WHITE, 10, anchor='ma')
    return im


STYLES = {
    '01-hero-left': s01_hero_left, '02-hero-right': s02_hero_right, '03-top-line': s03_top_line,
    '04-pill': s04_pill, '05-number': s05_number, '06-band': s06_band, '07-outline': s07_outline,
    '08-stack-left': s08_stack_left, '09-circle': s09_circle, '10-badge': s10_badge,
    '11-split2': s11_split2, '12-vs': s12_vs,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'make', 'sheet'])
    ap.add_argument('frame', nargs='?')
    ap.add_argument('--style', default='01-hero-left')
    ap.add_argument('--text', default='NO WAY OUT')
    ap.add_argument('--sub', default='')
    ap.add_argument('--out', default='')
    ap.add_argument('--second', default='')
    ap.add_argument('--no-arrow', action='store_true', help='style ka default arrow hatao')
    ap.add_argument('--arrow-at', default='', help='x,y (0-1) par arrow khud lagao')
    a = ap.parse_args()

    if a.cmd == 'list':
        for k in STYLES:
            print(' ', k)
        return 0

    global NO_ARROW
    NO_ARROW = a.no_arrow or bool(a.arrow_at)
    base = load(a.frame)
    second = load(a.second) if a.second else None

    if a.cmd == 'make':
        fn = STYLES.get(a.style) or STYLES['01-hero-left']
        try:
            im = fn(base, a.text, a.second and second or a.sub, a.sub) if fn in (s11_split2,) else fn(base, a.text, a.sub)
        except TypeError:
            im = fn(base, a.text, a.sub)
        if a.arrow_at:
            from PIL import ImageDraw as _ID
            NO_ARROW = False
            hx, hy = [float(v) for v in a.arrow_at.split(',')]
            arrow(_ID.Draw(im, 'RGBA'), int(W * hx), int(H * hy), 'right' if hx > .5 else 'left')
        out = a.out or ('thumb_' + a.style + '.jpg')
        im.save(out, quality=92)
        print('wrote', out)
        return 0

    # sheet: saare 12 ek grid mein
    Image, ImageDraw, ImageFont, *_ = _pil()
    cols, tw, th = 3, 620, 349
    rows = (len(STYLES) + cols - 1) // cols
    sh = Image.new('RGB', (cols * tw, rows * th + 40), BLACK)
    d = ImageDraw.Draw(sh)
    for i, (name, fn) in enumerate(STYLES.items()):
        try:
            im = fn(base, a.text, a.sub)
        except Exception as ex:
            print('FAIL', name, ex); continue
        im = im.resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * th + 40
        sh.paste(im, (x, y))
        d.text((x + 8, y - 30), name, font=font('bold', 22), fill=WHITE)
    out = a.out or 'thumb_styles_sheet.jpg'
    sh.save(out, quality=90)
    print('wrote', out, f'({cols}x{rows} grid, {len(STYLES)} styles)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
