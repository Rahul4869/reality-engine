"""The story road: three marks of a written story before a picture is paid, and of the finished film as a note (help desk 4, 24 Dec 2026).

FIT: has every spoken phrase its own exact picture? WORDS: is each line concrete, with a turn, said as a friend says it? SMILE: is there one thing to smile at in each third? A fresh reader marks them, never the writer.
WHERE IT COMES FROM: 49 small channels, marked blind, 19 of them with a breakout: the makers with one stand at FIT 8.6 and WORDS 7.6, the others at 7.0 and 5.8; the rule was written before the second 23 were marked.
WHAT IT IS NOT: it is a sign of makers who take trouble, never a proof that a higher mark makes a film break out; the marks travel with care as a whole, and they speak of makers, not of one film. So it repairs - two rewrites at most,
then the better version goes on - and it promises nothing and holds nothing."""
import re

from whatifs.core import S, log, scrub
from whatifs import storyshort as ST

LOW = 7.0                      # a phrase under this is rewritten or gets its own picture
ONE_PICTURE_S = 3.2            # no picture stands longer than about 3 s when the voice says two things
ASKS = 8                       # the most phrases of one kind that go into a rewrite, the weakest first
THIRDS = ("first", "second", "last")

READER = """You are a fresh reader. You did not write this. A moment ago you saw ONLY the pictures of one short vertical film and told it back; now you get its words too: beat by beat what is SEEN, and under it, numbered, every phrase that is SAID at that moment.
Mark every phrase twice, from 0 to 10, and be exact and dry: 10 is rare, most films stand at 6 or 7.
FIT: is exactly THIS seen at this moment? 10 = the picture shows the very thing the phrase names, so well that it would be understood with the sound off; 5 = the picture is of the same scene and shows something else; 0 = it has nothing to do with it.
WORDS: is there a thing one can see or touch, a number, a name, a turn nobody expects, said as a friend says it aloud? 10 = "He eats the trophy during the photo"; 0 = "This would have many consequences". A short plain phrase that sets up the next one or turns it is no weak line.
SMILE: which thirds of the film have at least one thing that makes you smile? Do not be polite.
Answer ONLY with this JSON, one entry for EVERY number: {"marks": [{"n": 1, "fit": <0 to 10>, "words": <0 to 10>, "why": "what is missing, at most twelve words; empty when both are 8 or more"}], "smile": [<1, 2, 3: the thirds with a smile>]}"""
EYE = """You see stills of ONE finished short vertical film, in their order, one for each phrase that is spoken in it, and nothing else: no sound.""" + READER[READER.index("\nMark every"):]


def on(): return S("STORY_MARKS_ON", bool)

def phrases(st):
    """Every spoken sentence, numbered: {n, beat, line, say, shot} - a line of two sentences is two phrases."""
    out = []
    for k, b in enumerate(st["beats"], 1):
        for j, l in enumerate(b["lines"]):
            for say in re.split(r"(?<=[.!?])\s+(?=[\"'(]?[A-Z0-9])", " ".join(l["say"].split())): out.append({"n": len(out) + 1, "beat": k, "line": j, "say": say, "shot": l.get("shot", 1)})
    return out

def _third(st, beat): return (beat - 1) * 3 // len(st["beats"])

def _tender(st, third):
    """Is this third of the film meant to be tender? There nobody has to smile."""
    from whatifs import storysound as SS
    ks = [k for k in range(1, len(st["beats"]) + 1) if _third(st, k) == third]; return 2 * sum(SS.mood_at(st, k) == "TENDER" for k in ks) >= len(ks)

def _sheet(st):
    """The story as the reader gets it: what is seen, and under it the numbered phrases. Nothing the writer thinks of it."""
    out, ps, at = [], phrases(st), -1
    for k, b in enumerate(st["beats"], 1):
        if _third(st, k) != at: at = _third(st, k); out.append(f"--- THE {THIRDS[at].upper()} THIRD ---")
        out.append(f"BEAT {k}. SEEN: " + " / ".join(f"[{i}, {x['seconds']:g} s] {ST.seen(x)}" for i, x in enumerate(b["shots"], 1)))
        out += [f"  {p['n']}. \"{p['say']}\"" + (f" (begins on picture {p['shot']})" if p["shot"] > 1 else "") for p in ps if p["beat"] == k]
    return "\n".join(out)

def _marks(ans, st):
    """The reader's answer as marks, or None when one phrase has none: {fit, words, low, smile, each}."""
    if not isinstance(ans, dict) or not isinstance(ans.get("marks"), list): return None
    got = {}
    for x in ans["marks"]:
        try: n, f, w = int(x["n"]), float(x["fit"]), float(x["words"])
        except (TypeError, ValueError, KeyError): return None
        if not (0 <= f <= 10 and 0 <= w <= 10): return None
        got[n] = (f, w, ST._t(x.get("why"), 120))
    ps = phrases(st)
    if not ps or {p["n"] for p in ps} - set(got): return None
    each = [dict(p, fit=got[p["n"]][0], words=got[p["n"]][1], why=got[p["n"]][2]) for p in ps]; smile = {str(v).strip() for v in (ans.get("smile") if isinstance(ans.get("smile"), list) else [])}
    return {"fit": round(sum(x["fit"] for x in each) / len(each), 1), "words": round(sum(x["words"] for x in each) / len(each), 1), "low": sum(x["fit"] < LOW for x in each), "smile": [str(i + 1) in smile for i in range(3)], "each": each}

