"""Who moved each second of a painted film, laid over where its viewers left: one list a film, kept with its numbers, and one plain fact for the writer after three films. See docs/CURRENT/SYSTEM.md."""
# K68 (1 Jan 2027). A viewer leaves in the second in which a person slides instead of acting. The list says, second by second, what moved the picture; the stay curve says where viewers left;
# the fact says which kind of mover loses them. Nothing here pays, asks a model or orders anything: it reads the film's own paper and YouTube's curve, and writes one key of the film's row.
from __future__ import annotations
import copy, hashlib, json, statistics
from whatifs.core import iso, log, now_utc, scrub, store

MOVERS = {"machine": "the rented machine", "bought": "a clip bought of Google", "own": "our own movement", "drawn": "only a drawn effect or the camera", "neighbour": "a neighbour's clip", "still": "nothing (a still)", "unknown": "a clip whose paper does not say who made it"}      # beside them every bought maker by its own name (cell MOVERS)
LENGTH_S = 0.2                                # the seconds of the list add up to the film's length so nearly
JOIN_S = 0.1                                  # two rows meet so nearly; more is a gap (or an overlap) and an error, never filled in
SLOW = 0.8                                    # a scene whose clip plays slower than this share of its own speed is a slow one: a person slides
FILMS_LEAST = 3                               # under so many films with a curve nothing is said
KEY = "moved"                                 # the key of the film's numbers (Specials, column stranger) the list is kept under, beside its curve readings
OPEN_S, END_PART = 30.0, 0.95                 # the opening's fall and the end screen are laid over nobody (as learning._left): every film falls there, whoever moves it, and the bought clips stand in the openings
SAME = 0.25                                   # a mover whose middle loss lies so near the film's own middle (as a share) is no fact


class Gap(ValueError):
    """The list does not cover the film: a second nobody can say who moved."""


def called(by):
    """A mover in plain words; "" = nobody known by that name."""
    return MOVERS.get(by) or (f"a bought clip ({by})" if str(by or "").startswith("clip_") else "")


# ------------------------------------------------------------------ (a) the list
def whole(rows, length):
    """The rows [{"from", "to", "scene", "by", "speed"}] checked and joined: in film order, each beginning where the one before ended (JOIN_S), from second 0 to the film's length (LENGTH_S),
    rows of one scene with the same mover and speed joined. Raises Gap at the first second that is not covered; nothing is filled in."""
    rows = sorted((dict(r) for r in rows or []), key=lambda r: (float(r["from"]), float(r["to"])))
    if not rows: raise Gap("the film's paper holds no scene")
    if float(length or 0) <= 0: raise Gap("the film's length is not known")
    at, out = 0.0, []
    for r in rows:
        a, b = float(r["from"]), float(r["to"])
        if not called(r.get("by")): raise Gap(f"scene {r.get('scene')}: no mover is known as {r.get('by')!r}")
        if b < a - 1e-9: raise Gap(f"scene {r.get('scene')} ends before it begins ({a:.2f} to {b:.2f})")
        if abs(a - at) > JOIN_S: raise Gap(f"{'a gap' if a > at else 'an overlap'} from second {min(a, at):.2f} to {max(a, at):.2f} before scene {r.get('scene')}")
        r.update({"from": round(a, 2), "to": round(b, 2), "speed": round(float(r.get("speed") or 1.0), 3)}); r.setdefault("refused", False)
        p = out[-1] if out else None
        if p and (p["scene"], p["by"], p["speed"], p["refused"]) == (r["scene"], r["by"], r["speed"], r["refused"]): p["to"] = r["to"]
        else: out.append({k: r[k] for k in ("from", "to", "scene", "by", "speed", "refused")})
        at = b
    if abs(at - float(length)) > LENGTH_S: raise Gap(f"the list ends at second {at:.2f}, the film at {float(length):.2f}")
    if abs(sum(r["to"] - r["from"] for r in out) - float(length)) > LENGTH_S: raise Gap("the seconds of the list do not add up to the film's length")
    return out


def _sha(s): return hashlib.sha256(str(s).encode()).hexdigest()[:10]


def _mover(x, have, p=None):
    """(who moves this laid view, how fast its clip plays): its own clip by what the film's papers say (movers.mover), else what is drawn on it or a camera that moves, else nothing."""
    from whatifs import movers as MV, paintalive as PA
    films = PA._films(x)
    if films:
        return next((m for f in films if (m := MV.mover(have.get(f.get("pic")), p)) != "unknown"), "unknown"), min(float(f.get("speed") or 1.0) for f in films)
    L = [q for q in x.get("layers") or [] if isinstance(q, dict)]; push = (x.get("cam") or {}).get("push")
    drawn = any(q.get("piece") or q.get("poses") or q.get("fields") or q.get("change") for q in L)
    pushed = isinstance(push, list) and len(push) == 2 and abs(float(push[0]) - float(push[1])) > 1e-6
    return ("drawn" if drawn or pushed else "still"), 1.0


