"""A LONG FILM MADE OF PAINTINGS: a finished script and its clock become painter sheets, painted shots and silent.mp4 by paintshot, shared over the machines like the stage's scenes. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import contextlib
import datetime as dt, copy, hashlib, json, math, multiprocessing as _mp, os, re, shutil, subprocess, tempfile

from whatifs.core import S, log, scrub

LAST = {"drawn": [], "kept": [], "notes": []}      # what the last film() did, by segment, as comicstage.LAST does by scene


def on():
    """Is the painted road on (the cell PAINTED_ON)? Off, nothing here is asked or drawn."""
    return bool(S("PAINTED_ON", bool))


def _staged(script):
    return isinstance(script, dict) and script.get("drawer") == "stage"


def _desk(p, script):
    """A desk paper that says it is painted (on the paper, its plan or its script, the word true)."""
    if not isinstance(p, dict) or not p.get("desk"):
        return False
    for d in (p, p.get("plan") if isinstance(p.get("plan"), dict) else {}, script if isinstance(script, dict) else {},
              (script.get("paper") or {}) if isinstance(script, dict) and isinstance(script.get("paper"), dict) else {}):
        if isinstance(d, dict) and d.get("painted") is True:
            return True
    return False


def wanted(p, script):
    """May this film be made as paintings: the cell on, the film one the pipeline writes itself (its drawer is the stage) or a desk paper that says painted, and the way back not already taken on an earlier job."""
    if not on() or not isinstance(script, dict):
        return False
    if script.get("painted") is None and "painted" in script:
        return False
    return _staged(script) or _desk(p, script)


def is_painted(script):
    """Is this script a painted film (its painted place stands, however the cell stands today)?"""
    painted = (script or {}).get("painted") if isinstance(script, dict) else None
    return isinstance(painted, dict)


# Cautious until three real films have paid (their mean then replaces these): the measured sizes came from lean fake answers, with no thinking counted.
PART_USUAL_INR, SHEETS_USUAL_INR = 10.0, 6.0      # one part of the shots; the sheet ask
LINES_USUAL = 150                                 # a long film's lines while its script is not counted


def shot_parts(lines=None):
    """How many asks the shots take: one a part of PART_LINES lines."""
    from whatifs import paintplan as PP
    return max(1, math.ceil(int(lines or LINES_USUAL) / PP.PART_LINES))


def ask_usual(step):
    """One painter ask at its usual price: the shots' real bill is a film's sum over its parts, so it is shared out over them. A flowing film's shots are its scene director's (scenedirector)."""
    from whatifs import comicwrite as CW, paintplan as PP, realprice, scenedirector as SD
    n = shot_parts() if step == PP.SHOTS_STEP else 1
    guess = CW.inr(PART_USUAL_INR if step == PP.SHOTS_STEP else SHEETS_USUAL_INR)
    return realprice.usual(step, guess * n + (SD.usual_more_inr() if step == PP.SHOTS_STEP else 0.0)) / n


def _paid_before(step):
    """What one film's asks of this step really cost, the mean of the last three films; None while none is measured."""
    from whatifs.core import store
    films = {}
    for r in store().rows("Cost_Log"):
        if str(r.get("role") or "").startswith(step + ":") and str(r.get("basis") or "").startswith("measured"):
            try:
                ep = str(r.get("episode_id") or "")
                films[ep] = films.get(ep, 0.0) + float(r.get("inr") or 0) / ((S("PRICE_BATCH_DISCOUNT", float) or 1.0) if r.get("basis") == "measured_batch" else 1.0)      # an order at half price says the step's full price (as realprice.usual)
            except (TypeError, ValueError):
                continue
    last = [x for x in films.values() if x > 0][-3:]
    return round(sum(last) / len(last), 2) if last else None


def shots_ordered_inr(fid):
    """What a film's director has cost so far where its scenes were ordered at half price (else 0, as ever): its parts come home over several visits, and what is paid is not held for them a second time."""
    from whatifs.core import cost_rows, flush_costs, store
    from whatifs import models as M, paintplan as PP
    if not any(str(r.get("key")).startswith(f"{M.LATER}{fid}|flow|") for r in store().rows("Text_Batches")): return 0.0
    flush_costs(); return sum(float(r.get("inr") or 0) for r in cost_rows() if str(r.get("episode_id") or "").split("|")[0] == fid and str(r.get("role") or "").startswith(PP.SHOTS_STEP + ":"))


@contextlib.contextmanager
def _booked_as(step):
    """The costs of the asks inside are written under this step, so the next forecast can read them."""
    from whatifs import models as M
    was = getattr(M.COST_AS, "name", "")
    M.COST_AS.name = step
    try:
        yield
    finally:
        M.COST_AS.name = was


def paint_asks_inr(most=False, lines=None):
    """paintplan's asks (one for the sheets, one a part for the shots) at today's prices: usual (what the last films paid, else the cautious figure), or each ask at its most."""
    from whatifs import paintplan as PP, supervisor as SUP
    parts = shot_parts(lines)
    if not most:
        sheets, shots = _paid_before(PP.SHEETS_STEP), _paid_before(PP.SHOTS_STEP)
        return round((sheets if sheets is not None else ask_usual(PP.SHEETS_STEP)) + (shots if shots is not None else parts * ask_usual(PP.SHOTS_STEP)) + SUP.usual_inr(), 2)
    from whatifs import scenedirector as SD
    return round(_ask_most(PP.SHEETS_STEP) + parts * _ask_most(PP.SHOTS_STEP) + SD.most_more_inr(parts) + SUP.most_inr(), 2)


def sheets_carried(p):
    """How many painter sheets the film's own stop still carries, counted as the sheet ask's own gate counts them (_sheet_purse): never more than PAINT_SHEETS_MAX,
    never under comicfilm.SHEETS_LEAST - a list longer than the money would leave a quarter of it unpainted, and then there is no film."""
    from whatifs import comicfilm as CF, paintalive as PA, paintplan as PP
    n, short = PP._max(), PA.looks_inr(1, False) if PA.on() else 0.0      # its Short's look at its own moving views: without it the Short stands still and is not made
    while n > CF.SHEETS_LEAST:
        with PP.carried(n): purse = _sheet_purse(p); ask = _ask_most(PP.SHEETS_STEP) * (0.5 if CF._masters_wait(p) else 1.0)
        if CF._had(p["id"]) + max(float(getattr(purse, "all_usual", 0.0) or 0.0), ask + purse.keep) + short <= purse.stop + 1e-9: break      # both gates of the ask (paintplan._PaintPurse)
        n -= 1
    return n


def _ask_most(step, sheets=()):
    from whatifs import comicwrite as CW, paintplan as PP
    if step == PP.SHEETS_STEP:
        return CW.most(PP.PAINT_ROLE, PP.sheets_system(), "", CW.sized(PP.PAINT_ROLE, PP.SHEETS_INR, PP.sheets_system(), ""))
    return CW.most(PP.PAINT_ROLE, PP.shots_system(list(sheets or ())), "", CW.sized(PP.PAINT_ROLE, PP.shots_inr(), PP.shots_system(list(sheets or ())), ""))


def _fps(script=None):
    """Pictures a second of a painted film: the rate its script keeps, else comicstage.out_fps()'s (STAGE_OUT_FPS)."""
    from whatifs import comicstage as CG
    raw = (script or {}).get("out_fps") if isinstance(script, dict) else None
    try:
        n = int(str(raw).strip())
    except (TypeError, ValueError):
        n = None
    return n if n in CG.OUT_OK else CG.out_fps()


def _row_for_line(script, i):
    for r in (script or {}).get("rows") or []:
        if isinstance(r, dict) and r.get("line") == i:
            return r
    rows = (script or {}).get("rows") or []
    return rows[i] if isinstance(i, int) and 0 <= i < len(rows) and isinstance(rows[i], dict) else {}


def _clock_of(v):
    """The voice clock held in v ({"clock", ...}), v itself when it is a clock, a list of (t0, t1), else None. The voice's units are never the clock: the maker's units and a machine's clock alone must give the same shot times."""
    if isinstance(v, dict):
        c = v.get("clock")
        if isinstance(c, (dict, list, tuple)) and (not isinstance(c, dict) or "words" in c or "lines" in c):
            return c
        if "words" in v or "lines" in v:
            return v
    if isinstance(v, (list, tuple)):
        return v
    return None


def _clock_line_times(clock, n):
    """[(t0, t1)] of n lines from the clock alone (comicwrite.times, or (t0, t1) pairs), or None where the clock does not hold n lines."""
    if not n or clock is None:
        return None
    out = None
    if isinstance(clock, dict):
        try:
            from whatifs import comicwrite as CW
            T, _end = CW.times(clock)
            if len(T) == n:
                out = [(round(float(a), 3), round(float(b), 3)) for a, b in T]
        except Exception:
            out = None
    elif isinstance(clock, (list, tuple)):
        parsed = []
        for x in clock:
            if isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(y, (int, float)) and not isinstance(y, bool) for y in x):
                parsed.append((round(float(x[0]), 3), round(float(x[1]), 3)))
            elif isinstance(x, dict):
                a = next((x[k] for k in ("t0", "start", "s") if isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool)), None)
                b = next((x[k] for k in ("t1", "end", "e") if isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool)), None)
                if a is not None and b is not None:
                    parsed.append((round(float(a), 3), round(float(b), 3)))
        if len(parsed) == n:
            out = parsed
    if out:
        out[0] = (0.0, out[0][1])
        out = [(a, b if b > a else round(a + 0.1, 3)) for a, b in out]
        out = [(out[i - 1][1] if i and a < out[i - 1][1] else a, b) for i, (a, b) in enumerate(out)]
    return out


def _clock_end(clock):
    if isinstance(clock, dict):
        words = clock.get("words") or []
        try:
            return float(words[-1]["t1"]) if words else 0.0
        except Exception:
            return 0.0
    if isinstance(clock, (list, tuple)) and clock:
        try:
            return float(clock[-1][-1]) if isinstance(clock[-1], (list, tuple)) else float(clock[-1].get("t1") or 0)
        except Exception:
            return 0.0
    return 0.0


def _plan_secs(plan):
    if isinstance(plan, list):
        return sum(float((p or {}).get("secs") or 0) for p in plan if isinstance(p, dict))
    return float((plan or {}).get("secs") or 0) if isinstance(plan, dict) else 0.0


def line_times(script, v=None):
    """[(start, end)] of every line from the clock alone (never the voice's units, so the maker and a machine with {"clock", "seconds"} cut the film alike): the first line at the film's first picture, each end the next line's start, the last the film's end."""
    lines = (script or {}).get("lines") or []
    painted = (script or {}).get("painted") if isinstance(script, dict) else None
    plans = painted.get("plans") if isinstance(painted, dict) else None
    n = len(lines) or len(plans or [])
    if not n:
        return []
    clock = _clock_of(v)
    out = _clock_line_times(clock, n)
    if out:
        total = 0.0
        if isinstance(v, dict) and isinstance(v.get("seconds"), (int, float)) and float(v["seconds"]) > 0:
            total = float(v["seconds"])
        total = total or _clock_end(clock) or out[-1][1]
        fixed = [(a, out[i + 1][0] if i + 1 < n else total) for i, (a, _b) in enumerate(out)]
        return [(a, b if b > a else round(a + 0.1, 3)) for a, b in fixed]
    out, at = [], 0.0
    for i in range(n):
        dur = _plan_secs(plans[i]) if plans and i < len(plans) else 2.0
        dur = dur if dur > 0 else 2.0
        out.append((round(at, 3), round(at + dur, 3)))
        at += dur
    return out


def _shot_line_idxs(shot, i, n_lines):
    """The 0-based lines a shot covers: its own "lines" (1-based in clock shots), else its own place (one shot a line, the old way)."""
    raw = (shot or {}).get("lines") if isinstance(shot, dict) else None
    if isinstance(raw, (list, tuple)) and raw:
        out = sorted({int(x) - 1 for x in raw if isinstance(x, int) and not isinstance(x, bool) and 1 <= int(x) <= n_lines})
        if out:
            return out
    return [i] if 0 <= i < n_lines else []


def shot_times(script, v=None):
    """[(t0, t1)] of every shot: THE one function that gives the shot times, from the clock and the shots only (a shot's own t0/t1, else its lines' clock starts). Every caller (the maker with its units, a machine with {"clock", "seconds"} alone) gets the same times, so the same file names. The first shot begins at 0, the last ends at the film's end, no gap and no overlap: each end is the next shot's start."""
    painted = (script or {}).get("painted") if isinstance(script, dict) else None
    shots = (painted or {}).get("shots") or []
    plans = (painted or {}).get("plans") or []
    n = len(shots) or len(plans)
    if not n:
        return []
    lines = (script or {}).get("lines") or []
    clock = _clock_of(v)
    line_ts = _clock_line_times(clock, len(lines)) if lines else None
    last_t1 = None
    for s in shots:
        if isinstance(s, dict) and isinstance(s.get("t1"), (int, float)) and not isinstance(s.get("t1"), bool):
            last_t1 = float(s["t1"])
    if last_t1 is not None and last_t1 > 0:
        total = last_t1
    elif isinstance(v, dict) and isinstance(v.get("seconds"), (int, float)) and float(v["seconds"]) > 0:
        total = float(v["seconds"])
    else:
        total = _clock_end(clock) or (line_ts[-1][1] if line_ts else 0.0)
    starts, prev_start, cum = [], 0.0, 0.0
    for i in range(n):
        shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}
        t0 = shot.get("t0") if isinstance(shot.get("t0"), (int, float)) and not isinstance(shot.get("t0"), bool) else None
        if t0 is None:
            idxs = _shot_line_idxs(shot, i, len(lines))
            if idxs and line_ts:
                t0 = line_ts[idxs[0]][0]
            elif line_ts and i < len(line_ts):
                t0 = line_ts[i][0]
        if t0 is None:
            t0 = cum
        t0 = float(t0)
        if i == 0:
            t0 = 0.0
        t0 = max(prev_start, t0) if i else t0
        starts.append(round(t0, 3))
        prev_start = t0
        cum += _plan_secs(plans[i]) if i < len(plans) else 0.0
    out = []
    for i in range(n):
        b = starts[i + 1] if i + 1 < n else (total if total > starts[i] else starts[i] + (_plan_secs(plans[i]) if i < len(plans) and _plan_secs(plans[i]) > 0 else 2.0))
        out.append((starts[i], round(float(b), 3) if b > starts[i] else round(starts[i] + 0.1, 3)))
    return out


def _hero_name(script):
    """RULES 53: the lines call him "hero", what is seen calls him by his name (the first of the paper's people): one being, so one face. "" = he has none."""
    people = ((script or {}).get("paper") or {}).get("people") if isinstance((script or {}).get("paper"), dict) else None
    return next((str(q.get("name") or "").strip() for q in people or () if isinstance(q, dict) and str(q.get("name") or "").strip()), "")


def paper_shots(script, v=None, idxs=None):
    """The finished script as paintplan reads it (one shot a line, with the clock's seconds), for all lines or only idxs."""
    hero = _hero_name(script)
    lines = (script or {}).get("lines") or []
    times = line_times(script, v)
    out = []
    for i in (range(len(lines)) if idxs is None else idxs):
        if not 0 <= i < len(lines):
            continue
        l, r = lines[i] if isinstance(lines[i], dict) else {}, _row_for_line(script, i)
        cam = r.get("camera") if isinstance(r.get("camera"), dict) else {}
        a, b = times[i] if i < len(times) else (0.0, 2.0)
        row = {"n": i + 1, "line": i, "who": hero if hero and str(l.get("who") or "").strip().lower() == "hero" else str(l.get("who") or ""), "place": str(l.get("place") or r.get("place") or r.get("set") or ""),
                    "say": str(l.get("say") or ""), "seen": str(l.get("seen") or r.get("wants") or l.get("say") or ""),
                    "size": str(l.get("size") or cam.get("size") or "whole"), "secs": round(max(0.1, b - a), 3)}
        if (script or {}).get("rows_by_code") and not l.get("size") and row["size"] != "face": row.pop("size")      # RULES 48: a row made by code knows no size: the planner chooses it from what is seen
        for k in ("climax", "strike", "moment", "hush", "big", "send"):
            if l.get(k) or r.get(k): row[k] = True
        if l.get("moment") or r.get("moment") or l.get("send"): row["big"] = True      # V1: the send-on moment gets the biggest picture
        out.append(row)
    return out


def _dump(p, script, wd):
    """script.json written and kept (setfilm._store), and the paper kept with it: what a killed job leaves is what the next job resumes from."""
    os.makedirs(wd, exist_ok=True)
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(script, f)
    from whatifs import setfilm as SF
    SF._store(p, "script", wd, ["script.json"])
    try:
        from whatifs import comicfilm as CF
        CF._keep(p)
    except Exception:
        pass


def _purse(p, after="voice", extra=0.0):
    """paintplan's purse on this film: spent and open orders on its books, what is still to come after `after` kept, and the film's stop."""
    from whatifs import comicfilm as CF, comicwrite as CW
    purse = CW.Purse(p["id"], spent=lambda ep: CF._had(p["id"]), keep=float(CF.rest_inr(p, after) or 0) + float(extra), stop=float(CF.stop(p, after) or 0)); purse.film = p; return purse      # p["tell_kind"] says whose film it is


def _never_falls(p, sec):
    """What comes after the shots and may never fall, at its usual price: the check, the door's look, the viewer, the beside-hit look, the sound and
    the two loud thumbnails until they are ordered. The third loud cover and then the masters are what a dear painter ask may eat."""
    from whatifs import besidehit as BH, comicfilm as CF, comicwrite as CW, masters as MA, viewer as VW
    got = CF.look_inr(sec) + CF.door_inr(sec)
    if MA.on(): got += CW.inr(CW.usual("master_sound")) * (0.5 if CF._masters_wait(p) else 1.0)
    if VW.on() and not p.get("viewer_done"): got += CF.viewer_usual()
    got += BH.still_inr(p)
    return got + CF._loud_left_inr(p, least=True)


def _ask_purse(p):
    """The purse of the shot asks. Two sums stand under the stop: everything at its usual price (all_usual), and this part at its real most with the
    other parts at usual and the later steps that may never fall (keep)."""
    from whatifs import comicfilm as CF, eyemend as EYE, paintplan as PP
    sec = float(p.get("seconds") or CF.ORDER_S[1])
    from whatifs import scenedirector as SD
    never, later, part = _never_falls(p, sec), CF.drawn_later_inr(p, sec) - EYE.usual_inr(p, sec), ask_usual(PP.SHOTS_STEP) - SD.back_inr(p) / shot_parts()      # the stranger's second look yields first: no gate of the painter counts it
    purse = _purse(p, "pictures")

    def keep_for(parts_left):
        purse.keep, purse.all_usual = never + parts_left * part, later + (parts_left + 1) * part
    purse.keep_for = keep_for
    if CF.second_telling(p): purse.usual_gate = ask_usual      # its painted shots never give way: they are gated at their usual price, not at the worst one
    # a re-ask that only mends notes is bought only if the film could still pay one mend after its check (the look again and a shots part) beside all still to come
    purse.note_room = lambda: float(purse.spent(purse.ep) or 0) + purse.all_usual + CF.look_inr(sec) + part <= float(getattr(purse, "stop", float("inf")) or float("inf"))
    keep_for(0)
    return purse


def _sheet_purse(p):
    """The same two sums for the sheet ask. An order already out is in the books at its highest price, so the usual sum is not asked again then."""
    from whatifs import comicfilm as CF, costguard as CG, eyemend as EYE, paintplan as PP
    sec = float(p.get("seconds") or CF.ORDER_S[1])
    lines = CG.paid_steps("long", pictures=CF.pictures_most(p), half=CF.half_picture_on(p))
    from whatifs import scenedirector as SD
    after = next((float(x["inr"]) for x in lines if x["key"] == "painted_sheets"), 0.0) + shot_parts() * ask_usual(PP.SHOTS_STEP) - SD.back_inr(p)
    purse = _purse(p, "voice")
    purse.keep = after + _never_falls(p, sec)
    if CF.second_telling(p): purse.usual_gate = ask_usual      # as for its shots (_ask_purse)
    if not CF._out(p["id"]): purse.all_usual = after + CF.drawn_later_inr(p, sec) - EYE.usual_inr(p, sec) + ask_usual(PP.SHEETS_STEP)
    if PP.cause_on():      # no room with every sheet kept: the cause law's extra sheet is the last to yield (the order itself leaves it out if it must)
        from whatifs import paintbuy as PB, storyrun as STR
        over = CF._had(p["id"]) + _ask_most(PP.SHEETS_STEP) * (0.5 if CF._masters_wait(p) else 1.0) + purse.keep - purse.stop
        if over > 0:
            one = PB.sheet_inr() * CF.sheet_half(p) + STR.look_inr()
            purse.keep -= one
            if getattr(purse, "all_usual", None): purse.all_usual -= one
    return purse


