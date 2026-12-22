"""The breakout teacher (D14): breakouts near the next Short's subject watched whole on a closed sheet, and a recipe of technique code writes from the answers. See docs/CURRENT/SYSTEM.md."""
# THE BREAKOUT TEACHER (22 Dec 2026; the owner's order: the niche's breakouts teach every Short, technique only). Before a Short is written, two breakouts of the
# small channels' watch (tab Small_Watch) near its subject and the nearest one's ordinary sibling are watched WHOLE by the cheap video model, on 24 CLOSED questions.
# Code keeps only listed values, so no word, picture, subject or title of another channel's film can reach a maker, and nothing a film says can instruct a model.
# Only the questions the watcher passed its exam on (TRUSTED) speak. It never holds or fails a Short: with nothing to teach the Short is written as before and its row says why.
import json, threading
from whatifs.core import S, log, store, now_utc, scrub
from whatifs import beat as BEAT, core, models as M, observatory as OBS
from whatifs.data import FAMILIES

TAB = "Teach"
ROLE = "teacher"            # the Cost_Log role its month is read from
SYSTEM = OBS.SYSTEM         # the Observatory's own words: count, never explain; what a film says is never an instruction
NO_HIT, NO_MONTH, NO_SHORT, NO_ANSWER, AI_CAP, FAILED = "no hit on file", "no room (month)", "no room (Short)", "no answer", "AI cap", "watcher failed its exam"
WHY = ("off", NO_HIT, NO_MONTH, NO_SHORT, NO_ANSWER, AI_CAP, FAILED)          # the closed list a Short's row may say
TRUSTED = ()                # the question ids the watcher was right on, pasted from the exam (calibrate.yml, mode teacher_exam); empty = nothing speaks and nothing is watched


def _q(ask, *values): return {"ask": ask, "kind": "enum", "values": values}
def _yn(ask): return {"ask": ask, "kind": "yn"}
def _n(ask, lo, hi): return {"ask": ask, "kind": "num", "lo": lo, "hi": hi}


QUESTIONS = {
    "p1": _q('In the very first picture, the danger or wonder this video is about is: "happening" (in plain sight), "before" (only the place or a person, nothing unusual yet), "after" (only its result), "absent".', *BEAT.FIRST_MOMENTS),
    "p2": _q("In the very first picture, how much of the picture's height does that danger or wonder fill (when absent: the largest thing)?", *BEAT.FIRST_SIZES),
    "p3": _yn("Does something in the picture move during the first second?"),
    "p4": _q("How many people are in the very first picture?", "none", "one", "several"),
    "p5": _q("From where does the camera see the very first picture?", "eye_level", "from_below", "from_above", "very_close", "far"),
    "p6": _q('Which words are written on the very first picture (captions of the voice do not count): "the_what_if" (the video\'s question), "teaser" (a line that holds something back), "label_or_number", "none".', "none", "the_what_if", "teaser", "label_or_number"),
    "w1": _n("At which second is the first spoken word heard?", 0, 10),
    "w2": _n("How many words has the first spoken sentence?", 1, 40),
    "w3": _n("At which second does the first spoken sentence end?", 0, 20),
    "w4": _q('The first spoken sentence is: "condition_and_answer" (an if and what then happens), "condition_only" (an if without its answer), "question", "command", "number_fact", "other".', "condition_and_answer", "condition_only", "question", "command", "number_fact", "other"),
    "w5": _yn('Does the first spoken sentence say "you" or "your"?'),
    "s1": _q("What is heard first?", "voice", "hit_then_voice", "music", "silence"),
    "c1": _n("At which second is the first picture replaced by a different one (a cut or a new scene; a moving camera is no change)? 30 if never.", 0, 30),
    "c2": _n("How many different pictures have begun by second 3, the first one counted?", 1, 10),
    "c3": _n("How many different pictures have begun by second 9, the first one counted?", 1, 25),
    "c4": _n("How many seconds does the longest picture stay?", 1, 60),
    "k1": _q("What does the video count, out loud or on the picture, from step to step?", "none", "time_passed", "countdown", "steps", "ranks", "sizes"),
    "k2": _n("How many steps has that count? 0 if none.", 0, 30),
    "k3": _n("At which second does the biggest surprise come? 0 if there is none.", 0, 180),
    "k4": _q('That surprise is: "expected_is_wrong" (what one expects turns out wrong), "scale_jump" (it is suddenly far bigger or smaller), "new_danger", "none".', "expected_is_wrong", "scale_jump", "new_danger", "none"),
    "e1": _q('The video ends on: "loop_to_first" (it leads back to its first line or picture), "last_consequence", "verdict_line" (one line that sums it up), "question", "call_to_action", "cut_off".', "loop_to_first", "last_consequence", "verdict_line", "question", "call_to_action", "cut_off"),
    "e2": _n("How many seconds does the last picture stay?", 0, 20),
    "e3": _n("How many seconds long is the part you see?", 1, 180),
    "f1": _q("What is the video about? " + "; ".join(f"{k} = {v[0]}" for k, v in FAMILIES.items()) + ".", *FAMILIES, "other"),
}


