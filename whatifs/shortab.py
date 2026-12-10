"""JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md."""
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3 (Fable desk e60af892, 10 Dec 2026; NOTES/STEP1_WHAT_WINS/DECISION.md): the Short formats whose camera is "scenes" - FORMAT A "If this
# happened to you" with a clock (anchor: WINNERS.md row 1). Built on the Short's own road (shorts2, shortseat, contract), nothing of S1/S2/S3 changed:
# one made picture a SCENE on the real voice (the first and as many more as SHORT_CLIP_S_MAX buys are paid clips, the rest moving stills), every
# scene showing the thing the title asks about under a label that climbs (the time passed), big words (the top line, the label, word-pair
# captions), a music bed made by code with an accent on every scene change - and four checks that read the MADE file (the type's height, the
# first three seconds moving, the scene count, the bed under the voice) beside one on the script (every scene follows from the title's question).
import re
from whatifs import formats as FMT

_STOP = set("the a an and or of to in on at by for with from into onto over under your you yours this that these those what if it its is are was were be "
            "been happened happens happen appeared appears appear just than then there their they them his her our out up down very one".split())

def on(fmt):
    """Is `fmt` a Short format whose camera is 'scenes' (A, B)?"""
    return str((FMT.SHORTS.get(str(fmt or "")) or {}).get("camera") or "") == "scenes"


def not_part(fmt):
    """The evidence of a scenes check on a Short of another format: it is no check of that Short (shorts2._not_checked skips it)."""
    return f"not part of format {fmt} ({FMT.short_name(fmt) or 'not a Short format'}): judged only on a Short whose camera is scenes"


def _content(text):
    """The content words of `text`, lower case, a plural s taken off (so 'black holes' meets 'black hole')."""
    out = set()
    for w in re.findall(r"[a-z]+", str(text or "").lower()):
        if len(w) < 3 or w in _STOP: continue
        out.add(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
    return out


_UNITS = (("millisecond", 0.001), ("ms", 0.001), ("second", 1.0), ("sec", 1.0), ("s", 1.0), ("minute", 60.0), ("min", 60.0), ("hour", 3600.0), ("hr", 3600.0),
          ("h", 3600.0), ("day", 86400.0), ("week", 604800.0), ("month", 2629800.0), ("year", 31557600.0), ("yr", 31557600.0), ("decade", 315576000.0),
          ("centur", 3155760000.0))
_MULT = {"thousand": 1e3, "million": 1e6, "billion": 1e9}


def clock_s(label):
    """The time a scene label of format A names, in seconds ('0.3 ms', '3 minutes', '6 days', '2 million years'); None = no time in it."""
    m = re.match(r"^\s*(\d+(?:[.,]\d+)?)\s*(thousand|million|billion)?\s*([a-z]+)", str(label or "").lower())
    if not m: return None
    num = float(m.group(1).replace(",", ".")) * _MULT.get(m.group(2) or "", 1.0); unit = m.group(3)
    for name, sec in _UNITS:
        if unit == name or (len(name) > 2 and unit.startswith(name)): return num * sec
    return None


def beats_of(sc):
    return [b for b in ((sc or {}).get("beats") or []) if isinstance(b, dict)]


def story_report(sc, fmt):
    """THE STORY FOLLOWS FROM THE TITLE'S QUESTION (owner's verdict of 10 Dec, point 3): {scenes, subject, labels, verdict, problems} of a script in a
    scenes format - the scene count inside the format's range; the thing the title asks about named (the subject) and in the title; every scene's
    picture showing it; every scene after the first under a label of the time passed, climbing; the verdict two words; the last line unfinished."""
    f = FMT.SHORTS[fmt]; beats = beats_of(sc); p = []; lo, hi = f["scenes"]
    if not lo <= len(beats) <= hi: p.append(f"{len(beats)} scenes (format {fmt}: {lo} to {hi})")
    subj = " ".join(str((sc or {}).get("subject") or "").split()); keys = _content(subj)
    if not keys: p.append("no subject: the thing the title asks about is not named")
    else:
        if not keys & _content((sc or {}).get("title")): p.append(f"the title does not ask about the subject '{subj}'")
        off = [str(i + 1) for i, b in enumerate(beats) if not keys & _content(b.get("picture"))]
        if off: p.append(f"scene(s) {', '.join(off[:6])} do not show the subject '{subj}': every scene follows from the title's question")
    labels = [str(b.get("label") or "").strip() for b in beats[1:]]
    if f.get("label") == "clock":
        secs = [clock_s(x) for x in labels]
        bad = [str(i + 2) for i, x in enumerate(secs) if x is None]
        if bad: p.append(f"scene(s) {', '.join(bad[:6])} carry no time passed as their label (a number and a unit: 0.3 seconds, 3 minutes, 6 days)")
        elif any(b <= a for a, b in zip(secs, secs[1:])): p.append("the time passed does not climb from scene to scene: " + " -> ".join(labels[:10]))
    verdict = " ".join(str((sc or {}).get("verdict") or "").split())
    if f.get("ending") == "unfinished":
        if len(verdict.split()) != 2: p.append(f"the verdict is {len(verdict.split())} words ('{verdict[:40]}'); it is the answer to the title's question in exactly two words")
        last = str(beats[-1].get("line") or "").strip() if beats else ""
        if not last.endswith("..."): p.append("the last line is finished; it is left unfinished ('...') so that the end runs into the start")
    return {"scenes": len(beats), "subject": subj, "labels": labels, "verdict": verdict, "problems": p[:6]}


def story_issues(sc, fmt):
    """For the writers' one fix: the story's problems as one instruction ([] = none, or not a scenes format)."""
    if not on(fmt): return []
    r = story_report(sc, fmt)
    if not r["problems"]: return []
    return ["THE STORY: " + "; ".join(r["problems"]) + ". Name the subject the title asks about, show it in every scene's picture, give every scene after the first "
            "its label (the time passed, climbing), the verdict in two words, and leave the last line unfinished"]
