"""WHO MAKES THE GREAT SCENES (cell GREAT_MOVERS, 1 Jan 2027): a named maker at its own price, the same order and the same judge; what it does not bring, or is refused twice for, Google makes as before inside the film's stop.
No key, no network, no paid call: the machine, the makers and the judge are fakes; everybody here is invented."""
import json, os

import pytest

from tests.test_alive_asks_1jan import moving      # noqa: F401 - a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing      # noqa: F401 - a fixture
from tests.test_movers_1jan import BEFORE, film, go, machine_alone, silent_for      # noqa: F401 - film is a fixture
from tests.test_short_movers_1jan import short      # noqa: F401 - a fixture
from whatifs import comicfilm as CF, core, filmmodels as FMD, flowplan as FP, movers as MV, paintalive as PA, samplekinds as SK, sellers as SL

MINE, TALL = "clip_mischief2_wide_5s", "clip_mischief2_tall_5s"
GOOGLE = PA.GREAT_SCENE[(False, 5)]
google = lambda desk: [x for x in desk.sold if x[1].startswith("clip_omni_")]
mine = lambda desk: [x for x in desk.sold if x[1] == MINE]


@pytest.fixture
def named(film, setting):      # noqa: F811
    def make(cell=MINE, great="4", n=12, movers="modal", **k): setting("PAINT_GREAT_CLIPS", great); setting("GREAT_MOVERS", cell); return film(n, movers, **k)
    return make


def test_as_it_ships_every_order_is_the_same_letter_for_letter(film, monkeypatch, setting, tmp_path):
    assert core.DEFAULTS["GREAT_MOVERS"][0] == "google" and machine_alone(film, monkeypatch, setting, tmp_path) == BEFORE


def test_the_named_maker_gets_the_great_scenes_at_its_own_price_and_google_none(named):
    p, s, wd, desk = named("google"); go(p, s, wd, desk); was = google(desk); assert len(was) == 3 and not mine(desk)
    for f in os.listdir(os.path.join(wd, "fields")): os.remove(os.path.join(wd, "fields", f))
    p, s, wd, desk = named(); known = go(p, s, wd, desk); got = mine(desk)
    assert {n for n, _k, _t in got} == {n for n, _k, _t in was} and not google(desk) and len(known["views"]) == 12 and known["great"] == 3
    assert sorted(t for _n, _k, t in got) == sorted(t for _n, _k, t in was)      # the very same order
    assert sum(c.get("by") == MINE for c in known["views"].values()) == 3 and desk.left == pytest.approx(1e6 - 3 * PA.great_inr(MINE)) and PA.great_inr(MINE) < PA.great_inr(GOOGLE) / 3


def test_refused_once_it_tells_it_another_way_and_refused_twice_google_makes_it(named):
    p, s, wd, desk = named(bad=lambda n, kind: kind == MINE); known = go(p, s, wd, desk); got = mine(desk); n = {x[0] for x in got}
    assert len(got) == 6 and len({(a, t) for a, _k, t in got}) == 6 and {x[0] for x in google(desk)} == n and len(google(desk)) == 3 and len(known["views"]) == 12 and known["great"] == 3
    assert not any(c.get("by") for c in known["views"].values()) and all(len(v) == 2 for v in p["great_first"].values())


@pytest.mark.parametrize("fail", ["a refusal", "lost"])
def test_a_maker_that_brings_nothing_or_whose_answer_is_lost_leaves_the_scene_to_google(named, monkeypatch, fail):
    p, s, wd, desk = named(); buy = desk.buy
    def some(kind, *a, **k):
        desk.fail = fail if kind == MINE else None; return buy(kind, *a, **k)
    monkeypatch.setattr(SL, "buy", some); known = go(p, s, wd, desk)
    assert mine(desk) and len(google(desk)) == 3 and len(known["views"]) == 12 and not p.get("great_lost") and (not p.get("great_first")) == (fail == "a refusal")


