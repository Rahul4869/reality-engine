"""The dated duties: a duty is a row with a clock on tab Duties, never a sentence in a guide (v12 B10 step 11; issue 159). See docs/CURRENT/SYSTEM.md."""
# Seven days before a row's day ONE message goes to him (what to do and where to look); when the day passes undone it goes again, urgent. A row that
# names `cells` closes by itself when every named cell has changed since the message; every other row closes by his tap "Done" (notify.answer).
from __future__ import annotations
import datetime as dt, json, os, re
from whatifs.core import S, log, store, iso, now_utc, parse_iso, scrub

TAB = "Duties"
AHEAD_DAYS = 7                                                   # the message goes this many days before the day
EVENTS = ("setup", "first_e_ticket", "first_weekly")             # the only three events a row may wait for (`after:<event>+<days or the name of a cell>`)
_AFTER = re.compile(r"^after:([a-z_]+)\+(\w+)$")
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed", "duties.json")

def on(): return S("DUTIES_ON", bool)

def _utc(now): return now if now is not None else now_utc()
def _day(s):
    """A row's day as a date, or None when its `date` is not a day (an `after:` row has none until its event happened)."""
    s = str(s or "").strip()
    try: return dt.date.fromisoformat(s) if _DAY.match(s) else None
    except ValueError: return None
def _cells(row): return [c.strip() for c in str(row.get("cells") or "").split(",") if c.strip()]
def _val(c):
    try: return str(S(c))
    except Exception: return None
# The last rows, order 10 (23 Dec 2026): a duty a program can do is never told to him, not even late (a row of the seed with "by"). Each answers with the words of its proof, or "" = not yet.
def _machine_price(st, now):
    good = _day(str(S("MACHINE_PRICE_READ") or "").partition("|")[0])
    return f"GitHub's price page was read on {good}" if good and (now.date() - good).days <= 35 else ""
def _first_build(st, now):
    """The first change the organisation built itself that is in main and not taken back (tab Tickets, class E; execute._verify_build reads its tests and sends a revert when they are red) has stood
    STOOD_DAYS days, and of the last 100 finished runs on main the newest of every job is not red."""
    from whatifs.manage import _gh
    at = {}
    for r in st.rows("Lever_Changes"):
        if r.get("action") == "merged": at[r.get("ticket_id")] = parse_iso(r.get("ts"))
    t = next((r for r in sorted(st.rows("Tickets"), key=lambda r: str(r.get("created"))) if r.get("lever_class") == "E" and r.get("state") == "verified" and at.get(r.get("id"))), None)
    if t is None or now - at[t["id"]] < dt.timedelta(days=STOOD_DAYS): return ""
    last = {}
    for r in sorted(_gh("/actions/runs?branch=main&status=completed&per_page=100")["workflow_runs"], key=lambda r: str(r.get("created_at"))): last[r["name"]] = r.get("conclusion")
    return f"change #{t['pr']} stood {STOOD_DAYS} days with green jobs" if last and "failure" not in last.values() else ""
STOOD_DAYS, PROGRAMS = 7, {"machine_price": _machine_price, "first_build": _first_build}
def _programs():
    with open(SEED, encoding="utf-8") as f: return {r["what"]: PROGRAMS[r["by"]] for r in json.load(f) if r.get("by")}
def _snapshot(cells): return json.dumps({c: _val(c) for c in cells}, sort_keys=True)
def _key(kind, row): return f"{kind}|{row['date']}|{row['what']}"

def _event_day(st, ev):
    """The day an event first happened, from the Sheet's own rows: `first_e_ticket` = `created` of the first Tickets row of lever class E;
    `first_weekly` = `started` of the first Sessions row of D2 with trigger weekly. `setup` is dated by `seed` when it writes the row."""
    if ev == "first_e_ticket": tab, col, ok = "Tickets", "created", lambda r: str(r.get("lever_class")) == "E"
    elif ev == "first_weekly": tab, col, ok = "Sessions", "started", lambda r: str(r.get("dept")) == "D2" and str(r.get("trigger")) == "weekly"
    else: return None
    ts = sorted(t for t in (parse_iso(r.get(col)) for r in st.rows(tab) if ok(r)) if t)
    return ts[0].date() if ts else None

