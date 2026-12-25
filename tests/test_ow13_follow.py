"""A hit goes on (the desk, 24 Dec 2026): one follow-up a day while it pulls and the month's money carries it - no seven in all, no seven a month for all hits, no last day. It is over for good once two of its
follow-ups in a row stayed under the line for "passed" at 48 hours - not before five were made (25 Dec 2026: tests/test_hour6_25dec.py). Rs 0 extra by itself: the money doors are the old ones. Offline."""
import datetime as dt

import pytest

from whatifs import core, governor as G, ladder as LAD, lifetime as LIFE, notify as NT, shorts2 as SH, push as PU

T0 = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
D = lambda d: T0 + dt.timedelta(days=d)


def short(i, day, v48, **k):
    core.store().append("Specials", [{"ts": core.iso(D(day)), "id": i, "kind": "short", "format": "D", "premise": f"What if {i}?", "title": i, "made": core.iso(D(day)), "status": "POSTED", "yt_id": "y" + i, **k}])
    if v48 is not None: core.store().append("Monitor48", [{"yt_id": "y" + i, "kind": "short", "video_key": i, "published": core.iso(D(day)), "v48": v48}])


@pytest.fixture(autouse=True)
def _hit(setting, monkeypatch):
    setting("SCENE_FELT_OK", "TRUE"); setting("HIT_DAILY_ON", "TRUE"); setting("PUSH_WINNER_DAYS", "7"); setting("JUDGE_FROM", core.iso(D(-20))); monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "planted"))
    monkeypatch.setattr(PU, "on", lambda now=None: True); assert LIFE.STEP_PASSED == 1500
    short("SHWIN", -2, 9000); core.store().append("Breakout_Queue", [{"ts": core.iso(T0), "video_key": "SHWIN", "status": "APPROVED", "plan": "1 more", "premise": "What if the win?"}])


def follow(*v, sid="SHF", **k): [short(f"{sid}{n:02d}", n, x, **{"follow_of": "SHWIN", **k}) for n, x in enumerate(v)]
def open_(d): return (SH.open_hit(D(d)) or {}).get("video_key"), (PU.order_due(D(d)) or {}).get("video_key")


def test_after_seven_and_after_a_fortnight_it_goes_on_by_planned_and_by_extra_shorts():
    follow(*[5000] * 24); assert SH.hit_made(core.store().rows("Breakout_Queue")[0]) == 24
    for d in (26.5, 14.5, 7.5): core.store().replace("Specials", [r for r in core.store().rows("Specials") if r["ts"] < core.iso(D(d - 1.1))]); assert open_(d) == ("SHWIN", "SHWIN"), d


def test_all_hits_together_have_no_count_of_the_month():
    follow(*[5000] * 12, sid="PSH"); assert open_(13.5) == ("SHWIN", "SHWIN")


def test_two_in_a_row_under_the_line_end_it_and_nothing_opens_it_again():
    follow(5000, 1499, None, 1499, None); assert open_(6.5) == (None, None)                              # the one with no number yet stands for neither
    core.store().append("Monitor48", [{"yt_id": f"ySHF{n:02d}", "kind": "short", "video_key": f"SHF{n:02d}", "published": core.iso(D(n)), "v48": 90000} for n in (4,)]); assert open_(8) == (None, None)


@pytest.mark.parametrize("seen", [(), (10,), (1499, 1500), (1499, 1500, 20, 1500), (None, 20, None)])
def test_one_weak_follow_up_between_good_ones_ends_nothing(seen): follow(*seen); assert open_(len(seen) + 1.5) == ("SHWIN", "SHWIN")


def test_weak_films_of_another_hit_or_of_no_hit_end_nothing(): follow(10, 10, follow_of="SHOTHER"); follow(10, 10, sid="SHOWN", follow_of=""); assert open_(4.5) == ("SHWIN", "SHWIN")


def test_the_follow_ups_that_carry_no_mark_count_too(): follow(10, 10, 10, 10, 10, sid="BRK", follow_of=""); assert open_(6.5) == (None, None)


def test_a_hit_of_the_old_channel_is_over(setting): setting("JUDGE_FROM", core.iso(D(1))); assert open_(2) == (None, None)


def test_his_stop_and_the_money_still_end_the_day(monkeypatch):
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "no money")); follow(*[5000] * 8); assert open_(9.5) == ("SHWIN", None)
    t, = [r["text"] for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith("push|winner_fit")]; assert "8 follow-up Shorts are made" in t and " of its " not in t and "Nothing to do" in t
    core.store().append("Breakout_Queue", [{"ts": core.iso(D(9)), "video_key": "SHWIN", "status": "DECLINED"}]); assert open_(9.5) == (None, None)


def test_planned_shorts_come_early_in_its_first_seven_days_only(monkeypatch):
    monkeypatch.setattr(PU, "winner_left", lambda now=None: 0.0); monkeypatch.setattr(SH, "planned_today", lambda now=None: False); monkeypatch.setattr(SH, "cadence", lambda now, skip_wait=False, ahead=False: (ahead, ""))
    follow(*[5000] * 3); assert SH.hit_ahead(D(4)) and not SH.hit_ahead(D(9.1)) and SH.planned_follow(D(9.1))      # a month's planned films taken early for weeks would leave it silent
    follow(*[5000] * 4, sid="SHG"); assert not SH.hit_ahead(D(5))


def test_his_card_says_so_and_leaves_when_nothing_is_left_to_stop(monkeypatch):
    core.store().replace("Breakout_Queue", []); core.store().append("Ladder", [{"id": "SHWIN", "yt_id": "ySHWIN", "title": "SHWIN", "state": "PUBLIC"}]); LAD.order_followup("SHWIN", "ySHWIN", 20000, None, 9, T0)
    card = lambda: next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "breakout|ySHWIN"); t = card()["text"]
    assert "one a day while they pull" in t and "Stop it on any day ends them" in t and " 7 " not in t and "in all" not in t
    follow(5000, 5000, 5000, 10); assert LAD.hits_over(D(5)) == 0 and card()["status"] == "OPEN"; short("SHF09", 5, 10, follow_of="SHWIN"); assert LAD.hits_over(D(6)) == 1 and card()["status"] == "ANSWERED" and LAD.hits_over(D(6)) == 0
