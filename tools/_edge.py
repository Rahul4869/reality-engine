"""Which columns of a graded clip come out black on this machine? (24 Dec 2026, a throw-away measurement)"""
import os, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.getcwd()); os.environ["WI_FAKE"] = "1"
from whatifs import storygrade as G
import cv2
print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0])
def clip(p, w, h):
    raw = np.full((8, h, w, 3), (204, 184, 160), np.uint8); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p", p], input=raw.tobytes(), check=True)
def dark(p):
    c = cv2.VideoCapture(p); im = [c.read()[1] for _ in range(4)][-1]; d = im.max(2) < 60; cols, rows = np.where(d.mean(0) > 0.5)[0], np.where(d.mean(1) > 0.5)[0]
    return f"{im.shape[1]}x{im.shape[0]} black columns {len(cols)} {list(cols[:3])}..{list(cols[-2:])} black rows {len(rows)}"
wd = tempfile.mkdtemp(); cube = G.table(1.3, os.path.join(wd, "g.cube")); run = lambda vf, a, o: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-vf", vf, "-c:v", "libx264", "-crf", "8", o], check=True, cwd=wd)
for w, h in ((216, 384), (720, 1280), (768, 1344), (1080, 1920), (1088, 1920)):
    a = os.path.join(wd, "a.mp4"); clip(a, w, h); print(w, "as the film does it:", dark(G.shot(a, cube, os.path.join(wd, "b.mp4"))))
    for name, vf in (("gbrp alone", "format=gbrp,format=yuv420p"), ("table", "format=gbrp,lut3d=file=g.cube:interp=tetrahedral,format=yuv420p"), ("table, 12 bit", "format=gbrp,lut3d=file=g.cube:interp=tetrahedral,format=gbrp12,format=yuv420p"),
                     ("table trilinear", "format=gbrp,lut3d=file=g.cube:interp=trilinear,format=gbrp12,format=yuv420p"), ("table on 12 bit", "format=gbrp12,lut3d=file=g.cube:interp=tetrahedral,format=yuv420p"),
                     ("table, wider first", f"pad=ceil(iw/64)*64:ih,format=gbrp,lut3d=file=g.cube:interp=tetrahedral,format=gbrp12,crop={w}:{h}:0:0,format=yuv420p")):
        o = os.path.join(wd, "c.mp4"); run(vf, a, o); print("   ", name + ":", dark(o))
