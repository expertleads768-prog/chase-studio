#!/usr/bin/env python3
"""get_clips — plan.json ke clips download karo aur window par NVENC se cut karo (resumable).

  python tools/get_clips.py "D:\\YT videos\\Police Chase\\videos\\04-pit-six"
  python tools/get_clips.py <project> --max-height 720 --only 3,4,5

Kyun: `yt-dlp --download-sections` kabhi kabhi sirf 30 s de deta hai (HLS), aur force-keyframes
re-encode ke liye poori video maangta hai. Is liye: FULL video (h264) → ffmpeg NVENC se exact cut →
full delete. Resumable: jo caseN_main.mp4 bana hua hai usay chhod deta hai.
"""
import argparse, json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


def run(cmd, timeout=7200):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return p.returncode, (p.stderr or '')[-300:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--max-height', type=int, default=1080)
    ap.add_argument('--only', default='')
    ap.add_argument('--keep-full', action='store_true')
    ap.add_argument('--connections', type=int, default=60, help='parallel fragments (-N)')
    a = ap.parse_args()
    root = os.path.abspath(a.project)
    plan = json.load(open(os.path.join(root, 'plan.json'), encoding='utf-8'))
    clips_dir = os.path.join(root, 'clips')
    os.makedirs(clips_dir, exist_ok=True)
    only = {int(x) for x in a.only.split(',') if x.strip().isdigit()} if a.only else None

    for i, c in enumerate(plan['clips'], 1):
        if only and i not in only:
            continue
        out = os.path.join(clips_dir, f'case{i}_main.mp4')
        if os.path.exists(out) and os.path.getsize(out) > 5_000_000:
            print(f'{i}. case{i}_main.mp4 pehle se ({os.path.getsize(out)/1e6:.0f} MB)', flush=True)
            continue
        w = c.get('window') or []
        if not w:
            print(f'{i}. window nahi — plan_hot.py pehle chalao', flush=True)
            continue
        full = os.path.join(clips_dir, f'_full_case{i}.mp4')
        print(f'{i}. download {c["video_id"]} ({C.hms(w[0])}-{C.hms(w[1])}) …', flush=True)
        fmt = f'bv*[vcodec^=avc1][height<={a.max_height}]+ba/b[height<={a.max_height}]'
        rc, err = run(['yt-dlp', '--no-warnings', '--no-playlist', '-f', fmt,
                       '--extractor-args', 'youtube:player_client=web_embedded',
                       '-N', str(a.connections), '--buffer-size', '1M',
                       '--merge-output-format', 'mp4', '--retries', '10', '--fragment-retries', '30',
                       '--socket-timeout', '30', '-o', full,
                       f'https://www.youtube.com/watch?v={c["video_id"]}'])
        if rc != 0 or not os.path.exists(full):
            print(f'   FAIL download: {err}', flush=True)
            continue
        print(f'   full {os.path.getsize(full)/1e6:.0f} MB → cut', flush=True)
        rc, err = run(['ffmpeg', '-y', '-hwaccel', 'cuda', '-ss', str(w[0]), '-i', full,
                       '-t', str(max(30, w[1] - w[0])), '-c:v', 'h264_nvenc', '-preset', 'p5',
                       '-cq', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', out])
        if rc != 0 or not os.path.exists(out):
            print(f'   FAIL cut: {err}', flush=True)
            continue
        print(f'   ✅ case{i}_main.mp4 {os.path.getsize(out)/1e6:.0f} MB', flush=True)
        if not a.keep_full:
            try:
                os.remove(full)
            except OSError:
                pass
    print('done', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
