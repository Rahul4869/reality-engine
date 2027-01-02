"""WHO DIRECTS A FLOWING FILM'S SCENES: the strongest writer (cell SCENE_DIRECTOR_ROLE), the second reader where the money or the model does not carry it, and what that costs a film more. See docs/CURRENT/SYSTEM.md."""
# The one step that decides what everybody does in every scene, how it moves, where the camera is and what is seen first (flowplan.direct and its mend, flowplan.again) is asked of the strongest mind,
# at high effort with that effort's own thinking room. The small checks stay where they are. A film pays at most MORE_MOST_INR more than the second reader's direction: else the first half of its
# scenes (which decides who stays) goes to the strong director and the rest to the other. Nothing here holds a film: whatever fails, the second reader directs as before.
from __future__ import annotations
import math

from whatifs.core import S, log, scrub

STRONG = "story_writer"
EFFORT = "high"
MORE_MOST_INR = 90.0               # the most a film's direction may cost above the second reader's
IN_TOKENS, SCENE_OUT, PEOPLE_OUT = 7000, 230, 700      # a part: what it is told (law, story, people, 30 scenes); the answer's tokens a scene and for its people
THINK_USUAL = {True: 22400, False: 30400}      # thinking tokens a part, measured on 1 Jan 2027: the strong director at high effort (five answers), the second reader (its one whole answer)
THINK_AT = 32      # ... on parts of so many scenes


def role():
    """The cell's role: the strong writer, else the painted road's own reader (whatever else is typed)."""
    from whatifs import paintplan as PP
    return STRONG if str(S("SCENE_DIRECTOR_ROLE") or "").strip() == STRONG else PP.PAINT_ROLE


def part_inr(strong, scenes):
    """One part of `scenes` scenes at its usual price; its thought was measured on parts of THINK_AT scenes, a smaller part is reckoned to think by its share."""
    from whatifs import comicwrite as CW, paintplan as PP
    from whatifs import acting as AC
    more_in, more_out = (1800, 90) if AC.on() else (0, 0)      # 2 Jan 2027: the order for acts and facts, and what a scene's answer holds of them, each fact written once (one scene written out and counted)
    return CW.price(role() if strong else PP.PAINT_ROLE, (IN_TOKENS + more_in, PEOPLE_OUT + (SCENE_OUT + more_out) * scenes + round(THINK_USUAL[bool(strong)] * min(1.0, scenes / THINK_AT))))


def prices(film=None):
    """A film's direction by who asks: [(what, asks, usual rupees due at once, usual rupees directed ahead of its turn)]. Ahead, Claude's answers are ordered at half price (comicfilm.flow_order); Google's reading of all scenes stays as it is."""
    from whatifs import comicwrite as CW, flowplan as FP, paintfilm as PF, paintplan as PP, supervisor as SUP
    n = _scenes(film); sizes = _asks(n, FP.part_n()); k = strong_asks(n, FP.part_n()); own = CW.batch_disc() if CW.half_on() else 1.0; off = lambda r: own if CW.answers(r)[0] == "c" else 1.0
    a, b = sum(part_inr(True, x) for x in sizes[:k]), sum(part_inr(False, x) for x in sizes[k:]); whole = len(sizes) * PF.ask_usual(PP.SHOTS_STEP); one = whole / (a + b) if a + b else 1.0      # shared out of what the sums hold for it
    return [(f"the strong director, {FP.part_n()} scenes an ask", k, a * one, a * one * off(STRONG)), (f"the second reader, {FP.part_n()} scenes an ask", len(sizes) - k, b * one, b * one * off(PP.PAINT_ROLE)), ("all scenes read one after the other (Google)", 1, SUP.usual_inr(), SUP.usual_inr())]


def ahead_share(film=None):
    """What a film's direction costs directed ahead, as a share of its price at once (the reading of all scenes apart)."""
    now, ahead = (sum(x[i] for x in prices(film)[:2]) for i in (2, 3)); return ahead / now if now else 1.0


def _asks(n, most): return [min(most, n - a) for a in range(0, n, most)]


def _more(sizes): return sum(part_inr(True, k) - part_inr(False, k) for k in sizes)


def strong_asks(n, most):
    """So many of a film's first asks (`most` scenes each, flowplan's own borders, so a paid ask is never cut anew) are the strong director's: all while that costs at most MORE_MOST_INR more,
    else those of the first half of the scenes (fewer only where even that is dearer)."""
    from whatifs import paintplan as PP
    if role() == PP.PAINT_ROLE or n <= 0: return 0
    sizes = _asks(n, most)
    if _more(sizes) <= MORE_MOST_INR: return len(sizes)
    k = sum(1 for i, size in enumerate(sizes) if i * most + size / 2 <= n / 2)
    while k > 0 and _more(sizes[:k]) > MORE_MOST_INR: k -= 1
    return k


