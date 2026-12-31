"""THE STAGE'S SHELL: a long film drawn by our own stage (whatifs/stage, three.js in a headless browser), called like comicshots.film. See docs/CURRENT/SYSTEM.md."""
# `film` replaces comicshots.film for such films: the rows in a row with one place are a scene, a scene is its own file, a later run draws only what is missing or changed, and the scenes are joined without coding again. The rows' form: stagerows.py.
from __future__ import annotations

import contextlib, glob, hashlib, json, math, os, re, shutil, subprocess, tempfile

from whatifs import comicshots as CS, stagerows as SR, truecolour as TC
from whatifs.core import S, log, scrub

STAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage")
_SKIN_USED = []      # while laid_own lays a film's pictures: its script["skins"]["used"] (files() and the missing check read it, never the disk)
LAST = {"drawn": [], "kept": [], "notes": [], "rows": {}, "lacks": {}, "faults": [], "own_faults": []}      # what the last film() did: the scenes it drew, the scenes it found made, what it noted, the drawer's note of each row, the places and spots a scene lacked (by its first row), the paper's faults, the written own scenes the drawer could not use (their moment's number in each)


OUT_OK = (25, 30, 50, 60)       # STAGE_OUT_FPS: pictures a second drawn out of the paper (the paper itself stays at stagerows.FPS)
FRAME_S = 0.32                  # seconds one picture takes to draw on one machine (measured 26 Dec 2026: 434 pictures in 137 s)
SHARE_S = 1800.0                # most seconds one machine's share of a film should take: far under the drawing job's 150 minutes
_OUT_SAID = set()


_OUT_NOW = []      # while laid_own lays a film: its script["out_fps"] (every machine and later start then draws at the film's own rate, never the cell's)

def _out(v):
    """The out rate from a value (None = the laid film's own rate, else the cell): a whole 25, 30, 50 or 60, else 60 and a note."""
    raw = str(_OUT_NOW[-1]) if v is None and _OUT_NOW else str(S("STAGE_OUT_FPS") or "").strip() if v is None else str(v).strip()
    try: n = int(raw)
    except (TypeError, ValueError): n = None
    if n in OUT_OK: return n
    msg = f"STAGE_OUT_FPS {raw!r} is not 25, 30, 50 or 60: 60 pictures a second are drawn"
    if msg not in LAST["notes"]: LAST["notes"].append(msg)
    if raw not in _OUT_SAID: _OUT_SAID.add(raw); log(f"stage: {msg}", "WARN")
    return 60


def out_fps():
    """Pictures a second a film of the stage is drawn at (cell STAGE_OUT_FPS)."""
    return _out(None)


def _round_out(x25, out, fps=SR.FPS):
    """The out picture nearest paper frame x25 (half up), counted in the film's out pictures."""
    return (2 * int(x25) * int(out) + int(fps)) // (2 * int(fps))


def out_count(a, b, out=None, fps=SR.FPS):
    """How many out pictures paper frames a..b hold: the cuts partition the film's pictures, so nothing is gained or lost at a cut."""
    out = _out(out)
    return _round_out(b, out, fps) - _round_out(a, out, fps)


def out_index(paper, frame25):
    """The out picture (counted in this paper's file) nearest paper frame frame25 of it."""
    fps = int(paper.get("fps") or SR.FPS); out = int(paper.get("out_fps") or fps)
    ref25 = round(float(paper.get("t_ref", paper.get("t0", 0)) or 0) * fps)
    return _round_out(ref25 + int(frame25), out, fps) - int(paper.get("out0") or 0)


def machines(rows, clock, fps=SR.FPS, out=None):
    """How many machines a film is spread over: enough that one share's drawing (its pictures at FRAME_S) stays under SHARE_S; the count grows with the out rate."""
    total = sum(paper(rows, clock, k, fps, out=out)["out_frames"] for k in range(len(scenes(rows))))
    return max(1, math.ceil(total * FRAME_S / SHARE_S))


def own_files(script):
    """{w1..w6: its JS} of the written own scenes kept with this film in script["own"] (comicfilm's moments step); {} = none."""
    own = (script or {}).get("own") if isinstance(script, dict) else None
    files = own.get("files") if isinstance(own, dict) else None
    return {str(k): str(v) for k, v in files.items() if isinstance(v, str)} if isinstance(files, dict) else {}


def lay_own(script):
    """Write the film's own_w<n>.js into the stage folder (the drawer's own_mark, and its import of them, read them there); returns what was laid."""
    files = own_files(script)
    if files:
        from whatifs import ownscene as OW
        OW.lay(files, STAGE)
    return files


def clear_own(files):
    """Take the laid own_w1..w6 away again; a hand-typed own file is never touched (ownscene.clear)."""
    if files:
        from whatifs import ownscene as OW
        OW.clear(STAGE)


def _used_of(v):
    """A skins record (or a plain list of names) as a list of names."""
    if isinstance(v, dict): v = v.get("used")
    return [str(x) for x in v if isinstance(x, str) and x] if isinstance(v, (list, tuple)) else []


def _scene_extras(rows, groups, k, used):
    """The listed pictures of scene k: the painted skins of ITS places and lights (front, far, floor) and the heads of ITS persons,
    only those in `used` (the script's list, never what lies on this disk), in a fixed order every machine computes alike."""
    from whatifs import skins as SK
    have, out, persons = set(used), [], []
    for i in groups[k]:
        r = rows[i] if 0 <= i < len(rows) and isinstance(rows[i], dict) else {}
        for place in (r.get("place"), r.get("set")):
            if not place: continue
            for kind in SK.KINDS:
                n = SK.name(place, r.get("light") or "day", kind)
                if n in have and n not in out: out.append(n)
        for p in r.get("who") or []:
            if isinstance(p, dict) and p.get("person"):
                s = SK._slug(p["person"])
                if s not in persons: persons.append(s)
    for n in used:
        m = SK.HEAD_NAME.match(n) or SK.HEADS_NAME.match(n)
        if m and m.group(1) in persons and n not in out: out.append(n)
    return out


