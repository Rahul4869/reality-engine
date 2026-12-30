"""A paid order stands in the tab Orders_Out at its highest price before it leaves, until its answer is on the books; a film stands there too while it is made. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, threading, time, uuid
import requests
from whatifs import core
from whatifs.core import JOB, S, cost, iso, log, now_utc, parse_iso, paid_by, scrub, store

TAB = "Orders_Out"
FROM_INR = 4.0       # an order that can cost less is not written down: what a dying machine can hide of it is less than the writing is worth
NEAR_INR = 1500.0    # below this the month is nearly empty: what other jobs hold is read, and read again after our own row stands
FILM = "a film"      # the item of a film that is being made; every other item is one order
BLIP_S = 5.0         # the wait before the Sheet is asked once more to write that an order leaves
FILM_H, DEAD_H = 6.5, 1.0      # no job lives longer than six hours; no order is waited for longer than half an hour

_mine, _done, _late, _now, _lock = set(), [], set(), threading.local(), threading.Lock()
_seen = {"inr": 0.0, "at": 0.0, "unread": 0}

def forget():
    """A new job begins (the tests' word for another machine)."""
    _mine.clear(); _done.clear(); _late.clear(); _seen.update(inr=0.0, at=0.0, unread=0); _now.cid = None

HELD = "held"        # the state of an order that is written down and has not left yet; "out" = it may have left
def _open():
    try: return [r for r in store().rows(TAB) if r.get("state") in ("out", HELD)]
    except Exception: _seen["unread"] += 1; return []

def _age_h(r, now): t = parse_iso(r.get("ts")); return (now - t).total_seconds() / 3600 if t else 0.0
def _inr(r):
    v = core.rupees(core.plain_money(r.get("inr") or ""))
    if v is None: _seen["unread"] += 1; return 0.0
    return v

def others_inr(again=False):
    """What other jobs hold now: their orders at the highest price, and of a film that is being made what it has not paid yet (an order of it that is out is part of that). Read at most once a minute; `again` = now."""
    with _lock:
        if not again and time.time() - _seen["at"] < 60: return _seen["inr"]
    by, _live = held()
    with _lock: _seen.update(inr=round(sum(by.values()), 2), at=time.time()); return _seen["inr"]

def open_pics():
    """Open half-price picture orders on Text_Batches, as order rows with their own bounds."""
    try:
        from whatifs import sellers as SL
        return SL.pic_order_rows()
    except Exception:
        _seen["unread"] += 1; return []      # unread is never "nothing": nothing is bought until it can be read


def held(ref=""):
    """({a film: what other jobs hold for it}, the films a living job is making). ref = the film that asks: what a dead job of its own held is nobody's any more, the orders it left out still count."""
    _seen["unread"] = 0; now = now_utc(); rows = [r for r in _open() if r.get("cid") not in _mine]; by = {}; live = set()
    for r in rows:
        if r.get("item") != FILM: by[str(r.get("episode_id"))] = by.get(str(r.get("episode_id")), 0.0) + _inr(r)
    for r in open_pics():
        if r.get("cid") in _mine: continue
        by[str(r.get("episode_id"))] = by.get(str(r.get("episode_id")), 0.0) + _inr(r)
    for r in rows:
        ep = str(r.get("episode_id"))
        if r.get("item") != FILM or _age_h(r, now) > FILM_H or ep == ref: continue
        live.add(ep); paid = sum(_inr(c) for c in core.safe_rows("Cost_Log") if str(c.get("episode_id")).split("|")[0] == ep and c.get("basis") != "summary" and str(c.get("ts") or "") >= str(r.get("ts")))
        by[ep] = max(by.get(ep, 0.0), _inr(r) - paid)
    return by, live

def write(inr, item, provider, ep=None, state="out"):
    """Our row, before anything is sent; state HELD only for a buyer that says itself when its order leaves (sent). "" when the Sheet could not take it: the order goes out as it did before there was this book."""
    cid = uuid.uuid4().hex[:16]; _mine.add(cid)
    try: store().append(TAB, [{"cid": cid, "ts": iso(), "episode_id": ep or JOB["episode"], "item": item or "an order", "provider": provider, "inr": round(float(inr), 2), "number": "", "state": state, "job": paid_by()}])
    except Exception as e: log(f"an order of up to Rs {inr:.0f} could not be written down before it left: {scrub(e)[:120]}", "WARN"); return ""
    return cid

def now_is(cid, held=False): _now.cid, _now.held = cid, held
def sent():
    """The order of this thread leaves now: from here on its job may die and it is booked (settle). When this could not be written, the number it gets says the same."""
    if not getattr(_now, "cid", None) or not getattr(_now, "held", False): return
    _now.held = False
    for last in (False, True):      # a Google picture has no number: when neither try is written, the next writing of the book takes the mark along (_tell)
        try: _tell({_now.cid: {"state": "out"}}); return
        except Exception as e: why = scrub(e)[:120]
        if not last: time.sleep(BLIP_S)
    with _lock: _late.add(_now.cid)
    log(f"it was not written down that an order leaves: {why}", "WARN")
def _tell(changes):
    """One writing of the book, with the marks that an earlier one could not write."""
    with _lock: late = {c: {"state": "out"} for c in _late}
    store().update_many(TAB, "cid", {c: {**late.get(c, {}), **changes.get(c, {})} for c in {**late, **changes}})
    with _lock: _late.difference_update(late)
def mine():
    """The id of this thread's order: its charge stands in the ledger under it, so that settle knows it is paid. "" = it was not written down."""
    return getattr(_now, "cid", None) or ""
def about(what=None, home=None):
    """What this thread orders now: what() is asked when the number has come, and stands behind the order's number (#), so that the job after a dead one knows what was on its way (storypics._on_its_way). home = takes its file the moment it is here (landed)."""
    _now.what, _now.home = what, home
def landed(data):
    """The file of this thread's order is here: it is kept before the books are written, which can wait a minute for the Sheet. A job killed in between is booked by its order (settle)."""
    if not (home := getattr(_now, "home", None)): return
    try: home(data)
    except Exception as e: log(f"what was just bought was not kept at once: {scrub(e)[:120]}", "WARN")
def number(url):
    """The seller took the order of this thread and named the address at which it is asked how it stands: written down before the wait."""
    cid = getattr(_now, "cid", None)
    if not cid or not isinstance(url, str): return
    if (what := getattr(_now, "what", None)) and (what := what()): url += "#" + what
    try: _tell({cid: {"number": url}})
    except Exception as e: log(f"an order's number was not written down: {scrub(e)[:120]}", "WARN")

def back(cid, state="back"):
    """The order is answered (or the film is over): its row is closed with the next writing of the costs, AFTER them - so its money is counted in one of the two books at every moment."""
    if cid:
        with _lock: _done.append((cid, state))

def close():
    """core.flush_costs calls this when the cost rows stand."""
    with _lock: todo = list(_done); _done.clear()
    if not todo: return
    try: _tell({c: {"state": s} for c, s in todo})
    except Exception as e:
        print("the orders' book was not closed:", scrub(e))
        with _lock: _done[:0] = todo

core.COSTS_STAND.append(close); core.UNREAD.append(lambda: _seen.get("unread", 0))

class Numbered:
    """requests, but the seller's answer to an order is read for the order's number (samplekinds.call takes it as `http`)."""
    def __getattr__(self, k): return getattr(requests, k)
    def post(self, *a, **k):
        sent(); r = requests.post(*a, **k)
        try: number(r.json().get("status_url"))
        except Exception: pass
        return r

def _refused(url):
    """True only when the seller itself says that the order failed: nothing is billed. Anything else, no answer too = it may be billed."""
    from whatifs import media as MD
    url = url.split("#")[0]
    if not url.startswith(MD.FAL): return False
    try: r = requests.get(url, headers=MD.FH(), timeout=30); return r.status_code < 300 and r.json().get("status") in ("FAILED", "ERROR")
    except Exception: return False

def brought(url):
    """The clip of an order whose job died while it waited: paid, and kept by fal under the order's number. b"" = it is not there."""
    from whatifs import media as MD, samplekinds as SK
    url = url.split("#")[0]
    try:
        ask = lambda u: requests.get(u, headers=MD.FH(), timeout=60).json()
        return SK._fetch(ask(url.rsplit("/status", 1)[0])["video"]["url"], requests) or b"" if url.startswith(MD.FAL) and ask(url).get("status") == "COMPLETED" else b""
    except Exception as e: log(f"a clip that was paid by a dead job could not be fetched: {scrub(e)[:120]}", "WARN"); return b""

def unbooked_inr(films, booked):
    """What the orders of these films' dead jobs may have cost and settle has not booked yet; booked = the ids of the orders whose charge stands."""
    return (sum(_inr(r) for r in _open() if r.get("item") != FILM and str(r.get("episode_id")).split("|")[0] in films and r.get("cid") not in _mine and r.get("cid") not in booked and (r.get("state") != HELD or str(r.get("number") or "")))
            + sum(_inr(r) for r in open_pics() if str(r.get("episode_id")).split("|")[0] in films and r.get("cid") not in _mine and r.get("cid") not in booked))

def settle(now=None):
    """Every tick: an order whose job died while it waited is booked at its highest price, once, unless the seller says that it failed or it never left; a dead job's film holds nothing any more. Returns how many rows were closed."""
    now = now or now_utc(); n = 0; paid = None
    for r in _open():
        film = r.get("item") == FILM
        if r.get("cid") in _mine or _age_h(r, now) <= (FILM_H if film else DEAD_H): continue
        if paid is None: paid = {str(c.get("cid")) for c in core.safe_rows("Cost_Log") if c.get("cid")}      # a job killed between its charge and the closing of its order had paid it twice in the books (25 Dec 2026)
        word = "over" if film else "back" if r["cid"] in paid else "never sent" if r.get("state") == HELD and not str(r.get("number") or "") else "not billed" if _refused(str(r.get("number") or "")) else "booked"
        if word == "booked":
            cost(str(r.get("item")), str(r.get("provider")), 1, _inr(r) / S("USD_INR", float), r.get("episode_id"), basis="unsettled", cid=r["cid"])
            core.flush_costs()
            if not any(c.get("cid") == r["cid"] for c in store().rows("Cost_Log")): break
            paid.add(r["cid"])
            log(f"an order of a job that died while it waited may have been billed: booked at its highest price, Rs {_inr(r):.0f}", "WARN", r.get("episode_id"))
        if not store().update(TAB, "cid", r["cid"], {"state": word}): continue
        n += 1
    return n
