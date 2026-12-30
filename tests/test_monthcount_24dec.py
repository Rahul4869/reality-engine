"""Board row 5 (24 Dec 2026; his items 1115 and 1146: as many good films as the money carries, no cap): while every Short is a story no count of films ends a month - not January's 23 or 27, not the 12 of the plan's
own cell, not the entry of a month, not an end date of the push. What binds is the month's money, one film an India day and the hours between two; the films the money pays lie evenly to the month's end. Offline."""
import datetime as dt
from collections import Counter
import pytest
from whatifs import core, governor as G, makeup as MU, publicdoor as DOOR, push as PU, release as REL, shorts2 as SH, silence as SIL, storyshort as ST
from whatifs.notify import IST
from tests.test_p1_share import month, T      # noqa: F401 (month: the fixture: his cells, a clock)

H = dt.timedelta(hours=1)

@pytest.fixture
def life(month, setting, monkeypatch):
    """live(first tick, money for so many films) -> [when each was made]: a tick every three hours, the real cadence, the real share of the month's money and the real money door; only the film itself is planted, at the plan's own price."""
    for k, v in (("STORY_ON", "TRUE"), ("SHORTS_PER_MONTH", "12"), ("SHORTS_PER_WEEK", "3"), ("SHORTS_NEED_MASTERS", "FALSE"), ("RESUMED_AT", ""), ("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31"), ("MAKEUP_ON", "TRUE"), ("SHORTS_BESIDE_LONG", "31")): setting(k, v)   # 25 Dec 2026: the stories' Shorts have a top (SHORTS_BESIDE_LONG, shipped 10); it is held above the month here, so these tests go on proving how the money and the days spread them
    monkeypatch.setattr(SH, "extra_due", lambda now=None: None); box = {"room": 20000.0}
    monkeypatch.setattr(G, "production_room_inr", lambda: box["room"])
    def live(start, pays, until=None, passes=None):
        t = month.at(start); mk = t.strftime("%Y-%m"); price = SH.est_inr("D"); box["room"] = pays * price + core.S("MONTH_RESERVE_INR", float); out = []
        while t.strftime("%Y-%m") == mk and (until is None or len(out) < until):
            month.at(f"{t:%Y-%m-%d %H:%M}")
            if SH.due(t) and SH._budget_ok(SH.est_inr("D"), t)[0] and box["room"] - price >= core.S("MONTH_RESERVE_INR", float) - 1:
                core.store().append("Specials", [{"id": f"SH{t:%Y%m%d%H}", "kind": "short", "ts": core.iso(t), "status": "POSTED", "yt_id": f"v{t:%m%d%H}", "made": core.iso(t), "slate": "story:x", "format": "D"}]); out.append(t); box["room"] -= price
            t = next(x for d in (0, 1) for x in [t.replace(hour=h, minute=m) + d * 24 * H for h, m in passes] if x > t) if passes else t + 3 * H
        return out
    return live

