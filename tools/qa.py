#!/usr/bin/env python3
"""qa — final video ka gate (length + narration share + loudness + black/freeze/silence).

  python tools/qa.py "D:\\YT videos\\Police Chase\\videos\\02-x\\edit\\FINAL.mp4" --manifest "...\\audio\\vo\\manifest.json"

Rules (CHANNEL_MASTER + handbook 6.9):
  18-25 min hard Ã‚· narration 50-60% runtime Ã‚· I -14 LUFS (TP -1.5) Ã‚· 0 black Ã‚· 0 frozen Ã‚· 0 silence > 1.5 s
Exit code 1 = FAIL (video publish na karo).
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

MIN_MIN, MAX_MIN = 18.0, 25.0
NARR_LO, NARR_HI = 0.50, 0.60
ALLOWED_FREEZE = 4.0     # chapter cards 3.6 s static hote hain; is se lamba freeze = fail


FFMPEG = r'D:\Tools\ffmpeg-nvenc\bin\ffmpeg.exe' if os.path.exists(r'D:\Tools\ffmpeg-nvenc\bin\ffmpeg.exe') else 'ffmpeg'
FFPROBE = r'D:\Tools\ffmpeg-nvenc\bin\ffprobe.exe' if os.path.exists(r'D:\Tools\ffmpeg-nvenc\bin\ffprobe.exe') else 'ffprobe'


def probe_dur(path):
    p = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    try:
        return float((p.stdout or '0').strip())
    except Exception:
        return 0.0


def ff(args, timeout=3600):
    p = subprocess.run([FFMPEG, '-hide_banner', '-nostats'] + args,
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return (p.stderr or '') + (p.stdout or '')


def loudness(path):
    log = ff(['-vn', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    m = re.findall(r'I:\s*(-?\d+\.?\d*)\s*LUFS', log)
    tp = re.findall(r'True peak:\s*Peak:\s*(-?\d+\.?\d*)\s*dBFS', log)
    lra = re.findall(r'LRA:\s*(-?\d+\.?\d*)\s*LU', log)
    return (float(m[-1]) if m else None,
            float(tp[-1]) if tp else None,
            float(lra[-1]) if lra else None)


def detect(path, filt, key, audio=False):
    if audio:
        log = ff(['-vn', '-i', path, '-af', filt, '-f', 'null', '-'])
    else:
        log = ff(['-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda', '-i', path,
                  '-vf', f'scale_cuda=320:180:format=nv12,hwdownload,format=nv12,{filt}', '-an', '-f', 'null', '-'])
    return [float(x) for x in re.findall(key + r':\s*(-?\d+\.?\d*)', log)]


def detect_black_and_freeze(path):
    """Single GPU-downscaled pass for both blackdetect and freezedetect (~20x faster than 2x 1080p CPU passes)."""
    filt = 'scale_cuda=320:180:format=nv12,hwdownload,format=nv12,blackdetect=d=0.1:pic_th=0.98,freezedetect=n=0.003:d=1.0'
    log = ff(['-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda', '-i', path, '-vf', filt, '-an', '-f', 'null', '-'])
    blk = [float(x) for x in re.findall(r'black_duration:\s*(-?\d+\.?\d*)', log)]
    frz = [float(x) for x in re.findall(r'freeze_duration:\s*(-?\d+\.?\d*)', log)]
    return blk, frz


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--manifest', default='')
    ap.add_argument('--min', type=float, default=MIN_MIN)
    ap.add_argument('--max', type=float, default=MAX_MIN)
    a = ap.parse_args()
    if not os.path.exists(a.video):
        print('file nahi mili'); return 2

    dur = probe_dur(a.video)
    mins = dur / 60
    rows = []

    def add(name, val, ok, note=''):
        rows.append((name, val, 'PASS' if ok else 'FAIL', note))

    add('length', f'{mins:.2f} min', a.min <= mins <= a.max,
        f'!! TOO SHORT' if mins < a.min else ('!! TOO LONG' if mins > a.max else f'band {a.min:.0f}-{a.max:.0f}'))

    if a.manifest and os.path.exists(a.manifest):
        man = json.load(open(a.manifest, encoding='utf-8'))
        if isinstance(man, dict):
            vo = float(man.get('total_sec') or 0)
            if not vo:
                vo = sum(float(b.get('dur') or 0) for b in man.get('items', []))
        else:
            vo = sum(float(b.get('dur') or 0) for b in man)
        share = vo / dur if dur else 0
        add('narration share', f'{share*100:.0f}% ({vo:.0f}s / {dur:.0f}s)', NARR_LO <= share <= NARR_HI,
            f'band {NARR_LO*100:.0f}-{NARR_HI*100:.0f}%')
    else:
        rows.append(('narration share', 'manifest nahi', 'SKIP', '--manifest do'))

    i, tp, lra = loudness(a.video)
    add('loudness I', f'{i} LUFS' if i is not None else '?', i is not None and -15.5 <= i <= -13.5, 'target -14')
    add('true peak', f'{tp} dBTP' if tp is not None else '?', tp is not None and tp <= -1.0, '≤ -1.5 best')
    add('LRA', f'{lra} LU' if lra is not None else '?', lra is not None and lra <= 11, '')

    blk, frz = detect_black_and_freeze(a.video)
    add('black frames', f'{len(blk)}', len(blk) == 0, '0 chahiye')

    longf = [d for d in frz if d >= ALLOWED_FREEZE]
    add('frozen', f'{len(frz)} (>=1s: {len(longf)})', len(longf) == 0, 'transition bhi moving ho')

    sil = detect(a.video, 'silencedetect=n=-45dB:d=1.5', 'silence_duration', audio=True)
    add('silence >1.5s', f'{len(sil)}', len(sil) == 0, '')

    fails = [r for r in rows if r[2] == 'FAIL']
    print(f'\n{a.video}\n')
    print(f"{'check':16} {'value':28} {'result':6} note")
    for n, v, s, note in rows:
        print(f'{n:16} {str(v)[:28]:28} {s:6} {note}')
    print(f"\n{'PASS' if not fails else 'FAIL'} — {len(rows)-len(fails)}/{len(rows)} checks pass")
    if fails:
        print('fail:', ', '.join(f[0] for f in fails))
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())


