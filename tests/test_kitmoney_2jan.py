"""2 Jan 2027: A 3D FILM IS COUNTED AT ITS OWN PRICE. With the cell KIT3D_ON the month's sums hold its paper in the place of the painted pages, the action pages and their director, for the film and for its Shorts; a film's own gates count it the same way, for it is never painted."""
import json
import pytest
from whatifs import comicfilm as CF, core, costguard as CG, flowplan as FP, governor as G, kit3d as KT, paintbuy as PB, scenecut as SC, setplan as SPL, kitgrow as KG
from tests.test_ahead_1jan import NOW as TUE, month as line_month, real, step      # fixtures
from tests.test_filmsfirst_1jan import FEB1, JAN1, jan, month      # fixtures
from tests.test_k23_month_money import pay
from tests.test_longmoney_26dec import film
from tests.test_ownmoney_2jan import own as plain      # fixture

PAGES = {"painted_sheets", "action_pages"}


@pytest.fixture
def own(plain, setting):
    """Our own movement as it ships: its people act, and their pages are in the price (the older tests' world has them off)."""
    setting("ACTING_ON", "TRUE"); return plain


def keys(**k): return {x["key"]: x["usual_inr"] for x in CG.paid_steps("long", **k)}


def test_switched_off_no_sum_moves(own):
    assert not KT.on() and "kit_paper" not in keys() and PAGES <= set(keys()) and G.long_price() == FP.usual_inr(ahead=True) and G.first_paint_inr() == FP.short_inr() > 0 and G.direct_inr() > 0


def test_its_paper_stands_for_the_pages_and_nothing_else_of_the_film_is_forgotten(own, setting):
    was, price = keys(), G.long_price(); setting("KIT3D_ON", "TRUE"); now = keys(kit=True)
    assert set(was) - set(now) == PAGES and set(now) - set(was) == {"kit_paper"} and now["kit_paper"] == KT.ASK_INR + KT.MEND_INR + KG.usual_inr() <= KT.most_inr()
    assert {k: v for k, v in now.items() if k != "kit_paper" and v != was[k]}.keys() <= {"writing_master_acting", "writing_master_light"}
    assert price - G.long_price() > 300 and G.long_price() == FP.usual_inr(ahead=True) > sum(now[k] for k in ("voices", "kit_paper", "looks"))      # (the loud covers are off in the tests' world)


def test_the_films_own_gates_count_the_3d_paper_and_no_painted_page(own, setting):      # 2 Jan 2027, evening: until now they kept the painted price, for a 3D film that failed was painted; a film of the kit is never painted any more
    p = {"id": "", "ahead": True, "flags": {}}; rest = {a: CF.rest_inr(p, a) for a in ("", "script", "voice", "pictures")}; after, cap = CF.after_writing_inr(p), CF.cap_inr(); setting("KIT3D_ON", "TRUE")
    now = {a: CF.rest_inr(p, a) for a in rest}; print(rest, now, after, CF.after_writing_inr(p), CF.price_inr(p))
    assert now[""] < rest[""] and now["voice"] == pytest.approx(rest["pictures"] + KT.asks_most_inr()) and now["pictures"] == rest["pictures"] and CF.after_writing_inr(p) < after
    assert CF.cap_inr() == cap and CF.stop(p) <= cap and KT.usual_inr() <= KT.asks_most_inr() <= KT.most_inr() and not [c for c in CF._cuts(p, "") if c[0] == "sheets"]


@pytest.mark.parametrize("p, ours", [({}, True), ({"kit3d_back": "why"}, False), ({"desk": "kettle"}, False), ({"desk": "kettle", "trial": 1}, True), ({"desk": "kettle", "plan": {"kit3d": {"shots": []}}}, True)])
def test_a_painted_film_keeps_the_painted_price(own, setting, p, ours):
    p = dict(p, id="", ahead=True, flags={}); was = CF.price_inr(p), CF.rest_inr(p, "voice"); setting("KIT3D_ON", "TRUE"); assert KT.counts(p) is ours and ((CF.price_inr(p), CF.rest_inr(p, "voice")) == was) is not ours