def missing_pictures(rows, k, used=None):
    """The listed pictures of scene k that are not laid in STAGE/painted where the drawer looks. No laid film (used empty): none."""
    used = _used_of(_SKIN_USED if used is None else used)
    if not used: return []
    folder = os.path.join(STAGE, "painted")
    return [n for n in _scene_extras(rows, scenes(rows), k, used) if not os.path.isfile(os.path.join(folder, n))]


@contextlib.contextmanager
def laid_own(script):
    """The film's written own scenes laid in the stage folder for the drawing inside, and taken away after, however it ends.
    Its painted pictures and heads (skins.lay, never bought here) are laid in STAGE/painted at the same time and taken away too."""
    files = lay_own(script)
    global _SKIN_USED
    prev = _SKIN_USED
    rate = script.get("out_fps") if isinstance(script, dict) else None
    try: rate = int(str(rate).strip())
    except (TypeError, ValueError): rate = None
    if rate not in OUT_OK: rate = None
    if rate is not None: _OUT_NOW.append(rate)
    try:
        from whatifs import skins as SK
        try: SK.lay(script, STAGE)
        except Exception as e: log(f"the painted pictures were not laid ({scrub(e)[:100]})", "WARN")
        _SKIN_USED = SK.used_names(script)
        yield
    finally:
        if rate is not None and _OUT_NOW: _OUT_NOW.pop()
        _SKIN_USED = prev
        try:
            from whatifs import skins as SK
            SK.unlay(STAGE)
        except Exception: pass
        clear_own(files)

SHAPE = TC.CODED      # a JPEG is full range and coded the old way, and says so; the pieces of a film are not, and they are joined as they are. It was told that every picture is full range: a finished scene, which is not, was pressed twice (black 8 became 23, white 250 became 231)
scenes = CS.scenes      # [[row indices]]: the rows in a row with one place


class NotDrawn(RuntimeError):
    """The stage could not draw it; the words say why."""


LAST_REPLY_AFTER_S, LAST_REPLY_MIN_S = 0.6, 1.5      # the last line a person says stays on his face for its whole length and so much more, at least that long in all
STILL_WATCH = ("idle", "listen", "sit")      # who only does this has no deed or walk of his own in a still world


def _still_free(row):
    """The persons of who with no action or walk of their own in this row: in a still world they hold the one moment."""
    who = row.get("who") or []; beats = row.get("beats") or []
    out = []
    for i, p in enumerate(who):
        if not isinstance(p, dict) or not p.get("person"): continue
        own = bool(p.get("to_spot") and p.get("to_spot") != p.get("spot")) or p.get("action") not in (None, *STILL_WATCH)
        own = own or any(isinstance(b, dict) and b.get("who") == i and b.get("action") not in (None, *STILL_WATCH) for b in beats)
        if not own: out.append(p["person"])
    return out


def _last_line(clock):
    """(line, who, t0, t1) of the last line of the film that a person says, else None."""
    words = clock.get("words") or []; best = None
    for i, ln in enumerate(clock.get("lines") or []):
        who = ln.get("who"); f, l = ln.get("first"), ln.get("last")
        if not who or not isinstance(f, int) or not isinstance(l, int) or not 0 <= f <= l < len(words): continue
        t0, t1 = float(words[f]["t0"]), float(words[l]["t1"])
        if t1 > t0: best = (i, str(who), t0, t1)
    return best


def _reply(rows, clock, fps, sp):
    """What the last reply needs: its line, speaker, the second it must be seen to and its shot; a fault when that shot is not on the speaker's face (face or waist on him, eyes counts as nearer than face)."""
    got = _last_line(clock)
    if not got or not sp: return None
    li, who, t0, t1 = got; need = max(t1 + LAST_REPLY_AFTER_S, t0 + LAST_REPLY_MIN_S)
    a, b = t0 * fps, t1 * fps
    seen = []
    for i, r in enumerate(rows):
        if i >= len(sp) or not isinstance(r, dict) or r.get("kind") == "insert": continue
        if sp[i][0] < b and sp[i][1] > a and any(isinstance(p, dict) and str(p.get("person") or "").lower() == who.lower() for p in r.get("who") or []): seen.append(i)
    if not seen:
        at = next((i for i, (x, y) in enumerate(sp) if x <= (a + b) / 2 < y), min(len(sp) - 1, max(0, int((a + b) / 2 / fps))))
        return {"line": li, "who": who, "t0": t0, "t1": t1, "need_end": need, "row": at,
                "fault": f"row {at}: the last reply by {who} is not seen on {who}'s face (no shot of the speaker under it)"}
    target = seen[-1]; r = rows[target]; cam = r.get("camera") or {}; on, size = str(cam.get("on") or ""), cam.get("size")
    fault = None
    if size not in ("eyes", "face", "waist") or not (on == "all" or on.lower() == who.lower()):
        fault = f"row {target}: the last reply by {who} is not seen on {who}'s face (camera {size} on {on or 'all'}; need face or waist on {who})"
    return {"line": li, "who": who, "t0": t0, "t1": t1, "need_end": need, "row": target, "fault": fault}


