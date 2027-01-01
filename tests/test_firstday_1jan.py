"""The first hour of a month (1 Jan 2027): the month's plan lies whole before it, and the first film may begin all the same. The count of films is made smaller until the money carries it; it is never all or nothing."""
import pytest
from whatifs import comicfilm as CF, facts as FCT, governor as G, outbook as OB
from tests import test_k23_second_pass as K
from tests.test_k23_second_pass import doors, jan      # noqa: F401 (fixtures)
from tests.test_longmoney_26dec import T


@pytest.mark.parametrize("day", ["2027-02-01 00:30", "2027-03-01 00:30"])
@pytest.mark.parametrize("films", ["", "25"])      # the shipped cell, and the twenty-five he asked for (1861)
def test_the_first_film_may_begin_in_the_first_hour_of_a_month(doors, setting, day, films):      # noqa: F811
    if films: setting("COMIC_FILMS_MONTH", films)
    doors.now[0] = T("2027-01-28 06:00"); K.book(9000.0, "SCJAN", "the month before, used to its end")
    now = doors.now[0] = T(day); OB.forget(); G.keeps_write(); FCT._money(now)
    carried = G.films_now(now); assert 1 <= carried <= G.comic_month(now), (carried, G.comic_month(now))
    assert not FCT.held(now) and not CF._our_stop(now) and CF.room(now)


def test_a_month_that_carries_no_film_begins_none(doors):      # noqa: F811
    now = doors.now[0] = T("2027-02-01 00:30"); K.book(G.cap_inr(), "SCFEB", "all of it at once"); OB.forget(); assert G.films_now(now) == 0 and not CF.room(now)
