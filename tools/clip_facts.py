#!/usr/bin/env python3
"""clip_facts — clip ki description se FACTS nikaalo (script + credit block ke liye).

  python tools/clip_facts.py <youtube url ya video_id>
  python tools/clip_facts.py szO__bUKM5g --save
  python tools/clip_facts.py szO__bUKM5g --out "D:\\YT videos\\Police Chase\\videos\\04-pit-six"

Kyun: handbook ka rule — "facts sirf asli source se, andaza nahi". FOIA uploaders description mein
trooper report daal dete hain (date, agency, location, charges). Yeh tool wohi nikaal kar
`facts.json` + `facts.md` (ready credit block) banata hai.

Output: library/facts/<id>.json  (cache)  ·  --out ke saath facts.md bhi
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

STATES_LONG = ['Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado', 'Connecticut',
               'Delaware', 'Florida', 'Georgia', 'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa',
               'Kansas', 'Kentucky', 'Louisiana', 'Maine', 'Maryland', 'Massachusetts', 'Michigan',
               'Minnesota', 'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada', 'New Hampshire',
               'New Jersey', 'New Mexico', 'New York', 'North Carolina', 'North Dakota', 'Ohio',
               'Oklahoma', 'Oregon', 'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota',
               'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia', 'Washington', 'West Virginia',
               'Wisconsin', 'Wyoming']

DATE_RE = [re.compile(r'\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})\b', re.I),
           re.compile(r'\b(\d{1,2}/\d{1,2}/\d{2,4})\b'),
           re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')]
AGENCY_RE = re.compile(r'\b((?:[A-Z][A-Za-z]+\s+){0,4}(?:State Police|Highway Patrol|State Patrol|'
                       r'Sheriff\'?s?\s+Office|Police Department|Department of Public Safety|DPS|'
                       r'Troop\s+[A-Z]|County Sheriff))\b')
SPEED_RE = re.compile(r'\b(\d{2,3})\s?(?:mph|MPH|m\.p\.h\.)\b')
LOC_RE = re.compile(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),?\s+(' + '|'.join(STATES_LONG) + r')\b')
COUNTY_RE = re.compile(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+County\b')
CHARGES = ['stolen', 'theft', 'felony', 'evading', 'eluding', 'reckless', 'DUI', 'DWI', 'assault',
           'robbery', 'burglary', 'warrant', 'probation', 'parole', 'drug', 'firearm', 'weapon',
           'kidnap', 'battery', 'resisting', 'fleeing']
URL_RE = re.compile(r'https?://\S+')


def fetch(vid):
    p = subprocess.run(['yt-dlp', '--skip-download', '--dump-json', '--no-warnings', '--extractor-args', 'youtube:player_client=mweb',
                        '--socket-timeout', '20', f'https://www.youtube.com/watch?v={vid}'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
    for line in (p.stdout or '').splitlines():
        if line.startswith('{'):
            try:
                return json.loads(line)
            except Exception:
                continue
    raise SystemExit('yt-dlp se metadata nahi mila: ' + (p.stderr or '')[-200:])


def parse(desc, title=''):
    text = (desc or '') + '\n' + (title or '')
    dates = []
    for rx in DATE_RE:
        dates += [m.group(1) for m in rx.finditer(text)]
    agencies = []
    for m in AGENCY_RE.finditer(text):
        a = re.sub(r'\s+', ' ', m.group(1)).strip()
        if a.lower() not in {x.lower() for x in agencies}:
            agencies.append(a)
    locs = []
    for m in LOC_RE.finditer(text):
        loc = f'{m.group(1)}, {m.group(2)}'
        if loc not in locs:
            locs.append(loc)
    counties = list(dict.fromkeys(m.group(1) + ' County' for m in COUNTY_RE.finditer(text)))
    speeds = sorted({int(m.group(1)) for m in SPEED_RE.finditer(text)}, reverse=True)
    speed_ctx = [re.sub(r'\s+', ' ', text[max(0, m.start() - 45):m.end() + 25]).strip()
                 for m in list(SPEED_RE.finditer(text))[:4]]
    charges = [c for c in CHARGES if re.search(r'\b' + c + r'\b', text, re.I)]
    urls = list(dict.fromkeys(u.rstrip('.,)') for u in URL_RE.findall(desc or '')))[:10]
    # "report" jaisa hissa: pehli 4 lines jismein date ya agency ho
    lines = [l.strip() for l in (desc or '').splitlines() if l.strip()]
    report_lines = [l for l in lines if re.search(r'\b(20\d{2}|deput|troop|sheriff|police|mph)\b', l, re.I)][:12]
    return {'dates': dates[:5], 'agencies': agencies[:4], 'locations': locs[:5], 'counties': counties[:4],
            'speeds_mph': speeds[:4], 'speed_context': speed_ctx, 'charges': charges[:10],
            'links': urls, 'report_lines': report_lines}


def credit_block(f, j):
    return f"""Case — {f['locations'][0] if f['locations'] else (f['counties'][0] if f['counties'] else '[location]')}