def _spans(rows, clock, fps=SR.FPS):
    """(spans, reply): the shots' frames, with the last reply held on its speaker: seconds are taken from the shots after it (the narrator's lines there), never added to the film."""
    sp = [list(x) for x in CS.spans(rows, clock, fps)]; info = _reply(rows, clock, fps, sp)
    if not info or info["row"] is None or info["row"] >= len(sp): return [tuple(x) for x in sp], info
    import math
    target = info["row"]; delta = int(math.ceil((info["need_end"] - sp[target][1] / fps) * fps - 1e-9))
    if delta <= 0: return [tuple(x) for x in sp], info
    durations = [y - x for x, y in sp]; left = delta
    for leave in (round(0.5 * fps), 1):
        for j in range(target + 1, len(sp)):
            if left <= 0: break
            take = min(left, max(0, durations[j] - leave)); durations[j] -= take; left -= take
        if left <= 0: break
    if left < delta:
        durations[target] += delta - left; at = sp[0][0]
        for j in range(len(sp)):
            sp[j] = [at, at + durations[j]]; at += durations[j]
        info = dict(info, **{"from": sp[target][0], "to": sp[target][1]})
    return [tuple(x) for x in sp], info


def _rare_eyes(rows, sp, fps):
    """The rows as they are drawn: a shot of the eyes within two minutes of the last one becomes a face. The rows given stay as they are."""
    out, last = [], None
    for r, (a, _) in zip(rows, sp):
        c = r.get("camera") or {}
        if c.get("size") == "eyes":
            if last is not None and a / fps - last < SR.EYES_EVERY_S: r = dict(r, camera=dict(c, size="face"))
            else: last = a / fps
        out.append(r)
    return out


def _reads(r):
    """Has this shot words or a number to read (an insert, a plate, a thing with words on it)?"""
    return r.get("kind") == "insert" or bool(r.get("insert")) or bool(r.get("plate")) or any(str(t.get("text") or "").strip() for t in r.get("things") or [])


def _plate_window(a, b, shot_a, shot_b, fps=SR.FPS):
    """[from, to] frames of a plate kept from segment a..b inside its shot: at most PLATE_MAX_S, at least PLATE_MIN_S where the shot allows."""
    if shot_b <= shot_a: return shot_a, shot_b
    dur = min(max(b - a, round(SR.PLATE_MIN_S * fps)), round(SR.PLATE_MAX_S * fps), shot_b - shot_a)
    start = a
    if start + dur > shot_b: start = max(shot_a, shot_b - dur)
    if start < shot_a: start = shot_a
    return start, min(shot_b, start + dur)


def _attach_plate(shot, pl, a, b, fps=SR.FPS):
    """pl (a make_plate dict) on this shot over segment a..b, with its window in frames. A countdown stands alone: it replaces any plate, and no other plate joins it."""
    frm, to = _plate_window(a, b, shot["from"], shot["to"], fps)
    item = dict(pl, **{"from": frm, "to": to})
    if SR.is_countdown_plate(item): shot["plate"] = [item]; return
    have = shot.get("plate")
    if any(SR.is_countdown_plate(x) for x in SR.plates_of(shot)): return
    if isinstance(have, list): have.append(item)
    elif isinstance(have, dict): shot["plate"] = [have, item]
    else: shot["plate"] = [item]


def protected(r, a, b, fps=SR.FPS):
    """[[first frame, frame after the last, whom it keeps still]] of the protected holds of a shot that runs from frame a to frame b, in time order; none runs past its shot."""
    got = [(a + int(at * (b - a) + 1e-9), secs, who) for at, secs, who in SR.holds(r)]      # never after its beat: what the beat changes waits for the end of the hold
    return sorted([x, min(b, x + round(secs * fps)), who] for x, secs, who in got if x < b)


def _dead(r, clock):
    """Everybody in this shot only stands or sits, and nobody in it speaks its line."""
    who = r.get("who") or []; L = clock.get("lines") or []; k = int(r.get("line") or 0); says = L[k].get("who") if k < len(L) else None
    return all(p.get("action") in SR.CALM and not p.get("to_spot") and p.get("person") != says for p in who)


def _count(rows): return sum(1 for r in rows if not r.get("own"))


def push_size(n, fps=SR.FPS):
    """How much of the picture a push of n frames goes in on: PUSH_RATE a frame for the first PUSH_S, half of it after that."""
    m = round(SR.PUSH_S * fps); return SR.PUSH_RATE * (min(n, m) + 0.5 * max(0, n - m))


def pushes(rows, clock, fps=SR.FPS):
    """{row: (first frame, frame after the last)} of the slow push in, laid by code on PUSH_SHARE of the shots (a moment typed by hand has a camera of its own and is not counted): first where the picture would
    stand dead (_dead), the rest spread evenly over those that may have one: not while words or a number are read beside a person, not in a held picture, not in the last picture, not where the camera moves already."""
    sp = _spans(rows, clock, fps)[0]; held = [(round(x * fps), round(y * fps)) for x, y in clock.get("held") or []]; free, sure = {}, {}
    held += [(x, y) for r, (a, b) in zip(rows, sp) for x, y, _who in protected(r, a, b, fps)]      # no push in a protected hold either
    for i, (r, (a, b)) in enumerate(zip(rows, sp)):
        thing = not r.get("who") and r.get("kind") != "insert" and not r.get("insert")
        if i == len(rows) - 1 or r.get("own") or _reads(r) and not thing or (r.get("camera") or {}).get("move") != "still": continue
        for x, y in sorted(h for h in held if h[0] < b and h[1] > a):      # before the held picture, else after it
            if x - a >= SR.PUSH_SHORT_S * fps: b = x; break
            a = max(a, y)
        if b - a >= SR.PUSH_SHORT_S * fps: (sure if thing or _dead(r, clock) else free)[i] = (a, b if thing or _dead(r, clock) else min(b, max(a + round(SR.PUSH_S * fps), b - round(SR.PUSH_STAND_S * fps))))
    want = min(1.0, max(0.0, SR.PUSH_SHARE * _count(rows) - len(sure)) / len(free)) if free else 0.0; out, owed = dict(sure), 0.5
    for i, x in free.items():
        owed += want
        if owed >= 1.0 - 1e-9: owed -= 1.0; out[i] = x
    return dict(sorted(out.items()))