# ------------------------------------------------------------------ the estimates (paintfilm)
def _counts(film):
    """Do the sums of this film hold the strong director's room? Only a flowing film has a scene director; one that went back holds none."""
    from whatifs import flowplan as FP, paintplan as PP
    return role() != PP.PAINT_ROLE and FP.on() and not (film or {}).get("director_back")


def _scenes(film):
    from whatifs import comicfilm as CF, flowplan as FP
    return math.ceil(float((film or {}).get("seconds") or CF.ORDER_S[1]) / FP.best_s())


def usual_more_inr(film=None):
    """What a film's direction costs above the second reader's, at usual."""
    if not _counts(film): return 0.0
    from whatifs import flowplan as FP
    n = _scenes(film); return round(_more(_asks(n, FP.part_n())[:strong_asks(n, FP.part_n())]), 2)


def back_inr(film):
    """What a film that went back to the second reader takes out of a sum that holds the strong director's share (paintfilm.ask_usual holds it)."""
    return usual_more_inr() if (film or {}).get("director_back") else 0.0


def most_more_inr(asks, film=None):
    """... and at most, of `asks` parts: the strong director's parts with their whole thinking room in place of the reader's."""
    if not _counts(film): return 0.0
    from whatifs import comicwrite as CW, flowplan as FP, models as M, paintplan as PP
    n = _scenes(film); share = strong_asks(n, FP.part_n()) / max(1, len(_asks(n, FP.part_n())))
    system = PP.shots_system([]); room = CW.sized(PP.PAINT_ROLE, PP.shots_inr(), system, "")
    more = CW.price(role(), (IN_TOKENS, room + M.THINK_ROOM_BY_EFFORT[EFFORT])) - CW.price(PP.PAINT_ROLE, (IN_TOKENS, room + CW.think(PP.PAINT_ROLE)))
    return round(more * math.ceil(asks * share), 2)


# ------------------------------------------------------------------ the ask (flowplan.direct, flowplan.again)
def _less(money, film):
    """The second reader takes over: the sums under the film's stop no longer hold the strong director's room."""
    more = usual_more_inr(film)
    for name in ("all_usual", "keep"):
        if getattr(money, name, 0): setattr(money, name, max(0.0, getattr(money, name) - more))


def counting(money, scenes, ask):
    """`ask`, and what each call of the strong director really cost above the second reader is added to the film's paper (director_more)."""
    from whatifs import models as M
    film = getattr(money, "film", None)
    def asked(*a, **k):
        M.forget_call(); got = ask(*a, **k)
        if film is not None: film["director_more"] = round(float(film.get("director_more") or 0) + float(M.last_call().get("usd") or 0) * S("USD_INR", float) * (1 - part_inr(False, scenes) / part_inr(True, scenes)), 2)
        return got
    return asked


def directed(money, scenes, go, gave_up=None, held=None, out=False):
    """One ask over `scenes` scenes that the strong director should take: go(role) at high effort; where the money or the model does not carry it, go(None), the second reader as before.
    No money or no answer at all: the strong one is not asked again in this run. Nothing readable from it: gave_up() keeps that this part was paid, and the next part is still its own.
    held() = a first answer of the strong one is paid and can be read: it stands (the caller takes it) and nobody is asked for this part again.
    money = the film's purse (its .film is the paper). out = an order of the strong one over these scenes is out or answered: it is paid, so it is read before anything else is weighed."""
    from whatifs import comicwrite as CW, governor as G, models as M, paintplan as PP
    who = STRONG if out else role(); film = getattr(money, "film", None)
    if out: pass
    elif money is None or who == PP.PAINT_ROLE or getattr(money, "director_off", False) or (film or {}).get("director_back"): return go(None)
    off = True
    if not out and float((film or {}).get("director_more") or 0) + part_inr(True, scenes) - part_inr(False, scenes) > MORE_MOST_INR: why = f"the film has had its Rs {MORE_MOST_INR:.0f} of it"
    elif not out and not G.opus_allowed(): why = "Claude's money does not carry it"
    else:
        was = list(M.STEP_EFFORT); M.STEP_EFFORT[:] = [EFFORT, who]
        try: return go(who)
        except (CW.Held, CW.Away) as e:
            why = scrub(e)[:160]; off = isinstance(e, CW.Away) or why.startswith("money")
            if held and held():
                if off: money.director_off = True; _less(money, film)
                raise
            if not off and gave_up: gave_up()
        finally: M.STEP_EFFORT[:] = was
    if off: money.director_off = True; _less(money, film)
    log(f"a flowing film: these scenes are directed by the second reader ({why})", "WARN", getattr(money, "ep", "") or None)
    return go(None)
