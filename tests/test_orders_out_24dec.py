"""24 Dec 2026, an outside reader's faults 6 and 7: an order whose machine dies before the answer comes is on the books already, and two jobs near the month's end never take the same last rupees."""
import datetime as dt
import pytest, requests
from tests import duet_outage_kit as K
from whatifs import core, governor as G, outbook as OB, samplekinds as SK, sellers as SL, storyrun as SR

CLIP = "clip_heygen_768_5s"; RATE = lambda: core.S("USD_INR", float); DEAR = lambda: round(SL.usd(CLIP) * RATE(), 2)
QUEUE = {"request_id": "r1", "status_url": SK.FAL + "x/requests/r1/status", "response_url": SK.FAL + "x/requests/r1"}

@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    OB.forget(); G._OUT["inr"] = 0.0; yield; OB.forget(); G._OUT["inr"] = 0.0

@pytest.fixture
def shop(monkeypatch):
    """The sellers' real road; `say(status)` is what fal answers when it is asked how the order stands."""
    K.real(monkeypatch, SL); monkeypatch.setenv("FAL_KEY", "k-test"); monkeypatch.setattr(G, "_left_ok", lambda p: True); K.waits(monkeypatch, clock=True); seen = {"status": "COMPLETED", "rows": []}
    def answer(m, u, kw):
        seen["rows"].append((m, [dict(r) for r in core.store().rows(OB.TAB)]))
        if m == "POST": return K.Resp(200, QUEUE)
        if u.endswith("/status"): return K.Resp(200, {"status": seen["status"]}) if isinstance(seen["status"], str) else seen["status"]
        return K.Resp(200, {"video": {"url": "https://files.example.test/a.mp4"}}) if u.endswith("r1") else K.Resp(200, "film")
    seen["net"] = K.install(monkeypatch, answer); return seen

def cap(monkeypatch, left):
    """The month with this much left as the books say it."""
    was = core.month_spend(); monkeypatch.setattr(G, "own_spend_inr", lambda now=None: core.month_spend() - was); monkeypatch.setattr(G, "cap_inr", lambda *a: left); monkeypatch.setattr(G, "production_room_inr", lambda: G.remaining_inr())
def clip(tmp_path, ep="SHOO1"): return SL.buy(CLIP, "he turns", ep, str(tmp_path / "c.mp4"), start=(b"x", "image/png"))
def out(): return [r for r in core.store().rows(OB.TAB) if r["state"] == "out"]
def elsewhere(inr, ep, item="clip", hours=0.0, number=""):
    """A row another job wrote."""
    core.store().append(OB.TAB, [{"cid": f"o{len(core.store().rows(OB.TAB))}", "ts": core.iso(core.now_utc() - dt.timedelta(hours=hours)), "episode_id": ep, "item": item, "provider": "fal", "inr": inr, "number": number, "state": "out"}])

def test_the_order_stands_in_the_books_before_it_leaves_with_its_number_and_goes_when_it_is_paid(shop, monkeypatch, tmp_path):
    cap(monkeypatch, 9000); clip(tmp_path); m, rows = shop["rows"][0]
    assert m == "POST" and [(r["state"], float(r["inr"]), r["episode_id"], r["provider"], r["number"]) for r in rows] == [("out", DEAR(), "SHOO1", "fal", "")]
    assert shop["rows"][1][1][0]["number"] == QUEUE["status_url"]                                  # known before the wait
    core.flush_costs(); assert out() == [] and [float(r["inr"]) for r in K.cost_rows("fal")] == [DEAR()]

def test_an_order_a_seller_refused_leaves_nothing_behind(shop, monkeypatch, tmp_path):
    cap(monkeypatch, 9000); shop["net"].answer = lambda m, u, kw: K.Resp(422, "no")
    with pytest.raises(RuntimeError, match="nothing billed"): clip(tmp_path)
    core.flush_costs(); assert out() == [] and K.cost_rows("fal") == []

@pytest.mark.parametrize("status,billed", [("COMPLETED", True), ("IN_PROGRESS", True), ("FAILED", False), (K.Resp(404, "gone"), True)])
def test_the_next_job_settles_the_order_of_a_machine_that_died(shop, monkeypatch, tmp_path, status, billed):
    cap(monkeypatch, 9000); real = shop["net"].answer
    def dies(m, u, kw):
        if m == "GET": raise KeyboardInterrupt()                                                   # GitHub stops the job while it waits
        return real(m, u, kw)
    shop["net"].answer = dies
    with pytest.raises(KeyboardInterrupt): clip(tmp_path)
    core.flush_costs(); assert len(out()) == 1 and K.cost_rows("fal") == []
    OB.forget(); shop["net"].answer = real; shop["status"] = status; assert OB.settle() == 0 and len(out()) == 1      # it may still be waited for by a job that lives
    core.store().update(OB.TAB, "cid", out()[0]["cid"], {"ts": core.iso(core.now_utc() - dt.timedelta(hours=2))})
    for _ in "12": OB.settle()
    assert out() == [] and [(float(r["inr"]), r["basis"], r["episode_id"]) for r in K.cost_rows("fal")] == ([(DEAR(), "unsettled", "SHOO1")] if billed else [])
    assert not any(m == "POST" for m, _u in shop["net"].calls[1:]), "nothing is ordered a second time"

