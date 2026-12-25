"""THE COMIC SHOTS: rows of shots on the voice's clock become a film without sound, drawn like a quick comic from a library of art drawn once and moved by code (Job 70). See docs/CURRENT/SYSTEM.md."""
# A shot row (the same words in jobs 69, 70 and 71): {"line", "word", "kind", "place", "crop", "light", "who": [{"person", "pose", "face", "at", "scale"}], "move", "camera", "thing": {"what", "at", "motion"} or null,
# "words", "sound"}. "at" = shares of the frame; for a person it is where the feet stand. The clock: {"words": [{"w", "t0", "t1"}], "lines": [{"first", "last", "who"}]}. check() names every fault with its row and
# its second; film() draws the film. The figures come from whatifs.comicfig (Job 69), imported inside the functions: the library folder (lib) holds the art, this module draws none of it.
from __future__ import annotations
import functools, math

WORDS = {"kind": ("pair", "face", "hand", "crowd", "walk", "map", "count", "split", "word", "sign", "thought"),
         "crop": ("whole", "left", "middle", "right"),
         "light": ("day", "night", "dusk"),
         "move": ("walk", "run", "turn", "point", "grab", "lift", "throw", "fall", "jump", "hug", "shiver", "laugh", "hide", "freeze"),
         "camera": ("snap", "whip", "follow", "pull", "jolt", "drift"),
         "motion": ("still", "comes", "goes", "flies", "drops", "leans", "nods", "hops", "shakes", "becomes", "blows", "bursts", "drains", "covers")}
FIELDS = ("line", "kind", "place", "crop", "light", "who", "move", "camera", "thing", "words", "sound")      # every row has them; "word" may be absent (0)
PERSON = ("person", "pose", "face", "at", "scale")
THING = ("what", "at", "motion")
SHOT_MOST = 4.5                 # seconds a shot may last at most
CHANGES_LEAST = 17              # cuts in any minute at least (we aim at 21); a film shorter than a minute needs its share of 17
KIND_MOST = 0.35                # the most of the shots one kind may have
WORDS_MOST = 0.08               # the most of the time words may stand on the picture


# ------------------------------------------------------------------ the clock
def _start(r, clock):
    """The second a row starts: the t0 of its word."""
    ln = clock["lines"][int(r["line"])]; return float(clock["words"][int(ln["first"]) + int(r.get("word") or 0)]["t0"])

def end(clock): return float(clock["words"][-1]["t1"]) if clock.get("words") else 0.0

def _sounds():
    try:
        from whatifs import storysound as SD
        return set(SD.library())
    except Exception: return None


# ------------------------------------------------------------------ the check
def _int(v): return isinstance(v, int) and not isinstance(v, bool)

def _xy(v): return isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(q, (int, float)) and not isinstance(q, bool) for q in v)

