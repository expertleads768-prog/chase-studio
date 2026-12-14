#!/usr/bin/env python3
"""thumb_styles — chase niche ke broadcast-grade thumbnail LAYOUTS (1920x1080, deterministic).

Ustad ke pro_thumb.py ke standard par: real frame + HDR contrast punch + multi-pass soft shadow +
crisp white-bordered red arrow + zero text overlaps + optional --highlight word & --enhance.

  python tools/thumb_styles.py sheet <frame.jpg> --text "NO WAY OUT"           # 12 styles ek grid mein
  python tools/thumb_styles.py make <frame.jpg> --style 04-pill --text "SPIKED" --out t.jpg
  python tools/thumb_styles.py make <f1.jpg> --second <f2.jpg> --style 11-split2 --text "DOUBLE PIT" --out t.jpg
  python tools/thumb_styles.py list

Rules (handbook 6.10): real frame, hero 40-60%, 1-3 BADE lafz, ek red arrow, koi fake AI scene nahi.
"""
import argparse, math, os, re, sys, textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

W, H = 1920, 1080
NO_ARROW = False
WHITE = (248, 248, 246)
AMBER = (255, 192, 16)
RED = (232, 24, 34)
BLACK = (10, 12, 16)
SLATE = (18, 22, 28)

FONT_CANDIDATES = {
    'black': [
        r'C:\Windows\Fonts\ariblk.ttf', r'C:\Windows\Fonts\seguibl.ttf', r'C:\Windows\Fonts\impact.ttf',
        '/System/Library/Fonts/Supplemental/Arial Black.ttf', '/Library/Fonts/Arial Black.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ],
    'impact': [
        r'C:\Windows\Fonts\impact.ttf', r'C:\Windows\Fonts\ariblk.ttf',
        '/System/Library/Fonts/Supplemental/Impact.ttf', '/Library/Fonts/Impact.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ],
    'bold': [
        r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\segoeuib.ttf',
        '/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/Library/Fonts/Arial Bold.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ],
    'cond': [
        r'C:\Windows\Fonts\bahnschrift.ttf', r'C:\Windows\Fonts\impact.ttf', r'C:\Windows\Fonts\arialbd.ttf',
        '/System/Library/Fonts/Supplemental/Arial Bold.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ],
}


def _pil():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
    return Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


def font(kind, size):
    _, _, ImageFont, _, _ = _pil()
    for p in FONT_CANDIDATES.get(kind, FONT_CANDIDATES['black']):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                continue
    return ImageFont.load_default()


def fit_cover(im, tw, th, focus_x=0.5, focus_y=0.45):
    Image, *_ = _pil()
    w, h = im.size
    tr, r = tw / th, w / h
    if r > tr:
        nw = int(h * tr)
        left = int((w - nw) * focus_x)
        left = max(0, min(w - nw, left))
        im = im.crop((left, 0, left + nw, h))
    else:
        nh = int(w / tr)
        top = int((h - nh) * focus_y)
        top = max(0, min(h - nh, top))
        im = im.crop((0, top, w, top + nh))
    return im.resize((tw, th), Image.LANCZOS)


def load(path):
    Image, _, _, _, ImageEnhance = _pil()
    im = Image.open(path).convert('RGB')
    im = fit_cover(im, W, H, 0.5, 0.5)
    im = ImageEnhance.Contrast(im).enhance(1.14)
    im = ImageEnhance.Color(im).enhance(1.16)
    im = ImageEnhance.Sharpness(im).enhance(1.26)
    return im


def grad(im, where='bottom', h=440, alpha=215):
    """Smooth dark scrim gradient (bottom, top, or left) without mutating input."""
    Image, ImageDraw, *_ = _pil()
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if where == 'bottom':
        for i in range(h):
            y = H - 1 - i
            a = int(alpha * (1 - i / h) ** 1.45)
            d.line([(0, y), (W, y)], fill=(8, 10, 14, a))
    elif where == 'top':
        for y in range(h):
            a = int(alpha * (1 - y / h) ** 1.45)
            d.line([(0, y), (W, y)], fill=(8, 10, 14, a))
    elif where == 'left':
        for x in range(h):
            a = int(alpha * (1 - x / h) ** 1.35)
            d.line([(x, 0), (x, H)], fill=(8, 10, 14, a))
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def _segments(txt, highlight='', base_col=WHITE, hl_col=AMBER):
    if not highlight:
        return [(txt, base_col)]
    m = re.search(re.escape(highlight), txt, re.I)
    if not m:
        return [(txt, base_col)]
    segs = []
    if m.start() > 0:
        segs.append((txt[:m.start()], base_col))
    segs.append((txt[m.start():m.end()], hl_col))
    if m.end() < len(txt):
        segs.append((txt[m.end():], base_col))
    return segs


def fit(s, kind, maxw, start, floor=58, stroke=12):
    Image, ImageDraw, *_ = _pil()
    d = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    size = int(start)
    while size > floor:
        ff = font(kind or 'black', size)
        bb = d.textbbox((0, 0), s, font=ff, stroke_width=stroke)
        if (bb[2] - bb[0]) <= maxw:
            return ff, size, bb[2] - bb[0], bb[3] - bb[1]
        size -= 6
    ff = font(kind or 'black', floor)
    bb = d.textbbox((0, 0), s, font=ff, stroke_width=stroke)
    return ff, floor, bb[2] - bb[0], bb[3] - bb[1]


def draw_text(im, xy, s, f, fill=WHITE, stroke=12, align='left', highlight='', hl_col=AMBER):
    """Broadcast-grade typography with Gaussian-blurred drop shadow + thick crisp black stroke."""
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    segs = _segments(s, highlight, fill, hl_col)
    d0 = ImageDraw.Draw(im)
    bb = d0.textbbox((0, 0), s, font=f, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x, y = int(xy[0]), int(xy[1])
    if align == 'center':
        cx = x - tw // 2
    elif align == 'right':
        cx = x - tw
    else:
        cx = x

    # Soft Gaussian drop shadow
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    tx = cx
    for part, _ in segs:
        sd.text((tx + 6, y + 9), part, font=f, fill=(0, 0, 0, 225),
                stroke_width=stroke + 3, stroke_fill=(0, 0, 0, 225))
        tx += d0.textlength(part, font=f)
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    out = Image.alpha_composite(im.convert('RGBA'), sh)

    # Crisp main stroke + fill
    md = ImageDraw.Draw(out)
    tx = cx
    for part, col in segs:
        c = col + (255,) if len(col) == 3 else col
        md.text((tx, y), part, font=f, fill=c, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        tx += d0.textlength(part, font=f)
    return out.convert('RGB'), th


def draw_arrow(im, p0, p1, width=32, head_len=74, head_w=82, colour=RED):
    """Crisp broadcast red arrow with Gaussian drop shadow and thick white outline (pro_thumb style)."""
    if NO_ARROW:
        return im
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 10:
        return im
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    base_pt = (p1[0] - ux * head_len, p1[1] - uy * head_len)
    poly = [
        (p0[0] + px * (width / 2), p0[1] + py * (width / 2)),
        (base_pt[0] + px * (width / 2), base_pt[1] + py * (width / 2)),
        (base_pt[0] + px * (head_w / 2), base_pt[1] + py * (head_w / 2)),
        p1,
        (base_pt[0] - px * (head_w / 2), base_pt[1] - py * (head_w / 2)),
        (base_pt[0] - px * (width / 2), base_pt[1] - py * (width / 2)),
        (p0[0] - px * (width / 2), p0[1] - py * (width / 2)),
    ]
    d.polygon([(x + 6, y + 8) for x, y in poly], fill=(0, 0, 0, 190))
    ov = ov.filter(ImageFilter.GaussianBlur(6))
    d2 = ImageDraw.Draw(ov)
    d2.polygon(poly, fill=colour + (255,))
    for i in range(len(poly)):
        d2.line([poly[i], poly[(i + 1) % len(poly)]], fill=(255, 255, 255, 255), width=7)
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def _arrow_side(im, hx, hy, side='right', L=280):
    p0 = (hx - L, hy - 30) if side == 'right' else (hx + L, hy - 30)
    return draw_arrow(im, p0, (hx, hy))


# ---------------------------------------------------------------- 12 layouts
def s01_hero_left(base, t, sub, hl=''):
    im = grad(base, 'bottom', 480, 225)
    f, sz, _, th = fit(t, 'black', 1240, 220, stroke=13)
    y = H - 150 - th - (88 if sub else 0)
    im, _ = draw_text(im, (80, y), t, f, WHITE, 13, 'left', hl)
    if sub:
        f2, _, _, _ = fit(sub, 'black', 1100, min(86, int(sz * 0.44)), floor=44, stroke=9)
        im, _ = draw_text(im, (84, y + th + 20), sub, f2, AMBER, 9, 'left')
    return _arrow_side(im, 1520, 390, 'right')


def s02_hero_right(base, t, sub, hl=''):
    im = grad(base, 'bottom', 460, 225)
    f, sz, _, th = fit(t, 'black', 1240, 220, stroke=13)
    y = H - 150 - th - (88 if sub else 0)
    im, _ = draw_text(im, (W - 80, y), t, f, WHITE, 13, 'right', hl)
    if sub:
        f2, _, _, _ = fit(sub, 'black', 1100, min(86, int(sz * 0.44)), floor=44, stroke=9)
        im, _ = draw_text(im, (W - 84, y + th + 20), sub, f2, AMBER, 9, 'right')
    return _arrow_side(im, 400, 400, 'left')


def s03_top_line(base, t, sub, hl=''):
    im = grad(base, 'top', 360, 220)
    f, sz, _, th = fit(t, 'black', W - 180, 156, stroke=12)
    im, _ = draw_text(im, (W // 2, 42), t, f, WHITE, 12, 'center', hl)
    if sub:
        f2, _, _, _ = fit(sub, 'black', W - 260, min(74, int(sz * 0.48)), floor=42, stroke=8)
        im, _ = draw_text(im, (W // 2, 42 + th + 18), sub, f2, AMBER, 8, 'center')
    return _arrow_side(im, 1460, 540, 'right')


def s04_pill(base, t, sub, hl=''):
    """Clean straight broadcast banner with thick black frame + soft shadow (pro_thumb style)."""
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    im = grad(base, 'bottom', 430, 220)
    f, sz, tw, th = fit(t, 'black', 1420, 148, floor=78, stroke=6)
    px, py = 54, 24
    bw, bh = tw + px * 2, th + py * 2
    x0, y0 = (W - bw) // 2, H - 135 - bh
    # Shadowed straight banner
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([x0 + 8, y0 + 10, x0 + bw + 8, y0 + bh + 10], fill=(0, 0, 0, 200))
    ov = ov.filter(ImageFilter.GaussianBlur(8))
    od2 = ImageDraw.Draw(ov)
    od2.rectangle([x0 - 6, y0 - 6, x0 + bw + 6, y0 + bh + 6], fill=(0, 0, 0, 255))
    od2.rectangle([x0, y0, x0 + bw, y0 + bh], fill=RED + (255,))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    im, _ = draw_text(im, (W // 2, y0 + py - 6), t, f, WHITE, 5, 'center')
    if sub:
        f2, _, _, th2 = fit(sub.upper(), 'black', 1500, 82, floor=48, stroke=10)
        im, _ = draw_text(im, (W // 2, y0 - th2 - 28), sub.upper(), f2, WHITE, 10, 'center')
    return im


def s05_number(base, t, sub, hl=''):
    """Broadcast speed/stat telemetry card (zero flat yellow box, zero bottom date overlap)."""
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    im = grad(base, 'top', 310, 205)
    im = grad(im, 'bottom', 260, 150)
    num = re.sub(r'[^0-9]', '', sub or '') or '130'
    unit = re.sub(r'[^A-Za-z ]', '', sub or '').strip() or 'MPH'
    fnum, _, ntw, nth = fit(num, 'impact', 420, 230, floor=140, stroke=6)
    funit = font('black', 58)
    d0 = ImageDraw.Draw(im)
    ubb = d0.textbbox((0, 0), unit.upper()[:10], font=funit)
    utw, uth = ubb[2] - ubb[0], ubb[3] - ubb[1]
    bw = max(ntw, utw) + 96
    bh = nth + uth + 76
    x0, y0 = 76, H - 170 - bh  # safely clear of bottom dashcam dates/credits
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([x0 + 8, y0 + 10, x0 + bw + 8, y0 + bh + 10], fill=(0, 0, 0, 200))
    ov = ov.filter(ImageFilter.GaussianBlur(8))
    od2 = ImageDraw.Draw(ov)
    od2.rectangle([x0, y0, x0 + bw, y0 + bh], fill=SLATE + (238,))
    od2.rectangle([x0, y0, x0 + 16, y0 + bh], fill=AMBER + (255,))
    od2.rectangle([x0, y0, x0 + bw, y0 + bh], outline=(255, 255, 255, 45), width=3)
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    im, _ = draw_text(im, (x0 + 48, y0 + 18), num, fnum, AMBER, 5, 'left')
    im, _ = draw_text(im, (x0 + 52, y0 + nth + 36), unit.upper()[:10], funit, WHITE, 5, 'left')
    f, _, _, _ = fit(t, 'black', 1240, 146, floor=72, stroke=11)
    im, _ = draw_text(im, (W - 76, 52), t, f, WHITE, 11, 'right', hl)
    return _arrow_side(im, 1480, 540, 'right')


def s06_band(base, t, sub, hl=''):
    Image, ImageDraw, *_ = _pil()
    im = base.copy()
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([0, H - 270, W, H], fill=BLACK + (232,))
    od.rectangle([0, H - 278, W, H - 270], fill=AMBER + (255,))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    maxw = W - 520 if sub else W - 160
    f, _, _, th = fit(t, 'black', maxw, 152, floor=72, stroke=8)
    im, _ = draw_text(im, (76, H - 135 - th // 2 - 8), t, f, WHITE, 8, 'left', hl)
    if sub:
        f2, _, _, th2 = fit(sub.upper(), 'black', 400, 68, floor=38, stroke=6)
        im, _ = draw_text(im, (W - 76, H - 135 - th2 // 2 - 4), sub.upper(), f2, AMBER, 6, 'right')
    return _arrow_side(im, 1500, 340, 'right')


def s07_outline(base, t, sub, hl=''):
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    im = grad(base, 'bottom', 500, 230)
    f, _, _, th = fit(t, 'black', W - 200, 235, floor=96, stroke=16)
    y = H - 160 - th - (76 if sub else 0)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((94, y + 10), t, font=f, fill=(0, 0, 0, 230), stroke_width=18, stroke_fill=(0, 0, 0, 230))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    out = Image.alpha_composite(im.convert('RGBA'), sh)
    d = ImageDraw.Draw(out)
    d.text((88, y), t, font=f, fill=(14, 16, 20, 230), stroke_width=16, stroke_fill=WHITE + (255,))
    d.text((88, y), t, font=f, fill=(14, 16, 20, 230), stroke_width=7, stroke_fill=RED + (255,))
    im = out.convert('RGB')
    if sub:
        f2, _, _, _ = fit(sub, 'black', 1200, 72, floor=42, stroke=8)
        im, _ = draw_text(im, (92, y + th + 22), sub, f2, AMBER, 8, 'left')
    return _arrow_side(im, 1520, 420, 'right')


def s08_stack_left(base, t, sub, hl=''):
    im = grad(base, 'left', 980, 225)
    im = grad(im, 'bottom', 320, 160)
    words = t.split()
    per = max(1, -(-len(words) // 2))
    lines = [' '.join(words[i:i + per]) for i in range(0, len(words), per)][:3] or [t]
    f, sz, _, lh = fit(max(lines, key=len), 'black', 920, 140, floor=72, stroke=11)
    step = lh + 26
    total_h = step * len(lines)
    y = H - 150 - total_h
    if sub:
        f2, _, _, sth = fit(sub.upper(), 'black', 880, 58, floor=36, stroke=7)
        im, _ = draw_text(im, (82, max(60, y - sth - 24)), sub.upper(), f2, (230, 232, 236), 7, 'left')
    for i, ln in enumerate(lines):
        col = WHITE if i < len(lines) - 1 else AMBER
        im, _ = draw_text(im, (80, y + i * step), ln, f, col, 11, 'left')
    return _arrow_side(im, 1500, 390, 'right')


def s09_circle(base, t, sub, hl=''):
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    im = grad(base, 'bottom', 450, 220)
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    box = [1320, 220, 1780, 680]
    od.ellipse([box[0] + 6, box[1] + 8, box[2] + 6, box[3] + 8], outline=(0, 0, 0, 210), width=26)
    ov = ov.filter(ImageFilter.GaussianBlur(7))
    od2 = ImageDraw.Draw(ov)
    od2.ellipse(box, outline=(255, 255, 255, 255), width=24)
    od2.ellipse(box, outline=RED + (255,), width=14)
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    f, sz, _, th = fit(t, 'black', 1200, 200, stroke=12)
    y = H - 150 - th - (82 if sub else 0)
    im, _ = draw_text(im, (80, y), t, f, WHITE, 12, 'left', hl)
    if sub:
        f2, _, _, _ = fit(sub, 'black', 1100, min(80, int(sz * 0.44)), floor=42, stroke=8)
        im, _ = draw_text(im, (84, y + th + 18), sub, f2, AMBER, 8, 'left')
    return im


def s10_badge(base, t, sub, hl=''):
    Image, ImageDraw, *_ = _pil()
    im = base.copy()
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([0, 0, 32, H], fill=AMBER + (255,))
    od.rectangle([32, 0, 760, H], fill=SLATE + (232,))
    od.rectangle([760, 0, 766, H], fill=(255, 255, 255, 65))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    lines = textwrap.wrap(t, width=10)[:3] or [t]
    f, _, _, lh = fit(max(lines, key=len), 'black', 630, 148, floor=68, stroke=10)
    step = lh + 26
    total_h = step * len(lines) + (90 if sub else 0)
    y0 = (H - total_h) // 2
    for i, ln in enumerate(lines):
        col = WHITE if i < len(lines) - 1 or len(lines) == 1 else AMBER
        im, _ = draw_text(im, (82, y0 + i * step), ln, f, col, 10, 'left')
    if sub:
        f2, _, _, _ = fit(sub.upper(), 'black', 620, 58, floor=36, stroke=7)
        im, _ = draw_text(im, (84, y0 + len(lines) * step + 18), sub.upper(), f2, AMBER, 7, 'left')
    return _arrow_side(im, 1520, 480, 'right')


def _second_panel(base, second):
    """If no second frame is supplied, zoom cleanly into the hero area instead of duplicating 1:1."""
    if second is not None:
        return second
    w, h = base.size
    return base.crop((int(w * 0.22), int(h * 0.22), int(w * 0.78), int(h * 0.78)))


def s11_split2(base, t, second=None, sub='', hl=''):
    """True 2-panel cover-cropped split (zero horizontal squish)."""
    Image, ImageDraw, *_ = _pil()
    div = 10
    hw = (W - div) // 2
    im = Image.new('RGB', (W, H), (255, 255, 255))
    im.paste(fit_cover(base, hw, H, 0.45, 0.50), (0, 0))
    im.paste(fit_cover(_second_panel(base, second), W - hw - div, H, 0.55, 0.50), (hw + div, 0))
    im = grad(im, 'bottom', 410, 225)
    f, _, _, th = fit(t, 'black', W - 180, 165, stroke=12)
    im, _ = draw_text(im, (W // 2, H - 140 - th), t, f, WHITE, 12, 'center', hl)
    return im


def s12_vs(base, t, second=None, sub='', hl=''):
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    div = 10
    hw = (W - div) // 2
    im = Image.new('RGB', (W, H), (255, 255, 255))
    im.paste(fit_cover(base, hw, H, 0.45, 0.50), (0, 0))
    im.paste(fit_cover(_second_panel(base, second), W - hw - div, H, 0.55, 0.50), (hw + div, 0))
    im = grad(im, 'bottom', 380, 225)
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    r = 104
    od.ellipse([W // 2 - r + 6, H // 2 - r + 8, W // 2 + r + 6, H // 2 + r + 8], fill=(0, 0, 0, 200))
    ov = ov.filter(ImageFilter.GaussianBlur(8))
    od2 = ImageDraw.Draw(ov)
    od2.ellipse([W // 2 - r - 8, H // 2 - r - 8, W // 2 + r + 8, H // 2 + r + 8], fill=(255, 255, 255, 255))
    od2.ellipse([W // 2 - r, H // 2 - r, W // 2 + r, H // 2 + r], fill=RED + (255,))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    fvs = font('black', 96)
    im, _ = draw_text(im, (W // 2, H // 2 - 58), 'VS', fvs, WHITE, 7, 'center')
    f, _, _, th = fit(t, 'black', W - 180, 156, stroke=12)
    im, _ = draw_text(im, (W // 2, H - 140 - th), t, f, WHITE, 12, 'center', hl)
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
    ap.add_argument('--highlight', default='', help='word inside --text to highlight in amber')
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
        if fn in (s11_split2, s12_vs):
            im = fn(base, a.text, second, a.sub, a.highlight)
        else:
            im = fn(base, a.text, a.sub, a.highlight)
        if a.arrow_at:
            NO_ARROW = False
            hx, hy = [float(v) for v in a.arrow_at.split(',')]
            im = _arrow_side(im, int(W * hx), int(H * hy), 'right' if hx > 0.5 else 'left')
        out = a.out or ('thumb_' + a.style + '.jpg')
        im.save(out, quality=93)
        print('wrote', out)
        return 0

    # sheet: saare 12 ek clean grid mein with dedicated label strip below each thumb
    Image, ImageDraw, *_ = _pil()
    cols, tw, th, lbl = 3, 640, 360, 44
    rows = (len(STYLES) + cols - 1) // cols
    sh = Image.new('RGB', (cols * tw, rows * (th + lbl)), (14, 16, 20))
    d = ImageDraw.Draw(sh)
    flbl = font('bold', 24)
    for i, (name, fn) in enumerate(STYLES.items()):
        try:
            if fn in (s11_split2, s12_vs):
                im = fn(base, a.text, second, a.sub, a.highlight)
            else:
                im = fn(base, a.text, a.sub, a.highlight)
        except Exception as ex:
            print('FAIL', name, ex)
            continue
        r_i, c_i = divmod(i, cols)
        x, y = c_i * tw, r_i * (th + lbl)
        sh.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        d.text((x + 12, y + th + 8), name, font=flbl, fill=(255, 192, 16))
    out = a.out or 'thumb_styles_sheet.jpg'
    sh.save(out, quality=91)
    print('wrote', out, f'({cols}x{rows} grid, {len(STYLES)} styles)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
