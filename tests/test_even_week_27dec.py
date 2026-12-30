"""The long films stand evenly in the week: comicfilm.evenly and publish_slot (27 Dec 2026: the practice month had five in a row, then two to four days without one)."""
import datetime as dt
from whatifs import comicfilm as CF

D0 = dt.date(2027, 1, 4)


def month(n, days=35):
    held = set()
    for k in range(days):
        d = D0 + dt.timedelta(days=k)
        if CF.evenly(d, held, n): held.add(d)
    return sorted((d - D0).days for d in held)


def test_five_a_week_never_five_in_a_row_and_never_two_days_without_one():
    got = month(5); gaps = [b - a for a, b in zip(got, got[1:])]
    assert max(gaps) == 2 and len([d for d in got if d < 28]) == 20
    assert not any(all(d + k in got for k in range(4)) for d in got)      # at most three days running


def test_three_a_week_is_every_second_day_or_third_and_one_is_a_week_apart():
    assert {b - a for a, b in zip(month(3), month(3)[1:])} <= {2, 3} and len([d for d in month(3) if d < 28]) == 12
    assert {b - a for a, b in zip(month(1), month(1)[1:])} == {7}


def test_a_day_between_two_later_films_counts_both_sides():
    held = {D0 + dt.timedelta(days=k) for k in (0, 1, 3, 4)}
    assert not CF.evenly(D0 + dt.timedelta(days=2), held, 5) and CF.evenly(D0 + dt.timedelta(days=6), held, 5)