def _desk_stage(p, script):
    """Is this a desk paper that says stage: it carries the desk, and none of its papers say painted? Such a paper stays on the stage road, as before."""
    if not isinstance(p, dict) or not p.get("desk"): return False
    for d in (p, p.get("plan") if isinstance(p.get("plan"), dict) else {}, script if isinstance(script, dict) else {},
              (script.get("paper") or {}) if isinstance(script, dict) and isinstance(script.get("paper"), dict) else {}):
        if isinstance(d, dict) and d.get("painted") is True: return False
    return True

def _waited(p, why, now=None):
    """The first day this film waited for its painting is kept on its paper. The film's own count (comicfilm._waited_out) ends the wait."""
    from whatifs import comicfilm as CF
    from whatifs.core import iso, now_utc, parse_iso
    now = now or now_utc(); a = p.setdefault("away", {})
    if not parse_iso(a.get("painted")): a["painted"] = iso(now); CF._keep(p, now)


def _fallback(p, script, wd, why):
    """THE WAY BACK, in one log line: no painted plan stands, the film goes the stage's way inside the same money stop (its skins' price asked first; no room waits, as today). The desk's own papers that say stage stay on the stage road; a pipeline film while the painted road is on never goes back: it waits."""
    from whatifs import comicfilm as CF
    if on() and not _desk_stage(p, script):
        sheets = {"ask-sheets"} | {str(x.get("id")) for x in ((script.get("painted") or {}).get("sheets") or ()) if isinstance(x, dict)}
        if _ask_again(p, sheets): raise CF.Waits(f"{why}: what a killed job paid and did not keep is asked once more")
        if "(money: " in why: why = f"money: {why}"      # K33: the sheet ask was refused by the film's own stop
        log(f"comic film {p['id']}: the painted way back is not taken: {why}: the film waits for the next visit", "WARN", p["id"])
        _waited(p, why)
        if isinstance((script.get("painted") or {}).get("flow"), dict):
            from whatifs import flowplan as FP
            FP.tell_held(p)
        import datetime as dt
        from whatifs.core import iso, now_utc
        p["after"] = iso(now_utc() + dt.timedelta(hours=CF.REST_H if why.startswith("money") else CF.ORDER_REST_H))      # its hour: the Shorts get their turn meanwhile
        raise (CF.Dear if why.startswith("money") else CF.Waits)(why)      # "money: ..." comes from the film's own stop (CF.Held above): the month's door raises Waits itself
    log(f"comic film {p['id']}: the painted way back: {why}: the stage way is taken", "WARN", p["id"])
    script["painted"] = None
    p["painted_fallback"] = True
    from whatifs import firsttry as FT
    FT.refused("sheets", "the painted way could not be taken, the drawn one stands in", p["id"], "fallback")
    try:
        from whatifs import paintbuy as PB, storyrun as STR
        cap = max(0, S("SKINS_FILM_MAX", int))
        need = 2 * cap * (PB.sheet_inr() + 2 * STR.look_inr()) if S("PLACE_SKINS_ON", bool) else 0.0
        fits = CF._fits(p, need, "voice")
    except Exception:
        fits = True
    _dump(p, script, wd)
    if not fits:
        log(f"comic film {p['id']}: the stage way after the painted way back has less room than all skins at most; skins will be gated individually", "WARN", p["id"])
    return None


def _eyes(v):
    if isinstance(v, list):
        return [e for e in v if isinstance(e, dict) and all(k in e for k in ("up", "low", "skin"))]
    if isinstance(v, dict):
        out = []
        for side in ("left", "right"):
            e = v.get(side)
            if isinstance(e, dict) and e.get("upper") and e.get("lower"):
                up, low = e["upper"], e["lower"]      # paintbuy measures each lid's middle: the lid paintlive draws is that middle drawn across the eye
                w = 0.055
                out.append({"up": [[round(float(up[0]) - w, 4), float(up[1])], [round(float(up[0]) + w, 4), float(up[1])]],
                            "low": [[round(float(low[0]) - w, 4), float(low[1])], [round(float(low[0]) + w, 4), float(low[1])]],
                            "skin": [(float(up[0]) + float(low[0])) / 2, (float(up[1]) + float(low[1])) / 2]})
        return out
    return []


def _mouth_pt(v):
    if isinstance(v, dict) and all(isinstance(v.get(k), (int, float)) for k in ("x0", "y0", "x1", "y1")):
        return [round((v["x0"] + v["x1"]) / 2, 4), round((v["y0"] + v["y1"]) / 2, 4)]
    if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
        return [float(v[0]), float(v[1])]
    return None


def _files(fields, sheets=(), wd=None):
    """paintplan.plan's files from the measured fields: paintbuy's points become the lids, mouth point and hair polygon paintshot reads. Sheets a newer paintplan may carry (layouts and the like) are passed through untouched in the plans."""
    ground_by = {}
    for s in sheets or ():
        for f in (s or {}).get("fields") or ():
            if isinstance(f, dict):
                ground_by[str(f.get("name") or "")] = s.get("ground")
    out = {}
    for name, f in (fields or {}).items():
        if not isinstance(f, dict) or not f.get("pic"):
            continue
        pts = f.get("points") if isinstance(f.get("points"), dict) else {}
        info = {"pic": f["pic"], "ground": f.get("ground") or ground_by.get(name) or "green", "eyes": _eyes(pts.get("eyes"))}
        mouth = _mouth_pt(pts.get("mouth"))
        if mouth:
            info["mouth"] = mouth
        if isinstance(pts.get("chest"), (list, tuple)) and len(pts["chest"]) == 2:
            info["chest"] = [float(pts["chest"][0]), float(pts["chest"][1])]
        hair = pts.get("hair")
        if isinstance(hair, dict) and isinstance(hair.get("still"), list):
            info["hair"] = hair
        elif isinstance(hair, (list, tuple)) and len(hair) >= 3:
            info["hair"] = {"still": [list(x) for x in hair if isinstance(x, (list, tuple))]}
        if wd:      # where the painted being really lies in its picture (a field's name is a path inside the film's folder: read from anywhere else it is not found, and every face floated with its cut edge in view: 29 Dec 2026)
            from whatifs import paintplan as PP
            box = PP.box_of(os.path.join(wd, str(f["pic"])))
            if box:
                info["box"] = box; info["wh"] = list(PP._pic_wh(os.path.join(wd, str(f["pic"]))))      # RULES 57: how tall its field is
            if isinstance(f.get("face"), (list, tuple)):      # RULES 64: the faces of a painted moment, named by its one look: the camera may come close, never through a head
                if f.get("eyes"): info["eyes"] = f["eyes"]
                info["faces"] = [list(q)[:2] for q in (f.get("face"), f.get("face2")) if isinstance(q, (list, tuple)) and len(q) >= 2]
                wh = PP._pic_wh(os.path.join(wd, str(f["pic"]))); info["wh"] = list(wh) if wh else None
        out[name] = info
    return out


def _mark_mouth(plan, files):
    """The speaking faces' mouth fields, marked with their resting pull so the drawer can follow the voice's level of the line."""
    if isinstance(plan, list):
        return [_mark_mouth(p, files) for p in plan if isinstance(p, dict)]
    by_pic = {}
    for info in (files or {}).values():
        if isinstance(info, dict) and info.get("mouth") and info.get("pic"):
            by_pic.setdefault(info["pic"], info["mouth"])
    for layer in plan.get("layers") or []:
        if not isinstance(layer, dict):
            continue
        mouth = by_pic.get(layer.get("pic"))
        layers = [layer]
        if isinstance(layer.get("poses"), list):
            layers = [q for q in layer["poses"] if isinstance(q, dict)]
            mouth = None
        for one in layers:
            if isinstance(one.get("poses"), list):
                continue
            m = by_pic.get(one.get("pic")) if mouth is None else mouth
            if not m:
                continue
            for f in one.get("fields") or []:
                if isinstance(f, dict) and f.get("kind") == "pull" and isinstance(f.get("at"), (list, tuple)) and len(f["at"]) == 2 \
                        and abs(float(f["at"][0]) - m[0]) < 1e-6 and abs(float(f["at"][1]) - m[1]) < 1e-6:
                    f["_mouth"] = True
                    f["_base_d"] = list(f.get("d") or [0, 0])
    return plan


def _unkey(plan):
    """A field paintbuy cut is already keyed (its ground is transparency in its PNG): paintlive must not key it again from its colours, or the ground comes back as opaque black."""
    def walk(x):
        if isinstance(x, dict):
            if "pic" in x:
                x.pop("green", None); x.pop("magenta", None)
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)
    walk(plan)
    return plan


def _adjust(plan, dur, fps, shot=None):
    if isinstance(plan, list):      # a shot with cuts: paintplan.plan gives one plan a view, each with its own secs and its own clock from 0
        return [_adjust(p, float((p or {}).get("secs") or dur), fps, shot) for p in plan]
    plan = _unkey(copy.deepcopy(plan))
    plan["secs"] = round(float(dur), 3)
    plan["fps"] = int(fps)
    for src in (shot or {},):
        for k in ("hits", "layout"):
            if isinstance(src, dict) and k in src and k not in plan:
                plan[k] = copy.deepcopy(src[k])
    return plan


def _safe_plan(row, files, sheets, dur, fps):
    """The safe shot (place, being alive, slow push) as a plan, or None where even that cannot stand."""
    from whatifs import paintplan as PP
    shot = None
    if hasattr(PP, "_safe_shot"):
        try:
            shot = PP._safe_shot(row, list(sheets or ()), secs_hint=float(dur))
        except Exception:
            shot = None
    if shot is None:
        whole = PP._moment_fields(sheets)
        place = next((n for n, f in (files or {}).items() if isinstance(f, dict) and f.get("pic") and n not in whole), None)
        alive = next((n for n, f in (files or {}).items() if isinstance(f, dict) and f.get("pic") and n not in whole), None)
        shot = {"n": row.get("n"), "secs": float(dur), "layers": ([{"place": place}] if place else []) + ([{"alive": alive, "size": "whole", "at": "centre"}] if alive else []),
                "camera": "push", "words": row.get("who") or ""}
    try:
        return _mark_mouth(_adjust(PP.plan(shot, files, list(sheets or ())), dur, fps, shot), files)
    except Exception:
        return None


def _plan_for(row, shot, files, sheets, dur, fps):
    from whatifs import paintplan as PP
    own = shot      # the film's own shot: a safe mark lands on it, never on the copy that carries the row's words
    try:
        if PP.cause_on() and isinstance(shot, dict) and row.get("say") and "say" not in shot:
            shot = dict(shot, say=row.get("say"))
        from whatifs import flowplan as FP
        return FP.marked(_mark_mouth(_adjust(PP.plan(shot, files, list(sheets or ())), dur, fps, shot), files), own)
    except Exception as e:
        log(f"a painted shot could not be planned ({scrub(e)[:100]}): the safe shot is drawn", "WARN")
        if isinstance(own, dict):
            own["safe"] = True
        return _safe_plan(row, files, sheets, dur, fps)


SAFE_OPEN_S, SAFE_ONE_IN, SAFE_VISITS, SAFE_DAYS = 30.0, 12, 2, 3      # a film goes on with at most one safe shot in twelve, none in the opening, none side by side
STAND_NEARER = 1.35


def _stand_in(script, paper, i):
    """The painting that stands in for the unmade shot i, never an empty sky: the shot before it in the same place (else after), nearer on its main
    figure, that figure's own act going on, no hit and nothing new; None where the place has no painted shot."""
    from whatifs import paintplan as PP
    painted = script.get("painted") or {}
    shots, bad = painted.get("shots") or [], set(painted.get("safe") or ())
    if i >= len(shots) or not isinstance(shots[i], dict):
        return None
    place = lambda k: str(_row_for_shot(script, paper, k).get("place") or "")
    mfields = PP._moment_fields(painted.get("sheets"))
    for before, walk in ((True, range(i - 1, -1, -1)), (False, range(i + 1, len(shots)))):
        for j in walk:
            if place(j) != place(i):
                break
            src = shots[j]
            if j in bad or not isinstance(src, dict) or src.get("safe"):
                continue
            own = shots[i]
            shot = {k: x for k, x in copy.deepcopy(src).items() if k not in ("cuts", "safe")}
            views = [x for x in PP.views_of(src) if not PP._is_moment_view(x, mfields)]      # a moment's place alone would stand empty, and nothing may be laid over it
            if not views:
                continue
            shot.update(copy.deepcopy(views[-1 if before else 0]))
            for layer in shot.get("layers") or ():
                if any(k in layer for k in ("alive", "poses", "stride", "face")):
                    layer["size"] = round(PP._size_num(layer.get("size", shot.get("size"))) * STAND_NEARER, 3)
                    break
            shot.update({k: own[k] for k in ("n", "lines", "t0", "t1") if k in own})
            secs = float(own.get("secs") or shot.get("secs") or 2.0)
            for layer in shot.get("layers") or ():
                when = layer.get("when")
                if isinstance(when, list) and when and max(when) > secs:
                    layer["when"] = [round(x * 0.9 * secs / max(when), 3) for x in when]
            shot.update(secs=secs, hits=[])
            if not PP._view_deed(shot) and secs > PP.QUIET_MAX_S:
                sheets = [x for x in (painted.get("sheets") or []) if isinstance(x, dict)]
                changed = False
                for layer in shot.get("layers") or []:
                    if not isinstance(layer, dict) or not isinstance(layer.get("alive"), str): continue
                    fld = layer["alive"]
                    sh = next((x for x in sheets if any(isinstance(f, dict) and f.get("name") == fld for f in x.get("fields") or [])), None)
                    fs = [f.get("name") for f in (sh or {}).get("fields") or [] if isinstance(f, dict) and f.get("name")]
                    if len(fs) >= 2:
                        layer.pop("alive", None); layer.pop("at", None)
                        layer["poses"] = fs[:2]; layer["when"] = [0, round(secs / 3, 3)]
                        changed = True
                        break
                if not changed and not PP._view_deed(shot):
                    shot["secs"] = PP.QUIET_MAX_S
            return shot
    return None


def _stand_ins(script, v):
    """Every unmade shot of the list is given its stand-in; it stays counted in painted["safe"]."""
    painted = script["painted"]
    paper = paper_shots(script, v)
    shots = painted.get("shots") or []
    for i in list(painted.get("safe") or ()):
        was = float((shots[i] or {}).get("secs") or 0) if i < len(shots) and isinstance(shots[i], dict) else 0.0
        stand = _stand_in(script, paper, i)
        if stand is not None:
            painted["shots"][i] = stand
            cut = was - float(stand.get("secs") or 0)
            if cut > 1e-6 and "t0" not in stand and "t1" not in stand:
                for j in (i + 1, i - 1):
                    nb = painted["shots"][j] if 0 <= j < len(painted["shots"]) else None
                    if isinstance(nb, dict) and j not in set(painted.get("safe") or ()) and not nb.get("safe") and "t0" not in nb and "t1" not in nb:
                        nb["secs"] = round(min(7.0, float(nb.get("secs") or 0) + cut), 3)
                        break


def _mark_safe(painted):
    """The shots that are safe substitutes, by number in painted["safe"]; the mark is taken off the shot."""
    bad = set(painted.get("safe") or ())
    for i, s in enumerate(painted.get("shots") or ()):
        if isinstance(s, dict) and s.pop("safe", False):
            bad.add(i)
    painted["safe"] = sorted(bad)


def _safe_unfinished(script, v, bad):
    """Too many safe shots for a film: over one in SAFE_ONE_IN, one in the first SAFE_OPEN_S seconds, or two side by side."""
    times = shot_times(script, v)
    n = len(((script or {}).get("painted") or {}).get("shots") or ()) or len(times)
    return len(bad) * SAFE_ONE_IN > n or any(i + 1 in bad for i in bad) or any(i < len(times) and times[i][0] < SAFE_OPEN_S for i in bad)


def _safe_what(bad):
    return f"{len(bad)} safe shot(s) in place of painted ones, shot {min(bad) + 1} first"


def _ask_again(p, among=None):
    """The painted parts that killed jobs paid and did not keep (of `among`; covers never) are asked once more, each once. True = some are."""
    from whatifs import comicfilm as CF
    again = [x for x in list(p.get("painted_lost") or ()) if not str(x).isdigit() and (among is None or x in among) and CF._once_more(p, f"paint-{x}")]
    if again: p["painted_lost"] = [x for x in p["painted_lost"] if x not in again]; CF._keep(p)
    return bool(again)


def _safe_stop(p, key, bad):
    """The drawing's own gate: one more visit, then the film gives way."""
    from whatifs import comicfilm as CF
    p[key] = int(p.get(key) or 0) + 1
    if p[key] >= SAFE_VISITS and _ask_again(p): p[key] = 0      # M16: the lost sheets are asked once more first
    elif p[key] >= SAFE_VISITS:
        raise CF.GiveWay(f"its pictures are not finished after {SAFE_VISITS} visits: {_safe_what(bad)}")
    raise CF.SafeWait(f"painted shots not finished ({_safe_what(bad)}): made once more on the next visit")


def _next_working_day(now):
    """00:00 in India of the next Monday to Friday, as a UTC time."""
    from whatifs.touches import IST
    day = (now + IST).date() + dt.timedelta(days=1)
    while day.weekday() >= 5:
        day += dt.timedelta(days=1)
    return dt.datetime.combine(day, dt.time(0), dt.timezone.utc) - IST


def _days_since(at, now):
    from whatifs.core import parse_iso
    from whatifs.touches import IST
    return ((now + IST).date() - (parse_iso(at) + IST).date()).days


def _safe_wait(p, until, why):
    from whatifs import comicfilm as CF
    from whatifs.core import iso
    p["after"] = iso(until)
    CF._keep(p)
    raise CF.SafeWait(why)


def _safe_gate(p, script, v, wd):
    """After both tries the safe shots are counted. Too many: the missing ones are asked once more on the next working day (_ask_missing); where
    that ask has been made already, the film gives way."""
    from whatifs import comicfilm as CF
    from whatifs.core import iso, now_utc, parse_iso
    painted = script["painted"]
    bad = painted.get("safe") or []
    if not bad or not _safe_unfinished(script, v, bad):
        return
    painted["plans"] = []
    _dump(p, script, wd)
    wait = p.setdefault("safe_wait", {})
    if wait.get("asked"):
        raise CF.GiveWay(f"its pictures are not finished after the second ask: {_safe_what(bad)}")
    if not wait.get("since"):
        wait.update(since=iso(now_utc()), next=iso(_next_working_day(now_utc())))
    _safe_wait(p, parse_iso(wait["next"]), f"painted shots not finished ({_safe_what(bad)}): the missing ones are asked once more on the next working day")


def _not_yet(p):
    """While the film waits for its working day nothing is asked and nothing is bought."""
    from whatifs.core import now_utc, parse_iso
    wait = p.get("safe_wait") or {}
    if wait.get("since") and not wait.get("asked") and now_utc() < parse_iso(wait["next"]):
        _safe_wait(p, parse_iso(wait["next"]), "painted shots not finished: the missing ones are asked on the next working day")

def _answers(p, script, wd, tag=""):
    """The shot answers kept on the film's script, each stored the moment it comes (paintplan.Kept). tag: an asking of its own (a mend, a try for stand-ins)."""
    from whatifs import paintplan as PP

    def save():
        if not wd: return
        try: _dump(p, script, wd)
        except Exception as e: log(f"comic film {p['id']}: a shot answer was not stored ({scrub(e)[:100]})", "WARN", p["id"])
    return PP.Kept(script["painted"].setdefault("asked", {}), save, tag)


def _ask_missing(p, script, wd, paper, ready, clock, ask, notes):
    """The one later ask, for the missing shots alone, inside the film's purse; never later than SAFE_DAYS after the first count. Money or a silent
    service waits inside those days only. A job killed in it leaves it asked: unreadable."""
    from whatifs import comicfilm as CF, paintplan as PP
    from whatifs.core import now_utc
    painted = script["painted"]
    wait = p.get("safe_wait") or {}
    if not wait.get("since") or wait.get("asked") or not painted.get("safe"):
        return
    now = now_utc()
    days = _days_since(wait["since"], now)
    if days > SAFE_DAYS:
        raise CF.GiveWay(f"its pictures are not finished after {SAFE_DAYS} days: {_safe_what(painted['safe'])}")
    wait["asked"] = True
    CF._sent(p, "paint-ask-missing")
    try:
        with _booked_as(PP.SHOTS_STEP):
            got = PP.shots_missing(paper, ready, painted["shots"], painted["safe"], _ask_purse(p), ask, clock=clock, notes=notes)
    except Exception as e:
        wait["asked"] = False
        CF._back_in(p)
        log(f"comic film {p['id']}: its missing shots could not be asked ({scrub(e)[:100]})", "WARN", p["id"])
        if days >= SAFE_DAYS:
            raise CF.GiveWay(f"its missing shots could not be asked in {SAFE_DAYS} days: {scrub(e)[:100]}")
        money = str(e).startswith("money")
        _safe_wait(p, now + dt.timedelta(hours=CF.REST_H if money else CF.ORDER_REST_H), f"{'money: ' if money else ''}its missing shots could not be asked: the next visit")
    for i, shot in got.items():
        painted["shots"][i] = shot
    painted["safe"] = [i for i in painted["safe"] if i not in got]
    _dump(p, script, wd)
    CF._back_in(p)


