"""Job 67 part 7 (25 Dec 2026): a new dollar rate changes nothing of what is left. Each Cost_Log row keeps its own dollars (column usd, the last of the tab); the balances at fal,
Google and Claude are added up in dollars, the month's own sum and its ceiling stay the rupees that were booked. An old row without dollars counts at 117 when the day's rate was read
since (DOLLAR_READ), else at the typed USD_INR. Rs 0. Offline."""
import datetime as dt, json
import pytest, time_machine
from tests.test_v12_drift import _FakeKV
from whatifs import core, dash as D, governor as G, unwatched as UNW
from whatifs.org import finance as FIN
from tests.test_comicfilm import road

NOW = dt.datetime(2027, 1, 15, 6, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def books(setting):
    for k, v in (("USD_INR", "117"), ("DOLLAR_READ", ""), ("STRATEGY_ON", "TRUE"), ("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 100, "from": "2027-01-01", "until": "2027-01-31"}])),
                 ("FAL_FUNDED_USD", "200"), ("GEMINI_FUNDED_USD", "300"), ("ANTHROPIC_FUNDED_USD", "30"), ("ANTHROPIC_FUNDED_AT", "2027-01-02T00:00:00Z|30"),
                 ("GOOGLE_CREDIT_MONTH_INR", "2340"), ("GOOGLE_CREDIT_PROVEN_AT", "2027-01-03T00:00:00Z"), ("GOOGLE_CREDIT_PAUSED", ""), ("GOOGLE_CREDIT_MONTHS", "")):
        setting(k, v)
    with time_machine.travel(NOW, tick=False): yield


def again():
    core.flush_costs(); core.refresh_spend(); FIN.forget()


def rate(setting, v):
    setting("USD_INR", str(v)); again()


def pay():
    """USD 50 at fal, 40 at Google and 10 at Claude, all at Rs 117 a dollar."""
    core.cost("clip", "fal", 1, 50.0); core.cost("gemini", "google", 1, 40.0); core.cost("claude", "anthropic", 1, 10.0); again()


def balances():
    return {"fal": round(G._balance("fal"), 6), "google": round(G.gemini_left_usd(), 6), "claude": round(G._balance("anthropic"), 6)}


def rupees(): return round(core.month_spend(), 2), round(G.own_spend_inr(), 2), round(G.cap_inr(), 2)


def test_each_cost_row_keeps_its_dollars_in_the_last_column_of_the_tab():
    assert core.TABS["Cost_Log"][-1] == "usd"
    core.cost("clip", "fal", 1, 0.42); core.flush_costs()
    (r,) = core.store().rows("Cost_Log"); assert float(r["usd"]) == pytest.approx(0.42) and float(r["inr"]) == pytest.approx(49.14)


def test_a_new_rate_leaves_all_three_balances_the_same_dollars_and_the_month_the_same_rupees(setting):
    pay(); was, inr = balances(), rupees()
    assert was == {"fal": 150.0, "google": 280.0, "claude": pytest.approx(120.0)}, "fal 200-50; Google 300-40+20 the Ultra credit paid; Claude 30-10+10 the free line paid +90 left on it"
    assert inr[0] == 11700.0
    for r in (125.5, 104):
        rate(setting, r)
        assert balances() == pytest.approx(was), f"at Rs {r} a dollar nobody paid anything"
        assert rupees() == inr, f"at Rs {r} the month's own rupees and its ceiling are the rupees booked"
        assert core.lifetime_spend_usd("fal") == pytest.approx(50) and core.lifetime_spend_usd("google") == pytest.approx(40) and core.lifetime_spend_usd("anthropic") == pytest.approx(10)
        c = FIN.credit(); assert c["left_inr"] == pytest.approx(90 * r) and c["spent_inr"] == pytest.approx(10 * r) and c["covered_month"] == pytest.approx(1170)
        assert G.claude_credit_paid_usd() == pytest.approx(10) and FIN.google_credit_paid_usd() == pytest.approx(20)


def test_a_paid_row_not_yet_written_counts_its_dollars_too(setting):
    core.cost("clip", "fal", 1, 50.0); setting("USD_INR", "125.5")
    assert core.lifetime_spend_usd("fal") == pytest.approx(50)


def test_a_row_without_dollars_counts_at_the_typed_rate_until_a_days_rate_was_read_and_at_117_since(setting):
    old = {"ts": "2027-01-10T06:00:00Z", "episode_id": "E1", "item": "clip", "provider": "fal", "units": 1, "inr": 5850, "basis": "measured", "cid": "old1"}
    core.store().append("Cost_Log", [old]); setting("USD_INR", "125"); again()
    assert core.lifetime_spend_usd("fal") == pytest.approx(5850 / 125), "nobody read a rate: the typed figure is the one it was booked with"
    setting("DOLLAR_READ", "2027-01-12|92.2000|125|read"); again()
    assert core.lifetime_spend_usd("fal") == pytest.approx(50), "the rate moves by itself since: an old row was booked at 117"
    setting("DOLLAR_READ", "2027-01-09|92.2000|125|read"); again()
    assert core.lifetime_spend_usd("fal") == pytest.approx(5850 / 125), "read before the row was booked: the rate it was booked with is the cell's"
    assert core.month_spend("fal") == 5850.0


def test_a_restored_sheet_gets_its_rows_back_with_their_dollars_and_an_old_copy_is_still_read(monkeypatch, setting):
    kv = _FakeKV({}); monkeypatch.setattr(D, "_kv", lambda: kv)
    setting("SPEND_MARK_AT", ""); backup = json.dumps(core.store().d)
    pay(); was = balances(); UNW.keep_spend("tick")
    assert all(len(v) == 6 for v in json.loads(kv.d[UNW.MARK])["rows"].values()), "the copy outside the Sheet carries the dollars"
    core.store().d = json.loads(backup); core.store().save(); core._settings_cache = None
    for k, v in (("USD_INR", "117"), ("SPEND_MARK_AT", "")): setting(k, v)
    UNW.check_spend("tick"); rate(setting, 125.5)
    assert balances() == pytest.approx(was) and core.month_spend() == 11700.0
    m = json.loads(kv.d[UNW.MARK]); m["rows"] = {k: v[:5] for k, v in m["rows"].items()}; kv.d[UNW.MARK] = json.dumps(m)      # a copy made before the dollars were kept
    core.store().d = json.loads(backup); core.store().save(); core._settings_cache = None
    for k, v in (("USD_INR", "117"), ("SPEND_MARK_AT", "")): setting(k, v)
    UNW.check_spend("tick"); again()
    assert core.month_spend() == 11700.0 and core.lifetime_spend_usd("fal") == pytest.approx(50)


def test_last_months_google_credit_stays_the_dollars_it_paid(setting):
    core.store().append("Cost_Log", [{"ts": "2026-12-20T06:00:00Z", "episode_id": "E0", "item": "gemini", "provider": "google", "units": 1, "inr": 1170, "usd": 10, "basis": "measured", "cid": "dec"}])
    setting("GOOGLE_CREDIT_MONTHS", "2026-12=1170"); setting("GOOGLE_CREDIT_MONTH_INR", "0"); again()
    for r in (117, 125.5, 104):
        rate(setting, r); assert FIN.google_credit_paid_usd() == pytest.approx(10) and G.gemini_left_usd() == pytest.approx(300), f"at Rs {r}"


def _dollar_row(cid, provider, inr, ep="EP1", **more):
    return {"ts": "2027-01-15T07:00:00Z", "episode_id": ep, "item": "clip", "provider": provider,
            "units": 1, "inr": inr, "basis": "measured", "cid": cid, **more}


def test_google_credit_reads_own_old_and_broken_dollars_once(setting):
    setting("GOOGLE_CREDIT_MONTH_INR", "924"); setting("GEMINI_FUNDED_USD", "300")
    setting("USD_INR", "125"); setting("DOLLAR_READ", "2027-01-15|92.2000|125|read")
    core.store().append("Cost_Log", [_dollar_row("g1", "google", 117, usd=2), _dollar_row("g2", "google", 117),
                                      _dollar_row("g3", "google", 117, usd="#REF!")])
    again()
    assert core.lifetime_spend_usd("google") == pytest.approx(4.0)
    assert core.month_spend("google") == 351.0 and core.unread_costs() == 0
    assert FIN.google_cover(NOW) == 351.0 and FIN.google_credit_paid_usd(NOW) == pytest.approx(4.0)
    assert G.gemini_left_usd() == pytest.approx(300.0) and G.remaining_inr() > 0


def test_write_ahead_on_credit_reads_own_old_and_broken_dollars_once(road, setting):
    from whatifs import comicfilm as CF
    setting("COMIC_ON", "FALSE"); setting("CREDIT_TRUE_ZERO_OK", "TRUE"); setting("CREDIT_WIDE_ON", "TRUE")
    core.store().append("Cost_Log", [_dollar_row("w1", "anthropic", 117, ep="CRD-story-old", usd=2),
                                      _dollar_row("w2", "anthropic", 117), _dollar_row("w3", "anthropic", 117, ep="CRD-story-old2", usd="#REF!")])
    again()
    before = core.lifetime_spend_usd("anthropic")
    got = CF.write_ahead(NOW)
    assert got["written"] == 1 and any(d.get("step") == "ready" for _r, d in CF.papers()), got
    again()
    assert before == pytest.approx(4.0) and core.lifetime_spend_usd("anthropic") == pytest.approx(4.2)
    assert core.month_spend("anthropic") == pytest.approx(374.4)
    assert core.unread_costs() == 0 and G.remaining_inr() > 0 and len(core.store().rows("Cost_Log")) == 4


def test_a_spoiled_dollar_column_does_not_stop_a_job_or_count_a_row_twice(monkeypatch, setting):
    from tests.test_sheet_spoiled_26dec import FakeGoogleSheet
    sh = FakeGoogleSheet(); monkeypatch.setattr(core, "_store", sh); core._settings_cache = None
    core._base["v"] = None; core._cost_buf.clear(); core._session.clear(); FIN.forget()
    for k, v in (("USD_INR", "125"), ("DOLLAR_READ", "2027-01-15|92.2000|125|read"), ("SPEND_MARK_AT", ""), ("STRATEGY_ON", "TRUE")):
        setting(k, v)
    kv = _FakeKV({}); monkeypatch.setattr(D, "_kv", lambda: kv)
    huge = "9" * 500
    core.store().append("Cost_Log", [_dollar_row("s1", "fal", 234, usd=2), _dollar_row("s2", "fal", 117),
                                      _dollar_row("s3", "fal", 117, usd="#REF!"), _dollar_row("s4", "fal", 117, usd=huge)])
    core._base["v"] = None; FIN.forget()
    UNW.keep_spend("tick"); UNW.check_spend("tick")
    assert core.unread_costs() == 0 and G.remaining_inr() > 0
    assert core.month_spend("fal") == 585.0 and core.lifetime_spend_usd("fal") == pytest.approx(5.0)
    paid = UNW._paid("2027-01"); assert paid["s1"][5] == 2.0 and paid["s2"][5] == paid["s3"][5] == paid["s4"][5] == ""
    hdr = sh.v["Cost_Log"][0]; idx = hdr.index("usd"); hdr.pop(idx)
    for row in sh.v["Cost_Log"][1:]:
        if len(row) > idx: row.pop(idx)
    sh._forget(""); core._base["v"] = None; FIN.forget()
    UNW.keep_spend("tick"); UNW.check_spend("tick")
    assert core.unread_costs() == 0 and G.remaining_inr() > 0
    assert core.month_spend("fal") == 585.0 and core.lifetime_spend_usd("fal") == pytest.approx(5.0)
    paid = UNW._paid("2027-01"); assert all(v[5] == "" for v in paid.values()) and len(paid) == 4


def test_same_monthly_rupees_with_or_without_usd(setting):
    rows = [_dollar_row("r1", "fal", 5850, ep="E1"), _dollar_row("r2", "google", 1170, ep="E2"),
            _dollar_row("r3", "anthropic", 2340, ep="E3")]
    def month():
        return (round(core.month_spend(), 2), round(G.own_spend_inr(), 2), round(G.cap_inr(), 2), round(G.month_room_inr(), 2),
                round(G.production_room_inr(), 2), round(FIN.credit()["covered_month"], 2), round(FIN.google_cover(NOW), 2))
    core.store().append("Cost_Log", rows); again(); had = month()
    assert core.lifetime_spend_usd("fal") == pytest.approx(50) and core.lifetime_spend_usd("google") == pytest.approx(10) and core.lifetime_spend_usd("anthropic") == pytest.approx(20)
    with_more = [{**r, "usd": u} for r, u in zip(rows, (60, 9, 30))]
    core.store().replace("Cost_Log", with_more); again()
    assert month() == had
    assert core.lifetime_spend_usd("fal") == pytest.approx(60) and core.lifetime_spend_usd("google") == pytest.approx(9) and core.lifetime_spend_usd("anthropic") == pytest.approx(30)


@pytest.mark.parametrize("written", [False, True])
def test_a_row_that_takes_its_true_price_takes_its_true_dollars_too(written):
    """The seam of jobs 67 and 68: core.cost_restate changed the rupees only, and the seller's balance kept the guess for ever."""
    b = core.lifetime_spend_usd("google"); core.cost("gemini_pro", "google", 1, 0.40, "E1"); cid = core.COST_LAST.cid
    if written: core.flush_costs()
    assert core.cost_restate(cid, 0.05); core.flush_costs(); core.refresh_spend()
    assert core.lifetime_spend_usd("google") - b == pytest.approx(0.05, abs=1e-6)