def short(m): return {k: m[k] for k in ("fit", "words", "low", "smile")}      # what is kept on a row

def read(st, ep):
    """The marks of a written story, one call; None = switched off or nobody answered as asked: nothing is held."""
    from whatifs.models import ask
    if not on(): return None
    try: m = _marks(ask("story_marks", READER, (f"YOU TOLD IT BACK LIKE THIS, from its pictures alone:\n\"{st['retold']}\"\n\n" if st.get("retold") else "") + "THE FILM WITH ITS WORDS:\n" + _sheet(st), max_tokens=6000, temperature=0.2, episode=ep), st); why = "not every phrase has its marks"
    except Exception as e: m, why = None, scrub(e)[:120]
    if m is None: log(f"Short {ep}: the story's phrases were not marked ({why}): it goes on without that, nothing is held", "WARN", ep); return None
    m["smile"] = [a or _tender(st, i) for i, a in enumerate(m["smile"])]; return m

def passed(m): return m["fit"] >= S("STORY_FIT_MIN", float) and not m["low"] and m["words"] >= S("STORY_WORDS_MIN", float)

def better(a, b): return b is None or (passed(a), a["fit"] + a["words"]) > (passed(b), b["fit"] + b["words"])

def asks(st, m, opened=False):
    """What the rewrite is asked for, as (code, words): "picture" and "words" for the weak phrases, "smile" and "long_picture" beside them. opened = a reader chose the first line and picture: they stay as they are."""
    mine = [x for x in m["each"] if not (opened and x["beat"] == 1 and x["line"] == 0)]; out = []
    def weak(key, line): return sorted((x for x in mine if x[key] < (max(LOW, line) if m[key] < line else LOW)), key=lambda x: x[key])[:ASKS]
    say = lambda x, key, what: f"beat {x['beat']}, \"{x['say']}\": {what} ({x[key]:g} of 10" + (f": {x['why']}" if x["why"] else "") + ")"
    out += [("picture", say(x, "fit", "this is not what one sees at that moment") + ": give it its own exact picture, or take it out") for x in weak("fit", S("STORY_FIT_MIN", float))]
    out += [("words", say(x, "words", "nothing in it can be seen or touched, and no turn surprises") + ": say it with a thing, a number, a name or a turn, as a friend says it aloud, in the same length") for x in weak("words", S("STORY_WORDS_MIN", float))]
    for k, b in enumerate(st["beats"], 1):
        n = sum(p["beat"] == k for p in m["each"]); most = max(x["seconds"] for x in b["shots"])
        if n > len(b["shots"]) and most > ONE_PICTURE_S: out.append(("long_picture", f"beat {k}: {n} things are said over {len(b['shots'])} picture{'s' if len(b['shots']) > 1 else ''}, one of them {most:g} s long: give each its own"))
    return out + [("smile", f"nothing in the {THIRDS[i]} third of the film makes one smile: put one thing there that does, out of the power's own rule") for i, a in enumerate(m["smile"]) if not a]

def note(m): return [] if m is None or passed(m) else [f"marks: pictures {m['fit']:g}, words {m['words']:g} of 10" + (f", {m['low']} phrase{'s' if m['low'] > 1 else ''} without its own picture" if m["low"] else "")]


# ------------------------------------------------------------------ the finished film: the same marks from its own frames, a note
EYE_TOK = (28 * 1120 + 900, 2600)      # an ESTIMATE of that look: about 28 stills and the phrases in, the marks out

def film_inr():
    from whatifs import models as M
    i, o = M._flash_cells(); return round((EYE_TOK[0] * i + EYE_TOK[1] * o) / 1e6 * S("USD_INR", float), 2)

def film(rec_field, path, st, units, ep):
    """The finished film's own marks from one still a phrase, the sound off: a note beside the film (Specials column stranger, "marks"), so that our own numbers can teach us later. It holds nothing. Returns the record."""
    from whatifs import stranger as STRG
    if not on(): return rec_field
    import base64
    res = {"status": "unread", "why": "the film's pictures were not marked", "answer": None}
    try:
        import cv2
        from whatifs import models as M, opening as OP
        ps, ims, i = phrases(st), [], 0
        for u, l in zip(units, [(k, j) for k, b in enumerate(st["beats"], 1) for j in range(len(b["lines"]))]):
            mine = [p for p in ps if (p["beat"], p["line"]) == l]; w = [max(1, len(p["say"])) for p in mine]; t = float(u["start"]); a = float(u["end"]) - t
            for p, x in zip(mine, w): ims.append(OP._frame(str(path), t + a * (x / 2) / sum(w))); t += a * x / sum(w)
        if len(ims) == len(ps) and all(im is not None for im in ims):
            m = _marks(M.ask_vision(EYE, "\n".join(f"still {p['n']}: \"{p['say']}\"" for p in ps), [("image/jpeg", base64.b64encode(cv2.imencode(".jpg", im)[1].tobytes()).decode()) for im in ims], episode=ep, roles=("gem_flash",)), st)
            if m: res = {"status": "marked", "why": "", "answer": short(m)}
    except Exception as e: log(f"{ep}: the finished film's pictures were not marked: {scrub(e)[:120]}", "WARN", ep)
    log(f"{ep}: the finished film's marks: {res['answer'] or res['why']}; they hold nothing", "INFO" if res["answer"] else "WARN", ep)
    return STRG.record(rec_field, "marks", res)
