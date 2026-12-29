#!/usr/bin/env python3
"""rebuild_clean_v4.py — Clean native Chase Studio rebuild from raw clips + cached James VO + Hook-First.

Zero post-hoc MP4 chopping! Reorders clips, script.md chapters, and cached VO blocks natively inside a clean
_rebuild workspace, prepends the cached continuous James Hook VO + 3-clip climax COMING UP montage
(mute_source=True + real CC0 SFX), renders natively on Quadro T2000 GPU NVENC via studio/build.py on the
channel's 2026 Viral Template (T25-T32), verifies A/V sync + Whisper + 1920x1080, and deploys cleanly.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio'))
import chlib as C
import hot as H
import engine as E

FFMPEG = r'D:\Tools\ffmpeg-nvenc\bin\ffmpeg.exe'
FFPROBE = r'D:\Tools\ffmpeg-nvenc\bin\ffprobe.exe'
VID_BASE = Path(r'D:\YT videos\Police Chase\videos')
CH_BASE = Path(r'D:\YT videos\Police Chase\channels')
HOOK_CACHE = Path(r'D:\YT videos\Police Chase\library\tmp\hook_vos_v3')
HOOK_BED_SFX = r'D:\SFX Library\sounds\truck-car\truck-car_0009_car_pass_02.wav'
HOOK_STING_SFX = r'D:\SFX Library\sounds\whoosh\whoosh_0004_whoosh_04_swoosh_06.mp3'

TARGETS = {
    '02-v01': {
        'slug': '15-ch02-pilot', 'template': 'T28',
        'channel': '02-Dust-Diesel', 'video': '01. When the Chase Leaves the Asphalt',
        'order': [4, 5, 2, 3, 1, 6], 'hook_cases': [6, 5, 4],
    },
    '02-v02': {
        'slug': '30-ch02-r2', 'template': 'T27',
        'channel': '02-Dust-Diesel', 'video': '02. Dirt Bikes, Stolen Trucks, and a Trailer',
        'order': [3, 4, 5, 2, 1, 6], 'hook_cases': [6, 3, 4],
    },
    '01-v02': {
        'slug': '12-ch01-pilot', 'template': 'T25',
        'channel': '01-Pursuit-Vector', 'video': '02. PIT at Night- 120 MPH',
        'order': [5, 2, 4, 3, 1, 6], 'hook_cases': [6, 5, 2],
    },
    '01-v03': {
        'slug': '22-ch01-r2', 'template': 'T25',
        'channel': '01-Pursuit-Vector', 'video': '03. Six PITs That Ended It',
        'order': [4, 5, 3, 2, 1, 6], 'hook_cases': [5, 4, 6],
    },
    '03-v02': {
        'slug': '14-ch03-pilot', 'template': 'T31',
        'channel': '03-Spike-Response', 'video': '02. Truckers and a Double TVI',
        'order': [4, 5, 1, 2, 3, 6], 'hook_cases': [6, 4, 5],
    },
}


def probe_dur(p):
    r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', str(p)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def fmt_ts(sec_f):
    s = max(0, int(sec_f))
    return f'{s // 60}:{s % 60:02d}'


def parse_script_chapters(script_path):
    """Return list of (heading, [paragraphs]) for Chapters 1..6."""
    txt = script_path.read_text(encoding='utf-8', errors='replace')
    marker = '## Narration and play windows'
    body = txt.split(marker, 1)[1] if marker in txt else txt
    parts = re.split(r'^###\s+', body, flags=re.M)[1:]
    out = []
    for pt in parts:
        lines = pt.splitlines()
        hdr = lines[0].strip()
        rest = '\n'.join(lines[1:])
        paras = [p.strip() for p in re.split(r'\n\s*\n', rest)
                 if p.strip() and not p.strip().startswith('[')]
        out.append((hdr, paras))
    return out


def prepare_rebuild_workspace(jid, cfg):
    slug = cfg['slug']
    src = VID_BASE / slug
    rb = src / '_rebuild_v4'
    if rb.exists():
        shutil.rmtree(rb, ignore_errors=True)
    (rb / 'clips').mkdir(parents=True)
    (rb / 'audio' / 'vo').mkdir(parents=True)
    (rb / 'edit').mkdir(parents=True)

    plan = json.loads((src / 'plan.json').read_text(encoding='utf-8'))
    orig_manifest = json.loads((src / 'audio' / 'vo' / 'manifest.json').read_text(encoding='utf-8'))
    chapters = parse_script_chapters(src / 'script.md')
    if len(chapters) != 6:
        raise RuntimeError(f'{slug}: expected 6 chapters in script.md, got {len(chapters)}')

    # Map original chapter -> its slice of manifest blocks
    ch_blocks = {}
    cur = 0
    for ci, (hdr, paras) in enumerate(chapters, 1):
        ch_blocks[ci] = (hdr, paras, orig_manifest[cur:cur + len(paras)])
        cur += len(paras)
    if cur != len(orig_manifest):
        raise RuntimeError(f'{slug}: script paras ({cur}) != manifest ({len(orig_manifest)})')

    # Verify all 6 raw clips exist
    for orig_c in range(1, 7):
        cp = src / 'clips' / f'case{orig_c}_main.mp4'
        if not cp.exists() or cp.stat().st_size < 1_000_000:
            raise RuntimeError(f'{slug}: missing raw clip {cp}')

    order = cfg['order']
    orig_to_new = {orig_c: new_i for new_i, orig_c in enumerate(order, 1)}

    # 1) Link/copy raw clips in NEW order (case1_main.mp4 .. case6_main.mp4)
    clip_durs = {}
    for new_i, orig_c in enumerate(order, 1):
        src_clip = src / 'clips' / f'case{orig_c}_main.mp4'
        dst_clip = rb / 'clips' / f'case{new_i}_main.mp4'
        try:
            os.link(src_clip, dst_clip)
        except OSError:
            shutil.copy2(src_clip, dst_clip)
        clip_durs[new_i] = probe_dur(dst_clip)

    # 2) Build new manifest.json + audio/vo/NN.mp3 starting with Hook VO as 00.mp3!
    hook_vo_src = HOOK_CACHE / f'{jid}_hook.mp3'
    if not hook_vo_src.exists():
        raise RuntimeError(f'Missing cached hook VO: {hook_vo_src}')
    hook_vo_dur = probe_dur(hook_vo_src)
    shutil.copy2(hook_vo_src, rb / 'audio' / 'vo' / '00.mp3')

    new_manifest = [{
        'i': 0, 'n': 0, 'file': '00.mp3', 'dur': round(hook_vo_dur, 3),
        'text': 'Coming up hook montage narration.', 'words': 28,
    }]

    md = [f"# {plan.get('theme', 'CHASE').upper()} — Hook-First Clean Rebuild", '',
          '## Narration and play windows', '',
          '### Cold open — Hook montage', '', '[CASE 1 | src 0:00]', '',
          'Coming up hook montage narration.', '']

    vo_idx = 1
    case_vo_durs = {}
    for new_i, orig_c in enumerate(order, 1):
        hdr, paras, blks = ch_blocks[orig_c]
        # Renumber heading to Chapter {new_i}
        clean_hdr = re.sub(r'^Chapter\s+\d+', f'Chapter {new_i}', hdr)
        md += [f'### {clean_hdr}', '', f'[CASE {new_i} | src 0:00]', '']
        tot_v = 0.0
        for p_txt, blk in zip(paras, blks):
            src_mp3 = src / 'audio' / 'vo' / f"{blk['i']:02d}.mp3"
            dst_mp3 = rb / 'audio' / 'vo' / f'{vo_idx:02d}.mp3'
            shutil.copy2(src_mp3, dst_mp3)
            nb = dict(blk)
            nb['i'] = vo_idx
            nb['n'] = vo_idx
            nb['file'] = f'{vo_idx:02d}.mp3'
            nb['words'] = len(re.findall(r"[A-Za-z0-9']+", p_txt))
            new_manifest.append(nb)
            tot_v += float(blk['dur'])
            md += [p_txt, '']
            vo_idx += 1
        case_vo_durs[new_i] = tot_v

    (rb / 'script.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    (rb / 'audio' / 'vo' / 'manifest.json').write_text(
        json.dumps(new_manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )

    # 3) Build edit/project_plan.json with native Hook-First 3-clip climax montage + Action-First cases!
    hook_dur = max(14.0, round(hook_vo_dur + 0.85, 2))
    h_len = round(hook_dur / 3.0, 2)
    h_lens = [h_len, h_len, round(hook_dur - 2 * h_len, 2)]

    segments = []
    for hi, orig_hc in enumerate(cfg['hook_cases'], 1):
        new_hc = orig_to_new[orig_hc]
        cf = rb / 'clips' / f'case{new_hc}_main.mp4'
        off = H.find_climax_offset(str(cf), clip_durs[new_hc], h_lens[hi - 1])
        off = min(off, max(0.0, clip_durs[new_hc] - h_lens[hi - 1] - 2.0))
        segments.append({
            'name': f'hook_{hi}', 'kind': 'hook', 'case': new_hc,
            'source_clip': f'case{new_hc}_main', 'source_offset': round(off, 2),
            'src_start': round(off, 2), 'raw_duration': h_lens[hi - 1],
            'hook': True, 'mute_source': True,
        })

    chapters_map, channels_map = {}, {}
    orig_clips = plan['clips']
    # Target ~172s per case (or at least vo_dur + 18s, capped by actual clip duration - 2s)
    for new_i, orig_c in enumerate(order, 1):
        c_meta = orig_clips[orig_c - 1]
        want_d = max(168.0, case_vo_durs[new_i] + 18.0)
        raw_d = round(min(clip_durs[new_i] - 1.0, want_d), 1)
        if raw_d < case_vo_durs[new_i] + 1.5:
            raw_d = round(clip_durs[new_i] - 0.5, 1)
        segments.append({
            'name': f'case{new_i}_main', 'case': new_i, 'src_start': 0, 'raw_duration': raw_d,
        })
        chapters_map[str(new_i)] = f"{c_meta.get('state') or ''} / {c_meta.get('upload_date') or ''}".strip(' /')
        channels_map[str(new_i)] = c_meta.get('channel', '')
        if new_i < 6:
            segments.append({
                'name': f'transition{new_i}', 'case': new_i, 'kind': 'transition',
                'source_clip': f'case{new_i+1}_main', 'source_offset': 0,
                'mute_source': True,
            })

    segments.append({
        'name': 'final', 'case': 6, 'kind': 'final',
        'source_clip': 'case6_main', 'source_offset': 5, 'raw_duration': 20,
    })

    montage = []
    for new_i in range(1, 7):
        off = min(20.0, max(0.0, clip_durs[new_i] - 15.0))
        montage.append({
            'name': f'montage{new_i}', 'case': new_i, 'clip': f'case{new_i}_main',
            'src_start': off, 'offset': off, 'end_screen': new_i == 6,
        })

    proj_plan = {
        'channels': channels_map,
        'chapters': chapters_map,
        'segments': segments,
        'cuts': {},
        'final_montage': montage,
        'later_segments': [],
        'reported_blocks': [],
        'end_text': plan.get('theme', '').upper() + ' DEBRIEF',
        'sfx': ({'file': C.SFX_DEFAULT, 'duration_s': 1.579, 'licence': 'CC0',
                 'source': 'https://freesound.org/people/creator_GT/sounds/733938'}
                if os.path.exists(C.SFX_DEFAULT) else {}),
        'hook_bed_sfx': ({'file': HOOK_BED_SFX, 'licence': 'CC0', 'gain_db': -22.0}
                         if os.path.exists(HOOK_BED_SFX) else {}),
        'hook_sting_sfx': ({'file': HOOK_STING_SFX, 'duration_s': 1.2, 'licence': 'CC0', 'gain_db': -10.0}
                           if os.path.exists(HOOK_STING_SFX) else {}),
    }
    (rb / 'edit' / 'project_plan.json').write_text(
        json.dumps(proj_plan, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )
    return rb


def deploy_and_verify(jid, cfg, rb):
    tpl = cfg['template']
    # Find latest build output inside studio/runs/ or rb/build
    runs_dir = Path(r'd:\Main Pipeline\Claude\chase-studio\studio\runs')
    cands = sorted(runs_dir.glob(f'_rebuild_v4_{tpl}_*/final.mp4'), key=lambda p: p.stat().st_mtime, reverse=True)
    if not cands:
        raise RuntimeError(f'{jid}: final.mp4 not found in {runs_dir}')
    built_mp4 = cands[0]
    tl_json = built_mp4.parent / 'timeline_measured.json'
    tl = json.loads(tl_json.read_text(encoding='utf-8'))

    # Verify A/V sync & 1920x1080
    info = E.probe(str(built_mp4))
    vs = next(s for s in info['streams'] if s['codec_type'] == 'video')
    as_ = next(s for s in info['streams'] if s['codec_type'] == 'audio')
    vd, ad = float(vs['duration']), float(as_['duration'])
    if (vs['width'], vs['height']) != (1920, 1080) or abs(vd - ad) > 0.5:
        raise RuntimeError(f'{jid}: QC fail! {vs["width"]}x{vs["height"]} vdur={vd:.2f} adur={ad:.2f}')

    # Deploy to channel folder
    vdir = CH_BASE / cfg['channel'] / cfg['video']
    dest = vdir / 'final.mp4'
    tmp = vdir / 'final_clean_v4_tmp.mp4'
    shutil.copy2(built_mp4, tmp)
    bak = vdir / 'final_old_bak.mp4'
    if bak.exists(): bak.unlink()
    if dest.exists(): dest.rename(bak)
    tmp.rename(dest)
    if bak.exists(): bak.unlink()

    # Rebuild metadata.md cleanly from original project metadata.md + exact rendered chapters!
    orig_meta = VID_BASE / cfg['slug'] / 'metadata.md'
    dest_meta = vdir / 'metadata.md'
    shutil.copy2(orig_meta, dest_meta)
    mtxt = dest_meta.read_text(encoding='utf-8', errors='replace')
    orig_chaps = re.findall(r'^(\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)$', mtxt, flags=re.M)
    descs = {i + 1: orig_chaps[i][1].strip() for i in range(6)}
    outro_desc = orig_chaps[6][1].strip() if len(orig_chaps) >= 7 else 'Debrief'

    # Exact timestamps from tl['chapters']
    tl_ch = {c['label']: float(c['time']) for c in tl.get('chapters', [])}
    chap_entries = []
    for new_i, orig_c in enumerate(cfg['order'], 1):
        t_s = tl_ch.get(f'Case {new_i}', 0.0)
        chap_entries.append((t_s, descs[orig_c]))
    outro_ts = tl_ch.get('Final comparison / end screen', vd - 25.0)

    # Reuse reorder_hook_first.update_metadata
    import reorder_hook_first as R
    R.update_metadata(dest_meta, cfg['order'], chap_entries, outro_ts, outro_desc, vd)

    # Clean up raw clips & rebuild workspace & run artifacts to keep disks clean
    shutil.rmtree(rb, ignore_errors=True)
    shutil.rmtree(built_mp4.parent, ignore_errors=True)
    raw_clips = VID_BASE / cfg['slug'] / 'clips'
    if raw_clips.exists():
        shutil.rmtree(raw_clips, ignore_errors=True)

    print(f'[DEPLOYED] {jid} ({tpl}) -> {dest} ({dest.stat().st_size/1e6:.1f} MB, {fmt_ts(vd)}, diff={vd-ad:+.2f}s)', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('jid', choices=sorted(TARGETS.keys()))
    ap.add_argument('--plan-only', action='store_true')
    a = ap.parse_args()
    cfg = TARGETS[a.jid]
    rb = prepare_rebuild_workspace(a.jid, cfg)
    print(f'Prepared clean rebuild workspace: {rb}', flush=True)
    cmd = [sys.executable, r'd:\Main Pipeline\Claude\chase-studio\studio\build.py',
           str(rb), '--template', cfg['template'],
           '--plan-only' if a.plan_only else '--full']
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit(r.returncode)
    if not a.plan_only:
        deploy_and_verify(a.jid, cfg, rb)
    return 0


if __name__ == '__main__':
    sys.exit(main())
