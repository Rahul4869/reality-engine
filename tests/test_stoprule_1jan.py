"""THE STOP RULE OF A PAINTED FILM (1 Jan 2027; whatifs/wayout.py): every scene has two tries, then ONE small order brings what the film cannot do without, and it goes on. No key, no network, no machine; everybody is invented."""
import random

import pytest

from tests.test_dead_ends_1jan import books      # noqa: F401 - a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from tests.test_wayout_1jan import road      # noqa: F401 - a fixture
from whatifs import paintalive as PA, wayout as WO


def _film(n, secs=lambda k: 4.5):
    return {"shots": [{"n": k + 1, "lines": [k + 1]} for k in range(n)], "fields": {}, "plans": [{"secs": secs(k), "w": 1920, "h": 1080, "cam": {"push": [1, 1]}, "layers": [{"pic": f"f{k:03d}.png", "near": 0, "fields": [], "flow": f"h{k}"}]} for k in range(n)]}


def _known(film, ok):
    views = {}
    for n, (_i, _j, x) in enumerate(PA.views(film["plans"])):
        if ok[n]: name = PA.name_of(x); views[name] = {"pic": f"alive_{name}.mp4", "still": f"alive_{name}.png", "secs": x["secs"] + PA.BREATH_S, "head": 0.0}
    return {"pics": {}, "views": views}


def _numbers(film, names): at = {PA.name_of(x): n for n, (_i, _j, x) in enumerate(PA.views(film["plans"]))}; return [at[x] for x in names]


# ------------------------------------------------------------------ the one small order
def test_the_small_order_asks_only_for_what_the_film_cannot_do_without():
    film = _film(60, lambda k: 2.4 if k in (20, 50) else 4.5); lost = {3, 20, 30, 31, 40, 50}; known = _known(film, [k not in lost for k in range(60)]); lines = [{"say": "x", **({"strike": True} if k == 40 else {})} for k in range(60)]
    assert _numbers(film, WO.small(film, known, lines)) == [3, 40, 30, 31]      # its first minute and its great deed first, then the two side by side that no neighbour tells; 20 and 50 are short: the scenes beside them tell them at an easy speed
    known["wrong"] = {PA.name_of(film["plans"][40]): "somebody is missing"}; assert 40 not in _numbers(film, WO.small(film, known, lines))
    few = _known(film, [k % 2 == 0 for k in range(60)]); assert len(WO.small(film, few, lines)) == 30      # short of its share: every scene without a clip


def test_two_refused_scenes_side_by_side_cost_one_small_order_and_the_film_goes_on(road):
    p, s, desk, at, why = road(40, (24, 25)); asked = [sorted(x) for x in desk.numbers]
    assert not why and not p.get("still") and p["alive_days"] == 2 and asked[-1] == [24, 25] and sum(24 in x for x in asked) == 3      # twice at the first visit, once more alone; until 1 Jan 2027 it asked visit by visit and was locked private in the end
    assert len(s["painted"]["alive"]["held"]) == 2


def test_a_scene_its_neighbours_tell_at_an_easy_speed_is_not_asked_for_again(road):
    p, _s, desk, at, why = road(40, (24,), shots=[dict(shot(k), **({"secs": 2.4} if k == 24 else {})) for k in range(1, 41)]); assert not why and at == [0] and sum(24 in x for x in desk.numbers) == 2


def test_a_missing_great_deed_is_still_asked_for_and_its_film_is_not_let_pass_early(road):
    p, _s, desk, at, why = road(40, (24,), change=lambda p, s: s["lines"][23].update(climax=True))
    assert "great" in why and len(at) == 0 and sum(24 in x for x in desk.numbers) > 3 and all(x == [24] for x in desk.numbers if x and desk.numbers.index(x) > 3)


def test_the_last_real_try_still_stops_at_the_brake_after_twelve(road):
    p, _s, desk, _at, why = road(116, range(1, 95)); assert why and [len(x) for x in desk.made] == [PA.FIRST_LOT + desk.between, PA.FIRST_LOT] * 2      # 94 of 116 refused: the order is ended at the look at its first twelve, they have their second try, the same once more told anew, and no scene more


@pytest.mark.parametrize("good, least", [(.65, .9), (.7, .9)])
def test_of_150_films_nine_in_ten_go_on_after_the_small_order(good, least):
    dice, went = random.Random(11), 0
    for _ in range(150):
        n = 108; film = _film(n, lambda k: round(dice.uniform(3.6, 5.0), 2)); ok = [dice.random() < 1 - (1 - good) ** 2 for _ in range(n)]; great = set(dice.sample(range(13, n), 8)); top = max(great)
        lines = [{"say": "x", **({"climax": True} if k == top else {"moment": True} if k in great else {})} for k in range(n)]
        for k in _numbers(film, WO.small(film, _known(film, ok), lines)): ok[k] = dice.random() < good      # the small order
        for k in [k for k in range(n) if not ok[k] and (k < 13 or k in great)][:PA.REFUSED_MOST]: ok[k] = True      # and the late buys
        went += not WO.verdict(film, _known(film, ok), lines)["why"]
    assert went >= least * 150, went