def test_google_is_asked_only_inside_the_films_stop(named):
    p, s, wd, desk = named(bad=lambda n, kind: kind == MINE); full = desk.left = 1e6; go(p, s, wd, desk); spent = full - desk.lowest
    for f in os.listdir(os.path.join(wd, "fields")): os.remove(os.path.join(wd, "fields", f))
    p, s, wd, desk = named(bad=lambda n, kind: kind == MINE, left=6 * PA.great_inr(MINE) + PA.great_inr(GOOGLE) * .9); go(p, s, wd, desk); assert spent > 3 * PA.great_inr(GOOGLE) and not google(desk) and desk.lowest >= 0


def test_a_clip_nobody_judged_is_not_bought_again_by_anybody(named):
    p, s, wd, desk = named(); known = PA.order(p, s, wd, desk.take, silent_for(desk, "next"), room=9.0); n = len(mine(desk)); assert n == 3 and not google(desk) and len(known["bought"]) == 3
    known = go(p, s, wd, desk, had=json.loads(json.dumps(known))); assert len(mine(desk)) == 3 and not google(desk) and len(known["views"]) == 12


def test_a_shorts_first_scene_comes_upright_from_it_and_else_from_google(short, setting):      # noqa: F811
    setting("GREAT_MOVERS", MINE); one, desk, go_ = short(movers="modal", machine_short=False); go_(room=9.0); assert [k for _n, k, _t in desk.sold] == [TALL] and desk.paid == ["LOOKT"]
    one, desk, go_ = short(movers="modal", machine_short=False, bad=lambda n, kind: kind == TALL); known = go_(room=9.0); k = [k for _n, k, _t in desk.sold]; assert k[:2] == [TALL] * 2 and len(k) == 3 and k[2].startswith("clip_omni_tall_") and len(known["views"]) == 8


@pytest.mark.parametrize("cell", ["clip_mischief480_wide_5s", "clip_heygen480_wide_5s", "clip_longcat480_wide_5s", "clip_omni_wide_5s", "pic_google", "nobody"])
def test_a_small_picture_or_an_unknown_name_never_makes_a_great_scene(named, cell):
    p, s, wd, desk = named(cell); go(p, s, wd, desk); assert len(google(desk)) == 3 == len(desk.sold)


def test_every_maker_on_the_list_is_asked_for_a_picture_of_720_or_more():
    for kind, side in MV.GREAT_SIDE.items():
        assert side >= 720 and "480" not in kind and "480" not in str(SK.KINDS[kind]["model"]) and "480" not in json.dumps({k: v for k, v in SK.BODY[kind]("t", (b"x", "image/png"), [], None, 1, "m").items() if k != "image_url"})


def test_the_plan_counts_the_named_makers_price_and_cuts_no_opening_it_cannot_make(setting, monkeypatch):
    for k, x in (("PAINTED_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE"), ("PAINT_ALIVE_ON", "TRUE"), ("PAINT_GREAT_CLIPS", "2"), ("GREAT_MOVERS", "google")): setting(k, x)
    monkeypatch.setattr(PA, "great_room", lambda *a, **k: True); dear = FP.usual_inr(); was = FP.greats_inr(2, 1); assert was == pytest.approx(PA.great_inr(PA.sold(FP.LONG_BEST)) + PA.great_inr(GOOGLE)) and FP.long_most({"id": "A"}) == 1
    setting("GREAT_MOVERS", MINE); assert FP.greats_inr(2, 1) == pytest.approx(2 * PA.great_inr(MINE)) and dear - FP.usual_inr() > 70 and FP.long_most({"id": "A"}) == 0
    assert MV.great_kind(5.6) == MINE and MV.great_kind(5.7) is None and MV.great_kind(5.0, True) == TALL


def test_its_end_is_watched_and_then_google_makes_them(setting, monkeypatch):
    setting("GREAT_MOVERS", MINE); assert MINE in FMD.watched() and FMD.mover_of(TALL) == MINE
    monkeypatch.setattr(MV, "_gone", lambda: {SK.KINDS[MINE]["model"]}); assert MV.great_kind(5.0) is None
