# LEARNINGS — is build ke sabak (agla agent inhein dobara na bhoolay)

## Data / library
1. **`youtubetab:approximate_date`** — flat playlist mein bhi upload date de deta hai. Isi se
   bodycam library ka "dates empty" masla hal hua (3,543 rows, 100% dates).
2. **State agencsy channels ka chase yield kam hai** (Alabama State Police: 3 videos; North Carolina SHP
   Foundation: 1 video, 0 chase). Volume **FOIA uploaders** se aata hai (Police Pursuits: 1,547 videos).
   Is liye sources ko type se alag rakhna zaroori hai (agency / foia / media / compiler).
3. **Theme lift ka naive version jhoot bolta hai.** `median(theme views) / median(all)` ne
   `helicopter 0.33x` dikhaya. Asal wajah: chhote channels. Hal: (a) sirf ≥5 videos wale channels ka baseline,
   (b) **within-channel** comparison (us channel ki theme videos vs uski baqi videos) → `rural 4.95x`,
   `pit 1.44x`. 1-2 video wale channel par ratio hamesha 1.0 aata hai — unhein bahar rakho.
4. **Analog matching sirf tokens se noisy hai** (helicopter chase par "Institute for Justice" 1.48M).
   Hal: pehle **theme overlap** wale candidates, phir unmein sab se zyada views wala.
5. **`hot.py` kaam karta hai**: video 01 ke case 3 (handbook: source 01:05-04:35) ko khud
   **1:00-4:47** nikala — sirf audio energy + change + silence penalty se, bina ASR.

## Engine / templates
6. `studio/engine.py` ka script contract: `## Narration and play windows` + `### Chapter N — place / date`
   + `[CASE n | src m:ss]` + ek paragraph = ek VO block. **Heading aur CASE marker ke darmiyan blank line
   zaroori hai**, warna parser dono ko ek paragraph samajh kar cue reset kar deta hai (0 blocks matched).
7. **Manifest list hona chahiye** (`[{i, text, file, dur, words}, …]`) — dict nahi. Engine `b['i']` padhta hai
   aur `audio/vo/NN.mp3` (two digits) maangta hai. `voice.py` cache rakhta hai, phir `NN.mp3` par copy karta hai.
8. **Hook segment narration group kha jata hai.** Agar hook ka case number wohi ho jo case 1 ka hai, to
   22 s ka hook 300 s ki narration ko "Cannot fit locked narration" deta hai. Default: alag hook segment
   na banao (`project_pack.py --hook-len 0`), case 1 ka shuru hi hook hai.
9. **Chapter card 3.6 s static hota hai** — `qa.py` ka freeze threshold 4 s rakho, warna har card "FAIL"
   dikhata hai (video 01 par 2 false positives thay).
10. **Templates = structure, colour nahi.** 12 templates ka farq frame (full/rail/bars/strip), card geometry,
    transition, end screen hai. T01 ka pixel diff video 01 se 1.5-1.7/255 — yani look preserve hua.

## Tooling
11. **PowerShell mein heredoc nahi** (`python - <<'PY'` fail). Multi-line Python ke liye file likho ya
    `edit` tool use karo; `-replace` se bara code badalna khatarnak hai (quotes/escape).
12. `ego-browser nodejs` script mein page label **`p1`** hi hota hai; har run naya task space banata hai,
    is liye `p2` "page label not found" deta hai.
13. `yt-dlp` AV1 deta hai — Quadro T2000 decode nahi karta. Hamesha `[vcodec^=avc1]` maango (fetch.py).
14. Screenshots/frames **khud dekho**: thumb.py ka arrow pehle text ke upar aa raha tha, numbers se pata nahi chalta.

## Process
15. Pehle 1 video, phir system — video 01 pehle se thi, is liye aaj seedha system bana.
16. Jo cheez owner ne lock ki (voice James 1.2, no captions, 18-25 min, no music) woh **config mein** rakho,
    code mein hard-code na karo.
17. **`yt-dlp --download-sections` bharosa layak nahi** — 5 min maanga, 32 s mila. Full video download +
    NVENC cut (`get_clips.py`) hi sahi tareeqa hai.
18. **YouTube bot-check** = IP throttle, cookies ki dikkat nahi. `--extractor-args youtube:player_client=web_embedded`
    + `-N 48-60` se kaam chalta hai (8+ MB/s).
19. **Loudness gate ka gain loop oscillate karta tha**: AAC ke baad peak target se upar, agla attempt gain kam,
    phir loudness neeche — 6 attempts ke baad "verification failed". Fix: har pass par
    `alimiter=limit=0.82:level=false`, aur ±1.3 LU ke andar ho to **warn** (fail nahi).
20. **0-byte mp3** (ai33 timeout) poora render tod deta hai ("Invalid data found"). `voice.py` ab size check
    karke cache se hata kar dobara TTS karta hai (3 attempts).
21. **Video length VO se set karo**: `project_pack --minutes` blocks ke hisaab se cases scale karta hai —
    18-25 min aur 50-60% narration dono ek saath rakhne ka yahi knob hai.
22. **Master stage hi render ka 66% waqt kha raha tha** (752 s / 1141 s). Wajah: loudness retry loop har
    dafa **poora 1.3 GB video** `-c:v copy` karta tha. Fix: audio-only attempts (`-vn`, `master_audio.m4a`)
    + ek final mux. Preview par master 15.6 s.
23. **Orphan ffmpeg processes** killed jobs se bach jaate hain aur agle render se ladte hain. Render se pehle
    `Get-Process ffmpeg` check karo; apne project ke processes (`chase-studio|11-spike`) hi maaro.
24. **D: drive 5400rpm SMR HDD hai** (contention mein 5 MB/s), C: NVMe (580 MB/s). Renders
    `--out "C:\chase-work\<slug>"` par karo, final D: par copy karo. GPU (NVENC) sahi chalti hai — 10x realtime.
25. **`--fast`** flag: preflight (99 s) aur final blackdetect (73 s) skip — sirf tab jab pehle se verified ho.
