import os, sys, time
os.environ["WI_FAKE"] = "1"; os.environ["WI_WORK"] = "zzwork"
import numpy as np, soundfile as sf
from PIL import Image
from whatifs import hourfilm as HF, shortab as AB, drawn as DR
os.makedirs("out", exist_ok=True); print("font", DR.font(50).getname(), "cores", os.cpu_count())
def clock(name, f):
    t = time.time(); r = f(); print(f"{name}: {time.time() - t:.1f} s", flush=True); return r
R = HF.RATE; L = 120
t = np.arange(L * R) / R; rng = np.random.default_rng(1)
def voice(g, blow):      # speech-like: syllables of coloured noise with pauses; blow = loud hits
    y = np.cumsum(rng.normal(size=len(t))); y -= np.convolve(y, np.ones(200) / 200, "same"); y /= np.abs(y).max()
    y = g * y * np.clip(np.sin(2 * np.pi * 2.2 * t), 0, 1) * (np.sin(2 * np.pi * 0.11 * t) > -0.7)
    for s in range(20, L, 40): y[s * R:s * R + R // 2] += blow * np.sin(2 * np.pi * 60 * t[:R // 2]) * np.exp(-4 * t[:R // 2])
    return np.repeat(np.clip(y, -1, 1)[:, None], 2, 1).astype(np.float32)
for k, (g, b) in enumerate(((0.4, 0.9), (1.0, 0.9), (0.15, 0.3))): sf.write(f"v{k}.wav", voice(g, b), R)
clock("make 120 s of 1080p60", lambda: HF._ff("-f", "lavfi", "-i", f"testsrc2=s=1920x1080:r=60,boxblur=3,noise=alls=4:allf=t", "-i", "v0.wav", "-t", str(L), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "src.mp4"))
clock("picture 120 s -> 30", lambda: HF._picture_piece("src.mp4", "p30.mp4", L * 30, 30, 1.0))
clock("picture 120 s -> 60", lambda: HF._picture_piece("src.mp4", "p60.mp4", L * 60, 60, 0.05))
print("MB", os.path.getsize("p30.mp4") / 1e6, os.path.getsize("p60.mp4") / 1e6)
a = np.random.default_rng(2).integers(0, 255, (48, 86, 3), np.uint8); Image.fromarray(a).resize((1376, 768), Image.BICUBIC).save("pic.png")
clock("card", lambda: HF._card("pic.png", "What If The River Forgot How To Flow?", "card.mp4", 120, 30, 0.7)); HF._card_sound("card.wav", 120, 30, -18.0, "x")
seq = []
for k in range(3):
    b = AB.loudness(f"v{k}.wav")[0]; w = HF.loud_walk(f"v{k}.wav"); clock(f"soft {k}", lambda: HF._soft(f"v{k}.wav")); a2 = AB.loudness(f"v{k}.wav")[0]; w2 = HF.loud_walk(f"v{k}.wav")
    print(f"  voice {k}: {b:.1f} -> {a2:.1f} LUFS; loudest moment over the whole {max(m for _s, m in w) - b:.1f} -> {max(m for _s, m in w2) - a2:.1f} LU")
    if k: seq.append({"kind": "bridge", "video": "card.mp4", "sound": "card.wav", "frames": 120})
    seq.append({"kind": "film", "video": "p30.mp4", "sound": f"v{k}.wav", "frames": L * 30})
clock("join", lambda: HF.join(seq, "whole.mp4", night=True)); lu = AB.loudness("whole.mp4")[0]; w = clock("walk", lambda: HF.loud_walk("whole.mp4"))
print("whole", lu, "faults", HF.uneven(w, {"fps": 30, "parts": [[x["kind"], x["frames"]] for x in seq]}, lu))
for n, s in (("a", 0.6), ("b", 2.0), ("c", 3.6)): HF._ff("-ss", str(s), "-i", "card.mp4", "-frames:v", "1", "-vf", "scale=960:-1", f"out/card_{n}.png")
HF.night_covers({}, ["pic.png"], 2712, "out")
