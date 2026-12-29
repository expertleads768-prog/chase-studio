#!/usr/bin/env python3
"""fetch_batch — Download raw YouTube chase clips + generate 4x4 visual contact sheets.

Usage:
  python -X utf8 tools/fetch_batch.py <out_dir> "c1:<yt_id>,c2:<yt_id>,c3:<yt_id>,c4:<yt_id>,c5:<yt_id>"
"""
import json, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

FFMPEG = C.FFMPEG
FFPROBE = C.FFPROBE


def fetch_batch(out_dir, vids):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    meta_p = out / 'meta.json'
    meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.exists() else {}
    for tag, vid in vids:
        if tag not in meta:
            r = subprocess.run([
                'yt-dlp', '--no-warnings', '--dump-json', '--skip-download',
                '--extractor-args', 'youtube:player_client=web_embedded',
                f'https://www.youtube.com/watch?v={vid}'
            ], capture_output=True, text=True, encoding='utf-8', errors='replace')
            if r.returncode != 0:
                print(f'[META ERR] {tag} ({vid}): {r.stderr[-250:]}', flush=True)
                continue
            j = json.loads(r.stdout)
            meta[tag] = {
                'id': vid, 'channel': j.get('channel') or '',
                'title': j.get('title') or '', 'duration': j.get('duration') or 0,
                'upload_date': j.get('upload_date') or '',
                'chapters': j.get('chapters') or [],
                'description': (j.get('description') or '')[:2400],
            }
            meta_p.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding='utf-8')
        dur_m = int(meta[tag]['duration'] or 0)
        mp4 = out / f'{tag}.mp4'
        if not mp4.exists() or mp4.stat().st_size < 5_000_000:
            print(f'[DL] {tag} ({vid}, {dur_m}s) ...', flush=True)
            ok_dl = False
            for extra in (['--extractor-args', 'youtube:player_client=web_embedded'], []):
                cmd = [
                    'yt-dlp', '--no-warnings', '--no-playlist',
                    '-f', 'bv*[vcodec^=avc1][height<=1080]+ba/b[height<=1080]',
                    *extra,
                    '-N', '16', '--buffer-size', '1M', '--merge-output-format', 'mp4',
                    '--retries', '8', '--fragment-retries', '20', '--socket-timeout', '25',
                    '-o', str(mp4), f'https://www.youtube.com/watch?v={vid}'
                ]
                r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
                if r.returncode == 0 and mp4.exists() and mp4.stat().st_size > 5_000_000:
                    ok_dl = True
                    break
            if not ok_dl:
                print(f'[DL FAIL] {tag}: {(r.stderr or r.stdout)[-300:]}', flush=True)
                continue
        dur = float(subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                                    '-of', 'csv=p=0', str(mp4)], capture_output=True, text=True, check=True).stdout.strip())
        print(f'[OK] {tag}: {mp4.stat().st_size/1e6:.0f} MB, dur={int(dur)//60}:{int(dur)%60:02d} ({int(dur)}s) | {meta[tag]["title"][:65]}', flush=True)
        sh_p = out / f'map_{tag}.jpg'
        if not sh_p.exists():
            step = max(4.0, (dur - 14.0) / 16.0)
            times = [min(dur - 3.0, 7.0 + k * step) for k in range(16)]
            tiles = []
            for k, t_c in enumerate(times):
                jpg = out / f'_z_{tag}_{k}.jpg'
                subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{t_c:.1f}',
                                '-i', str(mp4), '-frames:v', '1', '-q:v', '5', str(jpg)], check=True)
                im = Image.open(jpg).resize((480, 270))
                d = ImageDraw.Draw(im)
                d.rectangle([0, 0, 175, 28], fill=(0, 0, 0))
                d.text((6, 6), f'{tag} {int(t_c)//60}:{int(t_c)%60:02d} ({int(t_c)}s)', fill=(255, 220, 0))
                tiles.append(im)
                jpg.unlink()
            sh = Image.new('RGB', (480 * 4, 270 * 4), (0, 0, 0))
            for i, im in enumerate(tiles):
                sh.paste(im, ((i % 4) * 480, (i // 4) * 270))
            sh.save(sh_p, quality=82)
            print(f'[SHEET] {sh_p.name}', flush=True)


if __name__ == '__main__':
    out_dir = sys.argv[1]
    pairs = [x.split(':') for x in sys.argv[2].split(',')]
    fetch_batch(out_dir, pairs)