Agency: {f['agencies'][0] if f['agencies'] else '[agency]'}
Incident date: {f['dates'][0] if f['dates'] else 'unknown'}
Source channel: {j.get('uploader') or j.get('channel') or '[channel]'}
Original footage URL: {j.get('webpage_url', '')}
Reuse basis: not stated by uploader — owner ko verify karna hai
Original narration, analysis and editing by [CHANNEL NAME]."""


def to_md(j, f):
    L = [f"# FACTS — {j.get('title','')[:90]}", '',
         f"- video: {j.get('webpage_url','')}",
         f"- uploader: {j.get('uploader') or j.get('channel') or ''}",
         f"- duration: {j.get('duration')}s · views: {j.get('view_count')} · uploaded: {j.get('upload_date')}",
         '', '## Description se nikla hua (VERIFY karo footage par)', '']
    for k, label in [('dates', 'Dates'), ('agencies', 'Agencies'), ('locations', 'Locations'),
                     ('counties', 'Counties'), ('speeds_mph', 'Numbers + "mph" (context neeche)'),
                     ('charges', 'Charge / crime words')]:
        v = f[k]
        L.append(f"- **{label}:** {', '.join(str(x) for x in v) if v else '— not stated —'}")
    if f.get('speed_context'):
        L += ['', '### Speed numbers ka context (yahan se sirf verified claim banao)', '']
        L += [f'- …{c}…' for c in f['speed_context']]
    if f['links']:
        L += ['', '## Links (description)', ''] + [f'- {u}' for u in f['links']]
    L += ['', '## Description ke lines (report)', '']
    L += [f'> {l}' for l in f['report_lines']] or ['> — khaali —']
    L += ['', '## Credit block (draft — bharo aur verify karo)', '', '```', credit_block(f, j), '```', '',
          '**Rules:** jo upar "not stated" hai woh video mein bhi claim na karo. Speed sirf verifed telemetry/report se. '
          'Arrest ≠ guilt (alleged / charged with).']
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('vid')
    ap.add_argument('--save', action='store_true', help='library/facts/<id>.json mein cache karo')
    ap.add_argument('--out', default='', help='yahan facts.md bhi likho (project folder)')
    a = ap.parse_args()
    vid = a.vid.strip()
    m = re.search(r'(?:v=|youtu\.be/|shorts/)([\w-]{11})', vid)
    if m:
        vid = m.group(1)

    j = fetch(vid)
    f = parse(j.get('description') or '', j.get('title') or '')
    rec = {'id': vid, 'title': j.get('title'), 'url': j.get('webpage_url'), 'duration': j.get('duration'),
           'views': j.get('view_count'), 'upload_date': j.get('upload_date'),
           'channel': j.get('uploader') or j.get('channel'), 'facts': f}
    if a.save:
        os.makedirs(os.path.join(C.LIB, 'facts'), exist_ok=True)
        C.save_json(os.path.join(C.LIB, 'facts', vid + '.json'), rec)
    md = to_md(j, f)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        p = os.path.join(a.out, f'facts_{vid}.md')
        open(p, 'w', encoding='utf-8').write(md + '\n')
        print('wrote', p)
    else:
        print(md)
    return 0


if __name__ == '__main__':
    sys.exit(main())