@pytest.mark.parametrize("when", [JAN1, FEB1])
def test_painted_money_holds_no_3d_film_and_no_short_back(own, setting, monkeypatch, when):
    own[0] = when; monkeypatch.setattr(CF, "week_most", lambda now: 7); setting("COMIC_FILMS_MONTH", "25")      # the pace and the top that ship: the older tests' month makes three a week
    painted = CG.month_counted(now=when); setting("KIT3D_ON", "TRUE"); m = CG.month_counted(now=when); print(when, [(x["n_long"], x["n_short"], x["left_inr"], x["long_inr"], x["held"]) for x in (painted, m)])
    assert m["n_long"] > painted["n_long"] and m["n_short"] == 3 * m["n_long"] and m["left_inr"] >= 0
    asks = m["long_inr"] + 3 * G.SHORT_ASKS_INR; assert m["n_long"] == 25 or m["left_inr"] < asks + 1 or m["held"][0][1] > 0


def test_the_ceiling_still_stops(own, setting):
    setting("KIT3D_ON", "TRUE"); own[0] = JAN1; pay("", G.production_room_inr() - core.S("MONTH_RESERVE_INR", float) - 2.5 * (G.long_price() + 3 * G.SHORT_ASKS_INR), JAN1); core._base["v"] = None
    assert G.long_kept(JAN1) == 2
    pay("", 2 * G.long_price(), JAN1); core._base["v"] = None; assert G.long_kept(JAN1) == 0


def test_what_painted_films_cost_is_no_price_of_a_3d_one(own, setting):
    for i in range(3): film(f"SC{i}", 800.0, JAN1)
    own[0] = JAN1; G.keeps_write(); assert float(core.S("COMIC_KEEP_INR")) == 880
    setting("KIT3D_ON", "TRUE"); G.keeps_write(); assert core.S("COMIC_KEEP_INR") == "" and G.long_price() == FP.usual_inr(ahead=True)
    for r in core.store().rows("Specials"): SPL._row(CF.REC, r["id"], JAN1, json=json.dumps({"drawer": "kit3d"}))      # as comicfilm.finish writes it
    assert len(G.of_this_drawer(core.store().rows("Specials"))) == 3 and not [setting("KIT3D_ON", "FALSE")][0] and G.of_this_drawer(core.store().rows("Specials")) == []


def test_the_first_paper_the_pipeline_writes_sets_its_price(own, setting):
    setting("KIT3D_ON", "TRUE"); was = G.long_price(); usd = 61.0 / core.S("USD_INR", float)
    core.store().append("Cost_Log", [{"ts": core.iso(JAN1), "item": "story_writer", "provider": "anthropic", "units": 1, "usd": usd, "inr": 61.0, "episode_id": "SC9", "role": "kit_paper:story_writer", "basis": "measured"}])
    assert KT.usual_inr() == 61.0 + KT.MEND_INR + KG.usual_inr() and G.long_price() == pytest.approx(was - (KT.ASK_INR - 61.0), abs=.02)


def test_a_3d_film_of_the_line_is_as_far_as_it_can_be_once_its_paper_is_written(real, line_month, monkeypatch):
    """Before, it stood at "voiced" for ever: no second film was begun beside one in the making, and the month made half its films."""
    def take(p, script, v, wd): script.update(drawer=KT.DRAWER, kit3d={"shots": [{}]}); return True
    monkeypatch.setattr(KT, "take", take); got = CF.line_ahead(TUE); assert got["ok"] and got["step"] == "directed" == step("FLOWFILM") and real.bought == [] and "line_no" not in str(core.store().rows(CF.ST.TAB)), got


def test_with_pictures_ahead_too(real, line_month, monkeypatch, setting):
    setting("COMIC_PAINT_AHEAD_ON", "TRUE"); monkeypatch.setattr(KT, "take", lambda p, script, v, wd: script.update(drawer=KT.DRAWER, kit3d={"shots": [{}]}) or True)
    got = CF.line_ahead(TUE); assert got["ok"] and got["step"] == "painted" == step("FLOWFILM") and real.bought == []
