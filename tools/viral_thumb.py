#!/usr/bin/env python3
"""viral_thumb — 16 proven 2026 viral police-chase thumbnail templates (1920x1080).

Modeled directly on 45 viral outliers across 24 young breakout channels (53K to 7.9M views):
  01-pursuit-red       (PursuitFiles33 769K)   Top-left 2-line WHITE+RED + curved red arrow
  02-supercar-tilt     (MostInsane 251K 1d)    Slanted giant WHITE Impact + curved red arrow
  03-pro-lower         (MrVajza 6.9M)          Tilted bold lowercase WHITE + curved yellow arrow
  04-bottom-duo        (poursuitcourse 339K)   Bottom bold italic RED+WHITE + curved red arrow
  05-genius-red        (0xCrimeAgent 709K)     Mid-side bold lowercase "genius" + tight curved red arrow
  06-real-hero         (MrVajza 7.5M)          Top-left tilted lowercase + curved red arrow to truck/hero
  07-shock-quote       (TotallyOutlaw 7.9M)    2-line casual shock reaction quote (no arrow)
  08-black-stamp       (speedcartel 738K)      Matte-black top documentary stamp ($20M GONE / 170 MPH)
  09-yellow-red-stack  (BlueflashPursuit)      Top-right YELLOW lowercase + RED speed + curved red arrow
  10-split-vanish      (NUH404 53K)            Before/After 2-panel split + white divider + red target ring
  11-triple-u-turn     (BackupRequested 502K)  Top-right bold lowercase + looping red arrow to rear action
  12-target-circle     (Aerial / FLIR viral)   Glowing red/white target ring + top-left WHITE+YELLOW punch
  13-vs-clash          (NUH404 336K)           2-panel split + glowing crimson bottom clash headline
  14-inset-zoom        (ClockOutCam 308K)      Circular zoomed inset bubble + curved arrow + bold yellow stat
  15-crazy-pill        (poursuitcourse 109K)   Punchy 1-word tilted lowercase + tight downward red arrow
  16-pure-action       (MindRush 1.2M / 597K)  Zero text — pure photorealistic jaw-dropping chase frame

Usage:
  python tools/viral_thumb.py list
  python tools/viral_thumb.py make --frame f.jpg --style 01-pursuit-red --text "MOMENTS BEFORE|THE PIT!" --out t.jpg
  python tools/viral_thumb.py make --ai-scene "..." --style 05-genius-red --text "genius" --out t.jpg
"""
import argparse, math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

W, H = 1920, 1080
RED = (238, 24, 34)
CRIMSON = (224, 18, 42)
YELLOW = (255, 214, 10)
AMBER = (255, 190, 16)
WHITE = (252, 252, 250)
BLACK = (8, 9, 12)

GEN_SCRIPT = os.environ.get('CHASE_IMAGE_GEN_SCRIPT') or os.path.expanduser(r'~\cli-proxy-api\scripts\gen-image.ps1')

STYLES = [
    '01-pursuit-red', '02-supercar-tilt', '03-pro-lower', '04-bottom-duo',
    '05-genius-red', '06-real-hero', '07-shock-quote', '08-black-stamp',
    '09-yellow-red-stack', '10-split-vanish', '11-triple-u-turn', '12-target-circle',
    '13-vs-clash', '14-inset-zoom', '15-crazy-pill', '16-pure-action',
]

ALIASES = {
    'pursuit-red': '01-pursuit-red',
    'supercar-tilt': '02-supercar-tilt',
    'pro-lower': '03-pro-lower',
    'bottom-duo': '04-bottom-duo',
    'genius-red': '05-genius-red',
    'real-hero': '06-real-hero',
    'shock-quote': '07-shock-quote',
    'black-stamp': '08-black-stamp',
    'yellow-red-stack': '09-yellow-red-stack',
    'split-vanish': '10-split-vanish',
    'triple-u-turn': '11-triple-u-turn',
    'target-circle': '12-target-circle',
    'vs-clash': '13-vs-clash',
    'inset-zoom': '14-inset-zoom',
    'crazy-pill': '15-crazy-pill',
    'pure-action': '16-pure-action',
}


