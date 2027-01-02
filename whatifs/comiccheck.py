"""THE COMIC CHECK: a comic film goes public without a person looking at it, so code finds its faults first (Rs 0) and a model is asked only what is broken and where (Job 73). See docs/CURRENT/SYSTEM.md."""
# verdict(row, path) -> ("pass"|"fail"|"void", {"why", "faults", "mend", "not_checked"}): row = the film's row of tab Specials (kind "setfilm", format "comic", id "SC..."), its record comic.json kept in Drive
# (setfilm._store / setfilm._back, what "rec"). Every fault reads "at 83 s: ...". A film or a record that cannot be read is "void", never "pass". No judge here is calibrated: nothing here ever says a film is good (SAYS).
from __future__ import annotations
import json, math, os, re, subprocess, tempfile

import numpy as np

from whatifs.comicfilm import SECONDS, only_advice
from whatifs.core import S, iso, log, quiet, scrub, store
from whatifs import direction as DIR
from whatifs import voicefit as VFT
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

SAYS = "this check stops broken films, it says nothing about whether a film is good"
LENGTH_S = (SECONDS[0] - 2.0, SECONDS[1] + 2.0)      # a comic film runs so many seconds: the maker's own bounds (comicfilm.SECONDS), and two seconds for the joins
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
HOLE_S, HOLE_STEP_S, HOLE_UNDER_DB = 1.5, 0.1, 20.0  # a hole: each tenth of a second lies more than 20 dB under the film's loudness
SHORT_HOLE_S = 0.8  # on a Short a hole counts from 0.8 s instead of 1.5 s
LONG_HOLE_S = 1.2  # on a long film's finished sound no silence lasts longer than this
SOFT_END_S = 0.43  # the last of the sound fades softly
HOLE_FILL_UNDER_DB, HOLE_JOIN_S = 13.0, 0.15  # fill a hole with its place recording about 13 dB under loudness, 0.15 s joins
HOLE_PHONE_HZ, HOLE_PHONE_LO_DB, HOLE_PHONE_HI_DB, HOLE_PHONE_ADJUST_DB = 250.0, 22.0, 14.0, 6.0  # phone band target: 14 to 22 dB under loudness, adjust by at most 6 dB
ANNOUNCE_SILENCE = re.compile(r"\b(?:silence|quiet|no sound|not a sound|without a sound)\b", re.I)
TEXT_PX, TEXT_CONTRAST, TEXT_FLOOR = 40, 4.5, 0.8      # words on a picture: at least so many pixels high at 1080, at least this contrast, never below this share of the height (the lowest fifth is the captions')
TEXT_FIND = 0.7                 # the words are found where their drawing (drawn.font, at any size) matches the grey frame at least this well; else code cannot read them
TURNS = (-4, -2, 0, 2, 4)       # the degrees a board or a sign is tried at
CARD_TURNS = (-3, -1.5, 0, 1.5, 3)      # the same for a card of the stage's drawer
# a film of our own stage (rec["drawer"] == "stage"): it moves in every frame, its camera turns through a room, so its own limits; its cuts come from the paper; its frames are read at the drawer's rate, edges and all
STAGE_FROZEN_S = 0.8
LONGEST_SHOT_S = 4.5
LIFE_LEAST = 0.002              # a figure that lives changes at least this share of the pixels while the camera is held (the drawer notes it: rec["life"])
INSIDE_LEAST = 0.9              # of the head (and the working hand) of the one the camera is on, inside the picture (rec["inside"])
EMPTY_MEAN, ONE_SHARE, ONE_GREY = 6, 0.97, 2      # black: mean brightness under; empty: more than this share within ONE_GREY levels of one grey
CHROMA, CHROMA_SHARE, CHROMA_MEAN = 35, 0.22, 20      # strong colour: the median frame has this LAB chroma on this share, and this mean chroma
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

LIVE_SIDE, LIVE_CUT, QUIET, QUIET_S = (192, 108), .15, 1.0, 4      # how much a painted film moves from frame to frame (grey levels, its cuts left out): a winning one about 6 in the middle; under 1 for so many seconds it stands nearly still


def liveliness(path, fps=24):
    """{"movement": the middle one of its frames, "movement_low": its lowest tenth, "quiet": [[from s, s long]] that hardly move}: a measure for the next film, never a fault and never a reason to hold one."""
    w, h = LIVE_SIDE; p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"fps={fps},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); last, d = None, []
    with p.stdout:
        while len(raw := p.stdout.read(w * h)) == w * h:
            g = np.frombuffer(raw, np.uint8).astype(np.int16)
            if last is not None: a = np.abs(g - last); d.append((float(a.mean()), float((a > 24).mean()) > LIVE_CUT))
            last = g
    p.wait(); calm = [m for m, cut in d if not cut]
    if not calm: return {}
    per = [float(np.mean([m for m, _c in d[a:a + fps]])) for a in range(0, len(d) - fps // 2, fps)]; quiet, at = [], None
    for s, m in enumerate(per + [QUIET]):
        if m < QUIET: at = s if at is None else at
        elif at is not None: quiet += [[at, s - at]] if s - at >= QUIET_S else []; at = None
    return {"movement": round(float(np.median(calm)), 2), "movement_low": round(float(np.percentile(calm, 10)), 2), "quiet": quiet}


def still_s_of(fr): return sum(d for _a, d in fr["runs"] if d >= STILL_RUN_S - 1e-9)


def picture_faults(fr, seconds, frozen=FROZEN_S):
    """[(s, fault)] of the picture: frozen, still, too few changes in a minute."""
    out = [(a, f"frozen: nothing changes for {d:.1f} s, over {frozen} s") for a, d in fr["runs"] if d > frozen + 1e-9]
    still = [(a, d) for a, d in fr["runs"] if d >= STILL_RUN_S - 1e-9]; tot = still_s_of(fr)
    if seconds > 0 and tot / seconds > STILL_MOST: out.append((still[0][0], f"still: {tot:.1f} s of {seconds:.0f} s stand still ({tot / seconds:.1%}), over {STILL_MOST:.0%}".replace("%", " per cent")))
    cuts = fr["changes"]
    if seconds >= 60.0:
        for a in [0.0] + cuts:
            if a + 60.0 > seconds + 1e-9: break
            n = sum(1 for c in cuts if a < c <= a + 60.0)
            if n < CHANGES_LEAST: out.append((a, f"{n} picture changes in the minute from here, under {CHANGES_LEAST}")); break
    elif len(cuts) < int(CHANGES_LEAST * seconds / 60.0): out.append((0.0, f"{len(cuts)} picture changes in {seconds:.0f} s, under {CHANGES_LEAST} a minute"))
    return out


# ------------------------------------------------------------------ a film of the stage
def _spans(rows, clock):
    """[(first frame, frame after the last)] of every row at the drawer's rate, as the paper says (comicstage draws by the same count)."""
    from whatifs import comicstage as CG, stagerows as SR
    return CG._spans(rows, clock, SR.FPS)[0]      # RULES 38 (a): the drawer's own times, the last reply held on its speaker

def unheld(runs, clock):
    """The still stretches without what the paper holds still on purpose (clock["held"], the face of a big moment)."""
    return [(a, d - sum(max(0.0, min(a + d, y) - max(a, x)) for x, y in clock.get("held") or [])) for a, d in runs]

def stage_frames(path, rows, clock):
    """The picture of a film of the stage, one reading at the drawer's rate, the whole frame: {"runs": still stretches outside the inserts, "changes": the starts of the rows ON THE PAPER, "seconds",
    "undrawn": [row] whose start changes nothing in the picture (seen in colour: two rooms may be of one grey), "empty": [frame] black or of one colour (inserts and the last second apart),
    "colour": (the share of strong colour, the mean LAB chroma) of the median frame, one frame a second}."""
    import cv2
    from whatifs import stagerows as SR
    fps = SR.FPS; sp = _spans(rows, clock); starts = {a: i for i, (a, _b) in enumerate(sp) if i}; total = sp[-1][1] if sp else 0
    insert = set().union(*[range(a, b) for r, (a, b) in zip(rows, sp) if r.get("kind") == "insert"] or [()])
    w, h = SIDE; p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"fps={fps},scale={w}:{h}:flags=area,format=bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    ref, start, prev, runs, undrawn, empty, col, n = None, 0, None, [], [], [], [], 0
    with p.stdout:
        while len(raw := p.stdout.read(w * h * 3)) == w * h * 3:
            bgr = np.frombuffer(raw, np.uint8).reshape(h, w, 3); u = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY); g = u.astype(np.int16)
            moved = ref is None or float((np.abs(g - ref) > MOVE_GREY).mean()) > MOVE_SHARE
            if moved or n in insert:
                if ref is not None: runs.append((start / fps, (n - start) / fps))
                ref, start = (None, n) if n in insert else (g, n)
            if n in starts and prev is not None and (rows[starts[n]].get("camera") or {}).get("join") != "dive" and float((cv2.absdiff(bgr, prev).max(axis=2) > CUT_GREY).mean()) <= CUT_SHARE: undrawn.append(starts[n])      # a dive's cut is one mixed picture on both sides
            if n not in insert and n < total - fps:
                c = np.bincount(u.ravel(), minlength=256)
                if u.mean() < EMPTY_MEAN or np.convolve(c, np.ones(2 * ONE_GREY + 1), "same").max() > ONE_SHARE * u.size: empty.append(n)
            if n % fps == 0:
                lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32); c = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128); col.append((float((c > CHROMA).mean()), float(c.mean())))
            prev = bgr; n += 1
    if p.wait() != 0: raise RuntimeError("the film's frames could not be read")
    if not n: raise RuntimeError("the film has no frame")
    if ref is not None: runs.append((start / fps, (n - start) / fps))
    from whatifs import storylife as LIFE
    return {"runs": [r for r in unheld(runs, {"held": (clock.get("held") or []) + LIFE.wanted_stills(rows, clock)}) if r[1] > 1e-6], "changes": [a / fps for a in sorted(starts) if a < n], "seconds": n / fps, "undrawn": undrawn, "empty": empty,
            "colour": (float(np.median([a for a, _ in col])), float(np.median([b for _, b in col])))}

def _people_rows(rows): return [(i, r) for i, r in enumerate(rows) if r.get("kind") != "insert" and r.get("who")]

def _on(r):
    """The person the camera is on, or None (it is on a thing, or on all)."""
    on = (r.get("camera") or {}).get("on"); return on if any(p.get("person") == on for p in r.get("who") or []) else None

def note_faults(rows, rec):
    """[(row, fault)] of what the drawer noted of the middle of each shot: nobody moves, the one the camera is on is not in the picture."""
    life, inside, out = rec.get("life") or {}, rec.get("inside") or {}, []
    for i, r in _people_rows(rows):
        if r.get("own"): continue      # a moment typed by hand has its own pauses and its own camera
        v = life.get(str(i))
        if v is not None and v < LIFE_LEAST: out.append((i, f"nobody moves in row {i}"))
        on = _on(r); v = (inside.get(str(i)) or {}).get(on) if on else None
        if v is not None and v < INSIDE_LEAST: out.append((i, f"row {i}: {on} is only {v * 100:.0f} per cent inside the picture, under {INSIDE_LEAST * 100:.0f}"))
    return out

def unnoted(rec):
    """What of this film of the stage the drawer gave no note for: said as not checked, never a pass in silence."""
    rows = rec.get("rows") or []; life, inside = rec.get("life") or {}, rec.get("inside") or {}
    some = lambda ids: ", ".join(f"row {i}" for i in ids[:6]) + (f" and {len(ids) - 6} more" if len(ids) > 6 else "")
    a = [i for i, _r in _people_rows(rows) if life.get(str(i)) is None]
    b = [i for i, r in _people_rows(rows) if _on(r) and (inside.get(str(i)) or {}).get(_on(r)) is None]
    return ([f"nobody moves (no note of the drawer): {some(a)}"] if a else []) + ([f"face and hands in the picture (no note of the drawer): {some(b)}"] if b else [])

