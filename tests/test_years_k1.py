"""YEARS K1 (22 Dec 2026): the channel's own income is read by itself, once a month, and moves neither the mode nor the plan nor any money.
Offline: YouTube's answers are planted (its page of the report and of the currency parameter was read on 22 Dec 2026)."""
import pytest
from whatifs import core, governor as G
from tests.years_kit import DAYS, make, month_before, T


@pytest.fixture
def year(setting, monkeypatch):
    y = make(setting, monkeypatch); yield y; y.stop()


# ------------------------------------------------------------------ F1: an income row plans nothing
@pytest.mark.parametrize("tapped", [False, True])
@pytest.mark.parametrize("day", DAYS)
def test_an_income_row_moves_no_mode_no_count_and_no_money(year, day, tapped):
    now = year.at(day)
    if tapped: year.tapped()
    before = year.plan(); assert before["mode"] == "standard" and before["n_long"] == 4
    year.earned(month_before(now), 40); assert G.last_month_revenue() == 40
    assert year.plan() == before


def test_a_big_income_does_not_lift_the_cap_either(year):
    now = year.at("2027-07-01"); cap = year.plan()["cap"]; year.earned(month_before(now), 90000); assert year.plan()["cap"] == cap
    year.tapped(); assert year.plan()["cap"] == 13250


def test_his_money_tab_offers_no_mode_that_income_would_switch_on(year):
    """Income moves nothing, so the third mode ('it switches on by itself when revenue arrives') is not offered, and a tap left from an older page says the truth."""
    from whatifs import dash as DS
    year.at("2027-02-01"); assert [m["id"] for m in DS._modes()] == ["lean", "standard"]
    ok, note = DS.route("MODE|growth"); assert ok and G.budget_mode() == "standard" and "switches on by itself" not in note and "Income" in note, note
    core.set_setting("GROWTH_BY_INCOME_ON", "TRUE"); assert [m["id"] for m in DS._modes()] == ["lean", "standard", "growth"]      # the older rule stands behind its cell


def test_a_growth_mode_typed_by_hand_stays_a_growth_mode(year):
    year.at("2027-02-01"); core.set_setting("BUDGET_MODE", "growth"); assert G.budget_mode() == "growth"


# ------------------------------------------------------------------ the income, read by itself
import json
from whatifs import manage as MG, ypp as YPP

class Tube:
    """YouTube Analytics' own answer about money: {month: {kind: (rupees, views)}}; a month it does not hold is an empty answer; refuse = its 403."""
    def __init__(self, mp): self.m, self.days, self.refuse, self.asked = {}, [], False, []; mp.setattr(YPP, "_query", self.q)
    def q(self, start, end, metrics, dims="creatorContentType", currency=None):
        if "estimatedRevenue" not in metrics: return {"rows": []}
        self.asked.append((start, end, metrics, dims, currency))
        if self.refuse: return None
        if dims == "day": return {"rows": [[d, v] for d, v in self.days if start <= d <= end]}
        assert start == end and start.endswith("-01") and dims == "month,creatorContentType" and currency == "INR", (start, end, dims, currency)      # the documented form of a month's request
        return {"rows": [[start[:7], k, inr, views] for k, (inr, views) in (self.m.get(start[:7]) or {}).items()]}

def rev(): return [(r["month"], r["source"], r["inr_received"], r["views"]) for r in core.store().rows("Revenue_Log")]

@pytest.fixture
def tube(monkeypatch): return Tube(monkeypatch)


def test_a_months_income_becomes_one_row_a_kind_and_a_second_day_none(year, tube):
    from whatifs import years as Y
    year.at("2027-07-06"); year.tapped(); before = year.plan(); tube.m = {"2027-06": {"SHORTS": (40.0, 210000)}}
    Y.income_keep(); assert rev() == [("2027-06", "youtube shorts (YouTube's estimate)", "40.00", "210000")]
    Y.income_keep(); assert len(rev()) == 1 and year.plan() == before


