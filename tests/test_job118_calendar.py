"""JOB 118 point 3: any number of long films up to 28 stands evenly over its month, one a day at most; the cells of the month and of the week decide. Fake mode."""
import datetime as dt

import pytest

from whatifs import comicfilm as CF, core, manage as MG


def days(month, count, month_now=1, year=2027, today=1):
    """The New York days `count` films finished at once on `today` are given, one after the other, by the real publish_slot."""
    now = dt.datetime(year, month, today, 6, 0, tzinfo=dt.timezone.utc); out = []
    for k in range(count):
        at = CF.publish_slot(now, but=f"SC{k}")
        if not at: break
        out.append(core.parse_iso(at).astimezone(MG.ET).date()); CF._try(f"SC{k}", {"at": at}, now)
        core.store().append("Specials", [{"id": f"SC{k}", "ts": core.iso(now), "kind": CF.KIND, "format": CF.FORMAT, "yt_id": f"y{k}", "status": "POSTED"}])
    return out


def cells(setting, month, week):
    setting("COMIC_FILMS_MONTH", str(month)); setting("COMIC_WEEK_FIRST", str(week)); setting("COMIC_WEEK_THEN", str(week))


@pytest.mark.parametrize("month,count", [(1, 25), (1, 28), (2, 25), (1, 14)])
def test_the_month_s_films_stand_evenly_over_it(setting, month, count):
    cells(setting, count, 7); got = days(month, count); gaps = [(b - a).days for a, b in zip(got, got[1:])]
    length = 31 if month == 1 else 28
    assert len(got) == count and len(set(got)) == count and all(d.month == month for d in got)      # the 17th to the 25th get their day too
    assert max(gaps) <= length // count + 1 and (got[-1] - got[0]).days >= length - length // count - 3


def test_the_week_s_cell_still_decides(setting):
    cells(setting, 25, 3); got = days(1, 9)
    assert all(sum(1 for d in got if 0 <= (d - a).days < 7) <= 3 for a in got)


def test_films_that_come_late_in_a_month_stand_closer(setting):
    cells(setting, 25, 7); got = days(1, 10, today=22)
    assert [(b - a).days for a, b in zip(got, got[1:])] == [1] * 9
