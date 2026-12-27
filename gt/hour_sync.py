import os, sys, subprocess
sys.path.insert(0, os.getcwd()); os.environ["WI_FAKE"] = "1"
import numpy as np, soundfile as sf
from whatifs import hourfilm as H, comicshots as CS
wd = "syncwd"; os.makedirs(wd, exist_ok=True); os.makedirs("out", exist_ok=True); W, HH = H.SIZE; F = H.FPS
black = H._black(wd); seq = []; want = []; at = 0
for k in range(7):
    sec = 41.0 + 7.3 * k; n = round(sec * F); src = os.path.join(wd, f"s{k}.mp4"); marks = [round(x * F) for x in (1.0, sec / 2, sec - 1.0)]
    on = "+".join(f"eq(n\\,{m})" for m in marks); hue = ["blue", "green", "maroon", "navy", "purple", "teal", "olive"][k]
    x = (np.random.default_rng(k).normal(0, 0.004, (n * (48000 // F), 2))).astype("float32")
    for m in marks: s = m * (48000 // F); x[s:s + 1920] += (0.7 * np.sin(np.arange(1920) * 2 * np.pi * 1000 / 48000))[:, None].astype("float32")
    wav = src + ".wav"; sf.write(wav, x, 48000)
    pic = src + ".v.mp4"; H._ff("-f", "lavfi", "-i", f"color=c={hue}:s={W}x{HH}:r={F}", "-vf", f"drawbox=c=white:t=fill:enable='{on}'", "-frames:v", str(n), *CS._code(F), pic)
    H._ff("-i", pic, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", src)
    v, a = os.path.join(wd, f"f{k}.mp4"), os.path.join(wd, f"f{k}.wav"); H._picture_piece(src, v, n); H._sound_piece(src, a, n)
    if k: seq.append(black); at += black["frames"]
    seq.append({"video": v, "sound": a, "frames": n}); want += [at + m for m in marks]; at += n
H.join(seq, "hour.mp4")
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "hour.mp4", "-vf", "scale=1:1:flags=area,format=gray", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True).stdout
t = [float(x.strip(",")) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time", "-of", "csv=p=0", "hour.mp4"], capture_output=True, text=True).stdout.split()]
g = np.frombuffer(raw, np.uint8); fl = [t[i] for i in np.flatnonzero(g > 200)]
H._ff("-i", "hour.mp4", "-vn", "-ac", "1", "-ar", "48000", "h.wav"); y = np.abs(sf.read("h.wav")[0]); hot = np.flatnonzero(y > 0.25); st = hot[np.r_[True, np.diff(hot) > 24000]] / 48000
print("frames wanted", at, "got", len(g), "| flashes", len(fl), "beeps", len(st), "of", len(want))
for w, a, b in zip(want, fl, st): print(f"wanted {w / F:8.3f}  flash {a:8.3f}  beep {b:8.3f}  apart {1000 * (b - a):6.1f} ms")