HIT_ACTIONS = {"hit": 8, "slap": 11, "slap_note": 11, "stick": 11, "fall": 12, "fall_flat": 12, "stop_short": 28}
WALK_ACTIONS = {"walk", "run", "walk_rec", "sneak"}
PUNCH_GAP_S = 12.0              # at most one punch in 12 s
DRAW_BACK_GAP_S = 60.0          # at most one draw back in 60 s
TURN_ROUND_MAX = 3              # at most three turn rounds a film
CUT_GUARD_S = 0.4               # no move in the first 0.4 s after a cut except follow


def _line_of(r, clock):
    L = clock.get("lines") or []; k = int(r.get("line") or 0)
    return L[k] if 0 <= k < len(L) else {}


def _hit_frame(r, ln, dur_f, fps):
    """(frame offset from shot start, is_physical_action) of a hit moment in row r, or (None, False)."""
    for b in sorted(r.get("beats") or [], key=lambda x: float(x.get("at") or 0)):
        act = str(b.get("action") or "").strip()
        if act in HIT_ACTIONS:
            return round(float(b.get("at") or 0) * dur_f) + round(HIT_ACTIONS[act] * fps / 25), True
    for p in r.get("who") or []:
        act = str(p.get("action") or "").strip()
        if act in HIT_ACTIONS:
            return round(HIT_ACTIONS[act] * fps / 25), True
    if ln.get("strike") or r.get("strike"):
        return max(round(CUT_GUARD_S * fps), round(0.35 * dur_f)), False
    return None, False


def _draw_back_focus(r, ln):
    """Primary subject to begin near for a draw_back: speaker, camera target, first person, or first thing."""
    cam_on = (r.get("camera") or {}).get("on")
    who = [p.get("person") for p in r.get("who") or [] if p.get("person")]
    speaker = ln.get("who")
    if speaker and speaker in who: return speaker
    if cam_on and cam_on != "all" and cam_on in who: return cam_on
    if who: return who[0]
    things = [SR.thing_name(t.get("what")) for t in r.get("things") or [] if isinstance(t, dict) and t.get("what")]
    return things[0] if things else None


def moves(rows, clock, fps=SR.FPS):
    """{row: move_spec} of story camera moves laid by code beside pushes:
    1. follow (one person walks/runs to another spot, 5-frame lag, lead air);
    2. punch (hit moment >=0.4s after cut, 7% nearer in 3 frames, <=1 per 12s);
    3. draw_back (pay/answer/turning hurt, 1.2-2s pull back from face/thing, <=1 per 60s);
    4. turn_round (climax or warm/wonder >3s, 10-16 deg arc, <=3 per film).
    Never overrides an explicit camera.move, never touches own rows, never while words/numbers are read, never two moves in one row."""
    sp = _spans(rows, clock, fps)[0]
    cut_guard = round(CUT_GUARD_S * fps)
    out = {}
    last_punch_s = None
    last_back_s = None
    round_n = 0
    for i, (r, (a, b)) in enumerate(zip(rows, sp)):
        if r.get("own"): continue
        cam = r.get("camera") or {}
        if cam.get("move") not in (None, "", "still"): continue
        ln = _line_of(r, clock)
        if _reads(r) or str(ln.get("shown") or "").strip(): continue
        dur_f = b - a
        dur_s = dur_f / fps
        if dur_f < 6: continue
        # 1. FOLLOW: exactly one person walks/runs to another spot
        walkers = [p for p in (r.get("who") or []) if p.get("to_spot") and p.get("to_spot") != p.get("spot") and str(p.get("action") or "") in WALK_ACTIONS]
        if len(walkers) == 1:
            w = walkers[0]["person"]
            if cam.get("on") in (None, "", "all", w):
                out[i] = {"move": "follow", "who": w, "lag": 5, "lead": 0.14}
                continue
        # 2a. PUNCH on explicit physical hit action (hit, slap, stick, stop_short, fall)
        hit_f, is_act = _hit_frame(r, ln, dur_f, fps)
        if is_act and hit_f is not None and hit_f >= cut_guard and hit_f + 3 <= dur_f:
            hit_s = (a + hit_f) / fps
            if last_punch_s is None or hit_s - last_punch_s >= PUNCH_GAP_S - 1e-6:
                out[i] = {"move": "punch", "at": int(hit_f), "frames": 3, "near": 0.07}
                last_punch_s = hit_s
                continue
        # 4. TURN ROUND: climax, or felt "warm"/"wonder" lasting over 3 s (<=3 per film)
        felt = str(ln.get("felt") or r.get("felt") or "").strip().lower()
        is_climax = bool(ln.get("climax") or r.get("climax"))
        if round_n < TURN_ROUND_MAX and (is_climax and dur_s >= 1.6 or felt in ("warm", "wonder") and dur_s > 3.0):
            if dur_f > cut_guard + 10:
                out[i] = {"move": "turn_round", "from": cut_guard, "to": dur_f, "deg": 13}
                round_n += 1
                continue
        # 3. DRAW BACK: pay, answer, or turning hurt (1.2..2.0 s, <=1 per 60 s)
        has_pay = bool(str(ln.get("pay") or r.get("pay") or "").strip())
        has_ans = bool(ln.get("answer") or r.get("answer"))
        has_hurt = bool(ln.get("hurt") or r.get("hurt"))
        if (has_pay or has_ans or has_hurt) and dur_s >= CUT_GUARD_S + 1.2:
            if last_back_s is None or a / fps - last_back_s >= DRAW_BACK_GAP_S - 1e-6:
                back_s = min(2.0, max(1.2, dur_s - CUT_GUARD_S - 0.3))
                back_f = round(back_s * fps)
                if cut_guard + back_f <= dur_f:
                    out[i] = {"move": "draw_back", "from": cut_guard, "to": cut_guard + back_f, "focus": _draw_back_focus(r, ln)}
                    last_back_s = a / fps
                    continue
        # 2b. PUNCH on line strike (when no physical action/climax/draw_back claimed this row)
        if not is_act and hit_f is not None and hit_f >= cut_guard and hit_f + 3 <= dur_f:
            hit_s = (a + hit_f) / fps
            if last_punch_s is None or hit_s - last_punch_s >= PUNCH_GAP_S - 1e-6:
                out[i] = {"move": "punch", "at": int(hit_f), "frames": 3, "near": 0.07}
                last_punch_s = hit_s
                continue
    return out


