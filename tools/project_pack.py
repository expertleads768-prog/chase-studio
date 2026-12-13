#!/usr/bin/env python3
"""project_pack — plan.json + cut clips se `edit/project_plan.json` banao (build.py isay padhta hai).

  python tools/project_pack.py "D:\\YT videos\\Police Chase\\videos\\03-rural"

Tawaqqo (pehle yeh karo):
  1. plan.json (plan_compile.py se)
  2. clips/caseN_main.mp4  (har case ka cut — fetch.py --section se; window hot.py se)
  3. audio/vo/manifest.json + NN.mp3 (voice.py se)

Phir:
  python studio/build.py <project> --template T03 --plan-only
  python studio/build.py <project> --template T03 --still 120
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

SFX_DEFAULT = r'D:\SFX Library\sounds\whoosh\whoosh_0004_whoosh_04_swoosh_06.mp3'


def dur_of(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', p], capture_output=True, text=True)
    try:
        return float((r.stdout or '0').strip())
    except Exception:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--hook-case', type=int, default=1)
    ap.add_argument('--hook-len', type=float, default=0, help='0 = alag hook segment nahi (case 1 ka shuru hi hook hai)')
    ap.add_argument('--narration', default='', help='ready narration .txt (paragraph = VO block)')
    ap.add_argument('--minutes', type=float, default=0, help='target length; cases isi hisaab se scale')
    args = ap.parse_args()

    root = os.path.abspath(args.project)
    plan_p = os.path.join(root, 'plan.json')
    if not os.path.exists(plan_p):
        print('plan.json nahi mila — pehle plan_compile.py chalao'); return 1
    plan = json.load(open(plan_p, encoding='utf-8'))

    case_segs = [s for s in plan['segments'] if s.get('kind') == 'case']
    n = len(case_segs)
    # --minutes diya ho to case durations scale karo (VO ke hisaab se length set karne ke liye)
    scale = 1.0
    if args.minutes:
        body_now = sum(s['end'] - s['start'] for s in case_segs)
        overhead = 8.0 * max(0, n - 1) + 20 + 2.5 * n + 10 + (args.hook_len or 0)
        body_want = max(60.0, args.minutes * 60 - overhead)
        scale = body_want / body_now if body_now else 1.0
        plan['target_minutes'] = args.minutes
        print(f'scale cases x{scale:.3f} (target {args.minutes} min)')
    clips_missing = []
    segments, chapters, channels = [], {}, {}

    # hook: chuni hui case ka clip, shuru se
    hc = max(1, min(args.hook_case, n))
    if args.hook_len > 0:
        segments.append({'name': f'hook_case{hc}', 'case': hc, 'src_start': 0,
                         'raw_duration': args.hook_len, 'hook': True})
    for i, s in enumerate(case_segs, 1):
        base = f'case{i}_main'
        f = os.path.join(root, 'clips', base + '.mp4')
        if not os.path.exists(f):
            clips_missing.append(base)
            continue
        d = s['end'] - s['start']
        segments.append({'name': base, 'case': i, 'src_start': 0, 'raw_duration': round(d * scale, 1)})
        chapters[i] = f"{plan['clips'][i-1].get('state') or ''} / {plan['clips'][i-1].get('upload_date') or ''}".strip(' /')
        channels[str(i)] = plan['clips'][i - 1].get('channel', '')
        if i < n:
            segments.append({'name': f'transition{i}', 'case': i, 'kind': 'transition',
                             'source_clip': f'case{i+1}_main', 'source_offset': 0})

    # engine aakhri picture ko end-montage ke liye pop karta hai — is liye alag 'final' segment zaroori
    segments.append({'name': 'final', 'case': n, 'kind': 'final',
                     'source_clip': f'case{n}_main', 'source_offset': 5, 'raw_duration': 20})

    if clips_missing:
        print('yeh clips nahi mile (fetch.py --section se banao):')
        for c in clips_missing:
            print('  clips/' + c + '.mp4')
        return 1

    montage = []
    for i in range(1, n + 1):
        montage.append({'name': f'montage{i}', 'case': i, 'clip': f'case{i}_main',
                        'src_start': 20, 'offset': 0, 'end_screen': i == n})

    out = {
        'channels': channels,
        'chapters': chapters,
        'segments': segments,
        'cuts': {},
        'final_montage': montage,
        'later_segments': [s['name'] for s in segments if s.get('name') in
                           [f'case{i}_main' for i in range(2, n + 1, 2)]],
        'reported_blocks': [],
        'end_text': plan.get('theme', '').upper() + ' DEBRIEF',
        'sfx': ({'file': SFX_DEFAULT, 'duration_s': 1.579, 'licence': 'CC0',
                 'source': 'https://freesound.org/people/creator_GT/sounds/733938'}
                if os.path.exists(SFX_DEFAULT) else {}),
    }
    os.makedirs(os.path.join(root, 'edit'), exist_ok=True)
    C.save_json(os.path.join(root, 'edit', 'project_plan.json'), out)

    # --- script skeleton: script.md + script_voice.txt isi structure se, taake VO blocks 1:1 rahein
    words_target = int((plan.get('target_minutes') or 22) * 80)
    per_case = None
    if args.narration:
        # ready narration: `## CASE n` markers se case-wise blocks; warna barabar baant do
        raw = open(args.narration, encoding='utf-8').read()
        chunks = re.split(r'^\s*##\s*CASE\s*(\d+)\s*$', raw, flags=re.M)
        if len(chunks) > 1:
            per_case = {}
            for k in range(1, len(chunks) - 1, 2):
                cn = int(chunks[k])
                per_case[cn] = [b.strip() for b in re.split(r'\n\s*\n', chunks[k + 1]) if b.strip()]
            blocks = [b for cn in sorted(per_case) for b in per_case[cn]]
            per = [len(per_case.get(i, [])) for i in range(1, n + 1)]
        else:
            blocks = [b.strip() for b in re.split(r'\n\s*\n', raw) if b.strip()]
            per = [len(blocks) // n + (1 if i < len(blocks) % n else 0) for i in range(n)]
        n_blocks = len(blocks)
        words_actual = len(re.findall(r"[A-Za-z0-9']+", raw))
        print(f'narration: {n_blocks} blocks, {words_actual} words → {per} per case')
    else:
        n_blocks = max(n, round(words_target / 85))
        per = [n_blocks // n + (1 if i < n_blocks % n else 0) for i in range(n)]
        blocks = [f"[case {i} block {k+1}] narration likho (~85 words)"
                  for i in range(1, n + 1) for k in range(per[i - 1])]
    md = [f"# {plan.get('theme','').upper()} — script", '',
          f"target: {plan.get('target_minutes')} min · {words_target} words · {n_blocks} VO blocks "
          f"({per[0]} per case, ~85 words each)", '',
          '## Narration and play windows', '']
    bi = 0
    for i, s in enumerate(case_segs, 1):
        c = plan['clips'][i - 1]
        place = (c.get('state') or '?')
        md.append(f"### Chapter {i} — {place} / {c.get('upload_date') or 'date ?'}")
        md.append('')
        md.append(f"[CASE {i} | src 0:00]")
        md.append('')
        for k in range(per[i - 1]):
            if bi < len(blocks):
                md.append(blocks[bi]); md.append('')
                bi += 1
    with open(os.path.join(root, 'script.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))
    with open(os.path.join(root, 'script_voice.txt'), 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(blocks) + '\n')

    print(f'plan: {n} cases, {len(segments)} segments, {len(montage)} montage clips')
    print('wrote', os.path.join(root, 'edit', 'project_plan.json'))
    print(f'wrote script.md + script_voice.txt ({n_blocks} blocks, target {words_target} words)')
    print(f'\nnext: 1) narration likho (har paragraph ~85 words, count barhao mat)')
    print(f'      2) python tools/voice.py "{root}"')
    print(f'      3) python studio/build.py "{root}" --template T03 --plan-only')
    return 0


if __name__ == '__main__':
    sys.exit(main())
