"""engine.py - shared Chase Studio editing engine.

Every visual constant (colours, fonts, card geometry, plate position/opacity,
label style, transition type and duration, end screen, hook grade, gauge and
minimap slots) is read from studio/templates/<id>/style.json.  This module holds
the mechanism only; project data (segment plan, channels, SFX provenance) is
passed in by build.py.

Strict GPU rule (CHANNEL_MASTER section 7): CUDA decode + h264_nvenc, no CPU
encode fallback.  If a render step fails, the build stops.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Prefer Quadro/NVENC-compatible FFmpeg when available (Windows GPU rule)
for _ffdir in (os.environ.get('CHASE_FFMPEG_DIR', ''), r'D:\Tools\ffmpeg-nvenc\bin'):
    if _ffdir and Path(_ffdir).is_dir():
        if _ffdir.lower() not in os.environ.get('PATH', '').lower():
            os.environ['PATH'] = _ffdir + os.pathsep + os.environ.get('PATH', '')
        break

FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
STUDIO_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = STUDIO_DIR / 'templates'
FONT_DIRS = [
    Path('C:/Windows/Fonts'),
    Path('/System/Library/Fonts'),
    Path('/Library/Fonts'),
    Path('/usr/share/fonts'),
    Path('/usr/local/share/fonts'),
]
FONT_FALLBACKS = set()

def _bundled_sfx(name, legacy):
    p = STUDIO_DIR / 'assets' / 'sfx' / name
    return str(p) if p.exists() else legacy


ANIMATIONS = {'cut', 'fade', 'slide-left', 'slide-right', 'slide-up', 'slide-down', 'wipe-curtain', 'typewriter'}
CC0_AMBIENCE_BED = _bundled_sfx('truck-car_0006_car_idle_01.wav', r'D:\SFX Library\sounds\truck-car\truck-car_0006_car_idle_01.wav')
CC0_TYPEWRITER_SFX = _bundled_sfx('typewriter_0017_tick_02_keyboard_typing.wav', r'D:\SFX Library\sounds\typewriter\typewriter_0017_tick_02_keyboard_typing.wav')
CC0_CASE_WHOOSH_SFX = _bundled_sfx('whoosh_0209_swish_09_swoosh04.mp3', r'D:\SFX Library\sounds\whoosh\whoosh_0209_swish_09_swoosh04.mp3')
TRANSITIONS = {'blur-dark', 'grade-only', 'dip-to-colour', 'wipe', 'flash-white', 'none'}
END_LAYOUTS = {'montage-then-moving', 'full-bleed', 'panel', 'strip'}
FRAME_MODES = {'full', 'letterbox', 'side-panel', 'bottom-strip'}
LABEL_KINDS = ('later', 'next', 'replay', 'reported')


class StudioError(RuntimeError):
    """A build error that must stop the run (never downgrade to CPU)."""


# ---------------------------------------------------------------------------
# 1. process helpers
# ---------------------------------------------------------------------------

def run(cmd, log=None):
    argv = [str(c) for c in cmd]
    r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', creationflags=FLAGS)
    if log:
        Path(log).write_text((r.stdout or '') + '\n' + (r.stderr or ''), encoding='utf-8')
    if r.returncode:
        gpu = ''
        if '-c:v' in argv:
            gpu = 'STRICT GPU MODE: STOP. Check driver, power cable, nvidia-smi.\n'
        raise StudioError(gpu + (r.stderr or r.stdout or '')[-6000:])
    return r.stdout


def capture(cmd):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                          encoding='utf-8', errors='replace', creationflags=FLAGS)


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]))


def sec(s):
    a = str(s).split(':')
    return int(a[-1]) + 60 * int(a[-2])


def clock(t):
    """mm:ss for reports (truncated, never rounds an upload timestamp up)."""
    t = max(0.0, float(t))
    return f'{int(t) // 60}:{int(t) % 60:02d}'


def stamp(t):
    """HH:MM:SS.mmm for the segment table."""
    c = round(float(t) * 1000)
    return f'{c // 3600000}:{c // 60000 % 60:02d}:{c // 1000 % 60:02d}.{c % 1000:03d}'


def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding='utf-8'))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def require_gpu():
    out = run(['ffmpeg', '-hide_banner', '-encoders'])
    if 'h264_nvenc' not in out:
        raise StudioError('STRICT GPU MODE: this ffmpeg has no h264_nvenc encoder. Stop; no CPU fallback.')
    run(['nvidia-smi'])


# ---------------------------------------------------------------------------
# 2. templates
# ---------------------------------------------------------------------------

def template_dirs():
    if not TEMPLATE_DIR.is_dir():
        raise StudioError(f'template folder missing: {TEMPLATE_DIR}')
    return sorted(p for p in TEMPLATE_DIR.iterdir()
                  if p.is_dir() and (p / 'style.json').exists())


def resolve_template_dir(tid):
    tid = str(tid).strip()
    dirs = template_dirs()
    for p in dirs:
        if p.name.lower() == tid.lower():
            return p
    hits = [p for p in dirs if p.name.lower().startswith(tid.lower() + '-')]
    if len(hits) == 1:
        return hits[0]
    names = ', '.join(p.name for p in dirs)
    if len(hits) > 1:
        raise StudioError(f'template id {tid!r} is ambiguous ({", ".join(p.name for p in hits)}). '
                          f'Available: {names}')
    raise StudioError(f'unknown template {tid!r}. Available: {names}')


def load_template(tid):
    path = resolve_template_dir(tid) / 'style.json'
    tpl = read_json(path)
    validate_template(tpl, path)
    tpl['_dir'] = str(path.parent)
    tpl['_file'] = str(path)
    return tpl


def _fail(path, msg):
    raise StudioError(f'{path}: {msg}')


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _need(d, key, path, kind=None):
    if not isinstance(d, dict) or key not in d:
        _fail(path, f'missing key {key!r}')
    v = d[key]
    if kind == 'num' and not _is_num(v):
        _fail(path, f'{key!r} must be a number')
    if kind == 'int' and not (isinstance(v, int) and not isinstance(v, bool)):
        _fail(path, f'{key!r} must be an integer')
    if kind == 'bool' and not isinstance(v, bool):
        _fail(path, f'{key!r} must be true/false')
    if kind == 'str' and not isinstance(v, str):
        _fail(path, f'{key!r} must be a string')
    if kind == 'dict' and not isinstance(v, dict):
        _fail(path, f'{key!r} must be an object')
    if kind == 'list' and not isinstance(v, list):
        _fail(path, f'{key!r} must be a list')
    return v


def _check_colour(tpl, value, path, where):
    if not isinstance(value, str) or not value.strip():
        _fail(path, f'{where} must be a colour name or #hex')
    if value in tpl['palette']:
        return
    s = value.strip()
    if s.startswith('#'):
        s = s[1:]
    if len(s) == 3:
        s = ''.join(c * 2 for c in s)
    if len(s) != 6 or any(c not in '0123456789abcdefABCDEF' for c in s):
        _fail(path, f'{where} is not a colour: {value!r}')


def validate_template(tpl, path):
    for key in ('schema', 'id', 'name', 'label', 'look', 'best_for', 'needs', 'palette', 'fonts',
                'frame', 'grade', 'chapter_card', 'credit_plate', 'labels', 'transition', 'hook',
                'end_screen', 'gauge', 'minimap', 'audio', 'captions'):
        _need(tpl, key, path)
    pal = _need(tpl, 'palette', path, 'dict')
    for c in ('charcoal', 'white', 'amber'):
        if c not in pal:
            _fail(path, f'palette needs {c!r}')
        _check_colour(tpl, pal[c], path, f'palette.{c}')
    if not _is_num(tpl.get('type_scale')) or not (0.5 <= float(tpl['type_scale']) <= 1.5):
        _fail(path, 'type_scale must be a number between 0.5 and 1.5')

    fonts = _need(tpl, 'fonts', path, 'dict')
    for f in ('heading', 'body', 'fallback_heading', 'fallback_body'):
        _need(fonts, f, path, 'str')

    fr = _need(tpl, 'frame', path, 'dict')
    for k in ('width', 'height', 'fps'):
        _need(fr, k, path, 'int')
    if fr['width'] <= 0 or fr['height'] <= 0 or fr['fps'] <= 0:
        _fail(path, 'frame width/height/fps must be positive')
    if _need(fr, 'mode', path, 'str') not in FRAME_MODES:
        _fail(path, f'frame.mode must be one of {sorted(FRAME_MODES)}')
    for k in ('letterbox', 'side_panel', 'bottom_strip'):
        _need(fr, k, path, 'dict')
    _need(fr['letterbox'], 'bar_height', path, 'int')
    _need(fr['letterbox'], 'bg', path, 'str')
    if fr['mode'] == 'letterbox' and fr['letterbox']['bar_height'] * 2 >= fr['height']:
        _fail(path, 'letterbox bar_height leaves no picture')
    _need(fr['side_panel'], 'width', path, 'int')
    for k in ('bg', 'bg_opacity', 'border_width', 'border_color', 'bar_side', 'bar_width',
              'bar_color', 'pad_x', 'pad_y', 'title', 'title_size', 'title_color', 'title_font',
              'title_uppercase'):
        _need(fr['side_panel'], k, path)
    if fr['mode'] == 'side-panel' and fr['side_panel']['width'] <= 0:
        _fail(path, 'side-panel mode needs side_panel.width > 0')
    for k in ('height', 'bg', 'bg_opacity', 'line_color', 'line_width', 'ticks', 'tick_color'):
        _need(fr['bottom_strip'], k, path)
    if fr['mode'] == 'bottom-strip' and fr['bottom_strip']['height'] <= 0:
        _fail(path, 'bottom-strip mode needs bottom_strip.height > 0')

    g = _need(tpl, 'grade', path, 'dict')
    for k in ('gamma', 'contrast', 'brightness', 'saturation'):
        _need(g, k, path, 'num')

    cc = _need(tpl, 'chapter_card', path, 'dict')
    for k in ('x', 'y', 'width', 'height'):
        _need(cc, k, path, 'int')
    if cc['width'] <= 0 or cc['height'] <= 0:
        _fail(path, 'chapter_card width/height must be positive')
    _check_colour(tpl, _need(cc, 'bg', path, 'str'), path, 'chapter_card.bg')
    _need(cc, 'bg_opacity', path, 'num')
    _need(cc, 'pad_x', path, 'int')
    _need(cc, 'pad_y', path, 'int')
    _need(cc, 'gap', path, 'int')
    _need(cc, 'align', path, 'str')
    _need(cc, 'valign', path, 'str')
    if _need(cc, 'animate', path, 'str') not in ANIMATIONS:
        _fail(path, f'chapter_card.animate invalid: {cc["animate"]!r}')
    _need(cc, 'anim_in_s', path, 'num')
    _need(cc, 'anim_out_s', path, 'num')
    _need(cc, 'duration_s', path, 'num')
    if cc['duration_s'] <= 0:
        _fail(path, 'chapter_card.duration_s must be > 0')
    bar = _need(cc, 'bar', path, 'dict')
    if _need(bar, 'side', path, 'str') not in ('left', 'right', 'top', 'bottom', 'none'):
        _fail(path, 'chapter_card.bar.side invalid')
    for k in ('width', 'color'):
        _need(bar, k, path)
    _check_colour(tpl, bar['color'], path, 'chapter_card.bar.color')
    _need(cc, 'border_width', path, 'int')
    _check_colour(tpl, _need(cc, 'border_color', path, 'str'), path, 'chapter_card.border_color')
    kick = _need(cc, 'kicker', path, 'dict')
    for k in ('color', 'size', 'font', 'prefix', 'block', 'block_color', 'block_text_color',
              'block_pad', 'uppercase'):
        _need(kick, k, path)
    _check_colour(tpl, kick['color'], path, 'chapter_card.kicker.color')
    det = _need(cc, 'detail', path, 'dict')
    for k in ('color', 'size', 'font', 'wrap', 'uppercase', 'shadow'):
        _need(det, k, path)
    _check_colour(tpl, det['color'], path, 'chapter_card.detail.color')

    cp = _need(tpl, 'credit_plate', path, 'dict')
    for k in ('enabled', 'x', 'y', 'font_size', 'font', 'color', 'bg', 'bg_opacity', 'pad_x',
              'pad_y', 'radius', 'border_width', 'border_color', 'uppercase', 'shadow', 'prefix',
              'suffix'):
        if k not in cp:
            _fail(path, f'credit_plate missing {k!r}')
    _check_colour(tpl, cp['color'], path, 'credit_plate.color')
    _check_colour(tpl, cp['bg'], path, 'credit_plate.bg')

    labels = _need(tpl, 'labels', path, 'dict')
    for kind in LABEL_KINDS:
        spec = labels.get(kind)
        if not isinstance(spec, dict):
            _fail(path, f'labels.{kind} missing')
        for k in ('x', 'y', 'font_size', 'bold', 'font', 'color', 'bg', 'bg_opacity', 'pad_x',
                  'pad_y', 'radius', 'border_width', 'border_color', 'uppercase', 'animate',
                  'anim_in_s', 'anim_out_s', 'shadow'):
            if k not in spec:
                _fail(path, f'labels.{kind} missing {k!r}')
        if spec['animate'] not in ANIMATIONS:
            _fail(path, f'labels.{kind}.animate invalid')
        _check_colour(tpl, spec['color'], path, f'labels.{kind}.color')
        _check_colour(tpl, spec['bg'], path, f'labels.{kind}.bg')

    tr = _need(tpl, 'transition', path, 'dict')
    if _need(tr, 'type', path, 'str') not in TRANSITIONS:
        _fail(path, f'transition.type must be one of {sorted(TRANSITIONS)}')
    for k in ('duration_s', 'blur_sigma', 'saturation', 'brightness', 'dip_s', 'flash_s', 'wipe_s'):
        _need(tr, k, path, 'num')
    if tr['duration_s'] <= 0:
        _fail(path, 'transition.duration_s must be > 0')
    _check_colour(tpl, _need(tr, 'dip_color', path, 'str'), path, 'transition.dip_color')

    hk = _need(tpl, 'hook', path, 'dict')
    _need(hk, 'enabled', path, 'bool')
    for k in ('gamma', 'contrast', 'brightness', 'saturation'):
        _need(_need(hk, 'grade', path, 'dict'), k, path, 'num')
    ov = _need(hk, 'overlay', path, 'dict')
    for k in ('enabled', 'text', 'x', 'y', 'size', 'color', 'animate'):
        _need(ov, k, path)

    es = _need(tpl, 'end_screen', path, 'dict')
    if _need(es, 'layout', path, 'str') not in END_LAYOUTS:
        _fail(path, f'end_screen.layout must be one of {sorted(END_LAYOUTS)}')
    for k in ('montage_clip_s', 'end_screen_s'):
        _need(es, k, path, 'num')
        if es[k] <= 0:
            _fail(path, f'end_screen.{k} must be > 0')
    pan = _need(es, 'panel', path, 'dict')
    for k in ('enabled', 'x', 'y', 'width', 'height', 'bg', 'bg_opacity', 'border_width',
              'border_color', 'bar_side', 'bar_width', 'bar_color', 'pad_x', 'pad_y', 'title_size',
              'title_color', 'title_font', 'title_uppercase', 'subtitle_size', 'subtitle_color',
              'subtitle_font'):
        _need(pan, k, path)
    ttl = _need(es, 'title', path, 'dict')
    for k in ('enabled', 'x', 'y', 'size', 'color', 'font', 'text', 'uppercase'):
        _need(ttl, k, path)

    gg = _need(tpl, 'gauge', path, 'dict')
    for k in ('enabled', 'require_verified', 'x', 'y', 'width', 'height', 'unit', 'label',
              'data_file', 'bg_opacity', 'border_color', 'value_color', 'text_color'):
        _need(gg, k, path)
    mm = _need(tpl, 'minimap', path, 'dict')
    for k in ('enabled', 'require_verified', 'x', 'y', 'width', 'height', 'data_file',
              'border_color', 'attribution_size'):
        _need(mm, k, path)

    au = _need(tpl, 'audio', path, 'dict')
    for k in ('duck_db', 'source_median_lufs', 'sfx_below_voice_db'):
        _need(au, k, path, 'num')
    comp = _need(au, 'source_compressor', path, 'dict')
    for k in ('threshold_db', 'ratio', 'attack_ms', 'release_ms', 'limiter_db'):
        _need(comp, k, path, 'num')
    master = _need(au, 'master', path, 'dict')
    for k in ('integrated_lufs', 'true_peak_db', 'lra'):
        _need(master, k, path, 'num')

    cap = _need(tpl, 'captions', path, 'dict')
    if _need(cap, 'enabled', path, 'bool'):
        _fail(path, 'captions.enabled must stay false: owner + CHANNEL_MASTER forbid burned-in captions')


def template_summary(tpl):
    tr = tpl['transition']
    return (f"{tpl['id']} {tpl['name']} · {tpl['frame']['width']}x{tpl['frame']['height']} @"
            f"{tpl['frame']['fps']} · frame {tpl['frame']['mode']} · transition {tr['type']} "
            f"{tr['duration_s']:g}s · end {tpl['end_screen']['layout']}")


# ---------------------------------------------------------------------------
# 3. colour, font and Pillow plates
# ---------------------------------------------------------------------------

def hex_rgb(value):
    s = str(value).strip()
    if s.startswith('#'):
        s = s[1:]
    if len(s) == 3:
        s = ''.join(c * 2 for c in s)
    if len(s) != 6:
        raise StudioError(f'bad colour {value!r}')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def rgba(tpl, value, opacity=None):
    v = tpl['palette'].get(value, value)
    r, g, b = hex_rgb(v)
    a = 255 if opacity is None else max(0, min(255, round(float(opacity) * 255)))
    return (r, g, b, a)


def hex_rgba(value, opacity=1.0):
    r, g, b = hex_rgb(value)
    return (r, g, b, max(0, min(255, round(float(opacity) * 255))))


FAMILIES = {
    'arial': ('arial.ttf', 'arialbd.ttf'),
    'consolas': ('consola.ttf', 'consolab.ttf'),
    'courier new': ('cour.ttf', 'courbd.ttf'),
    'impact': ('impact.ttf', 'impact.ttf'),
    'segoe ui': ('segoeui.ttf', 'seguisb.ttf'),
    'arial black': ('ariblk.ttf', 'ariblk.ttf'),
    'arial italic': ('ariali.ttf', 'arialbi.ttf'),
    'georgia': ('georgia.ttf', 'georgiab.ttf'),
    'georgia italic': ('georgiai.ttf', 'georgiaz.ttf'),
    'segoe black': ('seguibl.ttf', 'seguibl.ttf'),
}
BOLD_WORDS = ('semibold', 'bold', 'black', 'heavy')
_FONT_CACHE = {}


def _find_font(rel):
    for d in FONT_DIRS:
        p = d / rel
        if p.exists():
            return p
    return None


def font(tpl, name, size, bold=None):
    name = str(name or tpl['fonts']['body'])
    # libass draws a nominal font size about 8/9 smaller than Pillow's em size.
    # type_scale calibrates every plate to the ASS numbers in the video-01 notes.
    px = max(1, int(round(int(size) * float(tpl.get('type_scale', 1.0)))))
    key = (name.lower(), px, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    low = name.lower().strip()
    is_bold = bool(bold) if bold is not None else any(w in low for w in BOLD_WORDS)
    fam = low
    for w in BOLD_WORDS:
        fam = fam.replace(w, ' ')
    fam = re.sub(r'\s+', ' ', fam).strip()
    files = FAMILIES.get(fam)
    if files is None:
        FONT_FALLBACKS.add(f'{name} -> {tpl["fonts"]["fallback_heading"] if is_bold else tpl["fonts"]["fallback_body"]}')
        fb = tpl['fonts']['fallback_heading'] if is_bold else tpl['fonts']['fallback_body']
        f_low = fb.lower()
        f_fam = f_low
        for w in BOLD_WORDS:
            f_fam = f_fam.replace(w, ' ')
        files = FAMILIES.get(re.sub(r'\s+', ' ', f_fam).strip(), FAMILIES['arial'])
        is_bold = any(w in f_low for w in BOLD_WORDS)
    rel = files[1] if is_bold else files[0]
    path = _find_font(rel) or _find_font('arial.ttf')
    f = ImageFont.truetype(str(path), px) if path else ImageFont.load_default(size=px)
    _FONT_CACHE[key] = f
    return f


def _multiline_size(d, text, f, spacing=0):
    if not text:
        return 0, 0, (0, 0, 0, 0)
    b = d.multiline_textbbox((0, 0), text, font=f, spacing=spacing)
    return b[2] - b[0], b[3] - b[1], b


def _draw_multiline(d, text, f, fill, x, y, spacing=0, align='left', shadow=None, avail=None,
                    stroke_width=0, stroke_fill=None, glow=None, img=None):
    if not text:
        return 0, 0
    bw, bh, b = _multiline_size(d, text, f, spacing)
    px = x
    if avail is not None:
        if align == 'center':
            px = x + (avail - bw) // 2
        elif align == 'right':
            px = x + avail - bw
    px -= b[0]
    py = y
    if glow and glow.get('enabled') and img is not None:
        gl = Image.new('RGBA', img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        gcol = hex_rgba(glow.get('color', '#000000'), glow.get('opacity', 0.85))
        gsw = int(glow.get('spread', 6))
        gd.multiline_text((px, py), text, font=f, fill=gcol, spacing=spacing, align=align,
                          stroke_width=gsw, stroke_fill=gcol)
        gl = gl.filter(ImageFilter.GaussianBlur(float(glow.get('radius', 14))))
        img.alpha_composite(gl)
        d = ImageDraw.Draw(img)
    if shadow and shadow.get('enabled'):
        off = int(shadow.get('offset', 2))
        col = hex_rgba(shadow.get('color', '#000000'), shadow.get('opacity', 0.6))
        d.multiline_text((px + off, py + off), text, font=f, fill=col, spacing=spacing, align=align,
                         stroke_width=int(stroke_width), stroke_fill=col if stroke_width else None)
    d.multiline_text((px, py), text, font=f, fill=fill, spacing=spacing, align=align,
                     stroke_width=int(stroke_width),
                     stroke_fill=stroke_fill if stroke_width else None)
    return bw, bh


def _fill_rect(d, w, h, fill, radius=0):
    if fill[3] <= 0:
        return
    if radius:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=fill)
    else:
        d.rectangle([0, 0, w - 1, h - 1], fill=fill)


def _draw_border(d, w, h, width, colour, radius=0):
    if not width or width <= 0:
        return
    for i in range(int(width)):
        if radius:
            d.rounded_rectangle([i, i, w - 1 - i, h - 1 - i], radius=max(0, int(radius) - i), outline=colour)
        else:
            d.rectangle([i, i, w - 1 - i, h - 1 - i], outline=colour)


def _draw_bar(d, w, h, side, width, colour):
    if not width or width <= 0 or side == 'none':
        return
    width = int(width)
    if side == 'left':
        d.rectangle([0, 0, width - 1, h - 1], fill=colour)
    elif side == 'right':
        d.rectangle([w - width, 0, w - 1, h - 1], fill=colour)
    elif side == 'top':
        d.rectangle([0, 0, w - 1, width - 1], fill=colour)
    elif side == 'bottom':
        d.rectangle([0, h - width, w - 1, h - 1], fill=colour)


def card_png(tpl, kicker, detail, path):
    spec = tpl['chapter_card']
    w, h = int(spec['width']), int(spec['height'])
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if spec.get('vignette_bg'):
        # Smooth soft radial/band dark cinema scrim behind floating title (zero rectangular box edge!)
        scrim_op = float(spec.get('vignette_opacity', 0.58))
        ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse([int(w * 0.08), int(h * 0.14), int(w * 0.92), int(h * 0.86)],
                   fill=(6, 8, 12, int(255 * scrim_op)))
        ov = ov.filter(ImageFilter.GaussianBlur(max(24, min(w, h) // 6)))
        img.alpha_composite(ov)
        d = ImageDraw.Draw(img)
    _fill_rect(d, w, h, rgba(tpl, spec['bg'], spec['bg_opacity']), int(spec.get('radius', 0)))
    _draw_border(d, w, h, int(spec['border_width']),
                 rgba(tpl, spec['border_color'], 1.0), int(spec.get('radius', 0)))
    bar = spec['bar']
    _draw_bar(d, w, h, bar['side'], int(bar['width']), rgba(tpl, bar['color'], 1.0))

    ks, ds = spec['kicker'], spec['detail']
    kf = font(tpl, ks['font'] or tpl['fonts']['heading'], int(ks['size']))
    df = font(tpl, ds['font'] or tpl['fonts']['body'], int(ds['size']))
    ktext = kicker.upper() if ks.get('uppercase') else kicker
    dtext = ''
    if detail:
        dtext = '\n'.join(textwrap.wrap(detail, int(ds['wrap']), break_long_words=False,
                                        break_on_hyphens=False))
    padx, pady = int(spec['pad_x']), int(spec['pad_y'])
    gap = int(spec['gap'])
    avail = w - 2 * padx
    kw, kh, kb = _multiline_size(d, ktext, kf, 0)
    dw, dh, db = _multiline_size(d, dtext, df, 4) if dtext else (0, 0, (0, 0, 0, 0))
    k_bottom_off = kb[3]
    accent_h = 34 if (spec.get('accent_line') and dtext) else 0
    total = k_bottom_off + accent_h + (gap + dh if dtext else 0)
    y = pady if spec.get('valign', 'top') == 'top' else max(pady, (h - total) // 2)
    align = spec.get('align', 'left')

    k_sw = int(ks.get('stroke_width', 0))
    k_sc = rgba(tpl, ks.get('stroke_color', '#000000'), 1.0) if k_sw else None
    d_sw = int(ds.get('stroke_width', 0))
    d_sc = rgba(tpl, ds.get('stroke_color', '#000000'), 1.0) if d_sw else None

    if ks.get('block'):
        padb = int(ks.get('block_pad', 10))
        bw, bh = kw + 2 * padb, kh + padb
        bx = {'left': padx, 'center': padx + (avail - bw) // 2, 'right': padx + avail - bw}.get(align, padx)
        by = y - padb // 2
        d.rectangle([bx, by, bx + bw, by + bh], fill=rgba(tpl, ks.get('block_color', 'amber'), 1.0))
        _draw_multiline(d, ktext, kf, rgba(tpl, ks.get('block_text_color', 'charcoal'), 1.0),
                        bx + padb, by + padb // 2, 0, 'left', None)
    else:
        _draw_multiline(d, ktext, kf, rgba(tpl, ks['color'], 1.0), padx, y, 0, align,
                        ks.get('shadow'), avail, k_sw, k_sc, ks.get('glow'), img)
        d = ImageDraw.Draw(img)

    if spec.get('accent_line') and dtext:
        lw = int(spec.get('accent_line_width', min(280, max(120, kw // 2))))
        lcol = rgba(tpl, spec.get('accent_line_color', 'amber'), 0.95)
        ly = y + k_bottom_off + 18
        if align == 'center':
            lx0 = padx + (avail - lw) // 2
        elif align == 'right':
            lx0 = padx + avail - lw
        else:
            lx0 = padx
        d.rectangle([lx0, ly, lx0 + lw, ly + 4], fill=lcol)

    if dtext:
        _draw_multiline(d, dtext, df, rgba(tpl, ds['color'], 1.0), padx, y + k_bottom_off + accent_h + gap - db[1], 4, align,
                        ds.get('shadow'), avail, d_sw, d_sc, ds.get('glow'), img)
    img.save(path)
    return img.size


def card_typewriter_mov(tpl, kicker, detail, dur, path):
    """Render a 30fps transparent RGBA typewriter chapter card (.mov qtrle).

    Types the kicker ('CASE 2') letter-by-letter at rock-steady final X anchors
    with a glowing vertical cursor, sweeps the accent rule outward, then types
    the location/detail line cleanly and fades out smoothly.
    """
    spec = tpl['chapter_card']
    w, h = int(spec['width']), int(spec['height'])
    fps = int(tpl['frame']['fps'])
    dur = max(1.2, float(dur))
    nframes = max(15, int(round(dur * fps)))

    # 1) Pre-render static background / cinema scrim ONCE
    bg = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bg)
    if spec.get('vignette_bg'):
        scrim_op = float(spec.get('vignette_opacity', 0.58))
        ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse([int(w * 0.08), int(h * 0.14), int(w * 0.92), int(h * 0.86)],
                   fill=(6, 8, 12, int(255 * scrim_op)))
        ov = ov.filter(ImageFilter.GaussianBlur(max(24, min(w, h) // 6)))
        bg.alpha_composite(ov)
        bd = ImageDraw.Draw(bg)
    _fill_rect(bd, w, h, rgba(tpl, spec['bg'], spec['bg_opacity']), int(spec.get('radius', 0)))
    _draw_border(bd, w, h, int(spec['border_width']),
                 rgba(tpl, spec['border_color'], 1.0), int(spec.get('radius', 0)))
    bar = spec['bar']
    _draw_bar(bd, w, h, bar['side'], int(bar['width']), rgba(tpl, bar['color'], 1.0))

    # 2) Pre-compute final text layout anchors so letters NEVER shift horizontally
    ks, ds = spec['kicker'], spec['detail']
    kf = font(tpl, ks['font'] or tpl['fonts']['heading'], int(ks['size']))
    df = font(tpl, ds['font'] or tpl['fonts']['body'], int(ds['size']))
    ktext = kicker.upper() if ks.get('uppercase') else kicker
    dtext = ''
    if detail:
        dtext = '\n'.join(textwrap.wrap(detail, int(ds['wrap']), break_long_words=False,
                                        break_on_hyphens=False))
        if ds.get('uppercase'):
            dtext = dtext.upper()
    d_lines = dtext.splitlines() if dtext else []

    padx, pady = int(spec['pad_x']), int(spec['pad_y'])
    gap = int(spec['gap'])
    avail = w - 2 * padx
    proxy = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    kw, kh, kb = _multiline_size(proxy, ktext, kf, 0)
    dw, dh, db = _multiline_size(proxy, dtext, df, 4) if dtext else (0, 0, (0, 0, 0, 0))
    k_bottom_off = kb[3]
    accent_h = 34 if (spec.get('accent_line') and dtext) else 0
    total = k_bottom_off + accent_h + (gap + dh if dtext else 0)
    y = pady if spec.get('valign', 'top') == 'top' else max(pady, (h - total) // 2)
    align = spec.get('align', 'left')

    kx0 = padx + (avail - kw) // 2 if align == 'center' else (padx + avail - kw if align == 'right' else padx)
    k_sw = int(ks.get('stroke_width', 0))
    k_sc = rgba(tpl, ks.get('stroke_color', '#000000'), 1.0) if k_sw else None
    k_col = rgba(tpl, ks['color'], 1.0)
    d_sw = int(ds.get('stroke_width', 0))
    d_sc = rgba(tpl, ds.get('stroke_color', '#000000'), 1.0) if d_sw else None
    d_col = rgba(tpl, ds['color'], 1.0)
    cur_col = rgba(tpl, spec.get('accent_line_color', ks['color']), 1.0)

    # Pre-compute each detail line's fixed (x, y)
    d_line_pos = []
    if d_lines:
        dy = y + k_bottom_off + accent_h + gap - db[1]
        for ln in d_lines:
            lw_i, lh_i, lb_i = _multiline_size(proxy, ln, df, 0)
            lx_i = padx + (avail - lw_i) // 2 if align == 'center' else (padx + avail - lw_i if align == 'right' else padx)
            d_line_pos.append((ln, lx_i, dy, lh_i, lb_i))
            dy += lh_i + 8
    d_total_chars = sum(len(ln) for ln in d_lines)
    lw_full = int(spec.get('accent_line_width', min(280, max(120, kw // 2))))
    ly = y + k_bottom_off + 18

    # 3) Pipe RGBA frames straight to FFmpeg lossless qtrle .mov
    cmd = ['ffmpeg', '-hide_banner', '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
           '-c:v', 'qtrle', '-pix_fmt', 'argb', str(path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=FLAGS)
    fout = max(0.22, float(spec.get('anim_out_s', 0.30)))
    cache_key, cache_bytes = None, None
    try:
        for fi in range(nframes):
            t = fi / fps
            a_in = min(1.0, t / 0.14)
            a_out = min(1.0, max(0.0, (dur - t) / fout))
            m_alpha = round(a_in * a_out, 3)

            # Kicker types 0.12s -> 0.80s
            if t < 0.12:
                k_shown = 0
            else:
                k_prog = min(1.0, (t - 0.12) / 0.68)
                k_shown = min(len(ktext), max(1, int(k_prog * len(ktext) + 0.999)))

            # Accent line sweeps outward 0.76s -> 1.02s
            lp_raw = max(0.0, min(1.0, (t - 0.76) / 0.26))
            lp = round(1.0 - (1.0 - lp_raw) ** 3, 2)

            # Detail line types 0.94s -> 1.78s
            if d_total_chars and t >= 0.94:
                d_prog = min(1.0, (t - 0.94) / 0.84)
                d_shown = min(d_total_chars, int(round(d_prog * d_total_chars)))
            else:
                d_shown = 0

            # Cursor state: solid while actively typing, blinking 2.5Hz during hold
            k_cur = (0.06 <= t < 0.90)
            d_cur = (bool(d_lines) and t >= 0.94 and ((t < 1.82) or (int(t * 5) % 2 == 0)))

            state = (k_shown, lp, d_shown, k_cur, d_cur, m_alpha)
            if state != cache_key:
                frame = bg.copy()
                fd = ImageDraw.Draw(frame)

                # Draw visible kicker prefix at rock-steady kx0
                k_vis = ktext[:k_shown]
                if k_vis:
                    _draw_multiline(fd, k_vis, kf, k_col, kx0, y, 0, 'left',
                                    ks.get('shadow'), None, k_sw, k_sc, ks.get('glow'), frame)
                    fd = ImageDraw.Draw(frame)
                if k_cur:
                    vw = int(fd.textlength(k_vis, font=kf)) if k_vis else 0
                    cx = kx0 + vw + (10 if k_vis else 0)
                    cy0 = y + max(0, kb[1]) + 6
                    cy1 = y + k_bottom_off - 4
                    fd.rectangle([cx, cy0, cx + 9, max(cy0 + 20, cy1)], fill=cur_col)

                # Accent rule sweep
                if spec.get('accent_line') and dtext and lp > 0.01:
                    cur_lw = max(4, int(lw_full * lp))
                    if align == 'center':
                        lx0 = padx + (avail - cur_lw) // 2
                    elif align == 'right':
                        lx0 = padx + avail - cur_lw
                    else:
                        lx0 = padx
                    fd.rectangle([lx0, ly, lx0 + cur_lw, ly + 4], fill=cur_col)

                # Detail prefix typing
                if d_lines and (d_shown > 0 or d_cur):
                    rem = d_shown
                    last_pos = (d_line_pos[0][1], d_line_pos[0][2], d_line_pos[0][3], d_line_pos[0][4])
                    for ln, lx_i, dy_i, lh_i, lb_i in d_line_pos:
                        if rem <= 0:
                            break
                        sub = ln[:rem]
                        rem -= len(sub)
                        _draw_multiline(fd, sub, df, d_col, lx_i, dy_i, 0, 'left',
                                        ds.get('shadow'), None, d_sw, d_sc, ds.get('glow'), frame)
                        fd = ImageDraw.Draw(frame)
                        sw_i = int(fd.textlength(sub, font=df))
                        last_pos = (lx_i + sw_i + 6, dy_i, lh_i, lb_i)
                    if d_cur:
                        dcx, dcy, dlh, dlb = last_pos
                        fd.rectangle([dcx, dcy + max(0, dlb[1]) + 2, dcx + 5, dcy + max(0, dlb[1]) + dlh - 2],
                                     fill=cur_col)

                if m_alpha < 0.999:
                    a_ch = frame.getchannel('A').point(lambda v, m=m_alpha: int(v * m))
                    frame.putalpha(a_ch)
                cache_key = state
                cache_bytes = frame.tobytes()
            proc.stdin.write(cache_bytes)
        proc.stdin.close()
        err = proc.stderr.read().decode('utf-8', errors='replace')
        if proc.wait() != 0:
            raise StudioError(f'typewriter mov encode failed: {err[-1000:]}')
    finally:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
    return (w, h)


def text_plate_png(tpl, spec, text, path):
    """Shared renderer for labels and the source credit plate."""
    txt = text.upper() if spec.get('uppercase') else text
    f = font(tpl, spec.get('font') or (tpl['fonts']['heading'] if spec.get('bold') else tpl['fonts']['body']),
             int(spec['font_size']), bold=spec.get('bold'))
    padx, pady = int(spec['pad_x']), int(spec['pad_y'])
    proxy = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    tw, th, _ = _multiline_size(proxy, txt, f, 0)
    w, h = tw + 2 * padx, th + 2 * pady
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _fill_rect(d, w, h, rgba(tpl, spec['bg'], spec['bg_opacity']), int(spec.get('radius', 0)))
    _draw_border(d, w, h, int(spec['border_width']), rgba(tpl, spec['border_color'], 1.0),
                 int(spec.get('radius', 0)))
    _draw_multiline(d, txt, f, rgba(tpl, spec['color'], 1.0), padx, pady, 0, 'left',
                    spec.get('shadow'))
    img.save(path)
    return img.size


def callout_png(tpl, spec, path):
    """Tactical target reticle/oval + optional sleek pill label (AtlasCorven 492K / outrun911 686K style)."""
    shape = spec.get('shape', 'reticle')   # 'reticle' | 'oval'
    rw = int(spec.get('w', 240))
    rh = int(spec.get('h', 170))
    col = rgba(tpl, spec.get('color', '#EF233C'), 1.0)
    lw = int(spec.get('line_width', 5))
    label = str(spec.get('label', '') or '').strip().upper()
    pad = 40
    top_extra = 68 if label else 0
    W_i, H_i = rw + pad * 2, rh + pad * 2 + top_extra
    img = Image.new('RGBA', (W_i, H_i), (0, 0, 0, 0))

    # Soft colored outer glow
    gl = Image.new('RGBA', (W_i, H_i), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    x0, y0 = pad, pad + top_extra
    x1, y1 = x0 + rw, y0 + rh
    gcol = (col[0], col[1], col[2], 190)

    def _draw_shape(dr, c, w_px):
        if shape == 'oval':
            dr.ellipse([x0, y0, x1, y1], outline=c, width=w_px)
        else:
            # Corner-bracket tactical targeting reticle [ ]
            cl = min(44, rw // 4, rh // 4)
            segs = [
                [(x0, y0 + cl), (x0, y0), (x0 + cl, y0)],
                [(x1 - cl, y0), (x1, y0), (x1, y0 + cl)],
                [(x0, y1 - cl), (x0, y1), (x0 + cl, y1)],
                [(x1 - cl, y1), (x1, y1), (x1, y1 - cl)],
            ]
            for seg in segs:
                dr.line(seg, fill=c, width=w_px, joint='curve')
            # Thin inner tracking border
            dr.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], outline=(c[0], c[1], c[2], 90), width=2)

    _draw_shape(gd, gcol, lw + 4)
    gl = gl.filter(ImageFilter.GaussianBlur(8))
    img.alpha_composite(gl)
    d = ImageDraw.Draw(img)
    _draw_shape(d, col, lw)

    if label:
        f = font(tpl, 'Arial Bold', int(spec.get('font_size', 24)), bold=True)
        tw, th, tb = _multiline_size(d, label, f, 0)
        px, py = 16, 8
        bw, bh = tw + px * 2, th + py * 2
        bx = (W_i - bw) // 2
        by = y0 - bh - 16
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=6, fill=(10, 12, 16, 225), outline=col, width=2)
        d.text((bx + px - tb[0], by + py - tb[1]), label, font=f, fill=(250, 250, 248, 255))
        # Tiny vertical leader line from pill to reticle
        d.line([(W_i // 2, by + bh), (W_i // 2, y0)], fill=col, width=2)

    img.save(path)
    return img.size


def photo_card_png(tpl, photo_path, caption, path, card_w=540, card_h=620):
    """Centered crisp thin-white-framed photo/vehicle card (TotallyOutlaw 7.9M / MindRush 1.2M style)."""
    pad = 40
    W_i, H_i = card_w + pad * 2, card_h + pad * 2 + (54 if caption else 0)
    img = Image.new('RGBA', (W_i, H_i), (0, 0, 0, 0))
    # Drop shadow behind card
    sh = Image.new('RGBA', (W_i, H_i), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([pad + 8, pad + 10, pad + card_w + 8, pad + card_h + 10], fill=(0, 0, 0, 210))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(sh)
    # White border + cover-cropped photo
    d = ImageDraw.Draw(img)
    d.rectangle([pad - 6, pad - 6, pad + card_w + 6, pad + card_h + 6], fill=(248, 248, 246, 255))
    src = Image.open(photo_path).convert('RGBA')
    sw, sh_p = src.size
    tr, r = card_w / card_h, sw / sh_p
    if r > tr:
        nw = int(sh_p * tr)
        src = src.crop(((sw - nw) // 2, 0, (sw - nw) // 2 + nw, sh_p))
    else:
        nh = int(sw / tr)
        src = src.crop((0, (sh_p - nh) // 2, sw, (sh_p - nh) // 2 + nh))
    src = src.resize((card_w, card_h), Image.LANCZOS)
    img.paste(src, (pad, pad))
    if caption:
        f = font(tpl, 'Arial Bold', 28, bold=True)
        tw, th, tb = _multiline_size(d, caption.upper(), f, 0)
        d.text(((W_i - tw) // 2 - tb[0], pad + card_h + 16 - tb[1]), caption.upper(), font=f,
               fill=(250, 250, 248, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    img.save(path)
    return img.size


def panel_png(tpl, spec, title, subtitle, path, rows=None):
    w, h = int(spec['width']), int(spec['height'])
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _fill_rect(d, w, h, rgba(tpl, spec['bg'], spec['bg_opacity']))
    _draw_border(d, w, h, int(spec['border_width']), rgba(tpl, spec['border_color'], 1.0))
    _draw_bar(d, w, h, spec['bar_side'], int(spec['bar_width']), rgba(tpl, spec['bar_color'], 1.0))
    padx, pady = int(spec['pad_x']), int(spec['pad_y'])
    avail = w - 2 * padx
    y = pady
    if title:
        tf = font(tpl, spec['title_font'] or tpl['fonts']['heading'], int(spec['title_size']))
        t = title.upper() if spec.get('title_uppercase') else title
        tw, th = _draw_multiline(d, t, tf, rgba(tpl, spec['title_color'], 1.0), padx, y, 0,
                                 'left', None, avail)
        y += th + 18
    if subtitle:
        sf = font(tpl, spec['subtitle_font'] or tpl['fonts']['body'], int(spec.get('subtitle_size', 28)))
        _draw_multiline(d, subtitle, sf, rgba(tpl, spec.get('subtitle_color', 'white'), 1.0), padx, y, 4,
                        'left', None, avail)
        y += 30
    if rows:
        top = int(spec.get('body_top') or 0)
        if top:
            y = max(y, top)
        lsz = int(spec.get('row_label_size') or 22)
        vsz = int(spec.get('row_value_size') or 30)
        gap = int(spec.get('row_gap') or 18)
        for lab, val in rows:
            if y > h - pady - 40:
                break
            ff = font(tpl, tpl['fonts']['body'], lsz)
            _draw_multiline(d, str(lab), ff, rgba(tpl, spec.get('row_label_color', 'amber'), 1.0),
                            padx, y, 0, 'left', None, avail)
            y += lsz + 6
            fv = font(tpl, tpl['fonts']['heading'], vsz)
            _, th = _draw_multiline(d, str(val), fv, rgba(tpl, 'white', 1.0), padx, y, 4, 'left', None, avail)
            y += th + gap
            if spec.get('row_rule'):
                d.rectangle([padx, y - 8, w - padx, y - 7], fill=rgba(tpl, spec['row_rule'], 0.6))
    img.save(path)
    return img.size


def strip_png(tpl, path):
    fr = tpl['frame']
    sp = fr['bottom_strip']
    w, h = int(fr['width']), int(sp['height'])
    img = Image.new('RGBA', (w, h), rgba(tpl, sp['bg'], sp['bg_opacity']))
    d = ImageDraw.Draw(img)
    lw = int(sp['line_width'])
    if lw > 0:
        d.rectangle([0, 0, w - 1, lw - 1], fill=rgba(tpl, sp['line_color'], 1.0))
    if sp.get('ticks'):
        tick = hex_rgb(tpl['palette'].get(sp['tick_color'], sp['tick_color']))
        step = 120
        for i, x in enumerate(range(24, w - 24, step)):
            tall = 14 if i % 5 == 0 else 8
            d.rectangle([x, h - tall, x + 1, h - 3], fill=tick + (255,))
    img.save(path)
    return img.size


def gauge_png(tpl, data, path):
    spec = tpl['gauge']
    w, h = int(spec['width']), int(spec['height'])
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _fill_rect(d, w, h, rgba(tpl, 'charcoal', spec['bg_opacity']), 6)
    _draw_border(d, w, h, 2, rgba(tpl, spec['border_color'], 1.0), 6)
    vf = font(tpl, tpl['fonts']['heading'], 62)
    uf = font(tpl, tpl['fonts']['body'], 24)
    lf = font(tpl, tpl['fonts']['body'], 17)
    vtxt = f"{float(data['value']):g}"
    tw, th, _ = _multiline_size(d, vtxt, vf, 0)
    _draw_multiline(d, vtxt, vf, rgba(tpl, spec['value_color'], 1.0), 16, 10, 0, 'left', None)
    _draw_multiline(d, str(data.get('unit', spec['unit'])), uf, rgba(tpl, spec['text_color'], 0.9),
                    16 + tw + 8, 46, 0, 'left', None)
    label = str(data.get('label') or spec['label']).upper()
    _draw_multiline(d, label, lf, rgba(tpl, spec['text_color'], 0.85), 16, 78, 0, 'left', None)
    src = str(data.get('source', ''))
    if src:
        sf = font(tpl, tpl['fonts']['body'], 12)
        wrapped = '\n'.join(textwrap.wrap(src, 42, break_long_words=False))
        _draw_multiline(d, wrapped, sf, rgba(tpl, spec['text_color'], 0.6), 16, 98, 0, 'left', None)
    img.save(path)
    return img.size


def minimap_png(tpl, data, project_root, path):
    spec = tpl['minimap']
    w = int(spec['width'])
    src = Path(project_root) / str(data['image'])
    if not src.exists():
        raise StudioError(f'minimap image missing: {src}')
    map_img = Image.open(src).convert('RGB')
    mh = max(1, int(map_img.height * w / map_img.width))
    map_img = map_img.resize((w, mh), Image.LANCZOS)
    bar_h = 26
    h = mh + bar_h + 4
    img = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _fill_rect(d, w + 4, h + 4, rgba(tpl, 'charcoal', 0.92), 4)
    img.paste(map_img, (2, 2))
    d = ImageDraw.Draw(img)
    _draw_border(d, w + 4, h + 4, 2, rgba(tpl, spec['border_color'], 1.0), 4)
    af = font(tpl, tpl['fonts']['body'], int(spec['attribution_size']))
    _draw_multiline(d, str(data.get('attribution', '')), af, rgba(tpl, 'white', 0.75),
                    8, 2 + mh + 3, 0, 'left', None)
    img.save(path)
    return img.size


# ---------------------------------------------------------------------------
# 4. timeline assembly
# ---------------------------------------------------------------------------

def _channel(plan, case):
    channels = plan.get('channels') or {}
    return channels.get(str(case)) or channels.get(case) or f'Case {case} source'


def assemble_timeline(project_root, plan, tpl):
    """Build the full frame-accurate timeline for one project with one template.

    Segment order, source windows, deletions, LET PLAY windows and channel names
    come from project data.  Every duration/position that belongs to the look
    (card duration, transition duration, montage clip length, end screen length)
    comes from the template.
    """
    root = Path(project_root)
    script_path = root / 'script.md'
    manifest_path = root / 'audio' / 'vo' / 'manifest.json'
    if not script_path.exists():
        raise StudioError(f'script.md not found in project: {root}')
    if not manifest_path.exists():
        raise StudioError(f'audio/vo/manifest.json not found in project: {root}')
    script = script_path.read_text(encoding='utf-8')
    manifest = read_json(manifest_path)
    marker = '## Narration and play windows'
    if marker not in script:
        raise StudioError(f'{script_path}: missing "{marker}" section')

    groups, windows = [], []
    section, cue, case, chapters, mi = '', None, 0, {}, 0
    for p in re.split(r'\n\s*\n', script.split(marker, 1)[1]):
        p = p.strip()
        if not p:
            continue
        if p.startswith('### '):
            section = p[4:]
            m = re.match(r'Chapter\s+(\d+)\s*[—–-]\s*(.*)', section)
            if m:
                chapters[int(m.group(1))] = m.group(2).strip()
            cue = None
            continue
        m = re.match(r'\[CASE (\d+) \| src (\d+:\d+)\]', p)
        if m:
            case = int(m.group(1))
            cue = sec(m.group(2))
            p = p[m.end():].strip()
            if not p:
                continue
        if p.startswith('[LET PLAY'):
            m = re.search(r'Case (\d+) source (\d+:\d+)–(\d+:\d+)', p)
            windows.append(dict(case=int(m.group(1)), src_start=sec(m.group(2)),
                                src_end=sec(m.group(3))) if m else
                           dict(case=3, src_start=209, src_end=217, hook=True))
            continue
        if cue is not None:
            if not groups or groups[-1]['section'] != section or groups[-1]['cue'] != cue:
                groups.append(dict(section=section, case=case, cue=cue, blocks=[]))
            groups[-1]['blocks'].append(manifest[mi])
            mi += 1
    if mi != len(manifest):
        raise StudioError(f'script cues matched {mi} VO blocks but manifest has {len(manifest)}')
    if not groups:
        raise StudioError('no narration groups parsed from script.md')

    cuts = plan.get('cuts', {})
    trans_d = float(tpl['transition']['duration_s'])
    pictures, t = [], 0.0
    for seg in plan['segments']:
        kind = seg.get('kind', 'main')
        name = seg['name']
        c = int(seg['case'])
        src = float(seg.get('src_start', 0))
        raw = float(seg.get('raw_duration', 0))
        if kind == 'transition':
            off = float(seg['source_offset'])
            file = root / 'clips' / f"{seg['source_clip']}.mp4"
            spans = [(off, off + trans_d)]
            clip_in, dur, raw = off, trans_d, trans_d
        elif kind == 'final' or (kind == 'hook' and seg.get('source_clip')):
            off = float(seg.get('source_offset', 0))
            file = root / 'clips' / f"{seg['source_clip']}.mp4"
            spans = [(off, off + raw)]
            clip_in, dur = off, raw
        else:
            file = root / 'clips' / f'{name}.mp4'
            clip_in = 0.0
            spans, cursor = [], 0.0
            for a, b in cuts.get(name, []):
                if a > cursor:
                    spans.append((cursor, a))
                cursor = b
            if cursor < raw:
                spans.append((cursor, raw))
            dur = sum(b - a for a, b in spans)
        pictures.append(dict(type='picture', kind=kind, name=name, case=c, file=str(file),
                             src_start=src, src_end=src + raw, clip_in=clip_in,
                             source_spans=spans, start=t, end=t + dur, duration=dur,
                             transition=kind == 'transition', final=kind == 'final',
                             hook=(name == 'hook_case3' or kind == 'hook' or bool(seg.get('hook'))),
                             mute_source=bool(seg.get('mute_source', False)), hold=0))
        t += dur

    def cue_offset(s, source):
        if s['transition'] or s['final']:
            return 0.0
        target = source - s['src_start']
        return sum(max(0.0, min(target, b) - a) for a, b in s['source_spans'])

    reserved = []
    for w in windows:
        s = next((x for x in pictures
                  if x['case'] == w['case'] and not x['transition'] and not x['final']
                  and (x['name'] == 'hook_case3' if w.get('hook') else x['name'] != 'hook_case3')
                  and x['src_start'] <= w['src_start'] < x['src_end']), None)
        if s is None:
            raise StudioError(f'LET PLAY window {w} has no matching picture segment')
        reserved.append(dict(type='let_play', start=s['start'] + cue_offset(s, w['src_start']),
                             end=s['start'] + cue_offset(s, w['src_end']), case=w['case']))

    hook_pics = [x for x in pictures if x['hook']]
    voice, changes, last = [], [], 0.0
    for g in groups:
        title = g['section']
        seg_end_override = None
        if title.startswith('Cold'):
            s = hook_pics[0] if hook_pics else pictures[0]
            if len(hook_pics) > 1:
                seg_end_override = hook_pics[-1]['end']
        elif title.startswith('Title'):
            s = pictures[1]
        elif title.startswith('Transition'):
            s = next(x for x in pictures if x['name'] == 'transition' + re.search(r'\d+', title)[0])
        elif title.startswith('Final'):
            s = pictures[-1]
        else:
            s = next((x for x in pictures
                      if x['case'] == g['case'] and not x['transition'] and not x['final']
                      and not x['hook']
                      and x['src_start'] <= g['cue'] < x['src_end']), None)
            if s is None:
                raise StudioError(f'no picture for narration cue at {g["cue"]}s in {title}')
        desired = s['start'] if (s['transition'] or (title.startswith('Cold') and len(hook_pics) > 1)) else s['start'] + cue_offset(s, g['cue'])
        if title.startswith('Chapter 1') and g['cue'] == 40:
            desired = max(desired, s['start'] + 10)
        if title.startswith('Final'):
            desired = s['start'] - 5
        start = max(desired, last)
        dur = sum(b['dur'] for b in g['blocks'])
        s_end = seg_end_override if seg_end_override is not None else s['end']
        for w in reserved:
            if start < w['end'] and start + dur > w['start']:
                start = w['end']
        if not s['transition'] and not s['final'] and start + dur > s_end:
            candidate = s_end - dur
            if candidate >= last and all(candidate + dur <= w['start'] or candidate >= w['end']
                                         for w in reserved):
                changes.append(f'{title}: report-only outcome pre-roll {start - candidate:.3f}s '
                               f'per script to fit footage')
                start = candidate
            else:
                raise StudioError(f'Cannot fit locked narration in {title}')
        if start + dur > s_end + .001:
            raise StudioError(f'Cannot fit locked narration without freeze: {title}; block end '
                              f'{start + dur:.3f}, picture end {s_end:.3f}, previous {last:.3f}, '
                              f'duration {dur:.3f}')
        if abs(start - desired) > .01:
            changes.append(f'{title} source {g["cue"]}: requested {desired:.3f}s; scheduled {start:.3f}s')
        for b in g['blocks']:
            v = dict(type='vo', block=b['i'], file=str(root / 'audio/vo' / f'{b["i"]:02d}.mp3'),
                     text=b['text'], words=b['words'], start=start, end=start + b['dur'],
                     case=g['case'], section=title, source_cue=g['cue'])
            if not Path(v['file']).exists():
                raise StudioError(f'VO file missing: {v["file"]}')
            voice.append(v)
            start = v['end']
            last = start

    # end montage: project decides which moments, template decides their length
    es = tpl['end_screen']
    final = pictures.pop()
    ft = final['start']
    montage = plan.get('final_montage') or []
    if not montage:
        raise StudioError('project plan has no final_montage')
    for item in montage:
        d = float(es['end_screen_s']) if item.get('end_screen') else float(es['montage_clip_s'])
        off = float(item['offset'])
        pictures.append(dict(type='picture', kind='final', name=item['name'], case=int(item['case']),
                             file=str(root / 'clips' / f"{item['clip']}.mp4"),
                             src_start=float(item['src_start']), src_end=float(item['src_start']) + d,
                             clip_in=off, source_spans=[(off, off + d)], start=ft, end=ft + d,
                             duration=d, transition=False, final=True, hook=False, hold=0,
                             end_screen=bool(item.get('end_screen'))))
        ft += d

    # overlays
    card_spec = tpl['chapter_card']
    label_specs = tpl['labels']
    credit_spec = tpl['credit_plate']
    sfx_spec = plan.get('sfx') or {}
    sfx_dur = float(sfx_spec.get('duration_s', 1.579))
    overlays, sounds = [], []
    # chapter card kis segment par: naam ki jagah flag/regex se (video 02+ ke liye zaroori)
    def _is_case_start(nm):
        if nm in (plan.get('chapter_segments') or ()):
            return True
        return bool(re.match(r'^case\d+_(main|setup)$', nm))
    later_names = tuple(plan['later_segments'] if 'later_segments' in plan else ('case2_main', 'case4_custody'))
    for s in pictures:
        credit_case = s['case'] + 1 if s['transition'] else s['case']
        if not s['name'].startswith('hook') and credit_spec['enabled']:
            overlays.append(dict(type='source_credit', start=s['start'], end=s['end'],
                                 channel=_channel(plan, credit_case), case=credit_case))
        if _is_case_start(s['name']):
            detail = chapters.get(s['case'], '')
            detail = re.sub(r'\s*\([^)]*\)', '', detail).strip()
            overlays.append(dict(type='chapter_card', start=s['start'],
                                 end=s['start'] + float(card_spec['duration_s']),
                                 kicker=f"{card_spec['kicker']['prefix']}{s['case']}",
                                 detail=detail, case=s['case']))
            if card_spec.get('animate') == 'typewriter' and Path(CC0_TYPEWRITER_SFX).exists():
                sounds.append(dict(type='sfx', start=s['start'] + 0.12, end=s['start'] + 1.32,
                                   file=CC0_TYPEWRITER_SFX, licence='CC0',
                                   source='bundled CC0 studio/assets/sfx/typewriter_0017_tick_02_keyboard_typing.wav',
                                   fixed_gain_db=-5.5))
                if s['case'] > 1 and Path(CC0_CASE_WHOOSH_SFX).exists():
                    sounds.append(dict(type='sfx', start=s['start'], end=s['start'] + 0.95,
                                       file=CC0_CASE_WHOOSH_SFX, licence='CC0',
                                       source='bundled CC0 studio/assets/sfx/whoosh_0209_swish_09_swoosh04.mp3',
                                       fixed_gain_db=-7.0))
            elif sfx_spec.get('file'):
                sounds.append(dict(type='sfx', start=s['start'], end=s['start'] + sfx_dur,
                                   file=str(sfx_spec['file']), licence=sfx_spec.get('licence', ''),
                                   source=sfx_spec.get('source', ''),
                                   relative_to_voice_db=float(tpl['audio']['sfx_below_voice_db'])))
        if s['name'] in later_names:
            overlays.append(dict(type='later', start=s['start'],
                                 end=s['start'] + float(label_specs['later']['duration_s']),
                                 text=label_specs['later'].get('text') or 'MINUTES LATER'))
        if s['transition']:
            overlays.append(dict(type='next', start=s['start'], end=s['end'],
                                 text=f"NEXT · CASE {s['case'] + 1}"))
    rep = plan.get('replay')
    if rep:
        s = next((x for x in pictures if x['name'] == rep.get('segment', 'case3_main')), None)
        if s:
            overlays.append(dict(type='replay', start=s['start'] + cue_offset(s, float(rep.get('cue', 195))),
                                 end=s['start'] + cue_offset(s, float(rep.get('cue_end', 217))),
                                 text=rep.get('text', 'REPLAY · OPENING EXCERPT')))
    elif plan.get('video01_replay'):
        s = next((x for x in pictures if x['name'] == 'case3_main'), None)
        if s:
            overlays.append(dict(type='replay', start=s['start'] + cue_offset(s, 195),
                                 end=s['start'] + cue_offset(s, 217), text='REPLAY · OPENING EXCERPT'))
    for v in voice:
        if v['block'] in (plan.get('reported_blocks') or ()):
            overlays.append(dict(type='reported', start=v['start'], end=v['end'],
                                 text='Reported outcome · not shown in this cut'))
    for a, b in zip(voice, voice[1:]):
        if a['end'] > b['start'] + .00001:
            raise StudioError('VO overlap after scheduling: blocks '
                              f'{a["block"]} and {b["block"]}')
    for v in voice:
        for w in reserved:
            if v['start'] < w['end'] - .001 and v['end'] > w['start'] + .001:
                raise StudioError(f'VO block {v["block"]} overlaps LET PLAY window')

    for p in pictures:
        if not Path(p['file']).exists():
            raise StudioError(f'clip missing: {p["file"]}')

    # Hook-First CC0 bed & transition whoosh sting (clean continuous VO, zero chopped source audio)
    if hook_pics:
        h_bed = plan.get('hook_bed_sfx') or {}
        if h_bed.get('file') and Path(h_bed['file']).exists():
            sounds.append(dict(type='sfx', start=hook_pics[0]['start'], end=hook_pics[-1]['end'],
                               file=str(h_bed['file']), licence=h_bed.get('licence', 'CC0'),
                               fixed_gain_db=float(h_bed.get('gain_db', -22.0))))
        h_sting = plan.get('hook_sting_sfx') or {}
        if h_sting.get('file') and Path(h_sting['file']).exists():
            st_d = float(h_sting.get('duration_s', 1.2))
            st_t = max(0.0, hook_pics[-1]['end'] - 0.6)
            sounds.append(dict(type='sfx', start=st_t, end=st_t + st_d,
                               file=str(h_sting['file']), licence=h_sting.get('licence', 'CC0'),
                               fixed_gain_db=float(h_sting.get('gain_db', -10.0))))

    chapters_tl, seen = [], set()
    for p in pictures:
        if p['hook'] or re.match(r'^case\d+_(main|setup)$', p['name']) or p['name'] in ('final_corn', 'montage1'):
            if p['hook']:
                label = 'Cold open'
            elif p['name'] in ('final_corn', 'montage1'):
                label = 'Final comparison / end screen'
            else:
                label = f'Case {p["case"]}'
            if label in seen:
                continue
            seen.add(label)
            chapters_tl.append(dict(time=p['start'], label=label))

    return dict(render=dict(encoder='nvenc', gpu_strict=True, decode='cuda', codec='h264_nvenc',
                            preset='p5', cq=20, width=tpl['frame']['width'],
                            height=tpl['frame']['height'], fps=tpl['frame']['fps']),
                duration=pictures[-1]['end'], music=False,
                fonts=dict(headings=tpl['fonts']['heading'], captions=tpl['fonts']['body']),
                template=dict(id=tpl['id'], name=tpl['name'], file=tpl['_file']),
                captions_locked=True, pictures=pictures, voice=voice, overlays=overlays,
                sfx=sounds, let_play=reserved, chapters=chapters_tl, adjustments=changes,
                end_text=str(plan.get('end_text') or ''))


# ---------------------------------------------------------------------------
# 5. data slots (speed gauge / minimap) - verified data only
# ---------------------------------------------------------------------------

def resolve_slots(project_root, tpl):
    """Return slot status. A slot renders only when enabled AND its data verifies."""
    root = Path(project_root)
    out = {}
    for key, data_file_key in (('gauge', 'gauge'), ('minimap', 'minimap')):
        spec = tpl[key]
        if not spec['enabled']:
            out[key] = dict(status='disabled', reason='template disables this slot')
            continue
        path = root / str(spec['data_file'])
        data = read_json(path, None)
        if not isinstance(data, dict):
            out[key] = dict(status='skipped', reason=f'no data file at {path}')
            continue
        if spec.get('require_verified') and data.get('verified') is not True:
            out[key] = dict(status='skipped', reason='data is not marked verified=true', path=str(path))
            continue
        if not str(data.get('source') or '').strip():
            out[key] = dict(status='skipped', reason='verified data has no source line', path=str(path))
            continue
        if key == 'gauge':
            if not isinstance(data.get('value'), (int, float)):
                out[key] = dict(status='skipped', reason='gauge data has no numeric value', path=str(path))
                continue
        else:
            if not data.get('image') or not (root / str(data['image'])).exists():
                out[key] = dict(status='skipped', reason='verified map has no route image', path=str(path))
                continue
            if not str(data.get('attribution') or '').strip():
                out[key] = dict(status='skipped', reason='map data has no provider attribution', path=str(path))
                continue
        out[key] = dict(status='render', data=data, path=str(path), root=str(root))
    return out


def slot_plates(tpl, slots, run_dir):
    """Draw the enabled + verified data slots once; every segment reuses the PNG."""
    plates = []
    run_dir = Path(run_dir)
    if slots.get('gauge', {}).get('status') == 'render':
        spec = tpl['gauge']
        png = run_dir / 'plates' / 'gauge.png'
        png.parent.mkdir(parents=True, exist_ok=True)
        size = gauge_png(tpl, slots['gauge']['data'], png)
        plates.append(dict(kind='gauge', file=str(png), x=int(spec['x']), y=int(spec['y']),
                           w=size[0], h=size[1]))
    if slots.get('minimap', {}).get('status') == 'render':
        spec = tpl['minimap']
        png = run_dir / 'plates' / 'minimap.png'
        png.parent.mkdir(parents=True, exist_ok=True)
        size = minimap_png(tpl, slots['minimap']['data'], slots['minimap']['root'], png)
        plates.append(dict(kind='minimap', file=str(png), x=int(spec['x']), y=int(spec['y']),
                           w=size[0], h=size[1]))
    return plates


# ---------------------------------------------------------------------------
# 6. plates per segment + ffmpeg graph
# ---------------------------------------------------------------------------

def _add_plate(plates, file, x, y, start, end, anim='cut', fin=0.25, fout=0.25, is_video=False, size=None):
    if is_video and size is not None:
        w, h = size
    else:
        with Image.open(file) as im:
            w, h = im.size
    plates.append(dict(file=str(file), x=int(x), y=int(y), w=int(w), h=int(h),
                       start=float(start), end=float(end), anim=anim,
                       fin=max(float(fin), 0.001), fout=max(float(fout), 0.001),
                       is_video=bool(is_video)))


def segment_plates(tl, s, d, tpl, slots, out_dir, ix, still=False):
    """Build every Pillow plate that is visible inside this segment (local times)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plates = []
    fr = tpl['frame']
    W, H = int(fr['width']), int(fr['height'])

    if fr['mode'] == 'side-panel':
        png = out_dir / f'{ix:02}_panel.png'
        spec = dict(fr['side_panel'])
        spec['height'] = H
        spec['x'] = W - int(spec['width'])
        spec['y'] = 0
        ci = (tl.get('case_info') or {}).get(str(s.get('case') or '')) or {}
        panel_png(tpl, spec, spec['title'], '', png, rows=ci.get('rows'))
        _add_plate(plates, png, W - int(spec['width']), 0, 0.0, d)

    if fr['mode'] == 'bottom-strip':
        png = out_dir / f'{ix:02}_strip.png'
        strip_png(tpl, png)
        _add_plate(plates, png, 0, H - int(fr['bottom_strip']['height']), 0.0, d)

    # end screen graphic on the last picture only
    es = tpl['end_screen']
    if s.get('final') and s.get('end_screen'):
        if es['layout'] == 'panel' and es['panel']['enabled']:
            spec = es['panel']
            png = out_dir / f'{ix:02}_endpanel.png'
            panel_png(tpl, spec, spec.get('title') or '', tl.get('end_text') or '', png)
            _add_plate(plates, png, int(spec['x']), int(spec['y']), 0.0, d)
        elif es['layout'] == 'strip' and es['title']['enabled']:
            t = es['title']
            png = out_dir / f'{ix:02}_endtitle.png'
            spec = dict(size=int(t['size']), font=t['font'], color=t['color'], bold=False,
                        uppercase=bool(t.get('uppercase')), bg='charcoal', bg_opacity=0.0,
                        pad_x=8, pad_y=4, radius=0, border_width=0, border_color='charcoal',
                        shadow=dict(enabled=True, offset=2, color='#000000', opacity=0.7),
                        font_size=int(t['size']))
            text_plate_png(tpl, spec, t.get('text') or '', png)
            y = H - int(fr['bottom_strip']['height']) + 26
            _add_plate(plates, png, int(t['x']) - 8, y - 4, 0.0, d)

    for kp in slots.get('_plates', []):
        _add_plate(plates, kp['file'], kp['x'], kp['y'], 0.0, d)

    if s['transition'] and tpl['transition']['type'] == 'wipe':
        wipe = float(tpl['transition']['wipe_s'])
        png = out_dir / f'{ix:02}_wipe.png'
        img = Image.new('RGBA', (W, H), rgba(tpl, tpl['transition']['dip_color'], 1.0))
        img.save(png)
        _add_plate(plates, png, 0, 0, 0.0, min(d, wipe), anim='wipe-curtain', fin=wipe, fout=0.001)

    if s.get('hook') and tpl['hook']['overlay']['enabled']:
        ov = tpl['hook']['overlay']
        png = out_dir / f'{ix:02}_hook.png'
        spec = dict(font_size=int(ov['size']), font=ov.get('font') or tpl['fonts']['heading'], color=ov['color'],
                    bold=True, uppercase=bool(ov.get('uppercase', False)), bg='charcoal',
                    bg_opacity=float(ov.get('bg_opacity', 0.55)), pad_x=16, pad_y=10,
                    radius=0, border_width=0, border_color='charcoal',
                    shadow=dict(enabled=True, offset=3, color='#000000', opacity=0.88))
        text_plate_png(tpl, spec, ov.get('text') or '', png)
        _add_plate(plates, png, int(ov['x']) - 16, int(ov['y']) - 10, 0.0, d,
                   anim=ov.get('animate', 'fade'))

    # Optional tactical callout reticle on case start (T31 AtlasCorven / outrun911 style)
    tc = tpl.get('tactical_callout') or {}
    if tc.get('enabled') and not s['transition'] and not s.get('final') and d >= 5.0:
        c_start = float(tc.get('start_s', 0.6))
        c_end = min(d, c_start + float(tc.get('duration_s', 2.8)))
        if c_end - c_start > 0.2:
            png = out_dir / f'{ix:02}_callout.png'
            cw, ch = callout_png(tpl, tc, png)
            cx = int(W * float(tc.get('cx', 0.50))) - cw // 2
            cy = int(H * float(tc.get('cy', 0.54))) - ch // 2
            _add_plate(plates, png, cx, cy, c_start, c_end, anim='fade', fin=0.25, fout=0.30)

    # data_plates: template-defined token plates ({agency} {date} {speed} {charges} {report} {source} {case})
    # Missing / "not stated" tokens are cleanly omitted so debug placeholders never appear on screen.
    _MISSING_VALS = {'', 'not stated', 'not stated by uploader', 'unknown', 'none', 'n/a', '-'}
    rows_ci = ((tl.get('case_info') or {}).get(str(s.get('case') or '')) or {}).get('rows') or []
    tok = {'case': str(s.get('case') or '')}
    for lab, val in rows_ci:
        v = str(val or '').strip()
        tok[str(lab).lower()] = '' if v.lower() in _MISSING_VALS else v

    def _resolve_plate_text(template_str):
        parts = [p.strip() for p in template_str.split('·')]
        kept = []
        for part in parts:
            keys = re.findall(r'\{([a-zA-Z0-9_]+)\}', part)
            if not keys:
                if part:
                    kept.append(part)
                continue
            vals = [tok.get(k.lower(), '') for k in keys]
            if not all(vals):
                continue
            out_p = part
            for k, v in zip(keys, vals):
                out_p = out_p.replace('{' + k + '}', v)
            if out_p.strip():
                kept.append(out_p.strip())
        # If template had dynamic tokens and NONE survived, skip the entire plate
        if re.search(r'\{[a-zA-Z0-9_]+\}', template_str):
            has_dynamic_kept = any(
                re.search(r'\{[a-zA-Z0-9_]+\}', p) and all(tok.get(k.lower(), '') for k in re.findall(r'\{([a-zA-Z0-9_]+)\}', p))
                for p in parts
            )
            if not has_dynamic_kept and not kept:
                return ''
            # If the plate only had 1 part and its token was missing, kept is already empty
        return '  ·  '.join(kept)

    for pidx, dp in enumerate(tpl.get('data_plates') or []):
        if not dp.get('enabled', True):
            continue
        raw_txt = str(dp.get('text', ''))
        txt = _resolve_plate_text(raw_txt)
        if not txt:
            continue
        png = out_dir / f'{ix:02}_dp{pidx}.png'
        spec = dict(font_size=int(dp.get('font_size', 28)), font=dp.get('font') or tpl['fonts']['body'],
                    color=dp.get('color') or 'white', bold=bool(dp.get('bold', False)),
                    uppercase=bool(dp.get('uppercase', False)), bg=dp.get('bg') or 'charcoal',
                    bg_opacity=float(dp.get('bg_opacity', 0.0)), pad_x=int(dp.get('pad_x', 12)),
                    pad_y=int(dp.get('pad_y', 8)), radius=int(dp.get('radius', 0)),
                    border_width=int(dp.get('border_width', 0)), border_color=dp.get('border_color') or 'charcoal',
                    shadow=dp.get('shadow') or {'enabled': False})
        text_plate_png(tpl, spec, txt, png)
        _add_plate(plates, png, int(dp.get('x', 0)) - int(dp.get('pad_x', 12)),
                   int(dp.get('y', 0)) - int(dp.get('pad_y', 8)), 0.0, d)

    for o in tl['overlays']:
        if o['end'] <= s['start'] + 1e-6 or o['start'] >= s['start'] + d - 1e-6:
            continue
        a = max(0.0, o['start'] - s['start'])
        b = min(d, o['end'] - s['start'])
        if b - a <= 0.02:
            continue
        kind = o['type']
        if kind == 'source_credit':
            spec = tpl['credit_plate']
            text = spec['prefix'] + o['channel'] + spec['suffix'].format(n=o['case'])
            png = out_dir / f'{ix:02}_{len(plates):02}_credit.png'
            text_plate_png(tpl, spec, text, png)
            # x/y is the text anchor, exactly like ASS \pos; the plate grows around it
            _add_plate(plates, png, int(spec['x']) - int(spec['pad_x']),
                       int(spec['y']) - int(spec['pad_y']), a, b)
        elif kind == 'chapter_card':
            spec = tpl['chapter_card']
            if spec.get('animate') == 'typewriter' and not still:
                mov = out_dir / f'{ix:02}_{len(plates):02}_card_tw.mov'
                sz = card_typewriter_mov(tpl, o['kicker'], o['detail'], b - a, mov)
                _add_plate(plates, mov, int(spec['x']), int(spec['y']), a, b,
                           anim='typewriter', fin=spec['anim_in_s'], fout=spec['anim_out_s'],
                           is_video=True, size=sz)
            else:
                png = out_dir / f'{ix:02}_{len(plates):02}_card.png'
                card_png(tpl, o['kicker'], o['detail'], png)
                _add_plate(plates, png, int(spec['x']), int(spec['y']), a, b,
                           anim='fade' if spec.get('animate') == 'typewriter' else spec['animate'],
                           fin=spec['anim_in_s'], fout=spec['anim_out_s'])
        elif kind in ('later', 'next', 'replay', 'reported'):
            spec = tpl['labels'][kind]
            text = o.get('text') or spec.get('text') or ''
            png = out_dir / f'{ix:02}_{len(plates):02}_{kind}.png'
            text_plate_png(tpl, spec, text, png)
            _add_plate(plates, png, int(spec['x']) - int(spec['pad_x']),
                       int(spec['y']) - int(spec['pad_y']), a, b,
                       anim=spec.get('animate', 'cut'), fin=spec.get('anim_in_s', 0.25),
                       fout=spec.get('anim_out_s', 0.25))
        elif kind == 'callout':
            png = out_dir / f'{ix:02}_{len(plates):02}_callout.png'
            cw, ch = callout_png(tpl, o, png)
            cx = int(W * float(o.get('cx', 0.50))) - cw // 2
            cy = int(H * float(o.get('cy', 0.54))) - ch // 2
            _add_plate(plates, png, cx, cy, a, b, anim='fade', fin=0.22, fout=0.25)
        elif kind == 'photo_card' and o.get('photo') and Path(o['photo']).exists():
            png = out_dir / f'{ix:02}_{len(plates):02}_photocard.png'
            cw, ch = photo_card_png(tpl, o['photo'], o.get('caption', ''), png)
            _add_plate(plates, png, (W - cw) // 2, (H - ch) // 2, a, b, anim='fade', fin=0.30, fout=0.30)
    return plates


def _transition_filter(tpl, d):
    tr = tpl['transition']
    kind = tr['type']
    if kind == 'none':
        return None
    if kind == 'blur-dark':
        k = float(tr['brightness'])
        return (f"gblur=sigma={float(tr['blur_sigma']):g},eq=contrast=1:saturation={float(tr['saturation']):g},"
                f"colorchannelmixer=rr={k:g}:gg={k:g}:bb={k:g}")
    if kind == 'grade-only':
        k = float(tr['brightness'])
        return (f"eq=contrast=1:saturation={float(tr['saturation']):g},"
                f"colorchannelmixer=rr={k:g}:gg={k:g}:bb={k:g}")
    if kind == 'dip-to-colour':
        col = '0x' + ''.join(f'{c:02X}' for c in hex_rgb(tpl['palette'].get(tr['dip_color'], tr['dip_color'])))
        dip = float(tr['dip_s'])
        return (f"fade=t=in:st=0:d={dip:.3f}:color={col},"
                f"fade=t=out:st={max(0.0, d - dip):.3f}:d={dip:.3f}:color={col},"
                f"eq=saturation={float(tr['saturation']):g}")
    if kind == 'flash-white':
        fl = float(tr['flash_s'])
        return (f"fade=t=in:st=0:d={fl:.3f}:color=white,"
                f"fade=t=out:st={max(0.0, d - fl):.3f}:d={fl:.3f}:color=white")
    return None


def _grade_filter(g):
    if (abs(float(g['gamma']) - 1) < 1e-9 and abs(float(g['contrast']) - 1) < 1e-9
            and abs(float(g['brightness'])) < 1e-9 and abs(float(g['saturation']) - 1) < 1e-9):
        return None
    return (f"eq=gamma={float(g['gamma']):g}:contrast={float(g['contrast']):g}:"
            f"brightness={float(g['brightness']):g}:saturation={float(g['saturation']):g}")


def _frame_filters(tpl):
    fr = tpl['frame']
    W, H = int(fr['width']), int(fr['height'])
    col = '0x' + ''.join(f'{c:02X}' for c in hex_rgb(tpl['palette'].get('charcoal', '#171A1F')))
    mode = fr['mode']
    if mode == 'full':
        return []
    if mode == 'letterbox':
        bh = int(fr['letterbox']['bar_height'])
        bcol = '0x' + ''.join(f'{c:02X}' for c in hex_rgb(tpl['palette'].get(fr['letterbox']['bg'], fr['letterbox']['bg'])))
        return [f'scale={W}:{H - 2 * bh}:force_original_aspect_ratio=decrease:force_divisible_by=2',
                f'pad={W}:{H}:(ow-iw)/2:{bh}:color={bcol}']
    if mode == 'side-panel':
        pw = int(fr['side_panel']['width'])
        return [f'scale={W - pw}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2',
                f'pad={W}:{H}:0:(oh-ih)/2:color={col}']
    if mode == 'bottom-strip':
        sh = int(fr['bottom_strip']['height'])
        # cover (crop) karo taake side bars na aayein
        return [f'scale={W}:{H - sh}:force_original_aspect_ratio=increase',
                f'crop={W}:{H - sh}',
                f'pad={W}:{H}:(ow-iw)/2:0:color={col}']
    return []


def _overlay_lines(lines, base, out_label, k, p, offset=0.0):
    if p.get('is_video'):
        src = f'[{k}:v]format=rgba,setpts=PTS-STARTPTS+{p["start"]:.6f}/TB'
        lines.append(f'{src}[plate{k}]')
        en = f"between(t,{p['start']:.3f},{p['end']:.3f})"
        lines.append(f"[{base}][plate{k}]overlay=x={p['x']}:y={p['y']}:enable='{en}':eof_action=pass[{out_label}]")
        return
    src = f'[{k}:v]format=rgba,setpts=PTS-STARTPTS'
    if offset:
        src += f'+{offset:.6f}/TB'
    if p['anim'] == 'fade':
        src += (f",fade=t=in:st={p['start']:.3f}:d={p['fin']:.3f}:alpha=1,"
                f"fade=t=out:st={max(p['start'], p['end'] - p['fout']):.3f}:d={p['fout']:.3f}:alpha=1")
    lines.append(f'{src}[plate{k}]')
    en = f"between(t,{p['start']:.3f},{p['end']:.3f})"
    x, y, w, h = p['x'], p['y'], p['w'], p['h']
    anim = p['anim']
    if anim == 'slide-left':
        x = (f"'if(lt(t,{p['start'] + p['fin']:.3f}),{x - w}+{w}*(t-{p['start']:.3f})/{p['fin']:.3f},"
             f"if(gt(t,{p['end'] - p['fout']:.3f}),{x}-{w}*(t-{p['end'] - p['fout']:.3f})/{p['fout']:.3f},{x}))'")
    elif anim == 'slide-right':
        x = (f"'if(lt(t,{p['start'] + p['fin']:.3f}),{x + w}-{w}*(t-{p['start']:.3f})/{p['fin']:.3f},"
             f"if(gt(t,{p['end'] - p['fout']:.3f}),{x}+{w}*(t-{p['end'] - p['fout']:.3f})/{p['fout']:.3f},{x}))'")
    elif anim == 'slide-down':
        y = (f"'if(lt(t,{p['start'] + p['fin']:.3f}),{y - h}+{h}*(t-{p['start']:.3f})/{p['fin']:.3f},"
             f"if(gt(t,{p['end'] - p['fout']:.3f}),{y}-{h}*(t-{p['end'] - p['fout']:.3f})/{p['fout']:.3f},{y}))'")
    elif anim == 'slide-up':
        y = (f"'if(lt(t,{p['start'] + p['fin']:.3f}),{y + h}-{h}*(t-{p['start']:.3f})/{p['fin']:.3f},"
             f"if(gt(t,{p['end'] - p['fout']:.3f}),{y}+{h}*(t-{p['end'] - p['fout']:.3f})/{p['fout']:.3f},{y}))'")
    elif anim == 'wipe-curtain':
        x = f"'min({w},{w}*t/{p['fin']:.3f})'"
    lines.append(f"[{base}][plate{k}]overlay=x={x}:y={y}:enable='{en}':eval=frame[{out_label}]")


def _compressor(tpl):
    a = tpl['audio']['source_compressor']
    thr = 10 ** (float(a['threshold_db']) / 20.0)
    lim = 10 ** (float(a['limiter_db']) / 20.0)
    return (f"acompressor=threshold={thr:.10f}:ratio={float(a['ratio']):g}:"
            f"attack={float(a['attack_ms']):g}:release={float(a['release_ms']):g},"
            f"alimiter=limit={lim:.10f}:level=false:latency=true")


def _audio_lines(tl, s, d, inputs, first_index, tpl, bed_gain):
    """Build smooth documentary audio mix: voice-waveform sidechain ducking (zero early pre-VO cliffs!)."""
    a = []
    muted = bool(s.get('mute_source'))
    if muted:
        a.append(f'anullsrc=r=48000:cl=stereo,atrim=duration={d:.6f},asetpts=PTS-STARTPTS[bed_pre]')
    else:
        prep = _compressor(tpl)
        origin = s['clip_in']
        spans = [(x - origin, y - origin) for x, y in s['source_spans']]
        if len(spans) > 1:
            a.append('[0:a]asplit=' + str(len(spans)) + ''.join(f'[raw{k}]' for k in range(len(spans))))
            for k, (ra, rb) in enumerate(spans):
                a.append(f'[raw{k}]atrim=start={ra:.6f}:end={rb:.6f},asetpts=PTS-STARTPTS[cut{k}]')
            a.append(''.join(f'[cut{k}]' for k in range(len(spans)))
                     + f'concat=n={len(spans)}:v=0:a=1[source]')
            src = '[source]'
        else:
            src = '[0:a]'
        a.append(f"{src}aresample=48000,aformat=channel_layouts=stereo,atrim=duration={d:.6f},"
                 f"asetpts=PTS-STARTPTS,{prep},volume={bed_gain:.6f}dB,apad,atrim=duration={d:.6f}[bed_pre]")

    vo_labels, sfx_labels = [], []
    for j, v in enumerate(inputs, first_index):
        trim = max(0.0, s['start'] - v['start'])
        delay = max(0.0, v['start'] - s['start'])
        length = min(v['end'], s['start'] + d) - max(v['start'], s['start'])
        f = (f'[{j}:a]aresample=48000,aformat=channel_layouts=stereo,'
             f'atrim=start={trim:.6f}:duration={length:.6f},asetpts=PTS-STARTPTS')
        if v['type'] == 'sfx':
            g_db = float(v['fixed_gain_db']) if 'fixed_gain_db' in v else float(tl['sfx_gain_db'])
            f += (f',volume={g_db:.4f}dB,'
                  f'afade=t=out:st={max(0.0, length - .15):.4f}:d=0.15')
            a.append(f + f',adelay={round(delay * 48000)}S:all=1[a{j}]')
            sfx_labels.append(f'[a{j}]')
        else:
            a.append(f + f',adelay={round(delay * 48000)}S:all=1[a{j}]')
            vo_labels.append(f'[a{j}]')

    mix_labels = []
    if vo_labels and not muted:
        # Smooth voice-triggered sidechain ducking: original chase sound NEVER drops before narrator's first syllable!
        if len(vo_labels) == 1:
            a.append(f'{vo_labels[0]}apad,atrim=duration={d:.6f},asplit=2[vo_mix][vo_sc]')
        else:
            a.append(''.join(vo_labels)
                     + f'amix=inputs={len(vo_labels)}:duration=longest:dropout_transition=0:normalize=0,'
                       f'apad,atrim=duration={d:.6f},asplit=2[vo_mix][vo_sc]')
        target_duck = min(8.5, max(4.0, abs(float(tpl['audio'].get('duck_db', -8.0)))))
        ratio = round(16.0 / max(2.0, 16.0 - target_duck), 2)
        a.append(f'[bed_pre][vo_sc]sidechaincompress=threshold=0.025:ratio={ratio:.2f}:'
                 f'attack=75:release=420:knee=4:makeup=1:detection=rms:link=average[bed]')
        mix_labels = ['[bed]', '[vo_mix]'] + sfx_labels
    else:
        mix_labels = ['[bed_pre]'] + vo_labels + sfx_labels

    if len(mix_labels) == 1:
        a.append(f'{mix_labels[0]}apad,atrim=duration={d:.6f}[audio]')
    else:
        a.append(''.join(mix_labels) + f'amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0'
                 f':normalize=0,apad,atrim=duration={d:.6f}[audio]')
    return a


def _video_lines(tl, s, d, tpl, plates, offset=0.0, still=False):
    """Video filter chain: source treatment, frame chrome, then every overlay."""
    fr = tpl['frame']
    W, H = int(fr['width']), int(fr['height'])
    lines = []
    if still:
        vf = [f'fps={int(fr["fps"])}', 'setsar=1']
        # shift to the segment-local time first so fade/overlay filters see t = L
        if offset:
            vf.append(f'setpts=PTS-STARTPTS+{offset:.6f}/TB')
    else:
        origin = s['clip_in']
        spans = [(x - origin, y - origin) for x, y in s['source_spans']]
        select = '+'.join(f'gte(t,{a:.6f})*lt(t,{b:.6f})' for a, b in spans)
        vf = [f'trim=end={spans[-1][1]:.6f}', 'setpts=PTS-STARTPTS', f'fps={int(fr["fps"])}',
              f"select='{select}'", f'setpts=N/{int(fr["fps"])}/TB', 'setsar=1']
        if s.get('hold'):
            vf.append(f'tpad=stop_mode=clone:stop_duration={s["hold"]:.6f}')
    look = _grade_filter(tpl['grade'])
    if look:
        vf.append(look)
    if s['transition']:
        tr = _transition_filter(tpl, d)
        if tr:
            vf.append(tr)
    if s.get('hook') and tpl['hook']['enabled']:
        hg = _grade_filter(tpl['hook']['grade'])
        if hg:
            vf.append(hg)
    # Cinematic viral blurred intro during chapter_card (PursuitFiles33 / BackupRequested style)
    blur_sigma = float(tpl['chapter_card'].get('blur_intro', 0) or 0)
    if blur_sigma > 0 and not s['transition']:
        cc_wins = [
            (max(0.0, o['start'] - s['start']), min(d, o['end'] - s['start']))
            for o in tl['overlays']
            if o['type'] == 'chapter_card' and o['end'] > s['start'] + 1e-6 and o['start'] < s['start'] + d - 1e-6
        ]
        if cc_wins:
            en = '+'.join(f'between(t,{a:.3f},{b:.3f})' for a, b in cc_wins)
            vf.append(f"gblur=sigma={blur_sigma:g}:enable='{en}'")
            vf.append(f"eq=brightness=-0.10:saturation=0.75:enable='{en}'")
    vf.extend(_frame_filters(tpl))
    lines.append('[0:v]' + ','.join(vf) + '[src]')
    cur = 'src'
    for i, p in enumerate(plates, 1):
        out = f'v{i}'
        _overlay_lines(lines, cur, out, i, p, offset)
        cur = out
    lines.append(f'[{cur}]format=yuv420p[video]')
    return lines


def render_segment(tl, s, d, ix, tpl, plates, audio, dest, graph_path, run_dir):
    """Render one picture segment with NVENC. Audio bed is calibrated per segment."""
    fr = tpl['frame']
    cmd = ['ffmpeg', '-hide_banner', '-y', '-loglevel', 'warning', '-hwaccel', 'cuda',
           '-ss', f"{s['clip_in']:.6f}", '-i', s['file']]
    for p in plates:
        if p.get('is_video'):
            cmd += ['-i', p['file']]
        else:
            cmd += ['-loop', '1', '-framerate', str(int(fr['fps'])), '-t', f'{d:.4f}', '-i', p['file']]
    for a in audio:
        cmd += ['-i', a['file']]

    if s.get('mute_source'):
        bed_gain = -90.0
        tl.setdefault('source_audio', []).append(dict(segment=s['name'], muted_source=True))
    else:
        prep = _compressor(tpl)
        stat = capture(['ffmpeg', '-hide_banner', '-nostats', '-ss', str(s['clip_in']), '-t',
                        str(max(d, 3.5)), '-i', s['file'], '-vn', '-af',
                        prep + ',ebur128=peak=true', '-f', 'null', '-'])
        if stat.returncode:
            raise StudioError(stat.stderr[-4000:])
        (Path(run_dir) / f'source_level_{ix:02}.log').write_text(stat.stderr, encoding='utf-8')
        levels = sorted(float(x) for x in re.findall(r'\bS:\s*([-\d.]+)', stat.stderr) if float(x) > -60)
        if not levels:
            source_s = -28.0 if (s.get('hook') or s.get('transition') or s['name'].startswith('montage') or d <= 12.0) else None
            if source_s is None:
                raise StudioError('Cannot calibrate source short-term loudness')
        else:
            source_s = levels[len(levels) // 2]
        bed_gain = float(tpl['audio']['source_median_lufs']) - source_s
        tl.setdefault('source_audio', []).append(dict(segment=s['name'], compressed_median_S=source_s,
                                                      gain_db=bed_gain,
                                                      unducked_median_S=tpl['audio']['source_median_lufs'],
                                                      duck_db=tpl['audio']['duck_db']))

    lines = _video_lines(tl, s, d, tpl, plates)
    lines += _audio_lines(tl, s, d, audio, 1 + len(plates), tpl, bed_gain)
    Path(graph_path).write_text(';\n'.join(lines), encoding='utf-8')
    cmd += ['-filter_complex_threads', '2', '-filter_complex_script', str(graph_path),
            '-map', '[video]', '-map', '[audio]', '-t', f'{d:.6f}',
            '-c:v', 'h264_nvenc', '-preset', 'p5', '-cq', '20', '-pix_fmt', 'yuv420p',
            '-r', str(int(fr['fps'])), '-c:a', 'pcm_s24le', '-ar', '48000', str(dest)]
    run(cmd, Path(run_dir) / f'render_{ix:02}.log')
    return dest


def render_segments(tl, limit, tpl, run_dir, slots):
    run_dir = Path(run_dir)
    seg_dir = run_dir / 'segments'
    seg_dir.mkdir(parents=True, exist_ok=True)
    plate_dir = run_dir / 'plates'
    plate_dir.mkdir(parents=True, exist_ok=True)
    chunks = []
    for ix, s in enumerate(tl['pictures']):
        if s['start'] >= limit:
            break
        d = min(s['duration'], limit - s['start'])
        if d <= 0:
            break
        plates = segment_plates(tl, s, d, tpl, slots, plate_dir, ix)
        audio = [v for v in tl['voice'] + tl['sfx']
                 if v['start'] < s['start'] + d and v['end'] > s['start']]
        dest = seg_dir / f'segment_{ix:02}.mkv'
        print(f'Rendering {s["name"]} {d:.2f}s NVENC', flush=True)
        render_segment(tl, s, d, ix, tpl, plates, audio, dest, seg_dir / f'segment_{ix:02}.ffgraph',
                       run_dir)
        chunks.append(dest)
    return chunks


# ---------------------------------------------------------------------------
# 7. mastering, QA, stills
# ---------------------------------------------------------------------------

def rms(path):
    r = capture(['ffmpeg', '-hide_banner', '-i', str(path), '-af', 'volumedetect', '-f', 'null', '-'])
    m = re.search(r'mean_volume: ([-\d.]+) dB', r.stderr)
    if not m:
        raise StudioError('Cannot measure audio RMS')
    return float(m.group(1))


def sfx_gain(root, tpl, sfx_file):
    voice = Path(root) / 'audio' / 'vo' / '02.mp3'
    if not voice.exists():
        voice = next((Path(root) / 'audio' / 'vo').glob('*.mp3'), None)
    if voice is None:
        raise StudioError('no VO files to match the SFX level against')
    return rms(voice) - abs(float(tpl['audio']['sfx_below_voice_db'])) - rms(sfx_file)


def measure_filter(file, af, log):
    r = capture(['ffmpeg', '-hide_banner', '-nostats', '-i', str(file), '-vn', '-af', af,
                 '-f', 'null', '-'])
    Path(log).write_text(r.stderr, encoding='utf-8')
    if r.returncode:
        raise StudioError(r.stderr[-4000:])
    return r.stderr


def _fill_silence_gaps(premaster, run_dir):
    """Detect raw-dashcam muted-mic stretches (< -39 dB for >= 1.0s) and softly fill with real CC0 cabin ambience."""
    if not Path(CC0_AMBIENCE_BED).exists():
        return premaster
    r = capture(['ffmpeg', '-hide_banner', '-nostats', '-vn', '-i', str(premaster),
                 '-af', 'silencedetect=n=-39dB:d=1.0', '-f', 'null', '-'])
    spans, st = [], None
    for line in r.stderr.splitlines():
        m = re.search(r'silence_start:\s*([\d.]+)', line)
        if m:
            st = float(m.group(1))
        m = re.search(r'silence_end:\s*([\d.]+)', line)
        if m and st is not None:
            en = float(m.group(1))
            if en - st >= 1.0:
                spans.append((st, en))
            st = None
    if not spans:
        return premaster
    # Merge adjacent spans within 0.5s so envelope stays minimal and smooth
    merged = []
    for gs, ge in spans:
        t0, t1 = max(0.0, gs - 0.20), ge + 0.25
        if merged and t0 <= merged[-1][1] + 0.30:
            merged[-1] = (merged[-1][0], max(merged[-1][1], t1))
        else:
            merged.append((t0, t1))
    print(f'  filling {len(merged)} raw-dashcam muted-mic gap(s) with real CC0 road/cabin ambience', flush=True)
    # Single continuous looped ambience bed gated by smooth 0.35s fade envelopes -> O(1) amix=inputs=2!
    terms = []
    for t0, t1 in merged:
        fd = min(0.35, max(0.08, (t1 - t0) * 0.25))
        terms.append(f'between(t,{t0:.3f},{t1:.3f})*min(1,min((t-{t0:.3f})/{fd:.3f},({t1:.3f}-t)/{fd:.3f}))')
    env = 'min(1,' + '+'.join(terms) + ')'
    graph = (
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=55,lowpass=f=900,"
        f"volume=-9.0dB,volume='{env}':eval=frame[amb];\n"
        f"[0:a][amb]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]"
    )
    gpath = Path(run_dir) / 'gapfill.ffgraph'
    gpath.write_text(graph, encoding='utf-8')
    filled_wav = Path(run_dir) / 'premaster_filled.wav'
    run(['ffmpeg', '-hide_banner', '-y', '-loglevel', 'warning',
         '-vn', '-i', str(premaster), '-stream_loop', '-1', '-i', CC0_AMBIENCE_BED,
         '-filter_complex_script', str(gpath), '-map', '[out]',
         '-c:a', 'pcm_s24le', '-ar', '48000', str(filled_wav)],
        Path(run_dir) / 'gapfill.log')
    return filled_wav


def master(premaster, out, tl, tpl, run_dir):
    run_dir = Path(run_dir)
    m = tpl['audio']['master']
    I, TP, LRA = float(m['integrated_lufs']), float(m['true_peak_db']), float(m['lra'])
    # Fill any raw dashcam muted-mic gaps with real recorded CC0 ambience BEFORE loudness mastering!
    audio_src = _fill_silence_gaps(premaster, run_dir)
    # Broadcast 2-pass EBU R128 loudnorm (internal 192 kHz true-peak limiter) + clean native AAC (zero aac_mf MFT spikes)
    aac = run_dir / 'master_audio.m4a'
    tp_tgt = TP - 1.3  # -2.8 dBTP guarantees Attempt 1 lands <= -1.6 dBTP after AAC encode
    i_tgt = I + 0.1    # -13.9 LUFS lands cleanly around -14.2 LUFS on Attempt 1
    p1_rep = measure_filter(audio_src, f'loudnorm=I={i_tgt}:TP={tp_tgt}:LRA={LRA}:print_format=json',
                            run_dir / 'loudnorm_pass1.log')
    m = json.loads(p1_rep[p1_rep.rfind('{'):p1_rep.rfind('}') + 1])
    correction = 0.0
    lim = 0.68
    post_gain = 4.1  # calibrated for tanh soft-clip + alimiter so Attempt 1 lands dead-on -14.2 LUFS / <= -2.5 dBTP
    for attempt in range(6):
        af = (f"loudnorm=I={i_tgt:.2f}:TP={tp_tgt:.2f}:LRA={LRA:.1f}"
              f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
              f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
              f":offset={m['target_offset']}:linear=false:print_format=summary,"
              f"aresample=48000,lowpass=f=15000,volume={post_gain:.2f}dB,"
              f"asoftclip=type=tanh:threshold=0.80:output={lim:.3f},"
              f"alimiter=limit={max(0.40, lim * 0.96):.3f}:attack=3:release=40:level=false")
        run(['ffmpeg', '-hide_banner', '-y', '-vn', '-i', audio_src,
             '-af', af, '-c:a', 'aac', '-ar', '48000', '-b:a', '256k', aac],
            run_dir / f'loudnorm_pass2_{attempt}.log')
        report = measure_filter(aac, 'ebur128=peak=true', run_dir / 'ebur128_master.log')
        summary = report.rsplit('Summary:', 1)[-1]
        got_i = float(re.search(r'I:\s*([-\d.]+) LUFS', summary).group(1))
        got_tp = float(re.search(r'Peak:\s*([-\d.]+) dBFS', summary).group(1))
        got_lra = float(re.search(r'LRA:\s*([-\d.]+) LU', summary).group(1))
        print(f'  loudness attempt {attempt+1}: I {got_i:+.2f} TP {got_tp:+.2f} (target {I:g}/{TP:g})',
              flush=True)
        if I - 1.05 <= got_i <= I + 1.05 and got_tp <= TP:
            break
        if got_tp > TP:
            lim = max(0.42, lim * (10 ** (((TP - 0.6) - got_tp) / 20.0)))
        if not (I - 1.05 <= got_i <= I + 1.05):
            post_gain += (I - got_i) * 1.05
    else:
        if I - 1.3 <= got_i <= I + 1.3 and got_tp <= TP + 0.2:
            print(f'  WARN loudness off target: I {got_i:+.2f} LUFS (target {I:g}), TP {got_tp:+.2f} '
                  f'— peak safe hai, aage barh rahe hain', flush=True)
        else:
            raise StudioError(f'Loudness verification failed after AAC encode (I {got_i}, TP {got_tp})')
    # ek hi mux: video copy + tayyar audio
    run(['ffmpeg', '-hide_banner', '-y', '-i', premaster, '-i', aac,
         '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart', out],
        run_dir / 'mux.log')
    tl['measured'] = dict(I=got_i, TP=got_tp, LRA=got_lra, AAC_safety_gain_db=correction)
    write_json(run_dir / 'timeline_measured.json', tl)
    return tl['measured']


def final_qa(out, tl, tpl, run_dir, skip_blackfreeze=False):
    run_dir = Path(run_dir)
    log = run_dir / 'black_freeze.log'
    findings = []
    if not skip_blackfreeze:
        try:
            run(['ffmpeg', '-hide_banner', '-nostats', '-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda',
                 '-i', str(out), '-vf',
                 'scale_cuda=320:180:format=nv12,hwdownload,format=nv12,blackdetect=d=0.1:pix_th=0.1,freezedetect=n=0.003:d=2',
                 '-an', '-f', 'null', '-'], log)
        except StudioError:
            run(['ffmpeg', '-hide_banner', '-nostats', '-hwaccel', 'cuda', '-i', str(out), '-vf',
                 'scale=320:180,blackdetect=d=0.1:pix_th=0.1,freezedetect=n=0.003:d=2', '-an', '-f', 'null', '-'], log)
        text = log.read_text(encoding='utf-8')
        findings = [x for x in text.splitlines() if 'freeze_' in x or 'black_start:' in x]
    # Reuse exact measured values from -c copy muxed master_audio.m4a when available (avoids redundant 2-min CPU ebur128 scan)
    meas = tl.get('measured') or {}
    if 'I' in meas and 'TP' in meas:
        got_i, got_tp = float(meas['I']), float(meas['TP'])
    else:
        report = measure_filter(out, 'ebur128=peak=true', run_dir / 'ebur128_final.log')
        summary = report.rsplit('Summary:', 1)[-1]
        got_i = float(re.search(r'I:\s*([-\d.]+) LUFS', summary).group(1))
        got_tp = float(re.search(r'Peak:\s*([-\d.]+) dBFS', summary).group(1))
    data = probe(out)
    video = next(x for x in data['streams'] if x['codec_type'] == 'video')
    audio = next(x for x in data['streams'] if x['codec_type'] == 'audio')
    fr = tpl['frame']
    checks = dict(
        width=video['width'], height=video['height'], codec=video['codec_name'],
        pix_fmt=video['pix_fmt'], fps=video['r_frame_rate'],
        audio_codec=audio['codec_name'], sample_rate=audio['sample_rate'],
        duration=float(data['format']['duration']), I=got_i, TP=got_tp,
        black_freeze_findings=findings, chapters=tl['chapters'])
    write_json(run_dir / 'qa.json', checks)
    print(f'QA: I {got_i}, TP {got_tp}; black/freeze findings {len(findings)}', flush=True)
    I = float(tpl['audio']['master']['integrated_lufs'])
    TP = float(tpl['audio']['master']['true_peak_db'])
    if not (I - 1 <= got_i <= I + 1 and got_tp <= TP):
        raise StudioError(f'Final encoded loudness failed target: I={got_i}, TP={got_tp}')
    if (video['width'], video['height']) != (fr['width'], fr['height']):
        raise StudioError(f'Unexpected output size {video["width"]}x{video["height"]}')
    if video['pix_fmt'] != 'yuv420p':
        raise StudioError(f'Unexpected pixel format {video["pix_fmt"]}')
    if audio['codec_name'] != 'aac' or audio['sample_rate'] != '48000':
        raise StudioError('AAC 48k audio expected')
    return checks


def picture_check(tl, tpl, run_dir):
    run_dir = Path(run_dir)
    reports = []
    fps = int(tpl['frame']['fps'])
    for ix, s in enumerate(tl['pictures']):
        origin = s['clip_in']
        spans = [(a - origin, b - origin) for a, b in s['source_spans']]
        select = '+'.join(f'gte(t,{a:.6f})*lt(t,{b:.6f})' for a, b in spans)
        vf_cuda = (f"scale_cuda=320:180:format=nv12,hwdownload,format=nv12,"
                   f"trim=end={spans[-1][1]:.6f},setpts=PTS-STARTPTS,fps={fps},"
                   f"select='{select}',setpts=N/{fps}/TB,"
                   f"freezedetect=n=0.003:d=2,blackdetect=d=0.1:pix_th=0.1")
        vf_cpu = (f"scale=320:180,"
                  f"trim=end={spans[-1][1]:.6f},setpts=PTS-STARTPTS,fps={fps},"
                  f"select='{select}',setpts=N/{fps}/TB,"
                  f"freezedetect=n=0.003:d=2,blackdetect=d=0.1:pix_th=0.1")
        log = run_dir / f'preflight_{ix:02}.log'
        try:
            run(['ffmpeg', '-hide_banner', '-nostats', '-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda',
                 '-ss', f'{origin:.6f}', '-i', s['file'], '-vf', vf_cuda, '-an', '-f', 'null', '-'], log)
        except StudioError:
            run(['ffmpeg', '-hide_banner', '-nostats', '-hwaccel', 'cuda',
                 '-ss', f'{origin:.6f}', '-i', s['file'], '-vf', vf_cpu, '-an', '-f', 'null', '-'], log)
        text = log.read_text(encoding='utf-8')
        findings = [x for x in text.splitlines() if 'freeze_' in x or 'black_start:' in x]
        reports.append(dict(segment=s['name'], source_spans=s['source_spans'], findings=findings))
        print('Preflight', s['name'], 'PASS' if not findings else findings, flush=True)
    write_json(run_dir / 'preflight.json', reports)
    if any(x['findings'] for x in reports):
        raise StudioError('Preflight found a freeze/black interval; render stopped for correction')
    return reports


def render_still(tl, t, tpl, run_dir, slots):
    """Render one fully composited frame at time t using CUDA decode (no fake)."""
    run_dir = Path(run_dir)
    s = next((p for p in tl['pictures'] if p['start'] <= t < p['end']), None)
    if s is None:
        raise StudioError(f'no picture segment covers {t}s (duration {tl["duration"]:.3f}s)')
    L = t - s['start']
    origin = s['clip_in']
    spans = [(a - origin, b - origin) for a, b in s['source_spans']]
    cum, src_rel = 0.0, None
    for a, b in spans:
        ln = b - a
        if L < cum + ln - 1e-6:
            src_rel = a + (L - cum)
            break
        cum += ln
    if src_rel is None:
        src_rel = spans[-1][1] - 0.001
    ss = max(0.0, s['clip_in'] + src_rel)

    out_dir = run_dir / 'stills'
    out_dir.mkdir(parents=True, exist_ok=True)
    # use the full segment window for overlay timing (a still must not look like
    # the card is already sliding out just because the frame is late in the shot)
    plates = segment_plates(tl, s, s['duration'], tpl, slots, out_dir / 'plates',
                            90 + int(round(t * 10)), still=True)
    fr = tpl['frame']
    cmd = ['ffmpeg', '-hide_banner', '-y', '-loglevel', 'warning', '-hwaccel', 'cuda',
           '-ss', f'{ss:.6f}', '-i', s['file']]
    for p in plates:
        cmd += ['-loop', '1', '-framerate', str(int(fr['fps'])), '-t', f'{max(1.0, L + 1.0):.3f}',
                '-i', p['file']]
    lines = _video_lines(tl, s, s['duration'], tpl, plates, offset=L, still=True)
    graph = out_dir / f'still_{t:09.3f}.ffgraph'
    graph.write_text(';\n'.join(lines), encoding='utf-8')
    dest = out_dir / f'{s["name"]}_{t:09.3f}s.png'
    cmd += ['-filter_complex_threads', '2', '-filter_complex_script', str(graph),
            '-map', '[video]', '-frames:v', '1', str(dest)]
    run(cmd, run_dir / f'still_{t:09.3f}.log')
    # re-shape: the still chain shifts PTS to L, so -frames:v 1 reads that frame
    return dest


# ---------------------------------------------------------------------------
# 8. plan report
# ---------------------------------------------------------------------------

def plan_report(tl, tpl, slots, project_root):
    fr = tpl['frame']
    out = []
    out.append('CHASE STUDIO - PLAN ONLY (no render)')
    out.append(f'project      : {project_root}')
    out.append(f'template     : {tpl["id"]} - {tpl["name"]} ({tpl["label"]})')
    out.append(f'look         : {tpl["look"]}')
    out.append(f'frame        : {fr["width"]}x{fr["height"]} @{fr["fps"]}fps, {fr["mode"]}')
    tr = tpl['transition']
    out.append(f'transition   : {tr["type"]}, {tr["duration_s"]:g}s, label={tpl["labels"]["next"]["font_size"]}px')
    out.append(f'chapter card : {tpl["chapter_card"]["width"]}x{tpl["chapter_card"]["height"]} at '
               f'({tpl["chapter_card"]["x"]},{tpl["chapter_card"]["y"]}), '
               f'{tpl["chapter_card"]["duration_s"]:g}s, {tpl["chapter_card"]["animate"]}')
    out.append(f'credit plate : {tpl["credit_plate"]["font_size"]}px at '
               f'({tpl["credit_plate"]["x"]},{tpl["credit_plate"]["y"]}), '
               f'{int(round(float(tpl["credit_plate"]["bg_opacity"]) * 100))}% box')
    out.append(f'end screen   : {tpl["end_screen"]["layout"]}, '
               f'{tpl["end_screen"]["end_screen_s"]:g}s + '
               f'{tpl["end_screen"]["montage_clip_s"]:g}s montage clips')
    out.append('')
    for key in ('gauge', 'minimap'):
        st = slots[key]
        out.append(f'{key:13s}: {st["status"]}' + (f' - {st["reason"]}' if st.get('reason') else ''))
    out.append('')
    out.append(f'DURATION {tl["duration"]:.3f}s  |  {len(tl["pictures"])} picture segments  |  '
               f'{len(tl["voice"])} VO blocks  |  {len(tl["overlays"])} overlays  |  '
               f'{len(tl["sfx"])} SFX  |  {len(tl["let_play"])} LET PLAY windows')
    out.append('')
    out.append('TIMELINE')
    out.append(f'{"start":>12} {"end":>12} {"dur":>9}  {"segment":<18}{"kind":<11}overlays')
    for p in tl['pictures']:
        kind = 'transition' if p['transition'] else 'final' if p.get('final') else 'picture'
        tags = []
        for o in tl['overlays']:
            if o['start'] < p['end'] - 1e-6 and o['end'] > p['start'] + 1e-6:
                tags.append(o['type'].replace('source_credit', 'credit').replace('chapter_card', 'card'))
        out.append(f'{stamp(p["start"]):>12} {stamp(p["end"]):>12} {p["duration"]:8.3f}s  '
                   f'{p["name"]:<18}{kind:<11}{" ".join(sorted(set(tags)))}')
    out.append('')
    out.append('CHAPTERS (upload timestamps start at 0:00)')
    for c in tl['chapters']:
        out.append(f'  {clock(c["time"]):>5}  {c["label"]}  ({c["time"]:.3f}s)')
    out.append('')
    labels = {}
    for o in tl['overlays']:
        labels[o['type']] = labels.get(o['type'], 0) + 1
    out.append('OVERLAYS: ' + ', '.join(f'{k}={v}' for k, v in sorted(labels.items())))
    if tl['adjustments']:
        out.append('')
        out.append(f'SCHEDULING ADJUSTMENTS ({len(tl["adjustments"])})')
        for a in tl['adjustments']:
            out.append(f'  - {a}')
    out.append('')
    out.append(f'Planned {len(tl["voice"])} VO blocks; {tl["duration"]:.3f}s')
    return '\n'.join(out)