def _sheets_of_a_killed_job(p, paper, ask, notes, power):
    """The sheet ask of a killed job is read where that costs nothing (its kept result, an order that left); else it counts as unreadable and code
    makes the plain list. Nothing is bought here."""
    from whatifs import comicwrite as CW, models as M, paintplan as PP
    free = CW.Purse(p["id"], spent=lambda ep: 0.0, keep=0.0, stop=-1.0)
    try:
        with CW.half_price(p["id"], urgent=False, may_spend=False):
            return PP.sheets(paper, free, ask, book=CW.Book(str(p["id"])), notes=notes, power=power)
    except M.BatchLater:
        raise
    except Exception as e:
        log(f"comic film {p['id']}: the killed job's sheet answer is not there ({scrub(e)[:100]}): the plain list is taken", "WARN", p["id"])
        return PP.unread_sheets(paper)


def _main_being(paper):
    from whatifs import paintplan as PP
    if hasattr(PP, "_hero"):
        try:
            return PP._hero(paper) or ""
        except Exception:
            pass
    who = [str(r.get("who") or "").strip().lower() for r in paper or () if str(r.get("who") or "").strip()]
    return max(set(who), key=who.count) if who else ""


def _sheet_pays(p, need):
    from whatifs import comicfilm as CF, sidebyside as SB, storyrun as STR
    try:
        CF._pays(p, "a painted sheet", float(need) + SB.looks_out() * STR.page_look_inr(), "pictures")
        return True
    except Exception:
        return False


def _cause_sheet(sheets, power_look=None):
    """The id of the sheet the cause law adds to a film, "" = none: the things sheet the film's flying things are painted on (the one its power_look names, else the last). It is the last to be bought."""
    from whatifs import paintplan as PP
    if not PP.cause_on(): return ""
    things = [str(s.get("id") or "") for s in sheets or () if isinstance(s, dict) and s.get("kind") == "things" and s.get("id")]
    named = str((power_look or {}).get("sheet") or "")
    return named if named in things else (things[-1] if things else "")


def _fields_taken(sh, rec):
    """The sheet on the film's script names the pictures that were taken from it, and no other: one that could not be used is named to nobody."""
    good = {str(f.get("name")) for f in rec.get("fields") or () if isinstance(f, dict) and f.get("ok")}
    if good and isinstance(sh.get("fields"), list): sh["fields"] = [f for f in sh["fields"] if isinstance(f, dict) and str(f.get("name")) in good]


def _leave_sheet(p, sh):
    """For its money this one film goes without the cause law's extra sheet: said once on the paper, and never asked for again."""
    from whatifs import comicfilm as CF
    p["cause_sheet_left"] = str(sh.get("id") or "")
    sh["ready"], sh["fault"] = False, "money stop: the extra sheet of the cause law is left out"
    CF._left_out(p, "cause law's extra sheet")


def _sheets_again(p, sheets, wd, keep, lost=(), cause="", ref=None, buy=None, look=None):
    """K37: before the shots are asked, a page the painter never delivered is ordered ONCE more, inside the film's money stop. A page that was painted and refused has had its second painting (K33 e) and is not bought again;
    nor is one that was paid and lost, or whose maker refused it."""
    from whatifs import comicfilm as CF, paintbuy as PB, paintplan as PP, sellers as SL
    if p.get("sheets_again"): return
    twice = {str(k).split("|")[0] for k in p.get("painted_twice") or ()}
    may = lambda sh: isinstance(sh, dict) and str(sh.get("id") or "") not in {cause, str(p.get("cause_sheet_left") or ""), *lost, *twice} and not PB.refused_now(p["id"], sh)
    missed = lambda sh: sh.get("ready") is False and sh.get("flow") != "act" and "was not bought" in str(sh.get("fault"))
    if not any(may(sh) and missed(sh) for sh in sheets): return
    again = [sh for sh in sheets if may(sh) and (missed(sh) or "ready" not in sh)]      # and the pages that waited for one of them (no reference yet); sheets stand in their order of buying
    p["sheets_again"] = True; CF._keep(p)
    got = False
    for sh in again:
        if "ready" not in sh and not got: continue      # nothing it waited for came
        sid = str(sh.get("id") or ""); trial = dict(sh, text=PP.order(sh)) if sh.get("fields") else dict(sh)
        if ref: trial = ref(sh, trial)
        if trial is None: continue
        try:
            rec = PB.sheet_ready(p["id"], trial, wd, buy=buy, pays=lambda need: _sheet_pays(p, need), look=look, paper=p, before_full=lambda s=sid: CF._sent(p, f"paint-{s}"))      # by the sheet's own road: no door of its own
            if rec and rec.get("ready"): keep(sh, rec); sh.pop("fault", None); got = True
        except SL.PictureLater: raise      # ordered at half price: the film waits for it, and the next visit reads it
        except Exception as e: log(f"comic film {p['id']}: the second order of page {sid} failed ({scrub(e)[:100]})", "WARN", p["id"])
        CF._back_in(p)


def _safe_again(p, script, wd, paper, ready, clock, ask, notes):
    """K37: the shots code stands in for are asked for once more before the film is drawn, only they, inside the film's money stop; what is good stays."""
    from whatifs import comicfilm as CF, paintplan as PP
    painted = script["painted"]; bad = list(painted.get("safe") or ())
    if not bad or p.get("safe_again") or isinstance(painted.get("flow"), dict): return
    p["safe_again"] = True; CF._keep(p); CF._sent(p, "paint-ask-safe")
    try:
        with _booked_as(PP.SHOTS_STEP): got = PP.shots_missing(paper, ready, painted["shots"], bad, _ask_purse(p), ask, clock=clock, notes=notes)
    except Exception as e: log(f"comic film {p['id']}: its stand-in shots could not be asked again ({scrub(e)[:100]})", "WARN", p["id"]); got = {}
    CF._back_in(p)
    for i, shot in got.items(): painted["shots"][i] = shot
    painted["safe"] = [i for i in bad if i not in got]
    _dump(p, script, wd)


def _safe_clock_shots(paper, sheets, clock):
    """The safe shots over the clock when the shots ask fails: paintplan's own safe clock shot a group (one line, part of a long line, or two short lines), numbered in order."""
    from whatifs import paintplan as PP
    times = PP._line_times(paper, clock)
    groups = PP._clock_groups(paper, times)
    orders = PP._order_ns(paper)
    out = []
    for gi, g in enumerate(groups):
        s = PP._safe_clock_shot(g, paper, times, list(sheets or ()),
                                follows_order=any(paper[i].get("n") in orders for i in g["lines"] if 0 <= i < len(paper)))
        s["n"] = gi + 1
        out.append(s)
    return out


def _row_for_shot(script, paper, i):
    """The paper row a shot is made from: its first covered line's row, else the shot's own place in the old one-shot-a-line way."""
    painted = (script or {}).get("painted") or {}
    shots = painted.get("shots") or []
    idxs = _shot_line_idxs(shots[i] if i < len(shots) else {}, i, len((script or {}).get("lines") or []))
    if idxs and idxs[0] < len(paper or ()):
        return paper[idxs[0]]
    if 0 <= i < len(paper or ()):
        return paper[i]
    return {"n": i + 1, "line": i, "who": "", "place": ""}


def _ask_masters(p, script, v, wd, crafts, one_craft):
    """The craft masters of one visit, in one order at half price while the film may wait (two asks, one order); a film that may not wait asks direct where there is room. An order that is out raises models.BatchLater and is read by a later visit."""
    from whatifs import comicfilm as CF, comicwrite as CW, models as M
    painted = script["painted"]
    cache = painted["masters"]
    sec = float(p.get("seconds") or (v or {}).get("seconds") or CF.ORDER_S[1])
    todo = []
    for craft in crafts:
        if cache.get(craft + "_done"): continue
        if cache.get(craft + "_ordered") or CF._master_room(p, "master_" + craft, sec): todo.append(craft)      # an order that is out has its room
        else: cache[craft + "_done"] = True
    if not todo: return

    def one(k):
        craft = todo[k]
        try:
            answer = one_craft(craft)
        except M.BatchLater:
            raise
        except Exception:
            answer = None
        if craft != "sound":
            cache[craft] = answer
        cache[craft + "_done"] = True
        _dump(p, script, wd)
    try:
        with CW.half_price(p["id"], urgent=not CF._masters_wait(p)):
            CW.in_one_order(len(todo), one)
    except M.BatchLater:
        for craft in todo:
            if not cache.get(craft + "_done"):
                cache[craft + "_ordered"] = True
        _dump(p, script, wd)
        CF._back_in(p)
        raise
    CF._back_in(p)


def _behind_first(p, sheets, lost=()):
    """The ids of the scenes' pages that stand behind a film's first one while somebody wants to look at that one first (cell PAINT_HOLD_FIRST: TRUE, or the film's id). Empty = nothing is held."""
    try: w = str(S("PAINT_HOLD_FIRST", str) or "").strip()
    except Exception: return set()
    if w.upper() != "TRUE" and w != str(p.get("id")): return set()
    pages = [str(s.get("id")) for s in sheets if isinstance(s, dict) and s.get("flow") == "wide" and str(s.get("id") or "").startswith("flow_") and str(s.get("id")) not in lost]
    first = next((s for s in sheets if isinstance(s, dict) and pages and str(s.get("id")) == pages[0]), {})
    acts = {str(s.get("id")) for s in sheets if isinstance(s, dict) and s.get("flow") == "act" and not s.get("ready") and str(s.get("id")) not in lost} if len(pages) > 1 else set()
    return set(pages[1:]) | (acts - set(first.get("plays") or ()))      # of the action pages only those the first page of scenes is played from


def prepare(p, script, v, wd, ask=None, buy=None, look=None):
    """The painted step of one visit (_prepare); its pages are looked at side by side (sidebyside), one after the other where a test brings its own eye or seller."""
    from whatifs import models as M, sidebyside as SB
    M.flex_roomy(p["id"])
    with SB.Crew(SB.MOST if look is None and buy is None else 1) as hand: return _prepare(p, script, v, wd, hand, ask, buy, look)


