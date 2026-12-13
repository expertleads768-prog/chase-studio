#!/usr/bin/env python3
"""desk_site — library ka static dashboard (ek HTML file, koi server nahi).

  python tools/desk_site.py                 # desk/site/index.html
  python tools/desk_site.py --open          # bana kar browser mein kholo

Kya dikhata hai:
  - stats (clips, channels, states, tiers)
  - naye uploads (pichhle 30 din)
  - top A/B clips (score + competitor analog + views)
  - search box (vanilla JS — offline chalta hai)
"""
import argparse, datetime, json, os, sys, webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C

OUT = os.path.join(C.ROOT, 'desk', 'site')


def rows():
    out = []
    for r in C.load_csv(C.INDEX):
        try:
            r['score'] = float(r['score'] or 0)
            r['views'] = int(r['views'] or 0)
            r['analog_views'] = int(r['analog_views'] or 0)
            r['age_days'] = int(r['age_days']) if str(r.get('age_days') or '').isdigit() else 9999
        except Exception:
            continue
        out.append(r)
    return out


def build(rs):
    today = datetime.date.today()
    tiers = {t: sum(1 for r in rs if r['tier'] == t) for t in 'ABCD'}
    chans = len({r['channel'] for r in rs})
    states = len({r['state'] for r in rs if r['state']})
    recent = [r for r in rs if r['age_days'] <= 30][:60]
    top = sorted([r for r in rs if r['tier'] in ('A', 'B')], key=lambda r: -r['score'])[:120]

    def tr(r):
        return ('<tr>'
                f'<td class="t{t["tier"] if False else r["tier"]}">{r["tier"]}</td>'
                f'<td class="n">{r["score"]:.0f}</td>'
                f'<td><a href="{r["url"]}" target="_blank">{r["title"][:92]}</a></td>'
                f'<td>{r["channel"]}</td>'
                f'<td>{r["state"] or ""}</td>'
                f'<td>{r["duration"]}</td>'
                f'<td class="n">{r["views"]:,}</td>'
                f'<td class="n">{r["analog_views"]:,}</td>'
                f'<td class="th">{(r["themes"] or "").replace("|", " · ")}</td>'
                f'<td class="th">{r["upload_date"]}</td>'
                '</tr>')

    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Chase Studio — library desk</title>
<style>
:root{{--bg:#171A1F;--fg:#F5F5F2;--amber:#FFB000;--dim:#8b8f96}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 Inter,Segoe UI,Arial,sans-serif}}
header{{padding:22px 28px;border-bottom:1px solid #2a2f37;display:flex;gap:28px;align-items:baseline;flex-wrap:wrap}}
h1{{margin:0;font-size:20px;letter-spacing:.4px}}
h1 span{{color:var(--amber)}}
.stat{{color:var(--dim)}} .stat b{{color:var(--fg);font-size:16px}}
main{{padding:20px 28px 60px}}
h2{{font-size:14px;text-transform:uppercase;letter-spacing:1.2px;color:var(--amber);margin:26px 0 10px}}
input{{width:340px;max-width:90%;padding:9px 12px;border-radius:6px;border:1px solid #333a44;background:#1e232b;color:var(--fg)}}
table{{width:100%;border-collapse:collapse;margin-top:10px;font-size:13px}}
th,td{{text-align:left;padding:7px 9px;border-bottom:1px solid #23282f;vertical-align:top}}
th{{color:var(--dim);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.8px}}
td.n{{text-align:right;font-variant-numeric:tabular-nums}}
td.th{{color:var(--dim)}}
td.tA,td.tB{{font-weight:700;color:#0b0d10;text-align:center;border-radius:4px;width:26px}}
td.tA{{background:var(--amber)}} td.tB{{background:#d8dde3}} td.tC,td.tD{{color:var(--dim);text-align:center;width:26px}}
a{{color:var(--fg);text-decoration:none;border-bottom:1px dotted #3c434d}} a:hover{{color:var(--amber)}}
tr:hover td{{background:#1c2129}}
footer{{color:var(--dim);padding:0 28px 40px;font-size:12px}}
</style></head><body>
<header>
  <h1>CHASE <span>STUDIO</span> · library desk</h1>
  <div class="stat">clips <b>{len(rs):,}</b></div>
  <div class="stat">channels <b>{chans}</b></div>
  <div class="stat">states <b>{states}</b></div>
  <div class="stat">A/B <b>{tiers['A'] + tiers['B']}</b> (A {tiers['A']} · B {tiers['B']})</div>
  <div class="stat">built <b>{today.isoformat()}</b></div>
</header>
<main>
  <input id="q" placeholder="search title / channel / theme …" oninput="filt()">
  <h2>Top A/B clips (score)</h2>
  <table id="top"><thead><tr><th>t</th><th>score</th><th>title</th><th>channel</th><th>st</th>
  <th>len</th><th>views</th><th>analog</th><th>themes</th><th>date</th></tr></thead>
  <tbody>{''.join(tr(r) for r in top)}</tbody></table>
  <h2>Naye uploads (30 din)</h2>
  <table id="recent"><thead><tr><th>t</th><th>score</th><th>title</th><th>channel</th><th>st</th>
  <th>len</th><th>views</th><th>analog</th><th>themes</th><th>date</th></tr></thead>
  <tbody>{''.join(tr(r) for r in recent)}</tbody></table>
</main>
<footer>Chase Studio · source: library/index.csv · rules: CLAUDE.md §4 (original source only, credits, no invented facts)</footer>
<script>
function filt(){{
  const q=document.getElementById('q').value.toLowerCase();
  for (const t of ['top','recent']){{
    for (const tr of document.querySelectorAll('#'+t+' tbody tr')){{
      tr.style.display = !q || tr.innerText.toLowerCase().includes(q) ? '' : 'none';
    }}
  }}
}}
</script></body></html>"""
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--open', action='store_true')
    a = ap.parse_args()
    rs = rows()
    if not rs:
        print('index.csv khali hai — pehle build_index.py'); return 1
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, 'index.html')
    html = build(rs)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(html)
    C.save_json(os.path.join(OUT, 'clips.json'),
                [{k: r[k] for k in ('video_id', 'title', 'channel', 'state', 'url', 'duration', 'views',
                                    'score', 'tier', 'themes', 'analog_views', 'upload_date')} for r in rs])
    print(f'wrote {p} ({os.path.getsize(p)/1024:.0f} KB) + clips.json ({len(rs):,} rows)')
    if a.open:
        webbrowser.open('file:///' + p.replace('\\', '/'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
