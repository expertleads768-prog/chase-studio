import json, os, sys, urllib.request

cfg = os.path.expanduser(r'~\cli-proxy-api\config.yaml')
key = None
for line in open(cfg, encoding='utf-8'):
    line = line.strip()
    if line.startswith('-'):
        key = line.lstrip('- ').strip().strip('"\'')
        if len(key) >= 20:
            break

PROMPT = """You are a YouTube channel naming strategist for a US police-chase dashcam network.

Context:
- Niche: raw police pursuit / dashcam / bodycam footage, 18-20 min compilations, narrated analysis.
- Main competitors: Backup Requested, Blueflash Pursuit, MN Pursuits, Knox Moto, Alta Persecucion, COP PURSUITS,
  Most Dangerous, MOST WANTED US, Police Chase Zone, MO Chases, Chase Cam Pursuits, State Boyzzz.
- Rules: no real person names, no city/state names in the channel name, must be brandable, 2-3 words max,
  not clickbait-spammy, should survive 5 years, easy to say on a voiceover.
- We run 10 channels, each a sub-lane (same library, different angle):
  01 pit+highway, 02 rural/dirt/crash, 03 spike strips, 04 stolen vehicles, 05 motorcycles,
  06 helicopter/air unit, 07 wrong-way drivers, 08 multi-agency/county-line, 09 bailouts/foot chases, 10 night pursuits.

My current proposals and live YouTube handle status:
01 Pursuit Vector @pursuitvector (FREE)
02 Dust & Diesel @dustanddiesel (FREE)
03 Spike Response @spikeresponse (FREE)
04 Stolen Plate @stolenplate (FREE)
05 Two Wheels Down @twowheelsdown (FREE)
06 Air Unit @airunit (TAKEN)
07 Wrong Way Files @wrongwayfiles (FREE)
08 County Line @countyline (TAKEN)
09 Bail Out @bailout (FREE)
10 Night Shift @nightshiftpursuit (FREE)

Task:
1) Verdict on each name: KEEP or CHANGE, one short reason each.
2) For the 2 taken ones, give 3 alternative handle+name pairs each (must be distinct from the taken handle).
3) Flag any name that risks trademark/brand confusion with an existing competitor.
4) Output a final table: channel number | name | handle | one-line positioning.
Keep it tight and practical, no fluff."""

body = json.dumps({'model': 'gemini-4-neon-xhigh', 'messages': [{'role': 'user', 'content': PROMPT}],
                   'temperature': 0.4}).encode()
req = urllib.request.Request('http://127.0.0.1:8317/v1/chat/completions', data=body,
                             headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    data = json.load(r)
text = data['choices'][0]['message']['content']
out = r'D:\Main Pipeline\Claude\chase-studio\docs\channel-names-gemini-review.md'
open(out, 'w', encoding='utf-8').write('# Channel naming — Gemini 4 Neon review\n\n' + text + '\n')
print(text[:3000])
print('\nsaved', out)
