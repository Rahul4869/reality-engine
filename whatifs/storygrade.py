"""THE STORY ROAD, its colour: a pale film gets stronger colours and quieter rooms, skin protected; a strong one is not touched. See docs/CURRENT/SYSTEM.md."""
# MEASURED 24 Dec 2026: the mean colour of our paid pictures is 32 to 58 of 255, that of nine cartoon channels 71 to 148, their hits and their flops alike. Pale is not why a film fails, but nobody else is so pale. One table of colours for the whole
# film (so that a picture and a clip match) and, shot by shot, a soft shade over what is pale and far from the people. The shade has no edge: we have no mask of a person here, and a ring would be seen.
from __future__ import annotations
import os, subprocess

import numpy as np

from whatifs.core import S, log, scrub
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

STRONG = 90.0                      # a film whose shots are this strong already is left as it is; one that comes near it gets less
SHADE = 0.21                       # how much darker the room gets where nobody is
SMALL = (54, 96)                   # the shade is worked out this small
N = 33                             # steps of the table

def colour(x, gain):
    """RGB in 0..1, its colours `gain` times as strong: what is strong already gets little more (it would run over), skin and leather a quarter."""
    x = np.asarray(x, np.float32); hi, lo = x.max(-1), x.min(-1); c = hi - lo; s = c / np.maximum(hi, 1e-4); r, g, b = x[..., 0], x[..., 1], x[..., 2]; ramp = lambda v, a, z: np.clip((v - a) / (z - a), 0, 1)
    warm = (r >= g) & (g >= b); hue = np.where(warm, 60 * (g - b) / np.maximum(c, 1e-4), 180.0); skin = ramp(hue, 4, 11) * ramp(46 - hue, 0, 14) * ramp(s, 0.18, 0.3) * ramp(0.86 - s, 0, 0.12)
    k = 1 + (gain - 1) * (1 - 0.85 * ramp(s, 0.55, 0.95)) * (1 - 0.75 * skin); y = (0.299 * r + 0.587 * g + 0.114 * b)[..., None]; out = y + (x - y) * k[..., None]
    return np.clip(out, 0, 1)

def table(gain, path):
    """The colours as a table ffmpeg reads (.cube): red runs fastest."""
    a = np.linspace(0, 1, N, dtype=np.float32); b, g, r = np.meshgrid(a, a, a, indexing="ij"); v = colour(np.stack([r, g, b], -1), gain).reshape(-1, 3)
    with open(path, "w", encoding="ascii", newline="\n") as f: f.write(f"LUT_3D_SIZE {N}\n" + "".join(f"{x:.5f} {y:.5f} {z:.5f}\n" for x, y, z in v))
    return path

def _small(path, size=SMALL, every=1):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", f"scale={size[0]}:{size[1]}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=180).stdout
    return (np.frombuffer(raw, np.uint8).reshape(-1, size[1], size[0], 3)[::every] / 255.0).astype(np.float32)

def strength(x):
    """The mean colour of pictures (RGB in 0..1), 0 to 255, as a picture program calls it saturation."""
    hi, lo = x.max(-1), x.min(-1); return float((np.where(hi > 0, (hi - lo) / np.maximum(hi, 1e-4), 0)).mean() * 255)

def shade(x):
    """How light every place of a shot stays, 1 = as it is: [pictures, 96, 54]. The people are where it is dark or strongly coloured; it moves with them, softly."""
    import cv2
    hi, lo = x.max(-1), x.min(-1); s = (hi - lo) / np.maximum(hi, 1e-4); who = np.clip(np.maximum((0.42 - hi) / 0.2, (s - 0.34) / 0.2), 0, 1).astype(np.float32); out = []
    for m in who: m = cv2.GaussianBlur(cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((5, 5), np.uint8)), (0, 0), 6.0, borderType=cv2.BORDER_REPLICATE); out.append(np.clip(m / 0.6, 0, 1))
    m = np.stack(out); k = np.exp(-0.5 * (np.arange(-12, 13) / 5.0) ** 2).astype(np.float32); k /= k.sum(); m = np.stack([np.tensordot(k, m[np.clip(np.arange(i - 12, i + 13), 0, len(m) - 1)], 1) for i in range(len(m))]); return 1.0 - SHADE * (1.0 - m * m * (3 - 2 * m))

def gain(paths):
    """How many times stronger the colours of this film become: the setting STORY_GRADE, less when it is strong, 1 = not touched."""
    most = min(2.0, S("STORY_GRADE", float)); has = float(np.mean([strength(_small(p, every=10)) for p in paths])) if paths and most > 1 else STRONG; return max(1.0, min(most, STRONG / max(has, 1.0))), has

def shot(path, cube, out):
    """One shot, a clip or a picture: the table, then the shade."""
    light = shade(_small(path)); w, h = SMALL; pic = path.lower().endswith((".png", ".jpg")); size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True, check=True, timeout=60).stdout.strip().split(",")
    names = f"[0:v]format=gbrp12,lut3d=file={os.path.basename(cube)}:interp=tetrahedral,format=gbrp12[a];[1:v]scale={size[0]}:{size[1]}:flags=bicubic,format=gbrp12[b];[a][b]blend=all_mode=multiply:shortest=1,format={'rgb24' if pic else 'yuv420p'}[v]"
    end = ["-frames:v", "1"] if pic else ["-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.abspath(path), "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}", "-r", size[2] if not pic else "25", "-i", "-", "-filter_complex", names, "-map", "[v]", *end, os.path.abspath(out)],
                   input=(light * 255 + 0.5).astype(np.uint8).tobytes(), check=True, timeout=600, cwd=os.path.dirname(os.path.abspath(cube)))
    return out

def film(clips, pictures, wd):
    """The shots of one film, in place: one table for all of them. Never a reason to stop a film: what cannot be done stays pale, and the log says so. Returns how many times stronger, 1.0 = not touched."""
    if not clips and not pictures: return 1.0
    try: g, has = gain(clips or pictures)      # a film without one bought clip is pale all the same
    except Exception as e: log(f"the film's colour could not be measured, it stays as it is ({type(e).__name__}: {scrub(e)[:120]})", "WARN"); return 1.0
    if g < 1.05: return 1.0
    cube = table(g, os.path.join(wd, "grade.cube")); bad = []
    for p in [*clips, *pictures]:
        new = os.path.join(wd, "graded" + os.path.splitext(p)[1])
        try: os.replace(shot(p, cube, new), p)
        except Exception as e: bad.append(f"{os.path.basename(p)}: {type(e).__name__}: {scrub(e)[:80]}")
    log(f"the film was pale ({has:.0f} of 255): its colours {g:.2f} times as strong, its rooms quieter" + (f"; not done for {'; '.join(bad)}" if bad else ""), "WARN" if bad else "INFO"); return g
