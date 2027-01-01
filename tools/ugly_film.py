"""The ugly film of a story as a silent film to watch. See docs/CURRENT/SYSTEM.md."""
# The ugly film of a story (whatifs/storyugly.py) as a silent film to watch: python -m tools.ugly_film <a story's file, or the id of a ready one> <out.mp4>. No key, no network, no money.
import json, os, subprocess, sys
from PIL import ImageDraw
from whatifs import storyshort as ST, storyugly as U
from whatifs.media import font
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

def film(st, out, fps=10):
    """The ugly film itself, silent, each line written under the moment it is spoken: for whoever wants to watch it. Costs nothing."""
    shots, heard = U.clock(st); th = U._things(st); p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{U.W}x{U.H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(round(shots[-1][2] * fps)):
        s = i / fps; k, a, b = next((y for y in shots if s < y[2]), shots[-1]); im = U.moment(st, k, min(1.0, (s - a) / (b - a)), th); d = ImageDraw.Draw(im); said = next((w for at, w in reversed(heard) if at <= s), "").split(); rows = [" ".join(said[j:j + 6]) for j in range(0, len(said), 6)][:4]
        for j, r in enumerate(rows): d.text((U.W / 2, U.H - 80 + 18 * j), r, font=font(14), anchor="mt", fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg did not write the ugly film")
    return out

if __name__ == "__main__":
    what, out = sys.argv[1:3]
    if os.path.exists(what):
        with open(what, encoding="utf-8") as f: story = json.load(f)
    else: story = next(s for s in ST.first_list() if s["id"] == what)
    print(film(story, out))
