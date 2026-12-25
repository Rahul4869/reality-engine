"""THE COMIC CHECK: a comic film goes public without a person looking at it, so code finds its faults first (Rs 0) and a model is asked only what is broken and where (Job 73). See docs/CURRENT/SYSTEM.md."""
# verdict(row, path) -> ("pass"|"fail"|"void", {"why", "faults", "mend", "not_checked"}): row = the film's row of tab Specials (kind "setfilm", format "comic", id "SC..."), its record comic.json kept in Drive
# (setfilm._store / setfilm._back, what "rec"). Every fault reads "at 83 s: ...". A film or a record that cannot be read is "void", never "pass". No judge here is calibrated: nothing here ever says a film is good (SAYS).
from __future__ import annotations
import json, os, re, subprocess, tempfile

import numpy as np

from whatifs.core import S, log, scrub, store

SAYS = "this check stops broken films, it says nothing about whether a film is good"
LENGTH_S = (540.0, 840.0)       # a comic film runs so many seconds
SIZE = "1920x1080"
FPS = 10                        # the frames code reads a second
SIDE = (480, 270)               # at this size, grey
EDGE = 0.04                     # this share of each side is left out: the panel's ink line trembles by design (comicshots.Stage.border), it is no movement of the picture
MOVE_GREY, MOVE_SHARE = 8, 0.002      # a frame moves when more than this share of its pixels differ by more than so many grey levels from the first frame of its stretch (as comicshots.stands)
FROZEN_S = 1.5                  # nothing changes for longer than this: frozen
STILL_RUN_S, STILL_MOST = 0.5, 0.03   # stretches of at least STILL_RUN_S in which nothing changes are still time; more than this share of the film: a fault
CUT_GREY, CUT_SHARE, CUT_GAP_S = 24, 0.15, 0.3      # a picture change: more than this share of the pixels differ by more than so many grey levels from the frame before; changes this close are one
CHANGES_LEAST = 17              # picture changes in any minute at least (comicshots.CHANGES_LEAST asks the same of the rows)
SILENT_DB, SILENT_S = -50, 1.0  # a silence: under this level for this long or longer
TEXT_PX, TEXT_CONTRAST, TEXT_FLOOR = 40, 4.5, 0.8      # words on a picture: at least so many pixels high at 1080, at least this contrast, never below this share of the height (the lowest fifth is the captions')
TEXT_FIND = 0.7                 # the words are found where their drawing (drawn.font, at any size) matches the grey frame at least this well; else code cannot read them
TURNS = (-4, -2, 0, 2, 4)       # the degrees a board or a sign is tried at
NOT_CHECKED = ("is it funny", "is it felt", "voice by ear", "a title already taken")      # what no code and no look here can see
FINAL = "no mend reaches it"


def _at(t, what): return f"at {max(0.0, float(t)):.0f} s: {what}"


# ------------------------------------------------------------------ the frames
def _gray(path, fps=FPS):
    """The film's frames, grey, at SIDE, fps a second, without the edge."""
    w, h = SIDE; p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"fps={fps},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    ex, ey = int(EDGE * w), int(EDGE * h)
    with p.stdout:
        while len(raw := p.stdout.read(w * h)) == w * h: yield np.frombuffer(raw, np.uint8).reshape(h, w)[ey:h - ey, ex:w - ex].astype(np.int16)
    if p.wait() != 0: raise RuntimeError("the film's frames could not be read")

def frames(path, fps=FPS):
    """What the picture does: {"runs": [(from s, s long)] in which nothing changes, "changes": [s] of every picture change, "seconds": the seconds read}."""
    ref, start, prev, runs, cuts, n = None, 0, None, [], [], 0
    for g in _gray(path, fps):
        if ref is None or float((np.abs(g - ref) > MOVE_GREY).mean()) > MOVE_SHARE:
            if ref is not None: runs.append((start / fps, (n - start) / fps))
            ref, start = g, n
        if prev is not None and float((np.abs(g - prev) > CUT_GREY).mean()) > CUT_SHARE and (not cuts or n / fps - cuts[-1] > CUT_GAP_S): cuts.append(n / fps)
        prev = g; n += 1
    if not n: raise RuntimeError("the film has no frame")
    runs.append((start / fps, (n - start) / fps)); return {"runs": [r for r in runs if r[1] > 0], "changes": cuts, "seconds": n / fps}

