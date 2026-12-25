"""THE STORY ROAD, where the two kinds of words of a film stand on its picture: the opening's large ones and the small line of its search words. See docs/CURRENT/SYSTEM.md."""
# 25 Dec 2026, after the first finished film. The words of the opening stand LARGE over the first picture, clear of a face; the small line stands once, in a calm shot where nobody speaks, on an empty place: never in the
# first or the last shot, never on a face, never beside a caption. Read from the finished clips by code, Rs 0.
import os, subprocess
import numpy as np
from whatifs.core import log, scrub

LOOK = (360, 640)                  # the pictures it looks at
SMALL_S, LONG_S = 1.5, 3.0         # the small line stands so long at least, and at most
OPEN_Y, OPEN_IN = 0.15, (0.06, 0.40)      # where the large words begin when no face is there, and the rows they may stand in: under the apps' own top line
SMALL_IN = (0.15, 0.62)            # the rows of the small line: free in both apps' own boxes
ROUND = 0.12                       # a face with its hair is larger than what the finder draws round it: so much of it on each side
_F = {}

def _frames(clip, a, b, n):
    """n pictures of a clip between two of its seconds, LOOK small, in colour."""
    import cv2
    got = []
    for t in np.linspace(a, max(a, b), n):
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{max(0.0, t):.3f}", "-i", clip, "-frames:v", "1", "-vf", f"scale={LOOK[0]}:{LOOK[1]}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, timeout=60).stdout
        if len(r) == LOOK[0] * LOOK[1] * 3: got.append(np.frombuffer(r, np.uint8).reshape(LOOK[1], LOOK[0], 3))
    return got

def faces(ims):
    """[(x0, y0, x1, y1)] of every face in some pictures of one shot, as shares of the frame. Three finders of OpenCV, each on every picture: on the first film one alone missed a face in two shots of nine, together none in any; what
    they take for a face and is none costs a place, never a fault."""
    import cv2
    out = []; w, h = LOOK; f = lambda n: _F.get(n) or _F.setdefault(n, cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, f"haarcascade_{n}.xml")))
    for im in ims:
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); e = cv2.equalizeHist(g)
        for n, x_, flip in (("frontalface_default", g, 0), ("frontalface_default", e, 0), ("frontalface_alt2", g, 0), ("profileface", g, 0), ("profileface", g[:, ::-1].copy(), 1)):
            for x, y, a, b in f(n).detectMultiScale(x_, 1.08, 4, minSize=(28, 28)):
                x = w - x - a if flip else x; out.append(((x - ROUND * a) / w, (y - 2 * ROUND * b) / h, (x + (1 + ROUND) * a) / w, (y + (1 + ROUND) * b) / h))
    return out

def _on(box, fs): return max([0.0] + [max(0.0, min(box[2], q[2]) - max(box[0], q[0])) * max(0.0, min(box[3], q[3]) - max(box[1], q[1])) for q in fs])

def _full(ims, box):
    """How much stands in a part of the pictures: its edges and what is bright in it (the words are white); 0 = an even dark wall."""
    x0, y0, x1, y1 = (int(round(q)) for q in (box[0] * LOOK[0], box[1] * LOOK[1], box[2] * LOOK[0], box[3] * LOOK[1])); got = []
    for im in ims:
        g = im[y0:y1, x0:x1].astype(np.float32).mean(2); got.append(np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean() + max(0.0, float(g.mean()) - 120) / 60)
    return float(max(got)) if got else 1e9

def place(pl, clips, said, open_size, small_size):
    """Lays both kinds of words into the plan: pl["promise"]["y"], the row the large ones begin on; pl["topic"]["at"/"x"/"y"], the seconds and the place of the small line ([] = it has no words). said = [(from, to)] of the captions; the sizes
    are (width, height) as shares of the frame. What cannot be read leaves the large words at OPEN_Y and the small line at the upper edge of a middle shot."""
    shots = pl["shots"]; at = lambda s, t: (t - s["start"]) / max(1.0, float(s.get("slow") or 1.0)); (ow, oh), (sw, sh) = open_size, small_size
    def look(k, a, b, n):
        try: return _frames(clips[k], at(shots[k], a), at(shots[k], b), n)
        except Exception as e: log(f"a clip was not looked at for its words ({scrub(e)[:120]})", "WARN"); return []
    if (pl.get("promise") or {}).get("text"):
        ims = look(0, 0.0, min(pl["top_s"], shots[0]["end"]) - 0.1, 8); fs = faces(ims); rows = sorted(np.arange(OPEN_IN[0], max(OPEN_IN[0], OPEN_IN[1] - oh) + 1e-6, 0.01), key=lambda y: abs(y - OPEN_Y)); box = lambda y: (0.5 - ow / 2, y, 0.5 + ow / 2, y + oh)
        y = min(rows, key=lambda y: round(_on(box(y), fs), 4)); pl["promise"]["y"] = round(float(y), 4)      # the first of them that is clear; else the least on it
        if _on(box(y), fs) > 0: log("the words of the opening have no row clear of a face: they stand where they cover least of it", "WARN")
    if not (pl.get("topic") or {}).get("text"): return pl
    pl["topic"]["at"] = []; found = []; mid = range(1, len(shots) - 1); quiet = []
    for k in mid:
        s = shots[k]; t, free = s["start"], []
        for a, b in sorted(said) + [(s["end"], s["end"])]:
            if b <= s["start"] or a > s["end"]: continue
            free.append((t, min(a, s["end"]))); t = max(t, b)
        a, b = max(free, key=lambda q: q[1] - q[0]); quiet.append((k, a, b, any(q < s["end"] and r > s["start"] for q, r in said)))
    good = [q for q in quiet if q[2] - q[1] >= SMALL_S]; free = [q for q in good if not q[3]] or good      # nobody speaks in it at all; else a rest of it that is long enough
    rows, sides = np.arange(SMALL_IN[0], SMALL_IN[1] - sh + 1e-6, 0.03), sorted({65 / 1080, max(65 / 1080, 0.5 - sw / 2)})
    for k, a, b, _w in free:
        b = min(b, a + LONG_S); ims = look(k, a, b - 0.05, 6); fs = faces(ims)
        if ims: found += [(_full(ims, q), a, b, x, float(y)) for y in rows for x in sides if _on(q := (x, y, x + sw, y + sh), fs) <= 0]
    if not found and len(shots) > 2:      # no such shot: at the upper edge of the calmest one that lasts long enough
        for k in [k for k in mid if shots[k]["end"] - shots[k]["start"] >= SMALL_S] or [max(mid, key=lambda k: shots[k]["end"] - shots[k]["start"])]:
            a = shots[k]["start"]; b = min(shots[k]["end"], a + LONG_S); ims = look(k, a, b - 0.05, 6); q = (sides[0], SMALL_IN[0], sides[0] + sw, SMALL_IN[0] + sh)
            y = next((y for y in (SMALL_IN[0], 0.10, 0.06) if _on((q[0], y, q[2], y + sh), fs := faces(ims)) <= 0), None)
            if y is not None: found.append((_full(ims, (q[0], y, q[2], y + sh)), a, b, q[0], y))
    if found: _f, a, b, x, y = min(found); pl["topic"].update(at=[[round(a, 3), round(b, 3)]], x=round(x, 4), y=round(y, 4))
    return pl