def even(ts, most_days):
    """One an India day, no stretch longer than `most_days`, and the last one stands in the month's last days."""
    end = dt.datetime(ts[0].year + ts[0].month // 12, ts[0].month % 12 + 1, 1, tzinfo=dt.timezone.utc); g = [(b - a).total_seconds() / 86400 for a, b in zip(ts, ts[1:] + [end])]
    assert max(Counter(t.astimezone(IST).date() for t in ts).values()) == 1 and max(g) <= most_days, [f"{t:%d %H}" for t in ts]


# ------------------------------------------------------------------ the count
def test_a_february_with_money_for_18_makes_18(life): ts = life("2027-02-01 00:00", 18); assert 17 <= len(ts) <= 18; even(ts, 2.6)

@pytest.mark.parametrize("cells", [{"PUSH_ON": "FALSE"}, {"PUSH_UNTIL": "no end"}, {"SHORTS_PER_MONTH": "8"}, {"MAKEUP_ON": "FALSE"}])
def test_no_cell_of_a_count_ends_it(life, setting, cells):
    for k, v in cells.items(): setting(k, v)
    ts = life("2027-02-01 00:00", 18); assert 17 <= len(ts) <= 18; even(ts, 2.6)

def test_a_months_entry_under_the_money_lowers_the_count(life, setting):
    """25 Dec 2026: the stories have a top - SHORTS_BESIDE_LONG, and less where the month's entry in PUSH_MONTH_SHORTS says less.
    26 Dec: an entry is read only while the push runs, and no month after December has one (rulings 7, 28): the money decides."""
    setting("PUSH_MONTH_SHORTS", '{"2027-02": 12}'); ts = life("2027-02-01 00:00", 18); assert 17 <= len(ts) <= 18

def test_january_goes_past_23_and_27_when_the_money_does_and_one_a_day_still_binds(life):
    ts = life("2027-01-01 00:00", 40); assert 29 <= len(ts) <= 31; even(ts, 1.6)

def test_january_with_money_for_fewer_than_its_aim_lies_evenly_too(life): ts = life("2027-01-01 00:00", 15); assert 14 <= len(ts) <= 15; even(ts, 3.2)

def test_the_older_road_keeps_its_twelve(life, setting): setting("STORY_ON", "FALSE"); setting("PUSH_ON", "FALSE"); assert len(life("2027-02-01 00:00", 18)) == 12


# ------------------------------------------------------------------ the clock passes three to five times a day, so a wait to the hour lost the day (24 Dec 2026: 5, 8 and 5 films in three lives of 14 days)
CLOCK = [(3, 25), (11, 39), (19, 3), (23, 44)]      # 08:55, 17:09, 00:33 and 05:14 in India

def test_at_the_clocks_real_passes_every_day_that_the_money_pays_has_its_film(life):
    ts = life("2026-12-26 03:25", 6, passes=CLOCK); assert [t.astimezone(IST).day for t in ts] == [26, 27, 28, 29, 30, 31], ts

def test_from_an_afternoon_too_and_a_month_that_is_spread_still_ends_with_money(life):
    assert [t.astimezone(IST).day for t in life("2026-12-26 11:39", 6, passes=CLOCK)] == [26, 27, 28, 29, 30, 31]; core.store().replace("Specials", [])
    ts = life("2027-01-01 03:25", 23, passes=CLOCK); assert len(ts) == 23; even(ts, 3)

def test_a_film_is_due_from_the_india_day_on_which_its_wait_ends_never_four_hours_after_the_last():
    t = T("2026-12-28 15:40"); assert MU.due_from(t, 23) == T("2026-12-28 20:40") and MU.due_from(t, 31) == T("2026-12-29 18:30") and MU.due_from(T("2026-12-28 04:00"), 23) == T("2026-12-28 18:30")

def test_after_a_broken_job_the_next_try_comes_six_hours_later(life, month, setting):      # after a refused film at once: tests/test_nolostday_24dec.py
    now = month.at("2026-12-28 11:39"); core.store().append("Specials", [{"id": "SHR", "kind": "short", "ts": core.iso(now), "status": "FAILED (the Short failed (x))", "slate": f"{ST.MARK}a", "format": "D"}])
    ok, why = SH.cadence(month.at("2026-12-28 17:00")); assert not ok and "6 hours after it" in why; assert SH.cadence(month.at("2026-12-28 19:03"))[0]
    setting("STORY_ON", "FALSE"); ok, why = SH.cadence(month.at("2026-12-29 03:25")); assert not ok and "24 hours after it" in why      # the older road waits its hours

def test_what_waits_to_go_out_misses_no_day_by_an_hour_either(life, month, monkeypatch):
    now = month.at("2027-02-14 03:25"); monkeypatch.setattr(MU, "story_gap", lambda *a, **k: 23.0); assert SH.even_out(now, [now - 20 * H]) < 20      # 12:55 in India the day before: from midnight on, and never under the hours release keeps


# ------------------------------------------------------------------ the doors that asked the same count
def test_the_public_door_and_the_kept_film_ask_no_count_either(life, month, setting):
    ts = life("2027-02-01 00:00", 28, until=14); now = month.at(f"{ts[-1] + 5 * H:%Y-%m-%d %H:%M}"); assert len(ts) == 14
    core.store().append("Release_Sheet", [{"id": f"SH{t:%Y%m%d%H}", "platform": "youtube", "native_id": f"v{t:%m%d%H}", "ts": core.iso(t), "sent": "{}"} for t in ts]); kept = {"id": "SHX", "kind": "short", "ts": core.iso(now), "made": core.iso(now), "status": "HELD (x)"}
    assert DOOR.month_full("short", "SHX", now) == "" == REL._no_place(kept) and SIL.open_slot(now) and SH.room_for_one(now)
    setting("STORY_ON", "FALSE"); setting("PUSH_ON", "FALSE"); assert "14 of 12" in DOOR.month_full("short", "SHX", now) and "14 of 12" in REL._no_place(kept) and not SH.room_for_one(now)

def test_nothing_is_owed_by_a_month_so_nothing_is_carried_or_told_as_carried(life, month):
    life("2027-01-01 00:00", 15); now = month.at("2027-02-02 06:00"); assert MU.short_left_over("2027-01") == 0 and MU.turn(now) == (0, 0) and month.told("carry") == []


def test_he_is_not_asked_for_an_end_date_that_ends_no_count(life, month, setting):
    """The card of his Resume asked whether February may make more than 12: the stories do so whatever he taps. One that is still open leaves by itself."""
    now = month.at("2026-12-28 06:00"); setting("PAUSED", "FALSE"); setting("STORY_ON", "FALSE"); assert PU.ask_end(now) and len(month.told("push_end")) == 1; setting("STORY_ON", "TRUE")
    assert PU.ask_end(now) is None and [r["status"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "push_end"] == ["ANSWERED"]


# ------------------------------------------------------------------ the pace of what waits, and the alarm of silence
def test_finished_films_are_spread_when_the_money_is_out(life, month, setting, monkeypatch):
    """Four finished ones wait on the 14th and nothing more can be paid: they reach to the month's end, not to the 18th."""
    now = month.at("2027-02-14 09:00"); monkeypatch.setattr(G, "production_room_inr", lambda: 0.0)
    core.store().append("Specials", [{"id": f"SHW{i}", "kind": "short", "ts": core.iso(now - (i + 2) * 24 * H), "status": "UPLOAD_WAITING (one film a day: it goes out on the next)", "yt_id": "", "made": core.iso(now), "slate": f"{ST.MARK}w{i}", "format": "D"} for i in range(4)])
    assert 60 <= SH.even_out(now, [now - 24 * H]) <= 110

def test_the_alarm_of_silence_goes_by_the_films_the_money_pays(life, month, monkeypatch):
    now = month.at("2027-02-01 09:00"); price = SH.est_inr("D"); monkeypatch.setattr(G, "production_room_inr", lambda: 4 * price + core.S("MONTH_RESERVE_INR", float)); assert SIL.limit_days(now) > 7      # four in a month: a week without one is the plan
    monkeypatch.setattr(G, "production_room_inr", lambda: 60 * price); assert SIL.limit_days(now) == 3      # one film a day: three days (L4, 24 Dec 2026; was four)
