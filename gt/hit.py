import os, subprocess, sys
sys.path.insert(0, os.getcwd()); import numpy as np; from whatifs import comicstage as CG
os.makedirs("out", exist_ok=True); W, H = 640, 360; real = CG.S
words = [{"w": "word", "t0": i * 0.5, "t1": i * 0.5 + 0.5} for i in range(6)]
clock = {"words": words, "lines": [{"first": 0, "last": 5, "who": ""}], "said": [{"say": "x", "who": ""}]}
man = lambda n, spot, act, other: {"person": n, "spot": spot, "to_spot": None, "action": act, "target": other if act == "hit" else None, "faces": other, "face": "calm", "holds": None}
ims = []
for place, a, b, size in (("livingroom", "talk_l", "talk_r", "waist"), ("kitchen", "left", "right", "whole")):
    row = {"line": 0, "word": 0, "kind": "scene", "place": place, "light": "day", "camera": {"view": "front", "on": "all", "size": size, "move": "still"}, "who": [man("hero", a, "hit", "father"), man("father", b, "listen", "hero")], "things": [], "insert": None, "beats": [], "wants": "", "sound": ""}
    for tag in ("off", "on"):
        CG.S = lambda k, *x, t=tag: (t == "on") if k == "STAGE_EFFECTS_ON" else real(k, *x)
        notes = []; CG.film([dict(row)], [], dict(clock), f"out/{place}_{tag}.mp4", notes=notes); print(place, tag, notes)
    f = [np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"out/{place}_{t}.mp4", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, np.uint8).reshape(-1, H, W, 3) for t in ("off", "on")]
    d = [int((np.abs(x.astype(int) - y).max(2) > 60).sum()) for x, y in zip(*f)]; k = int(np.argmax(d)); print(place, "best frame", k, "changed", d[k], "frames with a change", sum(v > 200 for v in d)); ims.append(np.hstack([f[0][k], f[1][k]]))
im = np.vstack(ims); h, w = im.shape[:2]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", "-q:v", "3", "out/hit.jpg"], input=im.tobytes())
