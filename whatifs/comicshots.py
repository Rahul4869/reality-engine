"""THE COMIC SHOTS: rows of shots on the voice's clock become a film without sound, drawn like a quick comic from a library of art drawn once and moved by code (Job 70). See docs/CURRENT/SYSTEM.md."""
# A shot row (the same words in jobs 69, 70 and 71): {"line", "word", "kind", "place", "crop", "light", "who": [{"person", "pose", "face", "at", "scale"}], "move", "camera", "thing": {"what", "at", "motion"} or null,
# "words", "sound"}. "at" = shares of the frame; for a person it is where the feet stand. The clock: {"words": [{"w", "t0", "t1"}], "lines": [{"first", "last", "who"}]}. check() names every fault with its row and
# its second; film() draws the film. The figures come from whatifs.comicfig (Job 69), imported inside the functions: the library folder (lib) holds the art, this module draws none of it.
from __future__ import annotations
import copy, functools, math, re

import numpy as np

WORDS = {"kind": ("pair", "face", "hand", "crowd", "walk", "map", "count", "split", "word", "sign", "thought", "picture"),
         "crop": ("whole", "left", "middle", "right"),
         "light": ("day", "night", "dusk"),
         "move": ("walk", "run", "turn", "point", "grab", "lift", "throw", "fall", "jump", "hug", "shiver", "laugh", "hide", "freeze", "sneak", "panic", "celebrate"),
         "camera": ("snap", "whip", "follow", "pull", "jolt", "drift"),
         "motion": ("still", "comes", "goes", "flies", "drops", "leans", "nods", "hops", "shakes", "becomes", "blows", "bursts", "drains", "covers")}
FIELDS = ("line", "kind", "place", "crop", "light", "who", "move", "camera", "thing", "words", "sound")      # every row has them; "word" may be absent (0), "draw" too ("")
FREE_OF_WANTS = ("count", "map", "word", "sign")      # every other row with somebody in it says in "wants" what somebody wants or fears right now (Job 72)
PERSON = ("person", "pose", "face", "at", "scale")
THING = ("what", "at", "motion")
SHOT_MOST = 4.5                 # seconds a shot may last at most
CHANGES_LEAST = 17              # cuts in any minute at least (we aim at 21); a film shorter than a minute needs its share of 17
KIND_MOST = 0.35                # the most of the shots one kind may have
WORDS_MOST = 0.08               # the most of the time words may stand on the picture
LONG_S = 300.0                  # a film so long or longer keeps the mix (Job 72):
CLOSE = (0.20, 0.35)            #   face + hand + thought together, a share of the shots
PICTURES = (3, 6)               #   whole pictures (kind "picture"), how many
PICTURE_MOST = 0.12             #   the most of the time whole pictures may stand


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

def _share(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and 0.0 <= v <= 1.0

def _new_faults(r, who):
    """The faults of the fields Job 80 added (each optional): beats, a person's "to", props, a thing's path."""
    out = []; bs = r.get("beats")
    if bs is not None:
        if not isinstance(bs, list) or len(bs) > BEATS_MOST: out.append(f"beats are no list of 0 to {BEATS_MOST}")
        else:
            last = -1.0
            for b in bs:
                if not isinstance(b, dict) or not _share(b.get("at")): out.append("a beat has no \"at\" of 0 to 1"); continue
                if b["at"] < last: out.append("the beats do not rise in \"at\"")
                last = b["at"]; w = b.get("who", 0)
                if not _int(w) or w not in (0, 1) or w >= max(1, len(who)): out.append(f"a beat's who {w!r} is no person of the row")
                if b.get("pose") is not None and b["pose"] not in POSE_NAMES: out.append(f"a beat's pose {b['pose']!r} is not a pose")
                if b.get("face") is not None and b["face"] not in FACE_NAMES: out.append(f"a beat's face {b['face']!r} is not a face")
                if b.get("look") is not None and b["look"] not in LOOKS: out.append(f"a beat's look {b['look']!r} is not left, right, you or null")
    ps = r.get("props")
    if ps is not None:
        if not isinstance(ps, list) or len(ps) > PROPS_MOST: out.append(f"props are no list of 0 to {PROPS_MOST}")
        else:
            for q in ps:
                if not isinstance(q, dict) or not str(q.get("what") or "").strip(): out.append("a prop names nothing"); continue
                if not (_xy(q.get("at")) and all(0.0 <= v <= 1.0 for v in q["at"])): out.append(f"the prop {q['what']} stands at {q.get('at')!r}, outside the frame")
                sc = q.get("scale", 1.0)
                if not isinstance(sc, (int, float)) or isinstance(sc, bool) or not 0 < sc <= 3: out.append(f"the prop {q['what']} has no scale above 0")
                if not isinstance(q.get("keep", False), bool): out.append(f"the prop {q['what']} has a keep that is neither true nor false")
    for p in who:
        if isinstance(p, dict) and p.get("to") is not None and not (_xy(p["to"]) and all(0.0 <= v <= 1.0 for v in p["to"])): out.append(f"{p.get('person')} goes to {p['to']!r}, outside the frame")
    out += _job81_faults(r, who)
    th = r.get("thing")
    if isinstance(th, dict) and th.get("path") is not None:
        ps = th["path"]
        if not isinstance(ps, list) or not 2 <= len(ps) <= PATH_MOST: out.append(f"the thing's path is no list of 2 to {PATH_MOST} keys")
        else:
            last = -1.0
            for q in ps:
                if not isinstance(q, dict) or not _share(q.get("at")) or not (_xy(q.get("xy")) and all(0.0 <= v <= 1.0 for v in q["xy"])): out.append("a key of the thing's path has no \"at\" of 0 to 1 or no xy inside the frame"); continue
                if q["at"] < last: out.append("the keys of the thing's path do not rise in \"at\"")
                last = q["at"]
                if not str(q.get("state") or "").strip(): out.append("a key of the thing's path names no state")
                if not isinstance(q.get("flip", False), bool): out.append("a key's flip is neither true nor false")
                if q.get("motion") not in THING_MOTIONS: out.append(f"a key's motion {q.get('motion')!r} is not one of {', '.join(THING_MOTIONS)}")
    return out

PROPS_MOST = 2
CROP_FEET = {"waist": 1.7, "chest": 2.2}      # Job 81: a figure cut off at the feet on purpose may stand so low (its feet below the frame)

def _job81_faults(r, who):
    """The faults of the fields Job 81 added (each optional): a person's holds, by, crop; a prop's states; a thing's loop; the row's focus and place_state."""
    out = []; sh = lambda v: _share(v); txt = lambda v: isinstance(v, str) and bool(v.strip())
    for p in who:
        if not isinstance(p, dict): continue
        n = p.get("person"); h = p.get("holds")
        if h is not None:
            if not isinstance(h, dict) or not txt(h.get("what")): out.append(f"{n} holds nothing: holds is no {{\"what\", \"text\", \"scale\", \"until\"}}")
            else:
                if h.get("text") is not None and not isinstance(h["text"], str): out.append(f"the text {n} holds is no text")
                sc = h.get("scale", 1.0)
                if not isinstance(sc, (int, float)) or isinstance(sc, bool) or not 0 < sc <= 3: out.append(f"the thing {n} holds has no scale above 0 and up to 3")
                if h.get("until") is not None and not sh(h["until"]): out.append(f"the thing {n} holds has an until {h['until']!r} that is no share 0 to 1 of the shot")
        if p.get("by") is not None:
            if p["by"] != "leap": out.append(f"{n} goes by {p['by']!r}: only \"leap\"")
            elif not _xy(p.get("to")): out.append(f"{n} leaps without a \"to\"")
        if p.get("crop") is not None and p["crop"] not in CROP_FEET: out.append(f"{n} has a crop {p['crop']!r}: only waist or chest")
    for q in r.get("props") or []:
        if not isinstance(q, dict) or q.get("states") is None: continue
        st = q["states"]
        if not isinstance(st, list) or len(st) > STATES_MOST or not all(isinstance(x, dict) and sh(x.get("at")) and txt(x.get("state")) for x in st): out.append(f"the prop {q.get('what')} has states that are no list of 0 to {STATES_MOST} {{\"at\": 0 to 1, \"state\"}}")
        elif any(b["at"] < a["at"] for a, b in zip(st, st[1:])): out.append(f"the states of the prop {q.get('what')} do not rise in \"at\"")
    th = r.get("thing")
    if isinstance(th, dict) and th.get("loop") is not None:
        lp = th["loop"]; ok = isinstance(lp, dict) and isinstance(lp.get("states"), list) and len(lp["states"]) == 2 and all(txt(x) for x in lp["states"])
        ev = lp.get("every") if isinstance(lp, dict) else None
        if not ok: out.append("the thing's loop has no two states")
        elif not isinstance(ev, (int, float)) or isinstance(ev, bool) or not LOOP_LEAST <= ev <= 5: out.append(f"the thing's loop swaps every {ev!r} s, not {LOOP_LEAST} to 5")
        elif not (sh(lp.get("from", 0.0)) and sh(lp.get("to", 1.0)) and float(lp.get("from", 0.0)) < float(lp.get("to", 1.0))): out.append("the thing's loop has no from before its to, shares 0 to 1")
    if r.get("focus") is not None and not (_xy(r["focus"]) and all(0.0 <= v <= 1.0 for v in r["focus"])): out.append(f"the focus {r['focus']!r} is no point of the place (shares 0 to 1)")
    if r.get("place_state") is not None and not txt(r["place_state"]): out.append("place_state names no state")
    return out

def job81(rows):
    """Is this paper written for the interface of Job 81 (a person holds, leaps or is cropped, a prop has states, a thing a loop, a row a focus or a place_state)? Only such a paper is held
    to the counts of Job 81 (a speaker's size, three same views running, a held thing without hands, letters too small): what was made before stays as it was checked."""
    return any(isinstance(r, dict) and ("focus" in r or "place_state" in r or any(isinstance(p, dict) and ("holds" in p or "by" in p or "crop" in p) for p in r.get("who") or [])
               or any(isinstance(q, dict) and "states" in q for q in r.get("props") or []) or (isinstance(r.get("thing"), dict) and "loop" in r["thing"])) for r in rows)

SPEAKER_LEAST = 0.65      # a person who speaks in a shot where he is drawn at his size stands at least so much of the frame's height
DRAWN_AT_SIZE = ("pair", "thought", "walk", "crowd")
SPEAKER_KINDS = DRAWN_AT_SIZE

def _visible(p):
    """The share of the frame's height a person's drawing covers (its feet may be below the frame on purpose)."""
    y = float(p["at"][1]) * H; top = y - float(p["scale"]) * PIECE_PX; return max(0.0, min(H, y) - max(0.0, top)) / H

def _poses_of(r, j, p):
    return {p.get("pose")} | {b.get("pose") for b in beats_of(r, j) if b.get("pose")} | ({REACHES[r["move"]]} if j == 0 and r.get("move") in REACHES else set())

def text_faults(r):
    """[why] of each text on a thing in the row whose letters would stand under TEXT_LEAST pixels at 1080 (a prop, a held thing, a sign)."""
    out = []; small = lambda s, w, h: letters_px(text_layout(str(s).upper(), w, h)[1]) < TEXT_LEAST
    for q in r.get("props") or []:
        if isinstance(q, dict) and str(q.get("text") or "").strip() and isinstance(q.get("scale", 1.0), (int, float)):
            h = 320 * float(q.get("scale") or 1.0)
            if small(q["text"], h, 0.6 * h): out.append(f"the text on the prop {q.get('what')} stands {letters_px(text_layout(str(q['text']).upper(), h, 0.6 * h)[1]):.0f} pixels high, under {TEXT_LEAST} (make it larger or shorter)")
    for p in r.get("who") or []:
        h = p.get("holds") if isinstance(p, dict) else None
        if isinstance(h, dict) and str(h.get("text") or "").strip() and isinstance(h.get("scale", 1.0), (int, float)) and isinstance(p.get("scale"), (int, float)):
            th = HELD_H * float(p["scale"]) * PIECE_PX * float(h.get("scale") or 1.0)
            if small(h["text"], th, 0.6 * th): out.append(f"the text {p.get('person')} holds stands {letters_px(text_layout(str(h['text']).upper(), th, 0.6 * th)[1]):.0f} pixels high, under {TEXT_LEAST} (make it larger or shorter)")
    if r.get("kind") == "sign" and str(r.get("words") or "").strip():
        bx = SIGN_BOX["sign"]; w, h = 0.8 * 760 * (bx[2] - bx[0]), 0.8 * 760 * (bx[3] - bx[1])
        if small(r["words"], w, h): out.append(f"the sign's words stand {letters_px(text_layout(str(r['words']).upper(), w, h)[1]):.0f} pixels high, under {TEXT_LEAST}")
    return out

def job81_faults(rows, clock, dur):
    """[(row, why)] of the counts of Job 81: a speaker under SPEAKER_LEAST of the frame's height in a shot where he is drawn at his size, the same place and crop in three shots running,
    a held thing without a pose that has hands, letters too small to read."""
    out, lines = [], clock.get("lines") or []
    for i, r in enumerate(rows):
        who = [p for p in r.get("who") or [] if isinstance(p, dict) and _xy(p.get("at")) and isinstance(p.get("scale"), (int, float))]
        say = (lines[r["line"]].get("who") or "") if _int(r.get("line")) and 0 <= r["line"] < len(lines) else ""
        if say and r.get("kind") in SPEAKER_KINDS:
            for p in who:
                if p.get("person") == say and _visible(p) < SPEAKER_LEAST - 1e-9: out.append((i, f"{say} speaks and stands {_visible(p):.0%} of the frame's height, under {SPEAKER_LEAST:.0%} (larger, or nearer: crop waist or chest)".replace("%", " per cent")))
        for j, p in enumerate(who):
            if isinstance(p.get("holds"), dict) and not (_poses_of(r, j, p) & set(HAND_POSES)): out.append((i, f"{p.get('person')} holds a thing without a pose that has hands ({', '.join(HAND_POSES)})"))
        out += [(i, why) for why in text_faults(r)]
        if i >= 2 and len({(x.get("place"), x.get("crop")) for x in rows[i - 2:i + 1]}) == 1: out.append((i, f"the same place and crop in three shots running ({r.get('place')}, {r.get('crop')})"))
    return out
STATES_MOST, POP, POP_S = 3, 0.15, 0.16      # Job 81: a prop changes its drawing at most so often, with a pop of so much for so long

def prop_state(q, tau, dur):
    """(the drawing a prop with "states" shows at second tau, seconds since it took it) or (None, None): no state yet (its plain picture)."""
    st, since = None, None
    for x in sorted([x for x in q.get("states") or [] if isinstance(x, dict) and _share(x.get("at"))], key=lambda x: float(x["at"])):
        if tau >= float(x["at"]) * dur: st, since = str(x.get("state") or ""), tau - float(x["at"]) * dur
    return (st or None), since
MOVING_LEAST, LONG_SHOT_S = 0.60, 2.0     # of the shots with a person that last over 2 s, at least so many have a beat, a path or a "to" (Job 80)
FREEZES_MOST, FREEZE_MOST_S = 3, 1.5      # freezes a film, and seconds one stands still at most
STILL_MOST = 0.02                         # still time (frames where nothing moves, freezes named by the paper aside), the most share of the film

def _moving(r):
    return bool(r.get("beats")) or bool(isinstance(r.get("thing"), dict) and r["thing"].get("path")) or any(isinstance(p, dict) and p.get("to") is not None for p in r.get("who") or [])

def _pose0(r):
    who = r.get("who") or []; return who[0].get("pose") if who and isinstance(who[0], dict) else None

def job80(rows):
    """Is this paper written for the interface of Job 80 (any row holds "beats", "props", a person's "to" or a thing's "path", even empty)? Every paper comicwrite writes now is (it gives
    every long shot with a person a beat); a set of rows made before it is not held to the motion counts, so that what was made and checked stays as it was checked."""
    return any(isinstance(r, dict) and ("beats" in r or "props" in r or (isinstance(r.get("thing"), dict) and "path" in r["thing"]) or any(isinstance(p, dict) and "to" in p for p in r.get("who") or [])) for r in rows)

def motion_faults(rows, dur):
    """[(row, why)] of what asks for more motion (Job 80): too few long shots with a person that move inside, two shots beside each other with the same place, crop and pose,
    more than FREEZES_MOST freezes or one that stands still over FREEZE_MOST_S."""
    out = []; long_ = [i for i, r in enumerate(rows) if r.get("who") and dur[i] > LONG_SHOT_S + 1e-9]
    if long_:
        moving = [i for i in long_ if _moving(rows[i])]
        if len(moving) / len(long_) < MOVING_LEAST - 1e-9: k = next(i for i in long_ if i not in moving); out.append((k, f"{len(moving)} of the {len(long_)} shots with a person over {LONG_SHOT_S:g} s have a beat, a path or a \"to\", under {MOVING_LEAST:.0%}".replace("%", " per cent")))
    for i in range(1, len(rows)):
        a, b = rows[i - 1], rows[i]
        if _pose0(a) and (a.get("place"), a.get("crop"), _pose0(a)) == (b.get("place"), b.get("crop"), _pose0(b)): out.append((i, f"the same place, crop and pose as the row before ({b.get('place')}, {b.get('crop')}, {_pose0(b)})"))
    fz = [i for i, r in enumerate(rows) if r.get("move") == "freeze"]
    if len(fz) > FREEZES_MOST: out.append((fz[FREEZES_MOST], f"{len(fz)} freezes, over {FREEZES_MOST} a film"))
    for i in fz:
        f = freeze_from(rows[i], dur[i]); s_ = dur[i] - (f or 0.0)
        if s_ > FREEZE_MOST_S + 1e-9: out.append((i, f"the freeze stands still {s_:.2f} s, over {FREEZE_MOST_S} s (put its beat later)"))
    return out

def still_share(frames, fps=30, skip=(), change=0.002, grey=8, least=8):
    """The share of the film's time where nothing moves (Job 80): every stretch of at least `least` frames that no frame differs from visibly (as stands()), the frames in skip (the named freezes) aside."""
    import cv2
    ref, run, still, n, k0 = None, 0, 0, 0, 0
    skip = set(skip); flush = lambda: max(0, run - 1) if run >= least else 0
    for i, f in enumerate(frames):
        n += 1
        if i in skip: still += flush(); ref, run = None, 0; continue
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (480, 270), interpolation=cv2.INTER_AREA).astype(np.int16)
        if ref is None or float((np.abs(g - ref) > grey).mean()) > change: still += flush(); ref, run = g, 1
        else: run += 1
    still += flush(); return still / n if n else 0.0

def freeze_frames(rows, clock, fps=30):
    """The frames of the freezes the paper names (from each freeze's beat to its end): what still_share leaves aside."""
    out = set()
    for r, (a, b) in zip(rows, spans(rows, clock, fps)):
        f = freeze_from(r, (b - a) / fps)
        if f is not None: out |= set(range(a + math.floor(f * fps + 1e-9), b))
    return out