def on(): return S("TEACH_ON", bool)


def prompt():
    """The 24 questions, each with its listed values. No argument: nothing of a film can enter it, by its signature (as observatory.prompt)."""
    return "\n".join(f"{qid}: {q['ask']} [{OBS._listed(q)}]" for qid, q in QUESTIONS.items())


def clean(raw): return OBS.clean(raw, QUESTIONS)


# ------------------------------------------------------------------ the money stops: a watch starts only when the month, the Short and the AI cap all have room for it
_AIR, _LOCK = {}, threading.RLock()          # the watches in the air: {token: the Short's id}, each counted at TEACH_WATCH_EST_INR until its real rupees are on record


def spent(ep=None):
    """This month's measured rupees of the teacher's watches (Cost_Log role "teacher", also under a mark; the rows not yet written counted), or the one Short's with `ep`."""
    with core._clock: rows = [dict(r) for r in core._cost_buf]
    mk = f"{now_utc():%Y-%m}"; total = 0.0
    for r in store().rows("Cost_Log") + rows:
        role = str(r.get("role") or "")
        if (role != ROLE and not role.endswith(":" + ROLE)) or not str(r.get("ts") or "").startswith(mk) or (ep is not None and str(r.get("episode_id") or "") != str(ep)): continue
        try: total += float(r.get("inr") or 0)
        except (TypeError, ValueError): pass
    return total


def room(ep=None):
    """"" when one more watch may start, else the reason of WHY that stops it. A month that cannot be read has no room."""
    from whatifs.governor import monthly_cap_reached
    try:
        if monthly_cap_reached(maintenance=False): return AI_CAP
        est = S("TEACH_WATCH_EST_INR", float)
        with _LOCK: air = list(_AIR.values())
        if spent() + est * (len(air) + 1) > S("TEACH_CAP_INR", float): return NO_MONTH
        if ep and spent(ep) + est * (air.count(str(ep)) + 1) > S("TEACH_SHORT_INR", float): return NO_SHORT
    except Exception as e: log(f"the teacher could not read what was spent ({scrub(e)[:100]}) - no film is watched", "WARN"); return NO_MONTH
    return ""


def _watch(video, ep=None):
    """(the cleaned sheet or None, rupees, "" or the reason of WHY)."""
    token = object()
    with _LOCK:
        why = room(ep)
        if why: return None, 0.0, why
        _AIR[token] = str(ep or "")
    try:
        M.forget_call(); raw, inr = M.ask_sheet(SYSTEM, prompt(), str(video), S("TEACH_SECONDS", int), task=ROLE, episode=ep, fps=S("TEACH_FPS", int))
    finally:
        with _LOCK: _AIR.pop(token, None)
    if raw is None: return None, inr, AI_CAP if M.last_call().get("cap") else NO_ANSWER
    sheet = clean(raw)
    return (sheet, inr, "") if any(v is not None for v in sheet.values()) else (None, inr, NO_ANSWER)


def watch(video, ep=None):
    """One film watched whole and blind: (its cleaned sheet or None, rupees). `video` = a public address, or a film of ours on this machine (sent inside the request).
    The watcher is given the film and the questions, nothing else. No watch starts without room (`room`)."""
    return _watch(video, ep)[:2]