def _pil():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
    return Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


def _font(kind, size):
    _, _, ImageFont, _, _ = _pil()
    cands = {
        'impact': [r'C:\Windows\Fonts\impact.ttf', r'C:\Windows\Fonts\ariblk.ttf', C.find_font(black=True)],
        'black': [r'C:\Windows\Fonts\ariblk.ttf', r'C:\Windows\Fonts\seguibl.ttf', C.find_font(black=True)],
        'italic': [r'C:\Windows\Fonts\arialbi.ttf', r'C:\Windows\Fonts\ariblk.ttf', C.find_font(black=True)],
        'bold': [r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\segoeuib.ttf', C.find_font(bold=True)],
    }.get(kind, [C.find_font(black=True)])
    for p in cands:
        if p and os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                continue
    return ImageFont.load_default()


def fit_cover(im, tw=W, th=H, fx=0.5, fy=0.5):
    Image, *_ = _pil()
    w, h = im.size
    tr, r = tw / th, w / h
    if r > tr:
        nw = int(h * tr)
        left = max(0, min(w - nw, int((w - nw) * fx)))
        im = im.crop((left, 0, left + nw, h))
    else:
        nh = int(w / tr)
        top = max(0, min(h - nh, int((h - nh) * fy)))
        im = im.crop((0, top, w, top + nh))
    return im.resize((tw, th), Image.LANCZOS)


def enhance_base(path, strong=True):
    Image, _, _, ImageFilter, ImageEnhance = _pil()
    im = fit_cover(Image.open(path).convert('RGB'), W, H)
    if strong:
        im = ImageEnhance.Contrast(im).enhance(1.16)
        im = ImageEnhance.Color(im).enhance(1.22)
        im = ImageEnhance.Sharpness(im).enhance(1.35)
        im = im.filter(ImageFilter.UnsharpMask(radius=2.0, percent=130, threshold=3))
    else:
        im = ImageEnhance.Contrast(im).enhance(1.06)
        im = ImageEnhance.Color(im).enhance(1.08)
        im = ImageEnhance.Sharpness(im).enhance(1.15)
    return im


def generate_ai_base(scene_desc, out_png, dashcam_pov=True):
    """Generate photorealistic chase action scene via local gpt-image-2 proxy (ZERO text in image)."""
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    if dashcam_pov:
        pov = (
            "Photorealistic 4K police dashcam photograph captured from inside an American state trooper cruiser "
            "(dark cruiser hood and black steel pushbar visible along the very bottom edge). "
        )
    else:
        pov = "Photorealistic 4K documentary action photograph of a real American high-speed police chase. "
    prompt = (
        f"{pov}Scene: {scene_desc}. "
        f"Ultra-sharp realistic lighting, vivid red and blue police lightbar reflections, intense authentic action photography, "
        f"YouTube documentary thumbnail composition with clean open sky or space for text. "
        f"STRICT: NO text, NO words, NO letters, NO numbers, NO watermarks, NO UI timestamps, NO arrows, NO borders."
    )
    ps = r'C:\Program Files\PowerShell\7\pwsh.exe'
    if not os.path.exists(ps):
        ps = 'powershell.exe'
    cmd = [ps, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', GEN_SCRIPT, prompt, out_png, '1536x1024', 'high']
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
    if r.returncode != 0 or not os.path.exists(out_png) or os.path.getsize(out_png) < 10000:
        raise RuntimeError(f'gpt-image-2 proxy failed: {(r.stderr or r.stdout)[-400:]}')
    return out_png


def draw_curved_arrow(im, p0, ctrl, p1, color=RED, tail_w=16, head_w=42, head_len=82, head_span=96, outline=11):
    """Smooth hand-drawn-style curved Bezier arrow with thick black outline."""
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    S = 2
    ov = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def bez(t):
        u = 1.0 - t
        return (u * u * p0[0] + 2 * u * t * ctrl[0] + t * t * p1[0]) * S, \
               (u * u * p0[1] + 2 * u * t * ctrl[1] + t * t * p1[1]) * S

    def dbez(t):
        dx = 2 * (1 - t) * (ctrl[0] - p0[0]) + 2 * t * (p1[0] - ctrl[0])
        dy = 2 * (1 - t) * (ctrl[1] - p0[1]) + 2 * t * (p1[1] - ctrl[1])
        L = math.hypot(dx, dy) or 1.0
        return dx / L, dy / L

    pts_curve = [bez(i / 60.0) for i in range(61)]
    tip = pts_curve[-1]
    t_base = 0.80
    for i in range(59, 5, -1):
        px, py = pts_curve[i]
        if math.hypot(tip[0] - px, tip[1] - py) >= head_len * S * 0.85:
            t_base = i / 60.0
            break

    left_side, right_side = [], []
    steps = 36
    for i in range(steps + 1):
        t = (i / steps) * t_base
        cx, cy = bez(t)
        tx, ty = dbez(t)
        nx, ny = -ty, tx
        hw = ((tail_w + (head_w - tail_w) * (i / steps)) / 2.0) * S
        left_side.append((cx + nx * hw, cy + ny * hw))
        right_side.append((cx - nx * hw, cy - ny * hw))

    bx, by = bez(t_base)
    ux, uy = tip[0] - bx, tip[1] - by
    uL = math.hypot(ux, uy) or 1.0
    ux, uy = ux / uL, uy / uL
    nx, ny = -uy, ux
    wing_l = (bx + nx * (head_span * S * 0.55), by + ny * (head_span * S * 0.55))
    wing_r = (bx - nx * (head_span * S * 0.55), by - ny * (head_span * S * 0.55))
    poly = left_side + [wing_l, tip, wing_r] + list(reversed(right_side))

    sh = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 12, y + 16) for x, y in poly], fill=(0, 0, 0, 175))
    sh = sh.filter(ImageFilter.GaussianBlur(10))

    ol_w = outline * S
    d.polygon(poly, fill=(0, 0, 0, 255))
    for i in range(len(poly)):
        pA, pB = poly[i], poly[(i + 1) % len(poly)]
        d.line([pA, pB], fill=(0, 0, 0, 255), width=ol_w * 2)
        d.ellipse([pA[0] - ol_w, pA[1] - ol_w, pA[0] + ol_w, pA[1] + ol_w], fill=(0, 0, 0, 255))
    d.polygon(poly, fill=color + (255,))

    comp = Image.alpha_composite(sh, ov).resize((W, H), Image.LANCZOS)
    return Image.alpha_composite(im.convert('RGBA'), comp).convert('RGB')


