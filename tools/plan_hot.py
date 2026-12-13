#!/usr/bin/env python3
"""plan_hot — plan ke har clip ka action window khud dhoondo (audio energy se) aur plan.json mein likho.

  python tools/plan_hot.py "D:\\YT videos\\Police Chase\\videos\\04-pit-six" --len 300
  python tools/plan_hot.py <project> --len 300 --force

Har clip: yt-dlp se sirf AUDIO download (tez), `hot.py` ka algorithm, best window, phir
`clip['window'] = [start, end]` plan.json mein. Agla step: `fetch.py --section start end`.
"""
import argparse, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import hot as H

TMP = os.path.join(C.LIB, 'tmp')


def audio(vid):
    os.makedirs(TMP, exist_ok=True)
    out = os.path.join(TMP, f'{vid}.m4a')
    if os.path.exists(out) and os.path.getsize(out) > 100_000:
        return out
    cmd = ['yt-dlp', '-f', 'ba/b', '-x', '--audio-format', 'm4a', '-o', out,
           '--no-warnings', '--socket-timeout', '20',
           '--extractor-args', 'youtube:player_client=web_embedded','-N', '8',
           f'https://www.youtube.com/watch?v={vid}']
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    if not os.path.exists(out):
        raise RuntimeError((p.stderr or '')[-200:])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--len', type=int, default=300, help='window length seconds')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    root = os.path.abspath(a.project)
    pp = os.path.join(root, 'plan.json')
    plan = json.load(open(pp, encoding='utf-8'))

    for i, c in enumerate(plan['clips'], 1):
        if c.get('window') and not a.force:
            print(f"{i}. {c['video_id']} window pehle se: {c['window']}")
            continue
        try:
            f = audio(c['video_id'])
            rms = H.rms_per_second(f)
            dur = len(rms)
            win = min(a.len, max(60, dur // 2))
            ws = H.score_windows(rms, win, 30)
            top = H.pick(ws, 1)
            if not top:
                print(f"{i}. {c['video_id']} — window nahi mila ({C.hms(dur)})")
                continue
            sc, s, e = top[0]
            c['window'] = [int(s), int(e)]
            print(f"{i}. {c['video_id']} {C.hms(dur):>7} → {C.hms(s)}-{C.hms(e)} (score {sc*100:.0f})")
        except Exception as ex:
            print(f"{i}. {c['video_id']} FAIL {str(ex)[:90]}")
    C.save_json(pp, plan)
    print('\nsaved windows in', pp)
    for i, c in enumerate(plan['clips'], 1):
        w = c.get('window') or []
        if w:
            print(f"  case{i}: python tools/fetch.py --url https://youtu.be/{c['video_id']} "
                  f"--section {C.hms(w[0])} {C.hms(w[1])} --out \"{root}\\clips\\case{i}_main.mp4\"")
    return 0


if __name__ == '__main__':
    sys.exit(main())
