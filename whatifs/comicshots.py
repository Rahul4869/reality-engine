"""THE COMIC SHOTS: rows of shots on the voice's clock become a film without sound, drawn like a quick comic from a library of art drawn once and moved by code (Job 70). See docs/CURRENT/SYSTEM.md."""
# A shot row (the same words in jobs 69, 70 and 71): {"line", "word", "kind", "place", "crop", "light", "who": [{"person", "pose", "face", "at", "scale"}], "move", "camera", "thing": {"what", "at", "motion"} or null,
# "words", "sound"}. "at" = shares of the frame; for a person it is where the feet stand. The clock: {"words": [{"w", "t0", "t1"}], "lines": [{"first", "last", "who"}]}. check() names every fault with its row and
# its second; film() draws the film. The figures come from whatifs.comicfig (Job 69), imported inside the functions: the library folder (lib) holds the art, this module draws none of it.
from __future__ import annotations
import functools, math, re

import numpy as np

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

    def figure(self, r, k, j, p, tq, tauq, dur, walking=False):
        """(BGRA, feet, breath) of one person of row k at the figure's own time tq: its pose, its face (a blink now and then), its mouth on the voice."""
        cf = _fig(); live = cf.alive(tq, 7 * k + j); face = "blink" if live.get("blink") and p.get("face") != "blink" else p["face"]
        mo = mouth(p["person"], self.clock, tq, self._lines); pose = p["pose"]
        if walking and pose in ("stand", "walk1", "walk2"): pose = ("walk1", "walk2")[int(tq * 4) % 2]
        spr, feet = self.piece(p["person"], pose, face, mo, float(p["scale"]), bool(p.get("flip")), r["light"])
        return spr, feet, float(live.get("breath") or 1.0)

    def person(self, dst, C, r, k, j, p, tq, tau, dur, walking=False):
        """One person of row k, laid through the camera."""
        spr, (ax, ay), br = self.figure(r, k, j, p, tq, tau, dur, walking)
        x, y = float(p["at"][0]) * W, float(p["at"][1]) * H
        _lay(dst, spr, _then(C, _aff(sy=br, sx=2.0 - br, at=(ax, ay), to=(x, y))))

    # ---- the words
    def text(self, s, px, ink=(20, 20, 20), paper=(250, 250, 245)):
        """A box of words as BGRA."""
        def make():
            import numpy as np
            from PIL import Image, ImageDraw
            from whatifs import drawn as DR
            f = DR.font(px); x0, y0, x1, y1 = f.getbbox(s); pad = px // 3; im = Image.new("RGBA", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), (*paper[::-1], 255) if paper else (0, 0, 0, 0))
            ImageDraw.Draw(im).text((pad - x0, pad - y0), s, font=f, fill=(*ink[::-1], 255)); a = np.asarray(im)[:, :, [2, 1, 0, 3]].copy()
            if paper: a[:3, :, :3] = a[-3:, :, :3] = a[:, :3, :3] = a[:, -3:, :3] = 20
            return a
        return self.memo(("text", s, px, ink, paper), make)

    def words(self, dst, r, tau):
        s = str(r.get("words") or "").strip()
        if not s: return
        spr = self.text(s, 64); h, w = spr.shape[:2]; _lay(dst, spr, _aff(at=(w / 2, 0), to=(W / 2, 40)))

    # ---- the thing
    def thing_sprite(self, what, light, h=320):
        """The thing as BGRA: its picture when `what` names a file (as it stands, or in the library folder), else a simple coloured shape with the word on it."""
        def make():
            import os, zlib, cv2, numpy as np
            for p in (what, os.path.join(str(self.lib or ""), what), os.path.join(str(self.lib or ""), "things", what)):
                if what and re.search(r"\.(png|jpg|jpeg|webp)$", what, re.I) and os.path.isfile(p):
                    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
                    if im is not None:
                        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA) if im.ndim == 2 else cv2.cvtColor(im, cv2.COLOR_BGR2BGRA) if im.shape[2] == 3 else im
                        f = h / im.shape[0]; break
            else:
                word = re.sub(r"[^A-Za-z0-9 '!?-]", "", str(what or "")).strip()[:16] or "?"; hue = zlib.crc32(word.lower().encode()) % 180
                col = cv2.cvtColor(np.uint8([[[hue, 170, 235]]]), cv2.COLOR_HSV2BGR)[0, 0].tolist(); t = self.text(word.upper(), 64, ink=(255, 255, 255), paper=None)
                w = max(h, t.shape[1] + 80); im = np.zeros((h, w, 4), np.uint8)
                cv2.ellipse(im, (w // 2, h // 2), (w // 2 - 8, h // 2 - 8), 0, 0, 360, (*col, 255), -1, cv2.LINE_AA); cv2.ellipse(im, (w // 2, h // 2), (w // 2 - 8, h // 2 - 8), 0, 0, 360, (25, 25, 25, 255), 7, cv2.LINE_AA)
                _lay3(im, t, (w - t.shape[1]) // 2, (h - t.shape[0]) // 2); f = 1.0
            if f != 1.0: im = cv2.resize(im, (max(1, round(im.shape[1] * f)), max(1, round(im.shape[0] * f))), interpolation=cv2.INTER_AREA)
            if light != "day": im[:, :, :3] = np.clip(im[:, :, :3] * np.float32(TINT[light]), 0, 255).astype(np.uint8)
            return np.ascontiguousarray(im)
        return self.memo(("thing", what, light, h), make)

    def thing(self, dst, C, r, tau, dur, size=1.0, at=None, label=""):
        th = r.get("thing")
        if not th: return
        spr = self.thing_sprite(str(th.get("what") or ""), r["light"])
        if label: spr = self.labelled(spr, label)
        x, y = at or (float(th["at"][0]) * W, float(th["at"][1]) * H); st = self.motion(th.get("motion") or "still", tau, dur)
        h, w = spr.shape[:2]; z = size * st["z"]
        _lay(dst, spr if st["a"] >= 0.999 else _faded(spr, st["a"]), _then(C, _aff(z=z, ang=st["ang"], sx=st["sx"], sy=st["sy"], at=(w / 2, h / 2), to=(x + st["dx"] * W, y + st["dy"] * H))))

    def motion(self, kind, tau, dur): return {"dx": 0.0, "dy": 0.0, "z": 1.0, "ang": 0.0, "sx": 1.0, "sy": 1.0, "a": 1.0}

    def labelled(self, spr, s, cy=0.5):
        def make():
            t = self.text(s.upper()[:24], 56); out = spr.copy(); h, w = out.shape[:2]
            if t.shape[1] > w - 20:
                import cv2
                f = (w - 20) / t.shape[1]; t = cv2.resize(t, (w - 20, max(1, round(t.shape[0] * f))), interpolation=cv2.INTER_AREA)
            _lay3(out, t, (w - t.shape[1]) // 2, int(h * cy - t.shape[0] / 2)); return out
        return self.memo(("label", id(spr), s, cy), make)

    # ---- the kinds: what each draws on its place
    def k_pair(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); self.thing(dst, C, r, tau, dur); self.people(dst, C, r, k, tq, tauq, dur)

    def k_face(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, _then(C, _aff(z=1.9, at=(W / 2, H * 0.45), to=(W / 2, H / 2))), dst); self.vignette(dst)
        who = r.get("who") or []
        if not who: return
        p = who[0]; spr, (ax, ay), live = self.figure(r, k, 0, p, tq, tauq, dur); h = spr.shape[0]; z = 1.15 * H / (0.42 * h)
        x = min(0.68, max(0.32, float(p["at"][0]))) * W
        _lay(dst, spr, _then(C, _aff(z=z, sy=live, sx=2.0 - live, at=(ax, 0.2 * h), to=(x, 0.52 * H))))

    def k_hand(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); th = r.get("thing"); goal = (0.62 * W, 0.5 * H)
        if th: self.thing(dst, C, r, tau, dur, size=1.9, at=goal)
        reach = 0.85 + 0.15 * _eo(min(1.0, tau / 0.5)); hand = self.hand_sprite(r["light"]); h, w = hand.shape[:2]
        _lay(dst, hand, _then(C, _aff(z=1.6, ang=-28, at=(w * 0.5, h), to=(goal[0] - 0.17 * W * reach, H + 40 - 0.42 * H * reach))))

    def k_crowd(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); many = self.memo(("crowd", k), lambda: [(np.ascontiguousarray(np.asarray(a, np.uint8)[:, :, [2, 1, 0, 3]]), (float(ax), float(ay))) for a, (ax, ay) in _fig().crowd(15, 11 * k + 3, self.lib)])
        for j, (spr, (ax, ay)) in enumerate(many):
            row, i = (0, j) if j < 6 else (1, j - 6) if j < 11 else (2, j - 11); n = (6, 5, 4)[row]; z = (0.55, 0.75, 1.0)[row] * PIECE_PX * 0.6 / max(1, spr.shape[0])
            x = (i + 0.5 + 0.3 * (row % 2)) / n * W; y = (0.62, 0.78, 0.97)[row] * H + 6 * math.sin(2 * math.pi * 2 * tq + j)
            _lay(dst, spr, _then(C, _aff(z=z, at=(ax, ay), to=(x, y))))
        self.thing(dst, C, r, tau, dur); self.people(dst, C, r, k, tq, tauq, dur)

    def k_walk(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, _then(C, _aff(z=1.15, at=(W / 2 + 0.04 * W * tau, H / 2), to=(W / 2, H / 2))), dst)      # far: the place, slowly
        tree, bush = self.tree_sprite(r["light"]), self.bush_sprite(r["light"])
        for depth, spr, gap, speed, y, z in ((1, tree, 0.42, 0.22, 0.86, 1.0), (2, bush, 0.55, 0.9, 1.08, 1.6)):
            off = (speed * tau) % gap
            for i in range(-1, int(1 / gap) + 3):
                x = (i * gap - off) * W; h, w = spr.shape[:2]; _lay(dst, spr, _then(C, _aff(z=z, at=(w / 2, h), to=(x, y * H))))
            if depth == 1: self.people(dst, C, r, k, tq, tauq, dur, walking=True); self.thing(dst, C, r, tau, dur)

    def k_map(self, dst, C, r, k, tq, tauq, tau, dur):
        import cv2
        base, path = self.map_base(k, r["light"]); cv2.warpAffine(base, C, (W, H), dst=dst, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        u = _eo(min(1.0, tau / max(0.5, 0.8 * dur)), 2.2); n = max(1, int(u * (len(path) - 1))); pts = (np.float32([path[:n + 1]]).reshape(-1, 1, 2) @ C[:, :2].T + C[:, 2]).astype(np.int32)
        cv2.polylines(dst, [pts], False, (40, 40, 200), 9, cv2.LINE_AA); x, y = pts[-1, 0]; b = 1 + 0.15 * math.sin(2 * math.pi * 3 * tau)
        cv2.circle(dst, (int(x), int(y - 30 * b)), int(22 * b), (30, 30, 220), -1, cv2.LINE_AA); cv2.line(dst, (int(x), int(y)), (int(x), int(y - 30 * b)), (30, 30, 220), 6, cv2.LINE_AA)
        if r.get("thing"): self.thing(dst, C, r, tau, dur, size=0.5, at=tuple(path[-1]))
        self.people(dst, C, r, k, tq, tauq, dur, small=0.45)

    def k_count(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); dst[:] = (dst * 0.3 + np.float32((52, 40, 30))).astype(np.uint8); src = str(r.get("words") or (r.get("thing") or {}).get("what") or "")
        to, unit = number(src); u = _ease(min(1.0, tau / max(0.4, 0.7 * dur))); bob = 8 * math.sin(2 * math.pi * 1.5 * tq)
        if calendar(src):
            page = self.text("DAY", 60, ink=(250, 250, 250), paper=(40, 40, 190)); _lay(dst, page, _aff(at=(page.shape[1] / 2, 0), to=(W / 2, 0.2 * H + bob)))
            v = self.text(f"{max(1, round(u * to)):,}", 210); _lay(dst, v, _aff(ang=6 * (1 - u) * math.sin(9 * tau), at=(v.shape[1] / 2, 0), to=(W / 2, 0.3 * H + bob)))
        else:
            v = self.text(_fmt_n(u * to), 220, ink=(250, 250, 250), paper=None); _lay(dst, v, _aff(at=(v.shape[1] / 2, 0), to=(W / 2, 0.22 * H + bob)))
            import cv2
            cv2.rectangle(dst, (int(0.15 * W), int(0.66 * H)), (int(0.85 * W), int(0.7 * H)), (90, 90, 90), -1); cv2.rectangle(dst, (int(0.15 * W), int(0.66 * H)), (int((0.15 + 0.7 * u) * W), int(0.7 * H)), (255, 220, 120), -1)
            for i in range(11): x = int((0.15 + 0.07 * i) * W); cv2.line(dst, (x, int(0.71 * H)), (x, int(0.74 * H)), (230, 230, 230), 4)
        if unit: t = self.text(unit.upper(), 72, ink=(120, 220, 255), paper=None); _lay(dst, t, _aff(at=(t.shape[1] / 2, 0), to=(W / 2, 0.78 * H)))
        self.people(dst, C, r, k, tq, tauq, dur, small=0.5, side=True)

    def k_split(self, dst, C, r, k, tq, tauq, tau, dur):
        import cv2
        who = r.get("who") or []; a = dict(r, crop="left", who=who[:1]); b = dict(r, crop="right", light={"day": "dusk", "dusk": "night", "night": "day"}[r["light"]], who=who[1:])
        half = np.empty_like(dst); self.back(a, C, dst); self.thing(dst, C, a, tau, dur); self.people(dst, C, a, k, tq, tauq, dur)
        self.back(b, C, half); self.people(half, C, b, k, tq, tauq, dur, shift=0.0)
        m = int(W * (0.5 + 0.004 * math.sin(2 * math.pi * 2 * tq))); dst[:, m:] = half[:, m:]
        zig = np.int32([[m + (14 if i % 2 else -14), int(i * H / 12)] for i in range(13)]); cv2.polylines(dst, [zig], False, (255, 255, 255), 16, cv2.LINE_AA); cv2.polylines(dst, [zig], False, (20, 20, 20), 5, cv2.LINE_AA)

    def k_word(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); self.vignette(dst); s = str(r.get("words") or (r.get("thing") or {}).get("what") or "").strip() or "!"
        if r.get("thing"): self.thing(dst, C, r, tau, dur, size=1.8, at=(W / 2, 0.5 * H), label=s.split()[0])
        else:
            board = self.labelled(self.board_sprite(r["light"]), s.split()[0]); h, w = board.shape[:2]; z = 0.6 + 0.4 * _back(min(1.0, tau / 0.35))
            _lay(dst, board, _then(C, _aff(z=z, ang=-4 + 2 * math.sin(2 * math.pi * tq), at=(w / 2, h / 2), to=(W / 2, 0.48 * H))))
        self.people(dst, C, r, k, tq, tauq, dur, small=0.6, side=True)

    def k_sign(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); th = r.get("thing") or {}; what = str(th.get("what") or "").lower(); s = str(r.get("words") or th.get("what") or "!").strip()
        form = "phone" if "phone" in what else "news" if re.search(r"news|paper", what) else "sign"; spr = self.labelled(self.sign_sprite(form, r["light"]), s, {"phone": 0.3, "news": 0.11, "sign": 0.24}[form]); h, w = spr.shape[:2]
        z = 0.8 + 0.2 * _back(min(1.0, tau / 0.3)); _lay(dst, spr, _then(C, _aff(z=z, ang=3 * math.sin(2 * math.pi * 0.7 * tq), at=(w / 2, h / 2), to=(0.58 * W, 0.47 * H))))
        self.people(dst, C, r, k, tq, tauq, dur, small=0.8, side=True)

    def k_thought(self, dst, C, r, k, tq, tauq, tau, dur):
        import cv2
        self.back(r, C, dst); self.people(dst, C, r, k, tq, tauq, dur); who = r.get("who") or []
        hx, hy = (float(who[0]["at"][0]) * W, (float(who[0]["at"][1]) - 0.55 * float(who[0]["scale"]) * PIECE_PX / H) * H) if who else (0.3 * W, 0.7 * H)
        cx, cy = min(0.72 * W, hx + 0.22 * W), max(0.24 * H, hy - 0.3 * H); g = _eo(min(1.0, tau / 0.4)); b = 1 + 0.02 * math.sin(2 * math.pi * 1.2 * tq)
        for i, (fx, rr) in enumerate(((0.25, 14), (0.5, 24), (0.75, 36))): x, y = hx + (cx - hx) * fx, hy + (cy - hy) * fx; cv2.circle(dst, (int(x), int(y)), int(rr * g), (250, 250, 250), -1, cv2.LINE_AA); cv2.circle(dst, (int(x), int(y)), int(rr * g), (20, 20, 20), 4, cv2.LINE_AA)
        ax, ay = int(0.24 * W * g * b), int(0.21 * H * g * b)
        if ax > 4:
            puffs = [(int(cx + dx * ax * 1.05), int(cy + dy * ay * 1.05), int(ax * 0.45), int(ay * 0.5)) for dx, dy in ((-0.6, 0), (0.6, 0), (0, -0.55), (0, 0.5), (-0.4, -0.4), (0.4, 0.4))] + [(int(cx), int(cy), ax, ay)]
            for x, y, a, b in puffs: cv2.ellipse(dst, (x, y), (a, b), 0, 0, 360, (20, 20, 20), 12, cv2.LINE_AA)
            for x, y, a, b in puffs: cv2.ellipse(dst, (x, y), (a, b), 0, 0, 360, (250, 250, 250), -1, cv2.LINE_AA)
            if r.get("thing"): self.thing(dst, C, r, tau, dur, size=0.75 * g, at=(cx, cy))
            else: q = self.text("?", 160, paper=None); _lay(dst, q, _aff(z=g, at=(q.shape[1] / 2, q.shape[0] / 2), to=(cx, cy)))

    # ---- what the kinds share
    def people(self, dst, C, r, k, tq, tauq, dur, small=1.0, side=False, walking=False, shift=0.0):
        for j, p in enumerate(r.get("who") or []):
            if side or small != 1.0: p = dict(p, scale=float(p["scale"]) * small, at=[0.12 + 0.1 * j if side else float(p["at"][0]), float(p["at"][1])])
            self.person(dst, C, r, k, j, p, tq, tauq, dur, walking=walking)

    def vignette(self, dst):
        v = self.memo(("vignette",), lambda: (0.55 + 0.45 * np.clip(1.25 - np.hypot(*np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H))) * 0.75, 0, 1))[:, :, None].astype(np.float32))
        dst[:] = (dst * v).astype(np.uint8)

    def hand_sprite(self, light): return self.memo(("hand", light), lambda: _tinted(_hand(), light))
    def tree_sprite(self, light): return self.memo(("tree", light), lambda: _tinted(_tree(), light))
    def bush_sprite(self, light): return self.memo(("bush", light), lambda: _tinted(_bush(), light))
    def board_sprite(self, light): return self.memo(("board", light), lambda: _tinted(_board(), light))
    def sign_sprite(self, form, light): return self.memo(("sign", form, light), lambda: _tinted(_sign(form), light))
    def map_base(self, k, light): return self.memo(("map", k, light), lambda: _map(7 * k + 1, light))

    # ---- a frame
    def camera(self, r, tau, dur): return _aff()

    def frame(self, n):
        """Frame n of the film, BGR uint8 (H, W, 3)."""
        import bisect, numpy as np
        k = max(0, bisect.bisect_right(self.starts, n) - 1); a, b = self.sp[k]; r = self.rows[k]; dur = (b - a) / self.fps; tau = (n - a) / self.fps
        nq = math.floor(n * FIG_FPS / self.fps); tq = nq / FIG_FPS; tauq = max(0.0, tq - a / self.fps)
        dst = np.empty((H, W, 3), np.uint8); C = self.camera(r, tau, dur)
        getattr(self, "k_" + r["kind"])(dst, C, r, k, tq, tauq, tau, dur)
        if r["kind"] not in ("word", "sign", "count"): self.words(dst, r, tau)
        return dst


def picture(rows, places, clock, lib, n, fps=30, notes=None):
    """Frame n of the film of these rows, alone (a still, a test): BGR uint8 1920 x 1080."""
    return Stage(rows, places, clock, lib, fps, notes).frame(n)


# ------------------------------------------------------------------ small drawings by code, each made once
def _eo(v, p=3.0):
    from whatifs.storystage import _eo as f
    return f(v, p)

def _back(v, s=1.7):
    from whatifs.storystage import _back as f
    return f(v, s)

def _ring(k, f=5.0, d=7.0):
    from whatifs.storystage import _ring as g
    return g(k, f, d)

def _ease(v):
    from whatifs.drawn import ease
    return ease(v)

def number(s):
    """(the number a text names, the word after it): "300 kettles" = (300.0, "kettles"); a text without one counts to 10."""
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s*([A-Za-z]+)?", s or "")
    if not m: return 10.0, ""
    return float(m.group(1).replace(",", "")), (m.group(2) or "")

def calendar(s): return bool(re.search(r"\b(day|days|week|weeks|month|months|year|years|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december)\b", s or "", re.I))

def _fmt_n(v): return f"{v:,.0f}" if abs(v) >= 10 else f"{v:.1f}".rstrip("0").rstrip(".")

def _lay3(dst, spr, x, y):
    """Lays the BGRA sprite into the BGRA picture dst at (x, y), keeping dst's own shape."""
    h, w = spr.shape[:2]; x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0: return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x]; a = s[:, :, 3:].astype(np.float32) / 255; d = dst[y0:y1, x0:x1]
    d[:, :, :3] = (d[:, :, :3] * (1 - a) + s[:, :, :3] * a + 0.5).astype(np.uint8); d[:, :, 3] = np.maximum(d[:, :, 3], s[:, :, 3])

def _faded(spr, a):
    out = spr.copy(); out[:, :, 3] = (out[:, :, 3] * max(0.0, min(1.0, a))).astype(np.uint8); return out

def _tinted(spr, light):
    if light != "day": spr = spr.copy(); spr[:, :, :3] = np.clip(spr[:, :, :3] * np.float32(TINT[light]), 0, 255).astype(np.uint8)
    return spr

def _hand():
    """A big open hand, from the wrist (bottom middle) up."""
    import cv2
    a = np.zeros((520, 380, 4), np.uint8); skin, ink = (150, 190, 240, 255), (30, 30, 30, 255)
    fingers = [((95, 230), (60, 70)), ((160, 210), (150, 30)), ((225, 215), (230, 40)), ((285, 240), (305, 95)), ((95, 330), (15, 250))]
    for lw, col in ((70, ink), (58, skin)):
        cv2.ellipse(a, (190, 360), (130, 150), 0, 0, 360, col, -1 if col is skin else 12, cv2.LINE_AA)
        for p, q in fingers: cv2.line(a, p, q, col, lw, cv2.LINE_AA)
        cv2.rectangle(a, (120, 430), (260, 520), col, -1)
    return a

def _tree():
    import cv2
    a = np.zeros((560, 300, 4), np.uint8); cv2.rectangle(a, (130, 300), (170, 560), (40, 70, 110, 255), -1)
    for (x, y), r in (((150, 170), 120), ((90, 240), 80), ((210, 240), 80)): cv2.circle(a, (x, y), r, (40, 140, 60, 255), -1, cv2.LINE_AA); cv2.circle(a, (x, y), r, (20, 60, 30, 255), 5, cv2.LINE_AA)
    return a

def _bush():
    import cv2
    a = np.zeros((300, 700, 4), np.uint8)
    for x, r in ((150, 140), (330, 170), (530, 150)): cv2.circle(a, (x, 300), r, (25, 70, 30, 255), -1, cv2.LINE_AA)
    return a

def _board():
    import cv2
    a = np.zeros((300, 760, 4), np.uint8); cv2.rectangle(a, (10, 10), (750, 290), (60, 120, 190, 255), -1); cv2.rectangle(a, (10, 10), (750, 290), (30, 50, 80, 255), 10)
    for y in (90, 170, 250): cv2.line(a, (20, y), (740, y), (50, 100, 160, 255), 3)
    return a

def _sign(form):
    import cv2
    if form == "phone":
        a = np.zeros((760, 420, 4), np.uint8); cv2.rectangle(a, (10, 10), (410, 750), (30, 30, 30, 255), -1); cv2.rectangle(a, (40, 80), (380, 680), (240, 225, 200, 255), -1); cv2.circle(a, (210, 715), 18, (90, 90, 90, 255), -1); return a
    if form == "news":
        a = np.zeros((640, 900, 4), np.uint8); cv2.rectangle(a, (0, 0), (900, 640), (215, 225, 230, 255), -1); cv2.rectangle(a, (30, 30), (870, 110), (40, 40, 40, 255), -1)
        for y in range(420, 620, 34): cv2.line(a, (40, y), (860, y), (140, 140, 140, 255), 10)
        return a
    a = np.zeros((760, 760, 4), np.uint8); cv2.rectangle(a, (355, 300), (405, 760), (70, 70, 80, 255), -1); cv2.rectangle(a, (20, 40), (740, 330), (60, 160, 60, 255), -1); cv2.rectangle(a, (20, 40), (740, 330), (250, 250, 250, 255), 10); return a

def _map(seed, light):
    """A map drawn by code: paper, land, a grid and a route from one end to the other ([(x, y)] in frame pixels)."""
    import cv2
    rng = np.random.default_rng(seed); im = np.empty((H, W, 3), np.uint8); im[:] = (170, 205, 225)
    for _ in range(7):
        c = (int(rng.uniform(0, W)), int(rng.uniform(0, H))); pts = np.int32([[c[0] + rng.uniform(140, 380) * math.cos(a) , c[1] + rng.uniform(100, 280) * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 14)])
        cv2.fillPoly(im, [pts], (120, 190, 150), cv2.LINE_AA); cv2.polylines(im, [pts], True, (70, 120, 90), 4, cv2.LINE_AA)
    for x in range(0, W, 160): cv2.line(im, (x, 0), (x, H), (150, 185, 205), 1)
    for y in range(0, H, 160): cv2.line(im, (0, y), (W, y), (150, 185, 205), 1)
    a, b = (0.12 * W, rng.uniform(0.6, 0.8) * H), (0.86 * W, rng.uniform(0.2, 0.4) * H); mid = ((a[0] + b[0]) / 2, rng.uniform(0.1, 0.9) * H)
    path = [((1 - u) ** 2 * a[0] + 2 * (1 - u) * u * mid[0] + u * u * b[0], (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * mid[1] + u * u * b[1]) for u in np.linspace(0, 1, 120)]
    for i in range(0, 118, 6): cv2.line(im, tuple(int(v) for v in path[i]), tuple(int(v) for v in path[i + 3]), (90, 90, 90), 4, cv2.LINE_AA)
    for p in (a, b): cv2.circle(im, (int(p[0]), int(p[1])), 18, (40, 40, 40), -1, cv2.LINE_AA)
    if light != "day": im = np.clip(im * np.float32(TINT[light]), 0, 255).astype(np.uint8)
    return im, path
