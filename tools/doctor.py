#!/usr/bin/env python3
"""doctor — 1-command readiness check for Chase Studio on any new PC.

Usage:
  python -X utf8 tools/doctor.py
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import chlib as C
import voice as V


def check_cmd(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return r.returncode == 0, (r.stdout or r.stderr or '').strip().splitlines()[:2]
    except Exception as ex:
        return False, [str(ex)]


def main():
    print("=== CHASE STUDIO DOCTOR ===\n")
    ok_all = True

    # 1. Python
    py_ok = sys.version_info >= (3, 10)
    print(f"[{'OK  ' if py_ok else 'FAIL'}] Python: {sys.version.split()[0]} (need 3.10+)")
    ok_all &= py_ok

    # 2. Python packages
    for mod, pkg in [('PIL', 'pillow'), ('yt_dlp', 'yt-dlp'), ('faster_whisper', 'faster-whisper'), ('edge_tts', 'edge-tts')]:
        try:
            __import__(mod)
            print(f"[OK  ] Package: {pkg}")
        except ImportError:
            tag = 'WARN' if mod == 'faster_whisper' else 'FAIL'
            print(f"[{tag}] Package missing: {pkg}  -> pip install -r requirements.txt")
            if tag == 'FAIL':
                ok_all = False

    # 3. FFmpeg & GPU NVENC
    ff_ok, ff_lines = check_cmd([C.FFMPEG, '-version'])
    print(f"[{'OK  ' if ff_ok else 'FAIL'}] FFmpeg: {C.FFMPEG} ({ff_lines[0][:70] if ff_lines else 'missing'})")
    ok_all &= ff_ok
    if ff_ok:
        r = subprocess.run([C.FFMPEG, '-hide_banner', '-encoders'], capture_output=True, text=True, timeout=10)
        has_nv = 'h264_nvenc' in (r.stdout or '')
        has_qsv = 'h264_qsv' in (r.stdout or '')
        print(f"[{'OK  ' if has_nv else 'WARN'}] GPU Encoders: h264_nvenc={'YES' if has_nv else 'NO'} | h264_qsv={'YES' if has_qsv else 'NO'}")
        if not has_nv:
            print("       Note: studio/engine.py expects NVIDIA NVENC (h264_nvenc) for fast GPU rendering.")

    # 4. yt-dlp binary / module
    yt_ok, yt_lines = check_cmd([sys.executable, '-m', 'yt_dlp', '--version'])
    print(f"[{'OK  ' if yt_ok else 'FAIL'}] yt-dlp: {yt_lines[0] if yt_lines else 'missing'}")
    ok_all &= yt_ok

    # 5. Config & Voice
    vcfg = V.cfg()
    has_key = bool(vcfg.get('AI33_KEY') or vcfg.get('AI33_API_KEY'))
    print(f"[{'OK  ' if has_key else 'INFO'}] Voice: {'AI33_KEY configured (premium voices)' if has_key else 'No AI33_KEY -> will use free edge-tts automatically'}")
    print(f"[INFO] Media Dir:   {C.MEDIA_BASE}")
    print(f"[INFO] Staging Dir: {C.STAGING_DIR}")

    # 6. Bundled CC0 SFX
    sfx_files = [
        'truck-car_0006_car_idle_01.wav',
        'truck-car_0009_car_pass_02.wav',
        'typewriter_0017_tick_02_keyboard_typing.wav',
        'whoosh_0004_whoosh_04_swoosh_06.mp3',
        'whoosh_0209_swish_09_swoosh04.mp3',
    ]
    missing_sfx = [f for f in sfx_files if not (Path(C.SFX_DIR) / f).exists()]
    print(f"[{'OK  ' if not missing_sfx else 'FAIL'}] Bundled CC0 SFX: {len(sfx_files)-len(missing_sfx)}/{len(sfx_files)} present in studio/assets/sfx/")
    if missing_sfx:
        print(f"       Missing: {missing_sfx}")
        ok_all = False

    # 7. Library & Templates
    idx_n = len(C.load_csv(C.INDEX)) if os.path.exists(C.INDEX) else 0
    used_n = len(C.load_json(C.USED, []) or []) if os.path.exists(C.USED) else 0
    tpl_n = len(list((ROOT / 'studio' / 'templates').glob('T*')))
    print(f"[{'OK  ' if idx_n > 1000 else 'FAIL'}] Clip Library: {idx_n:,} usable clips ({used_n} used, {idx_n - used_n:,} fresh) | {tpl_n} templates")
    ok_all &= (idx_n > 1000)

    print("\n" + ("READY TO PRODUCE! Open this folder in Antigravity / Claude Code." if ok_all else "Fix the [FAIL] items above, then re-run: python -X utf8 tools/doctor.py"))
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())
