"""WHAT FAL REALLY CHARGED (cell FAL_TRUE_BILL_ON): an order is booked at its ceiling before it leaves and goes down to the sum on fal's own bill for exactly that request. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import math

from whatifs import core
from whatifs.core import S, env, iso, log, now_utc, parse_iso, scrub, set_setting, store

URL = "https://api.fal.ai/v1/models/billing-events"      # https://fal.ai/docs/platform-apis/v1/models/billing-events, read 1 Jan 2027: needs a key that may read billing
BILLED = "billed"            # the basis of a row that carries the seller's own sum
WAIT_H, DAYS, MOST = 0.25, 10, 50      # an order younger than this is not asked for yet; older ones keep their ceiling for good; so many requests a question (fal's own most)
FILMS = 3                    # the plan goes by the bills once so many films have some


def on():
    try: return bool(S("FAL_TRUE_BILL_ON", bool))
    except Exception: return False


def _request(url):
    """The seller's number of an order, out of the address it is asked at (outbook.number): .../requests/<number>/status"""
    a = str(url or "").split("#")[0].split("/requests/")
    return a[1].split("/")[0].strip() if len(a) == 2 else ""


def _open(now):
    """{request number: its row in Cost_Log} of the orders that are answered and still stand at their ceiling."""
    from whatifs import outbook as OB
    asked = {}
    for r in store().rows(OB.TAB):
        t = parse_iso(r.get("ts"))
        if r.get("provider") == "fal" and r.get("item") != OB.FILM and r.get("state") in ("back", "booked") and t and WAIT_H * 3600 <= (now - t).total_seconds() <= DAYS * 86400 and (n := _request(r.get("number"))): asked[str(r.get("cid"))] = n
    return {asked[c]: r for r in store().rows("Cost_Log") if asked and (c := str(r.get("cid") or "")) in asked and r.get("provider") == "fal" and r.get("basis") not in (BILLED, "summary")} if asked else {}


def _bills(numbers, since):
    """{request number: dollars} by fal's own bill, only for those it names with a sum. Raises PermissionError where this key may not read the bill."""
    import requests
    got, cursor = {}, ""
    for _ in range(4):
        r = requests.get(URL, params={"request_id": ",".join(numbers), "start": iso(since), "limit": 1000, **({"cursor": cursor} if cursor else {})}, headers={"Authorization": f"Key {env('FAL_KEY')}"}, timeout=40)
        if r.status_code in (401, 403): raise PermissionError("this key may not read the bill")
        if r.status_code != 200: raise RuntimeError(f"code {r.status_code}")
        j = r.json()
        for e in j.get("billing_events") or []:
            n, v = str(e.get("request_id") or ""), e.get("cost_total")
            if n in numbers and isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0: got[n] = got.get(n, 0.0) + float(v)
        cursor = str(j.get("next_cursor") or "")
        if not (j.get("has_more") and cursor): return got
    return {}      # more pages than so few requests can have: nothing is believed


def settle(now=None):
    """Every tick: each answered fal order whose own bill can be read takes that sum (its ceiling stays beside it, est_inr); no bill, no sum, no right to read = the ceiling stays. Returns how many rows took their true price."""
    now = now or now_utc(); day = now.strftime("%Y-%m-%d")
    if not on() or not env("FAL_KEY") or str(S("FAL_BILL_SAID", str) or "") == f"{day}|no": return 0
    rows = _open(now); done = 0; numbers = list(rows)
    for a in range(0, len(numbers), MOST):
        part = numbers[a:a + MOST]
        try: got = _bills(part, now - dt.timedelta(days=DAYS + 1))
        except PermissionError as e:
            set_setting("FAL_BILL_SAID", f"{day}|no"); log(f"fal's own bill is not read: {e}: every order stays at its ceiling", "WARN"); return done
        except Exception as e: log(f"fal's own bill was not read ({type(e).__name__}: {scrub(e)[:80]}): the orders stay at their ceiling", "WARN"); return done
        for n, usd in got.items():
            r = rows[n]; was = core.row_usd(r)
            if not usd > 0: continue      # a bill of nothing may be one that is not written yet
            if usd > was + 1e-6: log(f"fal charged USD {usd:.4f} for an order that was held at USD {was:.4f}: the books take fal's sum", "WARN", r.get("episode_id") or "")
            if core.cost_restate(str(r["cid"]), usd, basis=BILLED, est_inr=r.get("inr")): done += 1
    if done: log(f"{done} orders of fal's took the sum on its own bill", "INFO")
    return done


GOOGLE_USUAL = 0.0632      # dollars a 2K page with its words and thought: the mean of 19 real ones of 30 December 2026, until the books of these weeks hold some
GOOGLE_ROWS, GOOGLE_LEAST, GOOGLE_2K = 20, 6, 0.05      # so many of Google's last pages say its price, never fewer than so many; a 2K picture alone is 1,680 tokens at 30 dollars a million: a cheaper row is a small picture

def _google_share():
    """The same for a page Google paints: the mean of its last real rows beside the bound it is held at. None = the sheets' painter is another one."""
    from whatifs import core, paintbuy as PB, realprice as RP, samplekinds as SK, sellers as SL
    kind = PB.kind_of(None); k = SK.KINDS.get(kind) or {}
    if k.get("provider") != "google": return None
    half = S("PRICE_BATCH_DISCOUNT", float) or 1.0
    rows = [core.row_usd(r) / (half if r.get("basis") == "measured_batch" else 1.0) for r in sorted(RP._tab_rows(), key=lambda r: str(r.get("ts") or "")) if r.get("item") == "image" and r.get("provider") == "google" and str(r.get("model") or "").startswith(k["model"]) and r.get("basis") not in ("unsettled", "summary", "batch_unread", "no-cost")]
    rows = [x for x in rows if x >= GOOGLE_2K][-GOOGLE_ROWS:]
    return min(1.0, (sum(rows) / len(rows) if len(rows) >= GOOGLE_LEAST else GOOGLE_USUAL) / SL.usd(kind))


def share():
    """What an order costs beside its ceiling, for the PLAN alone: the middle of the real bills of the last films, once FILMS of them have some; 1.0 before that, and never more."""
    if (g := _google_share()) is not None: return g
    if not on(): return 1.0
    from whatifs import realprice as RP
    by, order = {}, []
    for r in sorted(RP._tab_rows(), key=lambda r: str(r.get("ts") or "")):
        if r.get("basis") != BILLED or r.get("item") != "image": continue
        try: x = float(r.get("inr")) / float(r.get("est_inr"))
        except (TypeError, ValueError, ZeroDivisionError): continue
        film = str(r.get("episode_id") or "").split("|")[0]
        if film not in by: order.append(film)
        by.setdefault(film, []).append(x)
    if len(order) < FILMS: return 1.0
    last = sorted(x for f in order[-FILMS:] for x in by[f]); n = len(last)
    return min(1.0, (last[n // 2] + last[(n - 1) // 2]) / 2)


def may_read():
    """One free question for a person who wants to know: (True | False | None, plain words). Nothing is ordered, nothing is written."""
    try: got = _bills(["00000000-0000-0000-0000-000000000000"], now_utc() - dt.timedelta(days=1))
    except PermissionError as e: return False, str(e)
    except Exception as e: return None, f"no answer ({type(e).__name__}: {scrub(e)[:80]})"
    return True, f"this key may read the bill ({len(got)} events of a made-up request)"


if __name__ == "__main__": print(*may_read())
