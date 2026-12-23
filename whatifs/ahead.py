"""Films made ahead (23 Dec 2026, a finished Short waits for its day). See docs/CURRENT/SYSTEM.md."""
# A finished, checked Short whose place in the week is not open yet gets the status READY and stays on Drive: no card, nothing sent. Every tick (sweep) hands the
# oldest one over so that his card ends when its place opens; from there it takes the road of every Short (shorts2._route: his card, the release rule, the judge's
# door). No date is kept: the next place is worked out from what is out and on its way, so a hit, a pause or a lost film moves the line by itself.
import datetime as dt, math
from whatifs.core import log, now_utc, parse_iso, iso, scrub, store, S

READY = "READY (waits for its day)"
HANDED = "handed_over"      # the door's ledger: when a Short that waited was handed over - its age counts from then (aged)
STUCK_H = 24                # a Short this long past the end of its card and still not out no longer keeps the next one back


def on(): return S("AHEAD_ON", bool)


def limit(now=None):
    """How many finished Shorts may wait: AHEAD_SHORTS_CREDIT while a line of the Claude credit is open with money above its floor, else AHEAD_SHORTS."""
    from whatifs.org import finance as FIN
    try: rich = any(l["open"] and l["left_inr"] > S("CREDIT_FLOOR_INR", float) for l in FIN.line_state(now or now_utc()))
    except Exception as e: log(f"films ahead: the Claude credit was not read ({scrub(e)[:100]})", "WARN"); rich = False
    return max(0, S("AHEAD_SHORTS_CREDIT", int) if rich else S("AHEAD_SHORTS", int))


def _rows():
    from whatifs import shorts2 as SH
    return [r for r in SH._rows() if not SH._followup(r)]


def stock():
    """The Shorts in line, the oldest first."""
    return sorted((r for r in _rows() if r.get("status") == READY), key=lambda r: str(r.get("made") or ""))


def _outs(rows):
    """When each planned Short that is out went public (the ladder's clock; without it, when it was made)."""
    from whatifs import ladder as LAD
    at = LAD.posted_at(); ts = [parse_iso(at.get(r.get("id")) or r.get("made")) for r in rows if str(r.get("yt_id") or "").strip() or r.get("status") == "POSTED"]
    return sorted(t for t in ts if t)


def _coming(rows, now):
    """When each planned Short that was handed over and is not out yet is expected out: the end of its card (no card on record: his hours from the hand-over), at the soonest now."""
    from whatifs import publicdoor as DOOR
    ends = {str(m.get("episode_id")): parse_iso(m.get("expires_at")) for m in store().rows("Owner_Actions") if m.get("kind") == "special_ready"}; out = []
    for r in rows:
        s = str(r.get("status") or "")
        if str(r.get("yt_id") or "").strip() or not (s in ("AWAITING_APPROVAL", "APPROVED", DOOR.NO_VERDICT) or s.startswith("UPLOAD_WAITING")): continue
        t = ends.get(str(r.get("id"))) or (parse_iso(aged(r).get("made")) or now) + _lead()
        if now - t < dt.timedelta(hours=STUCK_H): out.append(max(t, now))
    return sorted(out)


def _left_h(now, frm):
    """The hours from `frm` to the end of now's month."""
    return ((now.replace(day=1) + dt.timedelta(days=32)).replace(day=1, hour=0, minute=0, second=0, microsecond=0) - frm).total_seconds() / 3600


def _payable(now, count):
    """How many planned Shorts can still be made this month: its count less those made, never more than the money pays (governor.split)."""
    from whatifs import shorts2 as SH, governor as G
    made = SH.made_this_month(now); left = max(0, count - made)
    if left and S("SPLIT_ON", bool): sp = G.split(now); left = min(left, max(sp["more"], sp["fit"] - made))
    return left


def place(now=None):
    """When the next place opens for a Short in line. What is ready and what can still be made this month is spread evenly over the days left, so no silence follows a busy week, a hit or a month
    whose money ends early; never closer than gap_h and SHORTS_PER_WEEK in 7 days (the push's rate while it runs), unless the month's count needs it."""
    from whatifs import shorts2 as SH, push as PU, makeup as MU
    now = now or now_utc(); rows = _rows(); times = _outs(rows) + _coming(rows, now)
    if not times: return now
    mk = now.strftime("%Y-%m"); per_w, _m, g = PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), max(1, S("SHORTS_PER_MONTH", int))); apart = min(float(x) for x in (SH.gap_h(), g) if x is not None)
    count = MU.month_count(mk, now); left = _left_h(now, max(now, times[-1])); need = 0 if left <= 0 else min(len(stock()) + _payable(now, count), count - sum(t.strftime("%Y-%m") == mk for t in times))
    if MU.on() and need > 0 and need * 168 / per_w > left: return max(now, times[-1] + dt.timedelta(hours=max(float(MU.OWED_GAP_MIN_H), left / (need + 1))))
    t = times[-1] + dt.timedelta(hours=max(apart, left / (need + 1)) if need > 0 else apart); week = [x for x in times if t - x < dt.timedelta(days=7)]
    return max(now, t, week[-per_w] + dt.timedelta(days=7) if len(week) >= per_w else now)


