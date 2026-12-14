#!/usr/bin/env python3
"""motion_cuts — clip ke static (frozen) hisson ko dhoondo aur plan ke cuts mein daal do.

  python tools/motion_cuts.py <project> [--min 1.0] [--pad 0.35] [--apply]

Freeze/static footage QA mein fail karta hai (aur dekhnay mein bhi bura lagta hai). Ye script
ffmpeg freezedetect se spans nikal kar project_plan.json ke `cuts` mein likh deti hai.
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


def freezes(path, min_d=1.0):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path,
                        '-vf', f'freezedetect=n=0.003:d={min_d}', '-an', '-f', 'null', '-'],
                       capture_output=True, text=True, errors='replace')
    spans, start = [], None
    for line in p.stderr.splitlines():
        m = re.search(r'freeze_start:\s*([\d.]+)', line)
        if m:
            start = float(m.group(1))
        m = re.search(r'freeze_end:\s*([\d.]+)', line)
        if m and start is not None:
            spans.append((start, float(m.group(1))))
            start = None
    return spans


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--min', type=float, default=1.0)
    ap.add_argument('--pad', type=float, default=0.35)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    root = a.project
    plan_p = os.path.join(root, 'plan.json')
    plan = json.load(open(plan_p, encoding='utf-8'))
    edp = os.path.join(root, 'edit', 'project_plan.json')
    proj = json.load(open(edp, encoding='utf-8')) if os.path.exists(edp) else {}
    cuts = proj.get('cuts') or {}
    total = 0
    for i, c in enumerate(plan['clips'], 1):
        f = os.path.join(root, 'clips', f'case{i}_main.mp4')
        if not os.path.exists(f):
            print(f'case{i}: clip nahi'); continue
        sp = freezes(f, a.min)
        if not sp:
            print(f'case{i} {c["video_id"]}: koi freeze nahi'); continue
        spans = [[round(max(0, s - a.pad), 2), round(e + a.pad, 2)] for s, e in sp]
        total += len(spans)
        print(f'case{i} {c["video_id"]}: {len(spans)} static span(s) -> {" ".join(f"{s:.1f}-{e:.1f}" for s, e in spans)}')
        cuts[f'case{i}_main'] = spans
    if a.apply:
        proj['cuts'] = cuts
        os.makedirs(os.path.join(root, 'edit'), exist_ok=True)
        C.save_json(edp, proj)
        print(f'project_plan.json updated ({total} spans)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