def _name(what):
    """The plain name of a thing or prop: "things/note_open.png" -> "note"."""
    import os
    b = os.path.splitext(os.path.basename(str(what or "")))[0].lower(); return re.split(r"[_\s]+", b.strip())[0] if b.strip() else ""

def kept(rows):
    """The names of the objects that carry the idea: every prop marked "keep" in any row."""
    return sorted({_name(q.get("what")) for r in rows if isinstance(r, dict) for q in (r.get("props") or []) if isinstance(q, dict) and q.get("keep") is True and _name(q.get("what"))})

def _said(r, clock):
    """The words of a row's line (by the clock) and its "wants", lower case."""
    ln = (clock.get("lines") or [])[r["line"]] if _int(r.get("line")) and 0 <= r["line"] < len(clock.get("lines") or []) else None
    ws = clock.get("words") or []; line = " ".join(str(w.get("w") or "") for w in ws[int(ln["first"]):int(ln["last"]) + 1]) if ln else ""
    return f"{line} {r.get('wants') or ''}".lower()

def kept_faults(rows, clock):
    """[(row, why)] of each row whose line or "wants" names an object that carries the idea while it is not in the picture (no prop, no thing of that name; a picture row: not in its draw)."""
    out = []
    for name in kept(rows):
        pat = re.compile(rf"\b{re.escape(name)}s?\b")
        for i, r in enumerate(rows):
            if not isinstance(r, dict) or not pat.search(_said(r, clock)): continue
            here = {_name(q.get("what")) for q in r.get("props") or [] if isinstance(q, dict)} | ({_name((r.get("thing") or {}).get("what"))} if isinstance(r.get("thing"), dict) else set())
            if r.get("kind") == "picture": here |= {name} if pat.search(str(r.get("draw") or "").lower()) else set()
            if name not in here: out.append((i, f"the line or wants names the {name}, the object that carries the idea, and it is not in the picture"))
    return out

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
            if k in r and r[k] not in WORDS[k] and not (k == "move" and r[k] == ""): say(i, at, f"{k} {r[k]!r} is not a word of WORDS")      # Job 81: an empty move is no move
        who = r.get("who", [])
        if not isinstance(who, list): say(i, at, "missing: who is no list"); who = []
        for p in who:
            if not isinstance(p, dict): say(i, at, "missing: a person is no person"); continue
            for k in PERSON:
                if k not in p: say(i, at, f"missing field who.{k}")
            low = CROP_FEET.get(p.get("crop"), 1.0)      # Job 81: a figure cut off at the feet on purpose
            if "at" in p and (not _xy(p["at"]) or not (0.0 <= p["at"][0] <= 1.0 and 0.0 <= p["at"][1] <= low)): say(i, at, f"{p.get('person')} stands at {p['at']!r}, outside the frame")
        th = r.get("thing")
        if th is not None:
            if not isinstance(th, dict): say(i, at, "missing: thing is neither null nor a thing")
            else:
                for k in THING:
                    if k not in th: say(i, at, f"missing field thing.{k}")
                if "motion" in th and th["motion"] not in WORDS["motion"]: say(i, at, f"motion {th['motion']!r} is not a word of WORDS")
                if "at" in th and not _xy(th["at"]): say(i, at, f"the thing stands at {th['at']!r}, outside the frame")
        for f in _new_faults(r, who): say(i, at, f)
        s = r.get("sound") or ""
        if s and known is not None and s not in known: say(i, at, f"sound {s!r}: the library has no recording of that name")
        if "words" in r and not isinstance(r["words"], str): say(i, at, "missing: words are no text")
        if who and r.get("kind") not in FREE_OF_WANTS and not str(r.get("wants") or "").strip(): say(i, at, "missing: wants (what somebody in the picture wants or fears right now)")
    for i, why in kept_faults(rows, clock): say(i, starts[i] if starts[i] is not None else 0.0, why)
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
    for i in range(1, len(rows)):
        if rows[i].get("kind") == rows[i - 1].get("kind") == "picture": say(i, ts[i], "two pictures side by side")
    if total >= LONG_S and rows:
        close = sum(1 for r in rows if r.get("kind") in ("face", "hand", "thought")); pics = [i for i, r in enumerate(rows) if r.get("kind") == "picture"]
        if not CLOSE[0] <= close / len(rows) <= CLOSE[1]: say(0, ts[0], f"face, hand and thought are {close} of {len(rows)} shots ({close / len(rows):.0%}), not {CLOSE[0]:.0%} to {CLOSE[1]:.0%}".replace("%", " per cent"))
        if not PICTURES[0] <= len(pics) <= PICTURES[1]: k = pics[0] if pics else 0; say(k, ts[k], f"{len(pics)} pictures in a film of {total:.0f} s, not {PICTURES[0]} to {PICTURES[1]}")
        pt = sum(dur[i] for i in pics)
        if pt / total > PICTURE_MOST: say(pics[0], ts[pics[0]], f"pictures stand {pt:.1f} s of {total:.1f} s, over {PICTURE_MOST:.0%} of the time".replace("%", " per cent"))
    if job80(rows): out += [f"row {i} at {ts[i]:.2f} s: {why}" for i, why in motion_faults(rows, dur)]
    if job81(rows): out += [f"row {i} at {ts[i]:.2f} s: {why}" for i, why in job81_faults(rows, clock, dur)]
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

def layered(p):
    """Is a place a place in layers (a dict with "far")? A dict without it is a place of one file with states (Job 81)."""
    return isinstance(p, dict) and "far" in p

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
    w1 = q[:, :, 3].astype(np.float32)
    if not w1.any(): return
    roi = dst[y0:y1, x0:x1]; roi[:] = cv2.blendLinear(np.ascontiguousarray(q[:, :, :3]), np.ascontiguousarray(roi), w1, 255.0 - w1)      # one pass, the same numbers as the float blend (Job 72: cheaper)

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


def body(m, way, br=1.0):
    """(angle, sx, sy, shear, dx, dy) of comicfig's move m for a figure whose drawn side is `way` (+1 right or front, -1 left; a flip turns it): angle and lean go toward where
    it faces, dx too; dy < 0 is up (shares of the height); squash scales the height by squash and the width by 1 / squash, as comicfig.stretch; br is the breath (height)."""
    sq = max(0.2, float(m.get("squash") or 1.0))
    return way * float(m.get("angle") or 0.0), (2.0 - br) / sq, br * sq, way * math.tan(math.radians(float(m.get("lean") or 0.0))), way * float(m.get("dx") or 0.0), float(m.get("dy") or 0.0)


# ------------------------------------------------------------------ beats (Job 80): a person changes pose and face inside a shot, never as a bare swap
LOOKS = ("left", "right", "you")
BEAT_DIP, BEAT_LOW = 0.08, 0.94         # so many seconds before a beat the figure dips to this squash
BEAT_SET, BEAT_HIGH = 0.25, 1.06        # the new drawing comes in stretched so and settles in so many seconds
HEAD_LAG = 0.05                         # the head (the face) arrives so long after the body
BEATS_MOST = 4

def beats_of(r, j):
    """The beats of person j of row r, in rising "at"."""
    return sorted([b for b in r.get("beats") or [] if isinstance(b, dict) and int(b.get("who") or 0) == j], key=lambda b: float(b.get("at") or 0.0))

def _ss(v): v = 0.0 if v < 0 else 1.0 if v > 1 else v; return v * v * (3 - 2 * v)

def beat_at(r, j, tau, dur):
    """(pose, face, look, squash) of person j of row r at its second tau: what its beats say by now (None = nothing yet), and the dip before a beat and the stretch after it (1.0 = none).
    The body takes a beat's pose at the beat, the head its face HEAD_LAG later; the beat a freeze freezes on is taken at once, with no dip and no stretch."""
    pose = face = look = None; sq = 1.0; fz = freeze_from(r, dur)
    for b in beats_of(r, j):
        tb = float(b.get("at") or 0.0) * dur; hard = fz is not None and abs(tb - fz) < 1e-9      # the beat a freeze freezes on: it takes its face at once and holds (still means still)
        if tau >= tb: pose = b.get("pose") or pose
        if tau >= tb + (0.0 if hard else HEAD_LAG): face = b.get("face") or face; look = b.get("look") if "look" in b else look
        if hard: continue
        d, e = tb - tau, tau - tb
        if 0 < d <= BEAT_DIP: sq = 1 - (1 - BEAT_LOW) * _ss(1 - d / BEAT_DIP)
        elif 0 <= e < BEAT_SET: sq = BEAT_HIGH - (BEAT_HIGH - 1) * _ss(e / BEAT_SET)
    return pose, face, look, sq


# ------------------------------------------------------------------ a walk that goes somewhere (Job 80): steps from the distance, the planted foot stands
STEP_OF = {"walk": 0.32, "run": 0.55, "sneak": 0.22}      # a step's length, a share of the figure's own height, by the way it goes
BOB = {"walk": 0.02, "run": 0.035, "sneak": 0.012}         # the body is so much taller at mid step than at contact (its height is stretched about the planted foot)
GOES = ("walk", "run", "sneak")
SETOFF, ARRIVE = 0.15, 0.25                               # seconds standing before it sets off and after it arrives (at most a tenth of the shot each)

def drawings(kind, has):
    """[[drawings of one step]] of a way to go, the steps in turn: the contact drawing first, the in-between after it when the library has it (has = the person's poses)."""
    h = lambda q: q in has
    if kind == "run": return [["run"], ["run2" if h("run2") else "walk2"]]
    if kind == "sneak": return [["sneak"], ["sneak2" if h("sneak2") else "sneak"]]
    return [["walk1"] + (["walk3"] if h("walk3") else []), ["walk2"] + (["walk4"] if h("walk4") else [])]

def stride(kind, at, to, tau, dur, hp, has=()):
    """Where a person who goes from `at` to `to` (frame pixels of the feet) is at its second tau: {"pose", "plant": (x, y) on the ground where the foot that carries the weight stands,
    "shear": the body over that foot (x moves by shear * height above it), "high": its height factor (lowest at contact, highest at mid step), "step", "dir", "steps"}.
    The number of steps comes from the distance and the step length (STEP_OF of the height), never from a rate; before and after it stands."""
    kind = kind if kind in GOES else "walk"; (x0, y0), (x1, y1) = at, to; dist = math.hypot(x1 - x0, y1 - y0); n = max(1, round(dist / (STEP_OF[kind] * hp)))
    a, b = min(SETOFF, 0.1 * dur), dur - min(ARRIVE, 0.1 * dur); d = 1.0 if x1 >= x0 else -1.0
    out = {"steps": n, "dir": d}
    if tau < a or dist < 1: return dict(out, pose="stand", plant=(x0, y0), shear=0.0, high=1.0, step=-1)
    if tau >= b: return dict(out, pose="stand", plant=(x1, y1), shear=0.0, high=1.0, step=n)
    u = (tau - a) / (b - a) * n; k = min(n - 1, int(u)); ph = u - k; cyc = drawings(kind, has)[k % 2]
    g = (k + 0.5) / n; L = dist / n
    return dict(out, pose=cyc[min(len(cyc) - 1, int(ph * len(cyc)))], plant=(x0 + (x1 - x0) * g, y0 + (y1 - y0) * g), shear=d * L * (ph - 0.5) / hp, high=1 - BOB[kind] * math.cos(2 * math.pi * ph), step=k)


# ------------------------------------------------------------------ still means still (Job 80)
SHAKES = ("shiver", "panic")            # the moves that shake: only they (and a hit) jitter the figures and tremble the frame
HIT_SHAKE = 0.3                         # seconds a hit shakes

def freeze_from(r, dur):
    """The second from which a freeze row stands still (its first beat, else its start), or None: the row is no freeze."""
    if r.get("move") != "freeze": return None
    bs = [b for b in r.get("beats") or [] if isinstance(b, dict) and _share(b.get("at"))]
    return float(min(b["at"] for b in bs)) * dur if bs else 0.0

# ------------------------------------------------------------------ hits and reaches (Job 80): back first, then fast, past the end and back; a hold at the hit
REACHES = {"throw": "throw", "grab": "grab", "point": "point"}      # a move that reaches, and the pose it ends in; a beat with pose "hit" is a slap
BACK_S, BACK_DEG = 0.15, 6.0            # it goes back first so long, so many degrees
FAST_S = 0.08                           # then fast to the end
HOLD_S = 0.05                           # at the hit it holds so long
PAST_DEG, SETTLE_S = 5.0, 0.25          # it goes so far past the end, and comes back in so long
REACH_AT = (0.15, 0.4)                  # a reaching move starts at this share of its shot, at most so many seconds in

def reach_of(r, dur):
    """(the second the reach of the row's first person starts, the pose it ends in), or None: a beat with pose "hit" (a slap) starts at its beat, a move of REACHES early in its shot."""
    for b in beats_of(r, 0):
        if b.get("pose") == "hit": return float(b.get("at") or 0.0) * dur, "hit"
    mv = r.get("move")
    return (min(REACH_AT[1], REACH_AT[0] * dur), REACHES[mv]) if mv in REACHES else None

def hit_at(r, dur):
    """The second a reach or a slap lands (its hit: the sound is laid on that frame, the thing hit gives way), or None."""
    q = reach_of(r, dur); return None if q is None else q[0] + BACK_S + FAST_S

def reach(t):
    """(degrees toward where the figure faces, "windup" | "end" | "") of a reach at its own second t: back BACK_DEG in BACK_S, fast FAST_S to PAST_DEG past the end, HOLD_S still, back in SETTLE_S."""
    if t < 0: return 0.0, ""
    if t < BACK_S: return -BACK_DEG * _ss(t / BACK_S), "windup"
    t -= BACK_S
    if t < FAST_S: v = t / FAST_S; return -BACK_DEG + (BACK_DEG + PAST_DEG) * v * v, "end"
    t -= FAST_S
    if t < HOLD_S: return PAST_DEG, "end"
    t -= HOLD_S
    return (PAST_DEG * (1 - _ss(t / SETTLE_S)) if t < SETTLE_S else 0.0), "end"

def give(t):
    """How far the thing hit gives way at second t after the hit: 0 before it and through the hold, then out and back (0 to 1)."""
    t -= HOLD_S; return 0.0 if t <= 0 or t >= 1.0 else math.sin(0.5 * math.pi * min(1.0, t / 0.08)) * math.exp(-max(0.0, t - 0.08) / 0.18)


# ------------------------------------------------------------------ a thing in the hands (Job 81)
HANDS = {"hold": (0.95, 0.38), "grab": (0.96, 0.17), "throw": (0.74, 0.03), "point": (0.94, 0.26), "hit": (0.94, 0.2), "reach": (0.93, 0.08), "lift": (0.77, 0.03), "hug": (0.96, 0.31),
         "windup": (0.89, 0.03), "dive": (0.79, 0.03)}      # where the hands hold, shares of a drawing that faces right or front, by pose (the library row's one point of "hands" wins)
HAND_POSES = tuple(HANDS)                # the poses that have hands to hold with
HAND_ELSE, HEAD_ELSE = (0.89, 0.55), (0.5, 0.13, 0.11)      # a pose without hands: the hand hanging; a piece without a head: its middle top
HELD_H = 0.3                             # a held thing at scale 1 is so high, a share of the drawn figure

def jolt_at(r, dur):
    """The second a jolt starts (Job 81): the hit of the row's reach or slap, else the first landing (a person's leap, a thing's leap on the floor), else None."""
    h = hit_at(r, dur)
    if h is not None: return h
    for p in r.get("who") or []:
        if isinstance(p, dict) and p.get("by") == "leap" and _xy(p.get("to")): return leap_at((0, 0), (1, 0), 0.0, dur, 1.0)["land"]
    th = r.get("thing")
    return landed_at(th["path"], dur) if isinstance(th, dict) and th.get("path") else None

FOCUS_Z, FOCUS_GAP = 1.9, 0.06      # Job 81: a face shot's place is so near; what he sees stands so far (a share of the width) beside the head

def face_focus(focus, head, side):
    """{"M": the place's camera of a face shot, "at": (x, y) where the point focus (shares, as "at") comes to stand in the frame, "head": (x, y, r)}: the point beside the head
    on the side the face looks to (the other side when that would leave the place's edge in view or put it under the head), the place always filling the frame."""
    fx, fy = float(focus[0]) * W, float(focus[1]) * H; hx, hy, hr = head; z = FOCUS_Z
    lo_x, hi_x = W - z * (W - fx), z * fx; lo_y, hi_y = H - z * (H - fy), z * fy      # where the point may stand so that the place still covers the frame
    under = lambda x, y: abs(x - hx) < hr + 12 and abs(y - hy) < hr + 12
    best = None
    for sd in (side, -side):
        tx = min(hi_x, max(lo_x, min(0.94 * W, max(0.06 * W, hx + sd * (hr + FOCUS_GAP * W + 40))))); ty = min(hi_y, max(lo_y, min(0.9 * H, max(0.1 * H, hy))))
        if not under(tx, ty): best = (tx, ty); break
        best = best or (tx, ty)
    return {"M": _aff(z=z, at=(fx, fy), to=best), "at": best, "head": head}

def release(r, j, p, dur):
    """The second the held thing of person j leaves the hands, or None: a slap's hit (it stays on the place from that frame on), else its "until" of the shot."""
    h = p.get("holds") if isinstance(p, dict) else None
    if not isinstance(h, dict): return None
    q = reach_of(r, dur) if j == 0 else None
    if q and q[1] == "hit": return hit_at(r, dur)
    return float(h["until"]) * dur if _share(h.get("until")) else None


# ------------------------------------------------------------------ a person leaps (Job 81): crouch, a true arc to "to" in its dive drawing along the way of flight, the landing squash
LEAP_CROUCH, LEAP_LAND, LEAP_SETTLE = 0.15, 0.15, 0.25      # seconds: the crouch before the take-off, the squash of the landing, and standing after it (at most shares of the shot)

def leap_at(at, to, tau, dur, hp):
    """Where a person who leaps from `at` to `to` (frame pixels of the feet) is at its second tau: {"pose" (crouch, dive in the air, crouch at the landing, stand), "x", "y" (the feet),
    "gy" (the floor under it), "high" (pixels above the floor), "ang" (degrees, along the way of flight), "sx", "sy", "air", "d" (+1 right, -1 left, 0 straight), "land" (the second it lands)}."""
    (x0, y0), (x1, y1) = at, to; c = min(LEAP_CROUCH, 0.2 * dur); t1 = dur - min(LEAP_LAND + LEAP_SETTLE, 0.3 * dur); lw = min(LEAP_LAND, 0.12 * dur)
    d = 0 if abs(x1 - x0) < 1 else (1 if x1 > x0 else -1); o = {"ang": 0.0, "sx": 1.0, "sy": 1.0, "air": False, "d": d, "land": t1, "high": 0.0}
    if tau < c: q = 1 - 0.2 * _ss(tau / max(1e-6, c)); return dict(o, pose="crouch", x=x0, y=y0, gy=y0, sy=q, sx=1 / q)
    if tau < t1:
        u = (tau - c) / max(1e-6, t1 - c); hgt = max(0.5 * hp, 0.3 * math.hypot(x1 - x0, y1 - y0)); x = x0 + (x1 - x0) * u; gy = y0 + (y1 - y0) * u; y = gy - 4 * hgt * u * (1 - u)
        vx, vy = x1 - x0, (y1 - y0) - 4 * hgt * (1 - 2 * u); ang = max(-80.0, min(80.0, math.degrees(math.atan2(vx, -vy)))) * 0.9 * _ss(min(1.0, u / 0.15)) * _ss(min(1.0, (1 - u) / 0.15))
        st = 1 + 0.1 * math.sin(math.pi * u); return dict(o, pose="dive", x=x, y=y, gy=gy, high=gy - y, ang=ang, sy=st, sx=1 / st, air=True)
    e = tau - t1
    if e < lw: q = 1 - 0.22 * math.sin(math.pi * e / max(1e-6, lw)); return dict(o, pose="crouch", x=x1, y=y1, gy=y1, sy=q, sx=1 / q)
    return dict(o, pose="stand", x=x1, y=y1, gy=y1)