def _lead():
    """The hours his card stands before a Short goes out."""
    from whatifs import shorts2 as SH
    return dt.timedelta(hours=S("SHORT_EYE_WAIT_H", float) if SH._eye() else 0)


def keep(rec, now=None):
    """A checked Short was made (shorts2._hand_over): its place is not open yet, or others wait before it -> it joins the line; returns what changed on its record, {} = it is handed over now.
    A hit's follow-up and the trial Short never wait here."""
    from whatifs import shorts2 as SH
    now = now or now_utc()
    if not on() or SH._followup(rec) or str(rec.get("follow_of") or "").strip() or rec.get("id") in SH._TRIAL or not (stock() or place(now) - _lead() > now): return {}
    upd = {"status": READY, "checks": "pass"}; store().update("Specials", "id", rec["id"], upd)
    log(f"Short {rec['id']} is finished and waits for its day", episode=rec["id"]); return upd


def sweep(now=None):
    """Every tick: the oldest Short in line (one the film judge passed goes before one it has not seen) is handed over when its place opens within his card's hours. Nothing in his pause."""
    from whatifs import shorts2 as SH, stranger as STRG, publicdoor as DOOR
    from whatifs.manage import paused
    now = now or now_utc(); done = []
    if paused(): return done
    while len(done) < 3:
        line = stock()
        if not line or place(now) - _lead() > now: break
        r = next((x for x in line if DOOR.verdict(x["id"])[0] == "pass"), line[0]); ep = r["id"]
        try:
            seen = STRG.seen([x for x in store().rows("Feature_Ledger") if x.get("episode_id") == ep and x.get("stage") == "short_file"])
            DOOR._put(ep, HANDED, "handed", {"at": iso(now)})
            SH._route(r, str(r.get("title") or ""), [l for l in str(r.get("script") or "").split("\n") if l.strip()], None, None, sum(1 for x in SH._rows() if x.get("id") != ep and not SH._unmade(x) and not SH._kept(x)), now, seen)
        except Exception as e: log(f"Short {ep}: its day has come, but it could not be handed over ({scrub(e)[:160]}); tried again at the next tick", "WARN", ep); break
        done.append(ep)
    return done


def aged(rec):
    """The record with its age counted from the day it was handed over: a Short that waited in line is not an old one."""
    from whatifs import publicdoor as DOOR
    rs = DOOR._rows(rec.get("id"), HANDED); at = DOOR._ev(rs[-1]).get("at") if rs else ""
    return dict(rec, made=at) if at else rec


# ------------------------------------------------------------------ making ahead
def room(now=None):
    """How many more finished Shorts may wait (those with him or on their way count too); None = films are not made ahead."""
    if not on(): return None
    now = now or now_utc(); return limit(now) - len(stock()) - len(_coming(_rows(), now))


def door(now, made, need):
    """(why not, make one ahead) for shorts2.cadence: `need` planned Shorts are left this month, `made` = when the planned ones were made. While the line
    has room one more a day is made than the month asks for (never more than OWED_DAY_MAX)."""
    from whatifs import makeup as MU
    from whatifs.notify import IST
    if S("HIT_DAILY_ON", bool) and need <= min(S("PUSH_WINNER_DAYS", int), MU._ist_days_left(now)): return "", False      # the month's last places are kept for a hit's follow-ups, one a day: from here the month's own pace
    n = room(now) if need > 0 else None
    if n is None: return "", False
    most = min(MU.OWED_DAY_MAX, int(need / max(1, MU._ist_days_left(now))) + 1)
    if n + most - 1 <= 0: k = len(stock()) + len(_coming(_rows(), now)); return f"{k} finished Short{'s wait for their' if k != 1 else ' waits for its'} day", False      # a month that needs two a day has a longer line: one film with him never stops the next
    today = sum(t.astimezone(IST).date() == now.astimezone(IST).date() for t in made)
    return (f"{today} made today: {'one a day is' if most == 1 else f'{most} a day are'} made ahead", False) if today >= most else ("", True)


def words(now=None):
    """The one line the dashboard shows ('' = none waits)."""
    from whatifs.notify import IST
    n = len(stock())
    if not n: return ""
    d = place(now).astimezone(IST)
    return f"{n} finished Short{'s wait for their' if n != 1 else ' waits for its'} day; the next goes out about {d:%a} {d.day} {d:%B}."
