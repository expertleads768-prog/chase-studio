#!/usr/bin/env python3
"""build_index Ã¢â‚¬â€ videos.csv ko "kaam ki library" banata hai (ustad ke index.csv jaisa).

  python tools/build_index.py

Har row par:
  terrain / event / daynight / themes      (title regex Ã¢â‚¬â€ chlib)
  theme_lift                               (competitor corpus se: is theme ki median views kitni x)
  analog_title / analog_channel / analog_views  ("is jaisa competitor video, itne views")
  score (0-100) + tier A/B/C/D              (quantile Ã¢â‚¬â€ jaise ustad ke 8 A / 73 B)
  suggested_title                           (handbook ka "When ..." formula, footage se verify karna)

Output: library/index.csv + niche/theme-lift.json + docs/THEME-LIFT.md
"""
import collections, datetime, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

THEME_LABELS = {
    'pit': 'PIT maneuver', 'spike': 'spike strips', 'helicopter': 'helicopter / air unit',
    'motorcycle': 'motorcycle / bike', 'foot': 'foot chase', 'crash': 'crash',
    'truck': 'truck / semi', 'stolen': 'stolen vehicle', 'wrongway': 'wrong-way', 'gun': 'armed / shots',
    'multi': 'multi-agency', 'highway': 'highway', 'rural': 'dirt / rural', 'city': 'city streets',
    'bridge': 'bridge / overpass', 'night': 'night', 'day': 'daylight',
}

TITLE_TPL = {
    'pit': 'When a PIT Maneuver Ends the Chase',
    'spike': 'When Spike Strips Finally Work',
    'helicopter': 'When the Helicopter Sees What Ground Units Miss',
    'motorcycle': 'When a Motorcycle Chase Goes Wrong',
    'foot': 'When the Driver Bails Out and Runs',
    'crash': 'When the Chase Ends in a Crash',
    'truck': 'When a Trucker Ends the Chase',
    'stolen': 'When a Stolen Car Refuses to Stop',
    'wrongway': 'When the Driver Goes the Wrong Way',
    'gun': 'When the Chase Turns Armed',
    'multi': 'When the Chase Crosses the County Line',
    'rural': 'When the Chase Leaves the Highway',
    'city': 'When the Chase Enters the City',
    'night': 'When the Chase Happens in the Dark',
    'highway': 'When the Highway Chase Goes Wrong',
}


def theme_set(title):
    t = title or ''
    th = set()
    for k, rx in C.EVENT.items():
        if re.search(rx, t, re.I):
            th.add(k)
    for k, rx in C.TERRAIN.items():
        if re.search(rx, t, re.I):
            th.add(k)
    for k, rx in C.DAYNIGHT.items():
        if re.search(rx, t, re.I):
            th.add(k)
    return th


def build_competitor_model():
    """competitor corpus Ã¢â€ â€™ theme lift + token inverted index.

    Lift = median(video views / us channel ke median views) Ã¢â‚¬â€ channel size ka asar khatam,
    is liye "is theme par video apne channel ke average se kitna zyada chalta hai" milta hai
    (ustad ka find_case.py LIFT bhi isi tarah "vs channel baseline" tha).
    """
    comp = C.load_csv(C.COMP_VIDEOS)
    comp = [r for r in comp if r.get('title')]

    by_chan = collections.defaultdict(list)
    for r in comp:
        v = int(r['views']) if (r.get('views') or '').isdigit() else 0
        by_chan[r.get('channel', '')].append(v)
    # channel baseline sirf un channels ka jinke >=5 videos hain; warna global median
    # (1-2 video wale channel par ratio hamesha 1.0 aata hai aur lift kharab karta hai)
    allv = [int(r['views']) for r in comp if (r.get('views') or '').isdigit()]
    gmed = C.median(allv) or 1
    chan_med = {c: (C.median(vs) or gmed) for c, vs in by_chan.items() if len(vs) >= 5}

    by_theme = collections.defaultdict(list)
    # within-channel comparison: ek hi channel ke andar theme wali videos vs baqi videos
    per_chan = collections.defaultdict(lambda: {'theme': collections.defaultdict(list), 'all': []})
    for r in comp:
        v = int(r['views']) if (r.get('views') or '').isdigit() else 0
        ch = r.get('channel', '')
        per_chan[ch]['all'].append(v)
        for th in theme_set(r['title']):
            per_chan[ch]['theme'][th].append(v)
    lift_n = {}
    for ch, d in per_chan.items():
        if len(d['all']) < 5:
            continue
        base_ch = C.median(d['all']) or 0
        if not base_ch:
            continue
        for th, vs in d['theme'].items():
            if len(vs) < 2:
                continue
            by_theme[th].append((C.median(vs) or 0) / base_ch)
    lift = {}
    for th, ratios in by_theme.items():
        if len(ratios) < 4:          # kam az kam 4 channels mein compare hua ho
            continue
        lift[th] = round(C.median(ratios), 2)
        lift_n[th] = len(ratios)

    # token index (idf)
    idx = collections.defaultdict(list)
    df = collections.Counter()
    for i, r in enumerate(comp):
        toks = set(C.tokens(r['title']))
        for t in toks:
            idx[t].append(i)
            df[t] += 1
    n = len(comp)
    idf = {t: math.log(1 + n / (1 + c)) for t, c in df.items()}
    all_views = [int(r['views']) for r in comp if (r.get('views') or '').isdigit()]
    return comp, lift, idx, idf, (C.median(all_views) or 1)