def _plus(spec):
    """The `+<days or the name of a cell>` of an `after:` date, as a number of days (None when it cannot be read)."""
    try: return int(spec) if spec.isdigit() else int(float(S(spec)))
    except Exception: return None

def seed(st=None, now=None):
    """Adds the provider-wide rows of seed/duties.json that tab Duties does not hold yet (by their `what`; a row closed and re-dated by `every` counts as held).
    `after:setup+N` is dated here, the day it is seeded. Returns how many rows were added."""
    st = st or store(); today = _utc(now).date(); have = {r.get("what") for r in st.rows(TAB)}; add = []
    with open(SEED, encoding="utf-8") as f: seed_rows = json.load(f)
    for r in seed_rows:
        if r["what"] in have: continue
        d = str(r.get("date") or ""); m = _AFTER.match(d)
        if m and m.group(1) == "setup" and _plus(m.group(2)) is not None: d = (today + dt.timedelta(days=_plus(m.group(2)))).isoformat()
        add.append({"date": d, "what": r["what"], "where": r.get("where", ""), "cells": r.get("cells", ""), "done": "", "told": "", "late": "", "was": "", "every": str(r.get("every", ""))})
    if add: st.append(TAB, add)
    return len(add)

def due(now=None, days=14, st=None):
    """The rows not done whose day is inside `days` from today (a day already passed counts), oldest first. A row whose `date` still starts with
    `after:` has no day and is never due; it is listed by `waiting`."""
    st = st or store(); today = _utc(now).date(); out = []
    for r in st.rows(TAB):
        if str(r.get("done") or "").strip(): continue
        d = _day(r.get("date"))
        if d is not None and d <= today + dt.timedelta(days=days): out.append(r)
    return sorted(out, key=lambda r: str(r["date"]))

def waiting(st=None):
    """(event, row) of every row not done whose day waits for an event."""
    out = []
    for r in (st or store()).rows(TAB):
        m = _AFTER.match(str(r.get("date") or "").strip())
        if m and not str(r.get("done") or "").strip(): out.append((m.group(1), r))
    return out

def _resolve(st):
    """The first time an event's row exists, the row's `date` becomes the real day (event day + days): dated once, never moved after."""
    n = 0
    for ev, r in waiting(st):
        day, plus = _event_day(st, ev), _AFTER.match(str(r["date"]).strip()).group(2)
        add = _plus(plus)
        if day is None or add is None: continue
        if st.update_where(TAB, {"date": r["date"], "what": r["what"]}, {"date": (day + dt.timedelta(days=add)).isoformat()}): n += 1
    return n

def _close(st, date, what, now, how):
    """Writes `done` once (a closed row is never edited again); a row with `every` gets ONE new row dated the closing day + `every`; the
    messages of the duty still open on his list are closed. Returns True when this call closed it."""
    row = next((r for r in st.rows(TAB) if r.get("date") == date and r.get("what") == what), None)
    if row is None or str(row.get("done") or "").strip(): return False
    t = iso(now)
    if not st.update_where(TAB, {"date": date, "what": what, "done": ""}, {"done": t + (f" ({how})" if how else "")}): return False
    every = str(row.get("every") or "").strip()
    if every.isdigit() and int(every) > 0:
        nxt = (now.date() + dt.timedelta(days=int(every))).isoformat()
        st.append(TAB, [{"date": nxt, "what": what, "where": row.get("where", ""), "cells": row.get("cells", ""), "done": "", "told": "", "late": "", "was": "", "every": every}])
    for kind in ("duty", "duty_late"):
        st.update_where("Owner_Actions", {"dedupe_key": f"{kind}|{date}|{what}", "status": "OPEN"}, {"status": "ANSWERED", "answered_at": t, "answer": "closed", "channel": "clock"})
    return True

