#!/usr/bin/env python3
"""case_info — har case ka data (agency / date / speed / charges / report / source) nikaal kar
project/case_info.json banao. Side-panel aur data-driven templates isi se bharte hain.

  python tools/case_info.py <project>

Source: plan.json clips + library/facts/<id>.json
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


def first(v, n=1):
    if isinstance(v, list) and v:
        return ', '.join(str(x) for x in v[:n])
    return str(v) if v else ''


def main():
    proj = os.path.abspath(sys.argv[1])
    plan = json.load(open(os.path.join(proj, 'plan.json'), encoding='utf-8'))
    out = {}
    for i, c in enumerate(plan['clips'], 1):
        f = (C.load_json(os.path.join(C.LIB, 'facts', c['video_id'] + '.json'), {}) or {}).get('facts', {})
        rep = 'full report' if (f.get('report_lines') or f.get('dates') or f.get('charges')) else 'not published'
        rows = [
            ['AGENCY', first(f.get('agencies'), 2) or 'not stated'],
            ['DATE', first(f.get('dates'), 1) or 'not stated'],
            ['SPEED', (', '.join(str(x) for x in (f.get('speeds_mph') or [])[:2]) + ' mph') if f.get('speeds_mph') else 'not stated'],
            ['CHARGES', first(f.get('charges'), 3) or 'not stated'],
            ['REPORT', rep],
            ['SOURCE', c.get('channel') or ''],
        ]
        out[str(i)] = {'rows': rows, 'title': c.get('title', '')[:70], 'channel': c.get('channel', ''),
                       'video_id': c.get('video_id', '')}
    C.save_json(os.path.join(proj, 'case_info.json'), out)
    for k, v in out.items():
        print(k, ' | '.join(f'{a}={b}' for a, b in v['rows']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