def analog_for(title, comp, idx, idf, themes=None, topk=25):
    """Competitor analog: token-IDF match, magar theme overlap ko tarjeeh.

    (Sirf token match se kabhi kabhi bekaar analog aata hai, e.g. helicopter chase par
    "Institute for Justice" Ã¢â‚¬â€ is liye pehle theme-overlap wale candidates dekhte hain.)
    """
    toks = set(C.tokens(title))
    score = collections.Counter()
    for t in toks:
        for i in idx.get(t, ()):      # sirf un videos par jinke saath token share hai
            score[i] += idf.get(t, 0.0)
    if not score:
        return None
    pool = sorted(score.items(), key=lambda kv: -kv[1])[:max(topk * 4, 40)]
    if themes:
        same = [(i, s) for i, s in pool if theme_set(comp[i].get('title', '')) & set(themes)]
        if len(same) >= 3:
            pool = same
    pool = pool[:topk]
    # top matches mein se sab se zyada views wala (proven demand)
    best = max(pool, key=lambda kv: int(comp[kv[0]]['views'] or 0) if (comp[kv[0]].get('views') or '').isdigit() else 0)
    r = comp[best[0]]
    v = int(r['views'] or 0) if (r.get('views') or '').isdigit() else 0
    return r.get('title', ''), r.get('channel', ''), v, round(best[1], 2)


