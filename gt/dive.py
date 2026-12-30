import os, subprocess, sys
sys.path.insert(0, os.getcwd()); import numpy as np; from whatifs import comicstage as CG, comicshots as CS
from tests import test_dive_27dec as T
os.makedirs("out", exist_ok=True); W, H = 480, 270
for tag, (places, into) in {"photo": (("livingroom", "street"), "photo"), "eye": (("livingroom", "bathroom"), "eye")}.items():
    rows, clock = T.example(True, places, into); notes = []
    CG.film(rows, [], dict(clock, said=T.lines_of(2, place=lambda i: places[i], who=lambda i: "")), f"out/{tag}.mp4", notes=notes); cut = CS.spans(rows, clock, 25)[1][0]
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"out/{tag}.mp4", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, np.uint8).reshape(-1, H, W, 3)
    off = [-14, -9, -6, -3, -1, 0, 2, 5, 9, 14]; ims = [a[max(0, min(len(a) - 1, cut + o))] for o in off]
    im = np.vstack([np.hstack(ims[k:k + 2]) for k in range(0, 10, 2)]); h, w = im.shape[:2]
    print(tag, "cut", cut, "frames", len(a), "camera", rows[1]["camera"], notes)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", "-q:v", "3", f"out/dive_{tag}.jpg"], input=im.tobytes())
