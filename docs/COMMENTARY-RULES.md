# COMMENTARY RULES — Zero-Repetition Documentary Play-by-Play (Owner Mandate, 15 Dec 2026)

Every new or rebuilt video in `chase-studio` MUST obey these rules strictly. The old template scripts repeated the same lecture phrases across every case and bored viewers.

## 1. BANNED REPETITIVE PHRASES (Zero tolerance — NEVER put in voiceover)
- NEVER say: *"The source does not publish a report with this one, so we are staying with what is visible."*
- NEVER say: *"The charges are allegations until a court decides."* (Put the legal disclaimer ONCE in the YouTube description — NEVER repeat it 6 times in voiceover.)
- NEVER say: *"What this case shows / establishes / adds is..."* or *"What makes this case..."*
- NEVER say: *"That is the part the camera does not show"* / *"That is why channels like this one matter"* / *"officers get judged on later in a review."*
- NEVER repeat the Hook's exact sentence again 2 seconds later at the start of Case 1!

## 2. HOW GREAT VIRAL CHASE COMMENTARY & EDITING IS BUILT (3-Act Continuous Capture Formula)
- **Hook (`0:00–0:15`)**: Tease the wildest moments from across the video WITHOUT copying Case 1's opening sentence. Build curiosity, don't lecture.
- **Act 1 — Setup (`~40–50s`)**: How the stop/chase begins and escalates. Keep suspense — NEVER spoil the ending or charges early.
- **Act 2 — Escalation + `1.3x` Speed-Ramp Bridges**: Show peak maneuvers (ramming, spikes, dust, off-road). For longer straight-road driving stretches connecting to the capture, apply **`1.25x–1.35x` speed ramp** (`setpts=PTS/1.30`, `atempo=1.30`) instead of jarring jump cuts so the viewer stays locked into the chase without getting bored.
- **Act 3a — UNBROKEN CONTINUOUS CAPTURE SEQUENCE (Mandatory!)**: NEVER cut straight from mid-chase to "already cuffed on the ground." Start Act 3 at least **25–40 seconds BEFORE the vehicle stops** so the viewer sees the exact box-in / PIT / driveway cornering / stop → officer jumping out → gunpoint / commands → takedown & cuffs in one continuous sequence!
- **Act 3b — END-OF-CASE CHARGES / OUTCOME WRAP-UP (Final 15–20s)**: Just like `@TotallyOutlaw`, `@MrVajza`, and `@PursuitFiles33`, deliver the verified arrest details, charges, or contraband found **at the very end of the case** over handcuffs / backseat / walk-away footage (never before the capture!). Keep legal presumption disclaimer ONCE in the YouTube description.
- **Let the real footage breathe**: Target **35–42% narration density** (short, punchy 35–55 word blocks spaced over the action). Give live radio, sirens, and officer commands (*"Hands up! Do not move!"*) full room to hit.
- **Zero repetition across cases**: Every case opens differently and never recycles the same closing punchline.
- **Truth lock**: Only state dates, speeds, agencies, charges, and outcomes verified in `facts_*.md` or visible on screen. Never fabricate speeds or court outcomes.

## 3. CALLOUT / TARGET RETICLE RULE
- **NEVER** draw a static fixed-center `"SUSPECT VEHICLE"` box (`tactical_callout.enabled` MUST remain `false` on all templates). Only draw a callout box when real verified coordinates on a specific frame target the actual suspect vehicle.
