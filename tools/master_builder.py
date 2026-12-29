#!/usr/bin/env python3
"""master_builder.py — 100% Portable 10/10 Master Viral Benchmark Builder for Chase Studio.

Usage:
    python -X utf8 tools/master_builder.py <spec.json>
"""
import hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'studio'))
import chlib as C
import voice as V
import engine as E

FFMPEG = C.FFMPEG
FFPROBE = C.FFPROBE
HOOK_BED_SFX = C.sfx_path('truck-car_0009_car_pass_02.wav', r'D:\SFX Library\sounds\truck-car\truck-car_0009_car_pass_02.wav')
HOOK_STING_SFX = C.sfx_path('whoosh_0004_whoosh_04_swoosh_06.mp3', r'D:\SFX Library\sounds\whoosh\whoosh_0004_whoosh_04_swoosh_06.mp3')

NVENC = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-rc', 'vbr', '-cq', '20',
         '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
         '-color_trc', 'bt709', '-color_range', 'tv', '-r', '30']
CPU_ENC = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '20',
           '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
           '-color_trc', 'bt709', '-color_range', 'tv', '-r', '30']
AAC = ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2']


def fmt_ts(sec):
    s = max(0, int(float(sec)))
    return f'{s // 60}:{s % 60:02d}'


_HAS_NVENC = None
def has_nvenc():
    global _HAS_NVENC
    if _HAS_NVENC is None:
        try:
            r = subprocess.run([FFMPEG, '-hide_banner', '-encoders'], capture_output=True, text=True, timeout=10)
            _HAS_NVENC = ('h264_nvenc' in (r.stdout or ''))
        except Exception:
            _HAS_NVENC = False
    return _HAS_NVENC


def probe_dur(p):
    r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', str(p)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def run_ff(cmd):
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError(f'FFMPEG FAIL:\n{(r.stderr or r.stdout)[-1000:]}')


def probe_wh(p):
    r = subprocess.run([FFPROBE, '-v', 'error', '-select_streams', 'v:0',
                        '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', str(p)],
                       capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split('x')
    return int(w), int(h)


def build_story_clip(full_dir, acts, out_mp4, work_dir, case_num):
    parts = []
    wh_cache = {}
    for ai, act in enumerate(acts):
        raw_fn, ax, ay, spd = act[0], float(act[1]), float(act[2]), float(act[3])
        raw_mp4 = full_dir / raw_fn
        if raw_fn not in wh_cache:
            wh_cache[raw_fn] = probe_wh(raw_mp4)
        sw, sh = wh_cache[raw_fn]
        raw_d = max(8.0, ay - ax)
        adur = raw_d / spd
        ap = work_dir / f'c{case_num}_a{ai}.mp4'
        pts_expr = f'(PTS-STARTPTS)/{spd:.3f}' if abs(spd - 1.0) > 0.01 else 'PTS-STARTPTS'
        af = f'asetpts=PTS-STARTPTS,atempo={spd:.3f}' if abs(spd - 1.0) > 0.01 else 'asetpts=PTS-STARTPTS'
        if ai > 0:
            af += ',afade=t=in:st=0:d=0.15'
        if ai < len(acts) - 1:
            af += f',afade=t=out:st={max(0.5, adur - 0.15):.2f}:d=0.15'
        is_16_9 = (sh > 0 and abs((sw / sh) - (16.0 / 9.0)) < 0.03)
        cmd_gpu = None
        if has_nvenc() and is_16_9:
            vf_gpu = f'setpts={pts_expr},scale_cuda=format=nv12' if (sw == 1920 and sh == 1080) else f'setpts={pts_expr},scale_cuda=1920:1080:format=nv12'
            nv_gpu = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-rc', 'vbr', '-cq', '20',
                      '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-r', '30']
            cmd_gpu = [FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y',
                       '-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda',
                       '-ss', f'{ax:.2f}', '-i', str(raw_mp4), '-t', f'{raw_d:.2f}',
                       '-vf', vf_gpu, '-af', af, '-avoid_negative_ts', 'make_zero',
                       *nv_gpu, *AAC, str(ap)]
        try:
            if cmd_gpu is None:
                raise RuntimeError('fallback')
            run_ff(cmd_gpu)
        except Exception:
            vf = (f'setpts={pts_expr},'
                  'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1')
            if has_nvenc():
                run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y', '-hwaccel', 'cuda',
                        '-ss', f'{ax:.2f}', '-i', str(raw_mp4), '-t', f'{raw_d:.2f}',
                        '-vf', vf, '-af', af, '-avoid_negative_ts', 'make_zero',
                        *NVENC, *AAC, str(ap)])
            else:
                run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y',
                        '-ss', f'{ax:.2f}', '-i', str(raw_mp4), '-t', f'{raw_d:.2f}',
                        '-vf', vf, '-af', af, '-avoid_negative_ts', 'make_zero',
                        *CPU_ENC, *AAC, str(ap)])
        parts.append(ap)
    cat = work_dir / f'c{case_num}_cat.txt'
    cat.write_text('\n'.join(f"file '{p.as_posix()}'" for p in parts) + '\n', encoding='utf-8')
    run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y', '-f', 'concat', '-safe', '0',
            '-i', str(cat), '-c', 'copy', str(out_mp4)])
    for p in parts + [cat]:
        p.unlink(missing_ok=True)
    return probe_dur(out_mp4)


