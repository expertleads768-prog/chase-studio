#!/usr/bin/env python3
"""clean_clips — clip files se static (frozen) aur black hisse PERMANENTLY nikaal do.

  python tools/clean_clips.py <project> [--min 1.0] [--apply]

Backup: <clip>.orig.mp4 (ek dafa). Cleaned file wahi naam le leta hai, is liye engine/plan ko
kuch badalna nahi padta — case, transition, montage sab saaf footage use karte hain.
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


def spans(path, min_d=1.0, black=True):
    vf = f'freezedetect=n=0.003:d={min_d}'
    if black:
        vf = 'blackdetect=d=0.05:pix_th=0.08,' + vf
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vf', vf, '-an', '-f', 'null', '-'],
                       capture_output=True, text=True, errors='replace')
    out, start = [], None
    for line in p.stderr.splitlines():
        m = re.search(r'freeze_start:\s*([\d.]+)', line) or re.search(r'black_start:([\d.]+)', line)
        if m:
            start = float(m.group(1))
        m = re.search(r'freeze_end:\s*([\d.]+)', line) or re.search(r'black_end:([\d.]+)', line)
        if m and start is not None:
            out.append((start, float(m.group(1))))
            start = None
    return out


def duration(path):
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True)
    try:
        return float(p.stdout.strip())
    except ValueError:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--min', type=float, default=1.0)
    ap.add_argument('--pad', type=float, default=0.25)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    cdir = os.path.join(a.project, 'clips')
    if not os.path.isdir(cdir):
        print('clips folder nahi'); return 1
    for f in sorted(os.listdir(cdir)):
        if not f.startswith('case') or not f.endswith('.mp4') or f.endswith('.orig.mp4'):
            continue
        path = os.path.join(cdir, f)
        sp = spans(path, a.min)
        if not sp:
            print(f'{f}: saaf'); continue
        dur = duration(path)
        keep, cur = [], 0.0
        for s, e in sp:
            s2, e2 = max(0.0, s - a.pad), min(dur, e + a.pad)
            if s2 > cur:
                keep.append((cur, s2))
            cur = e2
        if cur < dur:
            keep.append((cur, dur))
        total_keep = sum(e - s for s, e in keep)
        print(f'{f}: {len(sp)} static span(s) | baqi {total_keep:.1f}s / {dur:.1f}s')
        if not a.apply:
            continue
        orig = path.replace('.mp4', '.orig.mp4')
        if not os.path.exists(orig):
            os.replace(path, orig)
        parts, filt = [], []
        for i, (s, e) in enumerate(keep):
            parts.append(f'[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}]')
            filt.append(f'[v{i}]')
        fc = ';'.join(parts) + ';' + ''.join(filt) + f'concat=n={len(keep)}:v=1:a=0[v]'
        cmd = ['ffmpeg', '-hide_banner', '-y', '-v', 'error', '-i', orig, '-filter_complex', fc,
               '-map', '[v]', '-map', '0:a?', '-c:v', 'h264_nvenc', '-preset', 'p5', '-cq', '21',
               '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', path]
        subprocess.run(cmd, check=True)
        print(f'   cleaned -> {f}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