# ------------------------------------------------------------------ what counts as a scene that may not stand, and what is bought late
def test_a_flowing_scene_is_not_needed_only_because_it_is_long():
    film = _film(40); known = _known(film, [k != 30 for k in range(40)]); lines = [{"say": "x"} for _ in range(40)]
    assert PA.standing(film, known, lines) == [] and PA.standing(film, known, [*lines[:30], {"say": "x", "strike": True}, *lines[31:]]) == [PA.name_of(film["plans"][30])]
    film["fields"] = {str(k): {"pic": f"f{k:03d}.png", "moment": True} for k in range(40)}; assert PA.standing(film, known, lines) == []      # a flowing film calls each of its paintings a moment


# ------------------------------------------------------------------ the numbers are cells
@pytest.mark.parametrize("cell, name, tried, good, bad", [("PAINT_MOVE_SHARE", "MOVING_LEAST", .85, "0.9", "0.1"), ("PAINT_HELD_MOST", "UNTOLD_MOST", 3, "5", "99"), ("PAINT_LATE_CLIPS", "REFUSED_MOST", 2, "4", "-1"),
                                                            ("PAINT_FILM_USD", "FILM_USD", 4.3, "3.9", "0"), ("PAINT_SHORT_USD", "SHORT_USD", .9, "0.7", "50"), ("PAINT_FILM_LEAST_USD", "FILM_LEAST_USD", 4.0, "5", "x")])
def test_the_numbers_stand_in_settings_and_a_senseless_one_changes_nothing(setting, cell, name, tried, good, bad):
    from whatifs import core
    assert float(core.DEFAULTS[cell][0]) == tried == getattr(PA, name)
    setting(cell, good); assert getattr(PA, name) == float(good)
    setting(cell, bad); assert getattr(PA, name) == tried


# ------------------------------------------------------------------ the month is planned with what films and Shorts really take, and no film is begun that the machine cannot carry to its end
def _took(monkeypatch, *usd, film=True):
    from whatifs import comicfilm as CF, core, freemotion as FM, scenecut as SC
    ids = [f"SC{k}" for k in range(len(usd))]; monkeypatch.setattr(FM, "_rows", lambda: [{"ep": i, "usd": u, "month": FM.month()} for i, u in zip(ids, usd)])
    if film: [core.store().append("Specials", [{"id": i, "kind": "setfilm", "format": "comic", "ts": f"2027-01-0{k + 1}T06:00:00Z"}]) for k, i in enumerate(ids)]; monkeypatch.setattr(CF, "papers", lambda: [({}, {"id": ids[-1], "machine_need_usd": 5.2})])
    else: monkeypatch.setattr(SC, "made_eps", lambda: ids)


def test_two_films_change_nothing_three_say_what_a_film_takes(monkeypatch):
    _took(monkeypatch, 4.9, 4.7); assert PA.FILM_USD == 4.3
    _took(monkeypatch, 4.9, 4.7, 3.1); assert PA.FILM_USD == 5.2      # the last one got only a part of what its scenes asked for: it is no cheaper film


@pytest.mark.parametrize("usd, one", [((.6, .7, .8), .7), ((.1, .2, .3), .5), ((2.0, 3.0, 2.5), 1.2), ((.6, .7), .9)])
def test_a_short_is_reckoned_at_the_mean_of_the_last_three_inside_its_bounds(monkeypatch, usd, one):
    _took(monkeypatch, *usd, film=False); assert PA.SHORT_USD == pytest.approx(one)


@pytest.mark.parametrize("left, holds, begins", [(5.0, False, True), (4.2, True, True), (4.2, False, False), (3.9, True, False)])
def test_no_film_is_begun_that_the_machines_rest_does_not_carry_to_its_end(monkeypatch, left, holds, begins):
    from whatifs import freemotion as FM
    for k, x in (("on", True), ("ready", True), ("_closed", False), ("month_usd_left", (0.0, left))): monkeypatch.setattr(PA, k, lambda x=x: x)
    monkeypatch.setattr(PA, "stop_holds", lambda n, price: holds); monkeypatch.setattr(FM, "stop_usd", lambda: 42.5); monkeypatch.setattr(FM, "used_usd", lambda rows=None: 42.5 - left); assert PA.affordable() is begins