def check(rows, clock):
    """Every fault of a set of rows on its clock, in plain words, each named with its row and its second: "row 4 at 12.40 s: ...". Empty = fine."""
    out, starts, lines, nw = [], [], clock.get("lines") or [], len(clock.get("words") or [])
    say = lambda i, t, what: out.append(f"row {i} at {t:.2f} s: {what}")
    known = _sounds()
    for i, r in enumerate(rows):
        t = None
        if not isinstance(r, dict): say(i, 0.0, "missing: the row is no row"); starts.append(None); continue
        if _int(r.get("line")) and 0 <= r["line"] < len(lines):
            ln = lines[r["line"]]; w = r.get("word", 0)
            if not _int(w) or w < 0 or int(ln["first"]) + w > int(ln["last"]) or int(ln["first"]) + w >= nw: say(i, float(clock["words"][min(nw - 1, int(ln["first"]))]["t0"]) if nw else 0.0, f"word {w!r} is outside the clock's line {r['line']}")
            else: t = _start(r, clock)
        elif "line" in r: say(i, 0.0, f"line {r.get('line')!r} is outside the clock")
        starts.append(t); at = t if t is not None else 0.0
        for k in FIELDS:
            if k not in r: say(i, at, f"missing field {k}")
        for k in ("kind", "crop", "light", "move", "camera"):
            if k in r and r[k] not in WORDS[k]: say(i, at, f"{k} {r[k]!r} is not a word of WORDS")
        who = r.get("who", [])
        if not isinstance(who, list): say(i, at, "missing: who is no list"); who = []
        for p in who:
            if not isinstance(p, dict): say(i, at, "missing: a person is no person"); continue
            for k in PERSON:
                if k not in p: say(i, at, f"missing field who.{k}")
            if "at" in p and (not _xy(p["at"]) or not all(0.0 <= q <= 1.0 for q in p["at"])): say(i, at, f"{p.get('person')} stands at {p['at']!r}, outside the frame")
        th = r.get("thing")
        if th is not None:
            if not isinstance(th, dict): say(i, at, "missing: thing is neither null nor a thing")
            else:
                for k in THING:
                    if k not in th: say(i, at, f"missing field thing.{k}")
                if "motion" in th and th["motion"] not in WORDS["motion"]: say(i, at, f"motion {th['motion']!r} is not a word of WORDS")
                if "at" in th and not _xy(th["at"]): say(i, at, f"the thing stands at {th['at']!r}, outside the frame")
        s = r.get("sound") or ""
        if s and known is not None and s not in known: say(i, at, f"sound {s!r}: the library has no recording of that name")
        if "words" in r and not isinstance(r["words"], str): say(i, at, "missing: words are no text")
    total = end(clock); timed = [(i, t) for i, t in enumerate(starts) if t is not None]
    for (i, a), (j, b) in zip(timed, timed[1:]):
        if b <= a: say(j, b, f"rows out of order: it starts at or before row {i} ({a:.2f} s)")
    if len(timed) != len(rows) or any(b <= a for (_, a), (_, b) in zip(timed, timed[1:])): return out      # the times below need every row in its place
    ts = [t for _, t in timed] + [total]; dur = [b - (a if k else 0.0) for k, (a, b) in enumerate(zip(ts, ts[1:]))]      # the first shot runs from the film's first frame
    for i, d in enumerate(dur):
        if d > SHOT_MOST + 1e-9: say(i, ts[i], f"the shot lasts {d:.2f} s, over {SHOT_MOST} s")
    cuts = ts[1:-1]
    if total >= 60.0:
        for a in [0.0] + cuts:
            if a + 60.0 > total + 1e-9: break
            n = sum(1 for c in cuts if a < c <= a + 60.0)
            if n < CHANGES_LEAST: k = next((i for i, t in enumerate(ts[:-1]) if t >= a), 0); say(k, a, f"{n} changes in the minute from here, under {CHANGES_LEAST}"); break
    elif rows and len(cuts) < int(CHANGES_LEAST * total / 60.0): say(0, ts[0], f"{len(cuts)} changes in {total:.0f} s, under {CHANGES_LEAST} a minute")
    for i in range(1, len(rows)):
        if rows[i].get("kind") == rows[i - 1].get("kind") and rows[i].get("crop") == rows[i - 1].get("crop"): say(i, ts[i], f"the same kind and crop as the row before ({rows[i].get('kind')}, {rows[i].get('crop')})")
    count = {}
    for r in rows: count[r.get("kind")] = count.get(r.get("kind"), 0) + 1
    for k, n in count.items():
        if rows and n / len(rows) > KIND_MOST: i = [j for j, r in enumerate(rows) if r.get("kind") == k][int(KIND_MOST * len(rows))]; say(i, ts[i], f"kind {k} has {n} of {len(rows)} shots, over {KIND_MOST:.0%}".replace("%", " per cent"))
    last = {}
    for i, r in enumerate(rows):
        p, seen = r.get("place"), (r.get("light"), r.get("crop"))
        if i and rows[i - 1].get("place") != p and last.get(p) == seen: say(i, ts[i], f"place {p} comes back with the same light and crop as last time ({seen[0]}, {seen[1]})")
        last[p] = seen
    shown = 0.0
    for i, r in enumerate(rows):
        if str(r.get("words") or "").strip():
            shown += dur[i]
            if total and shown / total > WORDS_MOST: say(i, ts[i], f"words stand on the picture {shown:.1f} s of {total:.1f} s, over {WORDS_MOST:.0%}".replace("%", " per cent")); break
    return out


# ------------------------------------------------------------------ the frame and the cut
W, H = 1920, 1080
PIECE_PX = 648                  # a piece drawn at scale 1.0 is so many pixels high (comicfig)
FIG_FPS = 15                    # the figures are drawn so many times a second; the camera moves every frame
TINT = {"day": (1.0, 1.0, 1.0), "dusk": (0.66, 0.74, 1.0), "night": (0.62, 0.44, 0.34)}      # BGR factors of the place, the things and the people
FLAT = (196, 210, 222)          # a place with no picture is this colour (BGR), tinted by its light

def spans(rows, clock, fps=30):
    """[(first frame, frame after the last)] of every shot: a shot starts on the frame of its word's t0 and ends where the next starts; the first runs from the film's first frame, the last to the clock's end."""
    f = [round(_start(r, clock) * fps) for r in rows]; f[0:1] = [0] if f else []; f.append(round(end(clock) * fps))
    return list(zip(f, f[1:]))

