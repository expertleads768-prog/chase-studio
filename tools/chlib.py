#!/usr/bin/env python3
"""chlib — chase-studio ka shared layer: paths, loaders, regex tags, tokens, scoring helpers.

Sab tools isi ko import karte hain, taake ek hi jagah rules hon (ustad ke common.py jaisa).
"""
import csv, json, os, re, statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'library')
RAW = os.path.join(LIB, 'raw')
STUDIO = os.path.join(ROOT, 'studio')
DOCS = os.path.join(ROOT, 'docs')
NICHE = os.path.join(ROOT, 'niche')

VIDEOS = os.path.join(LIB, 'videos.csv')
SOURCES = os.path.join(LIB, 'sources.csv')
INDEX = os.path.join(LIB, 'index.csv')
COMP_VIDEOS = os.path.join(LIB, 'competitor_videos.csv')
THEMES_JSON = os.path.join(NICHE, 'theme-lift.json')
USED = os.path.join(LIB, 'used.json')

# ---------------------------------------------------------------- states
STATES = {
    'alabama': 'AL', 'alaska': 'AK', 'arizona': 'AZ', 'arkansas': 'AR', 'california': 'CA',
    'colorado': 'CO', 'connecticut': 'CT', 'delaware': 'DE', 'florida': 'FL', 'georgia': 'GA',
    'hawaii': 'HI', 'idaho': 'ID', 'illinois': 'IL', 'indiana': 'IN', 'iowa': 'IA', 'kansas': 'KS',
    'kentucky': 'KY', 'louisiana': 'LA', 'maine': 'ME', 'maryland': 'MD', 'massachusetts': 'MA',
    'michigan': 'MI', 'minnesota': 'MN', 'mississippi': 'MS', 'missouri': 'MO', 'montana': 'MT',
    'nebraska': 'NE', 'nevada': 'NV', 'new hampshire': 'NH', 'new jersey': 'NJ', 'new mexico': 'NM',
    'new york': 'NY', 'north carolina': 'NC', 'north dakota': 'ND', 'ohio': 'OH', 'oklahoma': 'OK',
    'oregon': 'OR', 'pennsylvania': 'PA', 'rhode island': 'RI', 'south carolina': 'SC',
    'south dakota': 'SD', 'tennessee': 'TN', 'texas': 'TX', 'utah': 'UT', 'vermont': 'VT',
    'virginia': 'VA', 'washington': 'WA', 'west virginia': 'WV', 'wisconsin': 'WI', 'wyoming': 'WY',
}
STATE_NAMES = sorted(STATES, key=len, reverse=True)

# ---------------------------------------------------------------- tags (title se)
TERRAIN = {
    'highway': r'interstate|\bi-\d{1,3}\b|freeway|highway|turnpike|expressway|motorway|\binterstate\b',
    'rural': r'\bdirt\b|gravel|\bfield\b|\bmud\b|off[- ]?road|pasture|corn|ranch|farm|rural|wooded|trail',
    'city': r'downtown|city street|residential|neighborhood|\bstreet\b|urban|parking lot|\blot\b|alley',
    'bridge': r'\bbridge\b|overpass|tunnel',
}
EVENT = {
    'pit': r'\bpit\b|p\.i\.t\.|pit maneuver|precision immobilization|takedown|rammed|ramming',
    'spike': r'spike|stop[- ]?stick|stop sticks|tire deflat|grappler',
    'helicopter': r'helicopter|air unit|air support|\bflir\b|aircraft|\bair \d|\bchopper\b|aerial',
    'motorcycle': r'motorcycl|motorbike|\bbiker\b|dirt bike|dirtbike|\batv\b|quad bike|sport bike',
    'foot': r'on foot|foot chase|ran from|running from|fled on foot|\bfoot\b|bail(ed)? out',
    'crash': r'\bcrash\b|wreck|rollover|flipped|slammed|collision|t-bone|hit a',
    'truck': r'semi[- ]?truck|18[- ]?wheeler|box truck|trucker|big rig|tractor[- ]trailer|dump truck',
    'stolen': r'stolen|carjack|joyride|hot[- ]wired',
    'wrongway': r'wrong[- ]way|wrong way|oncoming',
    'gun': r'shots? fired|gunfire|armed|\bgun\b|shooting|pistol|rifle',
    'multi': r'multi[- ]?(county|state|agency)|county line|jurisdiction|across state|three states',
}
DAYNIGHT = {'night': r'\bnight\b|midnight|\bdark\b|\d{1,2}\s?am\b|nighttime|overnight|3 a\.m|2 a\.m',
            'day': r'\bdaytime\b|\bdaylight\b|\bmid-?day\b|\bnoon\b|\bsunset\b'}
BAD_TITLE = r'\b(live stream|full stream|press conference|memorial|funeral|update|breaking|livestream)\b'