def test_nothing_is_asked_before_the_fifth_nor_with_the_cell_off(year, tube, setting):
    from whatifs import years as Y
    tube.m = {"2027-06": {"SHORTS": (40.0, 1)}}
    year.at("2027-07-04"); Y.income_keep(); assert not tube.asked and not rev()
    year.at("2027-07-05"); setting("INCOME_READ_ON", "FALSE"); Y.income_keep(); assert not tube.asked and not rev()


def test_a_refused_or_an_empty_answer_writes_nothing(year, tube):
    from whatifs import years as Y
    year.at("2027-07-06"); tube.refuse = True; Y.income_keep(); assert rev() == [] and tube.asked
    tube.refuse = False; Y.income_keep(); assert rev() == []                                  # an empty answer: not in the Programme, or nothing processed
    tube.m = {"2027-06": {"SHORTS": (0.0, 90000)}}; Y.income_keep(); assert rev() == []       # Rs 0 before any earning month is no income row


def test_a_month_end_correction_corrects_the_row_and_never_doubles_it(year, tube):
    from whatifs import years as Y
    year.at("2027-07-06"); tube.m = {"2027-06": {"SHORTS": (40.0, 210000), "VIDEO_ON_DEMAND": (310.5, 9000)}}; Y.income_keep()
    year.at("2027-07-12"); tube.m["2027-06"]["SHORTS"] = (36.25, 209000); Y.income_keep()
    assert rev() == [("2027-06", "youtube shorts (YouTube's estimate)", "36.25", "209000"), ("2027-06", "youtube long (YouTube's estimate)", "310.50", "9000")]
    assert Y.earned("2027-06") == {"short": 36.25, "long": 310.5, "other": 0.0, "typed": 0.0}


def test_a_row_he_typed_is_never_touched_and_never_doubled(year, tube):
    """His own row for YouTube's money is the payment: ours stands beside it as an estimate that counts for nothing."""
    from whatifs import years as Y
    year.at("2027-07-06"); year.earned("2027-06", 5000, "YouTube payment"); year.earned("2027-06", 900, "affiliate"); tube.m = {"2027-06": {"SHORTS": (4000.0, 210000)}}
    mine = core.store().rows("Revenue_Log")[:2]; Y.income_keep(); rows = core.store().rows("Revenue_Log")
    assert rows[:2] == mine and rows[2]["inr_received"] == "" and "Rs 4,000.00" in rows[2]["note"]
    assert G.last_month_revenue() == 5900 and Y.earned("2027-06")["typed"] == 5900


def test_the_daily_money_check_reads_it(year, tube):
    """The live caller: the learn job's money_check, every day."""
    year.at("2027-07-06"); tube.m = {"2027-06": {"SHORTS": (40.0, 210000)}}; MG.money_check(); assert len(rev()) == 1
    tube.refuse = True; year.at("2027-07-07"); MG.money_check(); assert len(rev()) == 1


