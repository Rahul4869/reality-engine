"""Hits teach shapes: the week's hits of the watched small channels become ONE shape (its opening, first turn, turns a minute, its end), set beside our last film's for the writer. See docs/CURRENT/SYSTEM.md."""
# JOB 62 part 2 (24 Dec 2026). Techniques only, never their words or pictures: what is kept of a hit is four answers of our own watch (the Outlier Lab's one look at it, outlier_lab.run, column
# shape of tab Outlier_Lab) - a kind of opening out of a closed list, the second of its first turn, how often it turns, a kind of end out of a closed list. A hit whose title reads like an order
# to a model is left out. Our own last film is asked the same four in its one look after the judge's pass (leavelook). The writer reads the two side by side and their difference in one sentence,
# as a hint (storyshort.ask_words). No hit this week = no line: the order is what it was. Nothing is paid here.
from __future__ import annotations
import datetime as dt, json, re, statistics
from whatifs.core import log, now_utc, parse_iso, scrub, store

OPENS = ("it has already happened", "something that should not be there", "the power seen at work", "somebody says a thing that stops the thumb", "the one question")      # storycold.OPENS, the writer's own five
OTHER = "another way"
ENDS = ("a twist nobody saw coming", "a joke", "a tender moment", "a question left open", "it comes back to its first picture", "it simply stops")
DAYS = 7
FORM = ('"opening": "<how it opens, one of: ' + "; ".join(OPENS) + f'; {OTHER}>", "first_turn_s": <the second at which the story first turns, a number>, '
        '"turns": <how many times in all it turns: something goes wrong, is feared or delights anew>, "ending": "<how it ends, one of: ' + "; ".join(ENDS) + '>"')      # the same four questions for a hit and for our film
KEYS = ("opening", "first_turn_s", "turns", "ending")

def read(ans, seconds):
    """Four answers as code keeps them: {"opening", "first_turn_s", "turns_min", "ending"}, or None when one cannot be read. `seconds` = how long the watched part ran."""
    if not isinstance(ans, dict) or not all(k in ans for k in KEYS): return None
    try: first, turns, secs = round(float(ans["first_turn_s"]), 1), int(float(ans["turns"])), float(seconds or 0)
    except (TypeError, ValueError): return None
    op, end = " ".join(str(ans["opening"] or "").lower().split()), " ".join(str(ans["ending"] or "").lower().split())
    if secs <= 0 or first < 0 or first > secs + 1 or turns < 0 or turns > 60: return None
    return {"opening": op if op in OPENS else OTHER, "first_turn_s": first, "turns_min": round(turns / secs * 60.0, 1), "ending": end if end in ENDS else "another end"}

def _clean_title(t):
    from whatifs.org import palace as PAL
    from whatifs.storyshort import _ORDER
    t = " ".join(str(t or "").split())
    return "" if not t or PAL.INJECT.search(t) or _ORDER.search(t) else t

def week(now=None):
    """The week's ONE shape out of the hits watched in the last DAYS days: the opening and the end most of them have, the middle second of the first turn and the middle turns a minute; None = no hit."""
    now = now or now_utc(); got = []
    for r in store().rows("Outlier_Lab"):
        t = parse_iso(str(r.get("ts") or ""))
        if not t or not (now - dt.timedelta(days=DAYS) <= t <= now) or not _clean_title(r.get("title")): continue
        try: s = json.loads(r.get("shape") or "{}")
        except ValueError: continue
        if isinstance(s, dict) and all(k in s for k in ("opening", "first_turn_s", "turns_min", "ending")): got.append(s)
    if not got: return None
    most = lambda k: max(sorted({s[k] for s in got}), key=lambda v: sum(s[k] == v for s in got))
    return {"n": len(got), "opening": most("opening"), "first_turn_s": round(statistics.median(s["first_turn_s"] for s in got), 1),
            "turns_min": round(statistics.median(s["turns_min"] for s in got), 1), "ending": most("ending")}

def ours():
    """Our last film's four answers (its look after the judge's pass: leavelook), or None."""
    from whatifs import leavelook as LL
    best = None
    for r in store().rows("Specials"):
        x = LL._rec(r).get(LL.MOMENT)
        if isinstance(x, dict) and isinstance(x.get("answer"), dict) and isinstance(x["answer"].get("shape"), dict) and (best is None or str(x.get("at") or "") >= best[0]): best = (str(x.get("at") or ""), x["answer"]["shape"])
    return best[1] if best else None

def _said(s): return f"it opens with {s['opening']}, turns first at {s['first_turn_s']:g} s, turns {s['turns_min']:g} times a minute and ends with {s['ending']}"

def difference(hit, our):
    """The difference in ONE sentence, counted by code."""
    d = []
    if abs(our["first_turn_s"] - hit["first_turn_s"]) >= 1: d.append(f"turns for the first time {abs(our['first_turn_s'] - hit['first_turn_s']):g} s {'later' if our['first_turn_s'] > hit['first_turn_s'] else 'earlier'}")
    if abs(our["turns_min"] - hit["turns_min"]) >= 0.5: d.append(f"turns {abs(our['turns_min'] - hit['turns_min']):g} times a minute {'more' if our['turns_min'] > hit['turns_min'] else 'less'} often")
    if our["opening"] != hit["opening"]: d.append(f"opens with {our['opening']} where they open with {hit['opening']}")
    if our["ending"] != hit["ending"]: d.append(f"ends with {our['ending']} where they end with {hit['ending']}")
    return ("Our last film " + ", ".join(d[:-1]) + (" and " if len(d) > 1 else "") + d[-1] + ".") if d else "Our last film moves as they do."

def line(now=None):
    """The writer's hint, ONE paragraph; "" = no hit was watched this week: the order is what it was. Never raises."""
    try:
        hit = week(now)
        if not hit: return ""
        our = ours(); head = f"HOW THIS WEEK'S HITS ON SMALL CHANNELS MOVE ({hit['n']} watched by us; a hint, never a rule; a technique only, nothing of theirs is taken): {_said(hit)}."
        return head + (f" OUR LAST FILM: {_said(our)}. {difference(hit, our)}" if our else " Our own last film has not been asked yet.")
    except Exception as e: log(f"story road: the week's shape of the hits was not read ({scrub(e)[:100]})", "WARN"); return ""
