"""STAGE 1 (24 Dec 2026, help desk 4's ruling on the simulated days): while every Short is a story ONE film a day at most, bought or free, spread evenly over what is left of the month; six in three days and then nothing is
the opposite of what he ordered. The old road keeps its own pace."""
import calendar, datetime as dt
from collections import Counter
import pytest
from whatifs import core, governor as G, makeup as MU, push as PU, shorts2 as SH
from whatifs.notify import IST

U = dt.timezone.utc; H = lambda n: dt.timedelta(hours=n)

@pytest.fixture
def month(setting, monkeypatch):
    """live(first tick, the month's count, money for so many) -> [when each film was made]: the pipeline looks every three hours, a film that is due is made."""
    for k, v in (("SHORTS_BESIDE_LONG", "31"), ("STORY_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("PAUSED", "FALSE"), ("MAKEUP_ON", "TRUE"), ("MAKEUP_CARRY", ""), ("PUSH_ON", "FALSE"), ("RESUMED_AT", ""), ("SPLIT_ON", "TRUE"), ("SHORTS_PER_WEEK", "3"), ("SHORTS_NEED_MASTERS", "FALSE"), ("HIT_DAILY_ON", "FALSE")): setting(k, v)
    monkeypatch.setattr(MU, "turn", lambda now=None: (0, 0)); monkeypatch.setattr(SH, "extra_due", lambda now=None: None)
    def live(start, count, pays=None):
        setting("SHORTS_PER_MONTH", str(count)); setting("SHORTS_BESIDE_LONG", str(min(count, 31))); out = []; t = start      # 25 Dec 2026: the month's count of these walks is the stories' top
        monkeypatch.setattr(G, "split", lambda now=None: {"fits": pays is None, "fit": count if pays is None else pays, "days_left": MU.days_left(now), "plan": count})
        while t.month == start.month:
            if SH.due(t): core.store().append("Specials", [{"id": f"SH{t:%m%d%H}", "kind": "short", "ts": core.iso(t), "status": "POSTED", "made": core.iso(t), "slate": "story:x", "format": "D"}]); out.append(t)
            t += H(3)
        return out
    return live

def days(ts): return Counter(t.astimezone(IST).date() for t in ts)
def longest(ts): return max((b - a).total_seconds() / 3600 for a, b in zip(ts, ts[1:]))


def test_a_month_that_aims_at_23_is_one_a_day_at_most_and_has_no_silent_stretch(month):
    ts = month(dt.datetime(2027, 1, 1, 0, tzinfo=U), 23); assert len(ts) in (22, 23) and max(days(ts).values()) == 1 and longest(ts) <= 60 and ts[-1].day >= 29      # to the month's very end

def test_a_start_in_its_last_days_is_one_a_day_however_many_are_owed(month):
    ts = month(dt.datetime(2026, 12, 26, 0, tzinfo=U), 18); assert set(days(ts).values()) == {1} and 5 <= len(ts) <= 6

def test_what_the_money_pays_is_spread_as_well(month):
    ts = month(dt.datetime(2027, 1, 1, 0, tzinfo=U), 23, pays=12); assert len(ts) in (11, 12) and longest(ts) <= 24 * 3.2 and ts[-1].day >= 27

def test_a_cell_that_counts_more_films_than_days_is_still_one_a_day(month):
    ts = month(dt.datetime(2027, 1, 1, 0, tzinfo=U), 40); assert set(days(ts).values()) == {1} and len(ts) >= 29      # board row 5: no count of films speaks any more, one a day does

def test_a_winners_follow_up_stands_beside_the_film_of_its_day(month, setting):
    t = dt.datetime(2027, 1, 5, 6, tzinfo=U); setting("SHORTS_PER_MONTH", "31"); core.store().append("Specials", [{"id": "BRK1", "kind": "short", "ts": core.iso(t), "status": "POSTED", "made": core.iso(t), "slate": "story:x"}])
    assert SH.cadence(t + H(6))[0]; core.store().append("Specials", [{"id": "SH1", "kind": "short", "ts": core.iso(t + H(1)), "status": "POSTED", "made": core.iso(t + H(1)), "slate": "story:y"}])
    ok, why = SH.cadence(t + H(6)); assert not ok and "at most 1 a day" in why; assert SH.cadence(t + H(24))[0]

def test_an_extra_follow_up_comes_on_a_day_that_has_its_film_and_no_second_one(setting, monkeypatch):
    t = dt.datetime(2027, 1, 5, 6, tzinfo=U); q = {"video_key": "SHW", "push": True}; core.store().append("Specials", [{"id": "SH1", "kind": "short", "ts": core.iso(t), "status": "POSTED", "made": core.iso(t), "slate": "story:x"}])
    monkeypatch.setattr(SH, "order_due", lambda now=None: None); monkeypatch.setattr(PU, "order_due", lambda now=None: q); monkeypatch.setattr(SH, "open_hit", lambda now=None: False)
    setting("STORY_ON", "TRUE"); assert SH.extra_due(t + H(6)) == q; core.store().append("Specials", [{"id": "BRK1", "kind": "short", "ts": core.iso(t + H(6)), "status": "POSTED", "made": core.iso(t + H(6)), "slate": "story:y"}])
    assert SH.extra_due(t + H(8)) is None and SH.extra_due(t + H(24)) == q; setting("STORY_ON", "FALSE"); assert SH.extra_due(t + H(6)) == q

def test_the_money_is_shared_over_films_that_can_still_be_made(setting):
    setting("MAKEUP_ON", "TRUE"); setting("SHORTS_PER_MONTH", "23"); t = dt.datetime(2026, 12, 26, 6, tzinfo=U); setting("STORY_ON", "TRUE"); assert G._shorts_owed(t, 0, 18) == 6
    setting("STORY_ON", "FALSE"); assert G._shorts_owed(t, 0, 18) > 6      # the old road may make three a day
