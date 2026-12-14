#!/usr/bin/env python3
"""viral_thumb — 2026 viral police-chase thumbnail generator.

Modeled directly on top 2-5 month old breakout channels (PursuitFiles33 768K, AltaPersecucion 765K,
BackupRequested 502K, poursuitcourse 338K, MostInsaneOfficial 246K/1d):
  - Curved Bezier red/yellow arrows with thick black outline (NOT straight geometric arrows)
  - Slanted/tilted supersampled viral typography (ZERO opaque boxes, ZERO flat MS-Paint rectangles)
  - Optional local gpt-image-2 photorealistic dashcam scene base (via ~/cli-proxy-api/scripts/gen-image.ps1)
    OR heavy HDR punch-up on a real video frame.

Usage:
  python tools/viral_thumb.py make --frame f.jpg --style pursuit-red --text "MOMENTS BEFORE|HIS DEATH?" --out t.jpg
  python tools/viral_thumb.py make --frame f.jpg --style pro-lower --text "pro driver" --arrow-color yellow --out t.jpg
  python tools/viral_thumb.py make --frame f.jpg --style supercar-tilt --text "170 MPH!" --out t.jpg
  python tools/viral_thumb.py make --frame f.jpg --style bottom-duo --text "PRO|DRIVER" --out t.jpg
  python tools/viral_thumb.py make --ai-scene "red Dodge Charger drifting in tire smoke ahead of state trooper pushbar on sunny interstate" --style supercar-tilt --text "170 MPH!" --out t.jpg
"""
import argparse, math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

W, H = 1920, 1080
RED = (238, 24, 34)
YELLOW = (255, 214, 10)
WHITE = (252, 252, 250)
BLACK = (8, 9, 12)

GEN_SCRIPT = os.environ.get('CHASE_IMAGE_GEN_SCRIPT') or os.path.expanduser(r'~\cli-proxy-api\scripts\gen-image.ps1')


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


def fit_cover(im, tw=W, th=H):
    Image, *_ = _pil()
    w, h = im.size
    tr, r = tw / th, w / h
    if r > tr:
        nw = int(h * tr)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / tr)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return im.resize((tw, th), Image.LANCZOS)


def enhance_base(path, strong=True):
    """Crisp broadcast HDR punch-up for real dashcam frames or gpt-image-2 bases."""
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


def generate_ai_base(scene_desc, out_png):
    """Generate photorealistic dashcam action scene via local gpt-image-2 proxy (ZERO text in image)."""
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    prompt = (
        f"Photorealistic 4K police dashcam photograph captured from inside an American state trooper cruiser "
        f"(dark cruiser hood and black steel pushbar visible along the very bottom edge). "
        f"Scene: {scene_desc}. "
        f"Ultra-sharp daytime or dramatic lighting, realistic lens depth, vivid red and blue police lightbar glow, "
        f"intense authentic action photography, YouTube documentary thumbnail composition with clear space in top-left sky. "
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
    """Smooth hand-drawn-style curved Bezier arrow with thick black outline (exact viral YouTube style)."""
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    # Supersample 2x for razor-sharp anti-aliased Bezier edges
    S = 2
    ov = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def bez(t):
        u = 1.0 - t
        x = u * u * p0[0] + 2 * u * t * ctrl[0] + t * t * p1[0]
        y = u * u * p0[1] + 2 * u * t * ctrl[1] + t * t * p1[1]
        return x * S, y * S

    def dbez(t):
        dx = 2 * (1 - t) * (ctrl[0] - p0[0]) + 2 * t * (p1[0] - ctrl[0])
        dy = 2 * (1 - t) * (ctrl[1] - p0[1]) + 2 * t * (p1[1] - ctrl[1])
        L = math.hypot(dx, dy) or 1.0
        return dx / L, dy / L

    # Find parameter t_end where shaft meets head base (~head_len before tip)
    pts_curve = [bez(i / 60.0) for i in range(61)]
    tip = pts_curve[-1]
    t_base = 0.80
    for i in range(59, 5, -1):
        px, py = pts_curve[i]
        if math.hypot(tip[0] - px, tip[1] - py) >= head_len * S * 0.85:
            t_base = i / 60.0
            break

    # Build tapered curved shaft polygon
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

    # Arrowhead triangle at tip aligned with tangent at t_base -> tip
    bx, by = bez(t_base)
    ux, uy = tip[0] - bx, tip[1] - by
    uL = math.hypot(ux, uy) or 1.0
    ux, uy = ux / uL, uy / uL
    nx, ny = -uy, ux
    wing_l = (bx + nx * (head_span * S * 0.55), by + ny * (head_span * S * 0.55))
    wing_r = (bx - nx * (head_span * S * 0.55), by - ny * (head_span * S * 0.55))

    poly = left_side + [wing_l, tip, wing_r] + list(reversed(right_side))

    # Drop shadow
    sh = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 12, y + 16) for x, y in poly], fill=(0, 0, 0, 175))
    sh = sh.filter(ImageFilter.GaussianBlur(10))

    # Thick black outline + vivid fill
    ol_w = outline * S
    d.polygon(poly, fill=(0, 0, 0, 255))
    for i in range(len(poly)):
        pA, pB = poly[i], poly[(i + 1) % len(poly)]
        d.line([pA, pB], fill=(0, 0, 0, 255), width=ol_w * 2)
        d.ellipse([pA[0] - ol_w, pA[1] - ol_w, pA[0] + ol_w, pA[1] + ol_w], fill=(0, 0, 0, 255))
    d.polygon(poly, fill=color + (255,))

    comp = Image.alpha_composite(sh, ov).resize((W, H), Image.LANCZOS)
    return Image.alpha_composite(im.convert('RGBA'), comp).convert('RGB')


