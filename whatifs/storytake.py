"""THE STORY ROAD, a shot that buys nothing: an earlier picture or clip of the film taken again by code, from where it stopped, from its start, held, mirrored, nearer or at night. See docs/CURRENT/SYSTEM.md."""
# THE SIZE RULE (24 Dec 2026): a film is 8 new pictures and 7 clips; its other shots stand on them. A shot says so in its fields: "same" = the earlier shot, "take" = on (its clip goes on where it stopped), again (from its start), held (its last
# frame that was seen, the camera alone moves), picture (its picture, the camera alone moves; without "same": this shot's own new picture), "reverse" = its clip runs back (storypics._replay). "near" = one thing or one face in it to go close to:
# a look finds where it is; "flip" = its mirror; "light" = night or pale.
from __future__ import annotations
import os, re, subprocess

SLOWEST = 1.3                   # a clip is never played slower than this: one of which too little is left goes a step back instead
NEAR_Z, NEAR_NONE = (1.25, 2.2), {"at": [0.5, 0.42], "zoom": 1.5}      # how near a "near" goes; and where, when no look finds it
LIGHTS = {"night": "eq=brightness=-0.09:saturation=0.85,colorbalance=rs=-.10:bs=.12:bm=.08", "pale": "eq=saturation=0.45:brightness=0.05:contrast=0.92"}
WHERE = ('Find this in the picture: "{what}". Answer ONLY with this JSON: {{"box": [top, left, bottom, right]}}, each a whole number from 0 to 1000 of the picture\'s height or width, tight around it; {{"box": []}} when it is not there.')

SOLID = ' Put "see_through" into the same JSON: true when the thing itself is made of glass, water, rain, smoke or light, so that one sees through it, else false.'

def _run(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, timeout=300)

def length(path):
    import cv2
    c = cv2.VideoCapture(path); s = c.get(cv2.CAP_PROP_FRAME_COUNT) / (c.get(cv2.CAP_PROP_FPS) or 24.0); c.release(); return s

def begins(take, secs, had, end):
    """The second at which the earlier clip (had seconds long, seen up to `end`) begins in this shot of `secs` seconds."""
    return 0.0 if take == "again" else max(0.0, min(end, had - secs / SLOWEST))

def _frame(clip, at, out): _run("-ss", f"{max(0.0, min(at, length(clip)) - 0.09):.3f}", "-i", clip, "-frames:v", "1", out); return out

class SeeThrough(ValueError): pass

def found(img, what, ep=None, solid=False):
    """Where `what` lies in the picture: left, top, right, bottom as shares of it. One cheap look. Raises when it is not there; with solid (it is to be cut out) also when the ground is seen through it."""
    from PIL import Image
    from whatifs import storypics as SP
    from whatifs.core import cost_mark
    from whatifs.models import ask_vision
    with cost_mark(SP.MARK), Image.open(img) as im: r = ask_vision("You find things in pictures. Answer with JSON only.", WHERE.format(what=what.replace('"', "'")) + (SOLID if solid else ""), [SP._b64(im)], episode=ep)
    if solid and r.get("see_through") is True: raise SeeThrough("one sees through it")
    t, l, b, r_ = (min(1.0, max(0.0, float(v) / 1000)) for v in r["box"])
    if r_ - l < 0.02 or b - t < 0.01: raise ValueError("an empty box")
    return l, t, r_, b

def view(img, what, ep=None):
    """Where the camera stands to see `what` large: {"at", "zoom"}; the whole picture when nothing is asked for."""
    if not what: return {"at": [0.5, 0.5], "zoom": 1.0}
    from whatifs.core import log, scrub
    try:
        l, t, r_, b = found(img, what, ep); w, h = r_ - l, b - t
        return {"at": [round((l + r_) / 2, 4), round((t + b) / 2, 4)], "zoom": round(min(NEAR_Z[1], max(NEAR_Z[0], min(0.7 / w, 0.5 / h))), 3)}
    except Exception as e: log(f"the near shot of '{what[:40]}' was not found ({type(e).__name__}: {scrub(e)[:80]}): it goes to the middle", "WARN", ep); return dict(NEAR_NONE)

