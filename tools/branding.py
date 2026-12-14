#!/usr/bin/env python3
"""branding — channel banner + profile + description + tags (gpt-image-2 art + PIL text).

  python tools/branding.py --list
  python tools/branding.py 01            # ek channel banao
  python tools/branding.py --all

Output: D:\\YT videos\\Police Chase\\channels\\<NN-Name>\\branding\\
        banner-2048x1152.jpg · profile-800.png · description.txt · tags.txt
"""
import argparse, json, os, re, subprocess, sys, textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

BASE = C.CHANNELS_DIR
ART = os.path.join(C.STAGING_DIR, 'branding')
GEN = os.environ.get('CHASE_IMAGE_GEN_SCRIPT') or os.path.expanduser(r'~\cli-proxy-api\scripts\gen-image.ps1')

# per-channel art direction + copy
ART_DIR = {
    '01': ('night highway, long exposure light streaks, distant police lights, dark cinematic, no text, no people',
           'Pursuit Vector', 'Every chase ends somewhere.'),
    '02': ('dust cloud over a dirt backroad at golden hour, tyre tracks, heat haze, cinematic, no text, no people',
           'Dust & Diesel', 'Where the asphalt runs out.'),
    '03': ('wet asphalt close-up with sharp steel spikes across the lane, moody light, shallow depth, no text, no people',
           'Spike Response', 'The strip decides.'),
    '04': ('abandoned parking lot at dusk, single car with a broken window, cold blue light, cinematic, no text, no people',
           'Stolen Plate', 'It was never theirs.'),
    '05': ('motorcycle tyre on wet road at night, motion blur, headlight glow, cinematic, no text, no people',
           'Two Wheels Down', 'Harder to stop.'),
    '06': ('night aerial view of a city grid with a searchlight beam, FLIR green tint edge, cinematic, no text, no people',
           'Air Unit Live', 'Seen from above.'),
    '07': ('highway centre line at dusk, headlights approaching head-on, long shadows, cinematic, no text, no people',
           'Wrong Way', 'Against the traffic.'),
    '08': ('map of county lines on a desk with a radio and a coffee cup, warm lamp light, cinematic, no text, no people',
           'County Lines', 'Four agencies, one road.'),
    '09': ('footpath beside a stopped car, door open, blue lights reflecting on wet ground, cinematic, no text, no people',
           'Bail Out', 'When the car stops.'),
    '10': ('city street at 3am, wet asphalt, red and blue reflections, no cars visible, cinematic, no text, no people',
           'Night Shift', 'Most pursuits start at night.'),
}

TAGS = ('police pursuit, dashcam, bodycam, police chase, high speed chase, pursuit analysis, '
        'stolen car, spike strip, pit maneuver, state patrol')


def pil():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    return Image, ImageDraw, ImageFont, ImageFilter


def font(size, black=True):
    _, _, ImageFont, _ = pil()
    p = C.find_font(bold=True, black=black)
    try:
        return ImageFont.truetype(p, size) if p else ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()


def gen_art(prompt, out, size='1536x1024'):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ps = r'C:\\Program Files\\PowerShell\\7\\pwsh.exe'
    if not os.path.exists(ps):
        ps = 'powershell.exe'
    cmd = [ps, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', GEN, prompt, out, size, 'high']
    subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=900)
    return out


def banner(art, name, tagline, out):
    Image, ImageDraw, ImageFont, ImageFilter = pil()
    im = Image.open(art).convert('RGB')
    tw, th = 2048, 1152
    sc = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
    l, t = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((l, t, l + tw, t + th)).filter(ImageFilter.GaussianBlur(0.4))
    # darken edges for text contrast
    ov = Image.new('L', (tw, th), 0)
    d = ImageDraw.Draw(ov)
    d.rectangle([0, 0, tw, th], fill=90)
    im = Image.composite(Image.new('RGB', (tw, th), (8, 9, 12)), im, ov)
    d = ImageDraw.Draw(im, 'RGBA')
    # safe area: 1235x338 centred
    cx, cy = tw // 2, th // 2
    f1 = font(150)
    while d.textlength(name, font=f1) > 1150 and f1.size > 60:
        f1 = font(f1.size - 8)
    d.text((cx + 5, cy - 40 + 6), name, font=f1, fill=(0, 0, 0, 200), anchor='mm')
    d.text((cx, cy - 40), name, font=f1, fill=(245, 245, 242), anchor='mm')
    f2 = font(52, black=False)
    d.text((cx, cy + 95), tagline, font=f2, fill=(255, 176, 0), anchor='mm')
    d.rectangle([cx - 90, cy + 155, cx + 90, cy + 163], fill=(227, 30, 36))
    im.save(out, quality=92)
    return out


def profile(art, name, out):
    Image, ImageDraw, ImageFont, ImageFilter = pil()
    im = Image.open(art).convert('RGB')
    s = min(im.width, im.height)
    l, t = (im.width - s) // 2, (im.height - s) // 2
    im = im.crop((l, t, l + s, t + s)).resize((800, 800), Image.LANCZOS)
    ov = Image.new('RGBA', (800, 800), (8, 9, 12, 90))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    d = ImageDraw.Draw(im, 'RGBA')
    # big monogram letters
    mono = ''.join(w[0] for w in re.findall(r'[A-Za-z]+', name))[:2].upper()
    f = font(430)
    d.text((400, 350), mono, font=f, fill=(245, 245, 242), anchor='mm', stroke_width=10,
           stroke_fill=(0, 0, 0))
    d.rectangle([160, 600, 640, 612], fill=(227, 30, 36))
    d.text((400, 680), 'POLICE PURSUIT', font=font(46, black=False), fill=(255, 176, 0), anchor='mm')
    im.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('channel', nargs='?')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    chans = json.load(open(os.path.join(C.ROOT, 'channels.json'), encoding='utf-8'))
    if a.list:
        for c in chans:
            print(c['id'], c['name'], c['handle'])
        return 0
    todo = [c for c in chans if a.all or c['id'] == a.channel]
    for ch in todo:
        cid = ch['id']
        art_prompt, name, tagline = ART_DIR[cid]
        slug = f"{cid}-{re.sub(r'[^A-Za-z0-9]+', '-', ch['name']).strip('-')}"
        d = os.path.join(BASE, slug, 'branding')
        os.makedirs(d, exist_ok=True)
        art = os.path.join(ART, f"{cid}-art.png")
        if not os.path.exists(art):
            gen_art(art_prompt, art)
        banner(art, name, tagline, os.path.join(d, 'banner-2048x1152.jpg'))
        profile(art, name, os.path.join(d, 'profile-800.png'))
        desc = (f"{tagline}\n\n{name} is a police pursuit channel built from real dashcam and bodycam footage, "
                f"released by the agencies and uploaders credited in every video. Six cases per episode, "
                f"narrated analysis, no music, no captions, no re-uploads of other creators' edits.\n\n"
                f"New episodes every week. Charges are allegations, and every accused person is presumed innocent "
                f"unless proven guilty in court.\n\nSource credit appears on screen for every clip, with the full "
                f"credit block in the description.\n\nBusiness: {ch['handle']}")
        open(os.path.join(d, 'description.txt'), 'w', encoding='utf-8').write(desc)
        open(os.path.join(d, 'tags.txt'), 'w', encoding='utf-8').write(TAGS + f", {name.lower()}")
        print('branding:', slug)
    return 0


if __name__ == '__main__':
    sys.exit(main())