# ------------------------------------------------------------------ a second actor without a library (Job 80): a thing on a path of keys, its states are pictures
THING_MOTIONS = ("hop", "leap", "run", "hang", "stop")
CROUCH_S, LAND_S = 0.12, 0.12           # a leap crouches so long before it flies, and squashes so long when it lands
ARC = {"leap": 0.22, "hop": 0.05, "run": 0.018}       # the top of an arc over the straight way, a share of the frame's height (a leap: more for a longer one)
EVERY = {"hop": 0.07, "run": 0.045}     # a hop or a run makes one arc every so much of the frame's width
PATH_MOST = 10                          # Job 81: was 4
LOOP_LEAST = 0.08                       # a loop swaps its two drawings at most every so many seconds

def _keys(path): return sorted([k for k in path or [] if isinstance(k, dict) and _share(k.get("at")) and _xy(k.get("xy"))], key=lambda k: float(k["at"]))

def path_at(path, t, dur):
    """Where a thing on a path is at its second t: {"x", "y" (shares of the frame, where it stands), "ground" (the y of the floor under it: the lowest key), "high" (its height above the floor),
    "ang" (degrees, the way of flight), "sx", "sy" (its squash and stretch, sx along the way), "dir" (+1 right, -1 left), "state" (the picture: that of the last key it has passed), "air" (it flies)}.
    leap: it crouches CROUCH_S, flies a true arc stretched along the way, lands with a squash and settles; hop: the same, small and repeated; run: low arcs; hang: still in the air; stop: still."""
    ks = _keys(path)
    if not ks: return None
    floor = max(float(k["xy"][1]) for k in ks); T = [float(k["at"]) * dur for k in ks]
    i = max([n for n, tk in enumerate(T) if tk <= t] or [0]); k = ks[i]; state = str(k.get("state") or "")
    o = {"x": float(k["xy"][0]), "y": float(k["xy"][1]), "ground": floor, "ang": 0.0, "sx": 1.0, "sy": 1.0, "dir": 1.0, "state": state, "air": False}
    if t < T[0] or i == len(ks) - 1:
        dd = (1.0 if len(ks) < 2 or ks[-1]["xy"][0] >= ks[0]["xy"][0] else -1.0) if i == 0 else _last_dir(ks)
        return dict(o, high=floor - o["y"], dir=-1.0 if k.get("flip") is True else dd)      # Job 81: a standing thing faces left with "flip"
    n = ks[i + 1]; mo = k.get("motion") or "stop"; a, b = T[i], T[i + 1]; (x0, y0), (x1, y1) = k["xy"], n["xy"]; d = 1.0 if x1 >= x0 else -1.0; o["dir"] = d
    if mo in ("hang", "stop") or b - a < 1e-6: return dict(o, high=floor - o["y"], dir=-1.0 if k.get("flip") is True else d)
    if mo == "leap":
        c0, c1 = a + (min(CROUCH_S, 0.25 * (b - a)) if y0 >= floor - 0.02 else 0.0), b      # no crouch in the air
        if t < c0: v = (t - a) / max(1e-6, c0 - a); q = 1.0 if state == "crouch" else 1 - 0.22 * math.sin(math.pi * 0.5 * v); return dict(o, sy=q, sx=1 / q, high=floor - o["y"])      # it crouches (Job 81: a crouch drawing is not squashed again)
        u = min(1.0, (t - c0) / max(1e-6, c1 - c0)); h = ARC["leap"] * (0.6 + abs(x1 - x0))
        x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u - 4 * h * u * (1 - u); vx = (x1 - x0); vy = (y1 - y0) - 4 * h * (1 - 2 * u)
        st = 1.0 if state == "fly" else 1.0 + 0.18 * math.sin(math.pi * u); ang = d * math.degrees(math.atan2(vy, abs(vx) + 1e-9)) * 0.6
        return dict(o, x=x, y=y, high=floor - y, ang=ang, sx=st, sy=1 / st, air=0 < u < 1)
    if mo in ("hop", "run"):
        m = max(1, round(abs(x1 - x0) / EVERY[mo])); u = (t - a) / (b - a); w = (u * m) % 1.0; h = ARC[mo]
        x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u - 4 * h * w * (1 - w); vy = (y1 - y0) / m - 4 * h * (1 - 2 * w); vx = (x1 - x0) / m
        sq = (1 - 0.15 * math.sin(math.pi * min(1.0, w / 0.15))) if mo == "hop" and w < 0.15 else 1.0
        ang = d * math.degrees(math.atan2(vy, abs(vx) + 1e-9)) * (0.4 if mo == "hop" else 0.25)
        return dict(o, x=x, y=y, high=floor - y, ang=ang, sx=1 / sq if sq != 1 else 1.0 + 0.06 * math.sin(math.pi * w), sy=sq if sq != 1 else 1 / (1.0 + 0.06 * math.sin(math.pi * w)), air=w > 0.15 or mo == "run")
    return dict(o, high=floor - o["y"])

def _last_dir(ks):
    for a, b in zip(ks[::-1][1:], ks[::-1]):
        if b["xy"][0] != a["xy"][0]: return 1.0 if b["xy"][0] > a["xy"][0] else -1.0
    return 1.0

def landing(path, t, dur):
    """The squash of a thing that has just landed from a leap at a key (1.0 = none): down to 0.78 and back, with one small bounce, in LAND_S * 2."""
    ks = _keys(path)
    for i in range(1, len(ks)):
        if (ks[i - 1].get("motion") or "") != "leap" or float(ks[i]["xy"][1]) < max(float(k["xy"][1]) for k in ks) - 0.02: continue      # it lands only on the floor
        e = t - float(ks[i]["at"]) * dur
        if str(ks[i].get("state") or "") == "land": continue      # Job 81: a land drawing is not squashed again
        if 0 <= e < 2 * LAND_S: v = e / (2 * LAND_S); return 1 - 0.22 * (1 - v) ** 2 * math.cos(1.5 * math.pi * v)
    return 1.0

def landed_at(path, dur):
    """The second a thing on a path first lands from a leap on the floor, or None."""
    ks = _keys(path); floor = max([float(k["xy"][1]) for k in ks] or [0.0])
    for i in range(1, len(ks)):
        if (ks[i - 1].get("motion") or "") == "leap" and float(ks[i]["xy"][1]) >= floor - 0.02: return float(ks[i]["at"]) * dur
    return None

def loop_state(loop, tau, dur):
    """The drawing a loop shows at second tau (its two states in turn, every "every" seconds, between "from" and "to" of the shot), or None outside it."""
    if not isinstance(loop, dict) or not isinstance(loop.get("states"), list) or len(loop["states"]) != 2: return None
    a, b = float(loop.get("from") or 0.0) * dur, float(loop.get("to", 1.0) if loop.get("to") is not None else 1.0) * dur; ev = max(LOOP_LEAST, float(loop.get("every") or 0.25))
    return str(loop["states"][int((tau - a) / ev) % 2]) if a <= tau < b else None

def shade(high):
    """(size, darkness) of a thing's shadow when it is `high` above the floor (shares of the frame): smaller and lighter the higher it is; 1.0 on the ground."""
    v = max(0.0, float(high)); return 1.0 / (1.0 + 5.0 * v), 1.0 / (1.0 + 3.0 * v)


SIGN_BOX = {"sign": (0.03, 0.05, 0.97, 0.43), "phone": (0.1, 0.11, 0.9, 0.5), "news": (0.03, 0.05, 0.97, 0.17)}      # where a sign kind's text stands on its drawing (Job 81)
TEXT_LINES, TEXT_MARGIN, TEXT_LEAST, TEXT_LEAD = 3, 0.08, 40, 1.15      # Job 81: a text on a thing: at most 3 lines, 8 per cent margin, letters at least 40 pixels high at 1080, a line so many times its size

@functools.lru_cache(maxsize=512)
def text_layout(s, w, h):
    """(lines, px) of the text s in a box w x h pixels: broken at spaces into 1 to TEXT_LINES lines (the break that gives the largest size), at the largest size that fits with TEXT_MARGIN
    all round. Never cut: a word wider than the box makes the size smaller."""
    from whatifs import drawn as DR
    words = str(s).split(); f = DR.font(100); wid = lambda t: max(1, f.getbbox(t)[2] - f.getbbox(t)[0]) if t else 1
    aw, ah = w * (1 - 2 * TEXT_MARGIN), h * (1 - 2 * TEXT_MARGIN)
    if not words or aw <= 0 or ah <= 0: return [], 0
    import itertools
    best = ([" ".join(words)], 0)
    for k in range(1, min(TEXT_LINES, len(words)) + 1):
        for cuts in itertools.combinations(range(1, len(words)), k - 1):
            ls = [" ".join(words[a:b]) for a, b in zip((0,) + cuts, cuts + (len(words),))]; px = int(min(100 * aw / max(wid(x) for x in ls), ah / (TEXT_LEAD * k)))
            if px > best[1]: best = (ls, px)
    return best

def letters_px(px): return 0.72 * px      # the height of a capital letter of a font of px

SIZED, SIZED_KEEP = ("piece", "lit", "label"), 40      # Job 81: sized drawings kept at a time