def _prepare(p, script, v, wd, hand, ask=None, buy=None, look=None):
    """After the voices and the clock, in the place of the stage's own steps: the painter's sheets asked, bought one by one inside the film's purse (each kept at once, so a killed job pays nothing twice), cut and measured; then the shots asked with the clock. All of it stands in script["painted"] = {"sheets", "fields": {name: {"pic", points}}, "shots", "plans"} and is stored. None = the way back (script["painted"] is None, the stage way is taken)."""
    if not wanted(p, script):
        return None
    from whatifs import comicfilm as CF, paintbuy as PB, paintplan as PP, sidebyside as SB
    os.makedirs(wd, exist_ok=True)
    out = str(p.get("out") or "")
    painted = script.get("painted") if isinstance(script.get("painted"), dict) else {"sheets": [], "fields": {}, "shots": [], "plans": []}
    script["painted"] = painted
    fields = painted.setdefault("fields", {})
    if out.startswith("paint-"):
        sid = out[len("paint-"):]
        ready_ids = {str(s.get("id") or "") for s in painted.get("sheets") or () if isinstance(s, dict) and s.get("ready")}
        if sid not in ready_ids and sid not in (p.get("painted_lost") or []) and not any(k.startswith(sid + "|") for k in p.get("painted_twice") or ()):      # K33 e: killed over its second painting: the first is read
            p.setdefault("painted_lost", []).append(sid)
            log(f"comic film {p['id']}: the painted sheet {sid} was paid by a job that was killed: it is not bought again", "WARN", p["id"])
        CF._back_in(p)
    paper = paper_shots(script, v)
    clock = _clock_of(v)
    _not_yet(p)
    lost = set(str(x) for x in (p.get("painted_lost") or ()))
    from whatifs import acting as AC, flowplan as FP, masters as MA, paintpage as PG, tellkind as TK
    FP.begin(p, script, v, wd, paper, ask)      # one painting a scene, played on in one go; whatever cannot be read of it: the road below, as before
    CF._enough(p, "directed")      # a film of the line ahead waits here for its turn
    flow = isinstance(painted.get("flow"), dict)
    if flow and not painted.get("page_laid"): PG.begin(p, script); _dump(p, script, wd)
    cache = painted.get("masters") if isinstance(painted.get("masters"), dict) else {}
    painted["masters"] = cache
    if MA.on() and not painted.get("sheets"):
        _ask_masters(p, script, v, wd, ("acting", "light"), lambda craft: MA.acting(paper, _purse(p, "voice"), ask, **TK.craft(script.get("paper"), "FEELS")) if craft == "acting" else MA.light(script, paper, _purse(p, "voice"), ask, **TK.craft(script.get("paper"), "LIGHT")))
    master_notes = {"acting": cache.get("acting"), "light": cache.get("light"), **({"kind": who} if (who := TK.note(script.get("paper")) or TK.one(script.get("paper"))) else {})}
    if not painted.get("sheets") and "ask-sheets" in lost and not _ask_again(p, {"ask-sheets"}):      # RULES 30 (M16): after one kill asked once more below; after two, never
        from whatifs import comicwrite as CW
        spine = script.get("paper") if isinstance(script.get("paper"), dict) else {}
        with PP.carried(sheets_carried(p)): painted["sheets"] = [dict(s) for s in _sheets_of_a_killed_job(p, paper, ask, master_notes, CW.is_power(spine) is True) or ()]
        _dump(p, script, wd)
    if not painted.get("sheets"):
        CF._sent(p, "paint-ask-sheets")
        try:
            from whatifs import comicwrite as CW, models as M
            with CW.half_price(p["id"], urgent=not CF._masters_wait(p)):
                with _booked_as(PP.SHEETS_STEP):
                    spine = script.get("paper") if isinstance(script.get("paper"), dict) else {}      # the paper says once whether the film is about a power: only then is a power_look asked for and lettered
                    with PP.carried(sheets_carried(p)): sheets = PP.sheets(paper, _sheet_purse(p), ask, book=CW.Book(str(p["id"])), notes=master_notes, power=CW.is_power(spine) is True)
        except (CF.Waits, M.BatchLater):
            CF._back_in(p)
            raise
        except Exception as e:
            CF._back_in(p)
            if type(e) is CW.Declined and not _desk_stage(p, script): raise CF.WriterNo(f"its painter sheets: {scrub(e)[:200]}") from e      # refused for good: no wait ends it
            return _fallback(p, script, wd, f"its painter sheets were not asked ({scrub(e)[:120]})")
        painted["sheets"] = [dict(s) for s in sheets or ()]
        _dump(p, script, wd)
        CF._back_in(p)
    sheets = painted["sheets"]
    if not sheets:
        return _fallback(p, script, wd, "no painter sheets were asked")
    TK.on_sheets(sheets, script.get("paper"))      # the kind's light, and in a love story who must be seen as a grown-up
    try:
        if PP.cause_on():
            pl = PP.film_power_look(sheets, paper, script)
            if pl: painted["power_look"] = pl
    except Exception:
        pass
    lost = set(str(x) for x in (p.get("painted_lost") or ()))
    if flow:      # K33 e: the film's share of second paintings for a deed, the part of its great scenes kept for them
        wide = [sh for sh in sheets if isinstance(sh, dict) and sh.get("flow") == "wide" and str(sh.get("id") or "").startswith("flow_")]
        PB.deed_share(p, wide, FP.great_sheets([sh for sh in wide if not sh.get("ready") and str(sh.get("id")) not in lost], painted["flow"].get("scenes") or [], paper))

    # A related order needs a field from the accepted front sheet, including on a fresh runner.
    front, short, left = {}, "", set()      # left: a flowing film's sheets that the money did not carry: their scenes borrow a painting
    gone = lambda sh: str(sh.get("id") or "") in lost or (sh.get("ready") is False and "money stop" not in str(sh.get("fault")))      # failed for good
    figs = [sh for sh in sheets if isinstance(sh, dict) and sh.get("kind") == "figure" and not PP._is_back(sh)]
    beings = {PB._of(sh).casefold() for sh in figs}
    cast = [sh for sh in sheets if isinstance(sh, dict) and sh.get("flow") == "cast"]
    for sh in figs:
        if not gone(sh):
            front.setdefault(PB._of(sh).casefold(), sh)
    for sh in sheets:      # a being with no living first sheet: the first of its others leads, ordered with the style picture alone
        if isinstance(sh, dict) and sh.get("kind") in PB.FIGURE_KINDS and PB._of(sh).casefold() in beings and not gone(sh):
            front.setdefault(PB._of(sh).casefold(), sh)
    cause = _cause_sheet(sheets, painted.get("power_look"))
    ordered = sorted(sheets, key=lambda sh: 3 if cause and str(sh.get("id") or "") == cause else 0 if sh.get("flow") == "cast" else 1 if sh.get("flow") == "act" else 2 if PP._is_moment(sh) else (0 if front.get(PB._of(sh).casefold()) is sh else 1))
    behind = _behind_first(p, ordered, lost) if flow else set()      # the pages nobody paints before the first one was looked at
    ordered = [sh for sh in ordered if str(sh.get("id") or "") not in behind]
    fields_fetched = False

    def with_reference(sh, trial):
        nonlocal fields_fetched
        if sh.get("flow"):
            if sh["flow"] == "cast": return trial
            if sh["flow"] == "act":      # 2 Jan 2027: over the guide page, with the person's own picture
                two = AC.refs(sh, fields, wd); return dict(trial, refs=two) if two else None
            if not AC.may_paint(sh, sheets, lost): return None      # its people act, and their pages are still out
            need = [c for c in cast if set(c.get("beings") or []) & set(sh.get("beings") or [])]
            if sh.get("waits"): return None      # behind the trial of the larger page (paintpage.settle)
            if any(not c.get("ready") and not (isinstance(c.get("grown"), list) and gone(c)) for c in need): return None      # nobody is painted before the picture of the people is there
            if any(x is not sh and not x.get("ready") and not gone(x) and any(f.get("name") in {n for n, _a in sh.get("seen_whole") or ()} for f in x.get("fields") or ()) for x in sheets if isinstance(x, dict)): return None      # the picture of its whole place is still out
            if sh.get("seen_whole") and not fields_fetched and any((q := (fields.get(n) or {}).get("pic")) and not os.path.isfile(os.path.join(wd, q)) for n, _a in sh["seen_whole"]): fetch_fields(script, wd, p); fields_fetched = True
            shown = FP.refs(p["id"], wd, sh, cast, fields=fields); return dict(trial, text=FP.order(sh, [c for c, _f in shown]), refs=[("", f) for _c, f in shown])
        if PP._is_moment(sh):
            if batch_SL is not None:
                for b in (sh.get("beings") or [])[:3]:
                    first_b = front.get(str(b).strip().casefold())
                    if first_b is not None and not first_b.get("ready") and not gone(first_b):
                        return None
            mrefs = []
            for b in (sh.get("beings") or [])[:3]:
                first_b = front.get(str(b).strip().casefold())
                if first_b is None or not first_b.get("ready"):
                    continue
                for f in first_b.get("fields") or ():
                    pic = (fields.get(f["name"]) or {}).get("pic")
                    if not pic: continue
                    ref = os.path.join(wd, pic)
                    if not fields_fetched and not os.path.isfile(ref):
                        fetch_fields(script, wd, p)
                        fields_fetched = True
                    if os.path.isfile(ref):
                        mrefs.append((str(b).strip(), ref))
                        break
            return dict(trial, refs=mrefs) if mrefs else trial
        first = front.get(PB._of(sh).casefold())
        if sh.get("kind") not in PB.FIGURE_KINDS or first is None or first is sh:
            return trial
        if not first.get("ready"):
            return None
        for f in first["fields"]:
            pic = (fields.get(f["name"]) or {}).get("pic")
            if not pic:
                continue
            ref = os.path.join(wd, pic)
            if not fields_fetched and not os.path.isfile(ref):
                fetch_fields(script, wd, p)
                fields_fetched = True
            if os.path.isfile(ref):
                return dict(trial, ref=ref)
        return None

    def _keep_sheet(sh, rec):
        sid = str(sh.get("id") or "")
        if rec.get("ready"):
            sh["ready"] = True
            _fields_taken(sh, rec)
            pts = rec.get("points") or []
            for j, f in enumerate(rec.get("fields") or ()):
                if not isinstance(f, dict) or not f.get("ok"):
                    continue
                rel = os.path.relpath(str(f["file"]), wd)
                fields[str(f["name"])] = {"pic": rel.replace(os.sep, "/"), "points": pts[j] if isinstance(pts, list) and j < len(pts) and isinstance(pts[j], dict) else {},
                                          "ground": sh.get("ground") or "green"}
            from whatifs import setfilm as SF      # a sheet the Drive did not keep stops the job (_store): a later machine would have no picture of it
            names_list = [os.path.relpath(str(rec["sheet_file"]), wd)] if rec.get("sheet_file") else []
            names_list += [os.path.relpath(str(f["file"]), wd) for f in rec.get("fields") or () if isinstance(f, dict) and f.get("file")]
            if rec.get("sheet_file") and os.path.isfile(str(rec["sheet_file"]) + ".order"): names_list.append(names_list[0] + ".order")
            if rec.get("kept"): sh["kept"] = rec["kept"]
            made = {str(f["name"]): fields[str(f["name"])] for f in rec.get("fields") or () if isinstance(f, dict) and str(f.get("name")) in fields}
            if rec.get("mend"): sh["mend"] = rec["mend"]
            if rec.get("unlooked"): sh["unlooked"] = True      # K37: the film's record says nobody looked at it
            if names_list:      # K30 M3/M4: the row carries the order it was painted from and what was made of it
                SF._store(p, f"paint-{sid}", wd, names_list, {"sheet": sid, "order": rec.get("order"), "kept": rec.get("kept"), "made": made, "list": sh.get("fields"), **({"mend": sh["mend"]} if sh.get("mend") else {})})
        else:
            sh["ready"] = False
            sh["fault"] = str(rec.get("fault") or "not usable")[:200]
        _dump(p, script, wd)

    def _old_kept(sh, trial):
        """JOB K33 d: an archive made by the code before the update names no order: it counts as this order's, once. Its pictures are taken as they are; a figure's points alone are measured again."""
        from whatifs import setfilm as SF, setplan as SPL
        sid = str(sh.get("id") or ""); SF._back(p, wd, f"paint-{sid}")
        at = os.path.join(PB._wd(p["id"], wd), "fields")
        good = [(f, path) for f in sh.get("fields") or () if isinstance(f, dict) and os.path.isfile(path := os.path.join(at, PB.field_name(p["id"], sh, f)))]
        if not good: return False
        pts = []
        if sh.get("kind") in PB.FIGURE_KINDS:
            try: pts = PB._points_sheet([path for _f, path in good], sh, look, p["id"])[0]
            except Exception as e: log(f"comic film {p['id']}: the points of the kept sheet {sid} were not measured ({scrub(e)[:80]})", "WARN", p["id"])
        made = {str(f["name"]): {"pic": os.path.relpath(path, wd).replace(os.sep, "/"), "points": pts[j] if j < len(pts) and isinstance(pts[j], dict) else {}, "ground": sh.get("ground") or "green"} for j, (f, path) in enumerate(good)}
        _fields_taken(sh, {"fields": [{"name": n, "ok": True} for n in made]})
        key = PB.order_key(trial); PB._old_taken(p["id"], sid, key)
        SPL._row(SF.MADE, f"{p['id']}|paint-{sid}", json=SPL._js({"sheet": sid, "order": key, "made": made, "list": sh.get("fields")}))
        _made_ready(sh, {"made": made})
        return True

    def _made_ready(sh, note):
        sid = str(sh.get("id") or "")
        fields.update(note["made"]); sh.update({"ready": True, **({"fields": note["list"]} if note.get("list") else {}), **({"kept": note["kept"]} if note.get("kept") else {}), **({"mend": note["mend"]} if note.get("mend") else {})})
        sh.pop("fault", None); lost.discard(sid)
        if sid in (p.get("painted_lost") or []): p["painted_lost"].remove(sid)
        if str(p.get("out") or "") == f"paint-{sid}": CF._back_in(p)
        _dump(p, script, wd)

    def _kept_before(sh, trial):
        """K30 M4: an archive made from this very order makes the sheet ready: nothing is bought or judged again because the script is older than the archive."""
        from whatifs import setfilm as SF
        sid = str(sh.get("id") or ""); row = SF._rows(p).get(f"paint-{sid}")
        try: note = json.loads(row.get("json") or "{}") if row and row.get("short_id") else {}
        except ValueError: note = {}
        if "order" not in note and note.get("sheet") == sid: return _old_kept(sh, trial)      # JOB K33 d
        if not note.get("made") or note.get("order") != PB.order_key(trial): return False
        SF._back(p, wd, f"paint-{sid}")
        _made_ready(sh, note)
        return True

    def _order_of(sh):
        """Is this sheet ready by an archive of the order it would be bought with now? (a sheet not yet due, its first sheet missing: no)"""
        trial = with_reference(sh, dict(sh, text=PP.order(sh)))
        return trial is not None and _kept_before(sh, trial)

    def _bought(sid):
        """K30 M5: the sheet is paid and in the store: a job stopped from here on has lost nothing."""
        if str(p.get("out") or "") == f"paint-{sid}": CF._back_in(p)

    batch_SL = None
    if buy is None and S("PICTURE_HALF_PRICE_ON", bool):
        from whatifs import sellers as _SL
        pending = [sh for sh in sheets if isinstance(sh, dict) and str(sh.get("id") or "") and str(sh.get("id") or "") not in lost and not sh.get("ready")]
        any_known = any(_SL.pic_known(f"{p['id']}|sheet|{str(sh.get('id') or '')}|{a}") for sh in pending for a in (0, 1))
        if any_known or _SL.picture_later_on(p):
            batch_SL = _SL
    if batch_SL is not None:
        SL = batch_SL
        waiting, to_order, by_sid = [], [], {}
        known_ = lambda: sum(1 for x in sheets if isinstance(x, dict) and (x.get("ready") or x.get("flow") == "act" and AC.settled(x)))      # an action page that was given up lets its scenes go too
        held, had = [], known_()
        for sh in ordered:
            if not isinstance(sh, dict):
                continue
            sid = str(sh.get("id") or "")
            if not sid or sh.get("ready") or sid == p.get("cause_sheet_left") or _order_of(sh) or sid in lost:
                continue
            names = [str(f.get("name") or "") for f in sh.get("fields") or () if isinstance(f, dict)]
            if names and all(n in fields for n in names):
                sh["ready"] = True
                continue
            by_sid[sid] = sh
            trial = dict(sh, text=PP.order(sh))
            s0, s1 = f"{p['id']}|sheet|{sid}|0", f"{p['id']}|sheet|{sid}|1"
            referred = with_reference(sh, trial)
            if referred is None and hand.threads: hand.all_home(); referred = with_reference(sh, trial)      # the people's page may be in hand just now
            if referred is None and not (SL.pic_known(s0) or SL.pic_known(s1)):
                held.append(sh)
                continue
            trial = referred or trial
            bf = lambda s=sid: CF._sent(p, f"paint-{s}")
            if SL.pic_known(s1) or SL.pic_known(s0):
                def read(sh=sh, trial=trial, sid=sid, bf=bf, first=not SL.pic_known(s1)):
                    try:
                        rec = PB.sheet_ready(p["id"], trial, wd, buy=buy, pays=lambda need: _sheet_pays(p, need), look=look, paper=p, skip_pays=True, before_full=bf, kept=lambda: _bought(sid), **({"defer_retry": to_order} if first else {}))
                    except SL.PictureLater as x:
                        waiting.append(x); return
                    if rec is not None:
                        _keep_sheet(sh, rec)
                    if str(p.get("out") or "") == f"paint-{sid}":
                        CF._back_in(p)
                hand.do(read)
            else:
                to_order.append((sh, trial, 0, ""))
        hand.all_home()
        if to_order:
            def pay(items):
                need = sum(PB.sheet_inr(x[0]) * CF.sheet_half(p, x[0]) for x in items)
                figures = sum(1 for x in items if x[0].get("kind") in PB.FIGURE_KINDS or PP._is_moment(x[0]) and x[0].get("flow") != "act")      # the sheets that are looked at
                if figures:
                    try:
                        from whatifs import storyrun as STR
                        need += sum(STR.page_look_inr(x[0]) for x in items if x[0].get("kind") in PB.FIGURE_KINDS or PP._is_moment(x[0]) and x[0].get("flow") != "act")
                    except Exception:
                        pass
                CF._pays(p, f"{len(items)} painted sheets", need, "pictures")
            try:
                try:
                    pay(to_order)
                except CF.Held:      # the cause law's extra sheet yields before none is ordered at all
                    rest = [x for x in to_order if str(x[0].get("id") or "") != cause]
                    if flow:      # a flowing film's last scenes borrow a painting before none is ordered at all
                        while len(rest) > 1:
                            rest = rest[:-1]
                            try: pay(rest); break
                            except CF.Held:
                                if len(rest) == 1: raise
                        else: raise
                        log(f"comic film {p['id']}: room for {len(rest)} of {len(to_order)} painted sheets of its scenes", "WARN", p["id"]); short = "money: "
                    elif not rest or len(rest) == len(to_order): raise
                    else: pay(rest)
                    for x in [x for x in to_order if x not in rest]:      # before to_order is taken over by what is paid for
                        if not flow or str(x[0].get("id") or "") == cause: _leave_sheet(p, x[0])
                        else: left.add(str(x[0].get("id") or ""))
                    to_order = rest
            except CF.Held as e:
                short = "money: "
                log(f"comic film {p['id']}: no room for {len(to_order)} painted sheets ({scrub(e)[:120]}): none is ordered", "WARN", p["id"])
                if flow: left |= {str(x[0].get("id") or "") for x in to_order}
                to_order = []
            for sh in sheets if left else ():      # an action page the money does not carry is given up: its scenes are painted with their people
                if isinstance(sh, dict) and sh.get("flow") == "act" and str(sh.get("id")) in left: sh.update(ready=False, fault="money: no room for this action page"); left.discard(str(sh["id"]))
            for k_now, (item_sh, trial, attempt, _fault) in enumerate(to_order):
                p["sheets_left"] = len(to_order) - k_now - 1 + len(held)      # what the finer painter must leave money for (paintbuy._fine_fits)
                sid = str(item_sh.get("id") or "")
                sh = by_sid.get(sid, item_sh)
                bf = lambda s=sid: CF._sent(p, f"paint-{s}")
                def one(item_sh=item_sh, trial=trial, attempt=attempt, sid=sid, sh=sh, bf=bf):
                    try:
                        path = PB.buy_sheet(p["id"], trial, wd, buy=buy, pays=None, force=attempt > 0, paper=p, skip_pays=True, before_full=bf, kept=lambda s=sid: _bought(s))
                    except SL.PictureLater as x:
                        waiting.append(x); return
                    except SL.Unsettled as x:
                        sh["ready"] = False
                        sh["fault"] = f"the painted sheet {sid} was paid, but its file is gone: {scrub(x)[:120]}"
                        _dump(p, script, wd)
                        if str(p.get("out") or "") == f"paint-{sid}":
                            CF._back_in(p)
                        return
                    if path:
                        try:
                            rec = PB.sheet_ready(p["id"], trial, wd, buy=buy, pays=lambda need: _sheet_pays(p, need), look=look, paper=p, skip_pays=True, before_full=bf, kept=lambda s=sid: _bought(s), **({"second": True} if attempt else {}))
                        except SL.PictureLater as x:
                            if str(p.get("out") or "") == f"paint-{sid}":
                                CF._back_in(p)      # the first picture is here and kept by its order's name: not lost
                            waiting.append(x); return
                        if rec is not None:
                            _keep_sheet(sh, rec)
                        if str(p.get("out") or "") == f"paint-{sid}":
                            CF._back_in(p)
                    else:
                        if PB.refused_now(p["id"], trial) and attempt == 0 and _sheet_pays(p, PB.sheet_inr(item_sh) * CF.sheet_half(p, item_sh)):
                            to_order.append((item_sh, PB.second_order(trial), 1, PB.REFUSED_SAY))      # refused: once more in other words, its own gate asked
                        sh["ready"] = False
                        sh["fault"] = f"the painted sheet {sid} was not bought: the seller or the money stop said no."
                        _dump(p, script, wd)
                        if str(p.get("out") or "") == f"paint-{sid}":
                            CF._back_in(p)
                hand.do(one)
        hand.all_home()
        if waiting:
            raise SL.PictureLater(f"{len(waiting)} painted sheet orders out: {waiting[0]}")
        if held and known_() > had:      # a first sheet came in this visit: those that waited for it go now, before the shots are asked
            return prepare(p, script, v, wd, ask, buy, look)
    else:
        busy = set()      # the pages in hand: bought, their look is out
        for sh in ordered:
            if not isinstance(sh, dict):
                continue
            sid = str(sh.get("id") or "")
            if not sid or sh.get("ready") or sid == p.get("cause_sheet_left") or _order_of(sh) or sid in lost:
                continue
            names = [str(f.get("name") or "") for f in sh.get("fields") or () if isinstance(f, dict)]
            if names and all(n in fields for n in names):
                sh["ready"] = True
                continue
            trial = with_reference(sh, dict(sh, text=PP.order(sh)))
            if trial is None and hand.threads: hand.all_home(); trial = with_reference(sh, dict(sh, text=PP.order(sh)))      # the people's page may be in hand just now
            if trial is None:
                continue
            busy.add(id(sh))
            p["sheets_left"] = sum(1 for x in ordered if isinstance(x, dict) and id(x) not in busy and not x.get("ready") and str(x.get("id") or "") not in lost)
            need = PB.sheet_inr(sh)
            if (sh.get("kind") in PB.FIGURE_KINDS or PP._is_moment(sh)) and sh.get("flow") != "act":
                try:
                    from whatifs import storyrun as STR
                    need += STR.page_look_inr(sh)
                except Exception:
                    pass
            try:
                if SB.looks_out() and not _sheet_pays(p, need): hand.all_home()      # what the looks that are out may cost is known when they are home
                CF._pays(p, f"the painted sheet {sid}", need, "pictures")
            except CF.Held as e:
                short = "money: "
                if sid == cause: _leave_sheet(p, sh); continue
                if sh.get("flow") == "act": sh.update(ready=False, fault="money: no room for this action page"); continue
                log(f"comic film {p['id']}: no room for painted sheet {sid} ({scrub(e)[:120]}): stopping sheet buys", "WARN", p["id"])
                if flow: left |= {str(x.get("id") or "") for x in ordered[ordered.index(sh):] if isinstance(x, dict) and not x.get("ready")}
                break
            def page(sh=sh, trial=trial, sid=sid):
                rec = PB.sheet_ready(p["id"], trial, wd, buy=buy, pays=lambda need: _sheet_pays(p, need), look=look, paper=p, before_full=lambda: CF._sent(p, f"paint-{sid}"), kept=lambda: _bought(sid))
                _keep_sheet(sh, rec); busy.discard(id(sh))
                CF._back_in(p)
            hand.do(page)
        hand.all_home()
    if behind: _dump(p, script, wd); CF._keep(p); raise CF.Waits(f"its first painted page waits until it was looked at, {len(behind)} pages stand behind it: the cell PAINT_HOLD_FIRST set to FALSE lets them go")
    if flow and PG.settle(p, script): _dump(p, script, wd); CF._keep(p); return prepare(p, script, v, wd, ask, buy, look)      # what waited for the trial of the larger page goes now
    _sheets_again(p, ordered, wd, _keep_sheet, lost=lost, cause=cause, ref=with_reference, buy=buy, look=look)      # K37: a page that could not be painted is ordered once more
    if flow and PG.mend(p, script, FP.great_sheets(sheets, painted["flow"].get("scenes") or [], paper)): _dump(p, script, wd); return prepare(p, script, v, wd, ask, buy, look)
    ready = [s for s in sheets if isinstance(s, dict) and s.get("ready")]
    from whatifs import paintbuy as PB2
    if PB2.SMALL.get(p["id"]): p["small_paintings"] = sorted(set(p.get("small_paintings") or []) | PB2.SMALL[p["id"]])
    main = _main_being(paper)
    if short and any(isinstance(s, dict) and s.get("fault") and not s.get("ready") for s in sheets): short = ""      # K33: a seller or a look refused one too: that can pass, so it is no wait for the film's stop
    if flow and not all(c.get("ready") for c in cast):
        return _fallback(p, script, wd, short + "the picture of its people is not usable")
    if main and not flow and not any(str(s.get("kind") or "") == "figure" and str(s.get("of") or "").lower() == main.lower() for s in ready):
        return _fallback(p, script, wd, short + f"its main being {main} has no figure sheet")
    counted = [s for s in sheets if not s.get("mends") and s.get("flow") != "act" and (str(s.get("id") or "") not in left if flow else not ((PP._is_moment(s) or str(s.get("id") or "") == p.get("cause_sheet_left")) and not s.get("ready")))]      # a moment, or a sheet the money left out, costs the film nothing but itself
    have = sum(1 for s in counted if isinstance(s, dict) and s.get("ready"))
    if have * 4 < len(counted) * 3:
        return _fallback(p, script, wd, short + f"only {have} of {len(counted)} painter sheets are usable")
    if flow and left:      # ... and it still takes two scenes of five with a painting of their own
        scenes = painted["flow"]["scenes"]; own = sum(1 for s in scenes if FP.field(s["n"]) in fields or FP.field(s["n"]) + "_b" in fields)
        if own < FP.PAINTED_LEAST * len(scenes): return _fallback(p, script, wd, short + f"only {own} of {len(scenes)} scenes have a painting of their own")
    for name in PP._moment_fields(ready):
        if name in fields: fields[name]["moment"] = True      # the upright cut reads it (paintcut): never swapped for another field, never under a cutout
    for f in [f for s in ready for f in s.get("fields") or [] if isinstance(f, dict) and f.get("face")]:
        if str(f.get("name")) in fields: fields[str(f["name"])].update({k: f[k] for k in ("face", "face2", "eyes") if f.get(k)})      # RULES 58
    fps = _fps(script)
    script["out_fps"] = fps
    files = _files(fields, sheets, wd)
    if flow and not painted.get("shots"):
        AC.staged(painted); AC.told(p, painted)
        painted["shots"] = FP.shots(painted["flow"], fields)
        if not painted["shots"]: return _fallback(p, script, wd, "no scene of it has a painting")
        _dump(p, script, wd)
    if not painted.get("shots"):
        shots = None
        CF._sent(p, "paint-ask-shots")      # a job that dies here loses nothing it was answered: each part's answer is kept as it comes
        try:
            with _booked_as(PP.SHOTS_STEP):
                shots = PP.shots(paper, ready, _ask_purse(p), ask, clock=clock, notes=master_notes, answers=_answers(p, script, wd))
        except CF.Waits:
            CF._back_in(p)
            raise
        except Exception as e:
            log(f"comic film {p['id']}: its painted shots could not be asked ({scrub(e)[:100]}): the safe shots are drawn", "WARN", p["id"])
        if not shots:
            try:
                shots = _safe_clock_shots(paper, ready, clock)
            except Exception:
                shots = []
            if not shots:
                CF._back_in(p)
                return _fallback(p, script, wd, "its painted shots could not be asked or safely built")
        painted["shots"] = [dict(s) if isinstance(s, dict) else s for s in shots or ()]
        painted.pop("asked", None)      # they stand in the shots now
        _dump(p, script, wd)      # the paid shots are kept before any plan is made: a killed job asks them once
        CF._back_in(p)
    elif painted.get("safe") and not flow:      # the next working day: the missing shots alone are asked once more
        _ask_missing(p, script, wd, paper, ready, clock, ask, master_notes)
    _mark_safe(painted)
    if not _safe_unfinished(script, v, painted.get("safe") or []):      # too many have their own road (_safe_gate): the next working day
        _safe_again(p, script, wd, paper, ready, clock, ask, master_notes)      # K37: a shot code would stand in for is asked for once more
    _stand_ins(script, v)
    _safe_gate(p, script, v, wd)
    if MA.on():
        def hear(_craft):
            heard = MA.sound(painted.get("shots") or [], _purse(p, "pictures"), ask, paper, **TK.craft(script.get("paper"), "SOUND"))
            if heard is not None: painted["shots"] = heard
            return None
        _ask_masters(p, script, v, wd, ("sound",), hear)
    shots = painted.get("shots") or []
    times = shot_times(script, v)
    plans = []
    painted["plans"] = plans
    for i, shot in enumerate(shots):
        dur = float(times[i][1] - times[i][0]) if i < len(times) else float((shot or {}).get("secs") or 2.0)
        row = _row_for_shot(script, paper, i)
        plan = _plan_for(row, shot if isinstance(shot, dict) else {}, files, ready, dur, fps)
        if isinstance(shot, dict) and shot.get("safe"):      # its own plan failed: the neighbour's painting before an empty one
            stand = _stand_in(script, paper, i)
            made = _plan_for(row, stand, files, ready, dur, fps) if stand is not None else None
            if made is not None and not stand.get("safe"):
                plan = made
                shots[i] = dict(stand, safe=True)
        plans.append(plan)
        _dump(p, script, wd)      # each plan kept at once: a killed job plans only what is missing
    _mark_safe(painted)
    _safe_gate(p, script, v, wd)
    _eye_film(script, v, files, ready)
    if len(plans) != len(shots) or not plans or any(pl is None for pl in plans):
        return _fallback(p, script, wd, "a painted shot has no plan")
    p["painted_fields"] = len(fields)
    _dump(p, script, wd)
    return script


