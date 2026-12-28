import json, os, subprocess, sys
sys.path.insert(0, os.getcwd()); import numpy as np; from whatifs import comicstage as CG
os.makedirs("out", exist_ok=True); real = CG.S; W, H = 960, 540
def frames(p): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, np.uint8).reshape(-1, H, W, 3)
import time; got = {}
for tag in ("off", "on"):
    d = json.load(open("gt/fx_film.json")); CG.S = lambda k, *a, t=tag: (t == "on") if k == "STAGE_EFFECTS_ON" else real(k, *a)
    notes = []; x = time.time(); CG.film(d["rows"], [], dict(d["clock"], said=d["lines"]), f"out/{tag}.mp4", notes=notes); print(tag, round(time.time() - x, 1), "s", notes); got[tag] = frames(f"out/{tag}.mp4")
a, b = got["off"], got["on"]; n = min(len(a), len(b)); print("frames", len(a), len(b)); out = []
for i, r in enumerate(d["rows"]):
    f0, f1 = round(i * 60), min(round((i + 1) * 60), n); df = [(np.abs(a[f].astype(int) - b[f]).max(2) > 60).sum() for f in range(f0, f1)]; f = f0 + int(np.argmax(df))
    print(i, r["place"], r["light"], r["who"][0]["action"], "frame", f, "changed", df[f - f0]); out.append(np.hstack([a[f], b[f]]))
for k in range(0, len(out), 6):
    im = np.vstack(out[k:k + 6]); h, w = im.shape[:2]; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", "-q:v", "3", f"out/fx{k // 6}.jpg"], input=im.tobytes())
import copy
F = json.load(open("gt/family_film.json")); got = {}
for l, c in zip(F["lines"], F["clock"]["lines"]): c["who"] = l.get("who") or ""
for tag in ("off", "on"):
    CG.S = lambda k, *a, t=tag: (t == "on") if k == "STAGE_EFFECTS_ON" else real(k, *a)
    d = copy.deepcopy(F); x = time.time(); CG.film(d["rows"], [], dict(d["clock"], said=d["lines"]), f"out/family_{tag}.mp4", notes=[]); print("family", tag, round(time.time() - x, 1), "s"); got[tag] = frames(f"out/family_{tag}.mp4")
a, b = got["off"], got["on"]; df = [int((np.abs(p.astype(int) - q).max(2) > 60).sum()) for p, q in zip(a, b)]; print("family frames changed", sum(v > 0 for v in df), "of", len(df), "worst", max(df), "at", int(np.argmax(df)))
im = np.vstack([np.hstack([a[f], b[f]]) for f in (int(np.argmax(df)), len(a) // 2, len(a) - 5)]); h, w = im.shape[:2]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", "-q:v", "3", "out/fx_family.jpg"], input=im.tobytes())
