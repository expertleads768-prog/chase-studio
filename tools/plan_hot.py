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


def pick_3_acts(rms, dur, total_len=215):
    """Build a complete 3-Act Story Arc (Setup + Peak Climax + REAL Ending/Arrest) from a full chase video.
    Never leaves a chase hanging mid-road!"""
    if dur <= total_len + 25:
        return [[0, max(30, int(dur) - 2)]]
    a1_len = max(35, int(total_len * 0.24))
    a1_end_lim = max(a1_len + 10, int(dur * 0.28))
    ws1 = H.score_windows(rms[:a1_end_lim], a1_len, 10, climax_bias=0.0)
    if ws1:
        _, s1, e1 = max(ws1, key=lambda t: t[0])
    else:
        s1, e1 = min(15, max(0, dur - a1_len)), min(dur, 15 + a1_len)

    a3_len = max(60, int(total_len * 0.40))
    a3_lo = max(e1 + 20, int(dur * 0.68))
    a3_hi = max(a3_lo + a3_len, dur - 8)
    ws3 = H.score_windows(rms[a3_lo:a3_hi], min(a3_len, max(30, a3_hi - a3_lo)), 10, climax_bias=0.30)
    if ws3:
        _, s3r, e3r = max(ws3, key=lambda t: t[0])
        s3, e3 = a3_lo + s3r, a3_lo + e3r
    else:
        e3 = max(a3_len, dur - 10)
        s3 = max(e1 + 15, e3 - a3_len)

    a2_len = max(45, total_len - (e1 - s1) - (e3 - s3))
    a2_lo = e1 + 10
    a2_hi = s3 - 10
    if a2_hi - a2_lo >= a2_len + 5:
        ws2 = H.score_windows(rms[a2_lo:a2_hi], a2_len, 10, climax_bias=0.20)
        if ws2:
            _, s2r, e2r = max(ws2, key=lambda t: t[0])
            s2, e2 = a2_lo + s2r, a2_lo + e2r
        else:
            mid = (a2_lo + a2_hi - a2_len) // 2
            s2, e2 = mid, mid + a2_len
        return [[int(s1), int(e1)], [int(s2), int(e2)], [int(s3), int(e3)]]
    return [[int(s1), int(e1)], [int(s3), int(e3)]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--len', type=int, default=215, help='total 3-Act story seconds per case (default 215s = 3:35)')
    ap.add_argument('--single-window', action='store_true', help='legacy single continuous slice instead of 3-Act story')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    root = os.path.abspath(a.project)
    pp = os.path.join(root, 'plan.json')
    plan = json.load(open(pp, encoding='utf-8'))

    for i, c in enumerate(plan['clips'], 1):
        if (c.get('acts') or c.get('window')) and not a.force:
            print(f"{i}. {c['video_id']} already set: acts={c.get('acts')} window={c.get('window')}")
            continue
        try:
            f = audio(c['video_id'])
            rms = H.rms_per_second(f)
            dur = len(rms)
            if a.single_window:
                win = min(a.len, max(60, dur // 2))
                ws = H.score_windows(rms, win, 30)
                top = H.pick(ws, 1)
                if not top:
                    print(f"{i}. {c['video_id']} — window nahi mila ({C.hms(dur)})")
                    continue
                sc, s, e = top[0]
                c['window'] = [int(s), int(e)]
                print(f"{i}. {c['video_id']} {C.hms(dur):>7} → {C.hms(s)}-{C.hms(e)} (score {sc*100:.0f})")
            else:
                acts = pick_3_acts(rms, dur, a.len)
                c['acts'] = acts
                c['window'] = [acts[0][0], acts[-1][1]]
                desc = ' + '.join(f'{C.hms(x)}-{C.hms(y)}' for x, y in acts)
                tot = sum(y - x for x, y in acts)
                print(f"{i}. {c['video_id']} {C.hms(dur):>7} → 3-ACT ({tot}s): {desc}")
        except Exception as ex:
            print(f"{i}. {c['video_id']} FAIL {str(ex)[:90]}")
    C.save_json(pp, plan)
    print('\nsaved 3-act story windows in', pp)
    return 0


if __name__ == '__main__':
    sys.exit(main())