def picture_faults(fr, seconds):
    """[(s, fault)] of the picture: frozen, still, too few changes in a minute."""
    out = [(a, f"frozen: nothing changes for {d:.1f} s, over {FROZEN_S} s") for a, d in fr["runs"] if d > FROZEN_S + 1e-9]
    still = [(a, d) for a, d in fr["runs"] if d >= STILL_RUN_S - 1e-9]; tot = sum(d for _a, d in still)
    if seconds > 0 and tot / seconds > STILL_MOST: out.append((still[0][0], f"still: {tot:.1f} s of {seconds:.0f} s stand still ({tot / seconds:.1%}), over {STILL_MOST:.0%}".replace("%", " per cent")))
    cuts = fr["changes"]
    if seconds >= 60.0:
        for a in [0.0] + cuts:
            if a + 60.0 > seconds + 1e-9: break
            n = sum(1 for c in cuts if a < c <= a + 60.0)
            if n < CHANGES_LEAST: out.append((a, f"{n} picture changes in the minute from here, under {CHANGES_LEAST}")); break
    elif len(cuts) < int(CHANGES_LEAST * seconds / 60.0): out.append((0.0, f"{len(cuts)} picture changes in {seconds:.0f} s, under {CHANGES_LEAST} a minute"))
    return out


# ------------------------------------------------------------------ the sound
def silences(path):
    """[(from s, s long)] in which nothing is heard for SILENT_S or longer."""
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", f"silencedetect=n={SILENT_DB}dB:d={SILENT_S}", "-vn", "-f", "null", "-"], capture_output=True, text=True, timeout=900)
    if e.returncode != 0: raise RuntimeError("the film's sound could not be read")
    a = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", e.stderr)]; d = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e.stderr)]
    return [(max(0.0, x), y) for x, y in zip(a, d + [None] * (len(a) - len(d)))]


# ------------------------------------------------------------------ the words on the picture
def _shown(r):
    """The text comicshots draws for a row's words (Stage.words, k_word, k_sign), or "" where it draws none code can look for."""
    s = str(r.get("words") or "").strip()
    if not s or r.get("kind") == "count": return ""      # a count draws running numbers, not its words
    if r.get("kind") == "word": return "" if r.get("thing") else s.split()[0].upper()[:24]
    if r.get("kind") == "sign": return s.upper()[:24]
    return s

def _drawn(s, px):
    """The words s at px as comicshots draws them (drawn.font): grey, ink dark on white, cut to the ink."""
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR
    f = DR.font(max(6, int(round(px)))); x0, y0, x1, y1 = f.getbbox(s); im = Image.new("L", (x1 - x0 + 4, y1 - y0 + 4), 255)
    ImageDraw.Draw(im).text((2 - x0, 2 - y0), s, font=f, fill=0); return np.asarray(im)

def _turned(t, ang):
    if not ang: return t
    import cv2
    h, w = t.shape; M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0); c, sn = abs(M[0, 0]), abs(M[0, 1]); W2, H2 = int(h * sn + w * c) + 2, int(h * c + w * sn) + 2
    M[0, 2] += W2 / 2 - w / 2; M[1, 2] += H2 / 2 - h / 2; return cv2.warpAffine(t, M, (W2, H2), borderValue=255)

def _lum(v):
    c = np.asarray(v, np.float64) / 255.0; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 2] + 0.7152 * c[..., 1] + 0.0722 * c[..., 0]      # BGR

