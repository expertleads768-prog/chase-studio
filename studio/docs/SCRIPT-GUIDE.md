# SCRIPT-GUIDE — chase commentary script

## Format (video 01 se locked)
| Cheez | Number |
|---|---|
| Video length | **18-25 min** |
| Narration | **50-60% runtime**, ~**80 wpm** → 22 min ke liye **~1,760 words** |
| Cold open | **22 s**, 40-60 words, action pehle, outcome spoiler nahi |
| Har case | setup ~60-90 w, radio/action, outcome ~60 w, **1-2 line analysis** |
| Blocks | 70-110 words (voice blocks; video 01: 59 blocks / 1,687 words / 631 s) |
| Outro | 70-100 w, "kya badla" + next video teaser |

## Structure
1. **Cold open** — sab se visual moment (dhool, PIT, helicopter shot). Naam/date baad mein.
2. **Case 1..N** — 5-8 chases. Har case: kahan, kaun, kya hua, kya faisla liya gaya, nateeja.
3. **Analysis** — "officer ne kyun ruka", "PIT kyun kaam kiya" — **kirdaar ki tareef nahi, decision ki baat**.
4. **Outro** — pattern: is theme mein kya common tha + agla video.

## Sakhht rules
1. Jo **dikha nahi**: *"not shown in this cut"* likho. Report se nateeja batao to: *"according to the report"*.
2. **Speed** sirf verified telemetry/report se. Route/minimap sirf verified.
3. **Arrest ≠ guilt** — "alleged", "charged with". Court outcome alag line.
4. Naam galat ho sakte hain (auto-captions) — pakka na ho to "the trooper" / "the driver".
5. Koi glamorization nahi, koi "ye kaise bache" tutorial nahi.
6. **Captions nahi** (owner rule). Script mein CAPS sirf emphasis ke liye nahi.

## script.json (build engine ka input)
```json
{
  "cold_open": {"text": "...", "clip": "case3", "in": 195, "out": 217},
  "cases": [
    {"n": 1, "place": "Dumas, AR", "date": "2026-06-16", "agency": "Arkansas State Police",
     "source": "Police Pursuits", "url": "https://youtu.be/...", "window": [40, 300],
     "vo": "Case 1 ka narration (70-110 words)", "let_play": [[120, 150]],
     "labels": [{"at": 95, "text": "MINUTES LATER"}]}
  ],
  "outro": {"text": "..."},
  "meta": {"theme": "rural", "target_min": 22, "words": 1760}
}
```

## Manager ka check (har script par)
- [ ] Word count target ±10%
- [ ] Narration share 50-60% (voice duration ÷ final duration)
- [ ] Har case ka credit + source URL
- [ ] "not shown" / "alleged" jagah par
- [ ] Koi invented speed/route/radio/crash
- [ ] Cold open mein outcome spoiler nahi
