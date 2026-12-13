#!/usr/bin/env python3
"""speech_check — final video ki awaaz transcribe karke script se milao (VO windows par).

  python tools/speech_check.py <final.mp4> --timeline <runs/.../timeline_measured.json> [--n 4]

Timeline se 4 VO blocks uthata hai (jahan narration bol rahi hoti hai), unke exact times par
audio kaata, faster-whisper se transcribe, aur us block ke text se word-overlap nikalta hai.
Footage-only windows (jahan sirf source audio hoti hai) is check mein nahi aate — woh normal hai.
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


def norm(s):
    return re.findall(r"[a-z0-9']+", (s or '').lower())


def overlap(expected, got):
    a, b = norm(expected), norm(got)
    if not a or not b:
        return 0.0
    sa = set(a)
    return sum(1 for w in b if w in sa) / len(b)


def cut(video, start, dur, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(dur),
                    '-i', video, '-vn', '-ac', '1', '-ar', '16000', out], capture_output=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--timeline', required=True)
    ap.add_argument('--n', type=int, default=4)
    a = ap.parse_args()

    tl = json.load(open(a.timeline, encoding='utf-8'))
    vo = [v for v in tl.get('voice', []) if v.get('end', 0) - v.get('start', 0) > 3]
    if not vo:
        print('timeline mein VO nahi'); return 1
    step = max(1, len(vo) // a.n)
    picks = vo[::step][:a.n]

    from faster_whisper import WhisperModel
    model = WhisperModel('base.en', device='cpu', compute_type='int8')
    tmp = os.path.join(C.LIB, 'tmp', 'speech.wav')
    os.makedirs(os.path.dirname(tmp), exist_ok=True)

    print(f"{'video t':>9} {'block':>5} {'overlap':>8}  heard")
    print('-' * 92)
    scores = []
    for v in picks:
        start, dur = float(v['start']), float(v['end']) - float(v['start'])
        cut(a.video, start, dur, tmp)
        segs, _ = model.transcribe(tmp, beam_size=1, vad_filter=False)
        heard = ' '.join(s.text.strip() for s in segs)
        ov = overlap(v.get('text', ''), heard)
        scores.append(ov)
        print(f'{start:>9.1f} {v.get("block"):>5} {ov*100:>7.1f}%  {heard[:62]}')
    print(f'\nmean overlap {sum(scores)/len(scores)*100:.1f}%  (video 01 baseline 92-100%)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