def pushed_share(rows, clock, fps=SR.FPS):
    """What part of the shots has the slow push in."""
    return len(pushes(rows, clock, fps)) / max(1, _count(rows))


def paper(rows, clock, k, fps=SR.FPS, bare=False, out=None):
    """What the drawer needs of scene k. Frames are rounded on the film's clock and then counted from the scene's first, so the scenes add up to the film's length exactly.
    bare = as the other side of a dive is carried in its neighbour's paper: it says where it dives and carries no paper itself.
    fps is the paper's own rate (stagerows.FPS); out is the rate the pictures are drawn at (the cell), counted from the film's first picture so the scenes partition it."""
    out = _out(out)
    if any((r.get("camera") or {}).get("join") == "dive" for r in rows):      # the dive's law on the film's real clock, whoever wrote the rows
        from whatifs import stagewrite as SW
        rows = SW.dive_law(rows, clock, fps)
    rows = [SR.touch_law(r) for r in rows]      # reach and seat on the film's rows, whoever wrote them (stagerows.touch_law; settle already mends the writer's rows under continuity)
    whole = film = rows; g = scenes(rows)[k]; sp, reply = _spans(rows, clock, fps); rows = [SR.clean(r) for r in _rare_eyes(rows, sp, fps)]; a, b = sp[g[0]][0], sp[g[-1]][1]; t0, t1 = a / fps, b / fps
    shots = [dict(rows[i], row=i, **{"from": sp[i][0] - a, "to": sp[i][1] - a}) for i in g]
    for s in shots:      # a thing under another name is the stage's thing (stagerows.thing_name, as stagewrite.norm reads it): a row drawn straight, without the writer's norm, is read the same
        s.pop("does", None); s.pop("still_why", None)      # TELLS (27 Dec 2026): kept in the script, never drawn as text
        if isinstance(s.get("things"), list): s["things"] = [dict(t, what=SR.thing_name(t.get("what"))) if isinstance(t, dict) else t for t in s["things"]]
        if isinstance(s.get("who"), list):
            def _who(p):
                if not isinstance(p, dict): return p
                q = dict(p, holds=SR.thing_name(p.get("holds")), target=SR.thing_name(p.get("target")))
                w = SR.wears_of(p.get("wears"))      # what he wears for this row (stagerows.WEARS), read the same drawn straight as through the writer's norm; without it no key is added
                if w: q["wears"] = list(w)
                else: q.pop("wears", None)
                return q
            s["who"] = [_who(p) for p in s["who"]]
        if isinstance(s.get("camera"), dict): s["camera"] = dict(s["camera"], on=SR.thing_name(s["camera"].get("on")), **({"past": SR.thing_name(s["camera"]["past"])} if s["camera"].get("past") else {}))
        if (s.get("camera") or {}).get("join") == "dive": s["camera"]["into"] = SR.thing_name(s["camera"]["into"])
        if isinstance(s.get("beats"), list): s["beats"] = [dict(b, faces=SR.thing_name(b.get("faces"))) if isinstance(b, dict) else b for b in s["beats"]]
    for x, y in clock.get("held") or []:      # the held picture of a big moment, in the shot it begins in
        x, y = round(x * fps) - a, round(y * fps) - a; s = next((s for s in shots if s["from"] <= x < s["to"]), None)
        if s and min(y, s["to"]) > x: s.setdefault("held", []).append([x, min(y, s["to"])])
    nxt = rows[g[-1] + 1] if g[-1] + 1 < len(rows) else None      # a whip into the next scene (another place): this scene's last shot turns away too (paper.js: whip_out)
    join = (nxt or {}).get("camera", {}).get("join")
    if shots and join and join != "dive": shots[-1]["whip_out"] = join
    if shots and join == "dive": shots[-1]["dive_out"] = {"into": SR.thing_name(nxt["camera"]["into"])}
    for i, (x, y) in pushes(rows, clock, fps).items():
        if i in g: shots[i - g[0]]["push"] = [x - a, y - a, round(push_size(y - x, fps), 5)]      # from, to, how much of the picture in all
    for i, mv in moves(rows, clock, fps).items():
        if i in g: shots[i - g[0]]["cam_move"] = mv
    for s in shots:      # a writer plate gets its window in this scene's frames (from its shot's start, unless it brings its own); no plate, no key: such a paper is exactly as before
        if s.get("kind") == "insert": continue
        pls = SR.only_countdown(SR.plates_of(s))      # a shot with a countdown shows no other plate
        if pls: s["plate"] = [dict({"what": p.get("what"), "text": p.get("text"), "with": p.get("with") or ""}, **{"from": a1, "to": b1}) for p in pls for a1, b1 in [_plate_window(p["from"] if isinstance(p.get("from"), (int, float)) else s["from"], p["to"] if isinstance(p.get("to"), (int, float)) else s["to"], s["from"], s["to"], fps)]]
        elif "plate" in s: del s["plate"]
    kept, extend_next = [], {}      # an insert row becomes a plate on the shot before it (else the next), or onto its thing where the scene has it; a number for no number is left out: the shot before, else the next, goes on over its seconds
    for idx, s in enumerate(shots):
        if s.get("kind") == "insert":
            ins = s.get("insert"); prev = kept[-1] if kept else None; nxt = next((x for x in shots[idx + 1:] if x.get("kind") != "insert"), None)
            if not isinstance(ins, dict) or not str(ins.get("text") or "").strip() or SR.bad_number_plate(ins):
                if prev is not None: prev["to"] = s["to"]
                elif nxt is not None: extend_next[id(nxt)] = min(extend_next.get(id(nxt), s["from"]), s["from"])
                continue
            hit = None
            for cand in (prev, nxt):
                if cand is not None and (m := SR.thing_for_insert(ins, cand)): hit = (cand, m); break
            if hit:
                SR.apply_insert_thing(hit[0], ins, hit[1])
                if hit[0] is prev: prev["to"] = s["to"]
                elif nxt is not None: extend_next[id(nxt)] = min(extend_next.get(id(nxt), s["from"]), s["from"])
                continue
            if prev is not None:
                prev["to"] = s["to"]; _attach_plate(prev, SR.make_plate(ins), s["from"], s["to"], fps)
            elif nxt is not None:
                extend_next[id(nxt)] = min(extend_next.get(id(nxt), s["from"]), s["from"]); nxt["from"] = extend_next[id(nxt)]; _attach_plate(nxt, SR.make_plate(ins), s["from"], s["to"], fps)
            continue
        if id(s) in extend_next: s["from"] = extend_next.pop(id(s))
        kept.append(s)
    if kept: shots = kept
    turns = lambda join: 0 if not join else SR.DIVE_FRAMES if join == "dive" else 4
    n = 0
    while n < len(shots):      # a run of still_world shots holds one moment: still_at is the run's first frame, the same from shot to shot, whichever camera looks
        if shots[n].get("still_world") is not True: n += 1; continue
        m = n
        while m < len(shots) and shots[m].get("still_world") is True: m += 1
        for s in shots[n:m]:
            s["still_at"] = shots[n]["from"]; s["still_until"] = shots[m - 1]["to"]; s["still_free"] = _still_free(s)
        n = m
    for n, s in enumerate(shots):      # the protected holds (shot.js paused); a whip's four frames stay the camera's, a dive's nine
        turns_in = turns((s.get("camera") or {}).get("join"))
        turns_out = turns((shots[n + 1].get("camera") or {}).get("join") if n + 1 < len(shots) else "dive" if s.get("dive_out") else s.get("whip_out"))
        got = [[max(x, s["from"] + turns_in), min(y, s["to"] - turns_out), who] for x, y, who in protected(s, s["from"], s["to"], fps)]
        if got := [h for h in got if h[1] > h[0]]: s["protect"] = got
    if shots and k and (shots[0].get("camera") or {}).get("join") == "dive": shots[0]["dive_in"] = {}
    for s, key, other in ((shots[0], "dive_in", k - 1), (shots[-1], "dive_out", k + 1)) if shots and not bare else ():      # the two pictures mix at the cut: each side carries the other's paper (draw.mjs draws the still)
        if key in s:
            q = paper(whole, clock, other, fps, bare=True); s[key] = dict(s[key], paper=q, mark=stage_mark(q["place"]) + own_mark(q["shots"]))
    said = []
    for w, ln in zip(clock.get("words") or [], CS._line_of(clock)):
        who = None if ln is None else clock["lines"][ln].get("who")      # the narrator has no name here: he moves no mouth
        if who and w["t1"] > t0 and w["t0"] < t1: said.append({"who": who, "w": w.get("w") or "", "t0": round(max(w["t0"], t0) - t0, 3), "t1": round(min(w["t1"], t1) - t0, 3)})
    out = {"fps": fps, "out_fps": out, "out0": _round_out(a, out, fps), "out_frames": _round_out(b, out, fps) - _round_out(a, out, fps), "place": rows[g[0]].get("set") or rows[g[0]].get("place"), "frames": b - a, "t0": t0, "shots": shots, "said": said, "leads": 1 if S("LIGHT_LEADS_ON", bool) else 0, "effects": 1 if S("STAGE_EFFECTS_ON", bool) else 0, "alive": S("ACT_LAYER_ON", bool), **SR.life([rows[i] for i in g])}      # its "crowd" stands in every shot that has none of its own (people_crowd.js)
    if reply and reply["row"] in g:
        out["last_reply"] = {"line": reply["line"], "who": reply["who"], "row": reply["row"], "t0": reply["t0"], "t1": reply["t1"],
                             "need_end": round(reply["need_end"], 3), "from": sp[reply["row"]][0], "to": sp[reply["row"]][1]}
        if reply.get("fault"): out["faults"] = [reply["fault"]]
    return out