def main():
    # chase clips 3 min se chhoti bhi hoti hain (dashcam cut) — 2 min se shuru
    vids = [v for v in C.load_csv(C.VIDEOS) if str(v.get('is_chase')) == '1'
            and 120 <= int(v.get('duration_sec') or 0) <= 3600]
    if not vids:
        print('kuch nahi mila — pehle backfill chalao'); return 1
    # src map: ek naam par kai rows ho sakti hain (rename ke baad) — use=yes wali tarjeeh
    src = {}
    for r in C.load_csv(C.SOURCES):
        k = r['name'].strip().lower()
        cur = src.get(k)
        if cur is None:
            src[k] = r
        else:
            score = lambda x: (1 if x.get('use') == 'yes' else 0, 0 if x.get('type') in ('compiler', 'media', 'junk') else 1)
            if score(r) > score(cur):
                src[k] = r
    comp, lift, idx, idf, base = build_competitor_model()

    # channel → type/state (sources.csv authoritative hai — purani rows mein type purana ho sakta hai)
    for v in vids:
        s = src.get((v.get('channel') or '').strip().lower())
        if s:
            v['channel_type'] = s.get('type') or v.get('channel_type') or ''
            v['state'] = v.get('state') or s.get('state', '')

    # HARD rule: compiler / TV news / junk channel ki clip library mein nahi,
    # aur sirf approved (use=yes) sources ki clips index mein aati hain
    def _ok(v):
        name = (v.get('channel') or '').strip().lower()
        s = src.get(name)
        if s is None:
            return False                     # source record nahi = provenance nahi
        if s.get('use') != 'yes':
            return False
        if C.is_compiler(v.get('channel') or ''):
            return False
        return (v.get('channel_type') or '') not in ('compiler', 'media', 'junk')

    banned = [v for v in vids if not _ok(v)]
    if banned:
        print(f'banned/unapproved channels ki {len(banned)} clips hata di '
              f'({len({v["channel"] for v in banned})} channels)')
        vids = [v for v in vids if _ok(v)]

    # compilation-style titles (doosron ki footage ka jod) — ek incident nahi
    comp_t = [v for v in vids if C.COMPILATION_TITLE.search(v.get('title') or '')]
    if comp_t:
        print(f'compilation-style titles ki {len(comp_t)} clips hata di')
        vids = [v for v in vids if not C.COMPILATION_TITLE.search(v.get('title') or '')]
    print(f'library {len(vids)} usable | competitor corpus {len(comp)} | themes {len(lift)}')

    vpct = C.pct_rank([int(v['views'] or 0) if (v.get('views') or '').isdigit() else 0 for v in vids])
    today = datetime.date.today()
    maxlift = max(lift.values()) if lift else 1.0

    rows = []
    for v in vids:
        title = v.get('title', '')
        tg = C.tags_of(title)
        th = theme_set(title)
        vw = int(v['views'] or 0) if (v.get('views') or '').isdigit() else 0
        dur = int(v.get('duration_sec') or 0)
        typ = (v.get('channel_type') or '').lower()

        tlift = max([lift.get(t, 1.0) for t in th] or [1.0])
        s_views = vpct(vw) * 40
        s_lift = min(tlift, 3.0) / 3.0 * 20
        s_events = min(len(tg['event']), 3) / 3 * 15
        s_dur = (1.0 if 600 <= dur <= 2400 else 0.6 if 240 <= dur <= 3600 else 0.2) * 10
        s_type = {'agency': 1.0, 'foia': 0.8, 'media': 0.3}.get(typ, 0.4) * 10

        an = analog_for(title, comp, idx, idf, th)
        a_title, a_chan, a_views, a_score = (an or ('', '', 0, 0.0))
        s_analog = min(a_views / base, 3.0) / 3.0 * 5 if a_views else 0

        score = round(s_views + s_lift + s_events + s_dur + s_type + s_analog, 1)

        # suggested title (draft Ã¢â‚¬â€ footage se verify karna, handbook rule)
        order = ['pit', 'helicopter', 'motorcycle', 'spike', 'truck', 'crash', 'foot', 'gun',
                 'wrongway', 'multi', 'rural', 'night', 'city', 'highway', 'stolen']
        pick = next((k for k in order if k in th and k in TITLE_TPL), '')
        sug = TITLE_TPL.get(pick, '')

        age = ''
        if v.get('upload_date'):
            try:
                age = (today - datetime.date.fromisoformat(v['upload_date'])).days
            except Exception:
                age = ''

        rows.append({
            'video_id': v['video_id'], 'channel': v.get('channel', ''), 'handle': v.get('handle', ''),
            'channel_type': v.get('channel_type', ''), 'state': v.get('state', ''),
            'title': title, 'url': v.get('url', ''),
            'duration': C.hms(dur), 'duration_sec': dur,
            'upload_date': v.get('upload_date', ''), 'age_days': age, 'views': vw,
            'terrain': '|'.join(tg['terrain']), 'event': '|'.join(tg['event']),
            'daynight': '|'.join(tg['daynight']), 'themes': '|'.join(sorted(th)),
            'theme_lift': tlift, 'score': score, 'tier': '',
            'analog_title': a_title, 'analog_channel': a_chan, 'analog_views': a_views,
            'analog_match': a_score,
            'suggested_title': sug,
            'title_note': 'draft Ã¢â‚¬â€ footage se verify karo' if sug else '',
            'used': 0,
        })

    # channel-hint tags: channel ka naam hi bata deta hai (air support / helicopter channels)
    CHANNEL_HINT = {'helicopter': re.compile(r'helicopter|air support|air unit|aviation|flir|chopper|airborne|police air', re.I)}
    n_hint = 0
    for r in rows:
        for tag, rx in CHANNEL_HINT.items():
            if rx.search(r.get('channel') or ''):
                have = set((r['themes'] or '').split('|'))
                if tag not in have:
                    r['themes'] = '|'.join(sorted(have | {tag}))
                    n_hint += 1
    if n_hint:
        print(f'channel-hint tags: {n_hint} rows')

    # description tags (enrich.py) — un-tagged clips ko lane mein laao
    dtags = {r['video_id']: r['tags'] for r in C.load_csv(os.path.join(C.LIB, 'desc_tags.csv')) if r.get('tags')}
    if dtags:
        n_add = 0
        for r in rows:
            extra = dtags.get(r['video_id'])
            if not extra:
                continue
            have = set((r['themes'] or '').split('|'))
            add = set(extra.split('|'))
            if not add <= have:
                r['themes'] = '|'.join(sorted(have | add))
                n_add += 1
        print(f'description tags: {n_add} rows ko naye themes mile')

    # quantile tiers (ustad ke distribution jaisa: A ~1%, B ~6%, C ~23%, D baqi)
    scores = sorted(r['score'] for r in rows)
    n = len(scores)
    def q(p):
        return scores[min(n - 1, int(n * p))] if scores else 0
    a_th, b_th, c_th = q(0.99), q(0.93), q(0.70)
    for r in rows:
        r['tier'] = 'A' if r['score'] >= a_th else 'B' if r['score'] >= b_th else 'C' if r['score'] >= c_th else 'D'
    rows.sort(key=lambda r: -r['score'])

    C.save_csv(C.INDEX, rows)
    C.save_json(C.THEMES_JSON, {'baseline_median_views': base, 'lift': lift,
                                'corpus': len(comp), 'built': datetime.date.today().isoformat()})

    tiers = collections.Counter(r['tier'] for r in rows)
    print('tiers:', dict(tiers), '| A+B =', tiers['A'] + tiers['B'])
    print('analog mila:', sum(1 for r in rows if r['analog_views']))
    print('theme lift:', dict(sorted(lift.items(), key=lambda kv: -kv[1])))
    print('wrote', C.INDEX)

    with open(os.path.join(C.DOCS, 'THEME-LIFT.md'), 'w', encoding='utf-8') as f:
        f.write('# Theme lift Ã¢â‚¬â€ competitor corpus se (median views, baseline = %d)\n\n' % base)
        f.write('| Theme | Lift | Matlab |\n|---|---|---|\n')
        for k, v in sorted(lift.items(), key=lambda kv: -kv[1]):
            f.write(f'| {THEME_LABELS.get(k,k)} | {v}x | {"chase karo" if v >= 1.3 else "theek" if v >= 0.9 else "saturated"} |\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())