def read_words(frame, s, turns=(0,)):
    """Where code reads the words s on one frame (BGR, 1080 high): {"found", "score", "box": (x0, y0, x1, y1), "px": their height, "contrast"}. Found by the edges of their drawing, at every size."""
    import cv2
    H = frame.shape[0]; k = 540.0 / H; small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (round(frame.shape[1] * k), 540), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(small, (3, 3), 0).astype(np.float32); best = (-1.0, None, None, None)
    for px, ang in ((p, a) for p in np.geomspace(20, 260, 52) for a in turns):      # sizes 5 per cent apart; a board or a sign leans a few degrees as comicshots draws it
        t = _turned(_drawn(s, px * k), ang)
        if t.shape[0] >= g.shape[0] or t.shape[1] >= g.shape[1] or t.shape[0] < 4 or t.min() == t.max(): continue
        r = np.abs(cv2.matchTemplate(g, cv2.GaussianBlur(t, (3, 3), 0).astype(np.float32), cv2.TM_CCOEFF_NORMED)); _lo, sc, _l, loc = cv2.minMaxLoc(r)      # dark words on light and light on dark alike
        if sc > best[0]: best = (float(sc), loc, t, px)
    sc, loc, t, _px = best
    if t is None or sc < TEXT_FIND: return {"found": False, "score": round(max(sc, 0.0), 3)}
    x0, y0 = int(loc[0] / k), int(loc[1] / k); x1, y1 = min(frame.shape[1], x0 + int(t.shape[1] / k)), min(H, y0 + int(t.shape[0] / k))
    ink = cv2.resize((t < 128).astype(np.uint8), (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST).astype(bool); rows = np.where(ink.any(axis=1))[0]
    near = cv2.dilate(ink.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool); lum = _lum(frame[y0:y1, x0:x1])
    a, b = float(np.median(lum[ink])), float(np.median(lum[~near])) if (~near).any() else float(np.median(lum[ink]))
    return {"found": True, "score": round(sc, 3), "box": (x0, y0, x1, y1), "px": int(rows[-1] - rows[0] + 1) if len(rows) else 0, "contrast": round((max(a, b) + 0.05) / (min(a, b) + 0.05), 2)}

def _frame_at(path, t):
    import cv2
    with tempfile.TemporaryDirectory(prefix="comic_check_") as d:
        f = os.path.join(d, "f.png"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1", f], check=True, timeout=120)
        im = cv2.imread(f)
    if im is None: raise RuntimeError(f"no frame at {t:.1f} s")
    return im

def word_faults(path, rows, clock):
    """[(s, row, fault)] of every row whose words code cannot read in the middle of its shot."""
    from whatifs import comicshots as CS
    ts = [CS._start(r, clock) for r in rows] + [CS.end(clock)]; out = []
    for i, r in enumerate(rows):
        s = _shown(r)
        if not s: continue
        t = (ts[i] + ts[i + 1]) / 2; got = read_words(_frame_at(path, t), s, TURNS if r.get("kind") in ("word", "sign") else (0,)); H = 1080
        if not got["found"]: out.append((t, i, f"the words '{s}' cannot be read by code")); continue
        if got["px"] < TEXT_PX: out.append((t, i, f"the words '{s}' are {got['px']} pixels high, under {TEXT_PX}"))
        if got["contrast"] < TEXT_CONTRAST: out.append((t, i, f"the words '{s}' stand at a contrast of {got['contrast']:.1f} to 1, under {TEXT_CONTRAST} to 1"))
        if got["box"][3] > TEXT_FLOOR * H: out.append((t, i, f"the words '{s}' stand in the lowest fifth, under a caption"))
    return out


# ------------------------------------------------------------------ the record, the rows, the mends
def record(row, folder):
    """The film's full record, got back from Drive into folder (setfilm._back, what "rec"). Raises when it cannot be read."""
    from whatifs import setfilm as SF
    SF._back({"id": str(row.get("id") or "")}, folder, "rec")
    with open(os.path.join(folder, "comic.json"), encoding="utf-8") as f: rec = json.load(f)
    if not isinstance(rec, dict) or not isinstance(rec.get("rows"), list) or not isinstance(rec.get("clock"), dict): raise ValueError("the record holds no rows and clock")
    return rec

def _row_at(rows, clock, t):
    from whatifs import comicshots as CS
    k = 0
    for i, r in enumerate(rows):
        try:
            if CS._start(r, clock) <= t + 1e-9: k = i
        except Exception: pass
    return k

def mend_of_row(rows, i, what=""):
    """The mend of a fault of row i: its picture when it is a drawn picture, its place when the place comes back alike, else its scene (drawn again, free)."""
    from whatifs import comicshots as CS
    m = re.search(r"place (.+?) comes back", what)
    if m: return {"place": m.group(1)}
    if 0 <= i < len(rows) and isinstance(rows[i], dict) and rows[i].get("kind") == "picture": return {"picture": i}
    return {"scene": next((g[0] for g in CS.scenes(rows) if i in g), max(0, i))}

def line_at(clock, t):
    """The line heard at t, else the last one before it."""
    ws, k = clock.get("words") or [], 0
    for n, ln in enumerate(clock.get("lines") or []):
        if float(ws[int(ln["first"])]["t0"]) <= t + 1e-9: k = n
    return k

def code_faults(path, rec):
    """([(fault, mend or None)], what was measured) of a made film and its record, Rs 0. A film that cannot be read raises: never a pass."""
    from whatifs import comicshots as CS, qc as QC, setjudge as SJ
    rows, clock = rec["rows"], rec["clock"]; out = []; add = lambda t, what, mend: out.append((_at(t, what), mend))
    ok, q = QC.check_video(str(path), float(rec.get("seconds") or CS.end(clock))); sec = float(q["duration"][1])
    if sec <= 0: raise RuntimeError("the film has no length")
    lo, hi = LENGTH_S
    if not lo <= sec <= hi: add(0, f"length: {sec:.0f} s, a comic film runs {lo:.0f} to {hi:.0f} s", None)
    if q["has_video"][1] != SIZE: add(0, f"size: {q['has_video'][1]}, not {SIZE}", None)
    nb = SJ.bars(path)
    if nb >= 2: add(0, f"bars: {nb} s of the film stand between black bars", None)
    if not q["no_long_black"][0]:
        for t in QC.scan_times(str(path))["black"] or [0.0]: add(t, "black: the picture is black", mend_of_row(rows, _row_at(rows, clock, t)))
    if not q["has_audio"][0]: add(0, "silent: there is no sound", None)
    else:
        if not q["loudness"][0]: add(0, f"loudness: {q['loudness'][1]} LUFS", None)
        if not q["true_peak"][0]: add(0, f"loudness: its peak is {q['true_peak'][1]} dB", None)
        for a, d in silences(path): add(a, f"silent: nothing is heard for {d:.1f} s" if d is not None else "silent: nothing is heard from here to the end", {"line": line_at(clock, a)})
    fr = frames(path)
    for t, what in picture_faults(fr, sec): add(t, what, mend_of_row(rows, _row_at(rows, clock, t)))
    lines = clock.get("lines") or []; ws = clock.get("words") or []
    for n in rec.get("missed") or []:
        try: t = float(ws[int(lines[int(n)]["first"])]["t0"])
        except Exception: t = 0.0
        add(t, f"line {n} is not heard: its words are missing in the finished sound", {"line": int(n) if str(n).lstrip("-").isdigit() else n})
    placed = {}
    for x in rec.get("sounds") or []:
        try: s, name = float(x[0]), str(x[1])
        except Exception: continue
        if 0 <= s <= sec: placed.setdefault(name, []).append(s)
    for i, r in enumerate(rows):
        s = str((r or {}).get("sound") or "") if isinstance(r, dict) else ""
        if s and s not in placed:
            try: t = CS._start(r, clock)
            except Exception: t = 0.0
            add(t, f"row {i}: its sound '{s}' is never placed", mend_of_row(rows, i))
    for t, i, what in word_faults(path, rows, clock): add(t, f"row {i}: {what}", mend_of_row(rows, i))
    for f in CS.check(rows, clock):
        m = re.match(r"row (\d+) at ([\d.]+) s: (.*)", f)
        if m: add(float(m.group(2)), f"row {m.group(1)}: {m.group(3)}", mend_of_row(rows, int(m.group(1)), m.group(3)))
        else: add(0, f, None)
    m = {"seconds": sec, "size": q["has_video"][1], "lufs": q["loudness"][1], "bars_s": nb, "changes": len(fr["changes"]), "longest_still_s": max((d for _a, d in fr["runs"]), default=0.0)}
    return out, m


# ------------------------------------------------------------------ the verdict
def _mends(found):
    out = []
    for _f, m in found:
        if m is not None and m not in out: out.append(m)
    return out

def verdict(row, path=None):
    """(status, {"why", "faults", "mend", "not_checked"}) of ONE comic film: "pass", "fail" or "void" (not judged: a film or a record that cannot be read is never a pass). Never raises."""
    from whatifs import release as REL
    fid = str((row or {}).get("id") or ""); nc = list(NOT_CHECKED)
    def void(why, **ev): log(f"comic check: {fid} is not judged - {scrub(str(why))[:160]}", "WARN", fid); return "void", dict(ev, why=scrub(str(why))[:200], faults=[], mend=[], not_checked=nc)
    try: p, digest = REL.master(row, path)
    except Exception as e: return void(f"its film could not be had: {e}")
    with tempfile.TemporaryDirectory(prefix="comic_check_") as wd:
        try: rec = record(row, wd)
        except Exception as e: return void(f"its record could not be read: {type(e).__name__}: {e}", digest=digest)
    try: found, m = code_faults(p, rec)
    except Exception as e: return void(f"the film could not be measured: {type(e).__name__}: {e}", digest=digest)
    ev = {"digest": digest, "measures": m, "faults": [f for f, _m in found], "mend": _mends(found), "not_checked": nc}
    if found: log(f"comic check: {fid} fails: {'; '.join(ev['faults'])[:300]}", "WARN", fid); return "fail", dict(ev, why=("; ".join(ev["faults"]))[:300] + f" ({SAYS})")
    return "pass", dict(ev, why=f"code found no fault ({SAYS})")


# ------------------------------------------------------------------ part 2: sameness
CLOSED = {"engine": ("grows", "visitor", "practice", "rule", "hunt", "trade"), "palette": ("warm", "cool", "candy", "autumn", "night", "sea"),
          "opening": ("thing", "person", "sound", "chase"), "ending": ("return", "riddle", "gift", "twist")}
APART = {"engine": 3, "palette": 4, "opening": 2, "ending": 2}      # a film never takes the engine of one of the last 3, the palette of the last 4, the opening or ending of the last 2
INSIDE = ("the same kind and crop as the row before", "shots, over", "comes back with the same light and crop")      # the faults of comicshots.check that are sameness inside one film

def _short(r):
    """A full record (comic.json) or a short one (a row of tab Stories of kind comicrec, its json) as one dict with its id."""
    if isinstance(r, dict) and isinstance(r.get("json"), str):
        try: j = json.loads(r["json"] or "{}")
        except ValueError: j = {}
        return dict(j if isinstance(j, dict) else {}, id=str(r.get("id") or ""))
    return dict(r) if isinstance(r, dict) else {}

def alike(row, last, path=None):
    """The faults of sameness of one film (a full or a short record) beside the films before it (last: newest first): the same engine, palette, opening or ending too soon, words too near
    (similarity.check), frames too near (lookalike.check, when the film's file is given), and inside the film what comicshots.check holds. Empty = fine."""
    from whatifs import comicshots as CS, lookalike as LA, similarity as SIM
    me, ls, out = _short(row), [_short(x) for x in (last or [])], []
    for k, n in APART.items():
        v = me.get(k)
        if v and any(x.get(k) == v for x in ls[:n]): out.append(f"{k}: '{v}' as one of the last {n} films")
    fid = str(me.get("id") or "")
    if me.get("lines"):
        best, who = SIM.check(" ".join(str((x or {}).get("say") or "") for x in me["lines"] if isinstance(x, dict)), fid)
        if best > S("SCRIPT_SIMILARITY_MAX", float): out.append(f"words: {best:.0%} of them as in film {who}, over {S('SCRIPT_SIMILARITY_MAX', float):.0%}".replace("%", " per cent"))
    if path:
        best, who = LA.check(LA.signature(str(path)), fid, "comic")
        if best > S("LOOK_SIMILAR_MAX", float): out.append(f"frames: {best:.0%} of them near those of film {who}, over {S('LOOK_SIMILAR_MAX', float):.0%}".replace("%", " per cent"))
    if isinstance(me.get("rows"), list) and isinstance(me.get("clock"), dict):
        for f in CS.check(me["rows"], me["clock"]):
            m = re.match(r"row (\d+) at ([\d.]+) s: (.*)", f)
            if m and any(w in m.group(3) for w in INSIDE): out.append(_at(float(m.group(2)), f"row {m.group(1)}: {m.group(3)}"))
    return out
