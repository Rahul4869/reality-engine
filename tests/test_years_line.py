"""YEARS (22 Dec 2026): the one line on his page, new every month - where the channel stands, what it earned and spent, what the month makes and why. It asks nothing."""
import datetime as dt, json, pathlib
import pytest
from whatifs import core, dash as D, governor as G, publicdoor as PD, years as Y
from tests.years_kit import DAYS, make, z, T

ROOT = pathlib.Path(__file__).resolve().parents[1]

@pytest.fixture
def year(setting, monkeypatch):
    y = make(setting, monkeypatch); yield y; y.stop()

def row(month, kind, inr, views): core.store().append("Revenue_Log", [{"month": month, "source": Y.SOURCE[kind], "inr_received": str(inr), "note": "", "views": str(views)}])
def short(i, premise): core.store().append("Specials", [{"id": i, "kind": "short", "premise": premise, "title": premise, "made": "2027-05-20T06:00:00Z", "ts": "2027-05-20T06:00:00Z", "status": "POSTED", "yt_id": f"y{i}"}])


@pytest.mark.parametrize("day", DAYS)
def test_an_empty_year_has_a_line_and_it_guesses_nothing(year, day):
    now = year.at(day); t = Y.line_keep(now); assert t == json.loads(core.S("YEARS_LINE"))["text"] and t.isascii() and len(t) < 700, t
    assert t.startswith(f"{now:%B %Y}: working toward the Partner Programme.") and "nothing was read as earned" in t and "Rs 0 was spent" in t
    assert "This month plans 12 Shorts and no long video (none may start until its judge is proven)" in t and "Story orders alive: 1." in t and "Subjects used so far: 0." in t
    assert "Shorts feed" not in t and "?" not in t                                                                                     # nothing read: not said; and never a question to him


def test_the_line_says_what_was_earned_and_spent_what_is_planned_and_why(year, monkeypatch):
    now = year.at("2027-06-10"); year.tapped(); monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"))
    row("2027-05", "short", 40, 9000); row("2027-05", "long", 700, 2000); row("2027-04", "long", 600, 1800); year.cost("SH1", 4000, T("2027-05-12")); year.cost("EP1", 1219, T("2027-05-22"))
    core.set_setting("LEAD_READ", json.dumps({"day": "2027-06-10", "phase": "EARNING", "unit": "income", "kind": "long", "x": 5.0, "why": "long videos bring 5 times the income per rupee over 90 days", "days": None}))
    short("SH1", "what if your bones turned to glass"); short("SH2", "what if the moon came closer")
    for i, (v, f) in enumerate(((200, 30), (300, 20))):
        core.store().append("Episodes", [{"episode_id": f"EP{i}", "status": "MEASURED", "slot_et": "2027-05-01T16:00:00Z", "yt_id": f"L{i}"}]); core.store().append("Analytics", [{"episode_id": f"EP{i}", "yt_id": f"L{i}", "pulled": z(now), "views": v, "from_shorts": f}])
    t = Y.line_keep(now)
    assert t.startswith("June 2027: earning. In May 2027 Rs 740 was earned (YouTube's estimate) and Rs 5,219 was spent.") and "long videos bring 5 times the income per rupee over 90 days" in t, t
    assert "This month plans 12 Shorts and 4 long videos" in t and "Subjects used so far: 2." in t and "10% of the long videos' views came from the Shorts feed." in t, t


def test_the_line_never_plans_more_shorts_than_the_months_money_pays(year, monkeypatch):
    """Found by the planted year: on his untapped money four long videos leave room for a few Shorts, and the line still said 12."""
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long")); now = year.at("2027-06-10"); fit = G.split(now)["fit"]; assert fit < 12 and not G.split(now)["fits"]
    assert f"This month plans 12 Shorts (its money pays {fit}) and 4 long videos" in Y.line_keep(now)
    year.tapped(); year.fresh(); now = year.at("2027-06-10"); assert G.split(now)["fits"] and "its money pays" not in Y.line_keep(now)


def test_before_the_month_is_read_the_line_does_not_say_it_earned_nothing(year):
    row("2027-04", "short", 40, 9000); assert "The income of May 2027 is read from the 5th, and Rs 0 was spent." in Y.line_keep(year.at("2027-06-01"))
    assert "In May 2027 nothing was read as earned" in Y.line_keep(year.at("2027-06-05"))
    core.set_setting("INCOME_READ_ON", "FALSE"); year.fresh(); assert "nothing was read as earned" in Y.line_keep(year.at("2027-07-01"))


def test_the_furthest_bar_stands_in_the_line(year):
    now = year.at("2027-06-10")
    core.set_setting("LEAD_READ", json.dumps({"day": "2027-06-10", "phase": "BARS", "unit": "subs", "kind": "", "x": 1.2, "why": "neither kind brings 3 times the new subscribers per rupee", "days": 112}))
    assert "The furthest bar is subscribers: about 112 days at this pace." in Y.line_keep(now)
    core.set_setting("LEAD_READ", json.dumps({"day": "2027-06-10", "phase": "BARS", "unit": "road", "kind": "", "x": None, "why": "w", "days": None}))
    assert "The furthest bar is watch hours or Shorts views: not in reach at this pace." in Y.line_keep(now)


def test_the_month_the_channel_first_paid_for_itself_is_told_when_it_has_happened(year):
    now = year.at("2028-09-10"); assert "covered" not in Y.line_keep(now)
    row("2028-07", "long", 13499, 9); assert "covered" not in Y.line_keep(now)
    row("2028-08", "long", 13600, 9); t = Y.line_keep(now); assert "August 2028 was the first month that covered the pipeline's Rs 13,500." in t and "20,000" not in t
    row("2028-06", "long", 21000, 9); t = Y.line_keep(now); assert "June 2028 was the first month that covered all of the Rs 20,000." in t and "13,500" not in t


def test_what_the_income_watch_saw_stands_in_the_line_and_no_card_is_opened(year, monkeypatch):
    now = year.at("2027-06-10"); monkeypatch.setattr(Y, "watch", lambda now=None: ["Shorts paid Rs 2.00 per 1,000 views: ads limited or rates fell. Nothing is changed."]); t = Y.line_keep(now)
    assert "ads limited or rates fell" in t and year.cards() == []


def test_the_learning_job_writes_it_and_his_page_shows_it(year, monkeypatch):
    now = year.at("2027-06-10"); src = (ROOT / "whatifs/manage.py").read_text(encoding="utf-8"); assert src.index("YR.lead_keep(") < src.index("YR.line_keep(")
    assert D._goal().get("years", "") == ""; t = Y.line_keep(now); assert D._goal()["years"] == t
    html = (ROOT / "mission_control/mission_control.html").read_text(encoding="utf-8"); assert "esc(g.years)" in html
    core.set_setting("YEARS_LINE", "not json"); assert D._goal()["years"] == ""
