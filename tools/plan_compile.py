#!/usr/bin/env python3
"""plan_compile Ã¢â‚¬â€ ek theme se poori video ka plan (5-8 clips, segments, word budget).

  python tools/plan_compile.py --theme pit --n 5 --minutes 22 --slug 02-pit-season
  python tools/plan_compile.py --suggest --n 5            # themes khud chuno (best unused)

Output:
  D:\\YT videos\\Police Chase\\videos\\<slug>\\plan.json     (machine: segments, clips, credits)
  D:\\YT videos\\Police Chase\\videos\\<slug>\\EDIT-BRIEF.md (insaan/writer ke liye)

Numbers CHANNEL_MASTER se: narration ~80 wpm, ~50-60% runtime, 8 s transitions, 3.6 s cards,
hook alag, end screen 10 s. Length 18-25 min.
"""
import argparse, datetime, json, os, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

VIDEOS_DIR = r'D:\YT videos\Police Chase\videos'
WPM = 80                 # finished minute par narration words (handbook 4.3)
NARR_SHARE = 0.53        # runtime ka hissa jo awaaz bole (video 01: 53%)
CARD = 3.6
TRANS = 8.0
END = 10.0
HOOK = 22.0


def pick_ids(rows, ids):
    by = {r['video_id']: r for r in rows}
    return [by[i] for i in ids if i in by]