def _line_of(clock):
    out = [None] * len(clock.get("words") or [])
    for k, ln in enumerate(clock.get("lines") or []):
        for j in range(int(ln["first"]), int(ln["last"]) + 1):
            if 0 <= j < len(out): out[j] = k
    return out

def mouth(person, clock, t, _lines=None):
    """The mouth of `person` at second t: half or open while a word of a line that is said by him sounds (they change FIG_FPS / 2 times a second), shut between the words and for everybody else."""
    import bisect
    ws = clock.get("words") or []; k = bisect.bisect_right([w["t0"] for w in ws], t) - 1
    if k < 0 or not ws[k]["t0"] <= t < ws[k]["t1"]: return "shut"
    ln = (_lines or _line_of(clock))[k]
    if ln is None or not person or (clock["lines"][ln].get("who") or "") != person: return "shut"
    return "open" if int((t - ws[k]["t0"]) * FIG_FPS / 2) % 2 == 0 else "half"

def _fig():
    import importlib
    return importlib.import_module("whatifs.comicfig")

def _lay(dst, spr, M):
    """Lays the BGRA sprite onto the BGR frame dst through M (2x3: sprite pixels to frame pixels), only where it falls."""
    import cv2, numpy as np
    h, w = spr.shape[:2]; c = np.float32([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]]) @ np.float32(M).T
    x0, y0 = max(0, int(math.floor(c[:, 0].min()))), max(0, int(math.floor(c[:, 1].min()))); x1, y1 = min(dst.shape[1], int(math.ceil(c[:, 0].max())) + 1), min(dst.shape[0], int(math.ceil(c[:, 1].max())) + 1)
    if x1 <= x0 or y1 <= y0: return
    m = np.float32(M).copy(); m[:, 2] -= (x0, y0)
    q = cv2.warpAffine(spr, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = q[:, :, 3:].astype(np.float32) * (1 / 255.0)
    if not a.any(): return
    roi = dst[y0:y1, x0:x1]; roi[:] = (roi * (1 - a) + q[:, :, :3] * a + 0.5).astype(np.uint8)

def _aff(z=1.0, ang=0.0, sx=1.0, sy=1.0, shear=0.0, at=(0.0, 0.0), to=(0.0, 0.0)):
    """2x3: a point `at` of the sprite goes to `to`; about it the sprite is sheared (x by -shear * y), scaled (sx, sy, z) and turned (degrees, with the clock)."""
    import numpy as np
    r = math.radians(ang); c, s = math.cos(r), math.sin(r)
    A = np.array([[c, -s], [s, c]]) @ np.array([[z * sx, 0], [0, z * sy]]) @ np.array([[1, -shear], [0, 1]])
    b = np.array(to) - A @ np.array(at); return np.hstack([A, b[:, None]]).astype(np.float32)

def _then(C, M):
    """C after M, both 2x3."""
    import numpy as np
    a = np.vstack([C, [0, 0, 1]]); b = np.vstack([M, [0, 0, 1]]); return (a @ b)[:2].astype(np.float32)


class Stage:
    """Draws the frames of a set of rows: one per process, with what it composed kept in memory (places, figures, words)."""
    def __init__(self, rows, places, clock, lib, fps=30, notes=None):
        self.rows, self.places, self.clock, self.lib, self.fps = rows, dict(places or {}), clock, lib, fps
        self.notes = notes if notes is not None else []; self.sp = spans(rows, clock, fps); self.starts = [a for a, _ in self.sp]; self._lines = _line_of(clock); self._memo = {}

    def _note(self, x):
        if x not in self.notes: self.notes.append(x)

    def memo(self, key, make):
        if key not in self._memo: self._memo[key] = make()
        return self._memo[key]

    # ---- the place
    def ground(self, place, light):
        """(the place's picture, tinted, BGR uint8; or None = a flat colour)."""
        def make():
            import cv2, numpy as np
            p = self.places.get(place); im = cv2.imread(p) if p and __import__("os").path.isfile(p) else None
            if im is None: self._note(f"place {place}: no picture, drawn as a flat colour"); return None
            f = max(W / im.shape[1], H / im.shape[0]) * 1.5
            if f < 1: im = cv2.resize(im, (round(im.shape[1] * f), round(im.shape[0] * f)), interpolation=cv2.INTER_AREA)
            return np.clip(im.astype(np.float32) * np.float32(TINT[light]), 0, 255).astype(np.uint8)
        return self.memo(("ground", place, light), make)

    def back(self, r, C, dst):
        """The place behind the shot, in its crop, through the camera C."""
        import cv2, numpy as np
        from whatifs.setfilm import ZOOM
        im = self.ground(r["place"], r["light"])
        if im is None: dst[:] = np.clip(np.float32(FLAT) * np.float32(TINT[r["light"]]), 0, 255).astype(np.uint8); return
        h, w = im.shape[:2]; z, xc = ZOOM[r["crop"]]; b = max(W / w, H / h) * z; half = W / 2 / b; x = min(w - half, max(half, w * xc)); y = h / 2
        M = _then(C, np.float32([[b, 0, W / 2 - b * x], [0, b, H / 2 - b * y]]))
        cv2.warpAffine(im, M, (W, H), dst=dst, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    # ---- the people
    def piece(self, person, pose, face, mo, scale, flip, light):
        """One figure as BGRA and its feet, tinted by the light: comicfig composes it, it is kept here."""
        def make():
            import numpy as np
            a, (ax, ay) = _fig().draw(person, pose, face, mo, scale, flip=flip, lib=self.lib); a = np.ascontiguousarray(np.asarray(a, np.uint8)[:, :, [2, 1, 0, 3]])
            if light != "day": a[:, :, :3] = np.clip(a[:, :, :3] * np.float32(TINT[light]), 0, 255).astype(np.uint8)
            return a, (float(ax), float(ay))
        return self.memo(("piece", person, pose, face, mo, round(scale, 2), bool(flip), light), make)

    def person(self, dst, C, r, k, j, p, tq, tau, dur):
        """One person of row k: its pose, face and mouth at the figure's own time tq, laid through the camera."""
        cf = _fig(); seed = 7 * k + j; live = cf.alive(tq, seed); face = "blink" if live.get("blink") and p.get("face") != "blink" else p["face"]
        mo = mouth(p["person"], self.clock, tq, self._lines); pose, flip = p["pose"], bool(p.get("flip"))
        spr, (ax, ay) = self.piece(p["person"], pose, face, mo, float(p["scale"]), flip, r["light"])
        x, y = float(p["at"][0]) * W, float(p["at"][1]) * H; br = float(live.get("breath") or 1.0)
        _lay(dst, spr, _then(C, _aff(sy=br, sx=2.0 - br, at=(ax, ay), to=(x, y))))

    # ---- the words
    def text(self, s, px, ink=(20, 20, 20), paper=(250, 250, 245)):
        """A box of words as BGRA."""
        def make():
            import numpy as np
            from PIL import Image, ImageDraw
            from whatifs import drawn as DR
            f = DR.font(px); x0, y0, x1, y1 = f.getbbox(s); pad = px // 3; im = Image.new("RGBA", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), (*paper[::-1], 255 if paper else 0))
            ImageDraw.Draw(im).text((pad - x0, pad - y0), s, font=f, fill=(*ink[::-1], 255)); a = np.asarray(im)[:, :, [2, 1, 0, 3]].copy()
            if paper: a[:3, :, :3] = a[-3:, :, :3] = a[:, :3, :3] = a[:, -3:, :3] = 20
            return a
        return self.memo(("text", s, px, ink, paper), make)

    def words(self, dst, r, tau):
        s = str(r.get("words") or "").strip()
        if not s: return
        spr = self.text(s, 64); h, w = spr.shape[:2]; _lay(dst, spr, _aff(at=(w / 2, 0), to=(W / 2, 40)))

    # ---- a frame
    def camera(self, r, tau, dur): return _aff()

    def frame(self, n):
        """Frame n of the film, BGR uint8 (H, W, 3)."""
        import bisect, numpy as np
        k = max(0, bisect.bisect_right(self.starts, n) - 1); a, b = self.sp[k]; r = self.rows[k]; dur = (b - a) / self.fps; tau = (n - a) / self.fps
        nq = math.floor(n * FIG_FPS / self.fps); tq = nq / FIG_FPS; tauq = max(0.0, tq - a / self.fps)
        dst = np.empty((H, W, 3), np.uint8); C = self.camera(r, tau, dur); self.back(r, C, dst)
        for j, p in enumerate(r.get("who") or []): self.person(dst, C, r, k, j, p, tq, tauq, dur)
        self.words(dst, r, tau)
        return dst


def picture(rows, places, clock, lib, n, fps=30, notes=None):
    """Frame n of the film of these rows, alone (a still, a test): BGR uint8 1920 x 1080."""
    return Stage(rows, places, clock, lib, fps, notes).frame(n)