def replan(p, script, idxs, words=(), v=None, wd=None, ask=None, keep=0.0, only=None, paint=None, whys=None):
    """New shots for the named lines (paintplan asked once more, with their words), planned again; only the changed lines come back. No room: nothing asked, nothing changed. Lines are named, shots are replaced: a shot covering a named line (one line, part of a long line, or two short ones) is asked again over the whole clock and replaced only where the new shot covers exactly its lines, so the film's times never move. Shots without clock times (the old way) are asked a line at a time as before."""
    if not is_painted(script) or not idxs:
        return []
    from whatifs import comicfilm as CF, paintplan as PP
    painted = script["painted"]
    sheets = [s for s in painted.get("sheets") or () if isinstance(s, dict) and s.get("ready")]
    if v is None and wd:
        try:
            with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f:
                v = json.load(f)
        except Exception:
            v = None
    paper_all = paper_shots(script, v)
    clock = _clock_of(v)
    todo = sorted({int(i) for i in idxs if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(paper_all)})
    if not todo:
        return []
    flow, anew = isinstance(painted.get("flow"), dict), []
    if flow:      # mend 7: the scenes as they stand are remembered (oldnew.settle compares), and a fault of the painting is painted again instead of told anew over the same painting
        from whatifs import oldnew as ON
        mine = lambda k: _shot_line_idxs(old_shots_[k], k, len(paper_all)); old_shots_ = painted.get("shots") or []
        hit = [k for k in range(len(old_shots_)) if (only is None or k in only) and set(mine(k)) & set(todo)]
        said = lambda k: next((str(w) for w in words or () if str(w).startswith(f"scene {old_shots_[k].get('n')}: ")), "") or "; ".join(dict.fromkeys(str((whys or {})[i]) for i in mine(k) if (whys or {}).get(i))) or " ".join(str(w) for w in words or ())
        ON.remember(painted, {k: said(k) for k in hit})
        if paint: anew = ON.repaint(p, script, v, wd, {k: paint[k] for k in hit if k in paint})
        if anew: only = set(hit) - set(anew); todo_ = sorted({i for k in only for i in mine(k)} & set(todo))
        if anew and not todo_:
            ON.unchanged(painted); _dump(p, script, wd); return sorted({i for k in anew for i in mine(k)} & set(todo))
    try:
        CF._pays(p, "the painted shots again", _ask_most(PP.SHOTS_STEP, sheets), "check")
    except Exception as e:
        log(f"comic film {p['id']}: the painted shots were not asked again ({scrub(e)[:120]})", "WARN", p["id"])
        return []
    extra = " ".join(str(w or "").strip() for w in (words or ()) if str(w or "").strip())
    if isinstance(painted.get("flow"), dict):
        from whatifs import flowplan as FP
        got = FP.again(p, script, todo, extra, v, wd, ask, keep, only); ON.unchanged(painted)
        if wd and painted.get("told_was"): _dump(p, script, wd)
        return sorted(set(got) | {i for k in anew for i in mine(k)} & set(todo))
    files = _files(painted.get("fields") or {}, painted.get("sheets") or (), wd)
    fps = _fps(script)
    old_shots = painted.get("shots") or []
    clock_shots = clock is not None and any(isinstance(s, dict) and isinstance(s.get("t0"), (int, float)) for s in old_shots)
    if clock_shots:
        todo_shots = [si for si, s in enumerate(old_shots) if set(_shot_line_idxs(s, si, len(paper_all))) & set(todo)]
        if not todo_shots:
            return []
        sub = []
        for i, r in enumerate(paper_all):
            r = dict(r)
            if extra and i in todo:
                r["seen"] = f"{r.get('seen') or ''} [viewer: {extra}]".strip()
            sub.append(r)
        named = {k for si in todo_shots for k in _shot_line_idxs(old_shots[si], si, len(paper_all))} | set(todo)      # only the parts that hold them are asked
        g = (p.get("eye") or {}).get("grave_days")      # K46: another day of making a grave fault again is another ask, never yesterday's kept answer
        asking = f"mend{p.get('rounds') or 0}.{p.get('again') or 0}.{p.get('viewer_rounds') or 0}.{int(bool(p.get('misfit_redrawn')))}" + (f".g{g}" if g else "") + "|"
        try:
            new = PP.shots(sub, sheets, _purse(p, "check", keep), ask, clock=clock, answers=_answers(p, script, wd, asking), only=named, stands=old_shots)
        except Exception as e:
            log(f"comic film {p['id']}: the painted shots could not be asked again ({scrub(e)[:120]})", "WARN", p["id"])
            return []
        times = shot_times(script, v)
        matched = []
        for si in todo_shots:
            want = set(_shot_line_idxs(old_shots[si], si, len(paper_all)))
            cand = next((s for s in new or () if isinstance(s, dict)
                         and (s.get("t0"), s.get("t1")) == (old_shots[si].get("t0"), old_shots[si].get("t1"))
                         and set(_shot_line_idxs(s, si, len(paper_all))) == want), None)
            if cand is None:      # the writer moved a bound: the one new shot of these lines takes the one old shot's times
                cand = _only_shot(old_shots, new, si, want, len(paper_all))
            if cand is None or cand.get("safe"):      # a mend never puts a safe shot into a finished film
                log(f"comic film {p['id']}: mend not taken: shot {si + 1}", "WARN", p["id"])
                p.setdefault("mend_not_taken", []).append(si + 1)
            else:
                matched.append((si, dict(cand, n=old_shots[si].get("n", si + 1))))
        if not matched:
            return []
        changed = []
        for si, cand in matched:
            dur = float(times[si][1] - times[si][0]) if si < len(times) else float(cand.get("secs") or 2.0)
            plan = _plan_for(_row_for_shot(script, paper_all, si), cand, files, sheets, dur, fps)
            if plan is None or cand.get("safe"):
                continue
            plans = painted.setdefault("plans", [])
            while len(plans) <= si:
                plans.append(None)
            if plan != plans[si] or cand != old_shots[si]:
                plans[si] = plan
                painted["shots"][si] = cand
                changed += [li for li in _shot_line_idxs(cand, si, len(paper_all)) if li in todo]
                if wd:
                    _dump(p, script, wd)
        if changed:
            _eye_film(script, v, files, sheets)
            if wd:
                _dump(p, script, wd)
        return sorted(set(changed))
    times = shot_times(script, v)
    sub = []
    for i in todo:
        r = dict(paper_all[i])
        if extra:
            r["seen"] = f"{r.get('seen') or ''} [viewer: {extra}]".strip()
        sub.append(r)
    try:
        new = PP.shots(sub, sheets, _purse(p, "check", keep), ask, told=[(r, s) for r, s in zip(paper_all[:todo[0]], old_shots) if isinstance(s, dict)])      # the first deed is judged once a film
    except Exception as e:
        log(f"comic film {p['id']}: the painted shots could not be asked again ({scrub(e)[:120]})", "WARN", p["id"])
        return []
    changed = []
    for j, shot in enumerate(new or ()):
        if j >= len(todo) or not isinstance(shot, dict):
            continue
        i = todo[j]
        if shot.get("n") not in (None, i + 1) or shot.get("safe"):      # a mend never puts a safe shot into a finished film
            continue
        dur = float(times[i][1] - times[i][0]) if i < len(times) else float(shot.get("secs") or 2.0)
        plan = _plan_for(paper_all[i], shot, files, sheets, dur, fps)
        if plan is None or shot.get("safe"):
            continue
        plans = painted.setdefault("plans", [])
        while len(plans) <= i:
            plans.append(None)
        if plan != plans[i]:
            plans[i] = plan
            if i < len(painted.get("shots") or ()):
                painted["shots"][i] = shot
            changed.append(i)
            if wd:
                _dump(p, script, wd)
    if changed:
        _eye_film(script, v, files, sheets)
        if wd:
            _dump(p, script, wd)
    return changed


def _only_shot(old_shots, new, si, want, n_lines):
    """The new shot for old shot si where exactly one old and one new shot cover the lines `want`, at the OLD times; else None."""
    if sum(set(_shot_line_idxs(s, i, n_lines)) == want for i, s in enumerate(old_shots)) != 1:
        return None
    found = [s for s in new or () if isinstance(s, dict) and set(_shot_line_idxs(s, si, n_lines)) == want]
    if len(found) != 1 or not isinstance(old_shots[si].get("t0"), (int, float)):
        return None
    old = old_shots[si]
    return dict(found[0], t0=old["t0"], t1=old["t1"], secs=round(float(old["t1"]) - float(old["t0"]), 3))


def mend(p, script, ev, wd, ask=None):
    """What the viewer or the check named, by scene, row, line, place or picture, as new shots for those lines. Returns how many dB further the bed lies (a line not heard, as today)."""
    under = 0.0
    lines, words, paint, whys = set(), [], {}, {}
    rows = script.get("rows") or []
    def add_row(i):
        if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(rows) and isinstance(rows[i], dict):
            li = rows[i].get("line")
            lines.add(int(li) if isinstance(li, int) and not isinstance(li, bool) else i)
        elif isinstance(i, int) and not isinstance(i, bool):
            lines.add(i)
    for m in (ev or {}).get("mend") or []:
        if not isinstance(m, dict):
            continue
        if str(m.get("why") or "").strip():
            words.append(str(m["why"]).strip())
        was = set(lines)
        if isinstance(m.get("scene"), int):
            add_row(m["scene"])
            if isinstance(m.get("row"), int):
                add_row(m["row"])
        elif isinstance(m.get("row"), int):
            add_row(m["row"])
        elif isinstance(m.get("line"), int):
            under = 3.0      # a line not heard is mixed softer underneath; its pictures are not at fault (mend 7)
        elif "place" in m:
            for i, r in enumerate(rows):
                if isinstance(r, dict) and (r.get("place") == m["place"] or r.get("set") == m["place"]):
                    add_row(i)
        elif isinstance(m.get("picture"), int):
            add_row(m["picture"])
        for i in lines - was:
            whys[i] = str(m.get("why") or "")
            if m.get("of") == "painting": paint[i] = whys[i].split(" should be ", 1)[1] if " should be " in whys[i] else f"no {whys[i]}"
    if lines:
        at = {}
        for k, s in enumerate((script.get("painted") or {}).get("shots") or []) if paint else ():
            if (i := next((i for i in _shot_line_idxs(s, k, len(script.get("lines") or [])) if i in paint), None)) is not None: at[k] = paint[i]
        replan(p, script, sorted(lines), words, wd=wd, ask=ask, paint=at, whys=whys)
    return under


# ------------------------------------------------------------------ segments, files, shares
def _eye_film(script, v, files, sheets):
    """The laws of the eye that need the whole film and its voice (whatifs/eyelaws.py film), laid on the plans in place."""
    from whatifs import eyelaws as EY
    painted = script.get("painted") or {}
    shots, plans = painted.get("shots") or [], painted.get("plans") or []
    paper = paper_shots(script, v)
    clock = v.get("clock") if isinstance(v, dict) else None
    EY.film(plans, shots, [_row_for_shot(script, paper, i) for i in range(len(plans))], files, sheets, times=shot_times(script, v),
            words=(clock or {}).get("words") if isinstance(clock, dict) else ())


def _cuts_of(plan, shot, frames, fps):
    """Frame offsets inside one shot where its views begin: seconds a plain cut names, a view's own "secs" shared in order, or a cut's at/t (a frac of the shot)."""
    raw = None
    for src in (plan or {}, shot or {}):
        if isinstance(src, dict) and isinstance(src.get("cuts"), (list, tuple)):
            raw = src["cuts"]
            break
    if not raw:
        return []
    vals, cum = [], 0.0
    for c in raw:
        try:
            if isinstance(c, dict):
                if c.get("secs") is not None and c.get("at") is None and c.get("t") is None:
                    cum += float(c["secs"])
                    vals.append(cum)
                    continue
                v = c.get("at", c.get("t", c.get("second", c.get("sec"))))
                if v is None:
                    continue
                v = float(v) * frames / fps if c.get("frac") is not None else float(v)
            else:
                v = float(c)
        except (TypeError, ValueError):
            continue
        vals.append(v)
    return sorted({int(round(v * fps)) for v in vals if 0 < v * fps < frames})


BREATH_MOST_S, BREATH_LEAST_S, BREATHS_MOST = 0.2, 0.125, 4      # the breath before a great deed: three frames of 24 at least, a fifth of a second at most, four a film
HEIGHTS = {"climax": 4, "strike": 3, "moment": 2, "big": 1, "send": 1}      # the marks that make a scene one of the film's heights (flowplan._facts), by their weight
AGAINS_MOST, AGAIN_NEARER, AGAIN_NEAR_LEAST, BEFORE_BLOW_S, AFTER_BLOW_S = 2, 1.35, 1.25, 0.2, 0.3      # a deed seen once more: twice a film at most, so much nearer (never under the second figure), so long before the blow; the first view goes on so long after it
GOES_ON_A_S, GOES_ON_MOST, GOES_EARLY_S, GOES_TO = 0.08, 0.10, 0.15, 0.6      # else the camera goes on: so much nearer a second and at most, begun so long before the deed is done, so far of the way to the face


def _heights(script, v=None):
    """{shot: (is it the film's greatest deed, its weight, its start, its end, the second of its blow or None, is that a blow, the greatest deed's silence)} of the scenes marked as a height."""
    from whatifs import eyemend as EYE, score as SC, stagesound as SO
    clock = _clock_of(v); total = _clock_end(clock)      # the clock's own end: each machine that names a segment holds another record of the voice
    if not isinstance(clock, dict): return {}
    painted = script.get("painted") or {}; shots, lines = painted.get("shots") or [], script.get("lines") or []
    heard = EYE.effects(script, [{"t": float(t), "name": name, "gain": 1.0} for t, name in hits(script, {"clock": clock, "seconds": total})])
    told = script if SO.moments(script) or not (m := SO.told_moment(script, clock, heard)) else dict(script, moments=[m])
    deed, silent, out = None, 0.0, {}
    if deep := SC._deep_of(told, clock, total):
        deed, start, stop = deep
        if strike := SO.deep_strike(told, clock, heard):
            every = SO.moments(told); deed = strike[0]; start, stop = SO.hush_window(deed, every[SO.deep_index(every, SO._lines_of(told))], True)
        silent = deed - (start if stop > start else deed - SO.DEEP_OUT_S[0])      # the greatest deed holds only inside its own silence
    for i, (a, b) in enumerate(shot_times(script, {"clock": clock, "seconds": total})):
        if i >= len(shots): break
        rows = [x for j in _shot_line_idxs(shots[i], i, len(lines)) for x in (lines[j], _row_for_line(script, j)) if isinstance(x, dict)]
        weight = sum(w for k, w in HEIGHTS.items() if any(r.get(k) for r in rows))
        if not weight: continue
        great = deed is not None and a <= deed < b
        own = sorted((h for h in heard if a <= h["t"] < b), key=lambda h: (not re.search(SO.BLOWS, str(h["name"])), h["t"]))
        out[i] = (great, weight, a, b, deed if great else own[0]["t"] if own else None, great or bool(own and re.search(SO.BLOWS, str(own[0]["name"]))), silent)
    return out


def _zoom(x):
    """How near a view's camera stands at its end, as it is seen: a painting at the back moves by 45 of 100 of the push (paintlive)."""
    C = x.get("cam") or {}
    return float(C["keys"][-1][3]) if C.get("keys") else 1 + .45 * (float(C.get("push", [1.03, 1.12])[-1]) - 1)


def _face(x):
    """Where the camera goes: what the view looks at, else where a figure was placed, else a little above the middle."""
    from whatifs import paintplan as PP
    p = PP._target_of({**x, "layers": x.get("was") or x.get("layers")})
    return [.5, .42] if list(p) == [.5, .5] else [min(1.0, max(0.0, float(q))) for q in p]


def _goes_on(x, secs):
    """A view that stands after its deed: its camera goes on to the face that reacts. One whose camera moves already stays as it is."""
    from whatifs import paintalive as PA
    C = x.get("cam") or {}; push = C.get("push", [1.03, 1.12]); done = float(x["stands"]["done"])
    if secs - done <= PA.STAND_DONE_S or C.get("keys") or abs(push[-1] - push[0]) > .01 or C.get("slide"): return x
    z = _zoom(x); at = C.get("at", [.5, .5]); mid = [round(float(q) + (.5 - float(q)) / z, 4) for q in at]; face = _face(x)
    to = [round(a + (b - a) * GOES_TO, 4) for a, b in zip(mid, face)]; near = round(z * (1 + min(GOES_ON_MOST, GOES_ON_A_S * (secs - done + GOES_EARLY_S))), 4)
    return {**x, "cam": {"keys": [[0.0, *mid, round(z, 4), 0], [round(max(0.0, done - GOES_EARLY_S), 3), *mid, round(z, 4), 0, "io"], [round(secs, 3), *to, near, 0]]}}


def _seen_again(x, blow, secs):
    """The view with the end of its deed once more, from just before its blow and nearer; None where that would not be nearer or would be a stutter."""
    from whatifs import paintalive as PA
    st = x["stands"]; clip = x["layers"][0]["film"]; skip, speed = float(clip.get("skip") or 0), float(clip.get("speed") or 1)
    struck = skip + blow * speed      # the blow's second in the clip
    near = _zoom(x); closer = min(1.6, near * AGAIN_NEARER)
    begin = max(skip, struck - BEFORE_BLOW_S * PA.TAIL_SLOWEST)
    rest = min(max(float(st["secs"]), PA.VIEW_LEAST_S), (st["end"] - begin) / PA.TAIL_SLOWEST + PA.STAND_DONE_S)
    first = secs - rest
    if not (blow > 0 and struck < st["end"] and closer >= near * AGAIN_NEAR_LEAST and rest >= PA.VIEW_LEAST_S - 1e-6 and first - blow >= AFTER_BLOW_S): return None
    view = {k: copy.deepcopy(z) for k, z in x.items() if k not in ("early", "lead", "replay", "stands", "cover", "bridge", "bridge_out", "letters", "hits", "trim", "span")}
    view["secs"] = round(rest, 3); view["layers"][0]["film"].update(t0=0.0, skip=round(begin, 3), speed=PA.TAIL_SLOWEST)
    for q in view["layers"][1:]:      # what is drawn over the blow comes with it
        for k in ("t0", "t1"):
            if isinstance(q.get(k), (int, float)): q[k] = round(max(0.0, (skip + q[k] * speed - begin) / PA.TAIL_SLOWEST), 3)
    view["again"] = True; face = _face(x); view["cam"] = {"keys": [[0.0, *face, round(closer, 3), 0], [view["secs"], *face, round(min(1.6, closer * 1.03), 3), 0]]}
    return {**_goes_on(x, first), "replay": {"secs": view["secs"], "view": view}}


NEAR_CUT = (1.35, 1.25)      # a near cut: the same clip runs on, seen so much nearer: a small head the first, a great one the second
NEAR_CUT_LEAST_S, NEAR_FACE_S = 0.8, 1.2      # no piece is shorter; and a face is seen so long at a scene's end
NEAR_SHARE = 1 / 3            # so many of a film's scenes at most
NEAR_MOVES = (0.055, 0.075)   # how far the head may move in the near piece, as shares of the picture


def near_marks(p, script, wd):
    """Where the faces are in this film's own clips, looked for once by code (headseen.track, Rs 0) and kept in the paper, so that every machine cuts alike: painted["faces"] = {clip: [[second, x, y, r]]}. Never a stop. Returns whether anything was added."""
    painted = (script or {}).get("painted")
    if not isinstance(painted, dict): return False
    from whatifs import headseen as HS, paintalive as PA
    known = painted.setdefault("faces", {}); new = []
    for x in painted.get("plans") or []:
        L = (x.get("layers") or [{}])[0] if isinstance(x, dict) else {}; pic = (L.get("film") or {}).get("pic") if isinstance(L, dict) and isinstance(L.get("film"), dict) and isinstance(x.get("was"), list) else None
        if pic and pic not in known and pic not in new: new.append(pic)
    if not new: return False
    try:
        if any(not os.path.isfile(os.path.join(wd, n)) for n in new): PA.fetch(script, wd, p)
        for n in new:
            if os.path.isfile(os.path.join(wd, n)): known[n] = HS.track(os.path.join(wd, n))
    except Exception as e: log(f"comic film {(p or {}).get('id')}: its faces were not looked for ({type(e).__name__}: {scrub(e)[:100]}): it has fewer near cuts", "WARN", (p or {}).get("id"))
    if any(n in known for n in new): _dump(p, script, wd); return True
    return False


def _crosses(q, x, y, half):
    """A head's box [x0, y0, x1, y1] that the view round (x, y) shows in part only."""
    a, b, c, d = x - half, y - half, x + half, y + half
    return not (q[2] <= a or q[0] >= c or q[3] <= b or q[1] >= d) and not (q[0] >= a - .005 and q[1] >= b - .005 and q[2] <= c + .005 and q[3] <= d + .005)