def detect_cuts(clip_path):
    r = None
    if has_nvenc():
        r = subprocess.run([FFMPEG, '-hide_banner', '-nostats', '-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda',
                            '-i', str(clip_path),
                            '-vf', 'scale_cuda=320:180:format=nv12,hwdownload,format=nv12,blackdetect=d=0.09:pix_th=0.11,freezedetect=n=0.006:d=1.5',
                            '-an', '-f', 'null', '-'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r is None or r.returncode != 0:
        hw = ['-hwaccel', 'cuda'] if has_nvenc() else []
        r = subprocess.run([FFMPEG, '-hide_banner', '-nostats', *hw, '-i', str(clip_path),
                            '-vf', 'scale=320:180,blackdetect=d=0.09:pix_th=0.11,freezedetect=n=0.006:d=1.5', '-an', '-f', 'null', '-'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
    cuts, f_st = [], None
    for ln in r.stderr.splitlines():
        m = re.search(r'black_start:([\d.]+)\s+black_end:([\d.]+)', ln)
        if m:
            cuts.append([max(0.0, float(m.group(1)) - 0.15), float(m.group(2)) + 0.15])
        m2 = re.search(r'freeze_start:\s*([\d.]+)', ln)
        if m2:
            f_st = float(m2.group(1))
        m3 = re.search(r'freeze_end:\s*([\d.]+)', ln)
        if m3 and f_st is not None:
            cuts.append([max(0.0, f_st - 0.15), float(m3.group(1)) + 0.15])
            f_st = None
    if f_st is not None:
        cuts.append([max(0.0, f_st - 0.15), probe_dur(clip_path) + 0.5])
    cuts.sort()
    merged = []
    for a, b in cuts:
        if merged and a <= merged[-1][1] + 0.40:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([round(a, 2), round(b, 2)])
    return merged


def main():
    spec_path = Path(sys.argv[1])
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    tag = spec['tag']
    tpl_id = spec['template']
    voice_id = spec['voice_id']
    voice_name = spec['voice_name']
    voice_speed = str(spec.get('voice_speed', '1.2'))
    full_dir = Path(spec['full_dir'])
    dest_dir = Path(spec['dest_dir'])
    staging = Path(C.STAGING_DIR)
    staging.mkdir(parents=True, exist_ok=True)
    rb = staging / f'_rb_{tag}'
    vo_cache = staging / f'_{tag}_master_vo_cache'
    cases = spec['cases']
    script_blocks = spec['script_blocks']

    if not (rb / 'clips' / f'case{len(cases)}_main.mp4').exists():
        if rb.exists():
            shutil.rmtree(rb, ignore_errors=True)
        (rb / 'clips').mkdir(parents=True)
        (rb / 'audio' / 'vo').mkdir(parents=True)
        (rb / 'edit').mkdir(parents=True)
    vo_cache.mkdir(parents=True, exist_ok=True)

    print(f'=== STEP 1 [{tag}]: Cutting {len(cases)} Continuous-Capture + 1.3x-Ramped Stories ===', flush=True)
    clip_durs, auto_cuts = {}, {}
    for c in cases:
        cnum = int(c['num'])
        out_p = rb / 'clips' / f'case{cnum}_main.mp4'
        if out_p.exists() and out_p.stat().st_size > 15_000_000:
            d = probe_dur(out_p)
            print(f'  [REUSE] Case {cnum} -> {d:.1f}s', flush=True)
        else:
            d = build_story_clip(full_dir, c['acts'], out_p, rb / 'clips', cnum)
            print(f'  Case {cnum} -> {d:.1f}s ({len(c["acts"])} acts)', flush=True)
        clip_durs[cnum] = d
        c_list = detect_cuts(out_p)
        if c_list:
            auto_cuts[f'case{cnum}_main'] = c_list
            print(f'    auto-snipped source black/freeze in case{cnum}_main: {c_list}', flush=True)

    vcfg = V.cfg()
    has_ai33 = bool(vcfg.get('AI33_KEY') or vcfg.get('AI33_API_KEY'))
    use_edge = (spec.get('voice_provider', '').lower() == 'edge') or (not has_ai33)
    provider_label = 'edge-tts (free)' if use_edge else f'ai33 ({voice_speed})'
    print(f'=== STEP 2 [{tag}]: Generating {voice_name} VOs ({len(script_blocks)} blocks, {provider_label}) ===', flush=True)
    manifest = []
    for idx, blk in enumerate(script_blocks):
        sec_t, case_n, cue_s, text = blk[0], int(blk[1]), blk[2], blk[3]
        mp3 = rb / 'audio' / 'vo' / f'{idx:02d}.mp3'
        thash = hashlib.md5((('edge' if use_edge else voice_id) + '|' + text).encode('utf-8')).hexdigest()[:8]
        cached = vo_cache / f'{idx:02d}_{thash}.mp3'
        if cached.exists() and cached.stat().st_size > 8_000:
            shutil.copy2(cached, mp3)
            dur = probe_dur(mp3)
            print(f'  [CACHE] {idx:02d}.mp3 ({dur:.2f}s)', flush=True)
        else:
            for att in range(14):
                try:
                    if use_edge:
                        V.edge_tts(text, str(mp3))
                    else:
                        V.ai33_tts(text, str(mp3), voice_id, voice_speed)
                    if mp3.stat().st_size < 6_000:
                        raise RuntimeError('tiny mp3')
                    shutil.copy2(mp3, cached)
                    dur = probe_dur(mp3)
                    print(f'  [{"EDGE " if use_edge else "AI33 "}] {idx:02d}.mp3 ({dur:.2f}s) | {text[:60]}', flush=True)
                    if not use_edge:
                        time.sleep(1.5)
                    break
                except Exception as ex:
                    wait_s = min(30, 5 + att * 4)
                    print(f'   retry {att+1}/14 on {idx:02d} (wait {wait_s}s): {ex}', flush=True)
                    time.sleep(wait_s)
            else:
                raise RuntimeError(f'VO failed on block {idx}')
        manifest.append({
            'i': idx, 'n': idx, 'file': f'{idx:02d}.mp3',
            'dur': round(dur, 3), 'text': text,
            'words': len(re.findall(r"[A-Za-z0-9']+", text)),
        })
    (rb / 'audio' / 'vo' / 'manifest.json').write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )

    md = [f"# {spec['channel_name'].upper()} — {spec['titles'][0]} (Master Viral Benchmark)", '',
          '## Narration and play windows', '']
    cur_sec = None
    for idx, blk in enumerate(script_blocks):
        sec_t, case_n, cue_s, text = blk[0], int(blk[1]), blk[2], blk[3]
        if sec_t != cur_sec:
            md += [f'### {sec_t}', '']
            cur_sec = sec_t
        if not sec_t.startswith('Cold'):
            mm, ss = [int(x) for x in cue_s.split(':')]
            c_sec = mm * 60 + ss
            cut_sum = sum(b - a for a, b in auto_cuts.get(f'case{case_n}_main', []))
            max_start = max(2, int(clip_durs[case_n] - cut_sum - manifest[idx]['dur'] - 2.5))
            if c_sec > max_start:
                c_sec = max_start
                cue_s = f'{c_sec // 60}:{c_sec % 60:02d}'
        md += [f'[CASE {case_n} | src {cue_s}]', '', text, '']
    (rb / 'script.md').write_text('\n'.join(md) + '\n', encoding='utf-8')

    hook_vo_dur = manifest[0]['dur']
    hook_dur = max(14.0, round(hook_vo_dur + 0.75, 2))
    h1 = round(hook_dur / 3.0, 2)
    h3 = round(hook_dur - 2 * h1, 2)

    def safe_non_cut_off(base_off, need_d, cnum):
        cuts = auto_cuts.get(f'case{cnum}_main', [])
        cd = clip_durs[cnum]
        off = min(max(1.0, float(base_off)), max(1.0, cd - need_d - 2.0))
        for _ in range(30):
            hit = False
            for a, b in cuts:
                if off < b + 0.5 and off + need_d > a - 0.5:
                    off = b + 1.0
                    hit = True
                    break
            if not hit:
                break
        if off + need_d > cd - 1.0:
            off = max(1.0, cd - need_d - 2.0)
        return round(off, 2)

    hooks = spec['hooks']
    segments = []
    for hi, (hc, hoff) in enumerate(hooks, 1):
        hd = h3 if hi == 3 else h1
        safe_off = safe_non_cut_off(hoff, hd, int(hc))
        segments.append({
            'name': f'hook_{hi}', 'kind': 'hook', 'case': int(hc),
            'source_clip': f'case{int(hc)}_main',
            'source_offset': safe_off, 'src_start': safe_off,
            'raw_duration': hd, 'hook': True, 'mute_source': True,
        })

    chapters_map, channels_map = {}, {}
    for c in cases:
        cnum = int(c['num'])
        raw_d = round(clip_durs[cnum] - 0.5, 1)
        segments.append({'name': f'case{cnum}_main', 'case': cnum, 'src_start': 0, 'raw_duration': raw_d})
        chapters_map[str(cnum)] = c['card']
        channels_map[str(cnum)] = c['credit']
    segments.append({'name': 'final', 'case': len(cases), 'kind': 'final',
                     'source_clip': f'case{len(cases)}_main', 'source_offset': 10, 'raw_duration': 20})
    montage = []
    for c in cases:
        i = int(c['num'])
        md_s = 10.0 if i == len(cases) else 2.5
        moff = safe_non_cut_off(c.get('climax_off', 20), md_s, i)
        montage.append({
            'name': f'montage{i}', 'case': i, 'clip': f'case{i}_main',
            'src_start': moff, 'offset': moff, 'end_screen': i == len(cases)
        })

    proj_plan = {
        'channels': channels_map,
        'chapters': chapters_map,
        'segments': segments,
        'cuts': auto_cuts,
        'final_montage': montage,
        'later_segments': [],
        'reported_blocks': [],
        'end_text': spec.get('end_text', spec['channel_name'].upper() + ' DEBRIEF'),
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

    print(f'=== STEP 3 [{tag}]: Rendering natively on {tpl_id} (GPU NVENC) ===', flush=True)
    r = subprocess.run([sys.executable, str(ROOT / 'studio' / 'build.py'),
                        str(rb), '--template', tpl_id, '--full'])
    if r.returncode != 0:
        raise SystemExit(r.returncode)

    built_mp4 = ROOT / 'studio' / 'runs' / f'rb_{tag}' / tpl_id / 'full.mp4'
    tl = json.loads((built_mp4.parent / 'timeline_measured.json').read_text(encoding='utf-8'))

    info = E.probe(str(built_mp4))
    vs = next(s for s in info['streams'] if s['codec_type'] == 'video')
    as_ = next(s for s in info['streams'] if s['codec_type'] == 'audio')
    vd, ad = float(vs['duration']), float(as_['duration'])
    print(f'PROBE [{tag}]: {vs["width"]}x{vs["height"]} {vs["pix_fmt"]} | vdur={vd:.2f} adur={ad:.2f} diff={vd-ad:+.2f}s', flush=True)
    if (vs['width'], vs['height']) != (1920, 1080) or abs(vd - ad) > 0.3:
        raise RuntimeError('A/V sync or 1080p QC failed!')

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / 'final.mp4'
    tmp = dest_dir / 'final_master_tmp.mp4'
    shutil.copy2(built_mp4, tmp)
    bak = dest_dir / 'final_old_bak.mp4'
    if bak.exists(): bak.unlink()
    if dest.exists(): dest.rename(bak)
    tmp.rename(dest)
    if bak.exists(): bak.unlink()

    # Sync newly used YouTube IDs into library/used.json (supports both list and dict schemas)
    try:
        ujson = Path(C.USED)
        udata = json.loads(ujson.read_text(encoding='utf-8')) if ujson.exists() else []
        if isinstance(udata, list):
            seen = set(udata)
            for c in cases:
                m_id = re.search(r'v=([A-Za-z0-9_-]{11})', c.get('url', ''))
                if m_id and m_id.group(1) not in seen:
                    udata.append(m_id.group(1))
                    seen.add(m_id.group(1))
            ujson.write_text(json.dumps(udata, indent=2) + '\n', encoding='utf-8')
        elif isinstance(udata, dict):
            for c in cases:
                m_id = re.search(r'v=([A-Za-z0-9_-]{11})', c.get('url', ''))
                if m_id:
                    udata[m_id.group(1)] = f'{tag}_case{c["num"]}'
            ujson.write_text(json.dumps(udata, indent=2) + '\n', encoding='utf-8')
    except Exception as ex:
        print(f'  WARN used.json sync: {ex}', flush=True)

    tl_ch = {c['label']: float(c['time']) for c in tl.get('chapters', [])}
    outro_ts = tl_ch.get('Final comparison / end screen', vd - 20.0)
    chap_lines = ['0:00  Coming Up — Hook Montage']
    credit_blocks = []
    for c in cases:
        cnum = int(c['num'])
        chap_lines.append(f"{fmt_ts(tl_ch[f'Case {cnum}']):<5} Case {cnum} - {c['desc']}")
        credit_blocks.append(
            f"**CASE {cnum} — {c['desc'].split(':')[0]}**\n"
            f"Agency: {c['agency']}\n"
            f"Incident date: {c['date']}\n"
            f"Source channel: {c['credit']}\n"
            f"Original footage: {c['url']}\n"
        )
    chap_lines.append(f"{fmt_ts(outro_ts):<5} Final Recap")

    title_lines = '\n'.join(
        f"{i}. **{t}** ← #1" if i == 1 else f"{i}. {t}"
        for i, t in enumerate(spec['titles'], 1)
    )
    meta_md = f"""# METADATA — {spec['meta_header']} (Master Viral Benchmark Edition)

**Final:** {fmt_ts(vd)} · 1080p30 · {len(cases)} Complete Continuous-Capture Stories (1.3x cruising ramps + Typewriter Case Cards + Smooth Sidechain Audio + End Charges Beat) · {tpl_id} · -14 LUFS
**Lane:** {spec['lane']} · **Voice:** {voice_name} ({provider_label})

---

## 1. Titles (pick one)

{title_lines}

## 2. Description

{spec['description']}

Real footage, credited below. Charges are allegations; every accused person is presumed innocent unless and until proven guilty in court.

**CHAPTERS**

```
{chr(10).join(chap_lines)}
```

{chr(10).join(credit_blocks)}
Original narration, analysis and editing by {spec['channel_name']}.
"""
    (dest_dir / 'metadata.md').write_text(meta_md, encoding='utf-8')

    sr = subprocess.run([FFMPEG, '-hide_banner', '-nostats', '-vn', '-i', str(dest),
                         '-af', 'silencedetect=n=-38dB:d=1.2', '-f', 'null', '-'],
                        capture_output=True, text=True, encoding='utf-8', errors='replace')
    sil_lines = [ln.strip() for ln in sr.stderr.splitlines() if 'silence_end' in ln]
    print(f'\n=== [{tag}] AUDIO SILENCE FORENSIC (-38dB / 1.2s): {len(sil_lines)} span(s) ===', flush=True)
    for sl in sil_lines:
        print(' ', sl, flush=True)

    qc_out = staging / f'_{tag}_master_qc.jpg'
    qc_tmp = staging / f'_{tag}_qc_tmp'
    qc_tmp.mkdir(parents=True, exist_ok=True)
    pts = []
    for c in cases:
        cnum = int(c['num'])
        t0 = tl_ch[f'Case {cnum}']
        t_next = tl_ch[f'Case {cnum+1}'] if cnum < len(cases) else outro_ts
        coff = float(c.get('climax_off', (t_next - t0) * 0.55))
        pts.append((f'C{cnum}_TW', t0 + 1.85))
        pts.append((f'C{cnum}_CLIMAX', min(t_next - 10.0, t0 + coff)))
        pts.append((f'C{cnum}_END', max(t0 + 10.0, t_next - 12.0)))
    tiles = []
    for lab, t in pts:
        t_c = min(vd - 2.0, t)
        jpg = qc_tmp / f'{lab}.jpg'
        run_ff([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{t_c:.2f}',
                '-i', str(dest), '-frames:v', '1', '-q:v', '4', str(jpg)])
        im = Image.open(jpg).resize((480, 270))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 210, 28], fill=(0, 0, 0))
        d.text((8, 6), f'{lab} ({int(t_c)//60}:{int(t_c)%60:02d})', fill=(255, 220, 0))
        tiles.append(im)
    sheet = Image.new('RGB', (480 * 3, 270 * len(cases)), (0, 0, 0))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % 3) * 480, (i // 3) * 270))
    sheet.save(qc_out, quality=88)

    try:
        from faster_whisper import WhisperModel
        m = WhisperModel('tiny.en', device='cpu', compute_type='int8', cpu_threads=4)
        w_checks = [('HOOK+C1', 0.0, 27.0)] + [(f'C{i}_INTRO', tl_ch[f'Case {i}'], 10.0) for i in range(2, len(cases) + 1)]
        for wtag, st, dur in w_checks:
            wav = qc_tmp / f'{wtag}.wav'
            run_ff([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{st:.2f}',
                    '-i', str(dest), '-t', f'{dur:.1f}', '-vn', '-ar', '16000', '-ac', '1', str(wav)])
            segs, _ = m.transcribe(str(wav), beam_size=1, vad_filter=True)
            print(f'\n=== [{tag}] WHISPER {wtag} ===', flush=True)
            for s in segs:
                print(f'  {st+s.start:6.1f}-{st+s.end:6.1f} | {s.text.strip()}', flush=True)
    except ImportError:
        print('\n  [INFO] faster-whisper not installed — skipping Whisper check (pip install faster-whisper to enable).', flush=True)

    # Clean up heavy build artifacts + raw downloads automatically
    shutil.rmtree(built_mp4.parent.parent, ignore_errors=True)
    shutil.rmtree(qc_tmp, ignore_errors=True)
    shutil.rmtree(rb, ignore_errors=True)
    shutil.rmtree(vo_cache, ignore_errors=True)
    if spec.get('clean_full_dir', True):
        shutil.rmtree(full_dir, ignore_errors=True)
    print(f'\n[{tag}] MASTER DONE! {dest} ({dest.stat().st_size/1e6:.1f} MB) | QC: {qc_out}', flush=True)


if __name__ == '__main__':
    main()
