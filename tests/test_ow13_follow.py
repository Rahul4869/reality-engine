"""List 2, row 8 (23 Dec 2026, ruling 4): a hit after day 7. Its follow-ups go on in planned Shorts until day 14, only while the last three still pull; the first miss ends it. Rs 0 extra. Offline."""
import datetime as dt

import pytest

from whatifs import core, shorts2 as SH, push as PU

T0 = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
D = lambda d: T0 + dt.timedelta(days=d)


def short(i, day, v48, **k):
    core.store().append("Specials", [{"ts": core.iso(D(day)), "id": i, "kind": "short", "format": "D", "premise": f"What if {i}?", "title": i, "made": core.iso(D(day)), "status": "POSTED", "yt_id": "y" + i, **k}])
    if v48 is not None: core.store().append("Monitor48", [{"yt_id": "y" + i, "kind": "short", "video_key": i, "published": core.iso(D(day)), "v48": v48}])


@pytest.fixture(autouse=True)
def _hit(setting):
    for k in ("FOLLOW_ON_DAYS", "FOLLOW_ON_X", "WINNER_FLOOR_VIEWS"): setting(k, core.DEFAULTS[k][0])
    setting("PUSH_WINNER_DAYS", "7"); setting("JUDGE_FROM", core.iso(D(-20)))
    for n, v in enumerate((100, 150, 200)): short(f"SHO{n}", -9 + n, v)                 # the ordinary Shorts: median 150
    short("SHWIN", -2, 9000); core.store().append("Breakout_Queue", [{"ts": core.iso(T0), "video_key": "SHWIN", "status": "APPROVED", "plan": "1 more", "premise": "What if the win?"}])


def follow(*v): [short(f"SHF{n}", n, x, follow_of="SHWIN") for n, x in enumerate(v)]


def test_day_8_goes_on_while_the_last_three_still_pull():
    follow(5000, 3000, 2000, 400, 300, None, None); q = SH.open_hit(D(7.5)); assert q and q["video_key"] == "SHWIN"
    assert PU.order_due(D(7.5)) is None                                                 # planned Shorts only: no extra rupee after day 7


def test_under_twice_the_usual_it_ends_and_stays_ended():
    follow(5000, 3000, 2000, 290, 280, None, None); assert SH.open_hit(D(7.5)) is None
    core.store().append("Monitor48", [{"yt_id": f"ySHF{n}", "kind": "short", "video_key": f"SHF{n}", "published": core.iso(D(n)), "v48": 9000} for n in (5, 6)])
    assert SH.open_hit(D(8.5)) is None                                                  # better numbers after the miss do not open it again


def test_one_of_the_three_must_have_passed_the_first_test():
    follow(5000, 3000, 1400, 1300, 1200, None, None); assert SH.open_hit(D(7.5)) is None


def test_day_15_never_and_the_cell_at_seven_is_the_old_rule(setting):
    follow(*[5000] * 7); assert SH.open_hit(D(12)) and SH.open_hit(D(14.1)) is None
    setting("FOLLOW_ON_DAYS", "7"); assert SH.open_hit(D(8)) is None


def test_days_one_to_seven_are_as_they_were():
    follow(10, 10, 10); assert SH.open_hit(D(3.5))