# ---------------------------------------------------------------- source types
AGENCY_RE = re.compile(r'state patrol|highway patrol|state police|department of public safety'
                       r'|\bdps\b|sheriff|police department|police dept|city police|county police'
                       r'|trooper|state troopers|constable|marshal', re.I)
FOIA_RE = re.compile(r'pursuit|chase|dashcam|dash cam|transparency|uncut|\braw\b|foia|open records'
                     r'|bodycam|body cam|sirens?|\bpov\b|cop watch|scanner', re.I)
MEDIA_RE = re.compile(r'\bnews\b|\btv\b|\babc\b|\bcbs\b|\bnbc\b|\bfox\b|\bcnn\b|news channel'
                      r'|news 5|13news|news13|spectrum|wsb|katv|wspa|wyff|13wmaz', re.I)
# sirf woh compilers jo SOURCE nahi hain (Police Pursuits / MO Chases / State Boyzzz etc. sources hain,
# is liye unhein yahan nahi rakha — handbook section 3)
COMPILER_RE = re.compile(r'most wanted|cop pursuits|blueflash|knox moto|alta persecucion'
                         r'|dashcam impact|atlas corven|bui ngoc|police chase zone|chase cam'
                         r'|backup requested|journey pursuit|policevids|nuh 404|most dangerous'
                         r'|dashcam files|sirens off|copcam|police activity', re.I)
JUNK_RE = re.compile(r'roleplay|gta|roblox|er:lc|gaming|fortnite|minecraft|animation|edits?\b'
                     r'|fan ?made|parody', re.I)

# compiler naam kabhi kabhi bina space ke hote hain (PoliceChaseZone) — squashed match zaroori.
# Sirf WO naam jo handbook/report mein named compilers hain. Generic naam ("Police Transparency",
# "Cop Cam") yahan nahi — unka faisla per-clip watermark check (clip_check.py) se hota hai.
COMPILER_FLAT = re.compile(r'mostwanted|coppursuits?|blueflash|knoxmoto|altapersecucion|dashcamimpact'
                           r'|atlascorven|buingocquang|policechasezone|backuprequested'
                           r'|journeypursuit|policevids|nuh404|mostdangerous|dashcamfiles|sirensoff'
                           r'|pursuitcam|policechaseviral|policeactivity|arkansaspoliceactivity|dashcampolicechase|policechasetv|policechasenetwork|chasearchive|chasefiles', re.I)


def squash(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def is_compiler(name, handle=''):
    s = squash(name)
    h = squash(handle.lstrip('@')) if handle else ''
    return bool(COMPILER_RE.search(name or '') or COMPILER_FLAT.search(s) or COMPILER_FLAT.search(h))


# compilation-style title = doosron ki footage ka jod, ek chase ka incident nahi
COMPILATION_TITLE = re.compile(r'\b(compilation|best of|top \d+\b|full episode|caught on camera'
                               r'|moments you|greatest|vol\.?\s*\d+|part \d+ of \d+)\b', re.I)

# homoglyph naam (Cyrillic/Greek letters se "Police Chase" jaisa dikhne wala) = copy network ka nishan
HOMOGLYPH = re.compile(r'[\u0370-\u03FF\u0400-\u04FF]')


def has_homoglyph(name):
    return bool(HOMOGLYPH.search(name or ''))

STOP = set('the a an and or of to in on at for from with by is are was were be been this that these those'
           ' his her their its he she they it as into out up down after before over under new'.split())


def load_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def save_csv(path, rows, cols=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not rows:
        return 0
    cols = cols or list(rows[0].keys())
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8-sig') as f:      # BOM (PowerShell) bhi chalta rahe
        return json.load(f)


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def hms(sec):
    sec = int(sec or 0)
    return f'{sec//3600}:{sec%3600//60:02d}:{sec%60:02d}' if sec >= 3600 else f'{sec//60}:{sec%60:02d}'


def tokens(text):
    out = []
    for w in re.split(r'[^a-z0-9]+', (text or '').lower()):
        if len(w) > 2 and w not in STOP and not w.isdigit():
            out.append(w)
    return out


def state_of(text):
    t = ' ' + (text or '').lower() + ' '
    for name in STATE_NAMES:
        if ' ' + name + ' ' in t or t.strip().startswith(name + ' '):
            return STATES[name]
    return ''


def tags_of(title):
    t = title or ''
    out = {'terrain': [], 'event': [], 'daynight': []}
    for k, rx in TERRAIN.items():
        if re.search(rx, t, re.I):
            out['terrain'].append(k)
    for k, rx in EVENT.items():
        if re.search(rx, t, re.I):
            out['event'].append(k)
    for k, rx in DAYNIGHT.items():
        if re.search(rx, t, re.I):
            out['daynight'].append(k)
    return out


def pct_rank(vals):
    """value -> 0..1 percentile (ties ke saath)."""
    if not vals:
        return lambda v: 0.0
    s = sorted(vals)
    n = len(s)
    import bisect
    def f(v):
        i = bisect.bisect_right(s, v)
        return i / n if n else 0.0
    return f


def median(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else 0