def test_near_the_months_end_the_orders_of_other_jobs_count(shop, monkeypatch, tmp_path):
    cap(monkeypatch, DEAR() * 1.5); elsewhere(DEAR(), "SHOO9")
    with pytest.raises(G.NoRoom): clip(tmp_path)
    assert shop["net"].calls == [] and len(out()) == 1
    core.store().update(OB.TAB, "cid", out()[0]["cid"], {"state": "back"}); OB.forget(); clip(tmp_path)

def test_two_jobs_that_ask_in_the_same_second_never_both_send(shop, monkeypatch, tmp_path):
    cap(monkeypatch, DEAR() * 1.5); st = core.store(); real = type(st).append; hit = []
    def append(self, tab, rows):
        real(self, tab, rows)
        if tab == OB.TAB and not hit: hit.append(1); elsewhere(DEAR(), "SHOO9")                       # the other job writes in the moment between our question and our order
    monkeypatch.setattr(type(st), "append", append)
    with pytest.raises(G.NoRoom): clip(tmp_path)
    core.flush_costs(); assert shop["net"].calls == [] and [r["episode_id"] for r in out()] == ["SHOO9"]

def test_far_from_the_months_end_the_other_jobs_are_not_even_read(shop, monkeypatch, tmp_path):
    cap(monkeypatch, 9000); monkeypatch.setattr(OB, "_open", lambda: pytest.fail("read")); clip(tmp_path)

def test_two_films_and_a_repair_against_a_nearly_empty_month(monkeypatch, setting):
    """Film A holds what it may cost: film B is not begun beside it, a small repair is, a large one is not. What A has paid is not counted twice, and when A is over its rest is free."""
    from whatifs import shorts2 as SH
    cap(monkeypatch, 700); setting("STORY_FILM_MAX_INR", "450"); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (G.remaining_inr() >= est, "")); now = core.now_utc()
    assert G.film_holds("SHA", 400) and G.remaining_inr() == 700                                   # its own money is not in its own way
    OB.forget(); assert G.remaining_inr() == 300 and not SR._pays("SHB", 400, now)[0]; assert not G.film_holds("SHB", 400) and [r["episode_id"] for r in out()] == ["SHA"]
    with G.holding(20.0, item="repair", provider="anthropic"): pass
    with pytest.raises(G.NoRoom), G.holding(301.0, item="repair", provider="anthropic"): pass
    core.flush_costs(); core.cost("clip", "fal", 1, 300 / RATE(), "SHA"); core.flush_costs(); OB.forget(); assert round(G.remaining_inr()) == 300      # 300 paid, 100 still held
    elsewhere(60, "SHA"); OB.forget(); assert round(G.remaining_inr()) == 300                         # an order of A that is out is inside what A holds
    core.store().update_where(OB.TAB, {"episode_id": "SHA", "item": OB.FILM}, {"state": "over"}); core.store().update_where(OB.TAB, {"episode_id": "SHA", "item": "clip"}, {"state": "back"}); OB.forget(); assert round(G.remaining_inr()) == 400

def test_a_films_hold_ends_with_the_film_and_a_dead_jobs_after_its_longest_time(monkeypatch):
    cap(monkeypatch, 700); G.film_holds("SHC", 400); G.film_over(); core.flush_costs(); assert out() == []
    elsewhere(400, "SHD", OB.FILM, hours=5); OB.forget(); assert G.remaining_inr() == 300
    core.store().update(OB.TAB, "episode_id", "SHD", {"ts": core.iso(core.now_utc() - dt.timedelta(hours=7))}); OB.forget(); assert G.remaining_inr() == 700
    OB.settle(); assert out() == [] and K.cost_rows("fal") == [], "a hold of a film is no order: nothing is booked"

def test_a_book_that_cannot_be_written_stops_no_film(shop, monkeypatch, tmp_path):
    cap(monkeypatch, 9000); st = core.store(); real = type(st).append
    def append(self, tab, rows):
        if tab == OB.TAB: raise RuntimeError("Sheets 503")
        real(self, tab, rows)
    monkeypatch.setattr(type(st), "append", append); clip(tmp_path); assert len(K.cost_rows("fal")) == 1
