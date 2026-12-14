#!/usr/bin/env python3
"""new_templates — T13..T24 (naye layout families, competitor research se).

  python tools/new_templates.py            # banao (existing overwrite nahi)
  python tools/new_templates.py --force
"""
import argparse, copy, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

TPL_ROOT = os.path.join(C.ROOT, 'studio', 'templates')
BASE = 'T01-classic-dashcam'


def plate(x, y, text, size=28, color='white', bg='charcoal', op=0.55, bold=False, upper=False,
          pad_x=12, pad_y=8, font=None):
    return {'x': x, 'y': y, 'text': text, 'font_size': size, 'color': color, 'bg': bg, 'bg_opacity': op,
            'bold': bold, 'uppercase': upper, 'pad_x': pad_x, 'pad_y': pad_y, 'radius': 0,
            'border_width': 0, 'border_color': 'charcoal', 'font': font or 'Arial',
            'shadow': {'enabled': False, 'offset': 2, 'color': '#000000', 'opacity': 0.55}}


SPECS = [
    dict(id='T13', name='raw-feed', label='Raw Feed', anchor='clean',
         look='Footage-first: koi bada card nahi, sirf chhota corner case tag aur 24 px source credit. Hard cuts.',
         best_for='Raw FOIA channels jaisa clean look (Pursuit 101, MO Chases).',
         ch_card=dict(x=36, y=980, w=520, h=64, op=0.0, kick=30, det=22, dur=2.0, anim='fade'),
         credit=dict(x=30, y=1030, size=22, op=0.35), transition='none',
         grade=dict(saturation=1.05, contrast=1.04),
         data_plates=[]),
    dict(id='T14', name='gps-pro', label='GPS Pro', anchor='telemetry',
         look='Top-left GPS/speed block, top-right date, bottom "● REC" + source credit. No big card.',
         best_for='LRHNCash style GPS overlay footage.',
         ch_card=dict(x=730, y=36, w=460, h=80, op=0.0, kick=34, det=24, dur=2.0, anim='fade'),
         credit=dict(x=30, y=1026, size=22, op=0.4), transition='grade-only',
         grade=dict(contrast=1.06, saturation=1.08),
         data_plates=[plate(34, 30, 'GPS {speed}', 34, bold=True, op=0.62),
                      plate(1430, 30, '{date}', 26, color='white', op=0.55),
                      plate(34, 980, '● REC', 26, color='#FF3B30', op=0.5)]),
    dict(id='T15', name='agency-plate', label='Agency Plate', anchor='lower-third',
         look='Neeche agency ka plate: "{agency}" + "CASE n · {speed}", upar chhota case card.',
         best_for='Police Pursuits style agency-branded footage.',
         ch_card=dict(x=44, y=120, w=620, h=120, op=0.82, kick=46, det=30, dur=3.2, anim='slide-left'),
         credit=dict(x=30, y=1010, size=22, op=0.5), transition='blur-dark',
         grade=dict(contrast=1.05),
         data_plates=[plate(34, 936, '{agency}', 40, bold=True, op=0.86, upper=True),
                      plate(34, 1000, 'CASE {case} · {speed}', 26, color='amber', op=0.75)]),
    dict(id='T16', name='trooper-mark', label='Trooper Mark', anchor='watermark',
         look='Upar centre channel watermark, top-left date; koi card nahi.',
         best_for='State Boyzzz style watermark channels.',
         ch_card=dict(x=1400, y=960, w=480, h=70, op=0.0, kick=28, det=22, dur=2.0, anim='fade'),
         credit=dict(x=1400, y=1016, size=22, op=0.4), transition='none',
         grade=dict(saturation=1.06, contrast=1.05),
         data_plates=[plate(700, 30, '{source}', 34, bold=True, op=0.0, upper=True),
                      plate(30, 30, '{date}', 24, op=0.5)]),
    dict(id='T17', name='news-ticker', label='News Ticker', anchor='lower-third',
         look='Neeche news ticker: "{agency} · {speed} · {charges}", top-left red LIVE, top-right case card.',
         best_for='Story-driven reports, multi-agency cases.',
         ch_card=dict(x=1430, y=80, w=450, h=200, op=0.9, kick=52, det=32, dur=3.6, anim='slide-right'),
         credit=dict(x=30, y=1000, size=22, op=0.5), transition='wipe',
         grade=dict(contrast=1.06),
         data_plates=[plate(30, 30, 'LIVE', 26, color='white', bg='#C81E1E', op=0.95, bold=True),
                      plate(30, 990, '{agency}  ·  {speed}  ·  {charges}', 28, op=0.88)]),
    dict(id='T18', name='case-file-card', label='Case File Card', anchor='corner-card',
         look='Upar-right paper card (CASE n + agency), neeche source credit.',
         best_for='Case-heavy episodes (Bail Out, County Lines).',
         ch_card=dict(x=1380, y=90, w=500, h=250, op=0.94, kick=60, det=34, dur=4.0, anim='wipe-curtain'),
         credit=dict(x=30, y=1026, size=22, op=0.4), transition='dip-to-colour',
         grade=dict(contrast=1.04, saturation=1.02),
         data_plates=[plate(30, 30, 'CASE FILE  ·  {agency}', 24, op=0.45)]),
    dict(id='T19', name='flir-air', label='FLIR Air Unit', anchor='hud',
         look='FLIR-grade (low saturation), upar AIR UNIT bar, top-left speed/no telemetry.',
         best_for='Helicopter / air unit channel.',
         ch_card=dict(x=620, y=900, w=680, h=100, op=0.75, kick=40, det=28, dur=3.0, anim='fade'),
         credit=dict(x=30, y=1026, size=22, op=0.35), transition='grade-only',
         grade=dict(saturation=0.35, contrast=1.12, gamma=0.95),
         data_plates=[plate(30, 30, 'AIR UNIT  ·  CASE {case}', 30, bold=True, op=0.6, upper=True),
                      plate(1500, 30, 'SPD {speed}', 30, color='#7CFF9E', op=0.55)]),
    dict(id='T20', name='split-data', label='Split Data', anchor='right-panel',
         look='Right 440 px panel: agency/date/speed/charges/report/source rows.',
         best_for='Analysis-heavy episodes.',
         mode='side-panel', panel_w=440,
         ch_card=dict(x=1440, y=90, w=440, h=210, op=0.9, kick=50, det=30, dur=3.4, anim='fade'),
         credit=dict(x=30, y=1026, size=22, op=0.4), transition='wipe',
         grade=dict(contrast=1.05),
         data_plates=[]),
    dict(id='T21', name='map-route', label='Map Route', anchor='minimap',
         look='Minimap corner + chhota case plate; koi bada card nahi.',
         best_for='County-line / multi-agency routes.',
         minimap=True,
         ch_card=dict(x=44, y=900, w=600, h=120, op=0.82, kick=44, det=28, dur=3.2, anim='slide-up'),
         credit=dict(x=30, y=1026, size=22, op=0.45), transition='wipe',
         grade=dict(contrast=1.05),
         data_plates=[plate(30, 850, 'CASE {case}  ·  {agency}', 24, op=0.55)]),
    dict(id='T22', name='timeline-strip', label='Timeline Strip', anchor='bottom-strip',
         look='Bottom 96 px strip: "TIME IN PURSUIT" + agency; upar chhota card.',
         best_for='Long pursuits, multi-county timelines.',
         mode='bottom-strip', strip_h=96,
         ch_card=dict(x=44, y=140, w=620, h=170, op=0.88, kick=50, det=30, dur=3.4, anim='slide-left'),
         credit=dict(x=30, y=860, size=22, op=0.45), transition='wipe',
         grade=dict(contrast=1.05),
         data_plates=[plate(30, 990, 'TIME IN PURSUIT', 26, color='amber', op=0.0),
                      plate(1400, 990, '{agency}', 26, op=0.0)]),
    dict(id='T23', name='night-ops', label='Night Ops', anchor='dark',
         look='Dark grade, corner clock, "● REC" top-left, chhota corner card.',
         best_for='Night Shift channel.',
         ch_card=dict(x=1380, y=940, w=500, h=90, op=0.7, kick=34, det=24, dur=2.6, anim='fade'),
         credit=dict(x=30, y=1026, size=22, op=0.35), transition='dip-to-colour',
         grade=dict(gamma=0.9, brightness=-0.04, contrast=1.08, saturation=0.92),
         data_plates=[plate(30, 30, '● REC', 26, color='#FF3B30', op=0.55),
                      plate(1480, 30, '{date}', 24, op=0.45)]),
    dict(id='T24', name='bodycam-hud', label='Bodycam HUD', anchor='hud',
         look='Axon-style: top-left REC + date, bottom-left device line, case tag bottom-right.',
         best_for='Bodycam / foot-chase channels.',
         ch_card=dict(x=1380, y=880, w=500, h=100, op=0.7, kick=40, det=26, dur=2.8, anim='fade'),
         credit=dict(x=30, y=1026, size=22, op=0.4), transition='grade-only',
         grade=dict(contrast=1.06, saturation=1.02),
         data_plates=[plate(30, 30, '● REC  ·  AXON BODY 3', 26, color='#FF3B30', op=0.55),
                      plate(1460, 30, '{date}', 26, op=0.5),
                      plate(30, 990, 'SOURCE {source}', 22, op=0.45, upper=True)]),
]


