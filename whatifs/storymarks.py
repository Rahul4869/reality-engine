"""The story road: the finished film marked phrase by phrase from its own stills, as a note: has every phrase its picture, is it concrete, where does one smile; it holds nothing and orders nothing. See docs/CURRENT/SYSTEM.md."""
# WHERE IT COMES FROM: 49 small channels, marked blind: the makers with a breakout stand at FIT 8.6 and WORDS 7.6, the others at 7.0 and 5.8. A sign of makers who take trouble, never a proof that a mark makes views; and on WRITTEN lines it could
# not tell our better ones from our older ones (24 Dec 2026), so it repairs nothing (storywords.better chooses side by side instead).
import re

from whatifs.core import S, log, scrub
from whatifs import storyshort as ST

LOW = 7.0                      # a phrase under this counts as one without its own picture

EYE = """You see stills of ONE finished short vertical film, in their order, one for each phrase that is spoken in it, and nothing else: no sound.
Mark every phrase twice, from 0 to 10, and be exact and dry: 10 is rare, most films stand at 6 or 7.
FIT: is exactly THIS seen at this moment? 10 = the picture shows the very thing the phrase names, so well that it would be understood with the sound off; 5 = the picture is of the same scene and shows something else; 0 = it has nothing to do with it.
WORDS: is there a thing one can see or touch, a number, a name, a turn nobody expects, said as a friend says it aloud? 10 = "He eats the trophy during the photo"; 0 = "This would have many consequences". A short plain phrase that sets up the next one or turns it is no weak line.
SMILE: which thirds of the film have at least one thing that makes you smile? Do not be polite.
Answer ONLY with this JSON, one entry for EVERY number: {"marks": [{"n": 1, "fit": <0 to 10>, "words": <0 to 10>, "why": "what is missing, at most twelve words; empty when both are 8 or more"}], "smile": [<1, 2, 3: the thirds with a smile>]}"""


def on(): return S("STORY_MARKS_ON", bool) and S("REPEAT_JUDGES_ON", bool)      # V1: a note that repeats the film judge's "do the pictures explain"

def phrases(st):
    """Every spoken sentence, numbered: {n, beat, line, say, shot} - a line of two sentences is two phrases."""
    out = []
    for k, b in enumerate(st["beats"], 1):
        for j, l in enumerate(b["lines"]):
            for say in re.split(r"(?<=[.!?])\s+(?=[\"'(]?[A-Z0-9])", " ".join(l["say"].split())): out.append({"n": len(out) + 1, "beat": k, "line": j, "say": say, "shot": l.get("shot", 1)})
    return out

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
        ps, ims, want, pos = phrases(st), [], [(k, j, l["say"].strip()) for k, b in enumerate(st["beats"], 1) for j, l in enumerate(b["lines"])], 0
        kept = []
        for u in units:
            txt = str(u.get("text") or "").strip(); idx = next((m for m in range(pos, len(want)) if want[m][2] == txt), None)
            if idx is None: continue
            l = (want[idx][0], want[idx][1]); pos = idx + 1; mine = [p for p in ps if (p["beat"], p["line"]) == l]; w = [max(1, len(p["say"])) for p in mine]; t = float(u["start"]); a = float(u["end"]) - t
            for p, x in zip(mine, w): kept.append(p); ims.append(OP._frame(str(path), t + a * (x / 2) / sum(w))); t += a * x / sum(w)
        if kept and len(ims) == len(kept) and all(im is not None for im in ims):
            m = _marks(M.ask_vision(EYE, "\n".join(f"still {p['n']}: \"{p['say']}\"" for p in kept), [("image/jpeg", base64.b64encode(cv2.imencode(".jpg", im)[1].tobytes()).decode()) for im in ims], episode=ep, roles=("gem_flash",)), st)
            if m: res = {"status": "marked", "why": "", "answer": short(m)}
    except Exception as e: log(f"{ep}: the finished film's pictures were not marked: {scrub(e)[:120]}", "WARN", ep)
    log(f"{ep}: the finished film's marks: {res['answer'] or res['why']}; they hold nothing", "INFO" if res["answer"] else "WARN", ep)
    return STRG.record(rec_field, "marks", res)
