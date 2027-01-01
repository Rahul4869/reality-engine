"""An order of fal's is held and booked at its ceiling; it takes the sum on fal's own bill for exactly that request, and nothing else ever moves it (whatifs/falbill.py)."""
import datetime as dt, types
import pytest
from whatifs import core, falbill as FB, flowplan as FP, outbook as OB, paintpage as PG, realprice as RP
from whatifs.core import S

NOW = dt.datetime(2027, 1, 3, 12, tzinfo=dt.timezone.utc)
AT = lambda n: f"https://queue.fal.run/some/painter/requests/{n}/status"


@pytest.fixture
def books(monkeypatch, setting):
    """Two answered orders, one still out, one of another seller; fal's bill is what `bill.say` answers."""
    import requests
    assert str(S("FAL_TRUE_BILL_ON", str)) == "FALSE"; setting("FAL_TRUE_BILL_ON", "TRUE")      # as the code stands the key may not read the bill
    monkeypatch.setenv("FAL_KEY", "not-a-key"); st = core.store()
    for t in (OB.TAB, "Cost_Log"): st.replace(t, []) if hasattr(st, "replace") else None
    def order(cid, n, state="back", prov="fal", hours=2, film="F1", inr=13.0, item="image", ep=None):
        ts = core.iso(NOW - dt.timedelta(hours=hours))
        st.append(OB.TAB, [{"cid": cid, "ts": ts, "episode_id": film, "item": item, "provider": prov, "inr": inr, "number": AT(n) if n else "", "state": state, "job": "j"}])
        if state == "back": st.append("Cost_Log", [{"ts": ts, "episode_id": film, "item": item, "provider": prov, "units": 1, "inr": inr, "basis": "", "cid": cid, "usd": round(inr / S("USD_INR", float), 6)}])
    asked = []; bill = types.SimpleNamespace(order=order, asked=asked, say=lambda ids: (200, {"billing_events": [], "has_more": False, "next_cursor": None}))
    def get(url, params=None, headers=None, timeout=0):
        asked.append(params["request_id"].split(",")); code, j = bill.say(asked[-1]); return types.SimpleNamespace(status_code=code, json=lambda: j)
    monkeypatch.setattr(requests, "get", get); RP.CACHE.clear(); return bill


row = lambda cid: next(r for r in core.store().rows("Cost_Log") if r.get("cid") == cid)
events = lambda **k: (200, {"billing_events": [{"request_id": n, "cost_total": v} for n, v in k.items()], "has_more": False, "next_cursor": None})


def test_only_the_order_the_bill_names_takes_its_sum(books):
    books.order("a", "r1"); books.order("b", "r2"); books.order("c", "r3", state="out"); books.order("d", "", prov="google")
    books.say = lambda ids: events(r1=0.055, stranger=9.0)
    assert FB.settle(NOW) == 1 and sorted(books.asked[0]) == ["r1", "r2"]      # the one that is still out is not asked for
    assert row("a")["basis"] == "billed" and float(row("a")["usd"]) == pytest.approx(0.055) and float(row("a")["inr"]) == pytest.approx(0.055 * S("USD_INR", float), abs=0.01) and float(row("a")["est_inr"]) == 13.0
    assert float(row("b")["inr"]) == 13.0 and row("b")["basis"] == ""
    FB.settle(NOW); assert books.asked[-1] == ["r2"]      # what has its bill is never asked again


@pytest.mark.parametrize("answer", [(500, {}), (200, {}), (200, {"billing_events": [{"request_id": "r1"}]}), (200, {"billing_events": [{"request_id": "r1", "cost_total": None}]}), (200, {"billing_events": [{"request_id": "r1", "cost_total": 0}]}),
                                    (200, {"billing_events": [{"request_id": "r1", "cost_total": "0.01"}]}), (200, {"billing_events": [{"request_id": "r1", "cost_total": 0.01}], "has_more": True, "next_cursor": "x"})])
def test_no_bill_no_change(books, answer):
    books.order("a", "r1"); books.say = lambda ids: answer
    assert FB.settle(NOW) == 0 and float(row("a")["inr"]) == 13.0 and row("a")["basis"] == ""


def test_a_key_that_may_not_read_the_bill_is_told_once_a_day_and_every_ceiling_stays(books, capsys):
    books.order("a", "r1"); books.say = lambda ids: (403, {})
    assert FB.settle(NOW) == 0 and FB.settle(NOW) == 0 and len(books.asked) == 1 and float(row("a")["inr"]) == 13.0
    t = capsys.readouterr().out; assert t.count("is not read") == 1 and "not-a-key" not in t
    FB.settle(NOW + dt.timedelta(days=1)); assert len(books.asked) == 2


def test_off_or_without_a_key_nobody_is_asked(books, setting, monkeypatch):
    books.order("a", "r1"); setting("FAL_TRUE_BILL_ON", "FALSE"); assert FB.settle(NOW) == 0 and not books.asked
    setting("FAL_TRUE_BILL_ON", "TRUE"); monkeypatch.delenv("FAL_KEY"); assert FB.settle(NOW) == 0 and not books.asked


def test_the_plan_goes_by_the_bills_of_three_films_and_the_money_doors_never_do(books, monkeypatch, setting):
    setting("PAINT_SHEET_KIND", "pic_gpt_wide")      # 2 Jan 2027: what fal billed is a share of the pages fal paints, never of Google's (paintbuy.part)
    monkeypatch.setattr(RP, "_now", lambda: NOW); most, door = FP.pages_inr(100, 1.0, True), FP.pages_inr(100)
    assert most == door
    for i, film in enumerate(("F1", "F2", "F3")):
        RP.CACHE.clear(); assert FB.share() == 1.0      # two films tell nothing yet
        books.order(f"c{i}", f"r{i}", film=film)
        core.cost_restate(f"c{i}", 0.5 * 13.0 / S("USD_INR", float), basis="billed", est_inr=13.0)
    RP.CACHE.clear(); assert FB.share() == pytest.approx(0.5, abs=0.01) and FP.pages_inr(100, 1.0, True) < door and FP.pages_inr(100) == door
    books.order("dear", "r9", film="F3"); books.order("dear2", "r8", film="F3"); [core.cost_restate(c, 1.0, basis="billed", est_inr=13.0) for c in ("dear", "dear2")]
    RP.CACHE.clear(); assert FB.share() <= 1.0