def _near_cut(x, secs, faces, blow=None):
    """(the view with a near cut, how it is cut: "blow" or "face"), or None. On the blow, else for the scene's last NEAR_FACE_S, the same clip runs on and is seen nearer, on a face that hardly moves there: one jump in the camera's own keys, so no time, no word and no sound moves."""
    C = x.get("cam") or {}; push = C.get("push", [1.03, 1.12]); clip = (x.get("layers") or [{}])[0].get("film") if isinstance((x.get("layers") or [{}])[0], dict) else None
    if not isinstance(clip, dict) or not isinstance(x.get("was"), list) or C.get("keys") or C.get("slide") or C.get("word") == "follow" or x.get("stands") or x.get("replay") or x.get("cuts"): return None
    way = faces.get(clip.get("pic")) or []; skip, speed, t0 = float(clip.get("skip") or 0), float(clip.get("speed") or 1), float(clip.get("t0") or 0)
    for how, cut in ([("blow", blow)] if blow is not None else []) + [("face", secs - NEAR_FACE_S)]:
        if cut < NEAR_CUT_LEAST_S - 1e-6 or secs - cut < NEAR_CUT_LEAST_S - 1e-6: continue
        a, b = skip + (cut - t0) * speed, skip + (secs - t0) * speed; seen = [q for q in way if a - .13 <= q[0] <= b + .13]
        if len(seen) < 3 or seen[0][0] > a + .3 or seen[-1][0] < b - .55 or any(m[0] - n[0] > .55 for n, m in zip(seen, seen[1:])): continue      # not in sight all the way
        X, Y = [q[1] for q in seen], [q[2] for q in seen]
        if max(X) - min(X) > NEAR_MOVES[0] or max(Y) - min(Y) > NEAR_MOVES[1]: continue
        r = max(q[3] for q in seen); z0, z1 = 1 + .45 * (float(push[0]) - 1), 1 + .45 * (float(push[-1]) - 1); zc = z0 + (z1 - z0) * cut / secs; near = min(1.6, zc * (NEAR_CUT[0] if r < .11 else NEAR_CUT[1]), max(1.0, .28 / r)); at = C.get("at", [.5, .5])
        if near < zc * 1.08: continue      # a face so large is near already: no cut that goes no nearer
        mid = lambda z: [round(float(q) + (.5 - float(q)) / z, 4) for q in at]; fx, fy = (max(X) + min(X)) / 2, (max(Y) + min(Y)) / 2; half = .5 / near
        ax, ay = min(1 - half, max(half, fx)), min(1 - half, max(half, fy + .08 / near)); c = round(cut, 3)      # the eyes a little over the middle
        boxes = [[max(0.0, q[0]), max(0.0, q[1]), min(1.0, q[2]), min(1.0, q[3])] for t, B in clip.get("faces") or [] if a - .25 <= t <= b + .25 for q in B]      # every head of our own clip is whole in the near view or not in it
        if any(_crosses(q, ax, ay, .5 / z) for z in (near, min(1.6, near * 1.02)) for q in boxes): continue
        return {**x, "cam": {"keys": [[0.0, *mid(z0), round(z0, 4), 0], [round(c - .001, 3), *mid(zc), round(zc, 4), 0], [c, round(ax, 4), round(ay, 4), round(near, 4), 0], [round(secs, 3), round(ax, 4), round(ay, 4), round(min(1.6, near * 1.02), 4), 0]]}, "near_cut": [how, c]}, how
    return None


def _near_cuts(script, v, plans):
    """The near cuts of a film: its first two scenes, then its blows (the greatest first), then the faces; about one scene in three, never two of a kind in a row, never the last scene (it lives on: _live_end)."""
    faces = ((script or {}).get("painted") or {}).get("faces") or {}
    if not any(faces.values()): return plans
    try: found = _heights(script, v)
    except Exception: found = {}
    times = shot_times(script, v); n = min(len(plans), len(times)); most = max(1, int(round(n * NEAR_SHARE))); done = {i: "again" for i, x in enumerate(plans) if isinstance(x, dict) and x.get("replay")}; mine = 0
    rank = lambda i: (0, i, 0) if i < 2 else (1, *(-float(q) for q in found[i][:2]), i) if i in found and found[i][5] and found[i][4] is not None else (2, i % 3, i)
    for i in sorted(range(n - 1), key=rank):
        if mine >= most: break
        x = plans[i]
        if not isinstance(x, dict) or i in done: continue
        start = times[i][0] - float(x.get("lead") or 0); secs = times[i][1] - float(x.get("early") or 0) - start; h = found.get(i)
        got = _near_cut(x, secs, faces, h[4] - start if h and h[5] and h[4] is not None else None)
        if got and all(done.get(j) != got[1] and (i < 2 and j < 2 or j not in done) for j in (i - 1, i + 1)): plans[i], done[i] = got; mine += 1
    return plans


def as_cut(script, v=None):
    """The plans as they are cut: what stands after its deed (_stood), and the near cuts (_near_cuts)."""
    return _near_cuts(script, v, _stood(script, v))


def _stood(script, v=None):
    """Where a view still stands after its deed (paintalive._retime, "stands"): the two greatest heights with a blow see its end once more, from just before the blow and nearer
    ("replay"); in every other view the camera goes on to the face that reacts."""
    from whatifs import facewhole as FW
    plans = list(((script or {}).get("painted") or {}).get("plans") or [])
    standing = [i for i, x in enumerate(plans) if isinstance(x, dict) and x.get("stands")]
    if not standing: return plans
    try: found = _heights(script, v)
    except Exception as e:
        log(f"no deed is seen twice ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); found = {}
    times = shot_times(script, v); taken = 0
    for i in sorted(standing, key=lambda i: (*found[i][:2], -i) if i in found else (False, 0, -i), reverse=True):
        if i >= len(times): continue
        x = plans[i]; start = times[i][0] - float(x.get("lead") or 0); secs = times[i][1] - float(x.get("early") or 0) - start
        got = _seen_again(x, found[i][4] - start, secs) if taken < AGAINS_MOST and i in found and found[i][5] and found[i][4] is not None and FW.may_near(x, i, script) else None
        taken += bool(got); plans[i] = got or _goes_on(x, secs)
    return plans


def breaths(script, v=None):
    """[(from, to)] in film seconds in which the picture holds, and the sound with it: before the hit of a scene marked as a height, the greatest deed first, BREATHS_MOST at most. It is shorter or left
    out where the scene has no room before the hit, or behind it to catch up in (paintlive.CATCH_UP)."""
    from whatifs import paintlive as PL, score as SC
    try:
        clock = _clock_of(v)
        if not (isinstance(clock, dict) and SC.on(script, _clock_end(clock))): return []
        plans, found = as_cut(script, v), []
        for i, (great, weight, first, b, at, _blow, silent) in _heights(script, v).items():
            if at is None: continue
            plan = plans[i] if i < len(plans) and isinstance(plans[i], dict) else {}
            a, b = first - float(plan.get("lead") or 0), b - float(plan.get("early") or 0) - float((plan.get("replay") or {}).get("secs") or 0)      # where the picture really is cut
            hold = min(BREATH_MOST_S, at - a, (b - at) * (PL.CATCH_UP - 1), silent if great else BREATH_MOST_S)
            if hold >= BREATH_LEAST_S - 1e-9: found.append(((great, weight, -first), (round(at - hold, 3), round(at, 3))))
        return sorted(w for _rank, w in sorted(found, reverse=True)[:BREATHS_MOST])
    except Exception as e:
        log(f"the picture takes no breath before its great deeds ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); return []


def _held_for(out, holds, fps):
    """Each breath laid into the segments of its own scene, on that shot's clock."""
    from whatifs import paintlive as PL
    for a, b in holds:
        for s in out:
            if s["shot_from"] / fps <= a + 1e-6 and s["to"] / fps > a and s["from"] / fps < b + (b - a) / (PL.CATCH_UP - 1):
                s["plan"] = {**s["plan"], "breath": [round(a - s["shot_from"] / fps, 3), round(b - s["shot_from"] / fps, 3)]}
    return out


def segments(script, v=None):
    """One segment a shot (or a view in it): its plan, its frames in the film and in its shot. A shot whose plan is a LIST (paintplan.plan on a shot with cuts) gives one segment a view, each view its own plan and its own clock from 0 (shot_from is the view's first frame). The views partition the film's pictures, so nothing is gained or lost at a cut. Shot times come from shot_times alone."""
    painted = (script or {}).get("painted") or {}
    plans, shots = as_cut(script, v), painted.get("shots") or []
    times = shot_times(script, v)
    fps = _fps(script)
    if not times:
        return []
    total = float(times[-1][1])
    bounds = [int(round(times[i][0] * fps)) for i in range(len(times))] + [int(round(total * fps))]
    bounds = [max(bounds[i - 1], b) if i else b for i, b in enumerate(bounds)]
    bounds[-1] = int(round(total * fps))
    for i, plan in enumerate(plans[:max(0, len(bounds) - 2)]):      # a cut that moved (paintalive._retime): this shot ends so much sooner, the next one begins then
        if isinstance(plan, dict) and plan.get("early"): bounds[i + 1] = max(bounds[i], bounds[i + 1] - int(round(float(plan["early"]) * fps)))
    out = []
    from whatifs import paintalive as PA, paintplan as PP
    for i, plan in enumerate(plans):
        if i >= len(bounds) - 1:
            break
        a, b = bounds[i], bounds[i + 1]
        shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}
        lead = float(plan.get("lead") or 0) if isinstance(plan, dict) else 0.0
        if isinstance(plan, dict) and (lead or plan.get("early")): plan = {**plan, "secs": round((b - a) / fps, 4)}
        plan = PA.covered(plan, (b - a) / fps)      # RULES 81: what stands after the last day is on screen 2 s at most
        if isinstance(plan, list) and plan:
            views = [p if isinstance(p, dict) else {"secs": 0, "layers": []} for p in plan]
            dur_s = float(times[i][1] - times[i][0])
            edges, cum, prev = [a], 0.0, a
            for p in views[:-1]:
                cum += float(p.get("secs") or 0)
                edge = int(round((times[i][0] - lead + cum) * fps)) if dur_s else prev
                edge = min(b, max(prev, edge))
                edges.append(edge); prev = edge
            edges.append(b)
            for j, vp in enumerate(views):
                if edges[j + 1] <= edges[j]:
                    continue
                out.append({"shot": i, "seg": j, "view": j, "from": edges[j], "to": edges[j + 1], "frames": edges[j + 1] - edges[j],
                            "shot_from": edges[j], "fps": fps, "start_s": round(edges[j] / fps, 3), "plan": vp})
            continue
        offs = [0] + _cuts_of(plan, shot, b - a, fps) + [b - a]
        for j in range(len(offs) - 1):
            if offs[j + 1] <= offs[j]:
                continue
            out.append({"shot": i, "seg": j, "view": j, "from": a + offs[j], "to": a + offs[j + 1], "frames": offs[j + 1] - offs[j],
                        "shot_from": a, "fps": fps, "start_s": round((a + offs[j]) / fps, 3), "plan": plan if isinstance(plan, dict) else {}})
    out = _sub_ask(PP.loud_words(_live_end(_held_for(out, breaths(script, v), fps), script), script, v), script, v)
    from whatifs import finish as FIN
    from whatifs import facewhole as FW
    out = [{**g, "plan": P} for g, P in zip(out, FW.known([g["plan"] for g in out], [g["shot"] for g in out], script))]
    from whatifs import calls as CALL
    if CALL.of(v):      # whose picture each call sounds in
        paper = (script or {}).get("lines") or []
        for g in out:
            i = g["shot"]; shot = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}
            if got := CALL.over(v, g["from"] / fps, g["to"] / fps, shot, _row_for_shot(script, paper, i)): g["calls"] = got
    return [{**g, "plan": P} for g, P in zip(out, FIN.first_light([g["plan"] for g in out], [g["from"] / fps for g in out], script))]


SUB_ASK_S = 5.0                         # the seconds the one small ask stands over the last picture, after the last word alone
SUB_BOX = (0.36, 0.80, 0.80, 0.875)      # where, as parts of the picture: low, the corners left to the end screen
NEXT_BOX = (0.14, 0.80, 0.86, 0.875)     # ... a film's whole title, in a film without the tail
SUB_OLD = (3.5, (0.27, 0.80, 0.73, 0.875))      # a film begun before the tail (END_TAIL_S) ends as it was begun
END_TAIL_S = 6.0            # so long a long film lives on after its last word: its last picture goes on moving, nobody speaks, the music goes. Counted apart: filmlaws.END_AFTER_S stays the law of the STORY
TAIL_MUSIC_S = 5.0          # the music is gone over so long, at the very end
TAIL_SWAY_S, TAIL_ROUND_S = 0.8, 4.5      # how far back the last clip drifts, and how long one drift there and back takes (paintlive.Layer._sways)
TAIL_NEARS = 0.07           # how much nearer the camera comes in the tail where it stood wide; where it stood near it opens by as much


def _last_word(v):
    """The second the last word ends on the voice's clock, or None."""
    W = [w for w in (_clock_of(v) or {}).get("words") or [] if isinstance(w, dict) and str(w.get("w") or "").strip() and isinstance(w.get("t1"), (int, float))]
    return max(float(w["t1"]) for w in W) if W else None


def lives_on(script, v):
    """The mark of a film that lives on after its last word (END_TAIL_S), made once, when its pictures are first planned: a film begun before this has no mark and ends as it was begun. Its story, its voice, its looks and its money are counted without the tail (v["seconds"] stays)."""
    painted = (script or {}).get("painted"); end = _last_word(v)
    if isinstance(painted, dict) and painted.get("plans") and end is not None and "tail_to" not in painted:
        said, card = _end_lines(script); card_s, secs = _end_secs(said, card)
        painted["tail_to"] = round(end + max(END_TAIL_S, card_s + sum(secs)), 3)      # long lines: the last picture is longer
    return tail_to(script)


def _reads(words):
    """The seconds a line of letters needs to be read: 0.25 a word, at least 1.5."""
    return max(1.5, .25 * len(str(words).split()))


def _end_lines(script):
    """(the small lines over the last picture [(words, mark)], whose idea the film was or "")."""
    from whatifs import comicidea as CI, comicwrite as CW
    paper = (script or {}).get("paper") or {}; plan = (script or {}).get("plan") if isinstance((script or {}).get("plan"), dict) else {}
    ask = CW.sub_lines(paper)[1]; title = " ".join(str(paper.get("next_film") or "").split())
    said = [x for x in ((ask, {"ask": 1}), (f"Watch next: {title}" if title else "", {"next": 1})) if x[0]] if S("SMALL_WRITING_ON", bool) else []
    return said, CI.idea_line(plan.get("asked_by"), "asked_by" in plan) if S("WHO_ASKED_ON", bool) else ""


def _end_secs(said, card):
    """(the card's seconds, the seconds of each small line) in the tail: the usual share, more where a line is long."""
    room = SUB_ASK_S if not card else END_TAIL_S - IDEA_CARD_S
    return (max(IDEA_CARD_S, _reads(card)) if card else 0.0), [max(room / len(said), _reads(w)) for w, _m in said]


def _heads(script, seg):
    """[[x0, y0, x1, y1]] of the faces on screen at the end of this part, in parts of the picture."""
    painted = (script or {}).get("painted") or {}; shots = painted.get("shots") or []; i = seg.get("shot"); plan = seg.get("plan") or {}; got = []
    if isinstance(i, int) and 0 <= i < len(shots) and isinstance(shots[i], dict):
        for l in shots[i].get("layers") or []:
            f = (painted.get("fields") or {}).get(str(l.get("place"))) if isinstance(l, dict) else None
            if not isinstance(f, dict): continue
            got += [q for q in f.get("faces") or [f.get("face"), f.get("face2")] if isinstance(q, (list, tuple)) and len(q) >= 2]
            got += [[*e["skin"], .1] for e in f.get("eyes") or [] if isinstance(e, dict) and e.get("skin")]
    L = (plan.get("layers") or [{}])[0]; clip = L.get("film") if isinstance(L, dict) else None
    marks = (painted.get("faces") or {}).get(str(clip.get("pic"))) if isinstance(clip, dict) else None
    if marks: got += [q[1:4] for q in marks if q[0] >= marks[-1][0] - 1.0]
    C = plan.get("cam") or {}; z = _zoom(plan)
    cx, cy = C["keys"][-1][1:3] if C.get("keys") else [a + (.5 - a) / z for a in C.get("at", [.5, .5])]
    out = []
    for q in got:
        x, y, r = (float(q[0]) - cx) * z + .5, (float(q[1]) - cy) * z + .5, (float(q[2]) if len(q) > 2 else .13) * z
        out.append([x - r * 9 / 16, y - r, x + r * 9 / 16, y + r])
    return out


def _off_faces(box, heads, tops):
    """The box where it is clear of every face, else the same box at the first clear row of tops."""
    x0, y0, x1, y1 = box
    for top in (y0, *tops):
        if not any(x0 < q[2] and q[0] < x1 and top < q[3] and q[1] < top + y1 - y0 for q in heads):
            return box if top == y0 else (x0, top, x1, round(top + y1 - y0, 4))
    from whatifs.core import log
    log("the writing over the last picture has no row clear of a face: it keeps its place", "WARN"); return box


def tail_to(script):
    """The second the film with its tail ends at, or 0.0: none."""
    t = ((script or {}).get("painted") or {}).get("tail_to") if isinstance(script, dict) and isinstance((script or {}).get("painted"), dict) else None
    return float(t) if isinstance(t, (int, float)) and not isinstance(t, bool) else 0.0


def whole(script, v):
    """The voice's record as long as the FILM is, for its sound: the same clock, the seconds with the tail."""
    to = tail_to(script); return dict(v, seconds=to) if to > float(v.get("seconds") or 0) else v


def music_goes(path, script, v):
    """The finished mix with everything gone over the last TAIL_MUSIC_S, after the last word: only the film with a tail. In place."""
    to, end = tail_to(script), _last_word(v)
    if not to or end is None: return False
    import numpy as np, soundfile as sf
    x, r = sf.read(path, dtype="float32", always_2d=True); a = max(int(end * r), int((to - TAIL_MUSIC_S) * r))
    if a >= len(x): return False
    u = np.linspace(0.0, 1.0, len(x) - a, dtype=np.float32); x[a:] *= (np.cos(np.pi * u) * .5 + .5)[:, None] ** .8; sf.write(path, x, r); return True


def _live_end(out, script):
    """The film's last part with the tail behind it (tail_to): longer by so many pictures. A clip is played out slowly and drifts on (paintlive), the camera goes on; a picture of pieces simply goes on in its own movement."""
    to = tail_to(script)
    if not out or not to: return out
    seg = out[-1]; fps = seg["fps"]; end = int(round(to * fps)); more = end - seg["to"]
    if more <= 0: return out
    plan = copy.deepcopy(seg["plan"]); was = (seg["to"] - seg["shot_from"]) / fps; secs = round((end - seg["shot_from"]) / fps, 4); L = (plan.get("layers") or [{}])[0]
    clip = L.get("film") if isinstance(L, dict) else None; C = plan.get("cam") or {}
    if isinstance(clip, dict) and clip.get("pic"): clip["sway"] = {"from": round(was, 4), "a": TAIL_SWAY_S, "per": TAIL_ROUND_S}
    if C.get("keys"):
        k = list(C["keys"][-1]); z = float(k[3]); k[0] = secs; k[3] = round(z * (1 + TAIL_NEARS) if z < 1 + TAIL_NEARS else max(1.0, z * (1 - TAIL_NEARS)), 4); hold = list(C["keys"][-1]); hold[0] = max(float(hold[0]), round(was, 4)); hold = hold[:5] + ([0] if len(hold) < 5 else []) + ["io"]
        plan["cam"] = {**C, "keys": [*C["keys"][:-1], *([C["keys"][-1]] if float(C["keys"][-1][0]) < was - 1e-3 else []), hold, k[:5]]}
    elif clip and not C.get("slide"):
        at = C.get("at", [.5, .5]); push = C.get("push", [1.03, 1.12]); seen = lambda q: 1 + .45 * (float(q) - 1); mid = lambda z: [round(float(a) + (.5 - float(a)) / z, 4) for a in at]
        z0, z1 = seen(push[0]), seen(push[-1]); z2 = z1 * (1 + TAIL_NEARS) if z1 < 1 + TAIL_NEARS else max(1.0, z1 * (1 - TAIL_NEARS)); face = _face(plan)
        to_ = [round(a + (b - a) * GOES_TO, 4) for a, b in zip(mid(z1), face)] if z2 > z1 else mid(z2)
        plan["cam"] = {"keys": [[0.0, *mid(z0), round(z0, 4), 0], [round(was, 4), *mid(z1), round(z1, 4), 0, "io"], [secs, *to_, round(z2, 4), 0]]}
    plan["secs"] = secs
    if isinstance(plan.get("span"), list) and len(plan["span"]) == 2: plan["span"] = [plan["span"][0], round(float(plan["span"][1]) + more / fps, 4)]
    out[-1] = dict(seg, to=end, frames=end - seg["from"], plan=plan); return out


