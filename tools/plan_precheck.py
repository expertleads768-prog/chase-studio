#!/usr/bin/env python3
"""plan_precheck â€” plan ke clips ki "facts" quality check + kamzor clips ke badal suggest.

  python tools/plan_precheck.py "D:\\YT videos\\Police Chase\\videos\\04-pit-six"
  python tools/plan_precheck.py <project> --swap   # kamzor clip ko behtar se badal do (plan.json update)

Kyun: script sirf un facts par banti hai jo description/report mein hain. Jis clip ka description
khaali ho, us par script likhna = andaza lagana = rule ka violation. Yeh tool woh clips pakadta hai
aur usi theme ke behtar clips suggest karta hai.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import clip_facts as CF


def facts_for(vid):
    p = os.path.join(C.LIB, 'facts', vid + '.json')
    if os.path.exists(p):
        return (C.load_json(p, {}) or {}).get('facts') or {}, C.load_json(p, {}) or {}
    j = CF.fetch(vid)
    f = CF.parse(j.get('description') or '', j.get('title') or '')
    rec = {'id': vid, 'title': j.get('title'), 'url': j.get('webpage_url'), 'duration': j.get('duration'),
           'views': j.get('view_count'), 'upload_date': j.get('upload_date'),
           'channel': j.get('uploader') or j.get('channel'), 'facts': f}
    os.makedirs(os.path.join(C.LIB, 'facts'), exist_ok=True)
    C.save_json(p, rec)
    return f, rec


def score_facts(f):
    pts, why = 0, []
    if f.get('dates'):
        pts += 1; why.append('date')
    if f.get('agencies'):
        pts += 1; why.append('agency')
    if f.get('locations') or f.get('counties'):
        pts += 1; why.append('location')
    if len(f.get('report_lines') or []) >= 3:
        pts += 1; why.append('report')
    if f.get('charges'):
        pts += 0.5; why.append('charges')
    return pts, why


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--swap', action='store_true')
    ap.add_argument('--allow-armed', action='store_true')
    a = ap.parse_args()
    root = os.path.abspath(a.project)
    plan_p = os.path.join(root, 'plan.json')
    plan = json.load(open(plan_p, encoding='utf-8'))
    idx = {r['video_id']: r for r in C.load_csv(C.INDEX)}
    used_ch = {c['channel'] for c in plan['clips']}

    rows, weak = [], []
    for i, c in enumerate(plan['clips'], 1):
        f, rec = facts_for(c['video_id'])
        pts, why = score_facts(f)
        rows.append((i, c, pts, why))
        if pts < 2:
            weak.append((i, c))

    print(f"{'#':>2} {'facts':>5} {'tier':>4} {'views':>9}  channel                 title")
    print('-' * 104)
    for i, c, pts, why in rows:
        flag = 'âš ï¸' if pts < 2 else 'âœ…'
        print(f"{i:>2} {flag}{pts:>4.1f} {c['tier']:>4} {int(c['views']):>9,}  {c['channel'][:22]:22}  {c['title'][:40]}")
        print(f"      facts: {', '.join(why) or 'kuch nahi'}")

    if weak:
        print('\n## Kamzor clips (facts < 2) â€” tabdeeli ki sifarish\n')
        for i, c in weak:
            # themes plan.json mein nahi hote â€” index se lo
            themes = set((c.get('themes') or '').split('|')) - {''}
            if not themes:
                themes = set((idx.get(c['video_id'], {}).get('themes') or '').split('|')) - {''}
            alt = [r for r in idx.values()
                   if r['video_id'] != c['video_id'] and r['channel'] not in used_ch
                   and r['tier'] in ('A', 'B') and r.get('unique', '1') != '0'
                   and themes & set((r.get('themes') or '').split('|'))]
            if not a.allow_armed:      # owner tone rule: shots-fired clips nahi
                alt = [r for r in alt if 'gun' not in (r.get('themes') or '').split('|')]
            alt.sort(key=lambda r: -float(r['score']))
            print(f"  #{i} {c['channel']} â€” {c['title'][:50]}")
            for r in alt[:2]:
                print(f"     â†’ {r['tier']} {float(r['score']):.0f} {int(r['views']):>9,}v {r['channel'][:20]:20} {r['title'][:46]}")
            print()

    md = ['# PLAN PRECHECK', '',
          f"project: {root}", '', '| # | facts | tier | views | channel | title |', '|---|---|---|---|---|---|']
    for i, c, pts, why in rows:
        md.append(f"| {i} | {pts:.1f} ({', '.join(why) or 'â€”'}) | {c['tier']} | {int(c['views']):,} | {c['channel']} | {c['title'][:60]} |")
    if weak:
        md += ['', '## Kamzor clips (facts kam â€” script andaza ban jayegi)', '']
        for i, c in weak:
            md.append(f"- #{i} {c['channel']} â€” {c['title'][:70]}")
    open(os.path.join(root, 'plan_check.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    print(f'\n{len(weak)} kamzor clip(s) | wrote {os.path.join(root, "plan_check.md")}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

