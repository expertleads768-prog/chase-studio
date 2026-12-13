# Chase Studio templates (T01-T12)

Every template is one folder: `style.json` plus a two-line `README.md`. The engine
reads only `style.json`; nothing about a look is hard-coded in `studio/engine.py`.
Templates differ in **structure** (frame, card position, plate geometry, label
placement, transition, end screen), not just colour.

| ID | Template | Look | Best for | Data it needs |
|---|---|---|---|---|
| T01 | Classic dashcam (`classic-dashcam`) | Full-frame dashcam with a charcoal lower-left CASE card, a 10 px amber edge bar and a 30 px lower-left source credit. | Highway exits, PIT decisions and any case where the footage alone carries the tension. | Script cues and clips only. No telemetry, no map. |
| T02 | Clean minimal (`clean-minimal`) | Unboxed top-left kicker with a 3 px amber edge, hairline labels and a 24 px credit with type shadow only. | Quiet rural cases and long single-take pursuits where the edit should stay invisible. | Script cues and clips only. No telemetry, no map. |
| T03 | News desk (`news-desk`) | Broadcast top strap: a 1560 px charcoal bar with an amber CASE block, amber NEXT straps and a 26 px ticker credit. | Multi-case episodes and county-line handoffs that need a clear on-screen case label. | Script cues and clips; agency display names for the credit ticker. |
| T04 | Case file (`case-file`) | Typewriter paper panel on the right (charcoal on manila) with a top amber rule, paper-chit labels and a paper credit chit. | Records-led cases where incident dates, report numbers and charges carry the story. | Script cues and clips; verified location/date text for every case card. |
| T05 | Speed HUD (`speed-hud`) | Centre-bottom HUD card with an amber outline, amber top labels and a verified speed-gauge slot bottom-right. | Cases with reported or telemetry-confirmed speed where pace is the story. | Script cues and clips; a verified speed figure in data/gauge.json (verified=true + source). Without it the gauge is skipped. |
| T06 | Split analysis (`split-analysis`) | Footage inset in the left 1440 px, permanent charcoal ANALYSIS rail on the right holding the case card and labels. | Tactical explainers where each case needs a visible decision note beside the footage. | Script cues and clips; a short case takeaway (the chapter title) for the rail. |
| T07 | Cinema bars (`cinema-bars`) | 2.39:1 window over black (138 px bars, footage scaled not cropped), card in the top bar, credit and labels in the bottom bar. | Slow-burn rural pursuits that suit a filmic, unhurried read. | Script cues and clips. The source frame is scaled into the window, never cropped, so telemetry and watermarks stay visible. |
| T08 | Night mode (`night-mode`) | Dark graded footage with an ink card upper-right, a 3 px amber underrule, white labels and slow fades to black. | Night pursuits, thermal/helicopter footage and low-light dashcam where full brightness would look false. | Script cues and clips; footage that was actually shot at night or in low light. |
| T09 | Map route (`map-route`) | Upper-left route card with a wide amber edge, labels stacked below and a verified minimap slot bottom-right. | County-line handoffs and terrain cases where the route itself is the explained decision. | Script cues and clips; a verified route map (data/map.json + image, verified=true, attribution). Without it the minimap is skipped. |
| T10 | Helicopter (`helicopter`) | Air-unit telemetry bar across the top (AIR UNIT · CASE n), centre-bottom labels and a 3 px amber underrule. | Helicopter and air-unit footage where the perspective itself is the story. | Script cues and clips; aerial/helicopter footage for the air-unit bar. |
| T11 | Timeline strip (`timeline-strip`) | Footage framed above a 96 px timeline strip; the card sits above it and credit, replay and case labels live inside the strip. | Long multi-case episodes where the viewer should feel the running order and elapsed time. | Script cues and clips; assumes five or six case chapters. |
| T12 | Debrief desk (`debrief-desk`) | Wide 1120 px debrief panel across the lower third with a 72 px amber CASE kicker, plus a recap panel over the end screen. | Season openers, comparison episodes and videos that end on a decision debrief. | Script cues and clips; optional recap line in edit/project_plan.json end_text. |

## Structure at a glance

