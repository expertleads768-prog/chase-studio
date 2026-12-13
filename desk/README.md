# DESK — rozana naye uploads (aur dashboard)

## 1. Naye uploads (CLI)
```bash
python tools/desk.py scan --days 30        # saare use=yes channels ka RSS
python tools/desk.py report                # pichhle runs ka record
python tools/desk.py scan --dry            # kuch likho nahi, sirf dikhao
```
- RSS `channel_id` se aata hai (`library/raw/*.json` mein pehle se hoti hai).
- RSS YouTube bot-block nahi karta (ustad ke guide ka sabak: GitHub Actions ka IP block hota hai, RSS nahi).
- Sirf **chase-candidate** titles ka metadata (yt-dlp) liya jata hai — is liye 400 channels ~4 minute.
- Shorts skip. Naya row `library/videos.csv` mein.

Iske baad: `python tools/build_index.py && python tools/dedupe.py && python tools/audit.py`
(ya seedha `python tools/update.py`).

## 2. Dashboard (static)
```bash
python tools/desk_site.py            # desk/site/index.html
python tools/desk_site.py --open     # browser mein kholo
```
Dikhata hai: stats (clips/channels/states/tiers), top A/B clips (score + analog), naye uploads (30 din),
aur search box (offline chalta hai). `desk/site/clips.json` bhi banti hai (programmatic use).

## 3. Rozana chalane ka tareeqa
Windows Task Scheduler (owner banaye, `.bat` nahi — AGENTS.md rule):
```
schtasks /create /tn "chase-studio desk" /sc daily /st 05:00 ^
  /tr "cmd /c cd /d \"D:\Main Pipeline\Claude\chase-studio\" && python tools\update.py >> library\update.log 2>&1"
```

## Kya NAHI hota
- Video download (desk sirf metadata laata hai).
- Score ka faisla (woh `build_index.py` karta hai).
- Purani rows delete (dedupe mark karta hai, hatata nahi).
