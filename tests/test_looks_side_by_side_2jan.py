"""THE LOOKS OF A PAINTED FILM WAIT SIDE BY SIDE (2 Jan 2027). Of film one's 33 page looks four were answered at half price: two refusals in a row sent thirteen to the normal price, and the job's last twenty minutes most of the
others, for its pages were looked at one after the other. Here that night is played again on a clock that runs fast: the real waits, refusals and pages in hand; Google is invented, no key and no network."""
import threading, time

import pytest

from tests import duet_outage_kit as K
from whatifs import core, filmjudge as FJ, governor as G, models as M, paintbuy as PB, shorts2 as SH, sidebyside as SB

X = 600.0                                                                  # so many seconds of the film's night go by in one of ours
TONIGHT = [178, 191, 148, 214, 62, 204, 99, 54]                            # the half-price answers our bills know, in seconds
LONG = [60, 900, 300, 120, 600, 180, 420, 240]                             # Google's own "1 to 15 minutes"
NORMAL = [47, 53, 79, 54, 43, 42, 40, 24, 27, 58, 57, 48]


@pytest.fixture
def night(monkeypatch):
    K.real(monkeypatch, M, FJ); known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known)); monkeypatch.setattr(M, "discover_models", lambda **k: dict(known)); monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setenv("GEMINI_KEY", "k-test"); core.set_setting("FLEX_LOOKS_ON", "TRUE"); sleep = time.sleep; K.waits(monkeypatch)
    def go(pages=33, most=SB.MOST, roomy=True, late=TONIGHT, refuse=(1, 2, 13), begins=31, buy=35, ep="SCNIGHT"):
        """-> {half, full, minutes: how long the pages took, waited: the minutes a look was out}"""
        t0 = time.monotonic(); clock = lambda: begins * 60 + (time.monotonic() - t0) * X; c = {"flex": 0, "full": 0, "ok": 0, "most": 0}; lock = threading.Lock(); M._REFUSED.clear()
        monkeypatch.setattr(M, "_flex_now", clock); monkeypatch.setattr(M, "_flex_join", lambda t, wait: t.join(wait / X)); monkeypatch.setattr(SH, "time_left_min", lambda: SH.SHORT_JOB_MIN - clock() / 60)
        def net(method, url, kw):
            flex = (kw.get("json") or {}).get("serviceTier") == "flex"
            with lock: k = "flex" if flex else "full"; c[k] += 1; n = c[k]
            if flex and n in refuse: sleep(75 / X); return K.Resp(503, {"error": "busy"})
            sleep((late[n % len(late)] if flex else NORMAL[n % len(NORMAL)]) / X)
            return K.Resp(200, {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}, "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 7860, "candidatesTokenCount": 1000, "thoughtsTokenCount": 4226, "serviceTier": "flex" if flex else "standard"}})
        K.install(monkeypatch, net); got = []; hands = set()
        if roomy: M.flex_roomy(ep)
        def page(k):
            hands.add(threading.get_ident()); assert len(hands) == 1, "two hands on the film's paper"; hands.discard(threading.get_ident()); sleep(buy / X)
            a = PB._ask(None, "You measure.", f"page {k}", [("image/png", "AA%d" % k)], ep); got.append((k, a))
        with SB.Crew(most) as crew:
            for k in range(pages): crew.do(lambda k=k: page(k)); c["most"] = max(c["most"], crew.out)
        end = clock(); stop = time.monotonic() + 3
        while time.monotonic() < stop and any(t.name.startswith("gemini-flex-") for t in threading.enumerate()): sleep(.01)
        core.flush_costs(); rows = [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]; half = [r for r in rows if r["basis"] == "measured_flex"]
        assert sorted(k for k, _a in got) == list(range(pages)) and all(a == {"ok": True} for _k, a in got)
        out = {"half": len(half), "full": len(rows) - len(half), "minutes": round((end - begins * 60) / 60, 1), "waited": round(M._REFUSED.get(("flex_film", ep), {}).get("used", 0) / 60, 1), "inr": round(sum(float(r["inr"]) for r in rows), 1), "rows": rows, "asked": c}
        print("NIGHT", {k: v for k, v in out.items() if k not in ("rows",)}); return out
    yield go
    M._REFUSED.clear()


def test_the_night_of_film_one_as_it_was_and_as_it_is_now(night):
    was = night(most=1, roomy=False, ep="SCWAS"); now = night(ep="SCNOW")
    assert was["half"] <= 8 and now["half"] > was["half"] and now["minutes"] < was["minutes"] and now["inr"] < was["inr"]
    assert now["half"] + now["full"] == 33 and now["asked"]["most"] <= SB.MOST      # one bill a look


def test_without_a_refusal_most_looks_go_at_half_price_inside_the_job(night):
    now = night(refuse=()); assert now["half"] >= 28 and now["minutes"] + 31 <= SH.SHORT_JOB_MIN - SH.MAKE_MIN + 2


def test_an_answer_that_comes_late_is_paid_once_though_many_are_out(night, monkeypatch):
    monkeypatch.setattr(M, "FLEX_WAIT_S", 5 * 60); got = night(pages=12, late=LONG, refuse=(), begins=5)
    assert len(got["rows"]) == got["asked"]["flex"] + got["asked"]["full"] and len({r["cid"] for r in got["rows"]}) == len(got["rows"]) and not [r for r in got["rows"] if r["basis"] == "timeout_unread"]      # each request one row, a late one at its true price


def test_waits_side_by_side_count_once_by_the_clock_and_a_film_near_its_hour_keeps_its_fifteen_minutes(monkeypatch):
    t = [0.0]; monkeypatch.setattr(M, "_flex_now", lambda: t[0]); monkeypatch.setattr(SH, "time_left_min", lambda: None); hour = [None]; monkeypatch.setattr(M, "_slot_h", lambda ep: hour[0]); M._REFUSED.clear()
    assert [M._flex_wait("A") for _ in range(4)] == [900.0] * 4; t[0] = 300; assert M._flex_wait("A") == 600; [M._flex_back("A") for _ in range(5)]; t[0] = 4000; assert M._flex_wait("A") == 600      # five minutes were waited, not twenty-five
    M.flex_roomy("B"); assert M._flex_wait("B") == M.FLEX_WAIT_S; M._flex_back("B"); t[0] += 1
    hour[0] = 29.0; M.flex_roomy("C"); assert M._flex_wait("C") == M.FLEX_FILM_S; hour[0] = 31.0; M.flex_roomy("D"); assert M._flex_wait("D") == M.FLEX_WAIT_S; M._REFUSED.clear()


# ------------------------------------------------------------------ one hand at a time
def test_pages_are_taken_up_in_their_order_and_an_error_waits_for_the_others(monkeypatch):
    log = []; gate = threading.Event()
    def page(k, boom=False):
        log.append(f"buy{k}")
        with SB.apart(): gate.wait(5)
        if boom: raise ValueError("lost")
        log.append(f"kept{k}")
    with pytest.raises(ValueError):
        with SB.Crew(4) as crew:
            for k in range(3): crew.do(lambda k=k: page(k, k == 0))
            assert log == ["buy0", "buy1", "buy2"] and SB.looks_out() == 3; gate.set(); crew.all_home()
    assert sorted(log[3:]) == ["kept1", "kept2"] and SB.looks_out() == 0


def test_a_visit_that_ends_in_an_error_still_hears_what_it_paid_for():
    kept = []
    def page():
        with SB.apart(): time.sleep(.05)
        kept.append(1)
    with pytest.raises(KeyError):
        with SB.Crew(3) as crew: crew.do(page); crew.do(page); raise KeyError("the visit")
    assert kept == [1, 1]
