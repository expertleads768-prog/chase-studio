"""build.py - Chase Studio template-driven build CLI.

    python studio/build.py <project> --template T03 [--plan-only] [--still 120] [--full]

<project> is a video folder with the video-01 layout:
    script.md                  cued script (Narration and play windows section)
    audio/vo/manifest.json     59-block VO manifest with word timings
    audio/vo/NN.mp3            one file per narration block
    clips/*.mp4                approved source cuts
    edit/project_plan.json     optional: per-project segment plan (see below)

Without edit/project_plan.json the video-01 segment plan below is used (that is
the plan the original edit/build_edit.py hard-coded, moved here as project data).
Look constants never live here; they come from studio/templates/<id>/style.json.

Default output: studio/runs/<project-slug>/<template-id>/ (the video folder is
only read, never written).
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import license as _lic  # noqa: E402
_lic.require()
import engine  # noqa: E402

# ---------------------------------------------------------------------------
# Video 01 project data (segment order, source windows, deletions, channels)
# ---------------------------------------------------------------------------
VIDEO01_PLAN = {
    'channels': {
        '1': 'Police Pursuits',
        '2': 'Police Pursuits',
        '3': 'Arkansas Chases',
        '4': 'MO Chases',
        '5': 'MO Chases',
    },
    'sfx': {
        'file': os.environ.get('CHASE_SFX_FILE') or str(Path(__file__).resolve().parent / 'assets' / 'sfx' / 'whoosh_0004_whoosh_04_swoosh_06.mp3'),
        'duration_s': 1.579,
        'licence': 'CC0',
        'source': 'https://freesound.org/people/creator_GT/sounds/733938',
    },
    'segments': [
        {'name': 'hook_case3', 'case': 3, 'src_start': 195, 'raw_duration': 22},
        {'name': 'case1_main', 'case': 1, 'src_start': 40, 'raw_duration': 260},
        {'name': 'transition1', 'case': 1, 'kind': 'transition',
         'source_clip': 'case2_setup', 'source_offset': 0},
        {'name': 'case2_setup', 'case': 2, 'src_start': 90, 'raw_duration': 40},
        {'name': 'case2_main', 'case': 2, 'src_start': 360, 'raw_duration': 190},
        {'name': 'transition2', 'case': 2, 'kind': 'transition',
         'source_clip': 'case3_main', 'source_offset': 25},
        {'name': 'case3_main', 'case': 3, 'src_start': 65, 'raw_duration': 210},
        {'name': 'transition3', 'case': 3, 'kind': 'transition',
         'source_clip': 'case4_main', 'source_offset': 0},
        {'name': 'case4_main', 'case': 4, 'src_start': 60, 'raw_duration': 225},
        {'name': 'case4_custody', 'case': 4, 'src_start': 1320, 'raw_duration': 20},
        {'name': 'transition4', 'case': 4, 'kind': 'transition',
         'source_clip': 'case5_main', 'source_offset': 0},
        {'name': 'case5_main', 'case': 5, 'src_start': 2040, 'raw_duration': 240},
        {'name': 'final', 'case': 5, 'kind': 'final',
         'source_clip': 'case1_main', 'source_offset': 100, 'raw_duration': 20},
    ],
    # Exact source deletions: case3 clip 6.3..24.5 and 199.5..210;
    # case4 baked-in stills reduced below 2s; case1 ends at source 04:30.
    'cuts': {
        'case1_main': [(230, 260)],
        'case3_main': [(6, 25), (199, 210)],
        'case4_main': [(43.1, 48.8), (193.4, 198.7)],
        'case4_custody': [(2.6333333333, 2.8)],
    },
    'final_montage': [
        {'name': 'final_corn', 'case': 1, 'clip': 'case1_main', 'src_start': 140, 'offset': 100},
        {'name': 'final_dust3', 'case': 3, 'clip': 'case3_main', 'src_start': 245, 'offset': 180},
        {'name': 'final_dust4', 'case': 4, 'clip': 'case4_main', 'src_start': 110, 'offset': 50},
        {'name': 'final_field', 'case': 5, 'clip': 'case5_main', 'src_start': 2238, 'offset': 198},
        {'name': 'final_endscreen', 'case': 4, 'clip': 'case4_main', 'src_start': 120,
         'offset': 60, 'end_screen': True},
    ],
    'reported_blocks': [11, 21, 22, 32, 33, 42, 56, 57],
    'video01_replay': True,
}


def resolve_project(raw):
    p = Path(raw).expanduser()
    if not p.is_dir():
        raise engine.StudioError(f'project folder not found: {p}')
    p = p.resolve()
    if (p / 'script.md').exists():
        return p
    if p.name.lower() == 'edit' and (p.parent / 'script.md').exists():
        return p.parent
    raise engine.StudioError(f'{p} is not a video project (needs script.md; the video-01 '
                             f'layout is script.md + clips/ + audio/vo/)')


def load_plan(root):
    plan_file = root / 'edit' / 'project_plan.json'
    if plan_file.exists():
        plan = engine.read_json(plan_file)
        if not isinstance(plan, dict) or not plan.get('segments'):
            raise engine.StudioError(f'{plan_file}: needs a "segments" list')
        return plan
    has_video01 = (root / 'clips' / 'case1_main.mp4').exists()
    if not has_video01:
        raise engine.StudioError(f'{root}: no edit/project_plan.json and no video-01 clips; '
                                 f'add a project plan before building this project')
    return copy.deepcopy(VIDEO01_PLAN)


def slugify(name):
    return re.sub(r'[^A-Za-z0-9._-]+', '_', name).strip('_') or 'project'


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

    ap = argparse.ArgumentParser(description='Chase Studio template-driven build')
    ap.add_argument('project', help='video folder (contains script.md, clips/, audio/vo/)')
    ap.add_argument('--template', default='T01', help='template id, e.g. T01 or T03 (default T01)')
    ap.add_argument('--plan-only', action='store_true', help='print the timeline, render nothing')
    ap.add_argument('--still', default=None, help='comma-separated timeline seconds for one PNG each')
    ap.add_argument('--sample', type=float, default=0.0, help='render a short N-second GPU sample clip (e.g. 26)')
    ap.add_argument('--full', action='store_true', help='full render (preview approval required)')
    ap.add_argument('--out', default=None, help='output folder (default studio/runs/<slug>/<T>)')
    ap.add_argument('--list-templates', action='store_true', help='list templates and exit')
    ap.add_argument('--fast', action='store_true', help='preflight + final blackdetect skip (render tez)')
    args = ap.parse_args(argv)

    if args.list_templates:
        for p in engine.template_dirs():
            tpl = engine.load_template(p.name)
            print(f'{tpl["id"]:<4} {tpl["name"]:<16} {tpl["label"]}')
        return 0

    root = resolve_project(args.project)
    tpl = engine.load_template(args.template)
    plan = load_plan(root)
    run_dir = Path(args.out) if args.out else engine.STUDIO_DIR / 'runs' / slugify(root.name) / tpl['id']
    run_dir.mkdir(parents=True, exist_ok=True)

    tl = engine.assemble_timeline(root, plan, tpl)
    slots = engine.resolve_slots(root, tpl)
    tl['data_slots'] = {k: {kk: vv for kk, vv in v.items() if kk != 'data'} for k, v in slots.items()}
    engine.write_json(run_dir / f'timeline_{tpl["id"]}.json', tl)

    if args.plan_only:
        report = engine.plan_report(tl, tpl, slots, root)
        (run_dir / f'plan_{tpl["id"]}.txt').write_text(report + '\n', encoding='utf-8')
        print(report)
        if engine.FONT_FALLBACKS:
            print('FONT FALLBACK: ' + ', '.join(sorted(engine.FONT_FALLBACKS)))
        return 0

    if args.still:
        times = [float(x) for x in str(args.still).split(',') if x.strip()]
        slots['_plates'] = engine.slot_plates(tpl, slots, run_dir)
        for t in times:
            dest = engine.render_still(tl, t, tpl, run_dir, slots)
            print(f'STILL {t:.3f}s -> {dest}')
        if engine.FONT_FALLBACKS:
            print('FONT FALLBACK: ' + ', '.join(sorted(engine.FONT_FALLBACKS)))
        return 0

    # render path: preview (90 s) unless --full
    ci_path = root / 'case_info.json'
    if ci_path.exists():
        tl['case_info'] = json.loads(ci_path.read_text(encoding='utf-8'))
    sfx_file = (plan.get('sfx') or {}).get('file')
    tl['sfx_gain_db'] = engine.sfx_gain(root, tpl, sfx_file) if sfx_file else -14.0
    engine.write_json(run_dir / f'timeline_{tpl["id"]}.json', tl)

    engine.require_gpu()
    import time as _t
    _t0 = _t.time()
    if not getattr(args, 'fast', False):
        engine.picture_check(tl, tpl, run_dir)
        print(f'TIME preflight {_t.time()-_t0:.1f}s', flush=True)
    limit = tl['duration'] if args.full else (args.sample if args.sample > 0 else 90.0)
    out = run_dir / ('full.mp4' if args.full else ('sample.mp4' if args.sample > 0 else 'preview.mp4'))
    slots['_plates'] = engine.slot_plates(tpl, slots, run_dir)
    _t1 = _t.time()
    chunks = engine.render_segments(tl, limit, tpl, run_dir, slots)
    print(f'TIME segments {_t.time()-_t1:.1f}s', flush=True)
    if not chunks:
        raise engine.StudioError('no segment was rendered')

    concat = run_dir / 'concat.txt'
    concat.write_text('\n'.join("file '" + Path(c).as_posix() + "'" for c in chunks) + '\n',
                      encoding='utf-8')
    premaster = run_dir / 'premaster.mkv'
    engine.run(['ffmpeg', '-hide_banner', '-y', '-loglevel', 'warning', '-f', 'concat', '-safe', '0',
                '-i', concat, '-t', f'{limit:.6f}', '-c', 'copy', premaster],
               run_dir / 'concat.log')
    _t2 = _t.time()
    engine.master(premaster, out, tl, tpl, run_dir)
    print(f'TIME master {_t.time()-_t2:.1f}s', flush=True)
    _t3 = _t.time()
    engine.final_qa(out, tl, tpl, run_dir, skip_blackfreeze=getattr(args, 'fast', False))
    print(f'TIME qa {_t.time()-_t3:.1f}s | TOTAL {_t.time()-_t0:.1f}s', flush=True)
    print(f'DONE {out}')
    if not args.full:
        print('Preview only. Re-run with --full only after owner preview approval.')
    if engine.FONT_FALLBACKS:
        print('FONT FALLBACK: ' + ', '.join(sorted(engine.FONT_FALLBACKS)))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except engine.StudioError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