def test_the_request_asks_for_rupees_as_youtubes_page_says(monkeypatch):
    """The real request: the currency parameter is sent only when asked for; the readers that stood before send what they sent."""
    import requests
    from whatifs import publish as PUB
    got = []; monkeypatch.setattr(YPP, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    class R:
        status_code = 200
        def json(self): return {"rows": [["2027-06", "SHORTS", 40.0, 210000]]}
    monkeypatch.setattr(requests, "get", lambda url, params=None, **k: got.append(params) or R())
    assert YPP.income("2027-06") == {"short": (40.0, 210000)}
    assert got[-1]["currency"] == "INR" and got[-1]["startDate"] == got[-1]["endDate"] == "2027-06-01" and got[-1]["metrics"] == "estimatedRevenue,views"
    YPP._query("2027-01-01", "2027-02-01", "views"); assert "currency" not in got[-1]


# ------------------------------------------------------------------ the watch of the money: words, never a change
def months(tube, first, vals):
    """vals = [(rupees, views)] of Shorts for the months from `first` on."""
    y, m = map(int, first.split("-"))
    for inr, views in vals:
        tube.m[f"{y:04d}-{m:02d}"] = {"SHORTS": (float(inr), int(views))}; m += 1
        if m > 12: y, m = y + 1, 1

def live(year, months_):
    from whatifs import years as Y
    for m in months_: year.at(m + "-06"); Y.income_keep()


def test_rates_halved_while_the_views_held_is_said_and_changes_nothing(year, tube):
    from whatifs import years as Y
    months(tube, "2027-05", [(400, 200000), (420, 210000), (380, 190000), (190, 200000)])      # Rs 2.00 per 1,000 for three months, then Rs 0.95 (August)
    live(year, ["2027-06", "2027-07", "2027-08"]); year.at("2027-08-20"); assert Y.watch() == []
    year.at("2027-09-06"); before = year.plan(); Y.income_keep(); w = Y.watch()
    assert len(w) == 1 and "ads limited or rates fell" in w[0] and "Rs 0.95" in w[0] and "Rs 2.00" in w[0] and "Nothing is changed" in w[0], w
    assert year.plan() == before and not year.cards()


def test_rates_halved_with_the_views_gone_too_is_not_said_as_an_ads_fault(year, tube):
    from whatifs import years as Y
    months(tube, "2027-05", [(400, 200000), (420, 210000), (380, 190000), (30, 50000)]); live(year, ["2027-06", "2027-07", "2027-08", "2027-09"]); assert Y.watch() == []


def test_fourteen_days_at_nothing_after_two_earning_months_is_said(year, tube):
    import datetime as dt
    from whatifs import years as Y
    day = lambda n: (dt.date(2027, 11, 20) - dt.timedelta(days=n)).isoformat()
    months(tube, "2027-09", [(400, 200000), (420, 210000)]); live(year, ["2027-10", "2027-11"]); year.at("2027-11-20")
    tube.days = [(day(n), 0.0 if n < 17 else 12.0) for n in range(24, 2, -1)]; assert Y.watch() and "14 days" in Y.watch()[0] and not year.cards()
    tube.days = [(day(n), 0.0 if n < 16 else 12.0) for n in range(24, 2, -1)]; assert Y.watch() == []      # 13 days
    tube.refuse = True; assert Y.watch() == []                                                           # no answer is no zero


def test_one_earning_month_is_no_history_and_the_days_are_not_asked(year, tube):
    from whatifs import years as Y
    months(tube, "2027-10", [(400, 200000)]); live(year, ["2027-11"]); tube.asked.clear(); assert Y.watch() == [] and not tube.asked


def test_a_reader_refused_for_a_week_says_so_from_the_tenth_and_catches_up(year, tube):
    from whatifs import years as Y
    months(tube, "2027-06", [(40, 210000), (50, 220000)]); live(year, ["2027-07"]); tube.refuse = True
    for d in range(5, 12):
        year.at(f"2027-08-{d:02d}"); Y.income_keep(); w = Y.watch(); assert (len(w) == 1 and "July" in w[0]) if d >= 10 else w == [], (d, w)
    assert len(rev()) == 1; tube.refuse = False; year.at("2027-08-12"); Y.income_keep(); assert [r[0] for r in rev()] == ["2027-06", "2027-07"] and Y.watch() == []


# ------------------------------------------------------------------ his page: earned is YouTube's estimate, not a payment
def test_his_page_says_earned_as_youtubes_estimate_and_of_which_month(year, tube):
    from whatifs import dash as DS
    year.at("2027-07-06"); assert DS._goal()["income"] == {"inr": 0, "src": "Revenue_Log", "earning": False}
    tube.m = {"2027-06": {"SHORTS": (40.0, 210000)}}; MG.money_check(); year.at("2027-07-20")
    inc = DS._goal()["income"]; assert inc["inr"] == 40 and inc["earning"] and inc["text"] == "Earned in June 2027 (YouTube's estimate)", inc
    ads = DS._money()["revenue"]; assert ads["ads"] == 40 and ads["ads_note"] == "June 2027, YouTube's estimate", ads
    page = open("mission_control/mission_control.html", encoding="utf-8").read(); assert "inc.text" in page and "rev.ads_note" in page