def _secs(q):
    try: return float(q.get("secs") or 0)
    except (TypeError, ValueError): return 0.0


def of_script(script, v, p=None):
    """(a) The list of a painted film from its own paper: the plans with their clips laid as the film is drawn (paintalive._place: the kept clips, what is told by a neighbour's clip), each
    shot where it stands in the finished film (paintfilm.shot_times, the one clock every drawer uses) -> whole(). Raises Gap where it does not cover the film. p = the film's paper: what it handed to the seller."""
    from whatifs import paintalive as PA, paintfilm as PF
    painted = (script or {}).get("painted") or {}; known = painted.get("alive") or {}
    plans = copy.deepcopy(painted.get("plans") or []); PA._place(plans, known, painted.get("shots") or [])
    have = {c["pic"]: c for g in ("pics", "views") for c in (known.get(g) or {}).values() if isinstance(c, dict) and c.get("pic")}
    refused = set(known.get("refused") or {}); times = PF.shot_times(script, v); rows = []; at_shot = {}
    for i, _j, x in PA.views(plans):
        if i >= len(times): raise Gap(f"scene {i + 1} has no place in the finished film")
        t = at_shot[i] if i in at_shot else float(times[i][0]) - float(x.get("lead") or 0)      # a view begun sooner (paintalive._retime) begins its shot sooner too
        no = bool({"v" + _sha(PA.name_of(x)), "o" + _sha(PA.name_of(x))} & refused)
        c = x.get("cover") or {}
        pieces = [(q, "neighbour", _secs(q)) for q in c.get("lead") or []] + ([(x, None, float(c["own"]) if c else _secs(x))] if not c or float(c.get("own") or 0) > 0.05 else []) + [(q, "neighbour", _secs(q)) for q in c.get("parts") or []]
        if not pieces: raise Gap(f"scene {i + 1}: a view is told by nobody")
        shown = _secs(x) + float(x.get("lead") or 0) - float(x.get("early") or 0)      # what the view is on screen; its last piece takes the rest, as paintalive.covered cuts it
        pieces[-1] = (pieces[-1][0], pieces[-1][1], pieces[-1][2] + shown - sum(z[2] for z in pieces))
        for q, by, secs in pieces:
            who, speed = _mover(q, have, p) if by is None else ("neighbour", min([float(f.get("speed") or 1.0) for f in PA._films(q)] or [1.0]))
            rows.append({"from": t, "to": t + secs, "scene": i + 1, "by": who, "speed": speed, "refused": no}); t += secs
        at_shot[i] = t
    return whole(rows, float((v or {}).get("seconds") or (times[-1][1] if times else 0)))


# ------------------------------------------------------------------ (d) kept with the film's numbers
def packed(rows, length, error=""):
    """What is kept: short rows [from, to, scene, mover, speed, refused 0/1], the length and the day; or the error alone."""
    out = {"s": round(float(length or 0), 2), "at": iso(now_utc())}
    if error: return dict(out, error=str(error)[:300])
    return dict(out, rows=[[r["from"], r["to"], r["scene"], r["by"], r["speed"], int(bool(r["refused"]))] for r in rows])


def unpacked(kept):
    """The rows of what was kept ([] for an error or nothing)."""
    return [{"from": a, "to": b, "scene": n, "by": by, "speed": sp, "refused": bool(no)} for a, b, n, by, sp, no in (kept or {}).get("rows") or []]


def stamp(stranger, script, v, p=None):
    """The film row's column stranger with the list in it (a JSON text): made at the film's finish, in its row, so that it stays with its numbers as long as the row. A gap is written as the error it is."""
    try: d = json.loads(stranger or "{}")
    except (TypeError, ValueError): d = {}
    d = d if isinstance(d, dict) else {}; length = float((v or {}).get("seconds") or 0)
    try: d[KEY] = packed(of_script(script, v, p), length)
    except Gap as e: d[KEY] = packed([], length, str(e)); log(f"who moved the film: {scrub(e)[:160]}", "WARN")
    except Exception as e: d[KEY] = packed([], length, f"not read: {type(e).__name__}"); log(f"who moved the film was not read ({type(e).__name__}: {scrub(e)[:100]})", "WARN")
    return json.dumps(d, separators=(",", ":"), ensure_ascii=True)


def kept(row):
    """What a film's row keeps: {"s", "at", "rows"} or {"error"}; {} = nothing."""
    try: d = json.loads((row or {}).get("stranger") or "{}")
    except (TypeError, ValueError): return {}
    return (d.get(KEY) or {}) if isinstance(d, dict) else {}


