import json, re, subprocess, sys

src = sys.argv[1]
dst = sys.argv[2]

# pass 1: measure
p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-af',
                    'loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', p.stderr, re.S)
if not m:
    print('measure fail'); sys.exit(1)
d = json.loads(m.group(0))
print('measured:', {k: d[k] for k in ('input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset')})

af = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
      f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
p2 = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-c:v', 'copy', '-af', af,
                     '-c:a', 'aac', '-b:a', '192k', dst],
                    capture_output=True, text=True, encoding='utf-8', errors='replace')
print('pass2 rc', p2.returncode, (p2.stderr or '')[-200:])