def _said(ins):
    """The words insert.js writes in one piece for this insert: a number's figure, a clock's words beside its time, the first of a list, else the text."""
    what, t = ins.get("what"), " ".join(str(ins.get("text") or "").split())
    if what == "number": m = re.match(r"\D{0,4}[\d.,:]+\s?%?", t); return m.group(0).strip() if m else t
    if what == "clock": return t if re.search(r"\d{1,2}[:.]\d{2}[:.]\d{2}", t) else " ".join(re.sub(r"\d{1,2}[:.]\d{2}", "", t).split())      # a countdown is read whole, at the running time the drawer noted
    if what == "list": return re.split(r"\s*[;|]\s*", t)[0]
    return t

def insert_faults(path, rows, clock, texts):
    """[(s, row, fault)] of every insert (an old paper) or plate whose words code cannot read in the middle of its shot; texts: the drawer's note {row: {"text", "px"}} of what it wrote and how large."""
    from whatifs import stagerows as SR
    out = []
    for i, (r, (a, b)) in enumerate(zip(rows, _spans(rows, clock))):
        pls = [r.get("insert") or {}] if r.get("kind") == "insert" else SR.plates_of(r)      # a plate's words are read at its shot's middle, inside its window
        if not pls: continue
        for pl in pls:
            note = (texts or {}).get(str(i)) or {}; ins = dict(pl, **({"text": note["text"]} if note.get("text") and len(pls) == 1 else {})); s = _said(ins)
            if not s: continue
            t = (a + b) / 2 / SR.FPS; frame = _frame_at(path, t); px = float(note.get("px") or 0); most = max(260, 1.2 * px); got = {"found": False}      # a number card writes letters up to 465 pixels (insert.js)
            for how in ([{"turns": CARD_TURNS, "least": 0.85 * px, "most": 1.2 * px}] if px else []) + [{"most": most}]:      # first at the size the drawer noted, leaning as its cards lean: small print elsewhere is not the card's word
                for w in dict.fromkeys((s, max(s.split(), key=len))):      # the drawer breaks long words into lines: then its longest word
                    if not got["found"]: got = read_words(frame, w, **how)
            if not got["found"]: out.append((t, i, f"the words '{s}' cannot be read by code")); continue
            px = note.get("px") or got["px"]
            if px < TEXT_PX: out.append((t, i, f"the words '{s}' are {px:.0f} pixels high, under {TEXT_PX}"))
            if got["contrast"] < TEXT_CONTRAST: out.append((t, i, f"the words '{s}' stand at a contrast of {got['contrast']:.1f} to 1, under {TEXT_CONTRAST} to 1"))
            if got["box"][3] > TEXT_FLOOR * 1080: out.append((t, i, f"the words '{s}' stand in the lowest fifth, under a caption"))
    return out

def stage_faults(path, rec):
    """([(s, fault, mend)], [soft notes], the frames read) of a film of the stage."""
    from whatifs import comicshots as CS, comicwrite as CW, stagerows as SR, stagewrite as ST
    rows, clock = rec["rows"], rec["clock"]; fr = stage_frames(path, rows, clock); sp = _spans(rows, clock); out = []
    at = lambda i: sp[i][0] / SR.FPS
    add = lambda t, what, i: out.append((t, what, _mend(dict(rec, drawer="stage"), rows, i)))
    hand = lambda i: rows[i].get("own"); pause = {a for a, d in fr["runs"] if d <= FROZEN_S and hand(_row_at(rows, clock, a))}      # a moment typed by hand is one picture over its lines: its pauses are longer, no cut stands at a line, a line lasts as long as it lasts
    for t, what in picture_faults(fr, fr["seconds"], STAGE_FROZEN_S):
        if not (what.startswith("frozen") and t in pause): add(t, what, _row_at(rows, clock, t))
    for i in fr["undrawn"]:
        if hand(i) and hand(i) == hand(i - 1): continue
        add(at(i), f"row {i} was not drawn: the picture does not change where it starts", i)
    for i, (a, b) in enumerate(sp):
        if (b - a) / SR.FPS > LONGEST_SHOT_S + 0.05 and not hand(i): add(at(i), f"row {i}: the shot runs {(b - a) / SR.FPS:.1f} s, over {LONGEST_SHOT_S}", i)
    seen = set()
    for n in fr["empty"]:
        i = next((k for k, (a, b) in enumerate(sp) if a <= n < b), len(rows) - 1); g = mend_of_row(rows, i)["scene"]
        if g not in seen: seen.add(g); add(n / SR.FPS, f"black or empty: the scene of row {g} is not drawn", i)
    for i, what in note_faults(rows, rec): add(at(i), what, i)
    for t, i, what in insert_faults(path, rows, clock, rec.get("texts")): add(t, f"row {i}: {what}", i)
    lines = rec.get("lines") or []; people = CW.cast(lines, {"people": [{"name": p.get("person")} for r in rows for p in r.get("who") or []]})
    rooms = [{"place": p, "set": s} for p, s in dict((r.get("place"), r.get("set") or r.get("place")) for r in rows).items()]
    for f in ST.hard_faults(rows, lines, people, rooms):
        m = re.match(r"row (\d+): ", f); i = int(m.group(1)); add(CS._start(rows[i], clock) if i < len(rows) and isinstance(rows[i], dict) and str(rows[i].get("line", "")).isdigit() and int(rows[i]["line"]) < len(clock["lines"]) else 0.0, f, i)
    soft = ST.count_faults(rows, lines, clock) if not [r for r in rows if ST.row_faults(r, lines, people, rooms)] else []
    share, mean = fr["colour"]
    if share < CHROMA_SHARE or mean < CHROMA_MEAN: soft.append(f"weak colour: {share * 100:.0f} per cent of the median frame is strong (at least {CHROMA_SHARE * 100:.0f}), mean chroma {mean:.0f} (at least {CHROMA_MEAN})")
    return out, soft, fr


# ------------------------------------------------------------------ the sound
def silences(path):
    """[(from s, s long)] in which nothing is heard for SILENT_S or longer."""
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", f"silencedetect=n={SILENT_DB}dB:d={SILENT_S}", "-vn", "-f", "null", "-"], capture_output=True, text=True, timeout=900)
    if e.returncode != 0: raise RuntimeError("the film's sound could not be read")
    a = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", e.stderr)]; d = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e.stderr)]
    return [(max(0.0, x), y) for x, y in zip(a, d + [None] * (len(a) - len(d)))]


