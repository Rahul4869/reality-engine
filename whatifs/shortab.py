"""JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md."""
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3 (Fable desk e60af892, 10 Dec 2026; NOTES/STEP1_WHAT_WINS/DECISION.md): the Short formats whose camera is "scenes" - FORMAT A "If this
# happened to you" with a clock (anchor: WINNERS.md row 1). Built on the Short's own road (shorts2, shortseat, contract), nothing of S1/S2/S3 changed:
# one made picture a SCENE on the real voice (the first and as many more as SHORT_CLIP_S_MAX buys are paid clips, the rest moving stills), every
# scene showing the thing the title asks about under a label that climbs (the time passed), big words (the top line, the label, word-pair
# captions), a music bed made by code with an accent on every scene change - and four checks that read the MADE file (the type's height, the
# first three seconds moving, the scene count, the bed under the voice) beside one on the script (every scene follows from the title's question).
import re
from whatifs import formats as FMT
from whatifs.core import S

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


def scene_picture(sc, b):
    """What a scene's made picture shows: the subject first (every scene follows from the title's question), then the scene's own picture."""
    subj = " ".join(str((sc or {}).get("subject") or "").split()); pic = " ".join(str(b.get("picture") or b.get("line") or "").split())
    return pic if not subj or _content(subj) & _content(pic) else f"{subj}: {pic}"


def plan(sc, tl, fmt):
    """THE PICTURES OF A SCENES SHORT, by code from the script and the REAL voice timeline (no model, nothing paid): one picture a scene, a scene
    from the middle of the pause before its first sentence to the middle of the pause after its last (the first from 0.0); the first scene a paid
    clip of the hero model, then more paid clips spread over the scenes while their seconds fit SHORT_CLIP_S_MAX (the same clip seconds as a
    Short of S1), every other scene a made picture moved by the camera library; the loop is the first clip played backwards for at most SHORT_LOOP_S."""
    from whatifs import clips as CL
    from whatifs.org import shortseat as SEAT
    from whatifs.voice import parse_script
    f = FMT.SHORTS[fmt]; units = tl.get("units") or []; beats = beats_of(sc)
    total = round(float(tl.get("duration") or (float(units[-1]["end"]) + 0.6 if units else 0)), 2)
    spans, k = [], 0
    for b in beats:
        line = str(b.get("line") or "").strip(); n = len(parse_script(f"[{FMT.SHORT_VOICE}] {line}")) if line else 0
        spans.append((k, k + n - 1)); k += n
    edges = [0.0]
    for i in range(1, len(beats)):
        a, b = spans[i - 1][1], spans[i][0]
        if 0 <= a < len(units) and 0 <= b < len(units): edges.append(round((float(units[a]["end"]) + float(units[b]["start"])) / 2, 2))
        else: edges.append(round(total * i / max(1, len(beats)), 2))
    back = float(CL.buy(min(edges[1] if len(edges) > 1 else total, SEAT.clip_max()))[1]) if CL.hero() else SEAT.CLIP_S
    loop_at = round(max(edges[-1] + 1.0, total - min(max(0.0, S("SHORT_LOOP_S", float)), back, total)), 2)
    rows = [(edges[i], edges[i + 1] if i + 1 < len(edges) else loop_at) for i in range(len(edges))]
    def bought(i): return float(CL.buy(rows[i][1] - rows[i][0])[1]) if CL.hero() else SEAT.CLIP_S
    paid, spent, budget, order = {0}, bought(0) if rows else 0.0, max(0.0, S("SHORT_CLIP_S_MAX", float)), []
    for m in range(2, len(rows) + 1):
        for j in range(m):
            x = int(round(j * len(rows) / m))
            if 0 < x < len(rows) and x not in order: order.append(x)
    for x in order:
        if spent + bought(x) <= budget + 1e-6: paid.add(x); spent += bought(x)
    shots, stills = [], 0
    for i, (a, e) in enumerate(rows):
        if e - a < 0.05: continue
        b = beats[i]
        base = {"i": len(shots), "beat": i, "scene": i, "src": "picture", "start": round(a, 2), "end": round(e, 2), "picture": scene_picture(sc, b),
                "said": str(b.get("line") or "").strip(), "frame": "wide", "body": False, "sight": True, "view": "close", "label": str(b.get("label") or "").strip(),
                "role": str(b.get("role") or "").strip().lower()}
        if i in paid: n = CL.buy(e - a)[1]; shots.append(dict(base, type="kling", buy=n, slow=round(max(1.0, (e - a) / n), 4)))
        else: shots.append(dict(base, type="still", move=SEAT.STILL_MOVES[stills % len(SEAT.STILL_MOVES)], buy=0, slow=1.0)); stills += 1
    if shots:
        ln = total - shots[-1]["end"]
        shots.append({"i": len(shots), "beat": shots[-1]["beat"], "scene": shots[-1]["scene"], "type": "kling", "src": "loop", "loop": True, "start": shots[-1]["end"], "end": total,
                      "picture": shots[0]["picture"], "said": "", "frame": "wide", "body": False, "sight": True, "buy": 0, "label": shots[-1]["label"], "role": shots[-1]["role"],
                      "slow": round(max(1.0, ln / max(0.1, min(ln, float(shots[0]["buy"] or 1)))), 4)})
    scenes = [{"start": s["start"], "end": s["end"], "label": s["label"], "role": s["role"]} for s in shots if s.get("src") != "loop"]
    return {"format": fmt, "seconds": total, "shots": shots, "scenes": scenes, "loop_at": shots[-1]["start"] if shots else total, "top_s": float(f.get("top_s") or 3.0),
            "captions": {"on": True, "margin": S("REEL_CAPTION_MARGIN_PCT", float), "words": int(f.get("caption_words") or 1)},
            "promise": {"text": " ".join(str((sc or {}).get("promise") or "").split()), "at": 0.0},
            "verdict": " ".join(str((sc or {}).get("verdict") or "").split()) if f.get("ending") == "unfinished" else ""}


# ------------------------------------------------------------------ the words on screen: big, one pair (A) at a time