def draw_tilted_lines(im, lines, pos, font_kind='impact', size=145, angle=0.0, stroke=16, align='left', line_gap=10):
    """Draw multi-line colored text on a supersampled layer with optional viral tilt/slant."""
    Image, ImageDraw, _, ImageFilter, _ = _pil()
    S = 2
    f = _font(font_kind, size * S)
    # Measure block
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

    pad = 80 * S
    cw, ch = max_w + pad * 2, total_h + pad * 2
    layer = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    sh = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    sd = ImageDraw.Draw(sh)

    cy = pad
    for txt, col, tw, th, bx0, by0 in measured:
        if align == 'center':
            cx = (cw - tw) // 2 - bx0
        elif align == 'right':
            cx = cw - pad - tw - bx0
        else:
            cx = pad - bx0
        sd.text((cx + 12, cy - by0 + 16), txt, font=f, fill=(0, 0, 0, 220),
                stroke_width=(stroke + 4) * S, stroke_fill=(0, 0, 0, 220))
        ld.text((cx, cy - by0), txt, font=f, fill=col + (255,),
                stroke_width=stroke * S, stroke_fill=(0, 0, 0, 255))
        cy += th + line_gap * S

    sh = sh.filter(ImageFilter.GaussianBlur(12))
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


def apply_style(im, style, text, arrow_color='red', no_arrow=False, second_im=None):
    acol = YELLOW if arrow_color == 'yellow' else RED
    parts = [p.strip() for p in text.split('|') if p.strip()]

    if style == 'pure-action':
        return im

    if style == 'split-vanish':
        # NUH404 Before/After 2-panel split ("Hayabusa | vanished") + crisp white divider + red target circle on right panel
        Image, ImageDraw, _, ImageFilter, _ = _pil()
        div = 10
        hw = (W - div) // 2
        canvas = Image.new('RGB', (W, H), (255, 255, 255))
        left_p = fit_cover(im, hw, H)
        if second_im is not None:
            right_p = fit_cover(second_im, W - hw - div, H)
        else:
            # Zoom out / right-shifted empty road crop fallback when only 1 image passed
            w0, h0 = im.size
            right_p = fit_cover(im.crop((int(w0 * 0.25), 0, w0, int(h0 * 0.85))), W - hw - div, H)
        canvas.paste(left_p, (0, 0))
        canvas.paste(right_p, (hw + div, 0))

        # Top subtle dark scrim for razor-sharp readability
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for y in range(280):
            a = int(175 * (1 - y / 280) ** 1.4)
            od.line([(0, y), (W, y)], fill=(8, 10, 14, a))
        # Red target circle on right panel highlighting vanished dot/horizon
        cx, cy, rr = hw + div + (W - hw - div) // 2, int(H * 0.50), 68
        od.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 255, 255, 255), width=14)
        od.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=RED + (255,), width=8)
        canvas = Image.alpha_composite(canvas.convert('RGBA'), ov).convert('RGB')

        w_left = parts[0] if parts else '170 MPH'
        w_right = parts[1] if len(parts) > 1 else 'VANISHED'
        canvas = draw_tilted_lines(canvas, [(w_left, WHITE)], (hw // 2, 16), font_kind='italic',
                                   size=132 if len(w_left) <= 10 else 104, angle=0, stroke=14, align='center')
        canvas = draw_tilted_lines(canvas, [(w_right, RED)], (hw + div + (W - hw - div) // 2, 16), font_kind='italic',
                                   size=132 if len(w_right) <= 10 else 104, angle=0, stroke=14, align='center')
        return canvas

    if style == 'pursuit-red':
        # PursuitFiles33 (768K): 2-line ALL-CAPS top-left (WHITE + RED) + curved red arrow
        if len(parts) >= 2:
            lines = [(parts[0].upper(), WHITE), (parts[1].upper(), RED)]
        else:
            words = text.upper().split()
            mid = max(1, len(words) // 2)
            lines = [(' '.join(words[:mid]), WHITE), (' '.join(words[mid:]) or 'GONE WRONG', RED)]
        sz = 132 if max(len(l[0]) for l in lines) <= 14 else 108
        im = draw_tilted_lines(im, lines, (20, -24), font_kind='impact', size=sz, angle=0, stroke=14, align='left', line_gap=8)
        if not no_arrow:
            im = draw_curved_arrow(im, (620, 240), (770, 310), (880, 470), color=acol)
        return im

    if style == 'pro-lower':
        # BackupRequested (502K) / AltaPersecucion (765K): clean bold lowercase white tilted + curved arrow
        t = text.replace('|', ' ').strip().lower()
        sz = 148 if len(t) <= 12 else 122
        im = draw_tilted_lines(im, [(t, WHITE)], (W // 2 + 120, -28), font_kind='black', size=sz, angle=4.5, stroke=16, align='center')
        if not no_arrow:
            im = draw_curved_arrow(im, (1080, 210), (960, 310), (940, 480), color=acol)
        return im

    if style == 'supercar-tilt':
        # MostInsaneOfficial (246K 1d): giant slanted (-7 deg) uppercase white Impact top-left + curved red arrow
        t = text.replace('|', ' ').strip().upper()
        sz = 165 if len(t) <= 10 else 134
        im = draw_tilted_lines(im, [(t, WHITE)], (10, -35), font_kind='impact', size=sz, angle=6.5, stroke=18, align='left')
        if not no_arrow:
            im = draw_curved_arrow(im, (420, 265), (560, 440), (820, 520), color=acol)
        return im

    if style == 'bottom-duo':
        # poursuitcourse (338K): bottom bold italic RED + WHITE + curved red arrow
        Image, ImageDraw, _, ImageFilter, _ = _pil()
        if len(parts) >= 2:
            w1, w2 = parts[0].upper(), parts[1].upper()
        else:
            ws = text.upper().split()
            w1 = ws[0] if ws else 'PRO'
            w2 = ' '.join(ws[1:]) if len(ws) > 1 else 'DRIVER'
        # Draw inline RED + WHITE bold italic across bottom
        S = 2
        sz = 152 if len(w1 + ' ' + w2) <= 12 else 124
        f = _font('italic', sz * S)
        tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
        full = f'{w1} {w2}'
        bb = tmp.textbbox((0, 0), full, font=f, stroke_width=16 * S)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        layer = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        sh = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        cx = (W * S - tw) // 2
        cy = (H - 220) * S - bb[1]
        sd, ld = ImageDraw.Draw(sh), ImageDraw.Draw(layer)
        w1_w = tmp.textlength(w1 + ' ', font=f)
        for seg, col, ox in [(w1, RED, cx), (w2, WHITE, cx + w1_w)]:
            sd.text((ox + 12, cy + 16), seg, font=f, fill=(0, 0, 0, 230), stroke_width=20 * S, stroke_fill=(0, 0, 0, 230))
            ld.text((ox, cy), seg, font=f, fill=col + (255,), stroke_width=16 * S, stroke_fill=(0, 0, 0, 255))
        sh = sh.filter(ImageFilter.GaussianBlur(12))
        comp = Image.alpha_composite(sh, layer).resize((W, H), Image.LANCZOS)
        im = Image.alpha_composite(im.convert('RGBA'), comp).convert('RGB')
        if not no_arrow:
            im = draw_curved_arrow(im, (470, 560), (640, 440), (880, 470), color=acol)
        return im

    raise ValueError(f'unknown style: {style}')


STYLES = ['pursuit-red', 'pro-lower', 'supercar-tilt', 'bottom-duo', 'split-vanish', 'pure-action']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'make'])
    ap.add_argument('--frame', default='', help='real frame jpg')
    ap.add_argument('--second', default='', help='optional second frame for split-vanish right panel')
    ap.add_argument('--ai-scene', default='', help='gpt-image-2 photorealistic dashcam scene description')
    ap.add_argument('--style', default='supercar-tilt', choices=STYLES)
    ap.add_argument('--text', default='170 MPH!')
    ap.add_argument('--arrow-color', default='red', choices=['red', 'yellow'])
    ap.add_argument('--no-arrow', action='store_true')
    ap.add_argument('--out', default='viral_thumb.jpg')
    a = ap.parse_args()

    if a.cmd == 'list':
        for s in STYLES:
            print(' ', s)
        return 0

    if a.ai_scene:
        raw_png = os.path.splitext(a.out)[0] + '_raw.png'
        generate_ai_base(a.ai_scene, raw_png)
        base = enhance_base(raw_png, strong=False)
    elif a.frame:
        base = enhance_base(a.frame, strong=True)
    else:
        sys.exit('Need --frame <jpg> or --ai-scene "<desc>"')

    second_im = enhance_base(a.second, strong=True) if a.second else None
    out_im = apply_style(base, a.style, a.text, a.arrow_color, a.no_arrow, second_im=second_im)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or '.', exist_ok=True)
    out_im.save(a.out, quality=94)
    print('wrote', a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