SUB_JOKE_S, SUB_JOKE_FROM_S, SUB_JOKE_SHARE = 2.2, 20.0, (0.12, 0.40)      # Job 116: the hero's joke with Subscribe stands so long, never before this second, inside this share of the film
SUB_JOKE_BOX = (0.04, 0.62, 0.96, 0.77)      # twice the last ask's box, higher up: the last ask's own place stays free
IDEA_CARD_S, IDEA_BOX = 2.5, (0.12, 0.12, 0.88, 0.32)      # Job 116: whose idea it was stands so long, high in the middle, right before the last ask
JOKE_MARKS, JOKE_BLOCKS = ("joke", "pay", "paid_from", "more"), ("climax", "moment", "big", "calm", "story_end")      # the lines that carry a laugh or a payoff; the lines it never lies over (a written script's moment line is marked big: comicwrite.write)


def _ask_marks(words, box, t0, t1, k=1.0):
    """The film's own lettering: four dark edges and the light letters on them, over the box."""
    x0, y0, x1, y1 = box
    return [{"text": words, "quad": [[x0 + dx, y0 + dy], [x1 + dx, y0 + dy], [x1 + dx, y1 + dy], [x0 + dx, y1 + dy]], "ink": ink, "t0": t0, "t1": t1, "ask": 1}
            for dx, dy, ink in [(a * k, b * k, [20, 12, 16]) for a in (-.0022, .0022) for b in (-.004, .004)] + [(0, 0, [244, 244, 244])]]


def _joke_at(out, script, v):
    """Job 116: (from, to) in film seconds of the hero's joke with Subscribe: the last SUB_JOKE_S of the first line that carries a joke or a payoff (JOKE_MARKS) inside SUB_JOKE_SHARE of the film and never before
    SUB_JOKE_FROM_S, where no line it lies over is a climax, a big moment, a calm or silent one, and no breath, strike or other letters stand. None = no such moment: the joke is not written."""
    lines = (script or {}).get("lines") or []; fps = out[-1]["fps"]; total = out[-1]["to"] / fps; T = line_times(script, v) if lines else []
    if len(T) != len(lines) or not total: return None
    paper = (script or {}).get("paper") or {}; big = {paper.get("climax")} | {m.get("line") for m in paper.get("moments") or [] if isinstance(m, dict)}
    held = breaths(script, v); hits = strikes(script, v)
    def letters_at(a, b):
        for seg in out:
            if seg["to"] <= a * fps or seg["from"] >= b * fps: continue
            off = seg["shot_from"] / fps + (seg["plan"].get("span") or [0])[0]
            if any(off + float(q.get("t0", 0)) < b and off + float(q.get("t1", 1e9)) > a for q in seg["plan"].get("letters") or []): return True
        return False
    for i, l in enumerate(lines):
        if not any(l.get(k) for k in JOKE_MARKS): continue
        a = round(max(T[i][0], T[i][1] - SUB_JOKE_S), 3); b = round(a + SUB_JOKE_S, 3)
        if a < max(SUB_JOKE_FROM_S, SUB_JOKE_SHARE[0] * total) or b > SUB_JOKE_SHARE[1] * total + 1e-6: continue
        over = [j for j, (x, y) in enumerate(T) if x < b and y > a]
        if any(j in big or any(lines[j].get(k) for k in JOKE_BLOCKS) or not str(lines[j].get("say") or "").strip() for j in over): continue
        if any(x < b and y > a for x, y in held) or any(a <= t < b for t in hits) or letters_at(a, b): continue
        return a, b
    return None


def _write_over(out, words, box, a, b):
    """Words over the running pictures from second a to b of the film, in the film's own lettering, on every segment they stand in. In place."""
    fps = out[-1]["fps"]
    for i, seg in enumerate(out):
        if seg["to"] <= a * fps or seg["from"] >= b * fps: continue
        off = seg["shot_from"] / fps + (seg["plan"].get("span") or [0])[0]      # the drawer counts from where a plan's span begins
        out[i] = dict(seg, plan=dict(seg["plan"], letters=list(seg["plan"].get("letters") or []) + _ask_marks(words, box, round(a - off, 3), round(b - off, 3), 2.0)))


def _sub_ask(out, script, v=None):
    """The small writing over the last picture, in the film's own lettering (paintlive.letters), light letters on a dark edge: the story writer's one small ask (31 Dec 2026, C1-1), then, to the end, the film to watch next
    (paper "next_film", 1 Jan 2027: a film's end leads somewhere). Without such lines, or cell SMALL_WRITING_ON off: the plans as they are.
    Job 116: and the hero's joke with Subscribe (sub_joke), twice as large, for SUB_JOKE_S over the running picture at _joke_at (cell SUB_JOKE_ON); and a film made from a viewer's comment says whose idea it was
    (cell WHO_ASKED_ON), right before the last ask; in the tail it takes the first IDEA_CARD_S after the last word and the asks share the rest. No second is added to the film."""
    from whatifs import comicwrite as CW
    paper = (script or {}).get("paper") or {}; small = bool(out) and S("SMALL_WRITING_ON", bool); joke = CW.sub_lines(paper)[0]
    said, card = _end_lines(script) if out else ([], ""); card_s, shares = _end_secs(said, card)
    tail = bool(tail_to(script))
    try: heads = _heads(script, out[-1]) if out and tail else []
    except Exception: heads = []      # the writing keeps its place: never a stop
    at_joke = _joke_at(out, script, v) if small and joke and S("SUB_JOKE_ON", bool) else None
    if at_joke: _write_over(out, joke, SUB_JOKE_BOX, *at_joke)
    if card:
        b = out[-1]["to"] / out[-1]["fps"] - ((sum(shares) or END_TAIL_S - IDEA_CARD_S) if tail else SUB_OLD[0] * max(1, len(said))); _write_over(out, card, _off_faces(IDEA_BOX, heads, (.66,)), max(0.0, b - (card_s if tail else IDEA_CARD_S)), b)
    for n, (words, mark) in enumerate(said):
        box = _off_faces(SUB_BOX, heads, (.06, .70, .16)) if tail else SUB_OLD[1] if "ask" in mark else NEXT_BOX; secs = shares[n] if tail else SUB_OLD[0]      # in the tail they share its seconds, after the last word alone
        after = len(said) - 1 - n; fps = out[-1]["fps"]; stand = int(round(secs * fps)); upto = out[-1]["to"] - sum(int(round((shares[k] if tail else SUB_OLD[0]) * fps)) for k in range(n + 1, len(said))); cut = upto - stand; x0, y0, x1, y1 = box
        for i, seg in enumerate(out):
            if seg["to"] <= cut or seg["from"] >= upto: continue
            at = lambda frame: round(max(0, frame - seg["shot_from"]) / fps - (seg["plan"].get("span") or [0])[0], 3)      # the drawer counts from where a plan's span begins
            marks = [{"text": words, "quad": [[x0 + dx, y0 + dy], [x1 + dx, y0 + dy], [x1 + dx, y1 + dy], [x0 + dx, y1 + dy]], "ink": ink, "t0": at(cut), "t1": at(upto) if after else 1e9, **mark}
                     for dx, dy, ink in [(a, b, [20, 12, 16]) for a in (-.0022, .0022) for b in (-.004, .004)] + [(0, 0, [244, 244, 244])]]
            out[i] = dict(seg, plan=dict(seg["plan"], letters=list(seg["plan"].get("letters") or []) + marks))
    return out


def _pics_of(plan):
    out = set()
    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("pic"), str):
                out.add(x["pic"])
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)
    walk(plan)
    return sorted(out)


def _drawer_fp():
    h = hashlib.md5()
    for name in ("paintlive", "paintseat", "paintband", "paintmove", "poses", "paintshot", "paintfilm", "skyfx", "skyfx2", "skyfx3", "skyfx4", "skyfx5", "eyelaws", "truecolour", "wordplace", "facewhole"):      # every module that draws
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"), "rb") as f:
                h.update(name.encode() + b"\0" + f.read() + b"\0")
        except OSError:
            h.update(name.encode())
    return h.hexdigest()[:12]


def segment_name(seg, idx):
    """A segment's file name for ever: a fingerprint of its plan, its pictures and the drawer (the same name = the same pictures, on every machine)."""
    from whatifs import finish as FIN
    plan = seg.get("plan") or {}
    payload = {"plan": {k: plan.get(k) for k in ("layers", "cam", "sweep", "sparks", "shut", "rain", "shade", "w", "h", "secs", "bridge", "bridge_out", "letters", "sweep_under")},
               "fps": seg.get("fps"), "frames": seg.get("frames"), "at": seg.get("from", 0) - seg.get("shot_from", 0),
               "pics": _pics_of(plan), "drawer": _drawer_fp(), **({"finish": FIN.version()} if FIN.on() else {}), **({"breath": plan["breath"]} if plan.get("breath") else {}), **{k: plan[k] for k in ("light", "faces", "edge") if plan.get(k)}, **({"calls": seg["calls"]} if seg.get("calls") else {})}
    return f"pscene{idx:03d}_" + hashlib.md5(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:12] + ".mp4"


def files(script, v=None):
    """The file name of each segment, in order."""
    return [segment_name(s, i) for i, s in enumerate(segments(script, v))]


def shares(script, v, n):
    """[the segments of machine 0, ...]: longest first, each to the machine with the fewest pictures so far; the same on every machine."""
    segs = segments(script, v)
    load, whose = [0] * max(1, int(n)), [set() for _ in range(max(1, int(n)))]
    for i in sorted(range(len(segs)), key=lambda i: (-segs[i]["frames"], i)):
        m = load.index(min(load))
        load[m] += segs[i]["frames"]
        whose[m].add(i)
    return whose


def machines(script, v=None):
    """How many machines a painted film is spread over, by the painted seconds a picture (cell PAINT_FRAME_S, whatifs/cloud_paint.frame_s) over the stage's SHARE_S."""
    from whatifs import cloud_paint as CP, comicstage as CG
    total = sum(s["frames"] for s in segments(script, v))
    from whatifs import finish as FIN
    return max(1, math.ceil(total * (CP.frame_s() + (FIN.WORK_S if FIN.on() else 0)) / CG.SHARE_S))


# ------------------------------------------------------------------ the voice's level, for a speaking mouth
def mouth_factor(wave, rate, t, ref=None, words=()):
    """How open a speaking mouth is at second t: the voice's own level there (40 ms RMS against the film's speaking level), a little open in a pause between words, shut in silence away from words. words = [(from,to)] of the line."""
    try:
        t, rate = float(t), float(rate)
    except (TypeError, ValueError):
        return 1.0
    if wave is None or not len(wave) or rate <= 0:
        return 1.0 if any(a <= t < b for a, b in words or ()) else 0.2
    import numpy as np
    a = np.asarray(wave, dtype=np.float64).ravel()
    n = max(1, int(round(0.04 * rate)))
    i, j = max(0, int(t * rate) - n // 2), min(len(a), int(t * rate) + n // 2)
    lvl = float(np.sqrt(np.mean(a[i:j] ** 2))) if j > i else 0.0
    if ref is None:
        step = max(1, int(round(0.01 * rate)))
        m = len(a) // step
        r = np.sqrt(np.mean(a[:m * step].reshape(m, step) ** 2, axis=1)) if m else np.array([lvl])
        s = np.sort(r)[::-1]
        ref = float(np.sqrt(np.mean(s[:max(1, int(np.ceil(len(s) / 4)))] ** 2))) if len(s) else 0.0
    if not ref or ref <= 1e-12:
        return 1.0 if any(a0 <= t < b for a0, b in words or ()) else 0.2
    return round(0.12 + 0.88 * min(1.5, lvl / ref), 4)


def _voice_data(wd, v):
    path = os.path.join(wd, "voice.wav")
    wave, rate = None, 0
    try:
        import soundfile as sf
        wave, rate = sf.read(path, dtype="float32")
        if getattr(wave, "ndim", 1) > 1:
            wave = wave.mean(1)
    except Exception:
        wave, rate = None, 0
    ref = None
    if wave is not None and len(wave):
        import numpy as np
        step = max(1, int(round(0.01 * rate))) if rate else 1
        m = len(wave) // step
        if m:
            r = np.sqrt(np.mean(np.asarray(wave[:m * step], dtype=np.float64).reshape(m, step) ** 2, axis=1))
            s = np.sort(r)[::-1]
            ref = float(np.sqrt(np.mean(s[:max(1, int(np.ceil(len(s) / 4)))] ** 2)))
    words = []
    clock = (v or {}).get("clock") or {}
    for w in clock.get("words") or []:
        if isinstance(w, dict) and w.get("w"):
            words.append((float(w["t0"]), float(w["t1"])))
    return {"wave": wave, "rate": rate, "ref": ref, "words": words}


def _walk_layers(layer):
    if hasattr(layer, "F"):
        yield layer
    if hasattr(layer, "P"):
        for q in layer.P or ():
            sub = q.get("layer") if isinstance(q, dict) else None
            if sub is not None and hasattr(sub, "F"):
                yield sub


def mouth_at(voice, t, calls=()):
    """The mouths of a picture at film second t: by the call that sounds in it (calls.over, calls.mouth), else by the film's voice."""
    from whatifs import calls as CALL
    f = CALL.mouth(calls, t) if calls else None
    return mouth_factor((voice or {}).get("wave"), (voice or {}).get("rate") or 0, t, (voice or {}).get("ref"), (voice or {}).get("words") or ()) if f is None else f


def _apply_mouth(layers, voice, t, calls=()):
    if not layers:
        return
    factor = mouth_at(voice, t, calls)
    for layer in (x for y in layers for x in (y if isinstance(y, list) else [y])):
        for one in _walk_layers(layer):
            for g in getattr(one, "F", []) or []:
                f = g.get("f") if isinstance(g, dict) else None
                if isinstance(f, dict) and f.get("_mouth"):
                    base = f.get("_base_d") or f.get("d") or [0, 0]
                    f["d"] = [round(float(base[0]) * factor, 6), round(float(base[1]) * factor, 6)]
                    f["when"] = {}


def _draw_segment(seg, dest, wd, voice=None):
    """One segment drawn and finished (whatifs/finish.py) in one pass; where the finish cannot be done, drawn without it."""
    from whatifs import finish as FIN
    if seg["finish"] if "finish" in seg else FIN.on():
        cube = str(dest) + ".cube"
        try: _draw_raw(seg, dest, wd, voice, cube); return
        except _NoFinish as e: log(f"a scene goes in without its finish ({scrub(e)[:120]})", "WARN")
        finally:
            if os.path.exists(cube): os.remove(cube)
    from whatifs import truecolour as TC
    try: _draw_raw(seg, dest, wd, voice)
    except RuntimeError as e:
        if not TC.cannot(e): raise
        log(f"a scene goes in {TC.NO_COLOURS} ({scrub(e)[-160:]})", "WARN"); _draw_raw(seg, dest, wd, voice, plain=True)


class _NoFinish(RuntimeError):
    """The finish's filter failed, not the drawing."""


def _draw_raw(seg, dest, wd, voice=None, cube="", plain=False):
    """One segment as its own file, in the one shape all film pieces have (comicstage.code_words): its raw pictures piped to ffmpeg as they are drawn (no frame files), written beside, then put in its place."""
    from whatifs import comicstage as CG, paintlive as PL, paintshot as PS
    from whatifs import paintalive as PA
    plan = PA.there(_unkey(copy.deepcopy(seg["plan"])), wd)
    plan["fps"] = int(seg.get("fps") or plan.get("fps") or 30)
    PS.check(plan)
    layers = PL.stage({**plan, "w": int(plan.get("w") or 1920), "h": int(plan.get("h") or 1080)}, wd)      # the same stage a single picture is drawn on: staged at the plain size, every being in poses stood too high and too small wherever the camera came near (29 Dec 2026)
    from whatifs import facewhole as FW, wordplace as WP
    FW.settle(plan, layers)      # every face whole or out of the picture
    WP.settle(plan, lambda n: PL.draw(plan, layers, n))      # a loud word finds the empty place of these pictures
    part = str(dest) + ".part.mp4"
    base = int(seg.get("from", 0)) - int(seg.get("shot_from", 0))
    fps = int(seg.get("fps") or plan["fps"]); code = CG.code_words(fps)
    if cube:
        from whatifs import finish as FIN
        cube = FIN.scene(plan, lambda n: PL.draw(plan, layers, n), max(base + int(seg["frames"]), int(round(float(plan.get("secs") or 0) * fps))), wd, cube)
        if cube: code = FIN.words(code, cube, int(plan.get("w") or 1920), int(plan.get("h") or 1080))
    if plain: from whatifs import truecolour as TC; code = TC.plain(code)
    errf = tempfile.TemporaryFile()
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                             "-s", f"{int(plan.get('w') or 1920)}x{int(plan.get('h') or 1080)}", "-r", f"{fps:g}", "-i", "pipe:0",
                             *code, part], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errf)
    try:
        for n in range(int(seg["frames"])):
            t = (int(seg.get("from", 0)) + n) / fps
            _apply_mouth(layers, voice, t, seg.get("calls"))
            proc.stdin.write(PL.draw(plan, layers, base + n))
        proc.stdin.close(); proc.wait()
        if proc.returncode:
            errf.seek(0)
            raise (_NoFinish if cube else RuntimeError)(f"its file could not be written: {errf.read().decode('utf-8', 'replace').strip()[-400:]}")
        os.replace(part, dest)
    except (BrokenPipeError, OSError) as e:
        try: proc.wait(5)      # it ended by itself: what it said is the reason, not the broken pipe
        except subprocess.TimeoutExpired: proc.kill()
        errf.seek(0); own = errf.read().decode("utf-8", "replace").strip()[-400:]
        raise (_NoFinish if cube else RuntimeError)(f"its file could not be written: {scrub(e)[:200]}" + (f": {scrub(own)}" if own else ""))
    finally:
        if proc.poll() is None: proc.kill(); proc.wait()
        try: proc.stdin.close()
        except Exception: pass
        errf.close()
        if os.path.exists(part):
            os.remove(part)


def _safe_segment_plan(seg, script, v, wd=None, stand=True):
    painted = script.get("painted") or {}
    raw_fields = painted.get("fields") or {}
    if wd:
        raw_fields = {n: f for n, f in raw_fields.items() if isinstance(f, dict) and f.get("pic") and os.path.isfile(os.path.join(wd, str(f["pic"])))}
    files = _files(raw_fields, painted.get("sheets") or (), wd)
    ready = [s for s in painted.get("sheets") or () if isinstance(s, dict) and s.get("ready")]
    if wd:
        ready = [dict(s, fields=[f for f in s.get("fields") or () if isinstance(f, dict) and str(f.get("name") or "") in files]) for s in ready]
        ready = [s for s in ready if s.get("fields")]
    paper = paper_shots(script, v)
    row = _row_for_shot(script, paper, int(seg.get("shot") or 0))
    dur = float((seg.get("plan") or {}).get("secs") or 2.0)
    fps = int(seg.get("fps") or _fps(script))
    near = _stand_in(script, paper, int(seg.get("shot") or 0)) if stand and files else None
    if near is not None:
        made = _plan_for(row, dict(near, secs=dur), files, ready, dur, fps)
        if made is not None:
            return made[0] if isinstance(made, list) else made
    plan = _safe_plan(row, files, ready, dur, fps) if files else None
    if plan is None:
        from whatifs import paintshot as PS
        plan = PS.film([PS.piece("sky")], secs=dur, camera={"push": [1.02, 1.08]}, fps=int(seg.get("fps") or _fps(script)))
    return plan


def fetch_fields(script, wd, p=None):
    """The measured field pictures into this machine's wd (the kept store first, then this film's own per-sheet archives)."""
    from whatifs import skins as SK
    painted = (script or {}).get("painted") or {}
    fields = painted.get("fields") or {}
    for f in fields.values():
        if not isinstance(f, dict) or not f.get("pic"):
            continue
        dest = os.path.join(wd, str(f["pic"]))
        if os.path.isfile(dest):
            continue
        os.makedirs(os.path.dirname(dest) or wd, exist_ok=True)
        try:
            if SK._fetch(os.path.basename(dest), dest):
                continue
        except Exception:
            pass
        if p:
            for s in painted.get("sheets") or ():
                if not isinstance(s, dict):
                    continue
                try:
                    from whatifs import setfilm as SF
                    SF._back(p, wd, f"paint-{s.get('id')}")
                except Exception:
                    pass
                if os.path.isfile(dest):
                    break
    from whatifs import paintalive as PA
    PA.fetch(script, wd, p)      # RULES 81: and what moves in it
    return fields