def apply_spec(base, sp):
    j = copy.deepcopy(base)
    j['id'] = sp['id']
    j['name'] = sp['name']
    j['label'] = sp['label']
    j['anchor'] = sp['anchor']
    j['look'] = sp['look']
    j['best_for'] = sp['best_for']
    j['needs'] = 'Script cues + clips ki zaroorat (data plates case_info.json se aate hain).'

    mode = sp.get('mode', 'full')
    fr = j['frame']
    fr['mode'] = mode
    if mode == 'side-panel':
        fr['side_panel']['width'] = sp.get('panel_w', 440)
        fr['side_panel']['title'] = 'CASE FILE'
        fr['side_panel'].update({'body_top': 340, 'row_label_size': 20, 'row_value_size': 28,
                                 'row_gap': 18, 'row_label_color': 'amber', 'row_rule': '#2A2F38'})
    if mode == 'bottom-strip':
        fr['bottom_strip']['height'] = sp.get('strip_h', 96)

    if sp.get('minimap'):
        j['minimap']['enabled'] = True
    if sp.get('gauge'):
        j['gauge']['enabled'] = True

    cc = sp['ch_card']
    c = j['chapter_card']
    c.update({'x': cc['x'], 'y': cc['y'], 'width': cc['w'], 'height': cc['h'],
              'bg_opacity': cc['op'], 'duration_s': cc['dur'], 'animate': cc['anim'],
              'anim_in_s': 0.3, 'anim_out_s': 0.3, 'pad_x': 24, 'pad_y': 12, 'gap': 10})
    c['kicker'].update({'size': cc['kick'], 'prefix': 'CASE ', 'block': False})
    c['detail'].update({'size': cc['det'], 'wrap': 30})

    if 'credit' in sp:
        cr = sp['credit']
        j['credit_plate'].update({'x': cr['x'], 'y': cr['y'], 'font_size': cr['size'],
                                  'bg_opacity': cr['op']})
    j['transition']['type'] = sp.get('transition', 'none')
    g = sp.get('grade') or {}
    j['grade'].update({k: v for k, v in g.items() if k in ('gamma', 'contrast', 'brightness', 'saturation')})
    j['data_plates'] = sp.get('data_plates') or []
    return j


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    base = json.load(open(os.path.join(TPL_ROOT, BASE, 'style.json'), encoding='utf-8'))
    made = 0
    for sp in SPECS:
        folder = os.path.join(TPL_ROOT, f"{sp['id']}-{sp['name']}")
        os.makedirs(folder, exist_ok=True)
        p = os.path.join(folder, 'style.json')
        if os.path.exists(p) and not a.force:
            print('skip', sp['id']); continue
        j = apply_spec(base, sp)
        json.dump(j, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(os.path.join(folder, 'README.md'), 'w', encoding='utf-8').write(
            f"# {sp['id']} · {sp['label']}\n\n**Look:** {sp['look']}\n\n**Best for:** {sp['best_for']}\n")
        made += 1
        print('made', sp['id'], sp['name'])
    print(made, 'templates')
    return 0


if __name__ == '__main__':
    sys.exit(main())
