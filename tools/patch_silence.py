#!/usr/bin/env python3
"""patch_silence — final video ke dead-air (silence >1.5s) ko room-tone se bharo (audio-only, fast).

  python tools/patch_silence.py <video.mp4> [--out <new.mp4>] [--level -6]

Re-render ki zaroorat nahi: sirf audio nikalta hai, silence spans par brown-noise room tone
milata hai, loudness -14 LUFS par master karta hai, aur video copy ke saath mux karta hai.
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio'))
import chlib as C
import engine


def silence_spans(path, min_d=1.5):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af',
                        f'silencedetect=n=-45dB:d={min_d}', '-f', 'null', '-'],
                       capture_output=True, text=True, errors='replace')
    out, start = [], None
    for line in p.stderr.splitlines():
        m = re.search(r'silence_start:\s*([\d.]+)', line)
        if m:
            start = float(m.group(1))
        m = re.search(r'silence_end:\s*([\d.]+)', line)
        if m and start is not None:
            out.append((start, float(m.group(1))))
            start = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--out', default='')
    ap.add_argument('--level', type=float, default=-6.0, help='room tone gain (dB), default -6')
    a = ap.parse_args()
    src = os.path.abspath(a.video)
    out = a.out or src.replace('.mp4', '_silfix.mp4')
    work = os.path.join(C.LIB, 'tmp')
    os.makedirs(work, exist_ok=True)

    spans = silence_spans(src)
    print('silence spans:', [f'{s:.1f}-{e:.1f}' for s, e in spans] or 'none')
    if not spans:
        print('kuch bharne ki zaroorat nahi'); return 0

    cc0_bed = C.sfx_path('truck-car_0006_car_idle_01.wav', r'D:\SFX Library\sounds\truck-car\truck-car_0006_car_idle_01.wav')
    parts = [f'[1:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=55,lowpass=f=900,'
             f'volume={a.level - 3.0:.1f}dB,asplit={len(spans)}' + ''.join(f'[amb{i}]' for i in range(len(spans)))]
    mix = []
    for i, (s, e) in enumerate(spans):
        gd = e - s + 0.30
        fd = min(0.40, gd * 0.25)
        parts.append(f'[amb{i}]atrim=0:{gd:.2f},asetpts=PTS-STARTPTS,'
                     f'afade=t=in:st=0:d={fd:.2f},afade=t=out:st={max(0.0, gd - fd):.2f}:d={fd:.2f},'
                     f'adelay={int(max(0.0, s - 0.15) * 1000)}|{int(max(0.0, s - 0.15) * 1000)}[t{i}]')
        mix.append(f'[t{i}]')
    fc = ';'.join(parts) + ';[0:a]' + ''.join(mix) + f'amix=inputs={len(spans) + 1}:duration=first:normalize=0[out]'

    wav = os.path.join(work, 'silfix.wav')
    cmd = ['ffmpeg', '-hide_banner', '-y', '-v', 'warning', '-i', src,
           '-stream_loop', '-1', '-i', cc0_bed,
           '-filter_complex', fc, '-map', '[out]', '-c:a', 'pcm_s16le', '-ar', '48000', wav]
    subprocess.run(cmd, check=True)

    stats = engine.measure_filter(wav, 'loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json',
                                  os.path.join(work, 'silfix_pass1.log'))
    m = json.loads(re.findall(r'\{[^{}]+\}', stats)[-1])
    gain = -14 - float(m['input_i'])
    aac = os.path.join(work, 'silfix.m4a')
    subprocess.run(['ffmpeg', '-hide_banner', '-y', '-v', 'warning', '-i', wav, '-af',
                    f'volume={gain:.2f}dB,alimiter=limit=0.62:level=false',
                    '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', aac], check=True)
    subprocess.run(['ffmpeg', '-hide_banner', '-y', '-v', 'warning', '-i', src, '-i', aac,
                    '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart', out], check=True)
    print('patched ->', out, round(os.path.getsize(out) / 1e9, 2), 'GB')
    return 0


if __name__ == '__main__':
    sys.exit(main())
