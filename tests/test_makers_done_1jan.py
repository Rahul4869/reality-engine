"""A MAKER BEHIND THE FILM MACHINE HOLDS A FILM ONLY WHILE IT CAN STILL BRING SOMETHING (1 Jan 2027; wayout.makers and shut, paintalive.order's "makers_done", _stopped and _spent_out, comicfilm._its_turn_again).
Had it all it may have, or carries the film's stop not one scene more of it, the brake stands and the film takes its way out; is its door only shut, the film is given up and comes back when it opens.
No key, no network, no paid call; everybody here is invented."""
import datetime as dt

import pytest

from tests.test_alive_asks_1jan import moving      # noqa: F401 - a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing      # noqa: F401 - a fixture
from tests.test_movers_1jan import NEXT, THIRD, film, go, money      # noqa: F401 - film is a fixture
from whatifs import comicfilm as CF, freemotion as FM, lookfirst as LF, paintalive as PA, sellers as SL, wayout as WO


def test_a_maker_that_had_all_it_may_have_no_longer_lifts_the_brake(film):
    p, s, wd, desk = film(20, no=lambda n, go: True, bad=lambda n, kind: n == 7); known = go(p, s, wd, desk)
    assert len(known["views"]) == 19 and p["alive_brake"] and p["makers_done"] == [NEXT] and sum(n == 7 for n, _k, _t in desk.sold) == 2      # the seventh was sold twice, and never a third time
    assert WO.makers(p) == [] and PA._stopped(p) == PA._braked(p) != "" and WO.shut(p) == []


def test_a_maker_with_a_scene_still_open_to_it_goes_on_lifting_the_brake(film):
    p, s, wd, desk = film(20, no=lambda n, go: True, left=money(13)); go(p, s, wd, desk)
    assert "makers_done" not in p and WO.makers(p) == [NEXT] and p["alive_brake"] and PA._stopped(p) == ""


def test_where_the_films_stop_carries_no_scene_more_of_it_nobody_waits_for_it(film):
    p, s, wd, desk = film(20, no=lambda n, go: True, left=money(13)); known = go(p, s, wd, desk); bought = len(desk.sold); known = go(p, s, wd, desk, had=known)
    assert p["makers_done"] == [NEXT] and len(desk.sold) == bought and PA._stopped(p) != ""
    desk.left = 1e6; go(p, s, wd, desk, had=known); assert len(desk.sold) > bought      # each ask finds out anew who may still have something of the film


def test_a_maker_whose_door_is_shut_lifts_nothing_and_is_remembered(film, monkeypatch):
    p, _s, _wd, _desk = film(20); p["alive_brake"] = {"by": LF.sign(), "why": "12 of its first 12 were refused"}; assert PA._stopped(p) == ""
    monkeypatch.setattr(SL, "door", lambda k: (False, "the month is used up")); assert WO.makers(p) == [] and WO.shut(p) == [NEXT] and PA._stopped(p) == "12 of its first 12 were refused"


def test_a_film_is_used_up_only_when_every_maker_behind_the_machine_had_its_all(film, monkeypatch, setting):
    p, _s, _wd, _desk = film(20, movers=f"modal,{NEXT},{THIRD}"); p.update(alive_brake={"by": LF.sign(), "why": "refused"}, makers_done=[NEXT]); known = {"why": PA.NO_MONEY[0]}; monkeypatch.setattr(FM, "spent_usd", lambda ep: 0.0); monkeypatch.setattr(FM, "_rows", lambda: [])
    monkeypatch.setattr(SL, "door", lambda k: (k == NEXT, "")); assert WO.makers(p) == [] and not PA._spent_out(p, known)      # the third one's door is only shut: it is waited for
    setting("MOVERS", f"modal,{NEXT}"); assert PA._spent_out(p, known) and not PA._spent_out(p, {"why": "too many clips were refused"})
    p.pop("alive_brake"); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(FM, "_py", lambda: True); assert not PA._spent_out(p, known)      # the machine itself may still be asked


@pytest.mark.parametrize("shut, opens, back", [([NEXT], True, True), ([NEXT], False, False), ([], True, False)])
def test_a_film_given_up_comes_back_when_the_shut_door_opens_and_for_nothing_else(film, monkeypatch, shut, opens, back):
    film(3); now = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc); monkeypatch.setattr(SL, "door", lambda k: (opens, ""))
    monkeypatch.setattr(CF, "papers", lambda: [({}, {"id": "GIVEN", "unmoved": WO.sign(), "unmoved_shut": shut})]); assert CF._its_turn_again({"kept": "GIVEN", "laid": "2027-01-05T00:00:00+00:00"}, now) is back
