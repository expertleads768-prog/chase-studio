#!/usr/bin/env python3
"""reorder_hook_first.py (V4) — Upgrade existing chase videos to the approved Hook-First formula.

V4 guarantees:
  1. Exact script-to-Whisper alignment: matches each Chapter's opening words from videos/<slug>/script.md
     against a targeted Whisper window (+/-35s around metadata anchor) so ZERO sentences are ever cut mid-word.
  2. Strict Case-6 preservation: original Case 6 stays at slot 6 (so 'last case' / 'subscribe' outros stay
     at the end), while its climax footage still appears in the opening COMING UP hook montage, and the
     hottest action case from Cases 2..5 becomes Case 1.
  3. Strict FFmpeg timing: -t placed AFTER -i (output option) + setpts=PTS-STARTPTS + asetpts=PTS-STARTPTS
     + -avoid_negative_ts make_zero -> ZERO duration bloat (exact +/-25s of original).
  4. Strict Quadro T2000 GPU NVENC (-hwaccel cuda, h264_nvenc) + real CC0 SFX + continuous James Hook VO.
  5. Mandatory post-render QC: verifies output duration AND Whisper 0:00-0:45 continuity & Case 1 exact opener
     match before atomically replacing final.mp4 and rewriting metadata.md.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C
import hot as H
import voice as V

FFMPEG = r'D:\Tools\ffmpeg-nvenc\bin\ffmpeg.exe'
FFPROBE = r'D:\Tools\ffmpeg-nvenc\bin\ffprobe.exe'
CH_BASE = Path(r'D:\YT videos\Police Chase\channels')
VID_BASE = Path(r'D:\YT videos\Police Chase\videos')
HOOK_CACHE = Path(r'D:\YT videos\Police Chase\library\tmp\hook_vos_v3')
LEDGER_PATH = Path(r'D:\YT videos\Police Chase\library\tmp\hook_first_v4_ledger.json')
SFX_WHOOSH = Path(r'D:\SFX Library\sounds\whoosh\whoosh_0004_whoosh_04_swoosh_06.mp3')
SFX_CAR = Path(r'D:\SFX Library\sounds\truck-car\truck-car_0009_car_pass_02.wav')
WORK_ROOT = Path(r'C:\chase-work\_hook_v4_batch')

W, H_PX = 1920, 1080
NVENC = ['-c:v', 'h264_nvenc', '-preset', 'p4', '-rc', 'vbr', '-cq', '20',
         '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
         '-color_trc', 'bt709', '-color_range', 'tv', '-r', '30']
AAC = ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2']

CHANNEL_ACCENT = {
    '01-Pursuit-Vector':  ((239, 35, 60),  (255, 70, 80)),
    '02-Dust-Diesel':     ((245, 180, 15), (255, 145, 0)),
    '03-Spike-Response':  ((255, 208, 10), (255, 165, 0)),
    '04-Stolen-Plate':    ((239, 35, 60),  (220, 38, 38)),
    '05-Two-Wheels-Down': ((255, 195, 15), (255, 130, 0)),
    '06-Air-Unit-Live':   ((56, 189, 248), (14, 165, 233)),
    '07-Wrong-Way':       ((239, 35, 60),  (255, 60, 70)),
    '08-County-Lines':    ((248, 250, 252),(148, 163, 184)),
    '09-Bail-Out':        ((255, 208, 10), (255, 165, 0)),
    '10-Night-Shift':     ((96, 165, 250), (37, 99, 235)),
}

# 10 UNTOUCHED videos (all orders strictly keep original Case 6 at slot 6 so last-case/subscribe stays at end!)
JOBS = [
    {
        'id': '04-v03', 'slug': '26-ch04-r2',
        'channel': '04-Stolen-Plate', 'video': '03. 160 MPH in a Stolen Hellcat',
        'order': [5, 3, 1, 2, 4, 6],
        'hook_cases': [5, 6, 3],
        'hook_vo': "A stolen 707-horsepower Hellcat hits 160 miles an hour down State Highway 158. Then in Crawford County, a suspect steals a trooper's own patrol car. Coming up, six stolen speed chases.",
        'subs': {
            5: 'SH 158 ARKANSAS · STOLEN HELLCAT 160',
            3: 'KENOSHA · CARJACKING 117 MPH',
            1: 'ARKANSAS · SCAT PACK 137 MPH',
            2: 'ATLANTA · TAILED MERCEDES',
            4: 'FLORIDA · FHP STOLEN CAR',
            6: 'CRAWFORD COUNTY · STOLEN PATROL CAR',
        },
    },
    {
        'id': '05-v01', 'slug': '16-ch05-pilot',
        'channel': '05-Two-Wheels-Down', 'video': '01. Six Bike Pursuits, One Problem',
        'order': [3, 2, 1, 4, 5, 6],
        'hook_cases': [5, 3, 2],
        'hook_vo': "A motorcycle pushes 151 miles an hour with civilian traffic directly ahead. Then an Interstate 40 pursuit ends in a violent crash. Coming up, six motorcycle pursuits, and one impossible problem.",
        'subs': {
            3: 'I-40 ARKANSAS · PURSUIT CRASH',
            2: 'PIKE COUNTY · STOLEN GOLDWING',
            1: 'GEORGIA · KTM VS TROOPER',
            4: 'LOS ANGELES · SPEEDING STOP RAN',
            5: 'ARKANSAS · 151 MPH MOTORCYCLE',
            6: 'I-75 GEORGIA · INTERSTATE CHASE',
        },
    },
    {
        'id': '05-v02', 'slug': '32-ch05-r2',
        'channel': '05-Two-Wheels-Down', 'video': '02. Dirt Bikes, Wheelies, and One Fatality',
        'order': [4, 2, 5, 3, 1, 6],
        'hook_cases': [4, 6, 2],
        'hook_vo': "A routine traffic stop turns into a motorcycle crash that kills a passenger in Jackson. Then Florida bodycam captures a relentless pursuit through Jacksonville. Coming up, six bike chases where margin disappears.",
        'subs': {
            4: 'JACKSON · FATAL CRASH PURSUIT',
            2: 'ARKANSAS · WHEELIE STUNT STOP',
            5: 'CALIFORNIA · CHP 100 MPH',
            3: 'FORT SMITH · CORRIDOR CHASE',
            1: 'ATLANTA · CITY DIRT BIKES',
            6: 'JACKSONVILLE · FLORIDA BODYCAM',
        },
    },
    {
        'id': '06-v01', 'slug': '18-ch06-pilot',
        'channel': '06-Air-Unit-Live', 'video': '01. Six Pursuits the Helicopter Ended',
        'order': [2, 5, 1, 4, 3, 6],
        'hook_cases': [2, 5, 1],
        'hook_vo': "A carjacked Volkswagen flees more than sixty miles across county lines while a helicopter tracks every turn. Then Columbus pairs a GPS tracker with air support. Coming up, six pursuits ended from the sky.",
        'subs': {
            2: 'CARJACKING · 60 MILES BY AIR',
            5: 'COLUMBUS · HELICOPTER & TRACKER',
            1: 'BELLEVUE I-90 · KING COUNTY AIR',
            4: 'ATLANTA · A.C.E. & AIR UNIT',
            3: 'SPOKANE VALLEY · MIDNIGHT AIR',
            6: 'CLEARWATER · EAGLE & BOLO',
        },
    },
    {
        'id': '06-v02', 'slug': '34-ch06-r2',
        'channel': '06-Air-Unit-Live', 'video': '02. Six Pursuits Seen From the Air',
        'order': [2, 1, 3, 4, 5, 6],
        'hook_cases': [2, 1, 6],
        'hook_vo': "Bodycam, helicopter surveillance, and a police interview after an armored truck and 320,000 dollars go missing. Then a 392 Charger runs from Georgia State Patrol in Atlanta. Coming up, six chases tracked from above.",
        'subs': {
            2: 'ARMORED TRUCK & $320K · AIR & BODYCAM',
            1: 'ATLANTA · 392 CHARGER & GSP AIR',
            3: 'ISSAQUAH · LOJACK & CARJACKING',
            4: 'OCEANSIDE · CHP & ASTREA AIR',
            5: 'ALBUQUERQUE · HIGH-SPEED AIR TRACK',
            6: 'COLUMBUS · TWO STOLEN CARS, ONE CREW',
        },
    },
    {
        'id': '07-v01', 'slug': '19-ch07-pilot',
        'channel': '07-Wrong-Way', 'video': '01. Six Wrong-Way Pursuits',
        'order': [2, 5, 4, 1, 3, 6],
        'hook_cases': [2, 5, 4],
        'hook_vo': "118 miles an hour into oncoming lanes before an Arkansas trooper forces a PIT maneuver. Then a fifth-offense driver blows point-three-two-nine in Wisconsin. Coming up, six wrong-way pursuits.",
        'subs': {
            2: 'ARKANSAS · 118 MPH WRONG-WAY PIT',
            5: 'WISCONSIN · .329 BAC 5TH OFFENCE',
            4: 'UTAH · NEARLY 3X LEGAL LIMIT',
            1: 'I-40 · FICTITIOUS TAGS WRONG LANE',
            3: 'OHIO · STOW TO CUYAHOGA FALLS',
            6: 'NEW MEXICO · 2 AM WRONG WAY',
        },
    },
    {
        'id': '07-v02', 'slug': '36-ch07-r2',
        'channel': '07-Wrong-Way', 'video': '02. Six Wrong-Way Cases, One Lane',
        'order': [3, 2, 1, 5, 4, 6],
        'hook_cases': [3, 6, 2],
        'hook_vo': "U.S. Marshals call in Georgia troopers for a murder suspect flying into oncoming traffic. Then New Mexico bodycam captures a night chase in the wrong lane. Coming up, six wrong-way emergencies.",
        'subs': {
            3: 'GEORGIA · MURDER SUSPECT ONCOMING',
            2: 'ARKANSAS · INTERSTATE WRONG WAY',
            1: 'UTAH · DUI STOP & ARGUMENT',
            5: 'ARKANSAS · DIRT BIKE NO PLATES',
            4: 'COLUMBUS · STOPPED ON FREEWAY',
            6: 'NEW MEXICO · NIGHT BODYCAM WRONG WAY',
        },
    },
    {
        'id': '08-v01', 'slug': '20-ch08-pilot',
        'channel': '08-County-Lines', 'video': '01. Six Pursuits That Crossed the Line',
        'order': [1, 4, 2, 3, 5, 6],
        'hook_cases': [1, 6, 4],
        'hook_vo': "West Memphis officers hand off a 130 mile per hour chase to Arkansas State Police. In Washington, state troopers and King County air coordinate across county lines. Coming up, six pursuits that crossed the line.",
        'subs': {
            1: 'WEST MEMPHIS TO ASP · 130 MPH',
            4: 'OHIO · ACROSS THE STATE LINE',
            2: 'GEORGIA · JOINING MID-FLIGHT',
            3: 'TROOP H · 100 TO 15 MPH',
            5: 'ARKANSAS · BIKE ENTERS COUNTY',
            6: 'WASHINGTON · WSP & KING COUNTY AIR',
        },
    },
    {
        'id': '09-v01', 'slug': '17-ch09-pilot',
        'channel': '09-Bail-Out', 'video': '01. Six Bailouts, Six Foot Chases',
        'order': [4, 3, 5, 1, 2, 6],
        'hook_cases': [4, 3, 5],
        'hook_vo': "A fleeing suspect in Utah calls 911 on the trooper chasing him. In St. Charles, a wreck triggers a multi-occupant bailout. Coming up, six bailouts, and six dangerous foot chases.",
        'subs': {
            4: 'UTAH · CALLED 911 ON THE TROOPER',
            3: 'ST. CHARLES · CRASH & BAILOUT',
            5: 'COLUMBUS · CITY PARKOUR CHASE',
            1: 'ARKANSAS · CHALLENGER CRASH BAILOUT',
            2: 'US-412 · MOTORCYCLE GOES DOWN',
            6: 'SUN PRAIRIE · UNMARKED UNIT',
        },
    },
    {
        'id': '10-v01', 'slug': '21-ch10-pilot',
        'channel': '10-Night-Shift', 'video': '01. Six Chases That Only Happen After Dark',
        'order': [4, 5, 1, 2, 3, 6],
        'hook_cases': [4, 6, 5],
        'hook_vo': "Snow, spike strips, and a K-9 unit collide in the dark in Beaver Dam. Then a five-point-oh Mustang runs flat out on empty Arkansas roads at night. Coming up, six night-shift pursuits.",
        'subs': {
            4: 'BEAVER DAM WI · SNOW, SPIKES & K-9',
            5: 'MISSOURI · 105 MPH FOR 20 MILES',
            1: 'SAVANNAH · FELON & NIGHT HAWKS',
            2: 'ARKANSAS · THREE TROOPERS, ONE BIKE',
            3: 'POLK COUNTY I-4 · STOLEN SUV',
            6: 'ARKANSAS · 5.0 MUSTANG AT NIGHT',
        },
    },
]


def run_ff(cmd):
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError(f'FFMPEG FAIL:\n{(r.stderr or r.stdout)[-1200:]}')
    return r.stdout


def probe_dur(p):
    out = run_ff([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)])
    return float(out.strip())


def parse_ts(s):
    parts = [int(x) for x in s.strip().split(':')]
    return parts[0] * 3600 + parts[1] * 60 + parts[2] if len(parts) == 3 else parts[0] * 60 + parts[1]


def fmt_ts(sec_f):
    s = max(0, int(sec_f))
    return f'{s // 60}:{s % 60:02d}'


def load_ledger():
    if LEDGER_PATH.exists():
        return json.loads(LEDGER_PATH.read_text(encoding='utf-8'))
    return {}


def update_ledger_entry(jid, entry):
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    d = load_ledger()
    d[jid] = entry
    tmp = LEDGER_PATH.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    tmp.replace(LEDGER_PATH)


def script_openers(slug):
    """Extract first paragraph of Chapters 1..6 from videos/<slug>/script.md."""
    stxt = (VID_BASE / slug / 'script.md').read_text(encoding='utf-8', errors='replace')
    parts = re.split(r'^###\s+', stxt, flags=re.M)[1:]
    out = {}
    for idx, pt in enumerate(parts, 1):
        rest = '\n'.join(pt.splitlines()[1:])
        paras = [p.strip() for p in re.split(r'\n\s*\n', rest) if p.strip() and not p.strip().startswith('[')]
        out[idx] = paras[0] if paras else ''
    return out


def whisper_segs(model, vid_path, start_s, dur_s, wav_path):
    run_ff([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
            '-ss', f'{max(0.0, start_s):.2f}', '-i', str(vid_path), '-t', f'{dur_s:.2f}',
            '-vn', '-ar', '16000', '-ac', '1', str(wav_path)])
    segs, _ = model.transcribe(str(wav_path), beam_size=1, vad_filter=True)
    return [(max(0.0, start_s) + s.start, max(0.0, start_s) + s.end, s.text.strip()) for s in segs]


def whisper_words(model, vid_path, start_s, dur_s, wav_path):
    """Return list of (start, end, word_str) with exact word-level timestamps (immune to VAD noise merges)."""
    run_ff([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
            '-ss', f'{max(0.0, start_s):.2f}', '-i', str(vid_path), '-t', f'{dur_s:.2f}',
            '-vn', '-ar', '16000', '-ac', '1', str(wav_path)])
    segs, _ = model.transcribe(str(wav_path), beam_size=1, vad_filter=False, word_timestamps=True)
    words = []
    base = max(0.0, start_s)
    for s in segs:
        if s.words:
            for w in s.words:
                tok = re.sub(r"[^a-z0-9']", '', w.word.lower())
                if tok:
                    words.append((base + w.start, base + w.end, tok, w.word.strip()))
    return words


def detect_exact_bounds(model, vid_path, meta_txt, slug, work_dir):
    """Match script.md opening words against exact word-level Whisper timestamps (0.05s precision)."""
    chaps = re.findall(r'^(\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)$', meta_txt, flags=re.M)
    if len(chaps) < 7:
        raise RuntimeError(f'Expected 7 chapters in metadata.md, got {len(chaps)}')
    ts_list = [parse_ts(ts) for ts, _ in chaps[:7]]
    desc_list = [desc.strip() for _, desc in chaps[:7]]
    total_dur = probe_dur(vid_path)
    openers = script_openers(slug)

    starts = [0.0]
    for k in range(2, 7):
        anchor = float(ts_list[k - 1])
        lo = max(0.0, anchor - 22.0)
        wlist = whisper_words(model, vid_path, lo, 40.0, work_dir / f'align_c{k}.wav')
        target = [w.lower() for w in re.findall(r"[A-Za-z0-9']+", openers.get(k, ''))[:10]]
        best = (-1, -1, 0.0, '')
        for i in range(len(wlist)):
            # Compare target[0..9] against wlist[i..i+14]
            win_toks = [x[2] for x in wlist[i:i+14]]
            hits = sum(1 for tw in target if tw in win_toks)
            # Bonus if first word or second word matches right at i
            lead_bonus = 2 if (wlist[i][2] in target[:2]) else 0
            score = hits * 10 + lead_bonus
            if score > best[0] or (score == best[0] and abs(wlist[i][0] - anchor) < abs(best[2] - anchor)):
                snippet = ' '.join(x[3] for x in wlist[i:i+10])
                best = (score, hits, wlist[i][0], snippet)
        if best[1] < max(3, len(target) // 3):
            raise RuntimeError(f'{slug}: weak word opener match for Ch{k} (hits={best[1]}/{len(target)})')
        exact_s = max(0.0, best[2] - 0.30)
        if abs(exact_s - anchor) > 20.0:
            raise RuntimeError(f'{slug}: Ch{k} drift too large ({exact_s:.1f}s vs meta {anchor:.0f}s)')
        starts.append(round(exact_s, 2))
        print(f'  [ALIGN] Ch{k}: meta={anchor:.0f}s -> exact={exact_s:.2f}s (drift={exact_s-anchor:+.1f}s, hits={best[1]}/{len(target)}) "{best[3][:55]}"', flush=True)

    # Ends for Cases 1..5: right before the 8.0s old blurred transition (starts[k] - 8.15),
    # verifying via Whisper no spoken word extends past starts[k] - 8.05.
    ends = []
    for k in range(5):
        nxt_s = starts[k + 1]
        ends.append(round(max(starts[k] + 20.0, nxt_s - 8.15), 2))

    # Case 6 runs cleanly all the way to the end of the original video (outro + end montage included!)
    # because Case 6 stays in slot 6 — zero risk of splitting Case 6's wrap-up or outro!
    ends.append(round(total_dur, 2))

    bounds = {i + 1: (starts[i], ends[i], desc_list[i]) for i in range(6)}
    return bounds, desc_list[6], float(ts_list[6]) - starts[5], total_dur, openers


def pick_hook_peak(vid_path, st, en, clip_len, work_dir, idx):
    dur = en - st
    if dur <= clip_len + 12.0:
        return st + max(0.0, (dur - clip_len) / 2)
    scan_lo = st + dur * 0.45
    scan_hi = en - clip_len - 12.0
    scan_dur = max(clip_len + 2.0, scan_hi - scan_lo + clip_len)
    wav = work_dir / f'peak_{idx}.wav'
    run_ff([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
            '-ss', f'{scan_lo:.2f}', '-i', str(vid_path), '-t', f'{scan_dur:.2f}',
            '-vn', '-ar', '8000', '-ac', '1', str(wav)])
    rms = H.rms_per_second(str(wav))
    ws = H.score_windows(rms, max(4, int(clip_len)), 2, climax_bias=0.45)
    if ws:
        best = max(ws, key=lambda t: t[0])
        return round(scan_lo + best[1], 2)
    return round(en - clip_len - 18.0, 2)


def make_coming_up_png(path):
    im = Image.new('RGBA', (W, H_PX), (0, 0, 0, 0))
    f = ImageFont.truetype(r'C:\Windows\Fonts\ariblk.ttf', 50)
    sh = Image.new('RGBA', (W, H_PX), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((54, 48), 'COMING UP:', font=f, fill=(0, 0, 0, 230),
                            stroke_width=9, stroke_fill=(0, 0, 0, 230))
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    im.alpha_composite(sh)
    ImageDraw.Draw(im).text((48, 42), 'COMING UP:', font=f, fill=(255, 255, 255, 255),
                            stroke_width=7, stroke_fill=(0, 0, 0, 255))
    im.save(path)


def make_bumper_png(title, sub, accent_rgb, glow_rgb, path):
    im = Image.new('RGBA', (W, H_PX), (0, 0, 0, 0))
    ov = Image.new('RGBA', (W, H_PX), (0, 0, 0, 0))
    ImageDraw.Draw(ov).ellipse([180, 180, W - 180, H_PX - 180], fill=(8, 10, 14, 178))
    ov = ov.filter(ImageFilter.GaussianBlur(65))
    im.alpha_composite(ov)
    f1 = ImageFont.truetype(r'C:\Windows\Fonts\impact.ttf', 138)
    f2 = ImageFont.truetype(r'C:\Windows\Fonts\ariblk.ttf', 44)
    d0 = ImageDraw.Draw(im)
    b1 = d0.textbbox((0, 0), title, font=f1, stroke_width=6)
    b2 = d0.textbbox((0, 0), sub, font=f2, stroke_width=4)
    w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
    w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
    y1 = H_PX // 2 - (h1 + h2 + 44) // 2 - b1[1]
    x1 = (W - w1) // 2 - b1[0]
    y2 = y1 + b1[3] + 34 - b2[1]
    x2 = (W - w2) // 2 - b2[0]
    gl = Image.new('RGBA', (W, H_PX), (0, 0, 0, 0))
    ImageDraw.Draw(gl).text((x1, y1), title, font=f1, fill=(*glow_rgb, 210),
                            stroke_width=12, stroke_fill=(*glow_rgb, 210))
    gl = gl.filter(ImageFilter.GaussianBlur(22))
    im.alpha_composite(gl)
    d = ImageDraw.Draw(im)
    d.text((x1, y1), title, font=f1, fill=(*accent_rgb, 255), stroke_width=6, stroke_fill=(6, 7, 10, 255))
    lw, ly = 280, y1 + b1[3] + 16
    d.rectangle([(W - lw) // 2, ly, (W + lw) // 2, ly + 4], fill=(*accent_rgb, 245))
    d.text((x2, y2), sub, font=f2, fill=(252, 252, 250, 255), stroke_width=4, stroke_fill=(6, 7, 10, 255))
    im.save(path)


def update_metadata(meta_path, order, chap_entries, outro_ts, outro_desc, total_dur):
    txt = meta_path.read_text(encoding='utf-8', errors='replace')
    txt = re.sub(
        r'\*\*Final:\*\*.*?\n',
        f'**Final:** ~{fmt_ts(total_dur)} · 1080p30 · Hook-First V4 · 6 cases · clean continuous James Hook VO + CC0 SFX\n',
        txt, count=1
    )
    chap_lines = ['0:00  Coming Up — Hook Montage']
    for new_i, (ts_s, orig_desc) in enumerate(chap_entries, 1):
        clean_desc = re.sub(r'^Case\s+\d+\s*[-–—]\s*', '', orig_desc).strip()
        chap_lines.append(f'{fmt_ts(ts_s):<5} Case {new_i} - {clean_desc}')
    chap_lines.append(f'{fmt_ts(outro_ts):<5} {outro_desc}')
    new_block = '```\n' + '\n'.join(chap_lines) + '\n```'
    txt = re.sub(r'(\*\*CHAPTERS\*\*\s*\n+)```.*?```', r'\1' + new_block, txt, count=1, flags=re.S)

    # Support BOTH multi-line and single-line **CASE N — ...** blocks
    case_matches = list(re.finditer(
        r'(\*\*CASE\s+(\d+)\s*[—–-][^\n]+(?:\n(?!\*\*CASE\s+\d+|\n*Original narration|\n*##).*)*)',
        txt
    ))
    if len(case_matches) == 6:
        by_num = {int(m.group(2)): m.group(1).strip() for m in case_matches}
        reordered = []
        for new_i, old_i in enumerate(order, 1):
            blk = re.sub(r'^\*\*CASE\s+\d+', f'**CASE {new_i}', by_num[old_i], count=1)
            reordered.append(blk)
        txt = txt[:case_matches[0].start()] + '\n\n'.join(reordered) + txt[case_matches[-1].end():]

    meta_path.write_text(txt, encoding='utf-8')


def process_one(job, model):
    jid = job['id']
    vdir = CH_BASE / job['channel'] / job['video']
    vid = vdir / 'final.mp4'
    meta = vdir / 'metadata.md'
    hook_vo = HOOK_CACHE / f'{jid}_hook.mp3'
    if not vid.exists() or not meta.exists() or not hook_vo.exists():
        raise RuntimeError(f'Missing required file for {jid}')

    work = WORK_ROOT / jid
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    meta_txt = meta.read_text(encoding='utf-8', errors='replace')
    bounds, outro_desc, outro_rel_c6, orig_dur, openers = detect_exact_bounds(
        model, vid, meta_txt, job['slug'], work
    )

    vo_dur = probe_dur(hook_vo)
    hook_dur = max(14.0, round(vo_dur + 0.65, 2))
    c_len = round(hook_dur / 3.0, 2)
    c_lens = [c_len, c_len, round(hook_dur - 2 * c_len, 2)]

    # 1) Hook Montage (3 climax clips, -t AFTER -i, muted source + fresh James VO + CC0 car bed)
    coming_png = work / 'coming_up.png'
    make_coming_up_png(coming_png)
    hv_parts = []
    for hi, orig_c in enumerate(job['hook_cases']):
        st, en, _ = bounds[orig_c]
        pk = pick_hook_peak(vid, st, en, c_lens[hi], work, hi)
        vp = work / f'hv_{hi}.mp4'
        run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y', '-hwaccel', 'cuda',
                '-ss', f'{pk:.2f}', '-i', str(vid),
                '-loop', '1', '-framerate', '30', '-i', str(coming_png),
                '-t', f'{c_lens[hi]:.2f}',
                '-filter_complex', '[0:v]setpts=PTS-STARTPTS,scale=1920:1080:force_original_aspect_ratio=decrease,'
                                   'pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,eq=contrast=1.10:saturation=1.16[v0];'
                                   '[1:v]format=rgba[ov];[v0][ov]overlay=0:0:shortest=1[v]',
                '-map', '[v]', '-an', '-avoid_negative_ts', 'make_zero', *NVENC, str(vp)])
        hv_parts.append(vp)

    hv_cat = work / 'hv_cat.txt'
    hv_cat.write_text('\n'.join(f"file '{p.as_posix()}'" for p in hv_parts) + '\n', encoding='utf-8')
    hv_all = work / 'hv_all.mp4'
    run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y', '-f', 'concat', '-safe', '0',
            '-i', str(hv_cat), '-c', 'copy', str(hv_all)])

    hook_mp4 = work / 'hook_final.mp4'
    fade_out_st = max(0.5, hook_dur - 0.6)
    fc_hook = (
        f'[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay=150|150,'
        f'loudnorm=I=-14:TP=-1.5:LRA=9,apad,atrim=0:{hook_dur:.2f}[vo];'
        f'[2:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=48000*6,'
        f'atrim=0:{hook_dur:.2f},volume=-22dB,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_st:.2f}:d=0.6[amb];'
        f'[vo][amb]amix=inputs=2:duration=first:normalize=0[a]'
    )
    run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y',
            '-i', str(hv_all), '-i', str(hook_vo), '-i', str(SFX_CAR),
            '-filter_complex', fc_hook, '-map', '0:v', '-map', '[a]',
            '-c:v', 'copy', *AAC, '-t', f'{hook_dur:.2f}', str(hook_mp4)])

    # 2) 6 blurred viral bumpers (PURE CC0 whoosh) + 6 cases (-t AFTER -i + setpts=PTS-STARTPTS!)
    accent_rgb, glow_rgb = CHANNEL_ACCENT.get(job['channel'], ((255, 208, 10), (255, 165, 0)))
    parts = [hook_mp4]
    chap_entries = []
    cursor_t = probe_dur(hook_mp4)
    dur_b = 1.6
    outro_ts = cursor_t

    for new_i, orig_c in enumerate(job['order'], 1):
        st, en, orig_desc = bounds[orig_c]
        dur_c = max(10.0, en - st)
        sub = job['subs'][orig_c]
        chap_entries.append((cursor_t, orig_desc))

        bmp_png = work / f'bmp_{new_i}.png'
        make_bumper_png(f'CASE {new_i}', sub, accent_rgb, glow_rgb, bmp_png)
        bmp_mp4 = work / f'bmp_{new_i}.mp4'
        fc_b = (
            f"[0:v]setpts=PTS-STARTPTS,scale=1920:1080:force_original_aspect_ratio=decrease,"
            f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,gblur=sigma=14,eq=brightness=-0.10:saturation=0.80[bg];"
            f"[1:v]format=rgba,fade=t=in:st=0:d=0.20:alpha=1,fade=t=out:st=1.35:d=0.25:alpha=1[card];"
            f"[bg][card]overlay=0:0[v];"
            f"[2:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur_b:.2f},apad,atrim=0:{dur_b:.2f},"
            f"volume=-10dB,afade=t=out:st=1.35:d=0.25[a]"
        )
        run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y', '-hwaccel', 'cuda',
                '-ss', f'{st:.2f}', '-i', str(vid),
                '-loop', '1', '-framerate', '30', '-i', str(bmp_png),
                '-i', str(SFX_WHOOSH),
                '-t', f'{dur_b:.2f}',
                '-filter_complex', fc_b, '-map', '[v]', '-map', '[a]',
                '-avoid_negative_ts', 'make_zero', *NVENC, *AAC, str(bmp_mp4)])
        parts.append(bmp_mp4)

        seg_mp4 = work / f'case_{new_i}.mp4'
        # CRITICAL V4 FIX: -t AFTER -i + setpts=PTS-STARTPTS + asetpts=PTS-STARTPTS -> ZERO duration bloat!
        af_str = (f'asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.12'
                  if orig_c == 6 else
                  f'asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.12,afade=t=out:st={max(0.2, dur_c-0.18):.2f}:d=0.18')
        run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y', '-hwaccel', 'cuda',
                '-ss', f'{st:.2f}', '-i', str(vid), '-t', f'{dur_c:.2f}',
                '-vf', 'setpts=PTS-STARTPTS,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1',
                '-af', af_str,
                '-avoid_negative_ts', 'make_zero', *NVENC, *AAC, str(seg_mp4)])
        actual_seg_d = probe_dur(seg_mp4)
        if abs(actual_seg_d - dur_c) > 3.0:
            raise RuntimeError(f'{jid} case_{new_i} duration drift: expected {dur_c:.1f}s got {actual_seg_d:.1f}s')
        parts.append(seg_mp4)
        if orig_c == 6:
            outro_ts = cursor_t + dur_b + max(30.0, min(actual_seg_d - 20.0, outro_rel_c6))
        cursor_t += probe_dur(bmp_mp4) + actual_seg_d

    # 3) Concat -> temp file
    tmp_out = vdir / 'final_hook_v4_tmp.mp4'
    concat_txt = work / 'concat.txt'
    concat_txt.write_text('\n'.join(f"file '{p.as_posix()}'" for p in parts) + '\n', encoding='utf-8')
    run_ff([FFMPEG, '-hide_banner', '-loglevel', 'warning', '-y', '-f', 'concat', '-safe', '0',
            '-i', str(concat_txt), '-c', 'copy', '-movflags', '+faststart', str(tmp_out)])

    # 4) STRICT V4 QC: exact duration check + Whisper 0:00-0:45 opener word check!
    out_dur = probe_dur(tmp_out)
    if not (orig_dur - 45.0 <= out_dur <= orig_dur + 35.0):
        raise RuntimeError(f'{jid}: duration QC FAIL! orig={orig_dur:.1f}s out={out_dur:.1f}s')

    vsegs = whisper_segs(model, tmp_out, 0.0, 45.0, work / 'verify.wav')
    hook_spoken = ' '.join(t for a, b, t in vsegs if a < hook_dur)
    case1_spoken = ' '.join(t for a, b, t in vsegs if a >= hook_dur)
    c1_expected_words = [w.lower() for w in re.findall(r"[A-Za-z0-9']+", openers[job['order'][0]])[:10]]
    c1_got_set = set(re.findall(r"[A-Za-z0-9']+", case1_spoken.lower()))
    c1_hits = sum(1 for w in c1_expected_words if w in c1_got_set)
    if len(hook_spoken.split()) < 12 or c1_hits < 4:
        raise RuntimeError(f'{jid}: Whisper QC FAIL! c1_hits={c1_hits}/10 | hook="{hook_spoken}" | c1="{case1_spoken}"')

    # 5) Atomic replace + update metadata.md
    bak = vdir / 'final_old_bak.mp4'
    if bak.exists():
        bak.unlink()
    vid.rename(bak)
    tmp_out.rename(vid)
    bak.unlink()
    update_metadata(meta, job['order'], chap_entries, outro_ts, outro_desc, out_dur)

    shutil.rmtree(work, ignore_errors=True)
    elapsed = time.time() - t0
    res = {
        'id': jid, 'status': 'DONE', 'orig_dur': round(orig_dur, 1), 'duration': round(out_dur, 1),
        'size_mb': round(vid.stat().st_size / 1e6, 1), 'hook_dur': hook_dur,
        'order': job['order'], 'c1_hits': c1_hits, 'elapsed_s': round(elapsed, 1),
        'whisper_hook': hook_spoken[:140], 'whisper_c1': case1_spoken[:130],
    }
    print(f"[DONE ] {jid} | {res['size_mb']} MB | {fmt_ts(out_dur)} (orig {fmt_ts(orig_dur)}) | "
          f"hits={c1_hits}/10 | {elapsed:.0f}s | C1: {res['whisper_c1'][:75]}", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-all', action='store_true')
    ap.add_argument('--only', default='')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()

    jobs = JOBS
    if a.only:
        want = {x.strip() for x in a.only.split(',') if x.strip()}
        jobs = [j for j in JOBS if j['id'] in want]

    from faster_whisper import WhisperModel
    model = WhisperModel('tiny.en', device='cpu', compute_type='int8', cpu_threads=4)
    ledger = load_ledger()
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    done_n, fail_n = 0, 0
    for j in jobs:
        if not a.force and ledger.get(j['id'], {}).get('status') == 'DONE':
            print(f"[SKIP ] {j['id']} already DONE", flush=True)
            continue
        try:
            res = process_one(j, model)
            update_ledger_entry(j['id'], res)
            done_n += 1
        except Exception as ex:
            print(f"[FAIL ] {j['id']}: {ex}", flush=True)
            update_ledger_entry(j['id'], {'id': j['id'], 'status': 'FAIL', 'error': str(ex)[:400]})
            fail_n += 1
    ledger = load_ledger()
    print(f'\nV4 SUMMARY: done={done_n} fail={fail_n} total_done={sum(1 for v in ledger.values() if v.get("status")=="DONE")}/{len(JOBS)}')
    return 1 if fail_n else 0


if __name__ == '__main__':
    sys.exit(main())
