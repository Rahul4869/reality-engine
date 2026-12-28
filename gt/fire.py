import json, os, subprocess, sys
sys.path.insert(0, os.getcwd()); import numpy as np; from whatifs import comicstage as CG
os.makedirs("out", exist_ok=True); W, H = 640, 360
d = json.load(open("gt/fire_film.json")); notes = []; CG.film(d["rows"], [], dict(d["clock"], said=d["lines"]), "out/fire.mp4", notes=notes); print(notes)
a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "out/fire.mp4", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, np.uint8).reshape(-1, H, W, 3)
for i in range(4):
    s = a[i * 75:(i + 1) * 75].astype(int); m = [int((np.abs(s[k + 1] - s[k]).max(2) > 24).sum()) for k in range(len(s) - 1)]; print(i, "pixels that change from frame to frame", m)