def _text(r, late):
    where = f" Where: {r['where']}." if str(r.get("where") or "").strip() else ""
    if late: return f"LATE - a duty of yours was due on {r['date']} and is not done: {r['what']}.{where} Tap Done when it is done."
    return f"A duty of yours falls due on {r['date']}: {r['what']}.{where} Tap Done when it is done."

def sweep(now=None, st=None):
    """The tick's step (one a tick). (1) a row whose event has happened gets its real day; (2) a duty not done whose day is within 7 days is told
    to him ONCE (`told` and `was` written in the same update); (3) one whose named cells ALL differ from `was` is closed by code; (4) one whose day
    passed undone is told again, urgent, ONCE (`late`). With DUTIES_ON FALSE nothing is written or sent. Returns how many messages were sent."""
    if not on(): return 0
    st = st or store(); now = _utc(now); today = now.date(); sent = 0
    from whatifs import notify as NT
    _resolve(st); mine = _programs()
    for r in due(now, AHEAD_DAYS, st):
        if r["what"] in mine:
            try: how = mine[r["what"]](st, now)
            except Exception as e: how = ""; log(f"a duty the program does was not looked at: {scrub(e)[:120]}", "WARN")
            if how: _close(st, r["date"], r["what"], now, f"by the program: {how}")
            continue
        cells, d = _cells(r), _day(r["date"])
        try: was = json.loads(r.get("was") or "{}")
        except ValueError: was = {}
        cur = {c: _val(c) for c in cells}                               # a cell that cannot be read never closes a duty (RULING_B10D)
        if cells and was and None not in cur.values() and all(was.get(c) not in (None, "") for c in cells) and all(cur[c] != was.get(c) for c in cells):
            _close(st, r["date"], r["what"], now, "by code: the cells changed"); continue
        if d < today and not str(r.get("late") or "").strip():
            late_id = NT.send("duty", _text(r, True), buttons=[("Done", "DONE")], tier="now", default="stays on your list until you tap Done", urgent=True, dedupe_key=_key("duty_late", r)); sent += 1
            for o in (NT.open_rows() if late_id else []):                # JOB 19 (12, job 16 C6): the late card REPLACES the first - one duty, one card; a Done
                if o.get("kind") == "duty" and o.get("dedupe_key") == _key("duty", r) and o.get("id") != late_id:      # on the first reaches the late one (notify.answer)
                    st.update("Owner_Actions", "id", o["id"], {"status": "ANSWERED", "answered_at": iso(now), "answer": "cleared"})
            st.update_where(TAB, {"date": r["date"], "what": r["what"]}, dict({"late": iso(now)}, **({} if str(r.get("told") or "").strip() else {"told": iso(now), "was": _snapshot(cells)})))
        elif d >= today and not str(r.get("told") or "").strip():
            NT.send("duty", _text(r, False), buttons=[("Done", "DONE")], tier="week", default="stays on your list until you tap Done", dedupe_key=_key("duty", r)); sent += 1
            st.update_where(TAB, {"date": r["date"], "what": r["what"]}, {"told": iso(now), "was": _snapshot(cells)})
    return sent

def _do(row, choice):
    """His tap on a duty message (through notify.answer): Done closes the row on tab Duties."""
    parts = str(row.get("dedupe_key") or "").split("|", 2)
    if len(parts) != 3 or parts[0] not in ("duty", "duty_late"): return "recorded"
    if str(choice).strip().upper() != "DONE": return "recorded"
    return "Done - noted" if _close(store(), parts[1], parts[2], now_utc(), "his tap") else "that duty was already closed"

def register():
    from whatifs import notify as NT
    NT.register("duty", on_answer=_do)
