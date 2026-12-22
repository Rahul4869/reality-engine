"""MENDS 22 Dec, point 2 (WALK_22DEC C1): THE CARRY ENDS. A month takes over only the Shorts of the month before that its OWN money pays beside its own
count; the rest is written off in one line, once - a debt never travels from month to month, and no card asks money for it. While his push runs the
month's number is his (December 18, January 23 or 27): an old debt never lifts it. Fake mode, no keys, nothing is bought."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G, makeup as MU, push as PU, shorts2 as SH
from tests.test_m_p1_owed import T, iso, his_plan, _his_december      # noqa: F401
from tests.test_p1_share import month      # noqa: F401 - his Sheet of 18 Dec, form D alone, a planted clock
from tests.test_tools_partb_money import _real_clock_after      # noqa: F401 - the planted clock is put back after each test

JAN, FEB, MAR = T("2027-01-01 02:00"), T("2027-02-01 02:00"), T("2027-03-01 02:00")


def _made(mk, n):
    core.store().append("Specials", [{"kind": "short", "id": f"M{mk}-{i}", "ts": iso(T(f"{mk}-{i + 1:02d} 06:00")), "status": "POSTED", "made": iso(T(f"{mk}-{i + 1:02d} 06:40"))} for i in range(n)])

def _lines(): return [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "carry"]
def _asks(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == MU.OWED_KIND]

def _pays(monkeypatch, n):
    """The month's own money pays n Shorts in all."""
    monkeypatch.setattr(G, "month_fit", lambda nl, ns, extra_inr=0.0, now=None: {"fits": ns <= n, "free_inr": 100.0 * (n - ns)})

def _push_over(): core.set_setting("PUSH_ON", "FALSE")


def test_januarys_number_is_his_whatever_december_left(his_plan):
    """December owes 16 of its 18, and January's money would hold them all: January still counts 23, says so in ONE line and asks for no money."""
    _his_december(); assert MU.short_left_over("2026-12") == 16
    assert MU.turn(JAN)[0] == 0 and MU.carried("2027-01")[0] == 0 and MU.month_count("2027-01", JAN) == 23
    MU.turn(JAN); MU.turn(T("2027-01-09 02:00"))
    assert _lines() == ["December made 16 Shorts fewer than its count. January keeps its own number, so they are written off: nothing is owed. Nothing to do."] and _asks() == []


@pytest.mark.parametrize("mk,when,count", [("2026-12", "2026-12-27 12:00", 18), ("2027-01", "2027-01-09 12:00", 23)])
def test_a_carry_already_in_the_cell_lifts_no_number_of_his(his_plan, mk, when, count):
    core.set_setting("MAKEUP_CARRY", f"{mk}:7:0")
    assert MU.month_count(mk, T(when)) == count and MU.short_terms(T(when), 5, count, 0)[1] == count


def test_the_27_he_earned_is_27_too(his_plan):
    core.set_setting("MAKEUP_CARRY", "2027-01:7:0")
    core.store().append("Feature_Ledger", [{"ts": iso(JAN), "episode_id": PU.JAN_EP, "stage": PU.JAN_STAGE, "feature": PU.JAN_FEATURE, "status": "27", "evidence": json.dumps({"count": 27}), "promise": ""}])
    assert MU.month_count("2027-01", T("2027-01-09 12:00")) == 27


def test_february_takes_over_only_what_its_own_money_pays_and_writes_the_rest_off_once(his_plan, monkeypatch):
    _push_over(); _made("2027-01", 3); _pays(monkeypatch, 16)                                # January's 12 are 9 short; February's money pays 4 beside its own 12
    assert MU.turn(FEB)[0] == 4 and MU.month_count("2027-02", FEB) == 16
    MU.turn(FEB)
    assert _lines() == ["January made 9 Shorts fewer than its count. February's money pays 4 of them beside its own; the other 5 are written off: nothing more is owed. Nothing to do."]
    assert _asks() == []