def ready():
    """Said before the first frame: what this machine lacks."""
    if not shutil.which("node"): raise NotDrawn("node is not installed on this machine, and the stage draws with it")
    if not os.path.isdir(os.path.join(STAGE, "node_modules", "three")): raise NotDrawn("three.js is not installed: run npm ci in whatifs/stage")


def run_draw(paper, out, a, b, procs=2, gl="", limit=5000, size=(), more=()):
    """Frames a to b of a scene paper into the folder out, by draw.mjs; its last line says how it went."""
    ready()
    cmd = ["node", os.path.join(STAGE, "draw.mjs"), f"paper={paper}", f"out={out}", f"from={a}", f"to={b}", f"procs={procs}", f"limit={limit}", *([f"gl={gl}"] if gl else []), *([f"w={size[0]}", f"h={size[1]}"] if size else []), *more]
    try: r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit + 120, env=dict(os.environ, STAGE_PAINTED=os.path.join(STAGE, "painted")))      # a little more: the drawer stops itself first; the painted pictures lie in STAGE/painted where the drawer looks
    except subprocess.TimeoutExpired: raise NotDrawn(f"the drawer did not end within {limit + 120} seconds")
    lines = [x for x in (r.stdout or "").splitlines() if x.strip()]
    try: got = json.loads(lines[-1]); missing, black = int(got["missing"]), int(got["black"])
    except (IndexError, KeyError, TypeError, ValueError): raise NotDrawn(f"the drawer gave no report: {((r.stderr or '').strip() or (lines[-1] if lines else 'it said nothing'))[-600:]}")
    if missing: raise NotDrawn(f"{missing} frames are missing: {got.get('why') or 'no reason given'}")
    if black: raise NotDrawn(f"{black} black pictures")
    return got


