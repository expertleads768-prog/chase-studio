#!/usr/bin/env python3
"""fetch — sirf zaroori hissa download/kaato (poori 40 min ki video nahi).

  python tools/fetch.py --url <YouTube URL> --section 1:00 4:47 --out clips/case3.mp4
  python tools/fetch.py --url <URL> --audio-only --out audio/ref.m4a
  python tools/fetch.py --local raw/video.mp4 --section 0:40 5:00 --out clips/case1.mp4

Rules (video 01 ke sabak):
  - h264 maango (AV1 nahi — Quadro T2000 decode nahi karta)
  - `-N 16` (HLS parallel) sab se tez
  - local cut: NVENC re-encode (frame-accurate), `-c copy` sirf keyframe par sahi hota hai
"""
import argparse, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'


def run(cmd):
    print('$', ' '.join(cmd[:6]), '...' if len(cmd) > 6 else '')
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if p.returncode != 0:
        print((p.stderr or '')[-800:])
        raise SystemExit(f'fail: {cmd[0]} exit {p.returncode}')
    return p


def sec(t):
    if isinstance(t, (int, float)):
        return float(t)
    p = [float(x) for x in str(t).split(':')]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1] if len(p) == 2 else p[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='')
    ap.add_argument('--local', default='')
    ap.add_argument('--section', nargs=2, metavar=('START', 'END'))
    ap.add_argument('--audio-only', action='store_true')
    ap.add_argument('--out', required=True)
    ap.add_argument('--cookies', default='', help='guest cookies.txt (bot block ho to)')
    a = ap.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)

    if a.local:
        if not os.path.exists(a.local):
            raise SystemExit('local file nahi mili')
        s = sec(a.section[0]) if a.section else 0
        dur = None
        if a.section:
            dur = sec(a.section[1]) - s
        cmd = ['ffmpeg', '-y', '-hwaccel', 'cuda', '-ss', str(s), '-i', a.local]
        if dur:
            cmd += ['-t', str(dur)]
        if a.audio_only:
            cmd += ['-vn', '-ac', '2', '-ar', '48000', '-b:a', '192k', a.out]
        else:
            cmd += ['-c:v', 'h264_nvenc', '-preset', 'p5', '-cq', '20', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '192k', a.out]
        run(cmd)
        print('wrote', a.out)
        return 0

    if not a.url:
        raise SystemExit('--url ya --local do')

    cmd = ['yt-dlp', '--no-warnings', '--no-playlist',
           '--user-agent', UA, '-N', '16',
           '-o', a.out]
    if a.cookies:
        cmd += ['--cookies', a.cookies]
    if a.section:
        cmd += ['--download-sections', f'*{a.section[0]}-{a.section[1]}',
                '--force-keyframes-at-cuts']
    if a.audio_only:
        cmd += ['-f', 'ba/b', '-x', '--audio-format', 'm4a']
    else:
        # h264 pehle (avc1); jo mile usme se best
        cmd += ['-f', 'bv*[vcodec^=avc1][height<=1080]+ba/b[height<=1080]/bv*+ba/b',
                '--merge-output-format', 'mp4']
    cmd.append(a.url)
    run(cmd)
    print('wrote', a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