def upright_count(p, script, wd):
    """The same report the Short is held to, run on the finished film's own plans: how many of its shots would lose somebody upright. A figure in the log, kept on the film
    (painted["upright_faulty"]); it never holds a film."""
    painted = (script or {}).get("painted") or {}
    if isinstance(painted.get("flow"), dict): return      # a flowing film's Short is painted anew, never seen through a window of the wide picture (flowplan.short)
    try:
        from whatifs import paintcut as PC
        shots, fields = painted.get("shots") or [], painted.get("fields") or {}
        ups = PC.upright(painted.get("plans"), shots, fields, 0, len(shots), folder=wd, dry=True)
        bad = sorted({P["at"] + 1 for P in ups if PC.report([P], [], fields, wd, only_lost=True)})
        painted["upright_faulty"] = len(bad)
        log(f"painted film {(p or {}).get('id') or ''}: {len(bad)} of {len(shots)} upright shots would lose somebody" + (f" (shots {', '.join(map(str, bad[:12]))})" if bad else ""), "WARN" if bad else "INFO")
    except Exception as e:
        log(f"the upright shots of this film were not counted ({type(e).__name__}: {scrub(e)[:120]})", "WARN")


def film(p, script, v, wd, share=None, store=True, kept=None):
    """The silent film from the painted plans, at comicstage.out_fps()'s rate: one file a segment, kept and not drawn twice (its fingerprint is its name), each kept at once on the store; share=(k, n) draws only machine k's segments and joins nothing."""
    out = os.path.join(wd, "silent.mp4")
    parts = out + ".scenes"
    os.makedirs(parts, exist_ok=True)
    LAST.update(drawn=[], kept=[], notes=[])
    from whatifs import paintalive as PA
    PA.again(p, script, wd)      # RULES 81: a mended shot moves like the others
    segs, names = segments(script, v), files(script, v)
    if not segs:
        raise RuntimeError("no painted segments to draw: the painted plan is empty")
    voice = _voice_data(wd, v)
    kept = kept or {}
    safe_shots = {}
    mine = list(range(len(segs))) if share is None else sorted(shares(script, v, share[1])[share[0]])
    for idx in mine:
        dest = os.path.join(parts, names[idx])
        if os.path.isfile(dest):
            note = kept.get(f"pscene{idx:03d}") or {}
            was = note.get("fallback") if note.get("file") == names[idx] else None
            if not (was and p and int(p.get("safe_draws") or 0) == 1):
                LAST["kept"].append(idx)
                if was:
                    safe_shots[segs[idx]["shot"]] = was
                continue
            os.replace(dest, dest + ".safe")      # the visit after: the safe shot is set aside and drawn again
        fallback = _draw_with_fallback(segs[idx], dest, wd, script, v, voice)
        if fallback:
            safe_shots[segs[idx]["shot"]] = fallback
            log(f"a painted shot could not be drawn ({fallback}): the safe shot is drawn", "WARN")
        LAST["drawn"].append(idx)
        if p and store:
            from whatifs import setfilm as SF
            note = {"file": names[idx], "shot": segs[idx]["shot"]}
            if fallback:
                note["fallback"] = fallback
            SF._store(p, f"pscene{idx:03d}", wd, [os.path.join("silent.mp4.scenes", names[idx])], note)
    if share is not None:
        return ""
    paths = [os.path.join(parts, n) for n in names]
    missing = [n for n in names if not os.path.isfile(os.path.join(parts, n))]
    if missing:
        raise RuntimeError(f"{len(missing)} painted segments are missing")
    lst = out + ".list.txt"
    with open(lst, "w", encoding="utf-8", newline="\n") as f:
        from whatifs import comicstage as CG
        f.write(CG.joined_list(paths))      # RULES 38 (b): the painted road joined the same way
    from whatifs import filefix as FIX      # K86: copied only where every segment has the very same headers
    FIX.join(paths, out, lst)
    upright_count(p, script, wd)
    bad = sorted(set(safe_shots) | set((script.get("painted") or {}).get("safe") or ())) if safe_shots else []
    if p and bad and _safe_unfinished(script, v, bad):
        _safe_stop(p, "safe_draws", bad)
    if p and safe_shots:
        from whatifs import comicfilm as CF
        shot, reason = next(iter(safe_shots.items()))
        CF._away(p, "painted_safe", f"The long film '{p.get('title') or p['id']}' used a safe shot in place of {len(safe_shots)} planned painted shot(s). Shot {shot + 1}: {reason}.", at_once=True)
    from whatifs import shotjump as SJ
    SJ.joined(p, script, v, wd, out, segs, paths)      # 1 Jan 2027: no shot jumps out of its row; once a film, and it stops none
    return out


_PART_VOICE = None      # the voice of a part's workers (a fork inherits it; part() sets it before its pool starts)


def _part_init():
    import cv2 as _cv2
    _cv2.setNumThreads(1)          # one process a processor, each with one cv2 thread: the processes are the parallelism


def _draw_with_fallback(seg, dest, wd, script, v, voice):
    try:
        _draw_segment(seg, dest, wd, voice)
    except Exception as e:
        try:
            _draw_segment(dict(seg, plan=_safe_segment_plan(seg, script, v, wd)), dest, wd, voice)
        except Exception:
            try:
                _draw_segment(dict(seg, plan=_safe_segment_plan(seg, script, v, wd, stand=False)), dest, wd, voice)
            except Exception:      # a fault still there: a bare sky, which needs no picture, in the shape of its neighbours
                from whatifs import paintshot as PS
                own = seg.get("plan") or {}
                _draw_segment(dict(seg, plan=PS.film([PS.piece("sky")], secs=float(own.get("secs") or 2.0), camera={"push": [1.02, 1.08]}, w=int(own.get("w") or 1920), h=int(own.get("h") or 1080), fps=int(seg.get("fps") or 30))), dest, wd, voice)
        return scrub(e)[:140] or type(e).__name__
    return ""


def _part_task(task):
    """One segment in a worker: (idx, ok, original fault if a safe shot was used)."""
    global _PART_VOICE
    idx, seg, dest, wd, script, v = task
    if _PART_VOICE is None: _PART_VOICE = _voice_data(wd, v)      # a spawned worker loads the voice once, on its first segment
    try:
        return idx, True, _draw_with_fallback(seg, dest, wd, script, v, _PART_VOICE)
    except Exception as e:
        return idx, False, scrub(e)[:140]


def part(p, script, v, wd, k, left=None):
    """Machine k's share (stage.yml's four take theirs in turn, as stagejob.part does for the stage): its missing segments, longest first, drawn one per processor and kept at once as each comes home.
    left = the segments that are not kept yet (stagejob._missing): on a fresh machine nothing lies here, and what is kept is neither drawn nor uploaded again."""
    global _PART_VOICE
    fetch_fields(script, wd, p)
    segs, names = segments(script, v), files(script, v)
    every = shares(script, v, machines(script, v))
    mine = set()
    if k < len(every):
        mine = set().union(*[every[j] for j in range(k, len(every), 4)]) if every else set()
    parts = os.path.join(wd, "silent.mp4.scenes")
    os.makedirs(parts, exist_ok=True)
    voice = _voice_data(wd, v); _PART_VOICE = voice
    if left is not None: mine &= set(left)
    missing = [i for i in sorted(mine, key=lambda i: (-segs[i]["frames"], i)) if not os.path.isfile(os.path.join(parts, names[i]))]
    made, failed = 0, []

    def done(idx, ok, err):
        nonlocal made
        if not ok:
            failed.append(idx)
            log(f"painted segment {idx} was not drawn ({err})", "WARN", p["id"] if isinstance(p, dict) else None)
            return
        if p:
            from whatifs import setfilm as SF
            note = {"file": names[idx], "shot": segs[idx]["shot"]}
            if err:
                note["fallback"] = err
            SF._store(p, f"pscene{idx:03d}", wd, [os.path.join("silent.mp4.scenes", names[idx])], note)
        made += 1

    from whatifs import finish as FIN
    done_by = FIN.on()      # asked once, where the names are made: a worker process of its own must not read the cell another way than the name of its file says
    tasks = [(i, dict(segs[i], finish=done_by), os.path.join(parts, names[i]), wd, script, v) for i in missing]
    procs = min(int(os.cpu_count() or 1), len(tasks))
    if procs > 1:      # spawned, never forked: a fork after the parent's own drawing threads have run can strand its children
        with _mp.get_context("spawn").Pool(processes=procs, initializer=_part_init) as pool:
            for idx, ok, err in pool.imap_unordered(_part_task, tasks, chunksize=1):
                done(idx, ok, err)
    else:
        for task in tasks:
            idx, ok, err = _part_task(task); done(idx, ok, err)
    failed.sort()
    return {"ok": not failed, "made": made, "failed": failed}


# ------------------------------------------------------------------ hits, the strongest shot, covers
def _hits_of_shot(shot, plan):
    """A shot's hits where it gives them: the shot's, else its (first view's) plan's - the views of a cut shot share the shot's hits, so they are read once."""
    for src in (shot if isinstance(shot, dict) else {}, plan if isinstance(plan, dict) else {},
                plan[0] if isinstance(plan, list) and plan and isinstance(plan[0], dict) else {}):
        if isinstance(src.get("hits"), (list, tuple)):
            return src["hits"]
    return None


HUGE = re.compile(r"\b(giants?|titans?|colossus|gods?|goddess|ships?|liners?|whales?|dragons?|towers?|mountains?|trains?|castles?|bridges?|enormous|gigantic|colossal|moon|planets?)\b", re.I)
def huge(script, v=None):
    """[(from, to)] of the shots that show something huge, by the names of their pictures and what their lines say is seen: there a small thing's creak is a joke nobody meant."""
    shots = ((script or {}).get("painted") or {}).get("shots") or []; times = shot_times(script, v); L = (script or {}).get("lines") or []; out = []
    for s, (a, b) in zip(shots, times):
        if not isinstance(s, dict): continue
        names = [str(l.get(k) or "") for q in [s] + list(s.get("cuts") or []) for l in q.get("layers") or [] if isinstance(l, dict) for k in ("place", "alive", "thing", "face")]
        seen = [str(L[n - 1].get("seen") or "") for n in s.get("lines") or [] if isinstance(n, int) and 0 < n <= len(L) and isinstance(L[n - 1], dict)]
        if HUGE.search(" ".join(names).replace("_", " ") + " " + " ".join(seen)): out.append((a, b))
    return out


def strikes(script, v=None):
    """The film's seconds at which a picture itself strikes: every "hit" laid over a shot, in its own view; and the first sound of a view whose camera is struck (punch)."""
    painted = (script or {}).get("painted") or {}; shots = painted.get("shots") or []; times = shot_times(script, v); out = []
    for i, s in enumerate(shots):
        if not isinstance(s, dict) or i >= len(times): continue
        a, b = times[i]; at = a
        for q in s.get("cuts") or [s]:
            for l in q.get("layers") or []:
                if isinstance(l, dict) and l.get("piece") == "hit":
                    try: t = at + float(l.get("t0") or 0)
                    except (TypeError, ValueError): continue
                    if a <= t < b: out.append(round(t, 3))
            try: z = at + float(q.get("secs") or b - a)
            except (TypeError, ValueError): z = b
            if q.get("camera") == "punch" and not any(at <= t < z for t in out):
                own = [h["t"] for h in s.get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and at <= h["t"] < z]
                if own: out.append(round(min(own), 3))
            try: at += float(q.get("secs") or 0)
            except (TypeError, ValueError): pass
    return sorted(set(out))


EDGE_S = 0.6      # a blow so near its shot belongs to it: it is laid on the shot's edge, not dropped
def _at_edge(t, a, b): return a if a - EDGE_S <= t < a else max(a, b - 0.04) if b < t <= b + EDGE_S else t

def _on_strike(mine, plan, a, b, lines):
    """A shot's sounds with the first one, its deed's blow, on the second the deed strikes in the moving picture (paintalive.struck). Not under a climax or a big moment: there the silence before the blow is measured from its word."""
    from whatifs import paintalive as PA
    if not mine or any(l.get("climax") or l.get("moment") for l in lines): return mine
    s = PA.struck(plan); mine = sorted(mine)
    if s is None or any(abs(a + s - t) <= PA.STRIKE_SAME_S for t, _w in mine) or abs(a + s - mine[0][0]) > PA.STRIKE_MOVE_S: return mine      # a sound that stands on the strike already is its sound (paintalive._retime): no second one goes there
    return sorted([(round(min(b, a + s), 3), mine[0][1])] + mine[1:])


def hits(script, v=None):
    """The shots' hits in the film's seconds, [[seconds, sound]] sorted: a clock hit stands in the film's seconds under "t" with "what" and is never moved again; an older hit (a second, or "at" with "sound") stands in its shot. A hit outside its shot is dropped with a log line. Where a shot gives no hits, its first covered line's row sound lands on its hit frame (where the stage's deeds went)."""
    painted = (script or {}).get("painted") or {}
    shots, plans = painted.get("shots") or [], painted.get("plans") or []
    times = shot_times(script, v)
    lines = script.get("lines") or []
    out = []
    for i in range(len(plans)):
        a, b = times[i] if i < len(times) else (0.0, _plan_secs(plans[i]) or 2.0)
        dur = b - a
        idxs = _shot_line_idxs(shots[i] if i < len(shots) else {}, i, len(lines))
        row = _row_for_line(script, idxs[0]) if idxs else {}
        raw = _hits_of_shot(shots[i] if i < len(shots) else {}, plans[i])
        mine = []; still_ = any(lines[k].get("climax") or lines[k].get("moment") for k in idxs if 0 <= k < len(lines) and isinstance(lines[k], dict))      # under a climax or a big moment the sound stays on its word, whatever the clip did (_on_strike)
        if isinstance(raw, (list, tuple)):
            for h in raw:
                if isinstance(h, dict) and "what" in h:
                    name = str(h.get("what") or "").strip()
                    try:
                        t = float(h["told"] if still_ and "told" in h else h.get("t"))      # told: where it stood before paintalive._retime moved it
                    except (TypeError, ValueError):
                        continue
                    if not name:
                        continue
                    t = _at_edge(t, a, b)
                    if not (a - 1e-9 <= t <= b + 1e-9):
                        log(f"a painted hit '{name}' at {t:g} s is outside its shot ({a:g} to {b:g} s): it is dropped", "WARN")
                        continue
                    mine.append((round(t, 3), name))
                    continue
                if isinstance(h, dict):
                    name = str(h.get("sound") or h.get("name") or h.get("hit_sound") or h.get("effect") or row.get("sound") or row.get("hit_sound") or "thud_soft").strip()
                    raw_t = h.get("at", h.get("t", h.get("second", h.get("sec", 0))))
                    try:
                        rt = float(raw_t)
                    except (TypeError, ValueError):
                        continue
                    t = rt if h.get("abs") is not None else a + rt
                else:
                    try:
                        t, name = a + float(h), str(row.get("sound") or "thud_soft").strip()
                    except (TypeError, ValueError):
                        continue
                if not name:
                    continue
                t = _at_edge(t, a, b)
                if not (a - 1e-9 <= t <= b + 1e-9):
                    log(f"a painted hit '{name}' at {t:g} s is outside its shot ({a:g} to {b:g} s): it is dropped", "WARN")
                    continue
                mine.append((round(t, 3), name))
        if not mine and str(row.get("sound") or "").strip():
            at = None
            try:
                from whatifs import comicshots as CS
                at = CS.hit_at(row, dur)
            except Exception:
                at = None
            mine = [(round(a + (at if at is not None else dur * 0.45), 3), str(row["sound"]).strip())]
        out += _on_strike(mine, plans[i], a, b, [lines[k] for k in idxs if 0 <= k < len(lines) and isinstance(lines[k], dict)])
    return sorted(out)


def _shot_scores(script, v=None):
    painted = (script or {}).get("painted") or {}
    times = shot_times(script, v)
    hs = hits(script, v)
    lines, shots = script.get("lines") or [], painted.get("shots") or []
    out = []
    for i in range(len(painted.get("plans") or ())):
        a, b = times[i] if i < len(times) else (0.0, 0.0)
        idxs = _shot_line_idxs(shots[i] if i < len(shots) else {}, i, len(lines))
        score = 0.0
        for li in idxs:
            line = lines[li] if li < len(lines) and isinstance(lines[li], dict) else {}
            row = _row_for_line(script, li)
            if line.get("climax"):
                score += 100
            if isinstance(row, dict) and row.get("climax"):
                score += 100
            cam = row.get("camera") if isinstance(row, dict) and isinstance(row.get("camera"), dict) else {}
            if cam.get("size") in ("face", "waist", "eyes", "close"):
                score += 2
        mine = [(t, n) for t, n in hs if a - 1e-9 <= t < b]
        score += 10 * len(mine)
        if any(re.search(r"slap|bang|slam|crash|thud|hit|fall", n) for _t, n in mine):
            score += 5
        out.append(score - i * 0.001)
    return out


def strongest(script, v=None):
    """The strongest shot of the film: a hit of the climax first (its line's climax, then its hits)."""
    scores = _shot_scores(script, v)
    return max(range(len(scores)), key=lambda i: scores[i]) if scores else 0


def _main_face_ref(script, wd):
    """The main being's own face sheet as a reference picture: its first kept face field lying in wd, or None where no faces sheet of his stands."""
    painted = (script or {}).get("painted") if isinstance(script, dict) else None
    if not isinstance(painted, dict):
        return None
    main = _main_being(paper_shots(script, None)).lower()
    if not main:
        return None
    fields = painted.get("fields") or {}
    for s in painted.get("sheets") or () if isinstance(painted.get("flow"), dict) else ():      # a flowing film: his own picture among its people
        for f in s.get("fields") or () if isinstance(s, dict) and s.get("flow") == "cast" and s.get("ready") else ():
            path = os.path.join(wd, str((fields.get(str(f.get("name"))) or {}).get("pic") or "")) if str(f.get("of") or "").strip().lower() == main else ""
            if path and os.path.isfile(path): return path
    for s in painted.get("sheets") or ():
        if not isinstance(s, dict) or not s.get("ready") or str(s.get("kind") or "") != "faces" or str(s.get("of") or "").strip().lower() != main:
            continue
        for f in s.get("fields") or ():
            info = fields.get(str((f or {}).get("name") or "")) if isinstance(f, dict) else None
            pic = (info or {}).get("pic") if isinstance(info, dict) else None
            if pic:
                path = os.path.join(wd, str(pic))
                if os.path.isfile(path):
                    return path
    return None


def still_cover(p, script, wd, k):
    """A painted film's k-th still cover (k from 0), no letters (47): the middle frame of its k-th strongest shot (shot_times, _shot_scores), as cover{k + 1}.jpg. JOB 119 (4): one function, so that the shelf can be shown the next strong still when it taps neither of the first two."""
    from PIL import Image, ImageEnhance
    try:
        with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f:
            v = json.load(f)
    except Exception:
        v = {"clock": {}, "seconds": 0}
    times = shot_times(script, v)
    ranked = sorted(range(len(times)), key=lambda i: -_shot_scores(script, v)[i]) if times else [0]
    i = ranked[min(k, len(ranked) - 1)] if ranked else 0
    a, b = times[i] if i < len(times) else (0.0, 2.0)
    shot = os.path.join(wd, f"cover{k + 1}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{(a + b) / 2:.3f}", "-i", os.path.join(wd, "film.mp4"),
                    "-frames:v", "1", shot], check=True, timeout=300)
    with Image.open(shot) as src:
        im = ImageEnhance.Color(src.convert("RGB")).enhance(1.15)
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.LANCZOS)
    os.remove(shot)
    f = os.path.join(wd, f"cover{k + 1}.jpg")
    im.save(f, quality=92)
    return f

def covers(p, script, wd):
    """The covers of a painted film: BOUGHT loud through the road that stands (LOUD_COVER_ON, the story writer's COVER_IDEAS, inside the film's purse, with the main being's own face sheet as the reference picture). A still of a strongest shot at full size, never a stage drawing, is only the way back when the purse or the seller refuses - and the log says so."""
    from whatifs import comicfilm as CF, loudcover as LC, models as M
    loud_one, why = None, ""
    if on() and LC.on():
        def loud():
            ref = _main_face_ref(script, wd)
            cands = LC.make(p, script, wd, ref)
            return LC.pick(cands, wd, p.get("id")) if cands else []
        for first in (True, False):
            try:
                chosen, why = loud(), ""
            except LC.Again:
                raise
            except M.BatchLater:
                raise
            except Exception as e:
                why, chosen = f"the loud cover road failed ({scrub(e)[:120]})", []
            if len(chosen) >= 2 or p.get("covers_again") or not first: break
            p["covers_again"] = True; log(f"comic film {p.get('id')}: its loud covers are tried once more", "INFO", p.get("id"))      # K37: before the worse cover, the better way once more (what is bought is kept)
        if len(chosen) >= 2:
            return chosen[:2]
        if chosen:
            loud_one = os.path.join(wd, "loud_one.jpg")
            shutil.copyfile(chosen[0], loud_one)
        if not why:
            why = "the loud cover road gave fewer than two covers: the purse or the seller refused"
    elif on():
        why = "the loud cover road is off (LOUD_COVER_ON)"
    if on():
        p["cover_stills"] = True
        log(f"comic film {p.get('id')}: a painted film's covers fall back to stills, the way back: {why}", "WARN", p.get("id"))
    out = [still_cover(p, script, wd, k) for k in range(int(getattr(CF, "COVERS", 2)))]
    if loud_one and out:
        shutil.copyfile(loud_one, out[0])
    return out