def draw_tilted_lines(im, lines, pos, font_kind='impact', size=145, angle=0.0, stroke=16, align='left', line_gap=10,
                      glow_color=None):
    """Multi-line colored text on 2x supersampled layer with optional tilt & colored aura glow."""
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    S = 2
    f = _font(font_kind, size * S)
    tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    measured = []
    max_w, total_h = 0, 0
    for txt, col in lines:
        bb = tmp.textbbox((0, 0), txt, font=f, stroke_width=stroke * S)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        measured.append((txt, col, tw, th, bb[0], bb[1]))
        max_w = max(max_w, tw)
        total_h += th
    total_h += max(0, len(measured) - 1) * (line_gap * S)

    pad = 90 * S
    cw, ch = max_w + pad * 2, total_h + pad * 2
    layer = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    sh = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    ld, sd = ImageDraw.Draw(layer), ImageDraw.Draw(sh)

    cy = pad
    for txt, col, tw, th, bx0, by0 in measured:
        if align == 'center':
            cx = (cw - tw) // 2 - bx0
        elif align == 'right':
            cx = cw - pad - tw - bx0
        else:
            cx = pad - bx0
        if glow_color:
            sd.text((cx, cy - by0), txt, font=f, fill=glow_color + (215,),
                    stroke_width=(stroke + 16) * S, stroke_fill=glow_color + (215,))
        else:
            sd.text((cx + 12, cy - by0 + 16), txt, font=f, fill=(0, 0, 0, 225),
                    stroke_width=(stroke + 4) * S, stroke_fill=(0, 0, 0, 225))
        ld.text((cx, cy - by0), txt, font=f, fill=col + (255,),
                stroke_width=stroke * S, stroke_fill=(0, 0, 0, 255))
        cy += th + line_gap * S

    sh = sh.filter(ImageFilter.GaussianBlur(24 if glow_color else 12))
    block = Image.alpha_composite(sh, layer)
    if abs(angle) > 0.1:
        block = block.rotate(angle, resample=Image.BICUBIC, expand=True)
    block = block.resize((block.width // S, block.height // S), Image.LANCZOS)

    out = im.convert('RGBA')
    px, py = int(pos[0]), int(pos[1])
    if align == 'center':
        px -= block.width // 2
    elif align == 'right':
        px -= block.width
    out.alpha_composite(block, (px, py))
    return out.convert('RGB')


def _draw_ring(im, cx, cy, r, color=RED, width=16):
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([cx - r + 5, cy - r + 7, cx + r + 5, cy + r + 7], outline=(0, 0, 0, 200), width=width + 12)
    ov = ov.filter(ImageFilter.GaussianBlur(7))
    od2 = ImageDraw.Draw(ov)
    od2.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 255), width=width + 8)
    od2.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (255,), width=width)
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def _top_scrim(im, h=260, alpha=165):
    Image, ImageDraw, *_ = _pil()
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(h):
        a = int(alpha * (1 - y / h) ** 1.5)
        od.line([(0, y), (W, y)], fill=(8, 10, 14, a))
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def apply_style(im, style, text, arrow_color='red', no_arrow=False, second_im=None):
    style = ALIASES.get(style, style)
    acol = YELLOW if arrow_color == 'yellow' else RED
    parts = [p.strip() for p in text.split('|') if p.strip()]
    Image, ImageDraw, _, ImageFilter, _ = _pil()

    if style == '16-pure-action':
        return im

    if style == '01-pursuit-red':
        lines = [(parts[0].upper(), WHITE), (parts[1].upper(), RED)] if len(parts) >= 2 else \
                [(' '.join(text.upper().split()[:2]), WHITE), (' '.join(text.upper().split()[2:]) or 'THE PIT!', RED)]
        sz = 132 if max(len(l[0]) for l in lines) <= 14 else 108
        im = draw_tilted_lines(im, lines, (10, -34), 'impact', sz, 0, 14, 'left', 8)
        if not no_arrow:
            im = draw_curved_arrow(im, (610, 235), (765, 305), (880, 470), color=acol)
        return im

    if style == '02-supercar-tilt':
        t = text.replace('|', ' ').strip().upper()
        sz = 165 if len(t) <= 10 else 132
        im = draw_tilted_lines(im, [(t, WHITE)], (0, -42), 'impact', sz, 6.5, 18, 'left')
        if not no_arrow:
            im = draw_curved_arrow(im, (420, 260), (560, 435), (820, 515), color=acol)
        return im

    if style == '03-pro-lower':
        t = text.replace('|', ' ').strip().lower()
        sz = 148 if len(t) <= 12 else 120
        im = draw_tilted_lines(im, [(t, WHITE)], (W // 2 + 120, -36), 'black', sz, 4.5, 16, 'center')
        if not no_arrow:
            im = draw_curved_arrow(im, (1080, 210), (960, 310), (940, 480), color=acol)
        return im

    if style == '04-bottom-duo':
        w1, w2 = (parts[0].upper(), parts[1].upper()) if len(parts) >= 2 else \
                 (text.upper().split()[0], ' '.join(text.upper().split()[1:]) or 'DRIVER')
        S = 2
        sz = 152 if len(w1 + ' ' + w2) <= 12 else 124
        f = _font('italic', sz * S)
        tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
        bb = tmp.textbbox((0, 0), f'{w1} {w2}', font=f, stroke_width=16 * S)
        tw = bb[2] - bb[0]
        layer = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        sh = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        cx, cy = (W * S - tw) // 2, (H - 220) * S - bb[1]
        sd, ld = ImageDraw.Draw(sh), ImageDraw.Draw(layer)
        w1_w = tmp.textlength(w1 + ' ', font=f)
        for seg, col, ox in [(w1, RED, cx), (w2, WHITE, cx + w1_w)]:
            sd.text((ox + 12, cy + 16), seg, font=f, fill=(0, 0, 0, 230), stroke_width=20 * S, stroke_fill=(0, 0, 0, 230))
            ld.text((ox, cy), seg, font=f, fill=col + (255,), stroke_width=16 * S, stroke_fill=(0, 0, 0, 255))
        comp = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)), layer).resize((W, H), Image.LANCZOS)
        im = Image.alpha_composite(im.convert('RGBA'), comp).convert('RGB')
        if not no_arrow:
            im = draw_curved_arrow(im, (470, 560), (640, 440), (880, 470), color=acol)
        return im

    if style == '05-genius-red':
        # @0xCrimeAgent 709K / @outrun911 686K: mid-left/mid-right crisp bold lowercase + tight curved red arrow
        t = text.replace('|', ' ').strip().lower()
        sz = 158 if len(t) <= 9 else 128
        im = draw_tilted_lines(im, [(t, WHITE)], (40, 380), 'black', sz, 3.0, 18, 'left')
        if not no_arrow:
            im = draw_curved_arrow(im, (680, 445), (840, 390), (1020, 455), color=acol, tail_w=18, head_w=46)
        return im

    if style == '06-real-hero':
        # @MrVajza 7.5M / @AltaPersecucion 529K: top-left tilted lowercase + curved arrow down-right to hero truck/car
        t = text.replace('|', ' ').strip().lower()
        sz = 152 if len(t) <= 11 else 124
        im = draw_tilted_lines(im, [(t, WHITE)], (10, -34), 'black', sz, 5.5, 18, 'left')
        if not no_arrow:
            im = draw_curved_arrow(im, (720, 175), (875, 225), (980, 375), color=acol)
        return im

    if style == '07-shock-quote':
        # @TotallyOutlaw 7.9M & 7.1M: 2-line casual viral shock lowercase quote, center-top, NO arrow
        if len(parts) >= 2:
            lines = [(parts[0].lower(), WHITE), (parts[1].lower(), WHITE)]
        else:
            ws = text.lower().split()
            mid = max(1, len(ws) // 2)
            lines = [(' '.join(ws[:mid]), WHITE), (' '.join(ws[mid:]) or 'really?!', WHITE)]
        sz = 140 if max(len(l[0]) for l in lines) <= 11 else 114
        return draw_tilted_lines(im, lines, (W // 2, -26), 'black', sz, 3.5, 18, 'center', 10)

    if style == '08-black-stamp':
        # @speedcartel 738K & 517K: matte-black top stamp box with giant crisp white + red Impact stat
        w1 = parts[0].upper() if parts else '170 MPH'
        w2 = parts[1].upper() if len(parts) > 1 else ''
        S = 2
        sz = 124 if len(w1 + ' ' + w2) <= 11 else 98
        f = _font('impact', sz * S)
        tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
        full = f'{w1} {w2}'.strip()
        bb = tmp.textbbox((0, 0), full, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        px, py = 46 * S, 24 * S
        bx0 = (W * S - tw) // 2 - px
        by0 = 36 * S
        bx1, by1 = bx0 + tw + px * 2, by0 + th + py * 2
        ov = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle([bx0 + 10, by0 + 14, bx1 + 10, by1 + 14], fill=(0, 0, 0, 190))
        ov = ov.filter(ImageFilter.GaussianBlur(10))
        d2 = ImageDraw.Draw(ov)
        d2.rectangle([bx0, by0, bx1, by1], fill=(8, 9, 12, 248))
        tx = bx0 + px - bb[0]
        ty = by0 + py - bb[1]
        d2.text((tx, ty), w1, font=f, fill=WHITE + (255,))
        if w2:
            w1_w = tmp.textlength(w1 + ' ', font=f)
            d2.text((tx + w1_w, ty), w2, font=f, fill=RED + (255,))
        return Image.alpha_composite(im.convert('RGBA'), ov.resize((W, H), Image.LANCZOS)).convert('RGB')

    if style == '09-yellow-red-stack':
        # @BlueflashPursuit: top-right bright YELLOW lowercase + bright RED speed/question + curved red arrow
        l1 = parts[0].lower() if parts else 'pro driver'
        l2 = parts[1].upper() if len(parts) > 1 else '178 MPH?'
        im = draw_tilted_lines(im, [(l1, YELLOW), (l2, RED)], (W - 24, -36), 'black', 124, 4.0, 16, 'right', 6)
        if not no_arrow:
            im = draw_curved_arrow(im, (1120, 290), (980, 380), (920, 520), color=acol)
        return im

    if style == '10-split-vanish':
        # @NUH404: Before/After 2-panel split + white divider + glowing red target circle on right panel
        div = 10
        hw = (W - div) // 2
        canvas = Image.new('RGB', (W, H), (255, 255, 255))
        canvas.paste(fit_cover(im, hw, H), (0, 0))
        right_src = second_im if second_im is not None else im.crop((int(im.width * 0.25), 0, im.width, int(im.height * 0.85)))
        canvas.paste(fit_cover(right_src, W - hw - div, H), (hw + div, 0))
        canvas = _top_scrim(canvas, 280, 175)
        canvas = _draw_ring(canvas, hw + div + (W - hw - div) // 2, int(H * 0.50), 72, RED, 10)
        wl = parts[0] if parts else '170 MPH'
        wr = parts[1] if len(parts) > 1 else 'VANISHED'
        canvas = draw_tilted_lines(canvas, [(wl, WHITE)], (hw // 2, -26), 'italic', 128 if len(wl) <= 10 else 100, 0, 14, 'center')
        canvas = draw_tilted_lines(canvas, [(wr, RED)], (hw + div + (W - hw - div) // 2, -26), 'italic', 128 if len(wr) <= 10 else 100, 0, 14, 'center')
        return canvas

    if style == '11-triple-u-turn':
        # @BackupRequested 502K: top-right clean bold lowercase + looping curved red arrow from left down to car
        t = text.replace('|', ' ').strip().lower()
        im = draw_tilted_lines(im, [(t, WHITE)], (W - 40, -30), 'black', 148 if len(t) <= 11 else 120, 5.0, 16, 'right')
        if not no_arrow:
            im = draw_curved_arrow(im, (520, 210), (470, 390), (690, 500), color=acol)
        return im

    if style == '12-target-circle':
        # Aerial / Helicopter FLIR viral: glowing red/white target ring on car + top-left WHITE+YELLOW punch
        im = _top_scrim(im, 270, 160)
        im = _draw_ring(im, int(W * 0.54), int(H * 0.56), 145, RED, 14)
        l1 = parts[0].upper() if parts else 'SPOTTED!'
        l2 = parts[1].upper() if len(parts) > 1 else ''
        lines = [(l1, WHITE), (l2, YELLOW)] if l2 else [(l1, YELLOW)]
        im = draw_tilted_lines(im, lines, (20, -28), 'impact', 142 if not l2 else 116, 4.0, 16, 'left', 6)
        if not no_arrow:
            im = draw_curved_arrow(im, (620, 260), (790, 310), (920, 445), color=acol)
        return im

    if style == '13-vs-clash':
        # @NUH404 336K: dramatic 2-panel split + bottom crimson-glowing white clash headline
        div = 8
        hw = (W - div) // 2
        canvas = Image.new('RGB', (W, H), (255, 255, 255))
        canvas.paste(fit_cover(im, hw, H, 0.45, 0.5), (0, 0))
        right_src = second_im if second_im is not None else im.crop((int(im.width * 0.2), int(im.height * 0.15), int(im.width * 0.85), int(im.height * 0.85)))
        canvas.paste(fit_cover(right_src, W - hw - div, H, 0.55, 0.5), (hw + div, 0))
        t = text.replace('|', ' ').strip().upper()
        return draw_tilted_lines(canvas, [(t, WHITE)], (W // 2, H - 290), 'black', 132 if len(t) <= 14 else 104, 0, 14, 'center', glow_color=CRIMSON)

    if style == '14-inset-zoom':
        # @ClockOutCam 308K / @reefipolice 211K: circular zoomed inset bubble top-left + curved red arrow + bold yellow stat bottom-left
        src_zoom = second_im if second_im is not None else im.crop((int(im.width * 0.30), int(im.height * 0.30), int(im.width * 0.72), int(im.height * 0.72)))
        R_bub = 215
        cx, cy = 280, 285
        bub = fit_cover(src_zoom, R_bub * 2, R_bub * 2)
        mask = Image.new('L', (R_bub * 2, R_bub * 2), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, R_bub * 2 - 1, R_bub * 2 - 1], fill=255)
        out = im.convert('RGBA')
        # Shadow + white/red ring around bubble
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([cx - R_bub - 8, cy - R_bub - 4, cx + R_bub + 16, cy + R_bub + 20], fill=(0, 0, 0, 200))
        out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(12)))
        out.paste(bub.convert('RGBA'), (cx - R_bub, cy - R_bub), mask)
        im = _draw_ring(out.convert('RGB'), cx, cy, R_bub, RED, 10)
        if not no_arrow:
            im = draw_curved_arrow(im, (cx + R_bub + 10, cy - 30), (cx + R_bub + 210, cy - 80), (cx + R_bub + 420, cy + 150), color=acol)
        t = text.replace('|', ' ').strip().upper()
        return draw_tilted_lines(im, [(t, YELLOW)], (36, H - 295), 'black', 136 if len(t) <= 10 else 108, 0, 16, 'left')

    if style == '15-crazy-pill':
        # @poursuitcourse 109K: compact punchy single-word tilted white lowercase perched right above curved red arrow
        t = text.replace('|', ' ').strip().lower()
        im = draw_tilted_lines(im, [(t, WHITE)], (W // 2 - 180, 10), 'black', 142, 6.0, 16, 'center')
        if not no_arrow:
            im = draw_curved_arrow(im, (W // 2 - 60, 205), (W // 2 + 25, 290), (W // 2 - 10, 445), color=acol, tail_w=16, head_w=40)
        return im

    raise ValueError(f'unknown style: {style}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'make'])
    ap.add_argument('--frame', default='', help='real frame jpg')
    ap.add_argument('--second', default='', help='optional second frame for split/inset styles')
    ap.add_argument('--ai-scene', default='', help='gpt-image-2 photorealistic dashcam scene description')
    ap.add_argument('--no-dashcam-pov', action='store_true', help='non-dashcam angle for aerial/exterior shots')
    ap.add_argument('--style', default='02-supercar-tilt')
    ap.add_argument('--text', default='170 MPH!')
    ap.add_argument('--arrow-color', default='red', choices=['red', 'yellow'])
    ap.add_argument('--no-arrow', action='store_true')
    ap.add_argument('--out', default='viral_thumb.jpg')
    a = ap.parse_args()

    if a.cmd == 'list':
        for s in STYLES:
            print(' ', s)
        return 0

    style = ALIASES.get(a.style, a.style)
    if style not in STYLES:
        sys.exit(f'unknown style: {a.style}. Run: python tools/viral_thumb.py list')

    if a.ai_scene:
        raw_png = os.path.splitext(a.out)[0] + '_raw.png'
        generate_ai_base(a.ai_scene, raw_png, dashcam_pov=not a.no_dashcam_pov)
        base = enhance_base(raw_png, strong=False)
    elif a.frame:
        base = enhance_base(a.frame, strong=True)
    else:
        sys.exit('Need --frame <jpg> or --ai-scene "<desc>"')

    second_im = enhance_base(a.second, strong=True) if a.second else None
    out_im = apply_style(base, style, a.text, a.arrow_color, a.no_arrow, second_im=second_im)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or '.', exist_ok=True)
    out_im.save(a.out, quality=94)
    print('wrote', a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