def holes(samples, rate, loud, least_s=HOLE_S):
    """Pure: [(from s, s long)] where each tenth of a second lies more than HOLE_UNDER_DB under loud for least_s or longer."""
    import numpy as np
    if samples is None or not rate or float(rate) <= 0 or loud is None: return []
    try: loud_db = float(loud); min_s = float(HOLE_S if least_s is None else least_s)
    except (TypeError, ValueError): return []
    if not math.isfinite(loud_db) or not math.isfinite(min_s) or min_s <= 0: return []
    a = np.asarray(samples, dtype=np.float64)
    if a.ndim > 1: a = a.mean(axis=1)
    n = len(a); step = max(1, int(round(HOLE_STEP_S * float(rate))))
    if n < step: return []
    thr = loud_db - HOLE_UNDER_DB; out = []; start = None
    for i in range(0, n - step + 1, step):
        rms = float(np.sqrt(np.mean(a[i:i + step] ** 2)))
        quiet = (20.0 * math.log10(rms + 1e-12)) < thr
        if quiet and start is None: start = i
        elif not quiet and start is not None:
            dur = (i - start) / float(rate)
            if dur >= min_s - 1e-9: out.append((round(start / float(rate), 3), round(dur, 3)))
            start = None
    if start is not None:
        end = (n // step) * step
        dur = (end - start) / float(rate)
        if dur >= min_s - 1e-9: out.append((round(start / float(rate), 3), round(dur, 3)))
    return out


def _highpass_250(x, sr, hz=HOLE_PHONE_HZ):
    """2nd-order Butterworth high-pass in frequency domain (numpy only, mono float64)."""
    import numpy as np
    n = len(x)
    if n < 2: return x
    f = np.fft.rfftfreq(n, 1.0 / float(sr))
    gain = 1.0 / np.sqrt(1.0 + (float(hz) / np.maximum(f, 1e-6)) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * gain, n)


def _announced_silence(a_s, units, script, clock):
    """True when the spoken line ending just before a_s announces silence/quiet/no sound/not a sound/without a sound."""
    prev = None
    for u in units or ():
        if not isinstance(u, dict): continue
        try: en = float(u.get("end"))
        except (TypeError, ValueError):
            ws = u.get("words") or []
            if not ws: continue
            try: en = float(ws[-1].get("e", ws[-1].get("t1")))
            except (TypeError, ValueError): continue
        if en <= a_s + 0.25 and (prev is None or en > prev[0]):
            txt = str(u.get("text") or " ".join(str(w.get("w") or "") for w in u.get("words") or []))
            prev = (en, txt)
    if prev is None and isinstance(script, dict) and isinstance(clock, dict):
        lines = script.get("lines") or []; cl = clock.get("lines") or []; cw = clock.get("words") or []
        for i, l in enumerate(lines[:len(cl)]):
            try: en = float(cw[int(cl[i]["last"])]["t1"])
            except (KeyError, IndexError, TypeError, ValueError): continue
            if en <= a_s + 0.25 and (prev is None or en > prev[0]):
                txt = str((l or {}).get("say") or "") if isinstance(l, dict) else str(l or "")
                prev = (en, txt)
    return bool(prev and a_s - prev[0] <= ANNOUNCE_S and ANNOUNCE_SILENCE.search(prev[1]))      # the line just before it, not one said long ago


ANNOUNCE_S = 1.5      # so soon after "keep quiet" a silence is the story's own


def _read_audio_mono(path):
    """(mono float64 samples, sample rate) from a wav/flac/ogg or video file; raises if unreadable."""
    import soundfile as sf
    try:
        x, r = sf.read(str(path), dtype="float64", always_2d=True)
        return x.mean(axis=1), int(r)
    except Exception:
        wav = str(path) + ".holes.wav"
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", wav], check=True, timeout=300)
            x, r = sf.read(wav, dtype="float64", always_2d=True)
            return x.mean(axis=1), int(r)
        finally:
            if os.path.exists(wav): os.remove(wav)


def _hole_row_at(t, rows, spans, fps):
    if not rows: return None
    if spans:
        last = None
        for r, (a, b) in zip(rows, spans):
            sa, sb = float(a) / float(fps), float(b) / float(fps)
            if sa <= t < sb: return r
            if sa <= t: last = r
        return last or rows[-1]
    return rows[0]


def _hole_words_mask(n, sr, units):
    """1 outside spoken words, 0 inside spoken words (never make a spoken word louder than now)."""
    import numpy as np
    m = np.ones(n, dtype=np.float64)
    for u in units or ():
        for w in (u.get("words") or []) if isinstance(u, dict) else []:
            try: a, b = float(w.get("s", w.get("t0"))), float(w.get("e", w.get("t1")))
            except (TypeError, ValueError): continue
            if b <= a: continue
            i, j = max(0, int(round(a * sr))), min(n, int(round(b * sr)))
            if j > i: m[i:j] = 0.0
    return m


def soft_end(path, units=(), total=None):
    """The last SOFT_END_S of the sound (up to second `total`, where the file is cut) fade softly to nothing, so a ringing tail is not chopped; a spoken word is never faded. In place."""
    import numpy as np, soundfile as sf
    info = sf.info(str(path)); x, sr = sf.read(str(path), dtype="float64", always_2d=True)
    n = len(x) if total is None else min(len(x), int(round(total * sr)))
    said = [float(w.get("e", w.get("t1", 0.0))) for u in units or () if isinstance(u, dict) for w in u.get("words") or [] if isinstance(w, dict)]
    i = max(0, n - int(round(SOFT_END_S * sr)), min(n, int(round(max(said, default=0.0) * sr))))
    if n - i < 2: return False
    x[i:n] *= np.cos(np.linspace(0.0, 0.5 * np.pi, n - i))[:, None]; x[n:] = 0.0
    sf.write(str(path), x, sr, subtype=info.subtype); return True


def fill_holes(path, script, clock, rows=None, spans=None, units=None, quiet=(), seed="hole", loud=None, fps=25, least_s=HOLE_S, keep=()):
    """Fill every unordered hole in `path` with the recording of the place on screen (or last place's) at about HOLE_FILL_UNDER_DB under loudness,
    with HOLE_JOIN_S joins, phone-band levelled to 14-22 dB under loudness (at most 6 dB move), never louder under spoken words,
    skipping ordered/pre-blow/announced silences, and leaving every sample outside the holes untouched. Returns filled [(from s, s long)]."""
    import numpy as np, soundfile as sf
    from whatifs import comicshots as CS, stagesound as SO, storysound as SS
    info = sf.info(str(path)); x, sr = sf.read(str(path), dtype="float64", always_2d=True); n = len(x)
    mono = x.mean(axis=1)
    if loud is None:
        pk = float(np.max(np.abs(mono))) if n else 0.0
        act = mono[np.abs(mono) > 0.02 * pk] if pk > 1e-9 else mono[:0]
        if not len(act): return []
        loud = 20.0 * math.log10(float(np.sqrt(np.mean(act ** 2))) + 1e-12)
    found = holes(mono, sr, loud, least_s=least_s)
    if not found: return []
    rows = rows if rows is not None else ((script or {}).get("rows") or [])
    if spans is None and rows and clock:
        try: spans = CS.spans(rows, clock, fps)
        except Exception: spans = []
    skip = [(float(w[0]), float(w[1])) for w in (quiet or ()) if len(w) >= 2]
    word_mask = _hole_words_mask(n, sr, units)
    for k0, k1 in keep or ():      # a silence that stays, also inside a longer hole: nothing is laid there
        i, j = max(0, int((k0 - 0.06) * sr)), min(n, int((k1 + 0.02) * sr))
        if j > i: word_mask[i:j] *= np.interp(np.arange(i, j) / sr, [k0 - 0.06, k0, k1, k1 + 0.02], [1.0, 0.0, 0.0, 1.0])
    target = 10.0 ** ((float(loud) - HOLE_FILL_UNDER_DB) / 20.0)
    last_place = None; filled = []; changed = False
    for a_s, d_s in found:
        if any(p0 - QUIET_SLACK_S <= a_s and a_s + d_s <= p1 + QUIET_SLACK_S for p0, p1 in skip): continue
        if _announced_silence(a_s, units, script, clock): continue
        i = max(0, int(round(a_s * sr))); j = min(n, int(round((a_s + d_s) * sr))); m = j - i
        if m < 2: continue
        t_mid = a_s + d_s * 0.5
        place, wall = "", False
        if rows and spans:
            for r, (sa_f, sb_f) in zip(rows, spans):
                if float(sa_f) / float(fps) > t_mid + 1e-6: break
                if not isinstance(r, dict): continue
                p_, _less, w_ = SO._recorded(SO._room(dict(r, kind="scene")) or "outside", r.get("set"))
                if p_: last_place = (p_, w_)
                if float(sa_f) / float(fps) <= t_mid < float(sb_f) / float(fps):
                    place, wall = p_, w_
        else:
            row = _hole_row_at(t_mid, rows, spans, fps)
            if isinstance(row, dict):
                place, _less, wall = SO._recorded(SO._room(dict(row, kind="scene")) or "outside", row.get("set"))
        if place: last_place = (place, wall)
        elif last_place: place, wall = last_place
        if not place: continue
        z = SS.room(place, int(m * SS._SR / sr) + 2, SS._rng(seed, f"hole_{int(round(a_s * 10))}"))
        if z is None: continue
        z = np.asarray(z, dtype=np.float64)
        if wall: z = SO._through_a_wall(z, SS._SR)
        z = np.interp(np.arange(m) * SS._SR / sr, np.arange(len(z)), z)
        # Hold the place recording even so internal dips do not leave a hole.
        win = max(1, int(0.125 * sr))
        env = np.sqrt(np.convolve(z ** 2, np.ones(win) / win, "same") + 1e-12)
        z = z / np.maximum(env, np.median(env) * 0.3) * target
        join = min(m // 2, max(1, int(round(HOLE_JOIN_S * sr))))
        fade = np.ones(m, dtype=np.float64)
        if join > 0:
            fade[:join] = np.linspace(0.0, 1.0, join)
            fade[-join:] = np.linspace(1.0, 0.0, join)
        z = z * fade * word_mask[i:j]
        if not np.any(z): continue
        # Check filled stretch on phone band (mono, high-pass 250 Hz): target 14..22 dB under loudness, at most 6 dB change.
        sel = (fade >= 0.99) & (word_mask[i:j] > 0.0)
        if not np.any(sel): sel = word_mask[i:j] > 0.0
        if np.any(sel):
            zp = _highpass_250(z, sr, HOLE_PHONE_HZ)
            p_db = 20.0 * math.log10(float(np.sqrt(np.mean(zp[sel] ** 2))) + 1e-12)
            lo_db = float(loud) - HOLE_PHONE_LO_DB
            hi_db = float(loud) - HOLE_PHONE_HI_DB
            if p_db < lo_db:
                adj = min(HOLE_PHONE_ADJUST_DB, lo_db - p_db)
                z = z * (10.0 ** (adj / 20.0))
            elif p_db > hi_db:
                adj = max(-HOLE_PHONE_ADJUST_DB, hi_db - p_db)
                z = z * (10.0 ** (adj / 20.0))
        x[i:j] += z[:, None]
        filled.append((a_s, d_s)); changed = True
        try:
            if _letters_stand(script, clock, rows, spans, fps, a_s, a_s + d_s):
                log(f"{seed}: the place was laid into a gap of the voice at {a_s:.1f} s where letters stand", "INFO")
        except Exception: pass      # a line in the log only: never a stop
    if changed:
        pk = float(np.max(np.abs(x)))
        if pk > 0.99: x = x * (0.99 / pk)
        out = x[:, 0] if info.channels == 1 else x
        sf.write(str(path), out, sr, subtype=info.subtype)
    return filled


def _letters_stand(script, clock, rows, spans, fps, a, b):
    """Do letters stand on the picture between seconds a and b, as far as the paper says: a drawn row's words, a painted shot's own letters, the writing over a film's tail."""
    for r, (x, y) in zip(rows or [], spans or []):
        if isinstance(r, dict) and x / fps < b and y / fps > a and _shown(r): return True
    from whatifs import paintfilm as PF
    painted = (script or {}).get("painted")
    if not isinstance(painted, dict) and not PF.tail_to(script): return False
    said = [float(w["t1"]) for w in (clock or {}).get("words") or [] if isinstance(w.get("t1"), (int, float))]
    if PF.tail_to(script) and said and b > max(said) and any(PF._end_lines(script)): return True
    plans = (painted or {}).get("plans") or []
    for k, (x, y) in enumerate(PF.shot_times(script, {"clock": clock})[:len(plans)]):
        if x >= b or y <= a: continue
        for p in plans[k] if isinstance(plans[k], list) else [plans[k]]:
            if any(x + float(q.get("t0", 0)) < b and min(y, x + float(q.get("t1", 1e9))) > a for q in (p or {}).get("letters") or []): return True
    return False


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

TEXT_LEAST = 1.1               # a find under this contrast is no words: our narrow letters, very small, match any stripes

def read_words(frame, s, turns=(0,), most=260, least=20):
    """Where code reads the words s on one frame (BGR, 1080 high): {"found", "score", "box": (x0, y0, x1, y1), "px": their height, "contrast"}. Found by the edges of their drawing, at every size."""
    import cv2
    H = frame.shape[0]; k = 540.0 / H; small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (round(frame.shape[1] * k), 540), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(small, (3, 3), 0).astype(np.float32); best = (-1.0, None, None, None)
    for px, ang in ((p, a) for p in np.geomspace(least, most, max(8, 52 + round(20 * np.log(most / 260 * 20 / least)))) for a in turns):      # sizes 5 per cent apart; a board or a sign leans a few degrees as comicshots draws it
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
    contrast = (max(a, b) + 0.05) / (min(a, b) + 0.05)
    if contrast < TEXT_LEAST: return {"found": False, "score": round(sc, 3)}
    return {"found": True, "score": round(sc, 3), "box": (x0, y0, x1, y1), "px": int(rows[-1] - rows[0] + 1) if len(rows) else 0, "contrast": round(contrast, 2)}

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

def _mend(rec, rows, i):
    """mend_of_row, and for a film of our stage the shot itself: drawn again from the same paper it comes out the same, so its maker draws that shot from a plainer one."""
    m = mend_of_row(rows, i); return dict(m, row=i) if rec.get("drawer") == "stage" and "scene" in m and 0 <= i < len(rows) else m

def _sec(rec, m, t):
    """A film of our own 3D kit is mended by the second (kit3d.mend): a mend that names no line says which second it is."""
    return dict(m, second=round(float(t), 1)) if m and "line" not in m and rec.get("drawer") == "kit3d" else m

def lack_faults(rec):
    """[(fault, None)] of a film of the stage: a scene whose room or spot the drawer lacked is drawn as something else. No mend: drawn again it comes out the same."""
    from whatifs import comicshots as CS
    out = []
    for k, what in sorted((rec.get("lacks") or {}).items(), key=lambda x: int(x[0])):
        try: t = CS._start(rec["rows"][int(k)], rec["clock"])
        except Exception: t = 0.0
        out.append((_at(t, f"the stage lacks {', '.join(what)}: the scene of row {k} is drawn as something else"), None))
    return out

def line_at(clock, t):
    """The line heard at t, else the last one before it."""
    ws, k = clock.get("words") or [], 0
    for n, ln in enumerate(clock.get("lines") or []):
        if float(ws[int(ln["first"])]["t0"]) <= t + 1e-9: k = n
    return k

def _pace(rows, clock):
    """Counted, never a fault (code lays both): the part of the shots with the slow push in and the shots a minute; one line says it when the push is outside half to two thirds."""
    from whatifs import comicshots as CS, comicstage as CG, stagerows as SR
    part, mins = CG.pushed_share(rows, clock), CS.end(clock) / 60
    if not SR.PUSH_LEAST <= part <= SR.PUSH_MOST: log(f"comic check: the camera pushes in on {part:.0%} of {len(rows)} shots, the rule is half to two thirds", "WARN")
    return {"pushes": round(part, 2), "shots_a_minute": round(len(rows) / mins, 1) if mins else 0.0}


QUIET_SLACK_S = 0.75      # the voice's own lead and tail round a silence the paper orders

def ordered(rec, a, d):
    """Is the silence of d seconds from a one the paper ordered (rec["quiet"], comicfilm.quiet_windows)?"""
    return any(x - QUIET_SLACK_S <= a and a + d <= y + QUIET_SLACK_S for x, y in rec.get("quiet") or [])

def length_of(rec):
    """LENGTH_S, from the shortest a paid voice may make it (comicfilm.length_of: a paper of the desk has its own)."""
    from whatifs import comicfilm as CF
    low = CF.length_of(rec)[0] - 2.0; return (low if rec.get("desk") else min(LENGTH_S[0], low), LENGTH_S[1])


def code_faults(path, rec):
    """([(fault, mend or None)], what was measured) of a made film and its record, Rs 0. A film that cannot be read raises: never a pass."""
    from whatifs import comicshots as CS, qc as QC, setjudge as SJ
    rows, clock = rec["rows"], rec["clock"]; out = []; add = lambda t, what, mend: out.append((_at(t, what), _sec(rec, mend, t))); stage = rec.get("drawer") == "stage"
    painted = rec.get("drawer") in ("painted", "kit3d") or isinstance(rec.get("painted"), dict)      # a painted film, or one of our own 3D kit: looked at as at any film, never by the stage's notes, lacks or row laws
    ok, q = QC.check_video(str(path), float(rec.get("seconds") or CS.end(clock))); sec = float(q["duration"][1])
    if sec <= 0: raise RuntimeError("the film has no length")
    lo, hi = length_of(rec)
    from whatifs import comicfilm as CF
    floor = lo if not rec.get("desk") and lo == CF.VOICE_LEAST_S - 2.0 else CF.least_of(lo)      # a paid voice counts from VOICE_LEAST_S, no share under it (length_of's 2 s are the film's frames against its voice)
    told = sec - float(rec.get("tail") or 0)      # what lives on after the last word is counted apart (paintfilm.END_TAIL_S)
    if not floor <= told <= max(hi * (1 + CF.LENGTH_OFF), CF.LONG_MOST_S + 2.0):      # what the voice's own gate let go on is not held once its pictures are paid
        add(0, f"length: {sec:.0f} s, a comic film runs {lo:.0f} to {hi:.0f} s", None)
    if q["has_video"][1] != SIZE: add(0, f"size: {q['has_video'][1]}, not {SIZE}", None)
    nb = SJ.bars(path)
    if nb >= 2: add(0, f"bars: {nb} s of the film stand between black bars", None)
    if not q["no_long_black"][0]:
        for t in QC.scan_times(str(path))["black"] or [0.0]: add(t, "black: the picture is black", _mend(rec, rows, _row_at(rows, clock, t)))
    if not q["has_audio"][0]: add(0, "silent: there is no sound", None)
    else:
        if not q["loudness"][0]: add(0, f"loudness: {q['loudness'][1]} LUFS", None)
        if not q["true_peak"][0]: add(0, f"loudness: its peak is {q['true_peak'][1]} dB", None)
        for a, d in silences(path):
            if d is not None and ordered(rec, a, d): continue
            if rec.get("tail") and a >= sec - 2.0: continue      # the music has gone, softly, at the very end
            add(a, f"silent: nothing is heard for {d:.1f} s" if d is not None else "silent: nothing is heard from here to the end", {"line": line_at(clock, a), "raise": True})      # a hole is filled: the bed is never laid lower for it
    hole_soft = []
    if q["has_audio"][0]:
        try:
            samples, sr = _read_audio_mono(path)
            for a, d in holes(samples, sr, q["loudness"][1]):
                if ordered(rec, a, d): continue
                if rec.get("tail") and a >= sec - 2.0: continue
                hole_soft.append(_at(a, f"quiet hole: sound falls low for {d:.1f} s"))
        except Exception:
            pass
    soft = []
    if stage:
        found, soft, fr = stage_faults(path, rec)
        for t, what, mend in found: add(t, what, mend)
    else:
        fr = frames(path)
        if painted: fr = dict(fr, runs=[r if r[1] > FROZEN_S else u for r, u in zip(fr["runs"], unheld(fr["runs"], clock)) if r[1] > FROZEN_S or u[1] > 1e-6])      # JOB K17 C: a held breath is no frozen picture; K46b: none lasts over FROZEN_S
        for t, what in picture_faults(fr, sec):
            if painted and " picture changes in " in what: soft.append(_at(t, what)); continue      # 1 Jan 2027: its scenes run about 4.7 s on purpose (flowplan), 13 a minute: a measure, no fault, and no scene is painted anew for it
            add(t, what, mend_of_row(rows, _row_at(rows, clock, t)))
    if hole_soft: soft = list(soft) + hole_soft
    live = {}
    if painted:
        try: live = liveliness(path)
        except Exception as e: log(f"how much the film moves was not measured ({type(e).__name__})", "WARN")
        soft += [_at(a, f"hardly anything moves for {n} s") for a, n in live.get("quiet") or []]
    out += lack_faults(rec)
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
        if s and s not in placed and not painted:
            try: t = CS._start(r, clock)
            except Exception: t = 0.0
            add(t, f"row {i}: its sound '{s}' is never placed", mend_of_row(rows, i))
    for t, i, what in [] if stage or painted else word_faults(path, rows, clock): add(t, f"row {i}: {what}", mend_of_row(rows, i))
    for f in [] if stage or painted else CS.check(rows, clock):
        m = re.match(r"row (\d+) at ([\d.]+) s: (.*)", f)
        if m: add(float(m.group(2)), f"row {m.group(1)}: {m.group(3)}", mend_of_row(rows, int(m.group(1)), m.group(3)))
        else: add(0, f, None)
    m = {"seconds": sec, "size": q["has_video"][1], "lufs": q["loudness"][1], "bars_s": nb, "changes": len(fr["changes"]), "longest_still_s": max((d for _a, d in fr["runs"]), default=0.0), "still_share": round(still_s_of(fr) / sec, 4), **({"soft": soft, **_pace(rows, clock)} if stage else {"soft": soft} if soft else {}), **{k: v for k, v in live.items() if k != "quiet"}}
    return out, m


# ------------------------------------------------------------------ part 3: two looks, only after code finds no fault
def _is_painted(rec): return rec.get("drawer") == "painted" or isinstance(rec.get("painted"), dict)
def _named(text, painted): return text.replace("drawn comic film", "painted film") if painted else text
def _eye(prompt): return _named(LOOK_SYSTEM, "painted film" in str(prompt).split("\n", 1)[0])      # the looker is told what the question's head says
STILLS, GRID = 24, (6, 4)       # one page of so many stills, so many across and down, each at SIDE
LOOK_SYSTEM = "You look for what is broken in a drawn comic film. Reply with the JSON only."
STILLS_Q = ("These are 24 numbered stills of ONE drawn comic film, in its order. Name ONLY what is broken in a still: an arm or a leg that is broken or bent the wrong way, a face left empty, "
            "a word on the picture that cannot be read. Name nothing else. Beside that, in a second list \"misfit\", name at most five moments where a face, a gesture, a movement or the light contradicts what is said or done at that moment; say what it should be in a few words. In \"in\" say where the fault lies: \"painting\" when somebody or something looks wrong from the first picture of its scene on, \"picture\" when it is the movement, the face or the light. "
            "Answer ONLY with this JSON: {\"broken\": [{\"still\": <its number>, \"what\": \"<a few words>\", \"in\": \"<painting or picture>\"}], \"misfit\": [{\"still\": <its number>, \"is\": \"<what contradicts>\", \"should\": \"<what it should be>\", \"in\": \"<painting or picture>\"}]}; empty lists when none.")
WATCH_Q = ("This is ONE drawn comic film with its sound, from its first second to its last. Say ONLY what is broken in it, and at which second: a drawing that breaks, a word on the picture that cannot be read, "
           "a voice or a sound that breaks off or jumps. Name nothing else. Beside that, in a second list \"misfit\", name at most five moments where a face, a gesture, a movement, the light or a sound contradicts what is said or done at that moment: a sound of the wrong kind, a sound too early or too late; say what it should be in a few words. In \"in\" say where the fault lies: \"painting\" when somebody or something looks wrong from the first picture of its scene on, \"picture\" when it is the movement, the face or the light, \"sound\" when it is heard. "
           "Answer ONLY with this JSON: {\"broken\": [{\"second\": <the second>, \"what\": \"<a few words>\", \"in\": \"<painting, picture or sound>\"}], \"misfit\": [{\"second\": <the second>, \"is\": \"<what contradicts>\", \"should\": \"<what it should be>\", \"in\": \"<painting, picture or sound>\"}]}; empty lists when none.")
GRAVE_WRONG = ("extra head or arm", "wrong person", "adult as child", "suddenly bare", "torn face", "wrong letters", "deed not as told")      # orders 766 and 768: one laughs at it, is disgusted or does not know who is who; never posted
PICTURE_WRONG = GRAVE_WRONG + ("slides like a cutout", "hangs in the air", "still picture", "looks cheap", "wrong face or gesture", "cannot tell what happens", "looks made for children")
SOUND_WRONG = ("silent blow", "too quiet", "too loud", "wrong mood", "words not understood", "sound at the wrong moment", "sounds made for children", "voice breaks off", "voice without the feeling", "wrong word", "voice of the wrong person")      # JOB 119 (6): the last one, a man for a girl, a child too old, is spoken again once (eyemend.voice_again)
VOICE_NOTED = ("voice without the feeling", "wrong word")      # mend 5, VOICE-V4: after the pictures nothing is spoken again, so these are noted for this film and the next: no picture, no softer music
PAINTING_WRONG = ("extra head or arm", "wrong person", "adult as child", "torn face", "wrong letters", "looks cheap", "looks made for children")      # what a new movement of the same painting does not take out (mend 7)
PETTY_WRONG = ("looks cheap",)      # K83: nothing is painted or told anew for it
MOMENTS_MOST, SOUNDS_LEAST = 4, 2      # so many moments of one answer; so many places the sound has in it, whatever the pictures fill
STRANGER_Q = ("You are a stranger who found this video by chance; you watch it once, with its sound. Retell its story in one plain sentence. Then name at most four moments that would make you leave, and at most two more for the sound or the voice alone: "
              "the second, what looks or sounds wrong, and what you should see or hear instead in a few words. For the picture say one of (the first seven before all others): " + ", ".join(PICTURE_WRONG) + ". For the sound say one of: "
              + ", ".join(SOUND_WRONG) + ". Then the second at which you would leave for good, null when you would watch to the end. Do not praise and do not rate it. Answer ONLY with this JSON: "
              "{\"about\": \"<one sentence>\", \"moments\": [{\"second\": <the second>, \"wrong\": \"<one of the words>\", \"instead\": \"<a few words>\"}], \"gone\": <the second or null>}")
WATCH_ROLE, WATCH_TOK = "gem_pro", 2000      # the whole film is watched by the strongest model that takes a film with its sound (models.ask_video), its answer room
WATCH_Q += VFT.ASK      # the third list of the same answer: voices that do not fit their people (voicefit)
STANDIN = {"broken": [], "misfit": [], "voices": [], "why": "offline stand-in"}      # the answer of the default roads offline (WI_FAKE): nothing is asked of anybody

def page(path, seconds, out):
    """One page of STILLS stills spread over the film (the middle of each STILLS-th part), each numbered from 1: a JPEG at out. The last picture is held for one part more: without it 5 of 14 lengths gave 23 stills, and such a film was never judged."""
    import cv2
    w, h = SIDE; cols, rows = GRID
    with tempfile.TemporaryDirectory(prefix="comic_page_") as d:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{seconds / STILLS / 2:.3f}", "-i", str(path), "-vf", f"tpad=stop_mode=clone:stop_duration={seconds / STILLS:.3f},fps={STILLS}/{seconds:.3f},scale={w}:{h}", "-frames:v", str(STILLS), os.path.join(d, "s%02d.png")], check=True, timeout=600)
        got = [cv2.imread(os.path.join(d, n)) for n in sorted(os.listdir(d))]
    if len(got) < STILLS or any(g is None for g in got): raise RuntimeError(f"{len(got)} stills of {STILLS} could be read")
    sheet = np.zeros((rows * h, cols * w, 3), np.uint8)
    for k, g in enumerate(got[:STILLS]):
        y, x = (k // cols) * h, (k % cols) * w; sheet[y:y + h, x:x + w] = g
        cv2.rectangle(sheet, (x, y), (x + 70, y + 46), (0, 0, 0), -1); cv2.putText(sheet, str(k + 1), (x + 6, y + 36), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(str(out), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85]); return str(out)

def still_s(k, seconds): return (k - 0.5) * seconds / STILLS      # the second of still k (from 1)

def _see(page_path, prompt, episode=None):
    """The default road of the page: models.ask_vision (its Flash, Pro, Flash)."""
    import base64
    from whatifs import models as M
    with open(page_path, "rb") as f: img = base64.b64encode(f.read()).decode()
    from whatifs import filmjudge as FJ
    kw = {} if ROOM is None else {"room": lambda role: ROOM(road_inr(role))}      # a backup road is bought only where the film's money holds it
    from whatifs import tellkind as TK
    a = M.ask_vision(TK.eyes(_eye(prompt), prompt), prompt, [("image/jpeg", img)], episode, think=FJ.THINK_TOK, **kw)
    return dict(STANDIN) if M.FAKE else a

OTHER_ROLE = "look_claude"      # the look bar's judge: a model of another maker than the looks', which sees pictures (no film with its sound)

def _see_other(page_path, prompt, episode=None):
    """K53b: the page of stills asked of the second judge's model of another maker (models.chain_for), in place of the usual road, at that judge's own price (cell LOOK_EST_INR) and inside the film's money.
    No such model, no room or a call that booked nothing = the usual road; one that was paid and brought nothing is not bought again of the other."""
    from whatifs import core, models as M, tellkind as TK
    had = core.month_spend()
    try:
        if any(maker != "g" for maker, _model in M.chain_for(OTHER_ROLE, episode)) and (SURE_ROOM is None or SURE_ROOM(S("LOOK_EST_INR", float))):
            a = M.ask_watch(OTHER_ROLE, TK.eyes(_eye(prompt), prompt), prompt, [{"label": "A", "clip": "", "frames": [str(page_path)]}], max_tokens=900, think=4000, waits=(), episode=episode, caption="THE PAGE:")
            return dict(STANDIN) if M.FAKE else a
    except Exception as e:
        log(f"comic check: {episode}: the other maker's look was not made ({scrub(str(e))[:100]})", "WARN", episode)
        if core.month_spend() != had: return None
    return _see(page_path, prompt, episode)

def _watch(small, prompt, seconds, episode=None, room=None):
    """The default road of the whole film: models.ask_video, sent inline. room = the room (max output tokens) the call may be asked with."""
    from whatifs import models as M, tellkind as TK
    from whatifs import filmjudge as FJ
    from whatifs.models import cost_as
    room = WATCH_CAP if room is None else room
    think = FJ.THINK_TOK if room is None else max(0, min(FJ.THINK_TOK, int(room) - WATCH_TOK))
    with cost_as("watch"):
        return M.ask_video(TK.eyes(_eye(prompt), prompt), prompt, str(small), seconds=int(seconds), episode=episode, role=WATCH_ROLE, fake=dict(STANDIN), max_tokens=WATCH_TOK if room is None else int(room) - think, think=think)

OTHER = False      # set by the film's maker for one of its looks: the page is asked of another maker's model (_see_other)
ROOM = None      # set by the film's maker round its own check: ROOM(rupees) = may a backup road of the stills be bought
WATCH_CAP = None      # set by the film's maker: the most out room (answer and thinking) the watch may be asked with

def road_inr(role):
    """The most one road of the page look can cost: the page in, its whole room out."""
    from whatifs import filmjudge as FJ, models as M
    pin, pout = M._gem_prices(role, M.model(role))[:2]; tin = M._gem_in_most(LOOK_SYSTEM, STILLS_Q, images=[("image/jpeg", "")])
    return (tin * float(pin) + (4000 + FJ.THINK_TOK) * float(pout)) / 1e6 * S("USD_INR", float)

def stills_inr(first=False):
    """The most the page look can cost: each road models.ask_vision may take, the page in, its whole room out; first = its first road alone."""
    from whatifs import filmjudge as FJ, models as M
    tin = M._gem_in_most(LOOK_SYSTEM, STILLS_Q, images=[("image/jpeg", "")]); most = 0.0
    for role in (M.VISION_ROLES[:1] if first else M.VISION_ROLES):
        pin, pout = M._gem_prices(role, M.model(role))[:2]; most += (tin * float(pin) + (4000 + FJ.THINK_TOK) * float(pout)) / 1e6
    return most * S("USD_INR", float)

WATCH_USUAL_TOK = 3000      # what a look ahead writes: three times what was measured (filmjudge.LOOK_USD, proving run 3: 68 looks, about 1,000 tokens out each)

WHOLE_ROOM_TOK = 2000 + 8000     # a look at its whole room: 2,000 + 8,000 tokens out
ROOM_MIN_TOK = 5000            # a smaller room is only used when it is at least this


def _watch_room_cost(room, seconds):
    """The most the whole-film look can cost when its out room is `room` (total out tokens)."""
    from whatifs import models as M
    pin, pout = M._gem_prices(WATCH_ROLE, M.model(WATCH_ROLE))[:2]
    tin = float(seconds) * S("STRANGER_VIDEO_TOK_S", float) + (len(LOOK_SYSTEM) + len(WATCH_Q)) // 3
    return (tin * float(pin) + room * float(pout)) / 1e6 * S("USD_INR", float)


def look_room(stop, seconds):
    """(need, room): the most the whole-film look may cost under `stop`, and the room (total out tokens) to ask it with: its whole room when that fits, else the largest room that fits when that is at least ROOM_MIN_TOK, else (the whole room's need, None)."""
    whole = WHOLE_ROOM_TOK
    if _watch_room_cost(whole, seconds) <= stop:
        return _watch_room_cost(whole, seconds), whole
    room = whole
    while room > 0 and _watch_room_cost(room, seconds) > stop:
        room -= 1
    if room < ROOM_MIN_TOK:
        return _watch_room_cost(whole, seconds), None
    return _watch_room_cost(room, seconds), room

def watch_inr(seconds, usual=False):
    """The most the look at the whole film can cost: its seconds at LOW (STRANGER_VIDEO_TOK_S a second) and the words in, its whole room out.
    usual = the same words in and WATCH_USUAL_TOK out: what a sum that looks ahead reckons for a later look."""
    from whatifs import filmjudge as FJ, models as M
    pin, pout = M._gem_prices(WATCH_ROLE, M.model(WATCH_ROLE))[:2]
    tin = float(seconds) * S("STRANGER_VIDEO_TOK_S", float) + (len(LOOK_SYSTEM) + len(WATCH_Q)) // 3
    out_tok = WATCH_USUAL_TOK if usual else WATCH_TOK + FJ.THINK_TOK
    need = (tin * float(pin) + out_tok * float(pout)) / 1e6 * S("USD_INR", float)
    if not usual:
        return need
    from whatifs import realprice
    return realprice.usual("watch", need * M.look_share())

HEARD = re.compile(r"\b(?:sounds?|noises?|music|voices?|narrator|narration|hear[ds]?|audio|songs?|loud|louder|audible|inaudible|thuds?|speech)\b", re.I)
def mark_of(given, text, still=False):
    """Where a finding lies: "sound", "painting" or "picture" (mend 7). The look says it; where it does not, its words do. A page of stills has no sound."""
    given = str(given or "").strip().lower()
    if still: return "painting" if given == "painting" else "picture"
    return given if given in ("sound", "painting", "picture") else "sound" if HEARD.search(text) else "picture"


def sound_word(text):
    """A look's own words for a wrong sound as one of the words the sound mend knows (SOUND_WRONG); "wrong sound" = another kind of sound than the moment needs."""
    was = re.split(r" should be ", str(text), maxsplit=1)[0].lower(); has = lambda rx, s=was: re.search(rx, s)
    if has(r"\b(?:voice|narrat|speech|sentence|speaker)") and has(r"break|broke|cut|jump|stop|skip|stutter|drop"): return "voice breaks off"
    if has(r"wrong word|says? the wrong|mispronounc|misread"): return "wrong word"
    if has(r"understood|unclear|mumbl|drown|cover"): return "words not understood"
    if has(r"\b(?:early|late|before|after|moment|delay)"): return "sound at the wrong moment"
    if has(r"\bloud"): return "too loud"
    if has(r"\b(?:voice|narrat|speaker)") and has(r"flat|bored|dull|lifeless|feeling|calm|cheer|tone|emotion|cold|monoton"): return "voice without the feeling"
    if has(r"\bno (?:sound|noise)|silent|without (?:a |any )?sound|missing"): return "silent blow"
    if has(r"quiet|faint|inaudible|soft"): return "too quiet"
    if has(r"music|mood|song|tune"): return "wrong mood"
    return "voice breaks off" if has(r"breaks? off|cuts? off|\bjumps?\b") else "wrong sound"


def read_look(a, key, most, marks=None):
    """[(number, what)] of what an answer names as broken; None = it cannot be read. Only "broken" is read: an answer that only praises adds nothing."""
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict) or not isinstance(a.get("broken"), list): return None
    out, malformed = [], False
    for x in a["broken"]:
        try: n, what = float(x[key]), scrub(str(x.get("what") or "")).strip()[:80]
        except (TypeError, KeyError, ValueError, AttributeError):
            malformed = True
            continue
        if not what or not 0 <= n <= most or (key == "still" and (n < 1 or not n.is_integer())):
            malformed = True
            continue
        out.append((n, what))
        if marks is not None: marks.append(mark_of(x.get("in"), what, key == "still"))
    return None if malformed and not out else out


def read_misfit(a, key, most, marks=None):
    """[(number, "is ... should be ...")] of what an answer says does not fit the moment; None = it cannot be read. At most five rows are kept, and an answer without a "misfit" list is not read."""
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict) or not isinstance(a.get("misfit"), list): return None
    out, malformed = [], False
    for x in a["misfit"][:5]:
        try:
            n = float(x[key])
            is_ = scrub(str(x.get("is") or x.get("what") or "")).strip()[:80]
            should = scrub(str(x.get("should") or x.get("should_be") or "")).strip()[:80]
        except (TypeError, KeyError, ValueError, AttributeError):
            malformed = True
            continue
        if not is_ or not should or not 0 <= n <= most or (key == "still" and (n < 1 or not n.is_integer())):
            malformed = True
            continue
        out.append((n, f"is {is_} should be {should}"))
        if marks is not None: marks.append(mark_of(x.get("in"), is_ + " " + should, key == "still"))
    return None if malformed and not out else out[:5]




def _still_prompt(rec, seconds):
    """STILLS_Q with the words spoken at each still (one short line a still), so the look can judge a face or gesture against what is said then."""
    lines, clock = rec.get("lines") or [], rec.get("clock") or {}
    out = []
    for k in range(1, STILLS + 1):
        try:
            i = line_at(clock, still_s(k, seconds)); say = " ".join(str((lines[i] or {}).get("say") or "").split())
        except Exception:
            say = ""
        out.append(f"{k}: {say[:120]}")
    return _named(STILLS_Q, _is_painted(rec)) + "\nTHE LINE SPOKEN AT EACH STILL (one line a still)\n" + "\n".join(out)


def misfit_lines(items):
    """The misfits as lines for the record and the lesson book: "misfit: is ... should be ..."."""
    out = []
    for x in items or []:
        why = str(x.get("why") if isinstance(x, dict) else x or "").strip()
        if why and f"misfit: {why}" not in out: out.append(f"misfit: {why}")
    return out


def note_misfits(fid, items):
    """What stays a misfit into the lesson book (tab Lessons, applies_to the drawer), once a misfit."""
    lines = misfit_lines(items)
    if lines: store().append("Lessons", [{"ts": iso(), "lesson": ln, "evidence": str(fid or "")[:80], "applies_to": "drawer"} for ln in lines])
    return lines


class Void(Exception): pass


class _Looked(list):
    """The broken faults, as looks always returned, and the moments that do not fit beside them."""
    def __init__(self, faults=(), misfits=(), watched=True, stills=True):
        super().__init__(faults); self.misfits = list(misfits); self.watched = watched; self.stills = stills


def _lies(m, of, what):
    """A mend that says its fault lies in the painting, with the words of it."""
    return dict(m, of=of, why=what) if of == "painting" and isinstance(m, dict) else m


def _misfit_rows(rec, rows, clock, key, found, seconds, marks=()):
    """What the two looks named does not fit, each a row of the mend round with its "is ... should be ..." as why."""
    out = []
    for z, (k, why) in enumerate(found or []):
        t = still_s(int(k), seconds) if key == "still" else float(k)
        m = _sec(rec, _mend(rec, rows, _row_at(rows, clock, t)), t)
        if m is not None:
            m = dict(m, why=why, at=round(t, 1), **({"of": marks[z]} if z < len(marks) and marks[z] != "picture" else {}), **({key: int(k) if key == "still" else round(float(k), 1)}))
            out.append(m)
    return out


def looks(p, rec, fid, seconds, see=None, watch=None, only=""):
    """The faults of the two looks (a) the page of stills (with the one short line spoken at each still); (b) only when (a) names nothing broken, the whole film once. Each is asked only when
    production_room_inr holds what it can cost; no room or an answer that cannot be read raises Void. The prompt asks only what is broken, and beside it what does not fit the moment.
    only = "stills" (our second check of a mended film) or "watch" (the door's one look at it); "" = both."""
    from whatifs import governor as G, setjudge as SJ
    rows, clock, out, misfits = rec["rows"], rec["clock"], [], []
    def room(need, what):
        have = float(G.production_room_inr())
        if have < need: raise Void(f"the money door said no: Rs {need:.2f} at most for {what}, Rs {have:.0f} of production money left this month")
    with tempfile.TemporaryDirectory(prefix="comic_look_") as d:
        if only != "watch":
            room(stills_inr(first=only == "stills"), "the look at its stills")
            a = (see or (_see_other if OTHER else _see))(page(p, seconds, os.path.join(d, "page.jpg")), _still_prompt(rec, seconds), fid)
            marks, lie = [], []; broken = read_look(a, "still", STILLS, marks)
            if broken is None: raise Void("the look at its stills could not be read")
            for (k, what), of in zip(broken, marks): t = still_s(int(k), seconds); out.append((_at(t, f"still {int(k)}: {what} (a look)"), _lies(_sec(rec, _mend(rec, rows, _row_at(rows, clock, t)), t), of, what)))
            misfits += _misfit_rows(rec, rows, clock, "still", read_misfit(a, "still", STILLS, lie) or [], seconds, lie)
        if out or only == "stills": return _Looked(out, misfits, watched=False)
        have = float(G.production_room_inr())
        need, call_room = look_room(have, seconds)
        if have < need: raise Void(f"the money door said no: Rs {need:.2f} at most for the look at the whole film, Rs {have:.0f} of production money left this month")
        if WATCH_CAP is not None and call_room is not None: call_room = min(call_room, WATCH_CAP)
        small = SJ.copy_of([(str(p), 0.0, float(seconds))], os.path.join(d, "small.mp4"))
        kw = {"room": call_room} if call_room is not None and call_room != WHOLE_ROOM_TOK else {}
        a = (watch or _watch)(small, _named(WATCH_Q, _is_painted(rec)), seconds, fid, **kw)
        marks, lie = [], []; broken = read_look(a, "second", seconds, marks)
        if broken is None: raise Void("the look at the whole film could not be read")
        VFT.note(fid, a, seconds)
        loud = [x for x, of in zip(broken, marks) if of == "sound"]      # a voice or a sound that breaks off holds no film and buys no picture: it goes to the sound mend beside the misfits
        for (t, what), of in zip(broken, marks):
            if of != "sound": out.append((_at(t, f"{what} (a look)"), _lies(_sec(rec, _mend(rec, rows, _row_at(rows, clock, t)), t), of, what)))
        misfits += _misfit_rows(rec, rows, clock, "second", loud, seconds, ["sound"] * len(loud)) + _misfit_rows(rec, rows, clock, "second", read_misfit(a, "second", seconds, lie) or [], seconds, lie)
    return _Looked(out, misfits, stills=only != "watch")


def read_moments(rows, seconds):
    """The moments of a stranger's answer a mend can use: at most MOMENTS_MOST, each {"second", "kind", "wrong", "instead"}. A word outside the two lists, a second outside the film, a broken entry: dropped."""
    out = []
    for x in rows if isinstance(rows, list) else []:
        try: t, wrong = float(x["second"]), " ".join(str(x.get("wrong") or "").lower().split()).strip(" .!")
        except (TypeError, KeyError, ValueError, AttributeError): continue
        kind = "picture" if wrong in PICTURE_WRONG else "sound" if wrong in SOUND_WRONG else ""
        if kind and 0 <= t <= seconds: out.append({"second": t, "kind": kind, "wrong": wrong, "instead": scrub(str(x.get("instead") or "")).strip()[:80]})
    out = sorted(out, key=lambda m: m["wrong"] not in GRAVE_WRONG)      # a grave fault is never the one that falls off the end
    got, rest = out[:MOMENTS_MOST], [m for m in out[MOMENTS_MOST:] if m["kind"] == "sound"]
    return got + rest[:max(0, SOUNDS_LEAST - sum(m["kind"] == "sound" for m in got))]


def viewer_question(hit="", who=""):
    """V1, ONE VIEWER: the stranger's question with its two lines more, the direction at its head; who = the film's own viewer (tellkind.one), else the channel's. hit = not told to him any more (1 Jan 2027): a film nobody
    shows him is no measure; the long film is held beside a real hit that is SEEN (besidehit.look)."""
    from whatifs import tellkind as TK
    q = STRANGER_Q.replace("Do not praise and do not rate it. ",
                           "Do not praise and do not rate it, except to answer two last questions. "
                           "Is this viral-worthy: would a million people who have never heard of this channel stay to its end and send it on: yes or no, and the one thing that decides it, with the second where it shows. "
                           "Which second would you send to a friend? ")
    if who := who or (TK.one(be=True) and f"{TK.one(be=True)}\n{TK.hook()}\n"): q = f"{who} " + q.replace("You are a stranger who found this video by chance; you watch it once", "You found this video by chance; you watch it once", 1).replace("Then the second at which you would leave", "Would somebody of 25 think this is made for children? Every such place is one of these moments, named before all others. Then the second at which you would leave", 1).replace("Which second would you send to a friend? ", f"Which second would you send to a friend? {TK.HE_IS_IN_IT['he_viewer']} In every stretch of half a minute: did you get something, and want the next thing more than before? Name the second of each stretch that gave you nothing new, or only what every such film gives. ", 1)
    from whatifs import filmfacts as FA
    if FA.on(): q = q.replace("Answer ONLY with this JSON: ", FA.UNFIT_Q + " Answer ONLY with this JSON: ", 1).replace('"gone": <the second or null>}', '"unfit": [{"second": <the second>, "what": "<a few words>"}], "gone": <the second or null>}', 1)
    return DIR.head(q.replace('"gone": <the second or null>}', '"gone": <the second or null>, "viral": "yes" or "no", "thing": "<the one thing>", "thing_at": <its second>, "send": <the second you would send>' + (', "me": "yes" or "no", "me_from": <the second or null>, "others_from": <the second or null>, "empty": [{"second": <the second>, "why": "<a few words>"}]' if who else "") + "}"))


def held_again(faults):
    """K86: the faults viewers named in the film before its mends, which every painting is held against once more; "" = none."""
    said = list(dict.fromkeys(" ".join(str(m.get("wrong") or "").split()) + (f" (should be: {m['instead']})" if m.get("instead") else "") for m in faults or [] if m.get("wrong")))
    return ("\nViewers named these faults in this film before it was mended: " + "; ".join(said[:8]) + ". Hold EVERY painting of the film against each of them, not only where it was seen, and name each one still there among the moments.") if said else ""


def viewer_inr(seconds):
    """The most the one viewer's look can cost: a look at the whole film, and the direction beside its words."""
    from whatifs import models as M
    from whatifs import tellkind as TK
    return watch_inr(seconds) + (DIR.tokens() + (len(TK.one(be=True)) + len(TK.hook())) // 3) * float(M._gem_prices(WATCH_ROLE, M.model(WATCH_ROLE))[0]) / 1e6 * S("USD_INR", float)


def _empties(rows, seconds):
    """The stretches of the finished film that gave its viewer nothing new: [{"second", "why"}], at most six."""
    out = []
    for x in rows:
        try: t = float(x["second"])
        except (TypeError, KeyError, ValueError): continue
        if 0 <= t <= seconds: out.append({"second": int(t), "why": scrub(str(x.get("why") or "")).strip()[:80]})
    return out[:6]


def read_viewer(a, seconds):
    """The viewer's two lines out of an answer: viral True, False or None (not said), his one thing and its second, the second to send."""
    a = a if isinstance(a, dict) else {}
    said = str(a.get("viral")).strip().lower()
    def at(k):
        try: t = int(float(a.get(k)))
        except (TypeError, ValueError): return None
        return t if 0 <= t <= seconds else None
    return {"viral": True if said in ("yes", "true") else (False if said in ("no", "false") else None), "thing": scrub(str(a.get("thing") or "")).strip()[:200], "thing_at": at("thing_at"), "send": at("send"),
            **({"me": str(a["me"]).strip().lower().startswith("y"), "me_from": at("me_from"), "others_from": at("others_from")} if a.get("me") is not None else {}), **({"empty": _empties(a["empty"], seconds)} if isinstance(a.get("empty"), list) else {})}      # did he see himself in it, from when, and where it became somebody else's story


def viewer_mend(rec, answer):
    """The mend of the viewer's one thing: the row that plays where he saw it (else where he would first leave), with the thing as its why; [] where no mend reaches it."""
    thing = DIR.viewer_no(answer); rows = rec.get("rows") if isinstance(rec, dict) else None
    if not thing or not rows or not isinstance(rec.get("clock"), dict): return []
    t = answer.get("thing_at")
    if t is None: t = next((x["second"] for x in answer.get("leave") or []), 0)
    m = _mend(rec, rows, _row_at(rows, rec["clock"], float(t)))
    return [dict(m, why=f"the viewer: {thing}", at=float(t))] if m is not None else []


def stranger(p, fid, seconds, watch=None, hit="", who="", again=()):
    """What somebody who does not know the film says of it: {"about", "leave", "lost", "viral", "thing", "thing_at", "send"}, or None = not asked (no money, no answer). It holds no film: a model cannot tell a hit, its words stand beside the real curve later."""
    from whatifs import governor as G, setjudge as SJ
    try:
        if float(G.production_room_inr()) < viewer_inr(seconds): return None
        with tempfile.TemporaryDirectory(prefix="comic_look_") as d: a = (watch or _watch)(SJ.copy_of([(str(p), 0.0, float(seconds))], os.path.join(d, "small.mp4")), viewer_question(hit, who) + held_again(again), seconds, fid)
        if a is None: return None      # nothing answered: whoever asked says it, in one line
        a = a[0] if isinstance(a, list) and len(a) == 1 else a; about = scrub(str(a.get("about") or "")).strip()[:160]
        spots = lambda k: [{"second": int(float(x["second"])), "why": scrub(str(x.get("why") or ""))[:60]} for x in (a.get(k) or [])[:3] if 0 <= float(x["second"]) <= seconds]
        out = {"about": about, "leave": spots("leave"), "lost": spots("lost"), **read_viewer(a, seconds)}      # V1
        if "moments" in a: out["moments"] = read_moments(a["moments"], seconds)
        from whatifs import filmfacts as FA
        if FA.on() and (unfit := FA.read_unfit(a.get("unfit"), seconds)): out["unfit"] = unfit
        if "gone" in a:
            try: g = None if a["gone"] is None else float(a["gone"]); out.update(gone=g) if g is None or 0 <= g <= seconds else None
            except (TypeError, ValueError): pass
        return out if about else None
    except Exception as e: log(f"comic check: {fid}: no stranger looked at it ({scrub(str(e))[:100]})", "WARN", fid); return None

def told(s):
    """A stranger's words as they stand on the film's row."""
    viral = [] if s.get("viral") is None else [f"viral-worthy: {'yes' if s['viral'] else 'no'}" + (f", {s['thing']}" if s.get("thing") else "") + (f"; would send second {s['send']}" if s.get("send") is not None else "")]
    return "a stranger: " + "; ".join([s["about"]] + [f"would leave at {x['second']} s: {x['why']}" for x in s["leave"]] + [f"lost at {x['second']} s: {x['why']}" for x in s["lost"]]
                                      + [f"at {x['second']:g} s {x['wrong']}" for x in s.get("moments") or []] + ([f"would leave for good at {s['gone']:g} s"] if s.get("gone") is not None else []) + viral + [x for x in (DIR.not_his(s),) if x])

# ------------------------------------------------------------------ JOB K17 C: a fault a look only believes to see is looked at once more, at that very second, larger
SURE_MOST = 4
SURE_ROOM = None      # set by the film's maker round its check and the door: SURE_ROOM(rupees) = does the film's own money hold a second look
SURE_Q = ("This is the picture at second {t} of one drawn comic film, large. A look from far said of it: '{what}'. Is that really broken here? Name ONLY what is broken. "
          'Answer ONLY with this JSON: {{"broken": [{{"second": {t}, "what": "<a few words>"}}]}}; an empty list when it is not broken.')
SURE_WATCH_Q = ("These are the four seconds round second {t} of one drawn comic film, with their sound. A look at the whole film said of it: '{what}'. Is that really broken here? Name ONLY what is broken. "
                'Answer ONLY with this JSON: {{"broken": [{{"second": {t}, "what": "<a few words>"}}]}}; an empty list when it is not broken.')

def _closer(path, t, still, out):
    """That very second, larger: one picture for a fault of the stills, four seconds with their sound for a fault of the watch."""
    cut = ["-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1", "-vf", "scale=960:540"] if still else ["-ss", f"{max(0.0, t - 2.0):.3f}", "-t", "4", "-i", str(path), "-vf", TC.lead(str(path)) + "," + "scale=1280:720", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "28", "-c:a", "aac", "-b:a", "96k"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cut, out], check=True, timeout=300); return out

GRAVE = re.compile(      # what is kept although no second look ran: a broken or missing body part, a second head, a wrong person, a thing that vanishes, unreadable or foreign writing, a child in danger, nudity
    r"\b(?:arm|leg|hand|foot|feet|finger|head|face|eye|mouth|neck|body|limb|torso|knee|elbow|shoulder|ear|nose)(?:s|es)?\b[^.;]*\b(?:broken|breaks?|missing|gone|empty|blank|bent|wrong way|backwards?|detached|severed|twisted|deformed|cut off)\b"
    r"|\b(?:broken|missing|no|without|extra|third|severed|detached|deformed|twisted)\s+(?:an?\s+)?(?:\w+\s+)?(?:arm|leg|hand|foot|feet|finger|head|face|eye|mouth|neck|limb)s?\b"
    r"|\b(?:two|second)\s+heads?\b|\b(?:wrong|different|another)\s+(?:person|man|woman|child|boy|girl|face|character|figure)\b"
    r"|\b(?:vanish|disappear)\w*"
    r"|\b(?:unreadable|illegible|garbled|gibberish|foreign|nonsense)\b|\b(?:word|words|writing|letters?|text|sign|caption)\b[^.;]*\b(?:cannot|can't|not)\s+(?:be\s+)?read"
    r"|\b(?:child|children|baby|kid|boy|girl|toddler|infant)\b.*\b(?:danger|hurt|harm|blood|bleed|weapon|knife|gun|drown|fire|burn|strangl|chok|beaten|hit|attack)\w*"
    r"|\b(?:danger|hurt|harm|blood|weapon|knife|gun|drown|strangl|chok|attack)\w*\b.*\b(?:child|children|baby|kid|boy|girl|toddler|infant)\b"
    r"|\bnud(?:e|ity)\b|\bnaked\b|\bunclothed\b|\bundressed\b|\btopless\b|\bgenital\w*|\bbare\s+(?:breasts?|chest|buttocks?|bottom)\b", re.I)

VANISH = re.compile(r"\b(?:vanish|disappear)\w*", re.I)
ORDERED_Q = " The story orders this picture here: '{seen}'. What it orders to vanish or disappear is meant and is not broken."
_LIMB = re.compile(r"\b(?:arm|leg|hand|foot|feet|finger|head|face|eye|mouth|neck|limb|child|children|baby|kid)s?\b", re.I)

def _vanishing(what, seen):
    """The story's words for that second, where the fault is only that something vanishes and the story orders a vanishing there; "" for every other fault."""
    only = VANISH.search(what) and VANISH.search(seen) and not _LIMB.search(what) and not GRAVE.search(VANISH.sub("", what))
    return seen if only else ""

def _second_look(path, t, still, what, fid, d, k, again, painted=False, seen=""):
    """One closer look at one fault by one reader (still = the picture reader, else the film's watcher): True seen, False not seen, "" = asked twice and no answer could be read, None = no look ran."""
    from whatifs import governor as G
    try:
        need = stills_inr(first=True) if still else watch_inr(4)
        if not (float(G.production_room_inr()) >= need and (SURE_ROOM is None or SURE_ROOM(need))): return None
        shot = _closer(path, t, still, os.path.join(d, f"{k}.jpg" if still else f"{k}.mp4")); q = _named(SURE_Q if still else SURE_WATCH_Q, painted).format(t=f"{t:.0f}", what=what) + (ORDERED_Q.format(seen=seen[:200]) if seen else "")
        road = again or (_see if still else (lambda s, prompt, ep: _watch(s, prompt, 4, ep)))
        for _try in range(2):
            a = road(shot, q, fid)
            if isinstance(a, dict) and isinstance(a.get("broken"), list): return bool(a["broken"])
        return ""
    except Exception as e: log(f"comic check: {fid}: a second look was not made ({scrub(str(e))[:100]})", "WARN", fid)
    return None

COVERED_Q = ("These are stretches of one drawn comic film, one after another, with their sound, {s} s in all. Looks said of them before they were covered: '{what}'. Is any of that still there, or anything else broken? "
             'Name ONLY what is broken, and at which second of THIS file. Answer ONLY with this JSON: {{"broken": [{{"second": 0, "what": "<a few words>"}}]}}; an empty list when nothing is.')

WHERE_Q = ("This is one finished drawn film with its sound, {s} s. A look said of it, without naming a second: '{what}'. At which seconds of THIS file is that to be seen or heard? "
           'Name ONLY the seconds where it plainly is. Answer ONLY with this JSON: {{"broken": [{{"second": 0, "what": "<a few words>"}}]}}; an empty list when it is at no one place.')

def covered_look(path, what, fid, seconds, again=None, painted=False, ask=COVERED_Q):
    """The one small look at the covered stretches of a film, joined (badsecond): the seconds of what is still broken, [] = nothing; None = nobody could look."""
    from whatifs import governor as G
    try:
        need = watch_inr(seconds)
        if not (float(G.production_room_inr()) >= need and (SURE_ROOM is None or SURE_ROOM(need))): return None
        road = again or (lambda s, prompt, ep: _watch(s, prompt, seconds, ep))
        for _try in range(2):
            broken = read_look(road(path, _named(ask, painted).format(s=f"{seconds:.0f}", what=what), fid), "second", seconds + 1)
            if broken is not None: return [t for t, _w in broken]
    except Exception as e: log(f"comic check: {fid}: its covered stretches were not looked at ({scrub(str(e))[:100]})", "WARN", fid)
    return None

def sure(path, found, fid, seconds, again=None, painted=False, told=None):
    """The faults of the looks that may hold the film: a grave one, unless a closer second look says it is not there (31 Dec 2026). Unreadable = asked once more; where no answer came, the other reader is asked once;
    where nobody could look again it HOLDS (orders 766 and 768). A lesser one seen twice holds nothing and goes into the lesson book; where a grave one holds, the lesser ones seen twice go along to the mend.
    After SURE_MOST faults the rest go along where one was seen again, else they are looked at too."""
    kept, rest, lesser, looked, seen, held = [], [], [], 0, False, False
    with tempfile.TemporaryDirectory(prefix="comic_sure_") as d:
        for k, (text, mend) in enumerate(found):
            m = re.match(r"at (\d+) s: (?:still (\d+): )?(.*?) \(a look\)$", text)
            if not m: kept.append((text, mend)); continue
            if looked >= SURE_MOST and seen: rest.append((text, mend)); continue
            looked += 1; still = bool(m[2]); t = still_s(int(m[2]), seconds) if still else float(m[1])
            ordered_ = _vanishing(m[3], told(t) if told and VANISH.search(m[3]) else "")
            there = _second_look(path, t, still, m[3], fid, d, k, again, painted, ordered_)
            if not isinstance(there, bool): there = _second_look(path, t, not still, m[3], fid, d, k, again, painted, ordered_)      # the other reader, once
            if ordered_ and not isinstance(there, bool): there = False      # nobody answered, and the story itself orders that vanishing: our wonders vanish on purpose
            grave = bool(GRAVE.search(m[3]))
            if grave and there is not False: kept.append((text, mend)); held = True; seen = seen or there is True; continue
            if there is True: lesser.append((text, mend))
            how = "saw a lesser one" if there is True else "did not see it" if there is False else "gave no answer"
            log(f"comic check: {fid}: a second look at second {t:.0f} {how}: {scrub(m[3])[:80]}: it holds nothing", "INFO", fid, public=f"comic check: {fid}: a fault does not hold the film")
    noted = [] if held else lesser
    if noted:
        try: store().append("Lessons", [{"ts": iso(), "lesson": f"seen in a finished film and not held: {scrub(text)[:200]}", "evidence": str(fid or "")[:80], "applies_to": "drawer"} for text, _mend_ in noted])
        except Exception as e: log(f"comic check: {fid}: its lesson was not written ({scrub(str(e))[:80]})", "WARN", fid)
    return kept + (lesser if held else []) + rest

def confirmed(path, moments, fid, again=None, painted=False):
    """The moments of a stranger's answer as they may count (31 Dec 2026: one wrong look never throws a good film away). A grave one that he alone saw is looked at once more, that second only, by the second
    look above: seen again = it stays, marked "sure"; not seen = it is taken out and goes into the lesson book; where nobody could look again, or no answer could be read, it stays (orders 766 and 768,
    as in sure). Every other moment stays as it was."""
    got = []
    with tempfile.TemporaryDirectory(prefix="comic_sure_") as d:
        for k, x in enumerate(moments or []):
            if x.get("wrong") not in GRAVE_WRONG or x.get("sure"): got.append(x); continue
            t = float(x.get("second") or 0); what = x["wrong"] + (f" (it should show: {x['instead']})" if x.get("instead") else "")
            there = _second_look(path, t, False, what, fid, d, f"g{k}", again, painted)
            if not isinstance(there, bool): there = _second_look(path, t, True, what, fid, d, f"g{k}", again, painted)      # the other reader, once
            if there is not False: got.append(dict(x, sure=True)); continue
            log(f"comic check: {fid}: what a stranger saw at second {t:.0f} was not seen a second time: {scrub(what)[:80]}", "INFO", fid, public=f"comic check: {fid}: a fault does not hold the film")
            try: store().append("Lessons", [{"ts": iso(), "lesson": f"seen by one look alone and not held: at {t:.0f} s: {scrub(what)[:160]}", "evidence": str(fid or "")[:80], "applies_to": "drawer"}])
            except Exception as e: log(f"comic check: {fid}: its lesson was not written ({scrub(str(e))[:80]})", "WARN", fid)
    return got

def _checked(path, found, fid, seconds, again, second, painted=False, told=None):
    """The faults of one round of looks that may hold the film, and those that only advise: each look's answer is counted (badrule), a look that says broken too often advises, the rest is seen twice."""
    from whatifs import badrule as BR
    faults_of = {"look:stills": [], "look:watch": []}
    for f in found: faults_of["look:stills" if re.match(r"at \d+ s: still \d+: ", f[0]) else "look:watch"].append(f)
    asked = (["look:stills"] if getattr(found, "stills", True) else []) + (["look:watch"] if getattr(found, "watched", True) else [])
    holds, advice = [], []
    for q in asked:
        BR.judged(q, bool(faults_of[q]), f"{fid}: {faults_of[q][0][0]}" if faults_of[q] else "")
        if BR.advice(q): advice += faults_of[q]
        else: holds += faults_of[q]
    return (sure(path, holds, fid, seconds, again, painted, told) if holds and second else holds), advice

def _told(rec):
    """t -> what the story orders seen at that second ("" = the record does not say)."""
    def at(t):
        try: return str(rec["lines"][int(line_at(rec["clock"], t))].get("seen") or "")
        except Exception: return ""
    return at

# ------------------------------------------------------------------ the verdict
def _mends(found):
    out = []
    for _f, m in found:
        if m is not None and m not in out: out.append(m)
    return out

# ------------------------------------------------------------------ part 4: mending, and what nobody checks
ROUNDS = 2                      # at most so many rounds of mends; after the second a fault is final

def given(row): return isinstance(row, dict) and isinstance(row.get("rows"), list) and isinstance(row.get("clock"), dict)      # a full record, not a row of tab Specials

def round_of(row):
    """The round of mends a film is in, by its row's field "checks": 0, 1 ("mend 1") or 2 ("mend 2")."""
    ch = str((row or {}).get("checks") or ""); return max([k for k in range(1, ROUNDS + 1) if f"mend {k}" in ch] or [0])

def not_checked(rec):
    """What no code and no look here can see: NOT_CHECKED, and what of this film code passed by."""
    rows = rec.get("rows") if isinstance(rec, dict) else None; out = list(NOT_CHECKED)
    for kind, what in (("picture", "words inside a drawn picture"), ("count", "the running numbers of a count")):
        if any(isinstance(r, dict) and r.get("kind") == kind and str(r.get("words") or "").strip() for r in rows or []): out.append(what)
    if isinstance(rec, dict) and rec.get("drawer") == "stage": out += unnoted(rec)
    return out

def _mark(fid, row, said, nc):
    """The film's field "checks": what the check said, its round of mends, and NOT CHECKED with those words."""
    text = f"{said} | NOT CHECKED: {', '.join(nc)} ({SAYS})"
    if not given(row): store().update("Specials", "id", fid, {"checks": text}); row["checks"] = text      # a record handed over by its maker has no row yet: its maker counts its rounds
    return text

def _ruled(fid, row, status, ev, found, nc):
    """The verdict with its round, written on the row before it is said: a fail at round ROUNDS, or with a fault no mend reaches, is final (no mend asked); else the next round of mends is asked."""
    k = round_of(row); after = f" after mend {k}" if k else ""
    if status == "pass": _mark(fid, row, "code and two looks: no fault found" + after + (f" | {told(ev['stranger'])}" if ev.get("stranger") else ""), nc); return status, ev
    if k >= ROUNDS or all(m is None for _f, m in found) or any(m is None and "loudness:" not in f for f, m in found):      # its loudness code sets right by itself: the other faults still get their mend
        _mark(fid, row, f"final: {len(found)} faults" + (after if k >= ROUNDS else f", one of them {FINAL}") + (f" (mend {k})" if k else ""), nc); return status, dict(ev, mend=[], final=True)
    _mark(fid, row, f"mend {k + 1}: {len(ev['mend'])} to mend", nc); return status, dict(ev, final=False)

def verdict(row, path=None, see=None, watch=None, again=None):
    """(status, {"why", "faults", "mend", "not_checked"}) of ONE comic film: "pass", "fail" or "void" (not judged: a film or a record that cannot be read, a look without money or not read, is never a pass).
    Code first; the two looks only when it finds no fault (see, watch: the looks' callables, default the roads models.ask_vision and models.ask_video). A fault of a look is seen twice (sure) on the
    default roads, or by `again` where the caller brings its own. Never raises."""
    from whatifs import release as REL
    fid = str((row or {}).get("id") or ""); nc = list(NOT_CHECKED)
    def void(why, **ev): log(f"comic check: {fid} is not judged - {scrub(str(why))[:160]}", "WARN", fid, public=f"comic check: {fid} is not judged (the reason is in the run log)"); return "void", dict(ev, why=scrub(str(why))[:200], faults=[], mend=[], not_checked=nc)
    if given(row):      # the maker hands over the full record itself, with the film at hand, before any row of tab Specials is written (comicfilm, Job 74)
        rec = row
        if not (path and os.path.isfile(str(path))): return void("its film is not at hand")
        p, digest = str(path), REL.sha(str(path))
    else:
        try: p, digest = REL.master(row, path)
        except Exception as e: return void(f"its film could not be had: {e}")
        with tempfile.TemporaryDirectory(prefix="comic_check_") as wd:
            try: rec = record(row, wd)
            except Exception as e: return void(f"its record could not be read: {type(e).__name__}: {e}", digest=digest)
    quiet(rec.get("title"), rec.get("wish"), rec.get("lines"), rec.get("chapters"))      # the job's log is public and the film is not out
    try: found, m = code_faults(p, rec)
    except Exception as e: return void(f"the film could not be measured: {type(e).__name__}: {e}", digest=digest)
    nc = not_checked(rec); ev = {"digest": digest, "measures": m, "faults": [f for f, _m in found], "mend": _mends(found), "not_checked": nc}
    if m.get("soft"): log(f"comic check: {fid} notes: {'; '.join(m['soft'])[:300]}", "INFO", fid)
    if not given(row) and only_advice(ev["faults"]):      # the maker had its mends for them: at the door a count of the picture only advises, and the looks go on
        log(f"comic check: {fid} advice: {'; '.join(ev['faults'])[:300]}", "INFO", fid, public=f"comic check: {fid}: {len(ev['faults'])} note(s) on its counts (named in the run log)")
        ev.update(advice=ev["faults"], faults=[], mend=[]); found = []
    def say(status, what):
        seen = ((ev.get("stranger") or {}).get("moments") or []) if status == "pass" and not given(row) else []      # K46: at the door what its stranger saw counts too, not the judge alone; a grave one only when a second look sees it too
        if bad := next((m for m in confirmed(p, seen, fid, again, _is_painted(rec)) if m.get("wrong") in GRAVE_WRONG), None): status, what = "fail", f"a stranger saw a grave fault at {float(bad.get('second') or 0):g} s: {bad['wrong']} ({SAYS})"
        try: return _ruled(fid, row, status, dict(ev, why=what), found, nc)
        except Exception as e: return void(f"its row could not be written: {type(e).__name__}: {e}", digest=digest, measures=m)      # a round that is not on record would be asked again and again
    if found: log(f"comic check: {fid} fails: {'; '.join(ev['faults'])[:300]}", "WARN", fid, public=f"comic check: {fid} fails: {len(ev['faults'])} fault(s) (named in the run log)"); return say("fail", ("; ".join(ev["faults"]))[:300] + f" ({SAYS})")
    door_watch = not given(row) and rec.get("looked") == digest and rec.get("mended") and rec.get("watched") != digest      # a mended film: our check saw its stills, nobody watched it whole yet
    kept = rec.get("stranger") if isinstance(rec.get("stranger"), dict) and rec["stranger"].get("digest") == digest and not given(row) else None      # these very bytes were watched by the maker (eyemend): not paid again
    if kept and kept.get("said"): ev["stranger"] = kept["said"]
    if not given(row) and rec.get("looked") == digest and not door_watch:      # the door (gap 70, 26 Dec 2026): its maker's two looks saw these very bytes; they are not paid again, a stranger's question is asked instead
        seen = rec.get("viewer_said") if isinstance(rec.get("viewer_said"), dict) else {}      # ONE viewer (M14 joined with V1): what the maker asked of these very bytes is not paid twice
        if kept: s = kept.get("said") or None
        elif seen.get("digest") == digest: s = seen.get("said")
        else:
            from whatifs import tellkind as TK
            s = stranger(p, fid, m["seconds"], watch, hit=DIR.hit_name(False, str(rec.get("hit") or "")), **TK.asker(rec))
            if DIR.viewer_no(s): DIR.note_next(fid, DIR.viewer_no(s))      # nobody mends after the door: the next plan hears it
        nc = nc if s else nc + ["what a stranger says of it"]; ev.update(not_checked=nc, **({"stranger": s} if s else {})); return say("pass", f"code and its maker's two looks found no fault ({SAYS})")
    only = "watch" if door_watch else ("stills" if given(row) and rec.get("mended") else "")
    if door_watch and not ev.get("stranger"): nc = nc + ["what a stranger says of it"]; ev.update(not_checked=nc)
    second = again is not None or (see is None and watch is None)
    try:
        got = looks(p, rec, fid, m["seconds"], see, watch, only=only)
        mis = list(getattr(got, "misfits", None) or [])
        found, advice = _checked(p, got, fid, m["seconds"], again, second, _is_painted(rec), _told(rec))
        if got and not found and not getattr(got, "watched", True) and only != "stills":      # nothing of its stills holds: the whole film is watched as for clean stills
            got = looks(p, rec, fid, m["seconds"], see, watch, only="watch"); mis += list(getattr(got, "misfits", None) or [])
            found, more = _checked(p, got, fid, m["seconds"], again, second, _is_painted(rec), _told(rec)); advice += more
    except Void as e: return void(str(e), digest=digest, measures=m)
    except Exception as e: return void(f"the looks could not be made: {type(e).__name__}: {e}", digest=digest, measures=m)
    ev.update(faults=[f for f, _m in found], mend=_mends(found), **({"advice": list(ev.get("advice") or []) + [f for f, _m in advice]} if advice else {}))
    if given(row) and _mends(advice): ev["advice_mend"] = _mends(advice)      # a look that lost its force holds nothing, and its maker still redraws what it names
    if only == "stills": ev["watched"] = False
    if mis: ev.update(misfits=mis, mends=mis)
    if found: log(f"comic check: {fid} fails its looks: {'; '.join(ev['faults'])[:300]}", "WARN", fid, public=f"comic check: {fid} fails its looks: {len(ev['faults'])} fault(s) (named in the run log)"); return say("fail", ("; ".join(ev["faults"]))[:300] + f" ({SAYS})")
    if mis: log(f"comic check: {fid} misfits: {'; '.join(str(x.get('why') or '') for x in mis)[:300]}", "INFO", fid, public=f"comic check: {len(mis)} misfit shot(s)")
    return say("pass", f"code and two looks found no fault ({SAYS})" if not mis else f"code and two looks found no fault, {len(mis)} misfit(s) ({SAYS})")