| ID | Frame | Chapter card | Transition | End screen |
|---|---|---|---|---|
| T01 | full | lower-left - 840x230 at (48,570), slide-left | blur-dark 8s | montage-then-moving |
| T02 | full | upper-left, no box - 620x152 at (72,84), fade | dip-to-colour 8s | full-bleed |
| T03 | full | top strap - 1560x132 at (48,56), slide-down | dip-to-colour 8s | panel |
| T04 | full | right, paper panel - 760x200 at (1080,110), slide-right | wipe 8s | panel |
| T05 | full | bottom-centre - 648x190 at (636,776), slide-up | flash-white 8s | full-bleed |
| T06 | side-panel (480px rail) | right rail - 432x280 at (1464,120), fade | wipe 8s | full-bleed |
| T07 | letterbox (138px bars) | inside top bar - 1000x110 at (48,14), slide-left | dip-to-colour 9s | full-bleed |
| T08 | full | upper-right - 560x200 at (1280,96), slide-right | dip-to-colour 8s | panel |
| T09 | full | upper-left - 700x250 at (48,180), slide-left | wipe 8s | panel |
| T10 | full | full-width top bar - 1920x96 at (0,48), slide-down | blur-dark 8s | panel |
| T11 | bottom-strip (96px strip) | above bottom strip - 780x170 at (48,800), slide-left | wipe 8s | strip |
| T12 | full | wide bottom panel - 1120x240 at (210,760), slide-up | grade-only 8s | panel |

## Palette

All twelve templates use the channel palette: charcoal `#171A1F`, white `#F5F5F2`,
amber `#FFB000`. A template may add neutrals (`ink`, `paper`, `steel`) but the
source credit stays lower-left, uncropped, and no template enables burned-in
captions (the engine refuses a template where `captions.enabled` is true).

## Safe zones and locked rules

- The source credit is lower-left in every template. In-frame credits sit at
  `y = 812` or higher so the source's own bottom telemetry band (GPS/speed/agency
  lines) stays visible; T07 and T11 may use the very bottom because their bars
  and strip are added padding, not a cover.
- Full-width top bars start at `y >= 48` so the source's top banner row and
  timestamp stay visible.
- Frame chrome never crops or covers the footage: `letterbox`, `side-panel` and
  `bottom-strip` scale the whole source frame and add padding around it.
- `captions.enabled` must stay `false` (owner + CHANNEL_MASTER): the engine
  refuses to load a template that turns burned-in captions on.
- Label and credit `x`/`y` are the visible text anchor, like an ASS `\pos`, so a
  plate with more padding grows outward instead of moving the text.

## Text calibration

`type_scale` (0.889 in all twelve) maps a design size to the size libass actually
draws in the original editor. With it, T01's 64 px CASE, 40 px detail, 52 px label
and 30 px credit land on the exact pixel rows and widths of the video-01 render.

## Data slots (speed gauge / minimap)

`gauge` and `minimap` render **only** when the template enables them **and** the
project supplies verified data:

- `data/gauge.json`: `{"verified": true, "value": 118, "unit": "mph", "label": "Reported peak", "source": "MSHP report p.4"}`
- `data/map.json`: `{"verified": true, "image": "data/route.png", "attribution": "Map data (c) OpenStreetMap contributors", "source": "MSHP report map 2"}`

Missing, unverified (`verified` not `true`) or source-less data means the slot is
skipped and `--plan-only` says so. No invented speed and no invented route.

## Commands

```bat
python studio/build.py "D:\YT videos\Police Chase\videos\01-highway-exits" --template T01 --plan-only
python studio/build.py "D:\YT videos\Police Chase\videos\01-highway-exits" --template T05 --plan-only
python studio/build.py "D:\YT videos\Police Chase\videos\01-highway-exits" --template T03
python studio/build.py "D:\YT videos\Police Chase\videos\01-highway-exits" --template T03 --still 23
python studio/build.py "D:\YT videos\Police Chase\videos\01-highway-exits" --template T03 --full
```

`--full` only after the owner approves the 90-second preview. Renders are
CUDA-decode + h264_nvenc only; there is no CPU encode fallback.

## Validation

```bat
python -c "import json,glob;[json.load(open(p,encoding='utf-8')) for p in glob.glob(r'D:\Main Pipeline\Claude\chase-studio\studio\templates\*\style.json')]"
```
