"""Item 640 (23 Dec 2026): a hit gets its seven follow-ups, one a day, in the January that ships (23) and in a month of 12 - its planned Shorts come early (shorts2.hit_ahead). Not a Short more, no silence after it."""
import datetime as dt
import pytest
from tests.test_hitjoin_22dec import world, case, fresh, seven, rows, spent, planned, follow, days_after, hit, T, JAN, HIT_JAN, SH, PU, core      # noqa: F401  (world: the fixture)

FEB, HIT_FEB = T("2027-02-01 00:00"), T("2027-02-08 06:00")

def gaps(mk):
    """The longest wait in days between two Shorts of the month, and from the last one to its end."""
    t = sorted(core.parse_iso(r["ts"]) for r in rows() if str(r["ts"]).startswith(mk) and SH._made(r)); y, m = map(int, mk.split("-"))
    end = dt.datetime(y + m // 12, m % 12 + 1, 1, tzinfo=dt.timezone.utc); return max((b - a).total_seconds() / 86400 for a, b in zip(t, t[1:] + [end]))

@pytest.fixture
def twelve(world, setting):
    """A month of 12 at 3 a week: what a month counts after his push, planted on January."""
    setting("PUSH_WEEK_SHORTS", '{"2027-01": 3}'); setting("PUSH_MONTH_SHORTS", '{"2027-01": 12}'); setting("MAKEUP_FROM", "2027-01")

def test_the_january_that_ships_gives_a_hit_its_seven_and_keeps_its_count(world):
    """January as push.py counts it (27 by the rate) at his monthly cells after his tap (Rs 13,250): the money makes 26 of them."""
    PU.start(JAN)
    for k, v in (("BUDGET_FLOOR_INR", "13250"), ("BUDGET_CEILING_INR", "13250"), ("MONTH_CAP_OVERRIDES", "")): core.set_setting(k, v)
    got = case(world, JAN, 31, HIT_JAN, push=False); seven(got, HIT_JAN); assert planned("2027-01") == 26 and gaps("2027-01") <= 3, sorted(r["ts"] for r in rows())

@pytest.mark.parametrize("on", ["FALSE", "TRUE"])
def test_a_hit_in_a_january_of_12_gets_seven_not_five_in_its_first_days(world, twelve, setting, on):
    setting("HIT_DAILY_ON", on); got = case(world, JAN, 31, HIT_JAN); days = days_after(HIT_JAN, got); assert (days[6] < 9) is (on == "TRUE") and planned("2027-01") == 12, days      # without it the seventh comes after day 9; what comes after the seventh: tests/test_ow13_follow.py
    if on == "TRUE": seven(got, HIT_JAN); assert sum(r["id"].startswith("PSH") for r in got) == 2      # the winner's part is spent first: it is there for nothing else

def test_after_his_push_a_hit_gets_seven_too_from_the_months_own_twelve(world):
    st = core.store(); st.replace("Premise_Bench", [dict(b, added=core.iso(FEB)) for b in st.rows("Premise_Bench")])      # topics of February: older than 45 days they are used no more
    base = (case(world, FEB, 28, push=False), planned("2027-02"), spent("2027-02")); assert base[1] == 12; fresh(world)
    got = case(world, FEB, 28, HIT_FEB, push=False); seven(got, HIT_FEB); assert planned("2027-02") == base[1] and spent("2027-02") <= base[2] + 515      # with at most the ladder's one beside them

def test_no_silence_after_the_hit_the_rest_of_the_month_is_spread(world, twelve):
    case(world, JAN, 31, HIT_JAN); assert gaps("2027-01") <= 6, sorted(r["ts"] for r in rows())

def test_the_months_count_and_a_stop_of_his_still_end_it(world, twelve, monkeypatch):
    one = {"kind": "short", "format": "D", "status": "POSTED", "made": core.iso(HIT_JAN)}
    world.now = HIT_JAN; hit(world)(); q = SH.open_hit(HIT_JAN); assert q and SH.cadence(HIT_JAN)[0] and not SH.hit_ahead(HIT_JAN)      # a planned one is due by the pace: that one tells it
    core.store().append("Specials", [dict(one, ts=core.iso(HIT_JAN - dt.timedelta(hours=20)), id="SHA", premise="yesterday's")]); assert not SH.cadence(HIT_JAN)[0] and SH.hit_ahead(HIT_JAN)
    core.store().append("Specials", [dict(one, ts=core.iso(HIT_JAN - dt.timedelta(days=4)), id=f"SH{i}", premise=f"p{i}") for i in range(11)])
    assert not SH.hit_ahead(HIT_JAN) and "of 12 Shorts were made this month" in SH.cadence(HIT_JAN, ahead=True)[1]      # the month's twelve are out: no thirteenth
    core.store().update("Breakout_Queue", "video_key", q["video_key"], {"status": "DECLINED"}); assert SH.open_hit(HIT_JAN) is None and not SH.hit_ahead(HIT_JAN)


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
