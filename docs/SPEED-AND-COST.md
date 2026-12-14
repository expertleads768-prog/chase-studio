# SPEED + COST — ek video kitne ka aur kitne waqt mein

_Sab numbers is PC par kiye gaye asli renders se (13-14 Dec 2026, 5 videos)._

## 1. Waqt — kahan jata hai (measured)

| Stage | Waqt (median) | Kaun se hardware par |
|---|---|---|
| 6 clips download + NVENC cut | 18-25 min | network (YouTube) |
| Facts + narration (main likhta hoon) | 25-40 min | — (thinking) |
| Voice (ai33, 40-45 blocks) | 4-6 min | cloud API |
| Pack + plan + still | 1-2 min | CPU |
| **Render (segments, NVENC)** | **6-12 min** | **GPU (Quadro T2000)** |
| **Master (loudness)** | **2-6 min** | CPU + disk |
| QA + speech check | 2-4 min | CPU/GPU |
| Thumbnails + metadata | 5-10 min | CPU |
| **Total ek video** | **~60-95 min** | — |

**GPU ka hissa:** NVENC 60 s clip = 6 s (~10x realtime). CPU x264 = 3.5x. Yani GPU kaam kar rahi hai —
render ka sirf ~15% waqt GPU par hai; baqi download + reading + loudness + main ka kaam hai.

## 2. Rukawatein (aur unka fix)

| Rukawat | Asar | Fix (lagaya) |
|---|---|---|
| Loudness retry poora 1.3 GB video copy karta tha | +8-12 min | audio-only retries + ek mux (**~750s → 130-300s**) |
| Static footage → QA fail → dobara render | +10 min × N | `motion_cuts.py` (pehle hi cuts) |
| Freeze/black → render fail | +15 min | `--fast` + preflight |
| D: HDD (5-40 MB/s, contention mein) | 2-3x slow | `--out C:\chase-work\...` (SSD, 580 MB/s) |
| Machine par doosre projects ke ffmpeg | 3-5x slow | serial renders, `--fast` |

**Real speedup so far:** pilot 1 = 22 min render → pilot 2 = 9.6 min → pilot 3 = 10.5 min (same length).
Aur ab bhi 2x possible hai: (a) 2 renders parallel (2 NVENC sessions), (b) loudness pass 1 ko skip karke
pehle render ke measured gain se start.

## 3. Cost per video (paisa)

| Cheez | Usage per video | Cost |
|---|---|---|
| GPU (bijli) | ~30 min T2000 @ 35 W + laptop | **~Rs 8-15** |
| Internet | 2-3 GB download | **Rs 0** (unlimited) |
| ai33 (TTS) | ~10,000 characters | subscription (already paid) → **Rs 0 extra** |
| YouTube/FOIA footage | free | **Rs 0** |
| Storage | ~1.4 GB per video | ~Rs 2/month |
| **Total marginal** | | **≈ Rs 10-25 per video** |

Yani **paisa lagbhag zero** hai — asli cost **waqt** hai: ~1.5 ghanta per video (mera kaam + machine).

## 4. 10 channels chalane par

| | Per week |
|---|---|
| 10 videos × 1.5 h | **15 ghante** (jisme mera kaam ~7 h, machine ~6 h) |
| Disk | 14 GB/week |
| Bijli | ~Rs 150 |

## 5. Aur tez kaise (agar chaho)
1. **2 parallel renders** (do NVENC sessions) — wall time 40% kam
2. **Loudness single-pass** (pehle render ka measured gain reuse) — 3-4 min bachta
3. **Clips overnight download queue** — subah render tayyar
4. **Batch narration** (6 cases ek hi baar mein) — mera time 30% kam