def test_a_debt_does_not_travel_from_month_to_month(his_plan, monkeypatch):
    _push_over(); _made("2027-01", 3); _pays(monkeypatch, 16); MU.turn(FEB)
    _made("2027-02", 14); _pays(monkeypatch, 12)                                            # 2 of February's 16 not made, and March's money pays its own 12 alone
    assert MU.short_left_over("2027-02") == 2 and MU.turn(MAR)[0] == 0 and MU.month_count("2027-03", MAR) == 12
    assert _lines()[-1] == "February made 2 Shorts fewer than its count. March's money pays none of them beside its own, so they are written off: nothing is owed. Nothing to do."
    _made("2027-03", 12); assert MU.short_left_over("2027-03") == 0 and MU.turn(T("2027-04-01 02:00")) == (0, 0) and len(_lines()) == 2      # paid up: nothing is said


def test_money_that_could_not_be_read_writes_nothing_off_and_is_asked_again(his_plan, monkeypatch):
    def boom(*a, **k): raise RuntimeError("the Sheet did not answer")
    _push_over(); _made("2027-01", 9); monkeypatch.setattr(G, "month_fit", boom)
    assert MU.turn(FEB) == (0, 0) and core.S("MAKEUP_CARRY") == "" and _lines() == []
    _pays(monkeypatch, 20); assert MU.turn(FEB)[0] == 3 and core.S("MAKEUP_CARRY").startswith("2027-02:3:")


def test_a_december_short_given_up_in_january_lifts_no_number(his_plan):
    core.set_setting("MAKEUP_CARRY", "2027-01:0:0")
    row = {"kind": "short", "id": "SHX", "ts": iso(T("2026-12-30 06:00")), "made": iso(T("2026-12-30 07:00")), "status": "POSTED"}
    assert MU.lost_late(row, T("2027-01-03 12:00")) is False and core.S("MAKEUP_CARRY") == "2027-01:0:0"


def test_a_january_short_given_up_in_february_is_owed_only_while_februarys_money_pays_it(his_plan, monkeypatch):
    _push_over(); core.set_setting("MAKEUP_CARRY", "2027-02:2:0")
    row = {"kind": "short", "id": "SHX", "ts": iso(T("2027-01-30 06:00")), "made": iso(T("2027-01-30 07:00")), "status": "POSTED"}
    _pays(monkeypatch, 14); assert MU.lost_late(row, T("2027-02-03 12:00")) is False and MU.carried("2027-02")[0] == 2
    _pays(monkeypatch, 15); assert MU.lost_late(row, T("2027-02-03 12:00")) is True and MU.carried("2027-02")[0] == 3


# ------------------------------------------------------------------ on his Sheet, with the real prices
def _after(month, made_jan, cap):
    month.setting("MAKEUP_CARRY", ""); month.setting("SHORTS_PER_MONTH", "12"); month.setting("MONTH_CAP_OVERRIDES", f"2027-02={cap}")
    month.at("2027-01-05 12:00"); month.made(made_jan); month.at("2027-02-01 12:00")
    return MU.turn(month.now)[0]

def test_what_february_takes_over_fits_its_money_at_the_real_prices(month):
    took = _after(month, 4, 13250)
    fit = lambda n: G.month_fit(G.max_long_videos(), n, now=month.now)["fits"]
    assert 0 < took < 19 and fit(12 + took) and not fit(12 + took + 1), took      # 19 of 23 were left; one more would not fit

def test_a_february_of_small_money_takes_over_none(month):
    assert _after(month, 4, 6370) == 0 and "written off" in month.told("carry")[0] and month.told(MU.OWED_KIND) == []


def test_the_waiting_shorts_line_promises_no_month_that_will_not_make_them(month):
    month.setting("MONTH_CAP_OVERRIDES", "2026-12=15203,2027-01=13250"); month.at("2027-01-28 12:00"); month.made(20); month.room(100)
    assert G.opening_tell() and month.told("split") == ["Shorts wait: this month's money no longer pays a moving opening. 3 are left over: February takes over only what its own money pays."]
    month.at("2026-12-30 12:00"); month.room(100); assert G.opening_tell()
    assert month.told("split")[-1].endswith("are left over: January keeps its own number.") and "carried" not in month.told("split")[-1]