def pick(rows, theme, n, allow_armed=False):
    sel = [r for r in rows if theme in (r['themes'] or '').split('|')]
    if not allow_armed:      # owner rule / video 01: "shots fired" tone = drop (L_kgDYsWv_s)
        sel = [r for r in sel if 'gun' not in (r['themes'] or '').split('|')]
    sel = [r for r in sel if r.get('channel_type') not in ('compiler', 'media', 'junk')
           and not C.is_compiler(r.get('channel') or '')
           and not C.COMPILATION_TITLE.search(r.get('title') or '')]
    sel.sort(key=lambda r: -r['score'])
    out, seen_ch, seen_state = [], set(), Counter()
    for r in sel:                       # diversity: per channel 1, per state max 2
        if r['channel'] in seen_ch:
            continue
        if seen_state[r['state']] >= 2:
            continue
        out.append(r)
        seen_ch.add(r['channel'])
        seen_state[r['state']] += 1
        if len(out) >= n:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--theme', default='')
    ap.add_argument('--suggest', action='store_true')
    ap.add_argument('--n', type=int, default=5)
    ap.add_argument('--minutes', type=float, default=22)
    ap.add_argument('--slug', default='')
    ap.add_argument('--allow-armed', action='store_true', help='gun/shots-fired clips bhi shamil karo')
    ap.add_argument('--ids', default='', help='comma-separated video_ids (manual selection)')
    a = ap.parse_args()

    rows = [r for r in C.load_csv(C.INDEX) if not (r['used'] or '').strip() in ('1', 'True')
            and r.get('unique', '1') != '0']
    used = set(C.load_json(C.USED, []) or [])
    rows = [r for r in rows if r['video_id'] not in used]
    for r in rows:
        r['score'] = float(r['score'] or 0)

    theme = a.theme
    if not theme:
        # sab se zyada A/B clips wala theme
        cnt = Counter()
        for r in rows:
            if r['tier'] in ('A', 'B'):
                for t in (r['themes'] or '').split('|'):
                    if t:
                        cnt[t] += 1
        theme = cnt.most_common(1)[0][0] if cnt else 'pit'

    clips = pick(rows, theme, a.n, a.allow_armed)
    if len(clips) < 3:
        print(f'itne clips nahi mile theme={theme}. backfill/score dobara chalao.'); return 1
    for c in clips:                      # CSV strings Ã¢â€ â€™ numbers (format ke liye)
        c['views'] = int(c['views'] or 0) if str(c['views'] or '0').isdigit() else 0
        c['score'] = float(c['score'] or 0)
        c['analog_views'] = int(c['analog_views'] or 0) if str(c['analog_views'] or '0').isdigit() else 0

    slug = a.slug or f'{theme}-{datetime.date.today():%m%d}'
    outdir = os.path.join(VIDEOS_DIR, slug)
    os.makedirs(outdir, exist_ok=True)

    total = a.minutes * 60
    body = total - HOOK - END - TRANS * len(clips)
    per = body / len(clips)
    words_total = int(total / 60 * WPM)

    segs, t = [], 0.0
    segs.append({'name': 'hook', 'kind': 'hook', 'start': 0.0, 'end': HOOK,
                 'clip': clips[0]['video_id'], 'card': '', 'note': 'cold open Ã¢â‚¬â€ action pehle, outcome spoiler nahi'})
    t = HOOK
    for i, c in enumerate(clips, 1):
        segs.append({'name': f'case{i}', 'kind': 'case', 'start': round(t, 1), 'end': round(t + per, 1),
                     'clip': c['video_id'], 'title': c['title'], 'channel': c['channel'],
                     'channel_type': c['channel_type'], 'url': c['url'], 'duration': c['duration'],
                     'card': f"CASE {i}", 'state': c['state'], 'date': c['upload_date'],
                     'credit': f"Source: {c['channel']} Ã‚Â· Case {i}",
                     'window': 'TBD Ã¢â‚¬â€ hot.py se (footage download ke baad)',
                     'analog': (f"{int(c['analog_views'] or 0):,} views Ã¢â‚¬â€ {c['analog_title']}"
                                if c['analog_views'] and str(c['analog_views']).isdigit() else '')})
        t += per
        if i < len(clips):
            nxt = clips[i]['video_id']
            segs.append({'name': f'trans{i}', 'kind': 'transition', 'start': round(t, 1), 'end': round(t + TRANS, 1),
                         'clip': nxt, 'card': f'NEXT Ã¢â‚¬â€ CASE {i+1}', 'note': 'moving footage of the next case, 25% darker'})
            t += TRANS
    segs.append({'name': 'final', 'kind': 'montage', 'start': round(t, 1), 'end': round(t + 20, 1),
                 'note': '4 short recap clips (2.5 s each) + what changed'})
    segs.append({'name': 'end', 'kind': 'end', 'start': round(t + 20, 1), 'end': round(t + 20 + END, 1),
                 'note': 'end screen: moving footage'})

    plan = {
        'slug': slug, 'theme': theme, 'built': datetime.datetime.now().isoformat(timespec='seconds'),
        'target_minutes': a.minutes, 'narration_words': words_total,
        'segments': segs,
        'clips': [{k: c[k] for k in ('video_id', 'title', 'channel', 'channel_type', 'state', 'url',
                                     'duration', 'views', 'score', 'tier', 'analog_views', 'upload_date', 'themes', 'event', 'terrain')} for c in clips],
        'rules': ['no captions', 'no music (CC0 sound only)', 'source watermark never cropped',
                  'credit plate every clip', 'no invented speed / route / outcome',
                  'NVENC only (no CPU encode)', 'loudness -14 LUFS / TP -1.5'],
    }
    C.save_json(os.path.join(outdir, 'plan.json'), plan)

    md = [f'# EDIT BRIEF Ã¢â‚¬â€ {slug}', '',
          f'**Theme:** {theme} Ã‚Â· **Target:** {a.minutes:.0f} min Ã‚Â· **Clips:** {len(clips)} Ã‚Â· '
          f'**Narration:** ~{words_total} words ({WPM} wpm)', '',
          '| # | Seg | In | Out | Len | What |', '|---|---|---|---|---|---|']
    for s in segs:
        ln = s['end'] - s['start']
        what = s.get('card') or s.get('note', '')
        md.append(f"| {s['name']} | {s['kind']} | {C.hms(s['start'])} | {C.hms(s['end'])} | {ln:.0f}s | {what} |")
    md += ['', '## Clips', '| # | Views | Tier | Score | Length | Channel | Title |', '|---|---|---|---|---|---|---|']
    for i, c in enumerate(clips, 1):
        md.append(f"| {i} | {c['views']:,} | {c['tier']} | {c['score']:.0f} | {c['duration']} | {c['channel']} | {c['title'][:70]} |")
    md += ['', '## Next steps',
           '1. `python tools/fetch.py` (per clip, `--section` window hot.py se)',
           '2. writer: script.md Ã¢â‚¬â€ cold open + per-case setup/outcome + 1-2 analysis lines',
           '3. `python tools/voice.py` (James, 1.2)',
           '4. `python studio/build.py <project> --template T0X --plan-only`, phir `--still`, phir `--full`',
           '5. QA: layout_check / loudness / freeze check; phir metadata + thumbnail']
    with open(os.path.join(outdir, 'EDIT-BRIEF.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md) + '\n')

    print(f'theme={theme} | clips={len(clips)} | {a.minutes:.0f} min | words~{words_total}')
    for i, c in enumerate(clips, 1):
        print(f"  {i}. [{c['tier']}] {c['score']:.0f} {c['views']:>10,}v {c['duration']:>7} {c['channel'][:22]:22} {c['title'][:56]}")
    print(f'\nwrote {outdir}\\plan.json + EDIT-BRIEF.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())

