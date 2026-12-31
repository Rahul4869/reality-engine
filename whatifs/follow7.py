"""A long film that runs is followed for seven days: the follow's day rows on tab Stories (kind "follow7"), the Shorts it may cut beyond limit() and the one plain card when the follow ends. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json
from whatifs.core import S, log, now_utc, scrub, store
from whatifs import setplan as SPL

KIND = "follow7"                    # the kind of a follow's row on tab Stories
DAYS = 7                            # a long film that runs is followed for seven days


def on():
    return bool(S("FOLLOW_SEVEN_ON", bool))


def _load(r):
    try: d = json.loads((r or {}).get("json") or "{}")
    except (TypeError, ValueError): return {}
    return d if isinstance(d, dict) else {}


def _rows(kind):
    return [r for r in store().rows("Stories") if str(r.get("kind") or "") == kind]


def _state(fid):
    """The follow of a film, {} = none."""
    return _load(next((r for r in _rows(KIND) if str(r.get("id") or "") == str(fid)), None))


def _keep(fid, d, now):
    SPL._row(KIND, str(fid), now, json=SPL._js(d))


def _first_idea(fid, now):
    """Day 1, once: the oldest waiting idea of the same world, else of the same form, as the film's own gets "first": true; the oldest paper written ahead of that world too.
    Returns ("paper" or "idea", its title) of what goes first, None = nothing is near."""
    from whatifs import comicfilm as CF
    plan = next((d.get("plan") for _r, d in CF.papers() if d.get("id") == str(fid)), None) or {}
    world, form = plan.get("world"), plan.get("form")
    waiting = [(r, d) for r, d in CF.ideas() if not d.get("first")]      # the oldest first, none that a paper has taken
    got = [x for x in waiting if world and x[1].get("world") == world] or [x for x in waiting if form and x[1].get("form") == form]
    if got: SPL._row(CF.IDEA, got[0][0]["id"], now, json=SPL._js(dict(got[0][1], first=True)))
    ahead = next((p for p in CF._ready() if world and (p.get("plan") or {}).get("world") == world), None)
    if ahead: CF._keep(dict(ahead, first=True), now); return "paper", str(ahead.get("title") or "")
    return ("idea", str(got[0][1].get("title") or "")) if got else None


def _gains(days, at=None):
    """The gain of each day after the first: that day's count less the one before (day 1 has no day before it). at = {day: hour its count was read}: a count that came late, as on a day YouTube did not answer,
    makes that gain too long and the next too short, so both are put to 24 hours (1 Jan 2027: one lost day ended a follow that ran at 150,000 views a day). The first gain, of a few hours, stays as it is."""
    out = []; hour = lambda x: dt.date.fromisoformat(str(x[0])).toordinal() * 24 + int((at or {})[x[0]])
    for i, (a, b) in enumerate(zip(days, days[1:])):
        g = int(b[1]) - int(a[1]); h = hour(b) - hour(a) if a[0] in (at or {}) and b[0] in (at or {}) else 24
        out.append(int(g * 24 / h) if h > 30 or i and 0 < h < 18 else g)
    return out


def _day(fid, count, now):
    """One day of the follow: the count of this UTC day is kept (none read = nothing is written); a gain under half of the best ends it, so does day seven."""
    d = _state(fid)
    if not d or d.get("ended"): return
    today = now.date()
    late = (today - dt.date.fromisoformat(d["began"])).days
    days = d.get("days") or []
    if late < DAYS and (count is None or any(x[0] == today.isoformat() for x in days)): return
    if late < DAYS: days = days + [[today.isoformat(), int(count)]]; d["at"] = {**(d.get("at") or {}), today.isoformat(): now.hour}
    g = _gains(days, d.get("at"))
    d.update(days=days, best=max(g) if g else None, ended=late >= DAYS - 1 or bool(g and (g[-1] <= 0 or g[-1] * 2 < max(g))))
    _keep(fid, d, now)
    if d["ended"] and not _tell(fid, d, now) and late < DAYS + 3: _keep(fid, dict(d, ended=False), now)      # YouTube gave no answer: asked again, at most three days more


def public(vid):
    """Is the film still public? Only YouTube's own "public" counts: private, gone or not answered = no."""
    from whatifs import publish as PUB
    try: return PUB.yt_status(str(vid or "")) == "public"
    except Exception as e: log(f"follow7: YouTube did not say whether a film is public: {scrub(e)[:120]}", "WARN"); return False


