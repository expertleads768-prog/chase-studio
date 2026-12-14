import json, os, subprocess, sys

OUT = r'C:\chase-work\template-research'
os.makedirs(OUT, exist_ok=True)
VIDS = [
    ('PolicePursuits', 'xPO2etK_k2Q'),
    ('PolicePursuits2', 'y-etOCS0aPw'),
    ('StateBoyzzz', 'AqItymtsgxg'),
    ('LRHNCash', '7x31BMrlhDg'),
    ('Pursuit101', 'HmxyMR5q2nw'),
    ('MOChases', 'c5JQ1A50crA'),
    ('ArkansasChases', 'L_kgDYsWv_s'),
    ('MOChases2', 'vjqcKXw5p1M'),
]
listfile = os.path.join(OUT, 'list.txt')
with open(listfile, 'w') as f:
    for name, vid in VIDS:
        f.write(f'{name}|https://www.youtube.com/watch?v={vid}\n')

for name, vid in VIDS:
    mp4 = os.path.join(OUT, name + '.mp4')
    if os.path.exists(mp4) and os.path.getsize(mp4) > 100000:
        print('skip', name); continue
    cmd = ['yt-dlp', '--no-warnings', '-f', 'bestvideo[height<=720]+bestaudio/best[height<=720]',
           '--download-sections', '*120-180', '--force-keyframes-at-cuts',
           '--extractor-args', 'youtube:player_client=web_embedded',
           '-o', mp4, f'https://www.youtube.com/watch?v={vid}']
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    ok = os.path.exists(mp4) and os.path.getsize(mp4) > 100000
    print(name, vid, 'OK' if ok else 'FAIL', (r.stderr or '')[-120:] if not ok else '')
print('done')
