"""The story road: what our own finished films teach the next one - how long, how many clips, how soon the first cut, how still, who speaks first - set beside their views and who stayed. See docs/CURRENT/SYSTEM.md."""
# 24 Dec 2026. `facts` is read of a film when it is made (storyrun._over: its row, column steps, "made_of"), `line` is the one function to call for what they say: the story writer (storyshort.came_back) and the director. By code alone, from
# rows that are there: it asks no model, stops no film, and an error is an empty line.
import json

from whatifs.core import log, safe_rows, scrub
from whatifs import storyshort as ST

LEAST, BOTH = 3, 5              # a kind of film is told from so many films on; that one does worse than the rest only when both have so many
WORSE = 0.84                    # ... and when so many of all pairs (one film of the kind, one of the rest) go against it: with five beside five chance alone does that in about one case of twenty
LESS_N = 2                      # ... and at most so many are said, the clearest first
BANDS = {"length": ((35, "under 35 s long"), (42, "35 to 42 s long"), (50, "42 to 50 s long"), (None, "over 50 s long")),
         "clips": ((6, "up to 5 clips"), (9, "6 to 8 clips"), (None, "9 clips or more")),
         "cut": ((1.5, "first cut before 1.5 s"), (2.5, "first cut at 1.5 to 2.5 s"), (None, "first cut after 2.5 s")),
         "still": ((10, "still in under 10 per cent of its seconds"), (25, "still in 10 to 25 per cent of its seconds"), (None, "still in over 25 per cent of its seconds")),
         "figures": ((2, "one figure"), (3, "two figures"), (None, "three figures or more"))}


def facts(st, pl, clips, film=None):
    """What can be read of a finished film for nothing: its seconds, its clips, when the first cut comes (a shot that goes on with the clip before it is none), the share of it in which nothing moves, who speaks first, its figures, and whether the
    director's step had it (st["directed"]; left out while nobody says so)."""
    x = ST.shots(st); cut = next((s["start"] for s, y in zip(pl["shots"][1:], x[1:]) if y.get("take") != "on"), pl["seconds"]); said = ST.spoken(st); still = (film or {}).get("still_pct")
    return {"length": round(float(pl["seconds"]), 1), "clips": int(clips), "cut": round(float(cut), 2), **({"still": round(float(still), 1)} if still is not None else {}), **({"first": "narrator" if said[0]["who"] == ST.NARRATOR else "figure"} if said else {}),
            "figures": len(st["figures"]), **({"directed": bool(st["directed"])} if "directed" in st else {})}


def _kinds(d, st):
    """{the question: this film's answer in words}: what was read of it, and the story's own well, shape and opening (storyshort._counts tells their numbers)."""
    out = {k: next(w for top, w in b if top is None or float(d[k]) < top) for k, b in BANDS.items() if d.get(k) is not None}
    if d.get("first"): out["first"] = "the narrator speaks first" if d["first"] == "narrator" else "a figure speaks first"
    if "directed" in d: out["directed"] = "directed shot by shot" if d["directed"] else "not directed"
    out.update({k: w + str(st[v]) + q for k, w, v, q in (("well", "from the well ", "well", ""), ("shape", "of the shape ", "shape", ""), ("opens", "opened by '", "opens_as", "'")) if st.get(v)}); return out


def _films():
    """[(its answers, its views, of 100 viewers how many went on past the first moment or None)] of our story films that were shown to enough people (storyshort.COUNT_VIEWS); one the feed gave to nobody teaches nothing."""
    from whatifs import lifetime as LIFE, storycold as COLD
    seen, never, life = ST.views(), COLD.never(), {str(r.get("yt_id")): r for r in safe_rows(LIFE.TAB)}; made = {str(r.get("id")): r for r in safe_rows("Specials")}; out = []
    js = lambda v: d if isinstance(d := _json(v), dict) else {}
    for r in ST.rows():
        sid = str(r.get("short_id") or ""); yt, n, _at = seen.get(sid) or ("", 0, True)
        if not yt or (n or 0) < ST.COUNT_VIEWS or sid in never: continue
        d = js((made.get(sid) or {}).get("steps")).get("made_of"); out.append((_kinds(d if isinstance(d, dict) else {}, dict(js(r.get("json")), well=r.get("well"))), int(n), LIFE.standin(life[yt]).get("glance") if yt in life else None))
    return out

def _json(v):
    try: return json.loads(v or "{}")
    except (TypeError, ValueError): return {}

def _mid(v): v = sorted(v); return v[len(v) // 2] if len(v) % 2 else sum(v[len(v) // 2 - 1:len(v) // 2 + 1]) / 2

def _against(a, b): return sum((x < y) + (x == y) / 2 for x in a for y in b) / (len(a) * len(b))      # of all pairs, how many go against a


def line():
    """What our own films taught so far, for the writer and for the director: each kind of film with LEAST films, beside the other kinds of the same question, and in plain words what did worse than the rest. "" while they teach nothing. Never raises."""
    try: films = _films()
    except Exception as e: log(f"story road: what our films teach was not counted ({scrub(e)[:120]})", "WARN"); return ""
    by = {}
    for ks, n, stay in films:
        for q, w in ks.items(): by.setdefault(q, {}).setdefault(w, []).append((n, stay))
    told, less = [], []; stays = lambda v: [s for _n, s in v if s is not None]
    for q, kinds in by.items():
        many = {w: v for w, v in kinds.items() if len(v) >= LEAST}
        if len(many) > 1 and q not in ("well", "shape", "opens"):      # one kind alone says nothing: there is nothing beside it
            told.append(" | ".join(f"{w}: {len(v)} films, middle views {_mid([n for n, _s in v]):,.0f}" + (f", of 100 viewers {_mid(stays(v)):.0f} stayed past the first moment" if len(stays(v)) >= LEAST else "") for w, v in sorted(many.items(), key=lambda x: -_mid([n for n, _s in x[1]]))))
        for w, v in kinds.items():
            rest = [x for o, y in kinds.items() if o != w for x in y]; views = lambda f: [n for n, _s in f]
            if min(len(v), len(rest)) < BOTH or (odds := _against(views(v), views(rest))) < WORSE: continue
            if min(len(stays(v)), len(stays(rest))) >= BOTH and _mid(stays(v)) > _mid(stays(rest)): continue      # fewer views, yet more of them stayed: that is no word against it
            less.append((odds, f"{w} ({len(v)} films, middle views {_mid(views(v)):,.0f}; the other {len(rest)} films {_mid(views(rest)):,.0f})"))
    return "\n".join(([f"READ OF OUR OWN FINISHED FILMS with {ST.COUNT_VIEWS} views or more (a hint, never a rule): " + "; ".join(told)] if told else []) + (["DO THIS LESS, it did worse than the rest of our films so far (a hint, never a rule; with so many things counted one of them may be chance): " + "; ".join(w for _a, w in sorted(less, reverse=True)[:LESS_N])] if less else []))