def _tell(fid, d, now):
    """The one plain card when the follow ends: the views it brought, how many Shorts, which story comes next. False = YouTube gave no answer."""
    from whatifs import comicfilm as CF, longlearn as LL, notify as NT, publish as PUB, scenecut as SC
    try:
        row = LL.films().get(str(fid)) or {}
        try: seen = PUB.yt_status(str(row.get("yt_id") or ""))
        except Exception as e: log(f"follow7: YouTube did not say whether a film is public: {scrub(e)[:120]}", "WARN"); return False
        if seen is None: return False
        if seen != "public": log(f"follow7: {fid} is not public any more: no card", "INFO", str(fid)); return True
        days = d.get("days") or []
        brought = int(days[-1][1]) - int(days[0][1]) if days else 0
        title = str(row.get("title") or fid)
        nxt = next((t for _f, t, _p in CF.coming(fid, now) if t), "") or next((str(x.get("title")) for _r, x in CF.ideas()), "none yet")
        more = extra(fid) if SC.on() and row.get("format") == "comic" else 0      # none is ever cut else
        text = f"The long film '{title}' was followed for {len(days)} day(s) and brought {brought:,} views; {shorts(fid)} Short(s) are cut from it so far, {more} extra earned; the next story is {nxt}."
        NT.send("plan_turn", text, (), tier="week", dedupe_key=f"follow7|{fid}")
    except Exception as e: log(f"follow7 card of {fid} was not sent: {scrub(e)}", "WARN", str(fid))
    return True


def tick(vids, views, now=None):
    """The tick (breakout.monitor): every long film longlearn has marked as a hit or that stands at its line of views gets its day."""
    if not on(): return []
    from whatifs import breakout as B, comicfilm as CF, longlearn as LL
    now = now or now_utc()
    mine = {str(k): str(r.get("yt_id")) for k, r in LL.films().items() if r.get("yt_id")}
    marked = {str(_load(r).get("hit") or "") for r in _rows(CF.IDEA)}
    seen = {str(r.get("id")): _load(r) for r in _rows(KIND)}
    films = sorted(f for f, y in mine.items() if (not seen[f].get("ended") if f in seen else f in marked or int((views or {}).get(y) or 0) >= LL.PUSHED))
    views = dict(views or {})
    missing = [mine[f] for f in films if mine[f] not in views]      # the monitor reads only the newest videos: a followed film is read here (1 unit per 50)
    if missing:
        try: views.update(B._views(missing))
        except Exception as e: log(f"the followed films' views were not read: {scrub(e)[:120]}", "WARN")      # no count today: nothing is written
    for fid in films:
        if fid not in seen:
            _keep(fid, {"began": now.date().isoformat(), "days": [], "best": None, "ended": False}, now)
            try: _first_idea(fid, now)
            except Exception as e: log(f"follow7: no idea was put first for {fid}: {scrub(e)[:120]}", "WARN", fid)
        _day(fid, views.get(mine[fid]), now)
    return films


def extra(fid):
    """How many upright Shorts MORE than limit() this film may have: one for each followed day after the first whose gain was at least half the best gain."""
    d = _state(fid) if on() else {}
    best = d.get("best") or 0
    return sum(1 for g in _gains(d.get("days") or [], d.get("at"))[:DAYS - 1] if g > 0 and g * 2 >= best)


def shorts(fid):
    """How many Shorts are cut from a film."""
    from whatifs import scenecut as SC
    return sum(1 for x in SC._state(str(fid))["made"] if not x.get("failed"))