def moves(camera, v, secs):
    """The camera's way over a still picture, from its words: a slow push in when they name none. The keys storylayer reads."""
    says = lambda rx: re.search(rx, camera or "", re.I); (x, y), z = v["at"], v["zoom"]; last = max(0.2, secs); k = lambda t, x, y, z: {"t": round(t, 3), "at": [min(1.0, max(0.0, x)), min(1.0, max(0.0, y))], "zoom": round(z, 4)}
    if says(r"\b(?:locked|holds|does not move)\b") and not says(r"\bthen\b"): return [k(0, x, y, z), k(last, x, y, z)]      # no way at all: what moves is in the picture
    if says(r"\b(?:shak|jolt|judder|trembl)"):
        return [k(0.05 * i, x + (0.012 if i % 2 else -0.012) * (i < 12), y + (0.008 if i % 4 < 2 else -0.008) * (i < 12), max(1.06, z)) for i in range(13)]
    if says(r"\b(?:slid|pan|along|sideways|aside)"): d = 0.16 * (-1 if says(r"\bleft\b") else 1); z = max(1.4, z); return [k(0, x - d, y, z), k(last, x + d, y, z)]
    if says(r"\b(?:sink|down)"): z = max(1.4, z); return [k(0, x, y - 0.16, z), k(last, x, y + 0.16, z)]
    if says(r"\b(?:ris|up)\w*\b"): z = max(1.4, z); return [k(0, x, y + 0.16, z), k(last, x, y - 0.16, z)]
    if says(r"\b(?:pull|back|out)\b"): return [k(0, x, y, z * 1.14), k(last, x, y, z)]
    return [k(0, x, y, z), k(last, x, y, z * (1.05 if says(r"\bstill\b") else 1.13))]

def taken(x, clip, pic, out, secs, end=0.0, k=1, ep=None):
    """Shot k as a file of `secs` seconds (the film slows a shorter one): x = its fields, clip = the earlier shot's clip as the film has it, seen up to second `end`, pic = the picture it stands on. Nothing is bought."""
    from whatifs import storylayer as LAY
    take = x.get("take") or "again"; flat = [f for f in ("hflip" if x.get("flip") else "", LIGHTS.get(x.get("light") or "", "")) if f]; tmp = out[:-4] + "_from.png"
    if take in ("held", "picture"):
        if take == "held": _frame(clip, end, tmp)
        else: _run("-i", pic, "-frames:v", "1", tmp)
        if flat: two = out[:-4] + "_flat.png"; _run("-i", tmp, "-vf", ",".join(flat), "-frames:v", "1", two); os.replace(two, tmp)
        return LAY.film({"view": moves(x.get("camera"), view(tmp, x.get("near"), ep), secs), "pieces": []}, tmp, secs + 0.1, secs + 0.1, out)
    had = length(clip); t0 = begins(take, secs, had, end); part = out[:-4] + "_part.mp4"
    if x.get("near"):
        v = view(_frame(clip, t0 + 0.1, tmp), x["near"], ep); z = v["zoom"]; cx, cy = (min(max(c, 0.5 / z), 1 - 0.5 / z) - 0.5 / z for c in v["at"]); flat = [f"crop=2*trunc(iw/{z}/2):2*trunc(ih/{z}/2):iw*{cx:.4f}:ih*{cy:.4f}", f"scale={LAY.W}:{LAY.H}:flags=lanczos", *flat]
    _run("-ss", f"{t0:.3f}", "-t", f"{min(secs + 0.1, had - t0):.3f}", "-i", clip, "-vf", ",".join([*flat, "fps=30"]), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", part); os.replace(part, out)
    return out
