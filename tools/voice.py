#!/usr/bin/env python3
"""voice — narration blocks (ai33 James 1.2) + word timings, cache ke saath.

  python tools/voice.py <project_dir>                 # script_voice.txt → audio/vo/NN.mp3 + manifest.json
  python tools/voice.py <project_dir> --test "hello"  # ek line test
  python tools/voice.py <project_dir> --edge          # free fallback (edge-tts)

Config (studio/config.env ya env):
  AI33_KEY=...              (ai33.pro key)
  CHASE_VOICE=EkK5I93UQWFDigLMpZcX   (James - Husky, Engaging and Bold; handbook: locked)
  CHASE_SPEED=1.2

Blocks: ~80-110 words (video 01: 59 blocks / 1,687 words). Cache: text+voice+speed ka hash,
is liye dobara chalane par paisa/time bachta hai.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import license as _lic
_lic.require()

AI33 = 'https://api.ai33.pro'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'
ENV_FILES = [
    os.path.join(C.ROOT, 'config.env'),
    os.path.join(C.STUDIO, 'config.env'),
    os.path.join(C.ROOT, '.env'),
    r'D:\Main Pipeline\Claude\Avatar Automation\faceless-studio\.env',
]
DEFAULT_VOICE = 'EkK5I93UQWFDigLMpZcX'
DEFAULT_SPEED = '1.2'


def cfg():
    out = {}
    for p in ENV_FILES:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding='utf-8', errors='replace'):
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    out.update({k: v for k, v in os.environ.items() if k.startswith(('AI33', 'CHASE'))})
    return out


def key():
    c = cfg()
    k = c.get('AI33_KEY') or c.get('AI33_API_KEY')
    if not k:
        raise SystemExit('AI33_KEY nahi mila — studio/config.env mein daalo, ya --edge chalao')
    return k


def headers():
    return {'xi-api-key': key(), 'User-Agent': UA}


def api_get(path, params=None, timeout=60):
    url = AI33 + path + ('?' + urllib.parse.urlencode(params) if params else '')
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers()), timeout=timeout) as r:
        return json.loads(r.read().decode())


def download(url, timeout=300):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=timeout) as r:
        return r.read()


def parse_words(j, off=0.0):
    if isinstance(j, list) and j and isinstance(j[0], dict) and 'words' in j[0]:
        items = [w for e in j for w in e['words'] if w.get('type', 'word') == 'word']
    else:
        items = j if isinstance(j, list) else (j.get('words') or j.get('data') or j.get('segments') or [])
    words = []
    for w in items:
        if isinstance(w, dict):
            st, en = w.get('start', w.get('start_time')), w.get('end', w.get('end_time'))
            tx = w.get('word') or w.get('text')
            if st is not None and tx:
                words.append({'w': tx, 's': round(float(st) + off, 3), 'e': round(float(en or st) + off, 3)})
    return words


def ai33_tts(text, out, voice, speed):
    body = urllib.parse.urlencode({'text': text, 'voice_id': f'elevenlabs_{voice}', 'speed': str(speed),
                                   'with_transcript': 'true'}).encode()
    req = urllib.request.Request(AI33 + '/v3/text-to-speech', data=body, headers=headers())
    with urllib.request.urlopen(req, timeout=120) as r:
        resp = json.loads(r.read().decode())
    tid = resp.get('task_id') or (resp.get('data') or {}).get('task_id')
    if not tid:
        raise RuntimeError(f'ai33: {str(resp)[:200]}')
    for _ in range(240):
        time.sleep(3)
        st = api_get(f'/v3/task/{tid}')
        d = st.get('data') or {}
        if d.get('status') == 'done':
            m = d.get('metadata') or {}
            if not m.get('audio_url'):
                raise RuntimeError(f'ai33: no audio_url {str(st)[:160]}')
            open(out, 'wb').write(download(m['audio_url']))
            if m.get('json_url'):
                try:
                    return parse_words(json.loads(download(m['json_url']).decode('utf-8')))
                except Exception:
                    pass
            return []
        if d.get('status') in ('failed', 'error'):
            raise RuntimeError(f'ai33: {str(st)[:200]}')
    raise RuntimeError('ai33: timeout')


def edge_tts(text, out):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    cmd = ['edge-tts', '--voice', 'en-US-BrianMultilingualNeural', '--text', text, '--write-media', out]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    if p.returncode != 0:
        raise RuntimeError('edge-tts fail: ' + (p.stderr or '')[-300:])
    return []


def dur_of(path):
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    try:
        return round(float((p.stdout or '0').strip()), 3)
    except Exception:
        return 0.0


def blocks(text, hi=95):
    """paragraph → ~80-110 word blocks (video 01: 59 blocks)."""
    paras = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
    out = []
    for p in paras:
        words = p.split()
        if len(words) <= hi * 1.35:
            out.append(p)
            continue
        sents = re.split(r'(?<=[.!?])\s+', p)
        cur, n = [], 0
        for s in sents:
            w = len(s.split())
            if cur and n + w > hi:
                out.append(' '.join(cur))
                cur, n = [], 0
            cur.append(s)
            n += w
        if cur:
            out.append(' '.join(cur))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?', default='')
    ap.add_argument('--test', default='')
    ap.add_argument('--edge', action='store_true')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--voice', default='', help='ai33 voice id (default config CHASE_VOICE)')
    ap.add_argument('--speed', default='', help='speed (default config CHASE_SPEED)')
    ap.add_argument('--out', default='', help='--test ke liye output path')
    a = ap.parse_args()

    c = cfg()
    voice = a.voice or c.get('CHASE_VOICE', DEFAULT_VOICE)
    speed = a.speed or c.get('CHASE_SPEED', DEFAULT_SPEED)

    if a.test:
        os.makedirs(os.path.join(C.LIB, 'tmp'), exist_ok=True)
        out = a.out or os.path.join(C.LIB, 'tmp', 'voice_test.mp3')
        w = (edge_tts if a.edge else (lambda t, o: ai33_tts(t, o, voice, speed)))(a.test, out)
        print(f'ok: {out} ({dur_of(out)}s, {len(w)} word timings)')
        return 0

    if not a.project:
        raise SystemExit('project dir do (jisme script_voice.txt ho)')
    src = os.path.join(a.project, 'script_voice.txt')
    if not os.path.exists(src):
        raise SystemExit('script_voice.txt nahi mila: ' + src)
    text = open(src, encoding='utf-8').read()
    bl = blocks(text)
    vo = os.path.join(a.project, 'audio', 'vo')
    cache = os.path.join(vo, 'cache')
    os.makedirs(cache, exist_ok=True)

    manifest, total = [], 0.0
    for i, b in enumerate(bl):
        h = hashlib.sha1(f'{voice}|{speed}|{b}'.encode()).hexdigest()[:12]
        mp3 = os.path.join(cache, h + '.mp3')
        wj = os.path.join(cache, h + '.words.json')

        def good(p):
            # 0-byte / kharab mp3 (ai33 timeout) → cache se hatao, phir dobara
            return os.path.exists(p) and os.path.getsize(p) > 5000

        attempts = 0
        while not good(mp3) or a.force:
            attempts += 1
            if os.path.exists(mp3) and not good(mp3):
                os.remove(mp3)                      # kharab cache entry
            if a.edge:
                edge_tts(b, mp3)
            else:
                w = ai33_tts(b, mp3, voice, speed)
                C.save_json(wj, w)
            if good(mp3):
                print(f'  [{i+1}/{len(bl)}] tts {dur_of(mp3):.1f}s  {b[:60]}...')
                break
            print(f'  [{i+1}/{len(bl)}] tts FAIL (attempt {attempts}) — dobara …')
            if attempts >= 3:
                raise SystemExit(f'block {i}: TTS 3 dafa fail — network/API check karo')
            a.force = False
        if good(mp3) and attempts == 0:
            print(f'  [{i+1}/{len(bl)}] cache hit {dur_of(mp3):.1f}s')
        d = dur_of(mp3)
        words = C.load_json(wj, []) or []
        total += d
        # engine audio/vo/NN.mp3 padhta hai (video 01 layout) — cache se copy
        plain = os.path.join(vo, f'{i:02d}.mp3')
        if not os.path.exists(plain) or os.path.getsize(plain) != os.path.getsize(mp3):
            import shutil
            shutil.copyfile(mp3, plain)
        manifest.append({'i': i, 'n': i, 'text': b, 'file': f'{i:02d}.mp3',
                         'dur': d, 'words': words})

    # engine manifest ko LIST ki tarah padhta hai (video 01 ka format): [{n,text,file,dur,words}...]
    C.save_json(os.path.join(vo, 'manifest.json'), manifest)
    C.save_json(os.path.join(vo, 'manifest_meta.json'),
                {'voice': voice, 'speed': speed, 'provider': 'edge' if a.edge else 'ai33',
                 'blocks': len(bl), 'total_sec': round(total, 2)})
    print(f'\n{len(bl)} blocks | {total/60:.2f} min ({total:.1f}s) | voice {voice} @ {speed}')
    print('wrote', os.path.join(vo, 'manifest.json'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