class Stage:
    """Draws the frames of a set of rows: one per process, with what it composed kept in memory (places, figures, words)."""
    def __init__(self, rows, places, clock, lib, fps=30, notes=None):
        self.rows, self.places, self.clock, self.lib, self.fps = rows, dict(places or {}), clock, lib, fps
        self.notes = notes if notes is not None else []; self.sp = spans(rows, clock, fps); self.starts = [a for a, _ in self.sp]; self._lines = _line_of(clock); self._memo = {}

    def shaking(self, r, tau, dur):
        """Does the shot shake now: its move is shiver or panic, or a hit landed less than HIT_SHAKE ago (Job 80). Only then the figures jitter and the panel's line trembles."""
        if r.get("move") in SHAKES: return True
        h = hit_at(r, dur); return h is not None and h <= tau < h + HIT_SHAKE

    def tau_of(self, tauq):
        """The exact second of the shot the frame being drawn shows (frame() sets it), else the figure's own (a direct call)."""
        t = getattr(self, "_tau", None); return tauq if t is None else t

    def _note(self, x):
        if x not in self.notes: self.notes.append(x)

    def memo(self, key, make):
        """What was composed once, kept: sized drawings (a figure, its light, a written label) at most SIZED_KEEP at a time, the oldest going first (Job 81); the rest for the whole run."""
        if key[0] not in SIZED:
            if key not in self._memo: self._memo[key] = make()
            return self._memo[key]
        z = self.__dict__.setdefault("_sized", {})
        if key in z: z[key] = z.pop(key); return z[key]
        z[key] = make()
        while len(z) > SIZED_KEEP: z.pop(next(iter(z)))
        return z[key]

    # ---- the place
    def ground(self, place, light, state=None):
        """(the place's picture, tinted, BGR uint8; or None = a flat colour). Job 81: a place {"file", "states": {name: file}, "painted": [lights]} shows the file of the row's state,
        and is not tinted again in a light it was painted in."""
        def make():
            import cv2, numpy as np
            p = self.places.get(place); painted = False
            if isinstance(p, dict): painted = light in (p.get("painted") or []); p = (p.get("states") or {}).get(state) if state and isinstance(p.get("states"), dict) and state in p["states"] else p.get("file")
            im = cv2.imread(p) if isinstance(p, str) and __import__("os").path.isfile(p) else None
            if im is None: self._note(f"place {place}: no picture, drawn as a flat colour"); return None
            f = max(W / im.shape[1], H / im.shape[0]) * 1.5
            if f < 1: im = cv2.resize(im, (round(im.shape[1] * f), round(im.shape[0] * f)), interpolation=cv2.INTER_AREA)
            return im if painted or light == "day" else np.clip(im.astype(np.float32) * np.float32(TINT[light]), 0, 255).astype(np.uint8)
        return self.memo(("ground", place, light, state), make)

    def back(self, r, C, dst):
        """The place behind the shot, in its crop, through the camera C."""
        import cv2, numpy as np
        from whatifs.setfilm import ZOOM
        self._backC = C
        if layered(self.places.get(r["place"])): return self.layered(r, C, dst)
        im = self.ground(r["place"], r["light"], r.get("place_state"))
        if im is None: dst[:] = np.clip(np.float32(FLAT) * np.float32(TINT[r["light"]]), 0, 255).astype(np.uint8); return
        h, w = im.shape[:2]; z, xc = ZOOM[r["crop"]]; b = max(W / w, H / h) * z; half = W / 2 / b; x = min(w - half, max(half, w * xc)); y = h / 2
        M = _then(C, np.float32([[b, 0, W / 2 - b * x], [0, b, H / 2 - b * y]]))
        cv2.warpAffine(im, M, (W, H), dst=dst, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    # ---- a place in layers (far, mid, near), with its light
    def light_of(self, place, light):
        """{"from": (x, y) in frame pixels, "glow", "dark": BGR float32, "s": strength} of a layered place at this light, or None (a place of one file, or no such light)."""
        def make():
            p = self.places.get(place)
            if not layered(p) or light in (p.get("painted") or []): return None      # Job 81: a place painted in this light is not lit again
            L = (p.get("lights") or {}).get(light) if isinstance(p.get("lights"), dict) else None
            try:
                fx, fy = (float(v) for v in L["from"]); s_ = float(L["strength"]); glow, dark = _hex(L["glow"]), _hex(L["dark"])
                if not (0.0 <= s_ <= 1.0 and math.isfinite(fx) and math.isfinite(fy)): raise ValueError
            except (TypeError, KeyError, ValueError, AttributeError):
                self._note(f"place {place}: no light for {light} (from, glow, dark, strength 0 to 1): tinted as one file"); return None
            return {"from": (fx * W, fy * H), "glow": glow, "dark": dark, "s": s_}
        return self.memo(("light", place, light), make)

    def layer(self, place, which, light):
        """(BGRA, x, y, full width, full height) of one layer of a layered place, cut to what it covers, lit once: toward its dark, a glow from its light; near is soft. None: no such layer."""
        def make():
            import os, cv2, numpy as np
            p = (self.places.get(place) or {}).get(which); im = cv2.imread(p, cv2.IMREAD_UNCHANGED) if isinstance(p, str) and os.path.isfile(p) else None
            if im is None: return None
            im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA) if im.ndim == 2 else cv2.cvtColor(im, cv2.COLOR_BGR2BGRA) if im.shape[2] == 3 else im
            f = max(W / im.shape[1], H / im.shape[0]) * 1.5
            if f < 1: im = cv2.resize(im, (round(im.shape[1] * f), round(im.shape[0] * f)), interpolation=cv2.INTER_AREA)
            h, w = im.shape[:2]; L = self.light_of(place, light); rgb = im[:, :, :3].astype(np.float32)
            if L:
                k = 0.85 * L["s"]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); gx, gy = L["from"][0] / W * w, L["from"][1] / H * h
                near_ = np.clip(1.0 - np.hypot(xx - gx, yy - gy) / (0.9 * max(w, h)), 0, 1)[:, :, None] ** 2
                rgb = rgb * (1 - k) + L["dark"] * k; rgb = rgb + (L["glow"] - rgb * 0.3) * (k * near_)
            elif light not in ((self.places.get(place) or {}).get("painted") or []): rgb = rgb * np.float32(TINT[light])
            im = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), im[:, :, 3]])
            if which == "near": im = cv2.GaussianBlur(im, (0, 0), 6)
            if which == "far": return np.ascontiguousarray(im[:, :, :3]), 0, 0, w, h
            ys, xs = np.nonzero(im[:, :, 3] > 2)
            if not len(xs): return None
            x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            return np.ascontiguousarray(im[y0:y1, x0:x1]), int(x0), int(y0), w, h
        return self.memo(("layer", place, which, light), make)

    def _layerM(self, r, C, w, h, depth):
        """The camera for a layer at depth (far 0.6, mid 1.0, near 1.4): the further, the less it moves; the crop is the same for all."""
        import numpy as np
        from whatifs.setfilm import ZOOM
        z, xc = ZOOM[r["crop"]]; b = max(W / w, H / h) * z; half = W / 2 / b; x = min(w - half, max(half, w * xc)); y = h / 2
        Cd = np.float32(np.eye(3)[:2]) * (1 - depth) + np.float32(C) * depth
        return _then(Cd, np.float32([[b, 0, W / 2 - b * x], [0, b, H / 2 - b * y]]))

    def layered(self, r, C, dst):
        import cv2, numpy as np
        far = self.layer(r["place"], "far", r["light"])
        if far is None:
            self._note(f"place {r['place']}: no far layer, drawn as a flat colour"); dst[:] = np.clip(np.float32(FLAT) * np.float32(TINT[r["light"]]), 0, 255).astype(np.uint8); return
        im, _x, _y, w, h = far; cv2.warpAffine(im, self._layerM(r, C, w, h, 0.6), (W, H), dst=dst, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        self.lay_layer(dst, r, C, "mid", 1.0)

    def lay_layer(self, dst, r, C, which, depth):
        got = self.layer(r["place"], which, r["light"])
        if got is None: return
        im, x0, y0, w, h = got; _lay(dst, im, _then(self._layerM(r, C, w, h, depth), _aff(at=(0, 0), to=(x0, y0))))

    def front(self, r, dst):
        """The near layer over the people of a layered place (through the camera of its back)."""
        if layered(self.places.get(r["place"])) and getattr(self, "_backC", None) is not None: self.lay_layer(dst, r, self._backC, "near", 1.4)

    def shadow(self, dst, C, x, y, hp, L, side):
        """A soft shadow on the ground at the feet, lying away from the light."""
        spr = self.memo(("shadow", int(hp), round(L["s"], 2)), lambda: _shadow(hp, L["s"])); h, w = spr.shape[:2]
        _lay(dst, spr, _then(C, _aff(at=(w / 2, h / 2), to=(x - side * 0.22 * hp, y))))

    # ---- the people
    def piece(self, person, pose, face, mo, scale, flip, light):
        """One figure as BGRA and its feet, tinted by the light: comicfig composes it, it is kept here."""
        def make():
            import numpy as np
            a, (ax, ay) = _fig().draw(person, pose, face, mo, scale, flip=flip, lib=self.lib); a = np.ascontiguousarray(np.asarray(a, np.uint8)[:, :, [2, 1, 0, 3]])
            if light != "day": a[:, :, :3] = np.clip(a[:, :, :3] * np.float32(TINT[light]), 0, 255).astype(np.uint8)
            return a, (float(ax), float(ay))
        return self.memo(("piece", person, pose, face, mo, round(scale, 2), bool(flip), light), make)

    def figure(self, r, k, j, p, tq, tauq, dur, walking=False, lit=None, beat=None):
        """(BGRA, feet, breath, pose, flip) of one person of row k at the figure's own time tq: its pose (the row's move for the first person), its face (a blink now and then), its mouth on the voice.
        beat = (pose, face, look) its beats hold by now (Job 80): they win over the move's."""
        cf = _fig(); live = cf.alive(tq, 7 * k + j); mv = r.get("move") if j == 0 else ""; face, pose = p["face"], p["pose"]
        if mv: pose = pose_of(mv, tauq, dur, pose); face = FACE_OF.get(mv, face) if face == "calm" else face
        if beat:
            pose = beat[0] or pose; face = beat[1] or face
            if beat[2] in ("left", "right"): face = self.looking(p["person"], face, beat[2])
        if walking and pose in ("stand", "walk1", "walk2"): pose = ("walk1", "walk2")[int(tq * 4) % 2]
        if live.get("blink") and face != "blink" and not getattr(self, "_frozen", False): face = "blink"      # a freeze does not blink (Job 80)
        flip = bool(p.get("flip")) ^ (mv == "turn" and tauq > 0.5 * dur)      # turn: comicfig's move swings, the shot mirrors at half
        args = (p["person"], pose, face, mouth(p["person"], self.clock, tq, self._lines), float(p["scale"]), flip)
        spr, feet = self.piece(*args, "day" if lit else r["light"])
        if lit: spr = self.memo(("lit", *args, r["place"], r["light"], lit[1]), lambda: _lit(spr, lit[0], lit[1]))      # lit once per place, light, side and pose: never in the library art
        return spr, feet, 1.0 if mv == "freeze" else float(live.get("breath") or 1.0), pose, flip

    def going(self, r, j, p, tau, dur):
        """stride() of person j of row r who has a "to": the row's move says how (walk, run, sneak; else walk), the library which in-betweens there are; "flip": it faces where it goes."""
        cf = _fig(); mv = r.get("move") if j == 0 else ""; kind = mv if mv in GOES else "walk"; hp = float(p["scale"]) * PIECE_PX
        has = self.memo(("has", p["person"]), lambda: set(((cf.people(self.lib) or {}).get("poses") or {}).get(p["person"]) or []) if hasattr(cf, "people") else set())
        go = stride(kind, (float(p["at"][0]) * W, float(p["at"][1]) * H), (float(p["to"][0]) * W, float(p["to"][1]) * H), tau, dur, hp, has)
        way0 = float(cf.way(p["person"], "stand", self.lib)) if hasattr(cf, "way") else 1.0
        return dict(go, flip=bool(p.get("flip")) if go["pose"] == "stand" and go["step"] < 0 else (way0 * go["dir"] < 0))

    def plant_px(self, person, pose, spr, feet, flip):
        """(x, y) in the sprite of the foot that carries the weight: the library's "plant" of the piece, else its feet (the anchor)."""
        cf = _fig(); q = cf.plant(person, pose, self.lib) if hasattr(cf, "plant") else None
        if not q: return feet
        h, w = spr.shape[:2]; x = q[0] * (w - 1); return ((w - 1) - x if flip else x, q[1] * (h - 1))

    def goer(self, dst, C, r, k, j, p, tq, go, spr, feet, br, pose, flip, hp, L, side, sq):
        """A person on its way: the drawing laid so that its planted foot stands on go["plant"], its height stretched about that foot (the step's bob, its breath and a beat's squash),
        the body over the foot by go["shear"]; nothing else moves it (no jitter on a foot that carries the weight). Returns the sprite's matrix on the place (dst None: lays nothing)."""
        px, py = self.plant_px(p["person"], pose, spr, feet, flip); x, y = go["plant"]
        if L and dst is not None: self.shadow(dst, C, x, y, hp, L, side)
        Mb = _aff(sy=go["high"] * br * sq, sx=1.0 / sq, shear=go["shear"], at=(px, py), to=(x, y))
        if dst is not None: _lay(dst, spr, _then(C, Mb))
        return Mb

    def looking(self, person, face, look):
        """The face of a person looking left or right: the library's eye drawing "<face>_<look>" when it has one, else the face itself (the nearest), noted once."""
        def faces():
            try: return set((_fig().people(self.lib) or {}).get("faces") or [])
            except Exception: return set()
        got = self.memo(("faces",), faces)
        if f"{face}_{look}" in got: return f"{face}_{look}"
        self._note(f"look {look}: the library has no eye drawing {face}_{look}, the face {face} stands"); return face

    def person(self, dst, C, r, k, j, p, tq, tau, dur, walking=False):
        """One person of row k, laid through the camera (body_of), and what it holds (Job 81): in the hands over the body and under the fingers until it leaves them
        (a slap's hit, or "until"); from then on it stays on the place where it left them, under the body."""
        h = p.get("holds") if isinstance(p.get("holds"), dict) else None
        if not h: return self.body_of(dst, C, r, k, j, p, tq, tau, dur, walking)
        t = self.tau_of(tau); rel = release(r, j, p, dur)
        if rel is not None and t >= rel:
            was = getattr(self, "_tau", None); self._tau = rel
            try: got = self.body_of(None, C, r, k, j, p, tq - (t - rel), rel, dur, walking)      # where the hands were when it left them
            finally: self._tau = was
            self.held(dst, C, r, k, p, got, h); return self.body_of(dst, C, r, k, j, p, tq, tau, dur, walking)
        got = self.body_of(dst, C, r, k, j, p, tq, tau, dur, walking); self.held(dst, C, r, k, p, got, h); self.fingers(dst, C, r, p, got); return got

    def body_of(self, dst, C, r, k, j, p, tq, tau, dur, walking=False):
        """One person of row k, laid through the camera: moved by comicfig.move (the first person, by the row's move), breathing, its line trembling FIG_FPS times a second.
        Returns {"spr", "Mb" (the sprite's matrix on the place, before the camera), "pose", "flip"}; dst None lays nothing (where it would be)."""
        L = self.light_of(r["place"], r["light"]) if r.get("kind") != "map" else None; side = (1.0 if L["from"][0] >= float(p["at"][0]) * W else -1.0) if L else 0.0
        T = self.tau_of(tau); bt = beat_at(r, j, T, dur) if r.get("beats") else None; hp = float(p["scale"]) * PIECE_PX
        lp = self.leaping(r, j, p, T if getattr(self, "_ftau", None) is None else self._ftau, dur) if p.get("by") == "leap" and _xy(p.get("to")) else None      # Job 81: a leap to "to"
        go = self.going(r, j, p, T, dur) if _xy(p.get("to")) and not lp else None
        if go: p = dict(p, flip=go["flip"]); bt = (go["pose"],) + (tuple(bt[1:]) if bt else (None, None, 1.0))
        if lp: p = dict(p, flip=lp["flip"]); bt = (lp["pose"],) + (tuple(bt[1:]) if bt else (None, None, 1.0))
        rq = reach_of(r, dur) if j == 0 and not go and not lp else None
        if rq:      # Job 80: the reach's own drawings: the wind-up, then the end pose; before it the row's pose
            ph = reach(T - rq[0])[1]; bt = ({"windup": "windup", "end": rq[1]}.get(ph) or p["pose"],) + (tuple(bt[1:]) if bt else (None, None, 1.0))
        spr, (ax, ay), br, pose, flip = self.figure(r, k, j, p, tq, tau, dur, walking, (L, side) if L else None, bt[:3] if bt else None); mv = r.get("move") if j == 0 else ""
        out = {"spr": spr, "pose": pose, "flip": flip}
        if go: return dict(out, Mb=self.goer(dst, C, r, k, j, p, tq, go, spr, (ax, ay), br, pose, flip, hp, L, side, bt[3]))
        if lp:      # Job 81: along the way of flight about the body's middle; its shadow on the floor, smaller and lighter with its height
            z, a = shade(lp["high"] / H); sh = self.memo(("pshadow", int(hp)), lambda: _shadow(hp, 0.6)); mid = 0.5 * spr.shape[0] * lp["sy"]
            if dst is not None and a > 0.05: _lay(dst, _faded(sh, a) if a < 0.999 else sh, _then(C, _aff(z=z, at=(sh.shape[1] / 2, sh.shape[0] / 2), to=(lp["x"], lp["gy"]))))
            Mb = _aff(ang=lp["ang"], sx=lp["sx"] / br, sy=lp["sy"] * br * bt[3], at=(ax, ay - (mid if lp["air"] else 0.0)), to=(lp["x"], lp["y"] - (mid if lp["air"] else 0.0)))
            if dst is not None: _lay(dst, spr, _then(C, Mb))
            return dict(out, Mb=Mb)
        cf = _fig(); rq = reach_of(r, dur) if j == 0 else None; m = cf.move(mv, tau, dur) if mv and not (rq and mv in REACHES) else {}; rng = np.random.default_rng(1009 * k + 31 * j + int(round(tq * FIG_FPS)))
        way = (float(cf.way(p["person"], pose, self.lib)) if hasattr(cf, "way") else 1.0) * (-1.0 if flip else 1.0)
        shake = self.shaking(r, T, dur); jit = (lambda a: rng.uniform(-a, a)) if shake else (lambda a: 0.0)      # Job 80: the jitter only for shiver, panic and a hit
        ang, sx, sy, shear, dx, dy = body(m, way, br); dx, dy = dx * hp + jit(1.5), dy * hp + jit(1.5)
        if rq: ang += way * reach(T - rq[0])[0]      # Job 80: a reach turns the body about its feet: back, fast, past and back
        if bt: sy, sx = sy * bt[3], sx / bt[3]
        if mv == "shiver": dx += 0.012 * hp * math.sin(2 * math.pi * 11 * tq)
        x, y = float(p["at"][0]) * W + dx, float(p["at"][1]) * H + dy
        if L and dst is not None: self.shadow(dst, C, x, float(p["at"][1]) * H, hp, L, side)      # on the ground, also under a jump
        Mb = _aff(ang=ang + jit(0.35), sy=sy, sx=sx, shear=shear, at=(ax, ay), to=(x, y))
        if dst is not None: _lay(dst, spr, _then(C, Mb))
        return dict(out, Mb=Mb)

    def leaping(self, r, j, p, tau, dur):
        """leap_at() of person j of row r who goes "by": "leap" to its "to"; "flip": it faces where it flies."""
        cf = _fig(); hp = float(p["scale"]) * PIECE_PX; g = leap_at((float(p["at"][0]) * W, float(p["at"][1]) * H), (float(p["to"][0]) * W, float(p["to"][1]) * H), tau, dur, hp)
        way0 = float(cf.way(p["person"], "stand", self.lib)) if hasattr(cf, "way") else 1.0
        return dict(g, flip=bool(p.get("flip")) if g["d"] == 0 else (way0 * g["d"] < 0))

    # ---- a thing in the hands (Job 81)
    def has_pose(self, person, pose):
        cf = _fig(); return pose in self.memo(("has", person), lambda: set(((cf.people(self.lib) or {}).get("poses") or {}).get(person) or []) if hasattr(cf, "people") else set())

    def hand_px(self, person, pose, spr, flip):
        """(x, y) in the drawn sprite where its hands hold: the library row's one point of "hands", else HANDS by pose (for a drawing that faces right or front)."""
        cf = _fig(); q = cf.hand(person, pose, self.lib) if hasattr(cf, "hand") else None; h, w = spr.shape[:2]
        if q: x, y = float(q[0]), float(q[1]); m = bool(flip)
        else: x, y = HANDS.get(pose, HAND_ELSE); m = bool(flip) ^ ((float(cf.way(person, pose, self.lib)) if hasattr(cf, "way") else 1.0) < 0)
        return ((1 - x) if m else x) * (w - 1), y * (h - 1)

    def head_px(self, person, pose, spr, flip):
        """(x, y, r) of the head in the drawn sprite (the library row's "head"; else the middle top), its r a little larger: what a held thing never covers."""
        cf = _fig(); q = cf.head(person, pose, self.lib) if hasattr(cf, "head") else None; x, y, rr = (float(v) for v in (q or HEAD_ELSE)); h, w = spr.shape[:2]
        return ((1 - x) if flip else x) * (w - 1), y * (h - 1), 1.15 * rr * h

    def held_box(self, p, got, h, tw, th):
        """(x0, y0) in the drawn sprite of the held thing (tw x th): one edge on the hands, over the body (toward the head's side), never over or behind the head:
        it goes to the other side of the hands when it would cover the head, below the head when both would."""
        spr = got["spr"]; hx, hy = self.hand_px(p["person"], got["pose"], spr, got["flip"]); cx, cy, rr = self.head_px(p["person"], got["pose"], spr, got["flip"])
        hits = lambda x0, y0: math.hypot(min(max(cx, x0), x0 + tw) - cx, min(max(cy, y0), y0 + th) - cy) < rr      # the box comes nearer the head's middle than its circle (a little larger)
        inner = hx - tw if hx > cx else hx; outer = hx if hx > cx else hx - tw
        for y0 in (hy - th / 2, hy, hy - th):      # the hands at the middle of its side, at its top corner, at its bottom corner: always on its edge
            for x0 in (inner, outer, hx - tw / 2):
                if not hits(x0, y0) and not (x0 == hx - tw / 2 and y0 == hy - th / 2): return x0, y0, (hx, hy), (cx, cy, rr)
        return inner, cy + rr + 2, (hx, hy), (cx, cy, rr)

    def held(self, dst, C, r, k, p, got, h):
        """The held thing (holds: what, text, scale) laid with the body's own matrix: it follows every move of the body; its text writes itself as the line is spoken."""
        spr = got["spr"]; th = max(8, int(round(HELD_H * spr.shape[0] * float(h.get("scale") or 1.0)))); T = self.thing_sprite(str(h.get("what") or ""), r["light"], th)
        txt = str(h.get("text") or "").strip()
        if txt: T = self.labelled(T, txt, n=int(round(len(re.sub(r"\s", "", txt)) * self.spoken(r, k, self.tau_of(0.0)))))
        tw, th = T.shape[1], T.shape[0]; x0, y0, hand, head = self.held_box(p, got, h, tw, th); M = _then(got["Mb"], _aff(at=(0, 0), to=(x0, y0)))
        pt = lambda x, y: tuple((np.float32(_then(C, got["Mb"])) @ np.float32([x, y, 1])).tolist())
        self.last_held = {"quad": [pt(x0, y0), pt(x0 + tw, y0), pt(x0 + tw, y0 + th), pt(x0, y0 + th)], "hand": pt(*hand), "head": (pt(head[0], head[1]), head[2] * float(np.sqrt(abs(np.linalg.det(np.float32(_then(C, got["Mb"]))[:, :2])))))}
        if dst is not None: _lay(dst, T, _then(C, M))

    def fingers(self, dst, C, r, p, got):
        """The library's "<pose>_fingers" of the person, laid over the held thing with the body's matrix; without it the thing lies over the body."""
        q = f"{got['pose']}_fingers"
        if dst is None or not self.has_pose(p["person"], q): return
        spr, _feet = self.piece(p["person"], q, "calm", "shut", float(p["scale"]), got["flip"], r["light"]); _lay(dst, spr, _then(C, got["Mb"]))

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
        if th.get("path") and at is None: return self.actor(dst, C, r, th, tau, dur, size)
        ls = loop_state(th.get("loop"), tau, dur); spr = self.state_sprite(_name(th.get("what")), ls, r["light"], 320) if ls else self.thing_sprite(str(th.get("what") or ""), r["light"])
        if label: spr = self.labelled(spr, label)
        x, y = at or (float(th["at"][0]) * W, float(th["at"][1]) * H); st = self.motion(th.get("motion") or "still", tau, dur)
        if st.get("flip"): spr = self.memo(("other", id(spr)), lambda: _other(spr))      # what it becomes: the same shape in another colour
        h, w = spr.shape[:2]; z = size * st["z"]; hit = hit_at(r, dur)
        if hit is not None and at is None:      # Job 80: the thing hit gives way after the hold, away from who hit it, and comes back
            g = give(tau - hit); who = r.get("who") or []; away = 1.0 if not who or x >= float(who[0]["at"][0]) * W else -1.0
            st = dict(st, dx=st["dx"] + away * 0.03 * g, sx=st["sx"] * (1 - 0.25 * g), sy=st["sy"] * (1 + 0.2 * g), ang=st["ang"] + away * 12 * g)
        if st["a"] > 0.01: _lay(dst, spr if st["a"] >= 0.999 else _faded(spr, st["a"]), _then(C, _aff(z=z, ang=st["ang"], sx=st["sx"], sy=st["sy"], at=(w / 2, h / 2), to=(x + st["dx"] * W, y + st["dy"] * H))))
        for dx, dy, q, ang, a in st.get("bits") or []:
            if a > 0.01: _lay(dst, _faded(spr, a), _then(C, _aff(z=size * q, ang=ang, at=(w / 2, h / 2), to=(x + dx * W, y + dy * H))))

    def motion(self, kind, tau, dur): return thing_motion(kind, tau, dur)

    def props(self, dst, C, r, k, tau, dur):
        """The row's props (Job 80), each on its place at its scale, through the camera: a paper or sign with "text" writes itself letter by letter as the row's line is spoken."""
        for q in (r.get("props") or [])[:PROPS_MOST]:
            if not isinstance(q, dict) or not _xy(q.get("at")): continue
            hpx = max(8, int(round(320 * float(q.get("scale") or 1.0)))); st, since = prop_state(q, tau, dur)
            spr = self.state_sprite(_name(q.get("what")), st, r["light"], hpx) if st else self.thing_sprite(str(q.get("what") or ""), r["light"], hpx)
            txt = str(q.get("text") or "").strip()
            if txt:
                n = int(round(len(re.sub(r"\s", "", txt)) * self.spoken(r, k, tau)))
                if n: spr = self.labelled(spr, txt, n=n)
            z = 1.0 + POP * math.sin(math.pi * since / POP_S) if since is not None and 0 <= since < POP_S else 1.0      # Job 81: a small pop when it changes its drawing
            h, w = spr.shape[:2]; _lay(dst, spr, _then(C, _aff(z=z, at=(w / 2, h - 1), to=(float(q["at"][0]) * W, float(q["at"][1]) * H))))

    def spoken(self, r, k, tau):
        """The share (0 to 1) of the words of row k's line that have begun by its second tau."""
        ln = (self.clock.get("lines") or [])[int(r["line"])]; ws = (self.clock.get("words") or [])[int(ln["first"]):int(ln["last"]) + 1]; t = self.starts[k] / self.fps + tau
        return sum(1 for w in ws if float(w["t0"]) <= t) / len(ws) if ws else 1.0

    def state_sprite(self, what, state, light, h):
        """The picture of a thing in one of its states: things/<what>_<state>.png in the library folder (else its plain picture, noted once)."""
        import os
        name = f"{re.sub(r'[^A-Za-z0-9_-]', '', str(what))}_{re.sub(r'[^A-Za-z0-9_-]', '', str(state))}.png"
        if os.path.isfile(os.path.join(str(self.lib or ""), "things", name)): return self.thing_sprite(name, light, h)
        self._note(f"thing {what}: no picture things/{name}, its plain picture stands in"); return self.thing_sprite(str(what), light, h)

    def actor(self, dst, C, r, th, tau, dur, size=1.0):
        """A thing with a life of its own (Job 80): its state's picture on its path (path_at), standing on its xy, turned and stretched along its way, its soft shadow on the floor."""
        g = path_at(th["path"], tau, dur)
        if g is None: return
        hpx = 320 * float(th.get("scale") or 1.0) * size; spr = self.state_sprite(th.get("what") or "", loop_state(th.get("loop"), tau, dur) or g["state"], r["light"], int(round(hpx)))      # Job 81: a loop swaps two drawings
        if g["dir"] < 0: spr = self.memo(("mirror", id(spr)), lambda: np.ascontiguousarray(spr[:, ::-1]))
        h, w = spr.shape[:2]; x, y, fy = g["x"] * W, g["y"] * H, g["ground"] * H; land = landing(th["path"], tau, dur)
        z, a = shade(g["high"]); sh = self.memo(("tshadow", w), lambda: _shadow(w / 0.7, 0.6))
        if a > 0.05: _lay(dst, _faded(sh, a) if a < 0.999 else sh, _then(C, _aff(z=z, at=(sh.shape[1] / 2, sh.shape[0] / 2), to=(x, fy))))
        sy, sx = g["sy"] * land, g["sx"] / land
        _lay(dst, spr, _then(C, _aff(ang=g["ang"], sx=sx, sy=sy, at=(w / 2, h - 1), to=(x, y))))

    def labelled(self, spr, s, cy=0.5, n=None, box=None):
        """spr with the text s written on it (Job 81): broken at spaces into at most TEXT_LINES lines, at the largest size that fits its box with TEXT_MARGIN all round, never cut;
        n = the letters written so far (letter by letter over all lines, each line where it stands with all its letters); box = (x0, y0, x1, y1) shares, else a band about cy."""
        def make():
            out = spr.copy(); h, w = out.shape[:2]; bx = box or (0.0, max(0.0, cy - 0.3), 1.0, min(1.0, cy + 0.3))
            x0, y0, x1, y1 = bx[0] * w, bx[1] * h, bx[2] * w, bx[3] * h; lines, px = text_layout(s.upper(), x1 - x0, y1 - y0)
            if px < 4: return out
            from PIL import Image, ImageDraw
            from whatifs import drawn as DR
            f = DR.font(px); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); left = n if n is not None else 10 ** 9; lh = int(round(px * TEXT_LEAD))
            top = (y0 + y1) / 2 - lh * len(lines) / 2
            for i, ln in enumerate(lines):
                if left <= 0: break
                got = ""
                for ch in ln:
                    if left <= 0: break
                    got += ch; left -= 0 if ch == " " else 1
                bb = f.getbbox(ln); lw = bb[2] - bb[0]; dr.text(((x0 + x1) / 2 - lw / 2 - bb[0], top + i * lh), got, font=f, fill=(20, 20, 20, 255), stroke_width=max(1, px // 14), stroke_fill=(250, 250, 245, 255))
            _lay3(out, np.asarray(im)[:, :, [2, 1, 0, 3]].copy(), 0, 0); return out
        return self.memo(("label", id(spr), s, cy, n, box), make)

    # ---- the kinds: what each draws on its place
    def k_pair(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); self.thing(dst, C, r, tau, dur); self.people(dst, C, r, k, tq, tauq, dur)

    def k_face(self, dst, C, r, k, tq, tauq, tau, dur):
        who = r.get("who") or []
        if not who or not _xy(r.get("focus")):
            self.back(r, _then(C, _aff(z=1.9, at=(W / 2, H * 0.45), to=(W / 2, H / 2))), dst); self.vignette(dst)
            if not who: return
        p = who[0]; bt = beat_at(r, 0, self.tau_of(tauq), dur) if r.get("beats") else None
        spr, (ax, ay), live, pose, flip = self.figure(r, k, 0, p, tq, tauq, dur, beat=bt[:3] if bt else None); h = spr.shape[0]; z = 0.8 * H / (0.42 * h)
        x = min(0.68, max(0.32, float(p["at"][0]))) * W; sy, sx = (live * bt[3], (2.0 - live) / bt[3]) if bt else (live, 2.0 - live)
        M = _aff(z=z, sy=sy, sx=sx, at=(ax, 0.2 * h), to=(x, 0.52 * H))
        if _xy(r.get("focus")):      # Job 81: the place behind the face shifted and cropped so that what he sees stays in the picture beside the head, on the side he looks to
            cx, cy, rr = self.head_px(p["person"], pose, spr, flip); hc = np.float32(M) @ np.float32([cx, cy, 1]); hr = rr * z * max(sx, sy)
            look = bt[2] if bt and bt[2] in ("left", "right") else None
            s0 = (1.0 if look == "right" else -1.0) if look else ((float(_fig().way(p["person"], pose, self.lib)) if hasattr(_fig(), "way") else 1.0) * (-1.0 if flip else 1.0))
            F = face_focus(r["focus"], (float(hc[0]), float(hc[1]), hr), s0); self.last_focus = F
            self.back(r, _then(C, F["M"]), dst); self.vignette(dst)
        _lay(dst, spr, _then(C, M))

    def k_hand(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); th = r.get("thing"); goal = (0.62 * W, 0.5 * H)
        if th: self.thing(dst, C, r, tau, dur, size=1.9, at=goal)
        reach = 0.85 + 0.15 * _eo(min(1.0, tau / 0.5)); hand = self.hand_sprite(r["light"]); h, w = hand.shape[:2]
        _lay(dst, hand, _then(C, _aff(z=1.6, ang=-28, at=(w * 0.5, h), to=(goal[0] - 0.17 * W * reach, H + 40 - 0.42 * H * reach))))

    def k_crowd(self, dst, C, r, k, tq, tauq, tau, dur):
        self.back(r, C, dst); many = self.memo(("crowd", k), lambda: [(np.ascontiguousarray(np.asarray(a, np.uint8)[:, :, [2, 1, 0, 3]]), (float(ax), float(ay))) for a, (ax, ay) in _fig().crowd(15, 11 * k + 3, self.lib)])
        L = self.light_of(r["place"], r["light"])
        for j, (spr, (ax, ay)) in enumerate(many):
            row, i = (0, j) if j < 6 else (1, j - 6) if j < 11 else (2, j - 11); n = (6, 5, 4)[row]; z = (0.55, 0.75, 1.0)[row] * PIECE_PX * 0.6 / max(1, spr.shape[0])
            x = (i + 0.5 + 0.3 * (row % 2)) / n * W; y = (0.62, 0.78, 0.97)[row] * H + 6 * math.sin(2 * math.pi * 2 * tq + j)
            if L:      # a place in layers lights the crowd too: tinted, lit on the light's side, a shadow at the feet
                side = 1.0 if L["from"][0] >= x else -1.0; spr = self.memo(("crowdlit", k, j, r["place"], r["light"], side), lambda: _lit(spr, L, side)); self.shadow(dst, C, x, (0.62, 0.78, 0.97)[row] * H, z * spr.shape[0], L, side)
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
        form = "phone" if "phone" in what else "news" if re.search(r"news|paper", what) else "sign"; spr = self.labelled(self.sign_sprite(form, r["light"]), s, box=SIGN_BOX[form]); h, w = spr.shape[:2]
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

    def k_picture(self, dst, C, r, k, tq, tauq, tau, dur):
        """The whole drawn picture places["pic:k"], large, the camera moving over it; no figure laid on it. Missing: a flat colour, noted."""
        import os, cv2
        def make():
            p = self.places.get(f"pic:{k}"); im = cv2.imread(p) if isinstance(p, str) and os.path.isfile(p) else None
            if im is None: self._note(f"pic:{k}: no picture for row {k}, drawn as a flat colour"); return None
            f = max(W / im.shape[1], H / im.shape[0]) * 1.12; return cv2.resize(im, (round(im.shape[1] * f), round(im.shape[0] * f)), interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_LINEAR)
        im = self.memo(("pic", k), make)
        if im is None: dst[:] = FLAT; return
        h, w = im.shape[:2]; M = _then(C, np.float32([[1, 0, (W - w) / 2], [0, 1, (H - h) / 2]]))
        cv2.warpAffine(im, M, (W, H), dst=dst, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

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
    def camera(self, r, tau, dur):
        """The camera of a shot at its second tau, 2x3 over the whole frame: snap in, whip, follow, pull out, jolt, slow drift; each also drifts a little the whole shot long."""
        z, ox, oy, ang = 1.0 + 0.025 * tau / max(0.5, dur), 0.0, 0.0, 0.0; cam = r.get("camera") or "drift"
        if cam == "snap": z = 1.0 + 0.2 * _back(min(1.0, tau / 0.25), 2.4) + 0.02 * tau / max(0.5, dur)
        elif cam == "whip": u = _eo(min(1.0, tau / 0.24), 4); ox = 0.65 * W * (1 - u); ang = 2.5 * (1 - u); z += 0.06
        elif cam == "follow": d = self.lead(r, tau, dur); z += 0.12; m = (z - 1.0) * W / 2; ox = max(-m, min(m, -0.8 * d))      # Job 80: never past the edge of the place (it showed its mirror)
        elif cam == "pull": z = 1.0 + 0.4 * (1 - _eo(min(1.0, tau / 0.4), 3)) + 0.02 * tau / max(0.5, dur)
        elif cam == "jolt":
            t0 = jolt_at(r, dur)      # Job 81: the jolt belongs to the hit of a reach or to a landing; without either as before
            q = _ring(tau, 6.0, 6.0) + 0.6 * _ring(tau - 0.45 * dur, 6.0, 7.0) if t0 is None else 1.4 * _ring(tau - t0, 6.0, 6.0); ox, oy, ang = 40 * q, 24 * q, 1.6 * q; z += 0.05
        elif cam == "drift": z = 1.0 + 0.07 * tau / max(0.5, dur); ox = -0.03 * W * tau / max(0.5, dur)
        return _aff(z=z, ang=ang, at=(W / 2, H / 2), to=(W / 2 + ox, H / 2 + oy))

    def lead(self, r, tau, dur):
        """How far the first person has walked by now, in pixels (what the follow camera keeps up with)."""
        who = r.get("who") or []
        if not who: return 0.0
        p = who[0]
        if _xy(p.get("to")):      # Job 80: the follow camera keeps up with where the body is, not with a dx the walk never had
            hp = float(p["scale"]) * PIECE_PX; g = stride(r.get("move"), (float(p["at"][0]) * W, float(p["at"][1]) * H), (float(p["to"][0]) * W, float(p["to"][1]) * H), tau, dur, hp)
            return g["plant"][0] - float(p["at"][0]) * W + g["shear"] * hp
        m = _fig().move(r.get("move") or "freeze", tau, dur); return float(m.get("dx") or 0.0) * float(p["scale"]) * PIECE_PX

    def border(self, dst, nq):
        """The panel's ink line round the picture, a little off true; drawn anew FIG_FPS times a second while the shot shakes (shiver, panic, a hit), else it stands (Job 80)."""
        import cv2
        rng = np.random.default_rng(nq if getattr(self, "_shake", False) else 0); j = lambda: rng.uniform(-3.0, 3.0); m = 22      # Job 80: it trembles only while something shakes
        pts = np.int32([[m + j(), m + j()], [W / 2 + j(), m + j()], [W - m + j(), m + j()], [W - m + j(), H / 2 + j()], [W - m + j(), H - m + j()], [W / 2 + j(), H - m + j()], [m + j(), H - m + j()], [m + j(), H / 2 + j()]])
        cv2.polylines(dst, [pts], True, (25, 25, 25), 7, cv2.LINE_AA)

    def frame(self, n):
        """Frame n of the film, BGR uint8 (H, W, 3)."""
        import bisect, numpy as np
        k = max(0, bisect.bisect_right(self.starts, n) - 1); a, b = self.sp[k]; r = self.rows[k]; dur = (b - a) / self.fps; tau = (n - a) / self.fps; self._tau = tau
        fz = freeze_from(r, dur); self._frozen = fz is not None and tau >= fz; self._shake = self.shaking(r, tau, dur)
        if self._frozen: n = a + math.floor(fz * self.fps + 1e-9); tau = (n - a) / self.fps      # Job 80: from its beat on a freeze holds the frame it froze on (beats still play: they are named)
        self._ftau = tau if self._frozen else None      # Job 81: a leap stops where the freeze froze it
        nq = math.floor(n * FIG_FPS / self.fps); tq = nq / FIG_FPS; tauq = max(0.0, tq - a / self.fps)
        dst = np.empty((H, W, 3), np.uint8); C = self.camera(r, tau, dur); self._backC = None
        {"pair": self.k_pair, "face": self.k_face, "hand": self.k_hand, "crowd": self.k_crowd, "walk": self.k_walk, "map": self.k_map, "count": self.k_count, "split": self.k_split,
         "word": self.k_word, "sign": self.k_sign, "thought": self.k_thought, "picture": self.k_picture}[r["kind"]](dst, C, r, k, tq, tauq, tau, dur)
        if r.get("props") and r["kind"] != "picture": self.props(dst, C, r, k, tau, dur)
        if r["kind"] in ("pair", "hand", "crowd", "walk", "split", "thought"): self.front(r, dst)
        if r["kind"] not in ("word", "sign", "count"): self.words(dst, r, tau)
        self.border(dst, nq)
        return dst


# ------------------------------------------------------------------ movement
POSES = {"walk": ("walk1", "walk2"), "run": ("run", "walk2"), "point": "point", "hug": "hug", "fall": "fall", "hide": "crouch", "grab": ("reach", 0.4, "grab"), "lift": ("crouch", 0.35, "lift"),
         "throw": ("reach", 0.5, "throw"), "jump": ("crouch", 0.15, "jump", 0.85, "stand"), "sneak": "sneak", "panic": "panic", "celebrate": ("crouch", 0.28, "celebrate", 0.72, "stand")}      # a move's poses when comicfig has no pose_at: a cycle, or poses that follow each other at shares of the shot
FACE_OF = {"laugh": "laugh", "freeze": "surprised", "shiver": "scared", "hide": "scared", "fall": "surprised", "sneak": "sly", "panic": "scared", "celebrate": "happy"}      # a calm face takes the move's own

def pose_of(mv, t, dur, pose="stand"):
    """The pose of a figure doing move mv at its second t of dur: comicfig.pose_at where it has one, else POSES."""
    cf = _fig()
    if hasattr(cf, "pose_at"): return cf.pose_at(mv, t, dur) or pose
    q = POSES.get(mv)
    if q is None: return pose
    if isinstance(q, str): return q
    if len(q) == 2: return q[int(t * (8 if mv == "run" else 4)) % 2]
    u, out = t / max(1e-6, dur), q[0]
    for k in range(1, len(q), 2):
        if u >= q[k]: out = q[k + 1]
    return out

def thing_motion(kind, t, dur):
    """Where a thing is at its second t (storystage.MOVES read as the law): {"dx", "dy" (shares of the frame), "z", "ang", "sx", "sy", "a", "flip", "bits"}. Quick: it arrives with a jump and settles; even "still" breathes."""
    o = {"dx": 0.0, "dy": 0.0, "z": 1.0 + 0.012 * math.sin(2 * math.pi * 0.9 * t), "ang": 1.2 * math.sin(2 * math.pi * 0.7 * t), "sx": 1.0, "sy": 1.0, "a": 1.0}
    sq = lambda k, amt=0.18: o.update(sx=1 + amt * _ring(k, 4.5, 6.0), sy=1 - amt * _ring(k, 4.5, 6.0))
    if kind == "comes": T = 0.5; u = min(1.0, t / T); o["dx"] = -0.75 * (1 - _back(u, 2.4)); o["dy"] = -0.14 * math.sin(math.pi * u) if u < 1 else 0.0; sq(t - T)
    elif kind == "goes": T = 0.55; u = min(1.0, t / T); o["dx"] = 0.04 * math.sin(math.pi * min(1.0, u / 0.3)) if u < 0.3 else 0.95 * ((u - 0.3) / 0.7) ** 3; o["a"] = 0.0 if t > T else 1.0
    elif kind == "flies": T = min(0.9, 0.6 * dur); u = min(1.0, t / T); o.update(dx=0.55 * u, dy=-0.4 * 4 * u * (1 - u) - 0.3 * u * u, ang=360 * u, a=0.0 if t >= T else 1.0)
    elif kind == "drops": T = 0.34; u = min(1.0, t / T); o["dy"] = -0.75 * (1 - u * u) - 0.03 * abs(_ring(t - T, 3.0, 6.0)) * (t > T); o["sy"] = 1.25 if u < 1 else 1.0; o["sx"] = 0.85 if u < 1 else 1.0; sq(t - T, 0.3) if t > T else None
    elif kind == "leans": o["ang"] = 18 * _back(min(1.0, t / 0.6), 2.0) + 1.5 * math.sin(2 * math.pi * 0.6 * t)
    elif kind == "nods": c = (t % 1.4) / 0.7; o["ang"] = (10 if c < 1 else 6) * math.sin(math.pi * (c % 1)) if c < 2 else 0.0; o["dy"] = 0.01 * math.sin(math.pi * (c % 1))
    elif kind == "hops": c = t % 0.44; o["dy"] = -0.09 * math.sin(math.pi * c / 0.44); sq(c - 0.44 if c > 0.4 else c, 0.2)
    elif kind == "shakes": o["dx"] = (0.02 * math.exp(-1.2 * t) + 0.004) * math.sin(2 * math.pi * 17 * t); o["ang"] = 5 * math.exp(-1.2 * t) * math.sin(2 * math.pi * 13 * t) + 1.0 * math.sin(2 * math.pi * 9 * t)
    elif kind == "becomes": h = 0.5 * min(dur, 1.0); sq(t - h, 0.35) if t > h else None; o["flip"] = t > h; o["z"] *= 1 + 0.2 * math.exp(-30 * (t - h) ** 2)
    elif kind == "blows": T = min(1.2, 0.8 * dur); u = min(1.0, t / T); step = min(3, int(u * 3)) + _eo((u * 3) % 1) if u < 1 else 3; o["z"] = 1 + 0.25 * step; o["a"] = 0.0 if t > T else 1.0
    elif kind == "bursts": T = 0.07
    if kind in ("bursts", "blows") and t > (0.07 if kind == "bursts" else min(1.2, 0.8 * dur)):
        u = min(1.0, (t - (0.07 if kind == "bursts" else min(1.2, 0.8 * dur))) / 0.6); o["a"] = 0.0
        o["bits"] = [(0.35 * _eo(u) * math.cos(a), 0.35 * _eo(u) * math.sin(a) + 0.2 * u * u, 0.2, 400 * u, 1 - u) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    elif kind == "bursts": o["z"] = 1.15
    elif kind == "drains": T = min(1.9, dur); u = min(1.0, t / T); o.update(z=max(0.0, 1 - u * u), ang=720 * u, a=0.0 if u >= 1 else 1.0)
    elif kind == "covers": o["z"] = 1 + 9 * _eo(min(1.0, t / 0.5), 3)
    return o

def stands(frames, fps=30, change=0.002, grey=8):
    """The longest stretch, in seconds, over which no frame differs visibly from the stretch's first one (more than `change` of the pixels by more than `grey` levels, at a width of 480)."""
    import cv2
    ref, run, most, n = None, 0, 0, 0
    for f in frames:
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (480, 270), interpolation=cv2.INTER_AREA).astype(np.int16)
        if ref is None or float((np.abs(g - ref) > grey).mean()) > change: ref, run = g, 1
        else: run += 1
        most = max(most, run); n += 1
    return (most - 1) / fps if n else 0.0

# ------------------------------------------------------------------ the film, fast
PROCS = 4                       # scenes drawn at a time, each in its own process
VERSION = "81.1"                # a scene drawn by another version of this file is drawn again
LAST = {"drawn": [], "kept": [], "notes": []}      # what the last film() did: the scenes it drew, the scenes it found made, what it noted

def _pool():
    import concurrent.futures as cf, multiprocessing as mp
    return cf.ProcessPoolExecutor, (mp.get_context("fork") if "fork" in mp.get_all_start_methods() else None)

def _Pool(max_workers=None, mp_context=None):
    P, ctx = _pool(); return P(max_workers=max_workers, mp_context=mp_context or ctx)

def _after_scene(i): pass       # called after each scene drawn in this process (a test stops the run here)

def scenes(rows):
    """[[row indices]]: the rows in a row with one place."""
    out = []
    for i, r in enumerate(rows):
        if out and rows[out[-1][-1]].get("place") == r.get("place"): out[-1].append(i)
        else: out.append([i])
    return out

def _code(fps):
    from whatifs.setfilm import CODE
    c = list(CODE); c[c.index("-r") + 1] = f"{fps:g}"; return c

def _key(rows, g, sp, clock, places, lib, fps):
    """What a scene is drawn from; the same key = the same pictures."""
    import hashlib, json, os
    from whatifs import truecolour as TC
    a, b = sp[g[0]][0] / fps, sp[g[-1]][1] / fps; ws = [w for w in clock.get("words") or [] if w["t1"] > a and w["t0"] < b]
    used = sorted({str(rows[i].get("place")) for i in g})
    stamp = lambda f: [f, *((os.path.getsize(f), int(os.path.getmtime(f))) if isinstance(f, str) and os.path.isfile(f) else ())]
    pl = {n: ({k: (stamp(v) if k in ("far", "mid", "near", "file") else {a: stamp(b) for a, b in v.items()} if k == "states" and isinstance(v, dict) else v) for k, v in places[n].items()} if isinstance(places.get(n), dict) else stamp(places.get(n))) for n in used}
    whose = [ln.get("who") for ln in clock.get("lines") or []]
    d = {"v": VERSION, "rows": [rows[i] for i in g], "frames": [sp[i] for i in g], "words": ws, "who": whose, "places": pl, "lib": str(lib), "fps": fps, "look": TC.CODED}
    return hashlib.md5(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:12]

def _draw_scene(job):
    """One scene as its own file, in the one shape all film pieces have (setfilm.CODE): written beside, then put in its place, so a killed run leaves no half scene."""
    import os, subprocess
    from whatifs import truecolour as TC
    i, rows, places, clock, lib, fps, a, b, path = job; notes = []; st = Stage(rows, places, clock, lib, fps, notes); tmp = path + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps:g}", "-i", "-", "-vf", TC.CODED, *_code(fps), tmp], stdin=subprocess.PIPE)
    try:
        for n in range(a, b): p.stdin.write(st.frame(n).tobytes())
    finally:
        p.stdin.close(); bad = p.wait()
    if bad: raise RuntimeError(f"scene {i} could not be written")
    os.replace(tmp, path); return i, notes

def film(rows, places, clock, out, lib, fps=30, procs=None, notes=None):
    """The film without sound: every scene (the rows in a row with one place) drawn as its own file, PROCS at a time, then joined without coding again. A scene whose file is there and whose rows are
    unchanged is not drawn again, so a later run goes on where one stopped. Its length is the clock's end, to the frame. Returns the path of the mp4."""
    import os, subprocess
    procs = PROCS if procs is None else procs; notes = notes if notes is not None else []; sp = spans(rows, clock, fps); parts = out + ".scenes"; os.makedirs(parts, exist_ok=True)
    jobs, kept = [], []
    for n, g in enumerate(scenes(rows)):
        path = os.path.join(parts, f"scene{n:03d}_{_key(rows, g, sp, clock, places, lib, fps)}.mp4")
        (kept.append(n) if os.path.isfile(path) else jobs.append((n, rows, places, clock, lib, fps, sp[g[0]][0], sp[g[-1]][1], path)))
    names = {os.path.basename(j[-1]) for j in jobs} | {n for n in os.listdir(parts) if any(n.startswith(f"scene{k:03d}_") for k in kept)}
    for n in os.listdir(parts):
        if n not in names: os.remove(os.path.join(parts, n))      # what earlier rows drew, and half scenes
    LAST.update(drawn=[], kept=kept, notes=notes)
    if jobs and procs > 1 and len(jobs) > 1:
        with _Pool(max_workers=min(procs, PROCS, len(jobs))) as pool:
            for i, ns in pool.map(_draw_scene, jobs): LAST["drawn"].append(i); notes += [x for x in ns if x not in notes]
    else:
        for j in jobs:
            i, ns = _draw_scene(j); LAST["drawn"].append(i); notes += [x for x in ns if x not in notes]; _after_scene(i)
    files = sorted(os.path.join(parts, n) for n in os.listdir(parts) if n.endswith(".mp4") and not n.endswith(".part.mp4"))
    lst = out + ".list.txt"
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-an", "-movflags", "+faststart", out], check=True, timeout=900)
    return out

def read(path):
    """The frames of a made film, one by one (BGR)."""
    import cv2
    cap = cv2.VideoCapture(path)
    try:
        while True:
            ok, f = cap.read()
            if not ok: return
            yield f
    finally: cap.release()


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

def _other(spr):
    import cv2
    out = spr.copy(); hsv = cv2.cvtColor(np.ascontiguousarray(out[:, :, :3]), cv2.COLOR_BGR2HSV); hsv[:, :, 0] = (hsv[:, :, 0].astype(np.int16) + 70) % 180; out[:, :, :3] = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR); return out

def _hex(c):
    """BGR float32 of "#rrggbb"."""
    if not (isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c)): raise ValueError(c)
    return np.float32([int(c[5:7], 16), int(c[3:5], 16), int(c[1:3], 16)])