# ------------------------------------------------------------------ (b) laid over the stay curve
def _stay(curve):
    """stay(ratio) of 100 who began, from YouTube's curve [(elapsedVideoTimeRatio, audienceWatchRatio)]; None = no curve."""
    pts = sorted((float(a), float(b)) for a, b in curve or [] if b is not None)
    if len(pts) < 2 or pts[0][1] <= 0: return None
    first = pts[0][1]
    def at(x):
        if x <= pts[0][0]: return 100.0
        for (a, b), (c, d) in zip(pts, pts[1:]):
            if x <= c: return 100 * (b + (d - b) * ((x - a) / (c - a) if c > a else 1.0)) / first
        return 100 * pts[-1][1] / first
    return at


def against(rows, curve, length):
    """(b) Where viewers left, by mover: {"film": the film's middle loss (of 100 who began, a second), "by": {mover: {"loss", "x": against the film's middle, "s": seconds}}, "slow": scenes slower than SLOW,
    "neighbour": scenes told by a neighbour, "scenes"}. Each whole second after the opening and before the end screen is one loss; a middle is the median. {} = no curve or no list."""
    stay = _stay(curve); length = float(length or 0)
    if not stay or not rows or length <= 1: return {}
    per = {}; whole_ = length < 120      # a film so short has no middle part of its own
    for k in range(0 if whole_ else int(OPEN_S), int(length if whole_ else length * END_PART)):
        mid = k + 0.5; r = next((r for r in rows if r["from"] <= mid < r["to"]), None)
        if r: per.setdefault(r["by"], []).append(stay(k / length) - stay((k + 1) / length))
    every = [x for v in per.values() for x in v]
    if not every: return {}
    film = statistics.median(every)
    by = {m: {"loss": round(statistics.median(v), 3), "x": round(statistics.median(v) / film, 2) if film > 1e-9 else None, "s": len(v)} for m, v in sorted(per.items())}
    scenes = sorted({r["scene"] for r in rows})
    slow = len({r["scene"] for r in rows if r["speed"] < SLOW - 1e-9})
    return {"film": round(film, 3), "by": by, "slow": slow, "neighbour": len({r["scene"] for r in rows if r["by"] == "neighbour"}), "scenes": len(scenes)}


def read_curve(row, curve, length):
    """Called where the film's curve is read (learning.long_curves): its list laid over the curve, kept beside the list ({} when it has no list). Never raises: the curve itself is kept either way."""
    try:
        k = kept(row); got = against(unpacked(k), curve, length)
        return dict(k, loss=got) if got else {}
    except Exception as e: log(f"who moved the film was not laid over its curve ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); return {}


# ------------------------------------------------------------------ (c) one plain fact
def fact(losses):
    """(c) One plain line from the films whose list was laid over a curve: losses = [against()]. The mover that is furthest from its films' own middle, by the middle of what it was in each film;
    only movers seen in FILMS_LEAST films count. A fact, never an order or a ban. "" under FILMS_LEAST films or where no mover stands out."""
    got = [g for g in losses or [] if g and g.get("by")]
    if len(got) < FILMS_LEAST: return ""
    best = None
    for m in dict.fromkeys(m for g in got for m in g["by"]):
        xs = [g["by"][m]["x"] for g in got if (g["by"].get(m) or {}).get("x") is not None]
        if len(xs) < FILMS_LEAST: continue
        x = statistics.median(xs)
        if abs(x - 1) >= SAME and (best is None or abs(x - 1) > abs(best[1] - 1)): best = (m, x, len(xs))
    if not best: return ""
    m, x, n = best
    how = f"lost viewers {x:.1f} times as fast as" if x >= 0.05 else "lost next to nobody, against"
    slow = sum(g.get("slow", 0) for g in got); told = sum(g.get("neighbour", 0) for g in got); scenes = sum(g.get("scenes", 0) for g in got)
    return (f"WHO MOVED THE PICTURE (a fact from {len(got)} of our long films with a watching curve, never an order): seconds moved by {called(m)} {how} each film's own middle second, "
            f"in {n} films; {slow} of {scenes} scenes played slower than {SLOW:g} of their speed, {told} were told by a neighbour's clip.")


def lines(rows=None):
    """The one line for the writer of a long film (longlearn.lines): from the films whose list has its curve. [] under FILMS_LEAST. Never raises, never pays."""
    try:
        from whatifs import longlearn as LL
        rows = list(LL.films().values()) if rows is None else rows
        said = fact([kept(r).get("loss") for r in rows if kept(r).get("loss")])
        return [said] if said else []
    except Exception as e: log(f"long films: who moved the picture was not read: {scrub(e)[:100]}", "WARN"); return []


def film_rows(fid):
    """The kept list of one film by its id, for the tool: (its row of Specials or None, what is kept)."""
    r = next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)
    return r, kept(r)
