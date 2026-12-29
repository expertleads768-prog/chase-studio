# `spec.json` Schema — Master Viral Benchmark Builder (`tools/master_builder.py`)

Any AI agent (Antigravity, Claude Code, Cursor) produces the exact 10/10 Chase Studio video format by:
1. Downloading 6 candidate clips + 4×4 visual contact sheets via `tools/fetch_batch.py`.
2. Visually inspecting `map_c1.jpg .. map_c6.jpg` (confirming clear capture/PIT/takedown + spotting NST photo outros at the end).
3. Writing a `spec_<tag>.json` matching this exact schema (see `docs/spec.example.json`).
4. Running `python -X utf8 tools/master_builder.py spec_<tag>.json`.

## Top-Level Keys

| Key | Type | Required | Description |
|---|---|---|---|
| `tag` | string | Yes | Short unique run slug, e.g. `"ch01_ep06"` |
| `channel_name` | string | Yes | Display name, e.g. `"Pursuit Vector"` |
| `lane` | string | Yes | Channel lane, e.g. `"pit+highway"` |
| `template` | string | Yes | Viral template ID (`T25`–`T32`, see `START-HERE-ANTIGRAVITY.md`) |
| `voice_id` | string | Yes | ai33 ElevenLabs voice ID (see channel table in `START-HERE-ANTIGRAVITY.md`) |
| `voice_name` | string | Yes | Human label, e.g. `"James"` |
| `voice_speed` | string | No | Default `"1.2"` |
| `voice_provider` | string | No | `"ai33"` (default if `AI33_KEY` is set) or `"edge"` (free `edge-tts` fallback) |
| `full_dir` | string | Yes | Folder containing `c1.mp4 .. c5.mp4` downloaded by `fetch_batch.py` |
| `dest_dir` | string | Yes | Final output folder where `final.mp4` + `metadata.md` are written |
| `end_text` | string | No | End-screen header (defaults to `<CHANNEL_NAME> DEBRIEF`) |
| `meta_header` | string | Yes | Header line for `metadata.md` |
| `titles` | string[] | Yes | 3 viral YouTube title options (index 0 is `#1` primary) |
| `description` | string | Yes | 2–3 sentence YouTube description (factual, zero clickbait lies) |
| `hooks` | `[case_num, offset_sec][]` | Yes | Exactly 3 climax shots for the `0:00–0:20` Hook Montage (e.g. `[[1, 210], [3, 185], [5, 240]]`) |
| `cases` | Case[] | Yes | Ordered list of 5 complete stories (strongest capture FIRST as Case 1!) |
| `script_blocks` | Block[] | Yes | Ordered narration blocks: `[section_title, case_num, "M:SS", narration_text]` |
| `clean_full_dir` | bool | No | Default `true` — deletes `full_dir` raw downloads automatically after QC |

## `cases[]` Object

```json
{
  "num": 1,
  "card": "INTERSTATE 40 · 134 MPH PIT",
  "credit": "Natural State Transparency",
  "agency": "Arkansas State Police",
  "date": "2026-09-14",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID_11",
  "desc": "Arkansas I-40: 134 MPH Charger Stopped With Textbook PIT",
  "climax_off": 245,
  "acts": [
    ["c1.mp4", 12, 95, 1.0],
    ["c1.mp4", 95, 260, 1.3],
    ["c1.mp4", 260, 410, 1.0]
  ]
}
```

### Continuous-Capture Act Pacing Rules (MANDATORY)
- Every `acts` entry is `[filename, start_sec, end_sec, speed]`.
- **NEVER teleport straight from cruising into handcuffs!** Always keep a **30–60s unbroken `1.0x` lead-up** straight into the PIT/spike/takedown + arrest.
- Use `1.3` speed ONLY on repetitive straight-line highway cruising; use `1.0` on opening setup, climax maneuver, arrest, and suspect interaction.
- Trim out source black intros and agency photo-reel outros (e.g., last 35–45s of NST uploads) using the `map_cN.jpg` timestamps.

## `script_blocks[]` Entries

Each item is a 4-element array:
`[section_label, case_num, src_cue_mmss, narration_text]`

1. **Block 0 (`Cold Open`):** `["Cold Open", 1, "0:00", "40–55 words continuous hook covering the 3 hook clips and ending with 'Coming up, five ...'"]`
2. **Case 1..5 Blocks (6–8 blocks per case):**
   - **First block of every case MUST start with `"Case one."` .. `"Case five."`** (so the typewriter `CASE N` card syncs with spoken audio!).
   - Spread `src_cue_mmss` across the assembled story duration (e.g. `"0:01"`, `"0:48"`, `"1:40"`, `"2:35"`, `"3:30"`, `"4:25"`).
   - **Final block of every case** delivers verified end-of-case charges/outcomes from the official agency report (using `"alleged"` / `"charged with"` — never fabricate!).
   - Keep sentences crisp, analytical, and factual (`docs/COMMENTARY-RULES.md`). Zero repetition!
