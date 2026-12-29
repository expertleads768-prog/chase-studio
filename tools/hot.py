#!/usr/bin/env python3
"""hot — lambi dashcam/stream video ke andar ASAL action window dhoondo (ustad ke find_case hot ka chase version).

  python tools/hot.py <file.mp4>                     # top 3 windows
  python tools/hot.py <URL> --audio-only             # pehle sirf audio download (tez)
  python tools/hot.py <file> --win 480 --n 3 --json

Kya karta hai (ASR ke bagair — chase footage mein bolne wala koi nahi):
  1. ffmpeg se audio 8 kHz mono PCM pipe → numpy se har 1 s ka RMS
  2. "action score" = loudness + loudness ka change (sirens, radio, impact) + silence penalty
  3. 60 s step par windows (default 480 s) scan, overlap ke bagair top N
  4. output: H:MM:SS-H:MM:SS + score + seedha `fetch.py --section A B` command

Kyun ahem: video 01 mein 724 entries se 12 rows haath se chuni gayi thi (2.5 ghante).
Yeh 30-40 min ki video par ~10 second mein wohi kaam karta hai.
"""
import argparse, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

FFMPEG = 'ffmpeg'


def rms_per_second(path, sr=8000):
    """decoded mono PCM → per-second RMS (numpy)."""
    try:
        import numpy as np
    except Exception:
        print('numpy chahiye: pip install numpy'); sys.exit(2)
    cmd = [FFMPEG, '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr),
           '-f', 's16le', '-acodec', 'pcm_s16le', '-']
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or b'').decode('utf-8', 'replace')[-300:])
    a = np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    n = len(a) // sr
    if n == 0:
        return []
    a = a[:n * sr].reshape(n, sr)
    return np.sqrt((a ** 2).mean(axis=1)).tolist()


def score_windows(rms, win, step, warm=0.0, climax_bias=0.35):
    """Score candidate windows favoring late-chase takedowns/arrests/confrontations over flat highway sirens."""
    import numpy as np
    r = np.array(rms, dtype=np.float32)
    n_tot = len(r)
    if n_tot < 10:
        return []
    # normalise 5-95 percentile (ek chhoti si cheekh poore score ko na bigaade)
    lo, hi = np.percentile(r, 5), np.percentile(r, 95)
    rn = np.clip((r - lo) / max(hi - lo, 1e-6), 0, 1)
    d = np.abs(np.diff(rn, prepend=rn[0]))          # change = impact / shouting / door slam / radio keying
    # Dynamic burst contrast beats monotone highway siren drone
    act = 0.50 * rn + 0.50 * np.clip(d * 6, 0, 1)
    # silence penalty: 6 s se lamba khamoshi action nahi
    q = (rn < 0.03).astype(np.int8)
    out = []
    for s in range(0, max(1, n_tot - win), step):
        w = act[s:s + win]
        if len(w) < win * 0.8:
            break
        sil = q[s:s + win].sum() / win
        # Dynamic variance bonus: real takedown/questioning alternates between speech, commands, impacts & pauses
        std_bonus = float(np.std(rn[s:s + win])) * 0.35
        base = (float(w.mean()) + std_bonus) * (1 - min(sil * 1.5, 0.6))
        # Climax/takedown positional multiplier: arrests/PIT/crashes/questioning happen in the final 40% of clips
        pos = (s + len(w) * 0.65) / max(n_tot, 1)
        if climax_bias > 0:
            if pos < 0.35:
                mult = 1.0
            elif pos <= 0.96:
                mult = 1.0 + climax_bias * ((pos - 0.35) / 0.61)
            else:
                mult = 1.0 + climax_bias * 0.85
        else:
            mult = 1.0
        out.append((base * mult, s, s + len(w)))
    return out


def find_climax_offset(path, dur=None, clip_len=4.8):
    """Return best 4-5s climax/takedown offset inside a case clip for the opening COMING UP hook."""
    try:
        rms = rms_per_second(path)
        n = len(rms)
        if n < int(clip_len) + 4:
            return 0.0
        # Search final 55% of clip (excluding final 5s fade/outro) where takedowns/arrests peak
        lo_s = max(2, int(n * 0.45))
        hi_s = max(lo_s + 1, n - int(clip_len) - 5)
        ws = score_windows(rms[lo_s:hi_s + int(clip_len)], max(4, int(clip_len)), 2, climax_bias=0.45)
        if ws:
            best = max(ws, key=lambda t: t[0])
            return float(lo_s + best[1])
        return float(max(0, n - 25))
    except Exception:
        return float(max(0.0, (dur or 60.0) - 25.0))


def pick(ws, n):
    ws = sorted(ws, reverse=True)
    chosen = []
    for sc, a, b in ws:
        if all(b <= x or a >= y for _, x, y in chosen):
            chosen.append((sc, a, b))
        if len(chosen) >= n:
            break
    return sorted(chosen, key=lambda t: t[1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src', help='local file ya YouTube URL')
    ap.add_argument('--win', type=int, default=480, help='window seconds (default 480 = 8 min)')
    ap.add_argument('--step', type=int, default=60)
    ap.add_argument('--n', type=int, default=3)
    ap.add_argument('--audio-only', action='store_true', help='URL se sirf audio download karo')
    ap.add_argument('--no-climax-bias', action='store_true', help='disable late-chase takedown/arrest weighting')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    path = a.src
    if a.src.startswith('http'):
        os.makedirs(os.path.join(C.LIB, 'tmp'), exist_ok=True)
        out = os.path.join(C.LIB, 'tmp', 'hot.wav')
        print('audio download ...')
        cmd = ['yt-dlp', '-f', 'ba/b', '-x', '--audio-format', 'wav', '-o', out, a.src]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if p.returncode != 0:
            print('download fail:', (p.stderr or '')[-200:]); return 1
        path = out

    if not os.path.exists(path):
        print('file nahi mili:', path); return 1

    rms = rms_per_second(path)
    dur = len(rms)
    ws = score_windows(rms, min(a.win, max(60, dur // 2)), a.step,
                       climax_bias=0.0 if a.no_climax_bias else 0.35)
    top = pick(ws, a.n)
    print(f'{os.path.basename(path)} | {C.hms(dur)} | {len(ws)} windows scanned')
    if not top:
        print('video window ke liye bohot chhoti hai (--win kam karo, ya lambi video do)')
        return 0
    res = []
    for i, (sc, s, e) in enumerate(top, 1):
        line = f'{i}. {C.hms(s)} - {C.hms(e)}  ({(e-s)/60:.1f} min)  score {sc*100:.0f}'
        print(line)
        if a.json:
            res.append({'start': s, 'end': e, 'hms': f'{C.hms(s)}-{C.hms(e)}', 'score': round(sc * 100, 1)})
    print(f'\nfetch command:\n  python tools/fetch.py --url "{a.src}" --section {C.hms(top[0][1])} {C.hms(top[0][2])}')
    if a.json:
        C.save_json(os.path.join(C.LIB, 'tmp', 'hot.json'), {'src': a.src, 'duration': dur, 'windows': res})
    return 0


if __name__ == '__main__':
    sys.exit(main())