def _lit(spr, L, side):
    """A figure (BGRA) in a place's light: tinted toward its dark, brighter and glowing on the side of the light (side +1: the light is to the right)."""
    a = spr.astype(np.float32); w = a.shape[1]; k = 0.65 * L["s"]; ramp = np.clip(2 * np.linspace(0.0, 1.0, w, dtype=np.float32) - 1, 0, 1)      # Job 81: the glow on the lit half only
    ramp = (ramp if side > 0 else ramp[::-1])[None, :, None] ** 1.5
    rgb = a[:, :, :3] * (1 - k) + L["dark"] * k; rgb = rgb * (1 + 0.9 * k * ramp) + L["glow"] * (0.35 * k * ramp)
    ink = np.clip((a[:, :, :3].max(axis=2, keepdims=True) - INK) / INK_SOFT, 0, 1)      # Job 81: the ink stays ink (darker than INK: its own value), softly up to INK + INK_SOFT
    rgb = a[:, :, :3] * (1 - ink) + np.clip(rgb, 0, 255) * ink
    out = spr.copy(); out[:, :, :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8); return out

INK, INK_SOFT = 60.0, 40.0

def _shadow(hp, strength):
    """A soft dark ellipse (BGRA) of a figure so many pixels high."""
    import cv2
    w, h = max(8, int(0.7 * hp)), max(4, int(0.12 * hp)); a = np.zeros((h, w, 4), np.uint8)
    cv2.ellipse(a, (w // 2, h // 2), (int(0.4 * w), int(0.3 * h)), 0, 0, 360, (0, 0, 0, int(200 * min(1.0, 0.4 + 0.6 * strength))), -1, cv2.LINE_AA)
    return cv2.GaussianBlur(a, (0, 0), max(1.0, 0.05 * w))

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


# ------------------------------------------------------------------ the proof and the time: a made-up film of a man and a kettle
POSE_NAMES = ("stand", "walk1", "walk2", "run", "sit", "point", "reach", "grab", "lift", "throw", "fall", "jump", "hug", "crouch", "sneak", "panic", "celebrate",
              "walk3", "walk4", "sneak2", "run2", "windup", "hit", "hold", "dive")      # Job 80, Job 81: comicfig.POSES
FACE_NAMES = ("calm", "happy", "laugh", "surprised", "sad", "angry", "scared", "sly", "blink")
_LIMBS = {"stand": (12, 12, 6, 6), "walk1": (35, -25, 25, -20), "walk2": (-25, 35, -20, 25), "run": (75, -60, 45, -40), "sit": (25, 25, 85, 80), "point": (95, 12, 6, 6), "reach": (140, 15, 8, 6),
          "grab": (115, 105, 8, 8), "lift": (170, 170, 15, 15), "throw": (165, -45, 20, -15), "fall": (110, 100, 35, 30), "jump": (150, 150, 30, 30), "hug": (85, 80, 6, 6), "crouch": (40, 40, 65, 60),
          "sneak": (70, 40, 55, 50), "panic": (160, 150, 25, -20), "celebrate": (175, 170, 20, 20),
          "walk3": (12, -2, 2, 32), "walk4": (-2, 12, 32, 2), "sneak2": (45, 70, 30, 75), "run2": (40, 25, -25, 70), "windup": (170, 20, 8, 12), "hit": (110, 10, 14, 6), "hold": (70, 25, 6, 6), "dive": (165, 150, 25, 40)}      # right arm, left arm, right leg, left leg: degrees out from hanging straight down, of the demo's plain figures

def demo_library(folder, people=(("hero", (60, 70, 210)), ("dog", (60, 100, 140)), ("man", (170, 120, 60)), ("girl", (150, 60, 170)))):
    """A library folder after the interface, drawn by code: plain coloured whole-body figures with a blank round head, and square faces. For the demo and the time: the real folder holds no art."""
    import json, os, cv2
    os.makedirs(folder, exist_ok=True); pieces, faces = [], []
    for name, col in people:
        for pose in POSE_NAMES:
            h, w = 900, 600; a = np.zeros((h, w, 4), np.uint8); c = (*col, 255); ink = (25, 25, 25, 255); hx, hy, r = w // 2, 150, 95; sh, hip = (w // 2, 290), (w // 2, 560)
            ar, al, lr, ll = _LIMBS[pose]; L = 0.7 if pose in ("crouch", "sneak") else 1.0
            end = lambda o, ang, side, n: (int(o[0] + side * n * math.sin(math.radians(ang))), int(o[1] + n * math.cos(math.radians(ang))))
            foot = [end((hip[0] + side * 40, hip[1]), ang, side, 320 * L) for ang, side in ((lr, 1), (ll, -1))]; low = max(foot, key=lambda q: (q[1], q[0]))      # the lower foot carries the weight
            for lw, cc in ((40, ink), (28, c)):
                for o, ang, side, n in ((hip, lr, 1, 320 * L), (hip, ll, -1, 320 * L), (sh, ar, 1, 230), (sh, al, -1, 230)): cv2.line(a, (o[0] + side * 40, o[1]), end((o[0] + side * 40, o[1]), ang, side, n), cc, lw, cv2.LINE_AA)
                cv2.rectangle(a, (sh[0] - 70, sh[1] - 40), (hip[0] + 70, hip[1]), cc, -1 if cc is c else 12)
            cv2.circle(a, (hx, hy), r + 6, ink, -1, cv2.LINE_AA); cv2.circle(a, (hx, hy), r, (225, 235, 250, 255), -1, cv2.LINE_AA)
            ys, xs = np.nonzero(a[:, :, 3]); a = a[max(0, ys.min() - 4):ys.max() + 4, max(0, xs.min() - 4):xs.max() + 4]; oy, ox = max(0, ys.min() - 4), max(0, xs.min() - 4); hh, ww = a.shape[:2]
            f = f"{name}_{pose}.png"; cv2.imwrite(os.path.join(folder, f), a)
            pieces.append({"person": name, "pose": pose, "file": f, "head": [round((hx - ox) / ww, 4), round((hy - oy) / hh, 4), round(r / hh, 4)], "hands": [[0.1, 0.5], [0.9, 0.5]], "feet": [0.5, 1.0], "facing": "front",
                           "plant": [round(min(1.0, max(0.0, (low[0] - ox) / ww)), 4), 1.0]})
    for face in FACE_NAMES:
        for mo in ("shut", "half", "open"):
            s = 200; a = np.zeros((s, s, 4), np.uint8); ink = (25, 25, 25, 255)
            if face == "blink": [cv2.line(a, (x - 18, 80), (x + 18, 80), ink, 6, cv2.LINE_AA) for x in (70, 130)]
            else:
                big = 16 if face in ("surprised", "scared") else 11
                for x in (70, 130): cv2.circle(a, (x, 80), big, ink, -1, cv2.LINE_AA)
                if face in ("angry", "sly", "sad"): t = {"angry": 10, "sly": -6, "sad": -10}[face]; cv2.line(a, (50, 55 - t), (90, 55 + t), ink, 6); cv2.line(a, (110, 55 + t), (150, 55 - t), ink, 6)
            curve = {"happy": 1, "laugh": 1, "sly": 1, "sad": -1, "angry": -1, "scared": -1}.get(face, 0); op = {"shut": 0, "half": 14, "open": 30}[mo]
            if op: cv2.ellipse(a, (100, 140), (28, op), 0, 0, 360, (40, 30, 140, 255), -1, cv2.LINE_AA); cv2.ellipse(a, (100, 140), (28, op), 0, 0, 360, ink, 5, cv2.LINE_AA)
            else: cv2.ellipse(a, (100, 135 - 10 * curve), (30, 14), 0, 20 if curve >= 0 else 200, 160 if curve >= 0 else 340, ink, 6, cv2.LINE_AA) if curve else cv2.line(a, (75, 138), (125, 138), ink, 6)
            f = f"face_{face}_{mo}.png"; cv2.imwrite(os.path.join(folder, f), a); faces.append({"face": face, "mouth": mo, "file": f})
    with open(os.path.join(folder, "library.json"), "w", encoding="utf-8", newline="\n") as fh: json.dump({"pieces": pieces, "faces": faces}, fh, indent=1)
    return folder

def standin_fig():
    """A stand-in for whatifs.comicfig (Job 69) after the interface, used by the demo and the time only when that module is not there: it composes a library's pieces and faces, nothing more."""
    import json, os, types
    m = types.SimpleNamespace(MISSING=[]); lib_ = {}
    def load(lib):
        if lib not in lib_:
            with open(os.path.join(lib, "library.json"), encoding="utf-8") as f: lib_[lib] = json.load(f)
        return lib_[lib]
    @functools.lru_cache(maxsize=512)
    def draw(person, pose, face, mouth, scale, flip=False, lib=None):
        import cv2
        d = load(lib); ps = [p for p in d["pieces"] if p["person"] == person] or [p for p in d["pieces"] if p["person"] == d["pieces"][0]["person"]]
        p = next((q for q in ps if q["pose"] == pose), None)
        if p is None: p = next((q for q in ps if q["pose"] == "stand"), ps[0]); m.MISSING.append(f"{person} {pose}: drawn as {p['pose']}")
        fc = next((q for q in d["faces"] if q["face"] == face and q["mouth"] == mouth), None) or next((q for q in d["faces"] if q["face"] == "calm" and q["mouth"] == mouth), d["faces"][0])
        a = cv2.imread(os.path.join(lib, p["file"]), cv2.IMREAD_UNCHANGED); h, w = a.shape[:2]; x, y, r = p["head"]; fi = cv2.imread(os.path.join(lib, fc["file"]), cv2.IMREAD_UNCHANGED)
        s = max(2, int(2 * r * h)); fi = cv2.resize(fi, (s, s), interpolation=cv2.INTER_AREA); _lay3(a, fi, int(x * w - s / 2), int(y * h - s / 2))
        k = PIECE_PX * scale / h; a = cv2.resize(a, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
        a = a[:, :, [2, 1, 0, 3]]; fx = p["feet"][0]
        if flip: a = a[:, ::-1]; fx = 1 - fx
        a = np.ascontiguousarray(a); return a, (int(fx * (a.shape[1] - 1)), a.shape[0] - 1)
    def people(lib):
        d = load(lib); out = {}
        for p in d["pieces"]: out.setdefault(p["person"], []).append(p["pose"])
        return {"poses": out, "faces": sorted({f["face"] for f in d["faces"]})}
    def move(kind, t, dur):
        u = max(0.0, min(1.0, t / max(1e-6, dur))); o = {"dx": 0.0, "dy": 0.0, "angle": 0.0, "lean": 0.0, "squash": 1.0}
        if kind == "walk": o["dx"] = 0.45 * u
        elif kind == "run": o["dx"] = 1.1 * u; o["lean"] = 10.0
        elif kind == "jump": v = min(1.0, max(0.0, (u - 0.15) / 0.7)); o["dy"] = -0.35 * math.sin(math.pi * v); o["squash"] = 0.85 if u < 0.15 or 0.85 < u < 0.92 else 1.0
        elif kind == "fall": o["angle"] = 85.0 * _eo(min(1.0, t / 0.4)); o["dy"] = 0.05 * _eo(min(1.0, t / 0.4))
        elif kind == "laugh": o["lean"] = 7.0 * math.sin(2 * math.pi * 3 * t); o["dy"] = -0.01 * abs(math.sin(2 * math.pi * 3 * t))
        elif kind in ("throw", "grab"): o["lean"] = 12.0 * math.sin(math.pi * u)
        elif kind == "lift": o["squash"] = 1.0 - 0.12 * math.sin(math.pi * min(1.0, 2 * u))
        elif kind == "hide": o["dx"] = -0.3 * _eo(min(1.0, t / 0.5)); o["squash"] = 0.9
        elif kind == "hug": o["dx"] = 0.12 * _eo(min(1.0, t / 0.4)); o["lean"] = 6.0
        elif kind == "point": o["lean"] = 4.0 * _eo(min(1.0, t / 0.3))
        elif kind == "sneak": o["squash"] = 0.88; o["lean"] = 8.0 * math.sin(math.pi * u)
        elif kind == "panic": o["angle"] = 6.0 * math.sin(2 * math.pi * 9 * t) * math.sin(math.pi * u); o["lean"] = -8.0 * math.sin(math.pi * u)
        elif kind == "celebrate": o["dy"] = -0.3 * math.sin(math.pi * u)
        return o
    def alive(t, seed): return {"breath": 1.0 + 0.015 * math.sin(2 * math.pi * t / 3.2 + seed), "blink": (t + 0.53 * seed) % 3.9 < 0.13}
    def crowd(n, seed, lib):
        rng = np.random.default_rng(seed); names = sorted(people(lib)["poses"]); out = []
        for k in range(n): out.append(draw(names[int(rng.integers(len(names)))], ("stand", "point", "walk1", "jump")[int(rng.integers(4))], ("happy", "surprised", "calm", "laugh")[int(rng.integers(4))], "shut", 0.6, bool(rng.integers(2)), lib))
        return out
    m.draw, m.people, m.move, m.alive, m.crowd = draw, people, move, alive, crowd; return m

_DEMO = [      # line, word, kind, place, crop, light, move, camera, thing (what, motion) or None, words, sound
    (0, 0, "pair", "kitchen", "whole", "day", "walk", "snap", ("kettle", "comes"), "a man and a kettle", ""),
    (1, 2, "face", "kitchen", "middle", "day", "laugh", "drift", None, "", ""),
    (2, 0, "hand", "kitchen", "right", "day", "grab", "jolt", ("kettle", "hops"), "", ""),
    (4, 0, "walk", "street", "whole", "day", "run", "follow", ("bin", "goes"), "", ""),
    (5, 1, "map", "street", "left", "day", "point", "whip", ("shop", "drops"), "", ""),
    (6, 0, "count", "street", "middle", "day", "lift", "pull", ("300 cups", "still"), "", ""),
    (7, 0, "picture", "street", "whole", "day", "turn", "drift", None, "", ""),
    (8, 0, "crowd", "park", "whole", "day", "jump", "snap", ("ball", "flies"), "", ""),
    (9, 0, "split", "park", "left", "dusk", "turn", "drift", ("kettle", "shakes"), "", ""),
    (10, 0, "word", "park", "right", "dusk", "throw", "jolt", ("kettle", "leans"), "", ""),
    (12, 0, "sign", "kitchen", "whole", "night", "shiver", "whip", ("phone", "nods"), "", ""),
    (13, 0, "thought", "kitchen", "middle", "night", "freeze", "drift", ("kettle", "becomes"), "", ""),
    (14, 0, "pair", "street", "right", "dusk", "hug", "pull", ("bubble", "blows"), "", "plop"),
    (15, 0, "face", "street", "middle", "night", "fall", "jolt", ("cup", "still"), "", ""),
    (16, 0, "walk", "park", "whole", "night", "hide", "follow", ("leaf", "bursts"), "", ""),
    (17, 0, "crowd", "park", "left", "night", "sneak", "drift", ("cup", "drains"), "", ""),
    (18, 0, "face", "park", "middle", "night", "panic", "jolt", None, "", ""),
    (19, 0, "pair", "kitchen", "left", "day", "celebrate", "snap", ("kettle", "covers"), "", ""),
]
_TALK = "the man fills the kettle and waits the kettle does not boil he looks at it it looks back he walks to the shop for a new one the shop is shut".split()

def demo_set(seconds=40.0):
    """(rows, clock) of a made-up film of `seconds` (a man and a kettle): every kind, every move, every camera word, every motion; 2 s lines of 5 words, the hero says every second line."""
    n = int(round(seconds / 2)); words, lines = [], []
    for i in range(n):
        lines.append({"first": len(words), "last": len(words) + 4, "who": "hero" if i % 2 else ""})
        for j in range(5): t = 0.4 * len(words); words.append({"w": _TALK[len(words) % len(_TALK)], "t0": round(t, 3), "t1": round(t + 0.33, 3)})
    rows = []
    for lap in range(0, n, 20):
        for ln, wd, kind, place, crop, light, mv, cam, th, txt, snd in _DEMO:
            if ln + lap >= n: break
            who = [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.36, 0.93], "scale": 0.95}]
            if kind in ("pair", "split", "thought", "crowd"): who.append({"person": "dog" if kind != "split" else "man", "pose": "stand", "face": "happy", "at": [0.74, 0.95], "scale": 0.7, "flip": True})
            if kind == "picture": who = []
            rows.append({"line": ln + lap, "word": wd, "kind": kind, "place": place, "crop": crop, "light": light, "who": who, "move": mv, "camera": cam,
                         "thing": {"what": th[0], "at": [0.62, 0.62], "motion": th[1]} if th else None, "words": txt if not lap else "", "sound": snd,
                         "wants": "" if not who or kind in FREE_OF_WANTS else "the man wants his kettle to boil before the guests come", "draw": "a kettle on a table under the moon" if kind == "picture" else ""})
    clock = {"words": words, "lines": lines}
    for r, (a, b) in zip(rows, spans(rows, clock)):      # Job 80: a freeze stands still at most FREEZE_MOST, from a beat near its end
        if r["move"] == "freeze": r["beats"] = [{"at": round(max(0.0, 1 - 1.2 / max(1e-6, (b - a) / 30)), 3), "who": 0, "face": "surprised"}]
        elif r["who"]: r["beats"] = [{"at": 0.45, "who": 0, "face": ("happy", "surprised", "sly", "angry")[len(r["kind"]) % 4]}]
    return rows, clock

def demo_places(folder, rows=()):
    """Three places drawn by code: a kitchen and a street (one file each), a park in three layers (far, mid, near) with its lights for day, dusk and night;
    and "pic:i", one drawn picture, for each picture row i of rows."""
    import os, cv2
    os.makedirs(folder, exist_ok=True); out = {}
    def grad(top, bot):
        im = np.empty((1080, 1920, 3), np.uint8); v = np.linspace(0, 1, 1080)[:, None, None]; im[:] = (np.float32(top) * (1 - v) + np.float32(bot) * v).astype(np.uint8); return im
    k = grad((215, 225, 235), (150, 175, 200)); cv2.rectangle(k, (0, 760), (1920, 1080), (90, 120, 160), -1); cv2.rectangle(k, (1150, 420), (1800, 760), (120, 150, 190), -1); cv2.rectangle(k, (200, 160), (620, 500), (240, 220, 160), -1); cv2.rectangle(k, (200, 160), (620, 500), (60, 60, 60), 10)
    for x in range(1180, 1800, 160): cv2.rectangle(k, (x, 450), (x + 130, 740), (60, 80, 110), 6)
    s = grad((235, 200, 150), (230, 225, 215)); cv2.rectangle(s, (0, 820), (1920, 1080), (90, 90, 95), -1)
    for i, x in enumerate(range(0, 1920, 330)): cv2.rectangle(s, (x + 20, 260 + 60 * (i % 3)), (x + 300, 820), ((120, 140, 190), (170, 150, 120), (110, 160, 150))[i % 3], -1); [cv2.rectangle(s, (x + 50 + 80 * c, 320 + 60 * (i % 3) + 110 * rr), (x + 100 + 80 * c, 390 + 60 * (i % 3) + 110 * rr), (230, 240, 250), -1) for c in range(3) for rr in range(3)]
    for x in range(0, 1920, 200): cv2.rectangle(s, (x, 940), (x + 110, 960), (240, 240, 240), -1)
    far = grad((240, 210, 160), (210, 225, 215))
    for cx, rx, top, col in ((400, 700, 560, (150, 175, 150)), (1500, 800, 600, (140, 165, 135))): cv2.ellipse(far, (cx, 1000), (rx, 1000 - top), 0, 0, 360, col, -1, cv2.LINE_AA)      # far hills
    mid = np.zeros((1080, 1920, 4), np.uint8); cv2.ellipse(mid, (960, 1300), (1600, 600), 0, 0, 360, (80, 170, 100, 255), -1, cv2.LINE_AA)
    for x in (200, 700, 1300, 1750): cv2.rectangle(mid, (x, 450), (x + 40, 780), (40, 70, 110, 255), -1); cv2.circle(mid, (x + 20, 420), 140, (50, 140, 70, 255), -1, cv2.LINE_AA); cv2.circle(mid, (x + 20, 420), 140, (30, 80, 40, 255), 5, cv2.LINE_AA)
    near = np.zeros((1080, 1920, 4), np.uint8)
    for x, r in ((80, 150), (420, 120), (1500, 170), (1880, 140)): cv2.circle(near, (x, 1110), r, (30, 90, 40, 255), -1, cv2.LINE_AA)
    for x in range(0, 1920, 90): cv2.line(near, (x, 1080), (x + 18, 1035), (40, 110, 50, 255), 7, cv2.LINE_AA)
    park = {}
    for n_, im in (("far", far), ("mid", mid), ("near", near)): f = os.path.join(folder, f"park_{n_}.png"); cv2.imwrite(f, im); park[n_] = f
    park["lights"] = {"day": {"from": [0.85, 0.05], "glow": "#fff4d6", "dark": "#5a6a7a", "strength": 0.35}, "dusk": {"from": [0.08, 0.45], "glow": "#ff9a4a", "dark": "#3a2a50", "strength": 0.65},
                      "night": {"from": [0.8, 0.12], "glow": "#b8d0ff", "dark": "#0c1430", "strength": 0.85}}
    out["park"] = park
    for name, im in (("kitchen", k), ("street", s)): f = os.path.join(folder, f"{name}.png"); cv2.imwrite(f, im); out[name] = f
    if any(r.get("kind") == "picture" for r in rows):
        pic = grad((60, 40, 30), (40, 90, 160)); cv2.circle(pic, (1400, 260), 120, (200, 235, 250), -1)      # a whole picture: a kettle on a table under a moon
        cv2.rectangle(pic, (300, 760), (1620, 820), (40, 70, 110), -1); cv2.ellipse(pic, (960, 640), (220, 130), 0, 0, 360, (60, 60, 200), -1); cv2.rectangle(pic, (1150, 560), (1260, 600), (60, 60, 200), -1)
        f = os.path.join(folder, "picture.png"); cv2.imwrite(f, pic)
        for i, r in enumerate(rows):
            if r.get("kind") == "picture": out[f"pic:{i}"] = f
    return out

def _with_fig():
    """whatifs.comicfig when it is there; else the stand-in, said so."""
    import sys
    try: _fig(); return ""
    except ImportError: sys.modules["whatifs.comicfig"] = standin_fig(); return "whatifs.comicfig is not on this branch: the stand-in figures drew it"

STILLS = (0, 2, 3, 6, 7, 11, 14, 15)      # the rows whose middle frame the demo keeps as a still (7: the park in layers by day; 14, 15: by night)

def demo(out, stills=None, procs=None):
    """The made-up 40 s film with all 11 kinds and all 14 moves; check() of its rows must be empty. Prints what it did; returns the path."""
    import os, tempfile, time, cv2
    said = _with_fig(); work = tempfile.mkdtemp(prefix="comicdemo_"); lib = demo_library(os.path.join(work, "lib")); rows, clock = demo_set(); pl = demo_places(os.path.join(work, "places"), rows)
    bad = check(rows, clock)
    if bad: raise SystemExit("check: " + "; ".join(bad))
    print("check: no fault"); notes = []; t = time.time(); film(rows, pl, clock, out, lib, procs=procs, notes=notes)
    print(f"made {out}: {end(clock):.2f} s, {len(rows)} shots in {len(scenes(rows))} scenes, {time.time() - t:.1f} s on {os.cpu_count()} processors" + (f"; {said}" if said else ""))
    for x in notes: print("noted:", x)
    if stills:
        os.makedirs(stills, exist_ok=True); st = Stage(rows, pl, clock, lib, 30); sp = spans(rows, clock, 30)
        for k in STILLS:
            a, b = sp[k]; im = cv2.resize(st.frame((a + b) // 2), (480, 270), interpolation=cv2.INTER_AREA); cv2.imwrite(os.path.join(stills, f"still_{k:02d}_{rows[k]['kind']}_{rows[k]['place']}_{rows[k]['light']}.png"), im, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        print(f"8 stills in {stills}")
    return out

# ------------------------------------------------------------------ Job 80: a first scene of 20 s with every new movement, drawn with stand-in art
SCENE = [      # kind, place, crop, light, seconds, move, camera, who (person, at, to, scale), beats, thing, props, wants, sound
    ("pair", "room", "whole", "day", 2.6, "sneak", "follow", [("hero", [0.14, 0.93], [0.78, 0.93], 0.6)], [], None, [], "he must reach the desk before the dog wakes", ""),
    ("face", "room", "middle", "day", 2.4, "", "snap", [("hero", [0.5, 0.93], None, 0.6)], [{"at": 0.33, "who": 0, "face": "surprised"}, {"at": 0.58, "who": 0, "face": "angry", "look": "right"}], None, [],
     "he fears the dog has seen him", ""),
    ("crowd", "park", "whole", "dusk", 3.2, "", "drift", [("hero", [0.12, 0.96], None, 0.55)], [{"at": 0.25, "who": 0, "face": "surprised", "look": "right"}],
     {"what": "mouse", "at": [0.25, 0.9], "motion": "still", "scale": 0.6, "path": [{"at": 0.0, "xy": [0.25, 0.9], "state": "sit", "motion": "leap"}, {"at": 0.32, "xy": [0.55, 0.42], "state": "fly", "motion": "hang"},
                                                                                     {"at": 0.62, "xy": [0.55, 0.42], "state": "fly", "motion": "leap"}, {"at": 0.86, "xy": [0.82, 0.9], "state": "sit", "motion": "stop"}]},
     [], "the mouse wants the cheese before the cat comes", ""),
    ("pair", "room", "right", "day", 2.6, "", "jolt", [("hero", [0.58, 0.93], None, 0.6)], [{"at": 0.25, "who": 0, "pose": "hit", "face": "angry"}],
     {"what": "note", "at": [0.66, 0.6], "motion": "still", "scale": 0.3, "path": [{"at": 0.0, "xy": [0.66, 0.62], "state": "flat", "motion": "stop"}, {"at": 0.36, "xy": [0.66, 0.62], "state": "flat", "motion": "leap"},
                                                                                   {"at": 0.52, "xy": [0.86, 0.52], "state": "flat", "motion": "stop"}]},
     [], "he must nail the note to the door so that nobody lies", "door_knock_hard"),
    ("face", "room", "left", "day", 2.4, "freeze", "drift", [("dog", [0.5, 0.95], None, 0.6)], [{"at": 0.5, "who": 0, "face": "surprised"}], None, [], "the dog fears it is next", ""),
    ("thought", "room", "middle", "dusk", 3.0, "", "pull", [("hero", [0.3, 0.93], None, 0.6)], [{"at": 0.35, "who": 0, "face": "scared"}, {"at": 0.7, "who": 0, "pose": "crouch", "face": "sad"}],
     {"what": "note_flat.png", "at": [0.5, 0.5], "motion": "shakes"}, [{"what": "note_flat.png", "at": [0.86, 0.55], "scale": 0.5, "keep": True, "text": "NO LIES"}], "he dreads the note now that he lied himself", ""),
    ("walk", "park", "middle", "day", 3.8, "walk", "drift", [("hero", [0.4, 0.95], None, 0.55)], [{"at": 0.5, "who": 0, "face": "sad", "look": "you"}], None, [], "he wants to be far away before the dog wakes", ""),
]
STRIPS = ((0, 0.45, "sneak"), (1, 0.30, "face"), (2, 0.04, "leap"), (3, 0.30, "slap"), (4, 0.42, "freeze"), (5, 0.30, "note"))      # (shot, share where the strip begins, name): 8 frames, every third

def demo_scene():
    """(rows, clock) of the 20 s scene: a sneak across a room, a face that changes twice, a small animal that leaps and hangs in the air, a slap that puts a note on a door, a freeze,
    and the note in view when the rule strikes its writer. A word every 0.2 s; each shot one line, the hero's lines said by him."""
    words, lines, rows, t = [], [], [], 0.0
    for i, (kind, place, crop, light, sec, mv, cam, who, beats, thing, props, wants, snd) in enumerate(SCENE):
        n = max(2, int(round(sec / 0.2))); first = len(words)
        for j in range(n): words.append({"w": ("note" if (j == 2 and "note" in wants) else _TALK[(first + j) % len(_TALK)]), "t0": round(t + 0.2 * j, 3), "t1": round(t + 0.2 * j + 0.16, 3)})
        lines.append({"first": first, "last": first + n - 1, "who": "hero" if i % 2 else ""}); t += 0.2 * n
        ps = [dict({"person": w, "pose": "stand", "face": "calm", "at": a, "scale": sc}, **({"to": to} if to else {})) for w, a, to, sc in who]
        rows.append({"line": i, "word": 0, "kind": kind, "place": place, "crop": crop, "light": light, "who": ps, "move": mv or "turn", "camera": cam, "thing": thing, "words": "", "sound": snd,
                     "wants": wants, "draw": "", "beats": beats, "props": props})
    rows[1]["move"] = rows[5]["move"] = "point"      # no person turns round in these: a small point, then the beats
    return rows, {"words": words, "lines": lines}

def scene_art(lib, places):
    """The scene's stand-in art drawn by code: a room with a door (a place of one file), and the things' states in lib/things (a mouse sitting and flying, a note)."""
    import os, cv2
    os.makedirs(os.path.join(lib, "things"), exist_ok=True); out = dict(places)
    room = np.empty((1080, 1920, 3), np.uint8); room[:] = (170, 200, 225); cv2.rectangle(room, (0, 820), (1920, 1080), (70, 100, 140), -1)
    cv2.rectangle(room, (1540, 250), (1800, 830), (40, 80, 130), -1); cv2.rectangle(room, (1540, 250), (1800, 830), (25, 45, 70), 10); cv2.circle(room, (1580, 560), 14, (40, 190, 230), -1)
    cv2.rectangle(room, (260, 600), (760, 640), (50, 70, 100), -1); [cv2.rectangle(room, (x, 640), (x + 30, 820), (50, 70, 100), -1) for x in (290, 700)]
    cv2.rectangle(room, (300, 200), (640, 450), (230, 235, 240), -1); cv2.rectangle(room, (300, 200), (640, 450), (60, 60, 60), 8)
    f = os.path.join(os.path.dirname(lib), "room.png"); cv2.imwrite(f, room); out["room"] = f
    ink = (25, 25, 25, 255)
    for st in ("sit", "fly"):
        a = np.zeros((240, 360, 4), np.uint8); grey = (150, 150, 160, 255)
        if st == "sit": cv2.ellipse(a, (170, 160), (110, 70), 0, 0, 360, grey, -1); cv2.ellipse(a, (170, 160), (110, 70), 0, 0, 360, ink, 6); c = (280, 130)
        else: cv2.ellipse(a, (180, 120), (150, 50), 0, 0, 360, grey, -1); cv2.ellipse(a, (180, 120), (150, 50), 0, 0, 360, ink, 6); c = (320, 110); [cv2.line(a, (x, 150), (x + d, 200), ink, 8) for x, d in ((110, -40), (250, 40))]
        cv2.circle(a, c, 42, grey, -1); cv2.circle(a, c, 42, ink, 5); cv2.circle(a, (c[0] - 10, c[1] - 45), 24, (190, 170, 230, 255), -1); cv2.circle(a, (c[0] + 14, c[1] - 6), 7, ink, -1)
        cv2.line(a, (60, 160 if st == "sit" else 120), (8, 120 if st == "sit" else 90), ink, 7)
        cv2.imwrite(os.path.join(lib, "things", f"mouse_{st}.png"), a)
    a = np.zeros((300, 240, 4), np.uint8); cv2.rectangle(a, (10, 10), (230, 290), (235, 245, 250, 255), -1); cv2.rectangle(a, (10, 10), (230, 290), ink, 6)
    for y in range(90, 280, 40): cv2.line(a, (35, y), (205, y), (170, 170, 170, 255), 5)
    cv2.imwrite(os.path.join(lib, "things", "note_flat.png"), a)
    return out

def scene(out, strips=None, procs=None):
    """The 20 s scene of Job 80 drawn with stand-in art: check() of its rows must be empty; prints its still share; strips (6 strips of 8 frames, every third) into `strips`. Returns the path."""
    import os, tempfile, time, cv2
    said = _with_fig(); work = tempfile.mkdtemp(prefix="comicscene_"); lib = demo_library(os.path.join(work, "lib")); rows, clock = demo_scene()
    pl = scene_art(lib, demo_places(os.path.join(work, "places"))); bad = check(rows, clock)
    if bad: raise SystemExit("check: " + "; ".join(bad))
    print("check: no fault"); notes = []; t = time.time(); film(rows, pl, clock, out, lib, procs=procs, notes=notes)
    fr = list(read(out)); share = still_share(fr, 30, freeze_frames(rows, clock, 30))
    print(f"made {out}: {end(clock):.2f} s, {len(rows)} shots, {time.time() - t:.1f} s; still {100 * share:.1f} per cent (freezes aside), the longest still stretch {stands(fr, 30):.2f} s" + (f"; {said}" if said else ""))
    for x in notes: print("noted:", x)
    if share > STILL_MOST: raise SystemExit(f"still {share:.1%} of the scene, over {STILL_MOST:.0%}")
    if strips:
        os.makedirs(strips, exist_ok=True); sp = spans(rows, clock, 30)
        for k, u, name in STRIPS:
            a, b = sp[k]; f0 = a + int(u * (b - a)); cells = [cv2.resize(fr[min(len(fr) - 1, f0 + 3 * i)], (240, 135), interpolation=cv2.INTER_AREA) for i in range(8)]
            cv2.imwrite(os.path.join(strips, f"strip{k + 1}_{name}.png"), np.hstack(cells), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        print(f"{len(STRIPS)} strips in {strips}")
    return out

# ------------------------------------------------------------------ Job 81: a second scene of 20 s with stand-in art: a man, his last sock and a goat
SCENE81 = [      # kind, place, crop, light, seconds, move, camera, who [(person, at, to, scale, extra)], beats, thing, props, wants, place_state, focus, said by
    ("pair", "yard", "whole", "day", 2.6, "", "drift", [("hero", [0.3, 0.99], None, 1.15, {"pose": "hold", "holds": {"what": "sign_board.png", "text": "DO NOT EAT MY LAST SOCK", "scale": 2.0}})],
     [{"at": 0.4, "who": 0, "face": "angry"}], {"what": "goat", "at": [0.86, 0.78], "motion": "still", "loop": {"states": ["chew1", "chew2"], "every": 0.2, "from": 0.0, "to": 1.0}}, [],
     "he must warn the goat before it eats his last sock", "shut", None, "hero"),
    ("face", "yard", "middle", "day", 2.2, "point", "snap", [("hero", [0.4, 0.93], None, 0.6, {})], [{"at": 0.3, "who": 0, "face": "surprised", "look": "right"}, {"at": 0.65, "who": 0, "face": "sly"}],
     None, [], "he fears the goat cannot read", "shut", [0.8, 0.6], ""),
    ("pair", "yard", "right", "day", 2.6, "", "jolt", [("hero", [0.38, 0.99], None, 1.15, {"pose": "hold", "holds": {"what": "sign_board.png", "text": "DO NOT EAT MY LAST SOCK", "scale": 2.0}})],
     [{"at": 0.3, "who": 0, "pose": "hit", "face": "angry"}], None, [], "he must nail the rule to the shed so the goat obeys", "shut", None, "hero"),
    ("sign", "yard", "whole", "day", 2.0, "", "snap", [], [], {"what": "DO NOT EAT MY LAST SOCK", "at": [0.5, 0.5], "motion": "still"}, [], "", "shut", None, ""),
    ("hand", "yard", "left", "day", 2.2, "", "drift", [], [], {"what": "goat", "at": [0.62, 0.5], "motion": "still", "loop": {"states": ["chew1", "chew2"], "every": 0.16, "from": 0.05, "to": 0.95}},
     [{"what": "sock.png", "at": [0.8, 0.78], "scale": 0.6, "states": [{"at": 0.0, "state": "whole"}, {"at": 0.55, "state": "holed"}]}], "", "shut", None, ""),
    ("pair", "yard", "whole", "day", 2.6, "freeze", "follow", [("hero", [0.16, 0.97], None, 0.75, {"to": [0.7, 0.97], "by": "leap"})], [{"at": 0.52, "who": 0, "face": "surprised"}],
     {"what": "goat", "at": [0.88, 0.8], "motion": "still", "loop": {"states": ["chew1", "chew2"], "every": 0.16, "from": 0.0, "to": 1.0}},
     [{"what": "sock.png", "at": [0.8, 0.96], "scale": 0.45, "states": [{"at": 0.0, "state": "holed"}]}], "he must catch the sock before the goat swallows it", "shut", None, ""),
    ("thought", "yard", "right", "day", 2.0, "", "pull", [("hero", [0.3, 0.97], None, 0.75, {})], [{"at": 0.3, "who": 0, "face": "sad"}],
     {"what": "sock_holed.png", "at": [0.5, 0.5], "motion": "still"}, [], "he longs for the sock he had this morning", "open", None, ""),
    ("crowd", "yard", "middle", "day", 2.0, "", "snap", [("hero", [0.3, 0.97], None, 0.75, {"flip": True})], [{"at": 0.35, "who": 0, "face": "scared", "look": "you"}],
     {"what": "goat", "at": [0.72, 0.8], "motion": "still", "loop": {"states": ["chew1", "chew2"], "every": 0.2, "from": 0.0, "to": 1.0}},
     [{"what": "sign_board.png", "at": [0.6, 0.62], "scale": 1.4, "text": "DO NOT EAT MY LAST SOCK", "states": [{"at": 0.5, "state": "bitten"}]}], "he fears the goat will eat the rule too", "open", None, ""),
    ("face", "yard", "left", "day", 1.8, "point", "pull", [("hero", [0.5, 0.93], None, 0.6, {})], [{"at": 0.3, "who": 0, "face": "sad", "look": "right"}, {"at": 0.7, "who": 0, "face": "laugh"}],
     None, [], "he must laugh before he cries", "open", [0.8, 0.62], "hero"),
]
STRIPS81 = ((0, 0.05, "write"), (2, 0.15, "slap"), (4, 0.42, "chew"), (5, 0.25, "dive"), (6, -0.15, "cut"), (8, 0.2, "face"))

def demo_scene81():
    """(rows, clock) of the 20 s scene of Job 81: a man writes on a sign he holds, slaps it on the shed (the jolt on the slap), a goat chews his last sock (it changes), he dives
    for it and freezes in the air; the shed is open in the next shot (a hard cut), the sign on it is bitten. A word every 0.2 s; each shot one line."""
    words, lines, rows, t = [], [], [], 0.0; talk = "my last sock the goat eats it all the sign says no the goat says yes".split()
    for i, (kind, place, crop, light, sec, mv, cam, who, beats, thing, props, wants, pst, focus, by) in enumerate(SCENE81):
        n = max(2, int(round(sec / 0.2))); first = len(words)
        for j in range(n): words.append({"w": talk[(first + j) % len(talk)], "t0": round(t + 0.2 * j, 3), "t1": round(t + 0.2 * j + 0.16, 3)})
        lines.append({"first": first, "last": first + n - 1, "who": by}); t += 0.2 * n
        ps = [dict({"person": w, "pose": "stand", "face": "calm", "at": a, "scale": sc}, **({"to": to} if to else {}), **ex) for w, a, to, sc, ex in who]
        rows.append({"line": i, "word": 0, "kind": kind, "place": place, "crop": crop, "light": light, "who": ps, "move": mv, "camera": cam, "thing": copy.deepcopy(thing), "words": "", "sound": "",
                     "wants": wants, "draw": "", "beats": beats, "props": copy.deepcopy(props), "place_state": pst, **({"focus": focus} if focus else {})})
    return rows, {"words": words, "lines": lines}

def scene_art81(lib, folder):
    """The scene's stand-in art drawn by code: a yard with a shed (shut and open: a place of one file with two states, painted by day), a goat chewing (two drawings),
    a sock (whole, holed), a sign board (plain, bitten)."""
    import os, cv2
    os.makedirs(os.path.join(lib, "things"), exist_ok=True); out = {}; ink = (25, 25, 25, 255)
    for st in ("shut", "open"):
        y = np.empty((1080, 1920, 3), np.uint8); y[:] = (230, 205, 160); cv2.rectangle(y, (0, 800), (1920, 1080), (90, 150, 110), -1)
        cv2.rectangle(y, (1180, 300), (1900, 820), (60, 90, 150), -1); cv2.rectangle(y, (1180, 300), (1900, 820), (25, 40, 70), 10); cv2.fillPoly(y, [np.int32([[1150, 300], [1540, 120], [1930, 300]])], (40, 50, 120))
        cv2.rectangle(y, (1420, 520), (1640, 820), (30, 45, 80) if st == "open" else (50, 110, 170), -1); cv2.rectangle(y, (1420, 520), (1640, 820), (25, 40, 70), 8)
        if st == "open": cv2.rectangle(y, (1640, 520), (1700, 820), (50, 110, 170), -1)
        for x in range(0, 1100, 90): cv2.rectangle(y, (x, 640), (x + 40, 800), (200, 225, 235), -1)
        f = os.path.join(folder, f"yard_{st}.png"); cv2.imwrite(f, y); out[st] = f
    places = {"yard": {"file": out["shut"], "states": dict(out), "painted": ["day"]}}
    for st, jaw in (("chew1", 0), ("chew2", 18)):
        a = np.zeros((300, 380, 4), np.uint8); fur = (235, 240, 245, 255)
        cv2.ellipse(a, (170, 170), (120, 70), 0, 0, 360, fur, -1); cv2.ellipse(a, (170, 170), (120, 70), 0, 0, 360, ink, 6)
        for x in (90, 130, 210, 250): cv2.line(a, (x, 220), (x, 290), ink, 10)
        cv2.ellipse(a, (300, 110), (55, 45), 0, 0, 360, fur, -1); cv2.ellipse(a, (300, 110), (55, 45), 0, 0, 360, ink, 6); cv2.line(a, (280, 70), (260, 20), ink, 8); cv2.line(a, (310, 68), (320, 15), ink, 8)
        cv2.circle(a, (315, 100), 7, ink, -1); cv2.line(a, (330, 140), (355, 140 + jaw), ink, 7); cv2.line(a, (300, 140 + jaw // 2), (355, 140 + jaw), ink, 5)
        cv2.imwrite(os.path.join(lib, "things", f"goat_{st}.png"), a)
    for st in ("whole", "holed"):
        a = np.zeros((260, 200, 4), np.uint8); red = (60, 60, 200, 255); pts = np.int32([[60, 10], [140, 10], [140, 160], [190, 200], [190, 250], [60, 250]])
        cv2.fillPoly(a, [pts], red); cv2.polylines(a, [pts], True, ink, 6)
        if st == "holed": [cv2.circle(a, c, rr, (0, 0, 0, 0), -1) for c, rr in (((100, 80), 22), ((150, 220), 18), ((80, 200), 14))]; [cv2.circle(a, c, rr, ink, 4) for c, rr in (((100, 80), 22), ((150, 220), 18), ((80, 200), 14))]
        cv2.imwrite(os.path.join(lib, "things", f"sock_{st}.png"), a)
    cv2.imwrite(os.path.join(lib, "things", "sock.png"), cv2.imread(os.path.join(lib, "things", "sock_whole.png"), cv2.IMREAD_UNCHANGED))
    for name in ("sign_board.png", "sign_bitten.png"):
        a = np.zeros((300, 420, 4), np.uint8); cv2.rectangle(a, (8, 8), (412, 292), (245, 250, 250, 255), -1); cv2.rectangle(a, (8, 8), (412, 292), (40, 70, 110, 255), 12)
        if "bitten" in name: [cv2.circle(a, (412, y), 34, (0, 0, 0, 0), -1) for y in (60, 120, 180)]
        cv2.imwrite(os.path.join(lib, "things", name), a)
    return places

def scene81(out, strips=None, procs=None, lib=None):
    """The 20 s scene of Job 81 drawn with stand-in art (or with the library lib): check() of its rows must be empty; prints its still share; 6 strips of 8 frames into `strips`."""
    import os, tempfile, time, cv2
    said = _with_fig(); work = tempfile.mkdtemp(prefix="comicscene81_"); lib = lib or demo_library(os.path.join(work, "lib")); rows, clock = demo_scene81()
    pl = scene_art81(lib, work); bad = check(rows, clock)
    if bad: raise SystemExit("check: " + "; ".join(bad))
    print("check: no fault"); notes = []; t = time.time(); film(rows, pl, clock, out, lib, procs=procs, notes=notes)
    share = still_share(read(out), 30, freeze_frames(rows, clock, 30))      # frame by frame: the whole film is never held in memory
    print(f"made {out}: {end(clock):.2f} s, {len(rows)} shots, {time.time() - t:.1f} s; still {100 * share:.1f} per cent (freezes aside)" + (f"; {said}" if said else ""))
    for x in notes: print("noted:", x)
    if strips:
        os.makedirs(strips, exist_ok=True); sp = spans(rows, clock, 30)
        last = round(end(clock) * 30) - 1; want = {}
        for k, u, name in STRIPS81:
            a, b = sp[k]; f0 = max(0, a + int(u * (b - a))); want[name] = [min(last, f0 + 3 * i) for i in range(8)]
        need = {n for v in want.values() for n in v}; got = {n: cv2.resize(f, (240, 135), interpolation=cv2.INTER_AREA) for n, f in enumerate(read(out)) if n in need}
        for k, u, name in STRIPS81: cv2.imwrite(os.path.join(strips, f"strip{k + 1}_{name}.png"), np.hstack([got[n] for n in want[name]]), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        print(f"{len(STRIPS81)} strips in {strips}")
    return out

def big_library(folder, n=60, high=1024):
    """A stand-in library of n drawings `high` pixels high (the demo's figures made larger: hero, man and girl in 20 poses each), for the memory measure of Job 81."""
    import json, os, cv2
    small = demo_library(folder + "_small", people=(("hero", (60, 70, 210)), ("man", (170, 120, 60)), ("girl", (150, 60, 170)))); d = json.load(open(os.path.join(small, "library.json"), encoding="utf-8"))
    os.makedirs(folder, exist_ok=True); keep = ("stand", "hold", "hit", "windup", "dive", "crouch", "point", "reach", "grab", "throw", "walk1", "walk2", "walk3", "walk4", "run", "jump", "sneak", "lift", "hug", "fall")
    pieces = [p for p in d["pieces"] if p["pose"] in keep][:n]
    for p in pieces:
        im = cv2.imread(os.path.join(small, p["file"]), cv2.IMREAD_UNCHANGED); f = high / im.shape[0]; cv2.imwrite(os.path.join(folder, p["file"]), cv2.resize(im, (round(im.shape[1] * f), high), interpolation=cv2.INTER_CUBIC))
    for fc in d["faces"]: cv2.imwrite(os.path.join(folder, fc["file"]), cv2.imread(os.path.join(small, fc["file"]), cv2.IMREAD_UNCHANGED))
    with open(os.path.join(folder, "library.json"), "w", encoding="utf-8", newline="\n") as fh: json.dump({"pieces": pieces, "faces": d["faces"]}, fh, indent=1)
    return folder, len(pieces)

def memory(out):
    """The 20 s scene of Job 81 drawn on one process with a stand-in library of 60 drawings of 1024 pixels: what the memory peak is measured on (/usr/bin/time -v on this command)."""
    import os, tempfile
    lib, n = big_library(os.path.join(tempfile.mkdtemp(prefix="comicmem_"), "lib")); print(f"library: {n} drawings of 1024 pixels"); return scene81(out, None, procs=1, lib=lib)

def timing(seconds=60.0):
    """A made-up film of `seconds` at 1920x1080 drawn on ONE processor (this process and its ffmpeg pinned to it): prints seconds a frame, drawn and coded, and drawn alone."""
    import os, platform, tempfile, time
    said = _with_fig()
    try: os.sched_setaffinity(0, {sorted(os.sched_getaffinity(0))[0]})
    except (AttributeError, OSError): print("this machine cannot pin a process to one processor: measured on all")
    work = tempfile.mkdtemp(prefix="comictime_"); lib = demo_library(os.path.join(work, "lib")); rows, clock = demo_set(seconds); pl = demo_places(os.path.join(work, "places"), rows)
    n = round(end(clock) * 30); t = time.time(); film(rows, pl, clock, os.path.join(work, "t.mp4"), lib, procs=1); whole = (time.time() - t) / n
    st = Stage(rows, pl, clock, lib, 30); t = time.time()
    for i in range(0, n, 3): st.frame(i)
    drawn_ = (time.time() - t) / len(range(0, n, 3))
    print(f"{W}x{H}, {end(clock):.1f} s = {n} frames, {platform.processor() or platform.machine()}, {os.cpu_count()} processors on the machine" + (f"; {said}" if said else ""))
    print(f"seconds a frame on one processor: {whole:.3f} (drawn and coded), {drawn_:.3f} (drawn alone)")
    print(f"a film of 11 minutes: {19800 * whole / 60:.0f} min on one processor, about {19800 * whole / 60 / PROCS:.0f} min with {PROCS} scenes at a time on {PROCS} processors")
    return whole, drawn_


if __name__ == "__main__":
    import sys
    a = sys.argv[1:]
    if a[:1] == ["demo"] and len(a) >= 2: scene(a[1], a[2] if len(a) > 2 else None)      # Job 80: the 20 s scene and its strips
    elif a[:1] == ["demo40"] and len(a) >= 2: demo(a[1], a[2] if len(a) > 2 else None)      # the made-up 40 s film of Job 70 and its 8 stills
    elif a[:1] == ["demo81"] and len(a) >= 2: scene81(a[1], a[2] if len(a) > 2 else None)      # Job 81: the 20 s scene of the sock and the goat, and its strips
    elif a[:1] == ["memory"] and len(a) >= 2: memory(a[1])      # Job 81: the scene with a library of 60 drawings of 1024 pixels, on one process
    elif a[:1] == ["time"]: timing(float(a[a.index("--seconds") + 1]) if "--seconds" in a else 60.0)
    else: raise SystemExit("python -m whatifs.comicshots demo OUT.mp4 [STRIPS_DIR] | demo81 OUT.mp4 [STRIPS_DIR] | memory OUT.mp4 | demo40 OUT.mp4 [STILLS_DIR] | time [--seconds N]")
