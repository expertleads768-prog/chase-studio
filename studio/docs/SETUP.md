# SETUP — naye PC par (Windows)

## 1. Zaroori cheezein
| Tool | Version | Check |
|---|---|---|
| python | 3.10+ | `python --version` |
| ffmpeg | **NVENC + libass** ke saath | `ffmpeg -hide_banner -encoders \| findstr nvenc` |
| yt-dlp | latest | `yt-dlp --version` |
| node | 18+ (sirf thumbnail-gpt ke liye) | `node -v` |
| edge-tts | ≥ 7.3 (free fallback voice) | `edge-tts --list-voices` |

`ffmpeg -filters | findstr ass` — `ass` filter **hona chahiye** (credits/lower-thirds isi se bante hain).

## 2. Python packages
`pip install -r requirements.txt`
```
numpy
Pillow
requests
```
(ai33/edge ke liye kuch extra nahi; ai33 sirf `urllib` se chalta hai.)

## 3. Keys (sirf apni)
`studio/config.env` banao (gitignored):
```
AI33_KEY=your_key
CHASE_VOICE=EkK5I93UQWFDigLMpZcX
CHASE_SPEED=1.2
```
`CHASE_VOICE` = "James - Husky, Engaging and Bold" (owner ne lock kiya, 12 Dec 2026).

## 4. GPU
- `ffmpeg -hwaccel cuda ... -c:v h264_nvenc` chalta ho. Quadro T2000: AV1 decode nahi — is liye `fetch.py` h264 maangta hai.
- Ek waqt mein **ek** render (GPU queue).

## 5. Pehla check
```bash
python tools/find_clip.py stats
python tools/update.py --index-only
python tools/hot.py "D:\YT videos\Police Chase\videos\01-highway-exits\clips\case2_setup.mp4" --win 60
python tools/voice.py --test "This is the chase narrator." --edge
python tools/thumb.py frames "D:\YT videos\Police Chase\videos\01-highway-exits\clips\case2_setup.mp4" --n 6
```

## 6. Na ho to
| Masla | Hal |
|---|---|
| `h264_nvenc` nahi mila | nvidia driver update; ya `ffmpeg` ka NVENC build |
| yt-dlp "sign in to confirm" | guest cookies: `yt-dlp --cookies cookies.txt ...`; ya ego browser se download |
| edge-tts 403 | `pip install -U edge-tts` (≥7.3.1) |
| ai33 401 | `AI33_KEY` galat/khali |
| fonts missing | `C:\Windows\Fonts\ariblk.ttf` / `impact.ttf` (Windows mein hote hain) |