def stage_mark(place):
    """What draws a scene of this place: a change in it draws the scene anew; another place's room does not."""
    h = hashlib.md5()
    for f in sorted(glob.glob(os.path.join(glob.escape(STAGE), "*.js")), key=os.path.basename):
        n = os.path.basename(f)
        if n == "cover.js" or n.startswith("place_") and n != f"place_{place}.js" or n.startswith("own_"): continue      # the cover's drawer draws no scene; a moment typed by hand: own_mark
        with open(f, "rb") as s: h.update(n.encode() + b"\0" + s.read() + b"\0")
    return h.hexdigest()[:12]


def own_mark(shots):
    """The files of the moments typed by hand that these shots name, and those they take from (own_stop_again.js is own_stop.js come back to): only their scenes are drawn anew when one changes, comes or goes."""
    h = hashlib.md5(); names = SR.own_names(shots); todo = list(names)
    for n in todo:                                                             # todo grows by what each file takes from
        f = os.path.join(STAGE, f"own_{n}.js"); h.update(n.encode() + b"\0")
        if os.path.isfile(f):
            with open(f, "rb") as s: b = s.read()
            h.update(b + b"\0"); todo += [m for m in re.findall(r"from './own_([a-z0-9_]+)\.js'", b.decode("utf-8", "replace")) if m not in todo]
    return h.hexdigest()[:12] if names else ""


def files(rows, clock, fps=SR.FPS, size=(), skins=None, out=None):
    """The file name of each scene: the same name = the same pictures (its paper and the drawer's code are in it). A scene's name also
    carries the names of the listed painted pictures and heads of ITS place and light and ITS persons (skins = the film's used list;
    None = the laid film's, from laid_own): a painted picture that changes draws the scene anew, on every machine alike. A scene
    with none of them keeps exactly the name it had without skins."""
    P = [paper(rows, clock, k, fps, out=out) for k in range(len(scenes(rows)))]
    groups = scenes(rows); used = _used_of(_SKIN_USED if skins is None else skins)
    extras = [_scene_extras(rows, groups, k, used) if used else [] for k in range(len(P))]
    tag = "" if not size or tuple(size) == (1920, 1080) else f"|{size[0]}x{size[1]}"
    names = []
    for k, p in enumerate(P):
        ex = list(extras[k]); shots = p.get("shots") or []
        def add(j):
            for n in extras[j]:
                if n not in ex: ex.append(n)
        if k > 0 and shots and (shots[0].get("camera") or {}).get("join") == "dive": add(k - 1)      # a dive mixes the neighbour's picture in
        if k + 1 < len(P) and shots and shots[-1].get("dive_out"): add(k + 1)
        extra = "|painted:" + ",".join(ex) if ex else ""
        names.append(f"scene{k:03d}_" + hashlib.md5((json.dumps(p, sort_keys=True) + stage_mark(p["place"]) + own_mark(p["shots"]) + tag + extra + SHAPE).encode()).hexdigest()[:12] + ".mp4")
    return names


def shares(rows, clock, n, fps=SR.FPS, out=None):
    """[the scenes of machine 0, of machine 1, ...]: the longest first, each to the machine with the fewest pictures so far; the same answer on every machine."""
    frames = [paper(rows, clock, k, fps, out=out)["out_frames"] for k in range(len(scenes(rows)))]; load, whose = [0] * n, [set() for _ in range(n)]
    for i in sorted(range(len(frames)), key=lambda i: (-frames[i], i)): m = load.index(min(load)); load[m] += frames[i]; whose[m].add(i)
    return whose


def draw(rows, clock, k, path, fps=SR.FPS, size=(), out=None):
    """Scene k alone, into path. size = drawn smaller and enlarged to the film's own shape (where a machine's minutes are counted).
    A listed painted picture that could not be brought is not drawn plain in silence: NotDrawn names it."""
    if miss := missing_pictures(rows, k): raise NotDrawn(f"the painted picture {miss[0]} is missing")
    _draw_scene(paper(rows, clock, k, fps, out=out), path, None, **({"size": size} if size else {}))


def code_words(fps, size=()):
    """ffmpeg's words between a scene's pictures and its file, at fps pictures a second: the one shape all film pieces have. At 50 or 60 a second the coding aims at 16 Mbit/s (12 to 16 is what 1080p60 asks) at level 4.2; at 25 and 30 it is AS before."""
    if not size or tuple(size) == (1920, 1080): scale = ""
    elif size[1] > size[0]: scale = f"scale={size[0]}:{size[1]}:flags=lanczos,"
    else: scale = "scale=1920:1080:flags=lanczos,"
    c = list(CS._code(fps))
    if fps >= 50:
        i = c.index("-crf"); del c[i:i + 2]
        c += ["-b:v", "16M", "-maxrate", "16M", "-bufsize", "32M", "-level", "4.2"]
    return ["-vf", scale + SHAPE, *c, *TC.TAGS]


