#!/usr/bin/env python3
"""clip_check — clip use karne se PEHLE "khud dekho" kit (watermark rule ka gate).

  python tools/clip_check.py <file.mp4|URL> [--out check/case1]

Kya karta hai:
  1. 4 stills (5% / 35% / 65% / 95%) + 2x2 contact sheet — aankh se dekhne ke liye
  2. technical: resolution, fps, duration, audio hai ya nahi, har still ki brightness/sharpness
  3. warnings: chhoti resolution, audio missing, bohot dark (daylight rule), static frame
  4. check.md — checklist: doosre channel ka watermark? publisher banner? bystanders/minors? plates?

Rule (handbook 4.4): doosre channel ka watermark **kabhi** nahi, aur crop/cover/blur bhi nahi.
Yeh tool faisla nahi karta — sheet banata hai, faisla aankh karti hai (`check.md` mein tick).
"""
import argparse, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


def probe(path):
    p = subprocess.run(['ffprobe', '-v', 'error', '-print_format', 'json',
                        '-show_streams', '-show_format', path], capture_output=True, text=True)
    import json as J
    try:
        d = J.loads(p.stdout or '{}')
    except Exception:
        return {}
    v = next((s for s in d.get('streams', []) if s.get('codec_type') == 'video'), {})
    a = next((s for s in d.get('streams', []) if s.get('codec_type') == 'audio'), None)
    return {'w': int(v.get('width') or 0), 'h': int(v.get('height') or 0),
            'fps': v.get('r_frame_rate', ''), 'codec': v.get('codec_name', ''),
            'audio': bool(a), 'dur': float((d.get('format') or {}).get('duration') or 0)}


def stills(path, outdir, n=4):
    from PIL import Image, ImageStat, ImageFilter
    os.makedirs(outdir, exist_ok=True)
    info = probe(path)
    dur = info.get('dur') or 0
    if dur <= 0:
        print('duration nahi mili'); return [], info
    out = []
    for i in range(n):
        t = dur * (0.05 + 0.9 * i / max(n - 1, 1))
        f = os.path.join(outdir, f's{i}_{C.hms(t).replace(":", "-")}.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', path,
                        '-frames:v', '1', '-vf', 'scale=960:-2', f], capture_output=True)
        if not os.path.exists(f):
            continue
        im = Image.open(f).convert('L')
        bright = ImageStat.Stat(im).mean[0]
        sharp = ImageStat.Stat(im.filter(ImageFilter.FIND_EDGES)).stddev[0]
        out.append({'file': f, 't': round(t, 1), 'bright': round(bright, 1), 'sharp': round(sharp, 1)})
    return out, info


def sheet(rows, outdir):
    from PIL import Image, ImageDraw, ImageFont
    if not rows:
        return None
    w, h = 960, 540
    sh = Image.new('RGB', (w * 2, h * 2), (17, 20, 24))
    d = ImageDraw.Draw(sh)
    try:
        fp = C.find_font(bold=True)
        f = ImageFont.truetype(fp, 26) if fp else ImageFont.load_default()
    except Exception:
        f = ImageFont.load_default()
    for i, r in enumerate(rows[:4]):
        im = Image.open(r['file']).convert('RGB').resize((w, h))
        x, y = (i % 2) * w, (i // 2) * h
        sh.paste(im, (x, y))
        d.text((x + 10, y + 8), f"{C.hms(r['t'])}  b{r['bright']:.0f} s{r['sharp']:.0f}",
               font=f, fill=(255, 255, 255))
    p = os.path.join(outdir, 'sheet.jpg')
    sh.save(p, quality=88)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    src = a.src
    if src.startswith('http'):
        os.makedirs(os.path.join(C.LIB, 'tmp'), exist_ok=True)
        dst = os.path.join(C.LIB, 'tmp', 'check_src.mp4')
        print('downloading (audio+video, best h264) ...')
        p = subprocess.run(['yt-dlp', '-f', 'bv*[vcodec^=avc1][height<=1080]+ba/b', '--no-warnings',
                            '-o', dst, src], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if p.returncode != 0:
            print('download fail:', (p.stderr or '')[-300:]); return 1
        src = dst
    if not os.path.exists(src):
        print('file nahi mili'); return 1

    outdir = a.out or os.path.join(os.path.dirname(os.path.abspath(src)), 'check')
    rows, info = stills(src, outdir)
    sh = sheet(rows, outdir)

    warn = []
    if info.get('w', 0) < 1280:
        warn.append(f"resolution chhoti ({info.get('w')}x{info.get('h')}) — 1080p se kam")
    if not info.get('audio'):
        warn.append('audio stream nahi — clip bekaar (radio/sirens chahiye)')
    if rows and sum(r['bright'] for r in rows) / len(rows) < 45:
        warn.append('bohot dark footage — daylight rule (thumbnail) ke liye soch kar')
    if rows and max(r['sharp'] for r in rows) < 12:
        warn.append('frames blurry/soft — shayad low bitrate ya out of focus')

    md = [f"# CLIP CHECK — {os.path.basename(src)}", '',
          f"- {info.get('w')}x{info.get('h')} @ {info.get('fps')} · {info.get('codec')} · "
          f"{C.hms(info.get('dur', 0))} · audio: {'haan' if info.get('audio') else 'NAHI'}",
          f"- sheet: {os.path.basename(sh) if sh else '—'}", '']
    if warn:
        md += ['## Warnings', ''] + [f'- ⚠️ {w}' for w in warn] + ['']
    else:
        md += ['## Warnings', '', '- ✅ koi technical warning nahi', '']
    md += ['## Aankh se dekho (tick karo)', '',
           '- [ ] **Doosre channel ka watermark?** (naam/logo/handle kisi bhi kone mein) → mila to **clip phenko**',
           '- [ ] **Publisher banner / lower-third** (news style) → cut karo, crop nahi',
           '- [ ] **Source ka apna watermark/telemetry** dikh raha hai? (yeh rehna chahiye, chhupana nahi)',
           '- [ ] Bystanders / minors / uninvolved number plates → blur list',
           '- [ ] Kya title jo kehta hai woh **dikh** raha hai? (nahi to title badlo)',
           '- [ ] Speed claim? sirf telemetry/report se', '',
           '## Frames', '']
    md += [f"![{C.hms(r['t'])}](<{os.path.relpath(r['file'], outdir).replace(chr(92), '/')}>)" for r in rows]
    p = os.path.join(outdir, 'check.md')
    open(p, 'w', encoding='utf-8').write('\n'.join(md) + '\n')

    print(f"{info.get('w')}x{info.get('h')} · {C.hms(info.get('dur', 0))} · audio {info.get('audio')}")
    for w in warn:
        print('  ⚠️', w)
    print('wrote', p)
    if sh:
        print('sheet:', sh)
    return 0


if __name__ == '__main__':
    sys.exit(main())