def note_file(p, got, path):
    """A scene's notes beside its film, by film row."""
    with open(path[:-4] + ".json", "w", encoding="utf-8", newline="\n") as f: json.dump({str(p["shots"][int(i)]["row"]) if i.isdigit() else i: v for i, v in got.items()}, f)


def _draw_scene(p, path, procs, size=()):
    """One scene as its own file, in the one shape all film pieces have: written beside, then put in its place, so a stopped run leaves no half scene. Its notes lie beside it, by film row."""
    tmp = tempfile.mkdtemp(prefix="stage_"); part = path + ".part.mp4"
    try:
        sheet = os.path.join(tmp, "paper.json"); frames = os.path.join(tmp, "frames")
        with open(sheet, "w", encoding="utf-8", newline="\n") as f: json.dump(p, f)
        run_draw(sheet, frames, 0, p.get("out_frames", p["frames"]), **({} if procs is None else {"procs": procs}), **({"size": size} if size else {}))
        noted = os.path.join(frames, "notes.json"); got = {}
        if os.path.isfile(noted):
            with open(noted, encoding="utf-8") as f: got = json.load(f)
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{p.get('out_fps', p['fps']):g}", "-i", os.path.join(frames, "f%05d.jpg"), *code_words(p.get("out_fps", p["fps"]), size), part], capture_output=True, text=True, errors="replace")
        if r.returncode: raise NotDrawn(f"its file could not be written: {(r.stderr or '').strip()[-600:]}")
        note_file(p, got, path)
        os.replace(part, path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.exists(part): os.remove(part)


def joined_list(paths):
    """The list ffmpeg joins these scene files by, each with its own length from its frames (RULES 38 (b): by the length the container reports, one frame was lost at each seam)."""
    out = []
    for x in paths:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets,r_frame_rate", "-of", "json", str(x)], capture_output=True, text=True, timeout=300, check=True)
        s = json.loads(r.stdout)["streams"][0]; a, b = (int(v) for v in s["r_frame_rate"].split("/"))
        out.append(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") + f"duration {int(s['nb_read_packets']) * b / a:.9f}\n")
    return "".join(out)

def film(rows, places, clock, out, lib=None, fps=SR.FPS, procs=None, notes=None, share=None, size=(), out_fps=None):
    """The film without sound, as long as the clock's end, to the frame. A scene whose file is there for the same paper and the same drawer is not drawn again, so a later run goes on where one stopped. share=(k, n): only the scenes of
    machine k of n are drawn, nothing is joined and "" comes back. places and lib are not needed here (the rooms are the stage's own); they keep comicshots.film's call."""
    sz = () if not size or tuple(size) == (1920, 1080) else tuple(size)
    notes = notes if notes is not None else []; parts = out + ".scenes"; os.makedirs(parts, exist_ok=True)
    LAST.update(drawn=[], kept=[], notes=notes, rows={}, lacks={}, faults=[], own_faults=[])
    papers = [paper(rows, clock, k, fps, out=out_fps) for k in range(len(scenes(rows)))]; names = files(rows, clock, fps, size=sz, out=out_fps); paths = [os.path.join(parts, n) for n in names]
    mine = range(len(papers)) if share is None else shares(rows, clock, share[1], fps, out=out_fps)[share[0]]
    for k, (p, path) in enumerate(zip(papers, paths)):      # one after another: draw.mjs itself uses two browsers
        for f in p.get("faults") or []:
            if f not in LAST["faults"]: LAST["faults"].append(f)
            if f not in notes: notes.append(f)
        if k not in mine: continue
        if os.path.isfile(path): LAST["kept"].append(k)
        else:
            try:
                if miss := missing_pictures(rows, k): raise NotDrawn(f"the painted picture {miss[0]} is missing")
                _draw_scene(p, path, procs, size=sz)
            except NotDrawn as e: raise NotDrawn(f"scene {k} ({p['place']}): {e}") from e
            LAST["drawn"].append(k)
            for n in os.listdir(parts):
                if n.startswith(f"scene{k:03d}_") and not n.startswith(names[k][:-4]): os.remove(os.path.join(parts, n))      # what earlier rows or an earlier drawer made of this scene
        if os.path.isfile(path[:-4] + ".json"):
            with open(path[:-4] + ".json", encoding="utf-8") as f: got = json.load(f)
            lacked = got.pop("lacks", None) or {}
            for x in lacked:      # drawn with a plain stand-in
                if f"the stage lacks {x}" not in notes: notes.append(f"the stage lacks {x}")
                if x.startswith("own ") and x not in LAST["own_faults"]: LAST["own_faults"].append(x)      # a written own scene the drawer could not use: the plain row was drawn; the fault stands in the film's record
            wrong = sorted(x for x in lacked if x.startswith(("place ", "spot ")))      # a room or a spot that is not there makes a wrong film: comiccheck fails it
            if wrong: LAST["lacks"][str(p["shots"][0]["row"])] = wrong
            for x in got.values():      # which run the drawer filmed from another view than written (paper.js, the good side)
                if isinstance(x, dict) and x.get("side") and f"the stage's side, {x['side']}" not in notes: notes.append(f"the stage's side, {x['side']}")
            LAST["rows"].update(got)
    if share is not None: return ""
    lst = out + ".list.txt"
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write(joined_list(paths))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-an", "-movflags", "+faststart", out], check=True, timeout=900)
    return out
