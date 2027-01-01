"""1 Jan 2027: TWO KINDS OF SHORTS. One made of its film's own moved scenes needs no machine dollar, no painting and no prepaid money: a few rupees alone stand before it, and never a film's. One with new pictures is asked as before."""
import datetime as dt
import pytest
from whatifs import core, costguard as CG, flowplan as FP, governor as G, paintalive as PA, publicdoor as DOOR, publish as PUB, scenecut as SC, setfilm as SF, shorts2 as SH
from tests.test_filmsfirst_1jan import FEB1, JAN1, jan, month      # jan and month are fixtures
from tests.test_scenecut_26dec import LID, NOW, _long, film

ASKS = G.SHORT_ASKS_INR


def machine(monkeypatch, films, over=0.0): monkeypatch.setattr(PA, "month_usd_left", lambda: (28.0, films * PA.FILM_USD + over)); monkeypatch.setattr(G, "long_kept", lambda now=None, **k: films)


@pytest.mark.parametrize("a_film, shorts", [("0", 0), ("1", 15), ("2", 30)])
def test_every_film_brings_its_free_shorts_though_the_machine_has_not_one_dollar(month, setting, monkeypatch, a_film, shorts):
    setting("FREE_SHORTS_FILM", a_film); machine(monkeypatch, 15); assert G.shorts_carried(JAN1, 15, 1e5) == (shorts, shorts * ASKS, 0.0)
    assert G.shorts_carried(JAN1, 15, 5 * ASKS)[0] == min(5, shorts)      # never more than the rupees no film needs
    setting("SHORTS_BESIDE_LONG", "0"); assert G.shorts_carried(JAN1, 15, 1e5)[0] == 0      # no Short is wanted: none is counted

@pytest.mark.parametrize("when", [JAN1, FEB1])
def test_the_free_shorts_take_no_film_and_stand_on_the_page(month, setting, when):
    month[0] = when; before = CG.month_counted(now=when); setting("FREE_SHORTS_FILM", "2"); after = CG.month_counted(now=when); n = before["n_long"]
    assert after["n_long"] == n >= 8 and after["n_short"] == 2 * n and after["left_inr"] >= 0 and after["short_inr"] == ASKS and "shorts" not in after["cuts"]

def test_beside_one_free_short_a_second_with_new_pictures_pays_its_paintings_and_its_machine(month, setting, monkeypatch):
    setting("FREE_SHORTS_FILM", "1"); setting("COMIC_FILM_MAX_INR", "1700"); machine(monkeypatch, 9, 9 * PA.SHORT_USD); k, own, moving = G.shorts_carried(JAN1, 9, 1e5)
    assert k == 18 and own == pytest.approx(18 * ASKS + 9 * FP.short_inr(True), abs=.02) and moving == pytest.approx(9 * PA.SHORT_USD * core.S("USD_INR", float), abs=.05)
    machine(monkeypatch, 9, 2.0); assert G.shorts_carried(JAN1, 9, 1e5)[0] == 9 + int(2.0 / PA.SHORT_USD)
    setting("COMIC_FILM_MAX_INR", str(G.long_price() + PA.share_inr(9) + FP.short_inr() - 5)); assert G.shorts_carried(JAN1, 9, 1e5)[0] == 9      # its film's stop holds no second painting

def test_a_film_keeps_back_what_its_free_shorts_ask(month, setting):
    assert G.shorts_keep_inr(9) == 9 * G.film_short_inr(); setting("FREE_SHORTS_FILM", "2"); assert G.shorts_keep_inr(9) == 18 * ASKS


def test_a_free_short_waits_for_no_prepaid_money_and_still_leaves_every_film_its_own(month, monkeypatch):
    monkeypatch.setattr(G, "begun_next", lambda now=None: None); monkeypatch.setattr(G, "short_held", lambda now=None: "no prepaid money"); monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: 3)
    need = G.long_keep_inr(3) + 300.0; monkeypatch.setattr(G, "film_room_inr", lambda *a, **k: need + ASKS)
    assert SH._budget_ok(ASKS, JAN1, free=True)[0] and not SH._budget_ok(ASKS + 1, JAN1, free=True)[0] and not SH._budget_ok(0.0, JAN1)[0]


# ------------------------------------------------------------------ the gate, and who stands in the way of whom
@pytest.fixture
def gate(setting, monkeypatch, tmp_path):
    """A public film whose Short is chosen and has used up its tries: past the gate it is closed for that; before it, it waits."""
    setting("SCENE_ON", "TRUE"); monkeypatch.setattr(SC, "WORK", str(tmp_path)); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); asked = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None, free=False: asked.append((est, free)) or (True, "")); monkeypatch.setattr(SC.SF, "_back", lambda f, d, what: {what: 1}); monkeypatch.setattr(SC, "_load", lambda p: {})
    monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(PA, "short_usd", lambda shorts=1: 0.0); monkeypatch.setattr(SC, "_room_new", lambda now: 1)
    def go(lid=LID, good=0, **p):
        st = SC._state(lid); st.pop("rest", None); st.update(now=dict({"ep": "SH9", "scene": 3, "scenes": [3], "about": {}, "tries": SC.TRIES, "since": core.iso(NOW)}, **p), made=[{"ep": f"SH{i}", "scene": i, "at": core.iso(NOW - dt.timedelta(days=2))} for i in range(good)]); SC._keep(lid, st, NOW)
        asked.clear(); return SC.run(lid, NOW), SC._state(lid), list(asked)
    _long(); return go

def test_a_short_of_moved_scenes_begins_without_a_dollar_and_one_with_new_pictures_waits_and_rests(gate, setting):
    setting("FREE_SHORTS_FILM", "1"); r, st, asked = gate(new=[]); assert "tries" in r["why"] and asked == [(ASKS, True)]
    for more in ({"new": [2]}, {}):      # a picture is missing, or nobody has said that none is
        r, st, asked = gate(**more); assert r["skipped"] == "no room" and st["now"] and asked == [(0.0, False)] and SC._rests(st, NOW) and not SC._rests(st, NOW + dt.timedelta(hours=SC.NO_DOLLARS_H, minutes=1))

def test_with_the_cell_at_0_nothing_is_free_and_nothing_rests(gate):
    r, st, asked = gate(new=[]); assert core.DEFAULTS["FREE_SHORTS_FILM"][0] == "0" and r["skipped"] == "no room" and asked == [(0.0, False)] and not st.get("rest")

def test_the_second_short_of_a_film_is_a_free_one_or_waits(gate, setting, monkeypatch):
    setting("FREE_SHORTS_FILM", "2"); monkeypatch.setattr(PA, "short_usd", lambda shorts=1: 99.0)      # dollars enough: it is the month's count that has no second one with new pictures
    assert "tries" in gate(good=1, new=[])[0]["why"] and gate(good=1, new=[1])[0]["skipped"] == "no room" and "tries" in gate(good=0, new=[1])[0]["why"]

def test_a_short_that_rests_holds_no_other_films_short_up_and_a_second_free_one_needs_no_views(gate, setting, monkeypatch):
    other = "SC20261224090000"; setting("FREE_SHORTS_FILM", "1"); _long(other, NOW - dt.timedelta(days=2)); gate(new=[4]); assert SC.due(NOW) == other      # LID's Short is begun, and rests
    setting("FREE_SHORTS_FILM", "2"); monkeypatch.setattr(SC, "views", lambda *_: 0); monkeypatch.setattr(SC, "_shared_machine", lambda: True); day = NOW + dt.timedelta(days=SC.SECOND_AFTER_D + 1)
    for lid in (LID, other): SC._keep(lid, dict(SC._state(lid), now=None, rest="", made=[{"ep": "SH" + lid, "scene": 1, "at": core.iso(NOW)}]), NOW)
    assert SC.due(day) in (LID, other); setting("FREE_SHORTS_FILM", "1"); assert SC.due(day) == ""


def test_a_short_with_a_few_new_pictures_begins_once_the_machine_has_the_dollars_for_those(gate, setting, monkeypatch):
    from whatifs import ownview as OV
    for k, v in {"PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE"}.items(): setting(k, v)
    part = {"own": {"2": [.3, .3], "3": [.3, .3]}, "new": [1, 4], "new_s": {"1": 4.0, "4": 4.0}}; setting("OWN_SCENES_ON", "TRUE"); usd = OV.price(part)["usd"]; assert 0 < usd < PA.SHORT_USD - .05
    for have, begins in ((usd + .01, True), (usd - .01, False)): monkeypatch.setattr(PA, "short_usd", lambda shorts=1: have); r, st, _a = gate(**part); assert ("tries" in str(r.get("why"))) is begins and SC._rests(st, NOW) is (not begins)
    monkeypatch.setattr(PA, "short_usd", lambda shorts=1: usd + .01); assert gate()[0]["skipped"] == "no room"      # nothing chosen: a whole new Short's price
    setting("OWN_SCENES_ON", "FALSE"); r, st, _a = gate(**part); assert r["skipped"] == "no room" and not st.get("rest")      # off = as before


def test_a_short_that_could_not_ask_for_want_of_money_keeps_its_try(gate, setting, monkeypatch):
    from whatifs import ownview as OV
    for k, v in {"PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE"}.items(): setting(k, v)
    monkeypatch.setattr(PA, "short_usd", lambda shorts=1: 99.0); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(SC, "_painted", lambda s: True); monkeypatch.setattr(SC.SF, "_rows", lambda p: {}); monkeypatch.setattr(OV, "choose", lambda *a: None)
    monkeypatch.setattr(SC, "_upright_views", lambda *a: ([], [])); monkeypatch.setattr(FP, "short", lambda lid, s, p, ups, *a: (ups, []))
    for word, asked, tries in (("TRUE", False, 0), ("TRUE", True, 1), ("FALSE", False, 1)):
        setting("OWN_SCENES_ON", word); monkeypatch.setattr(PA, "phone", lambda p, *a, **k: p.update(alive_asked=True) or .3 if asked else .3)
        r, st, _a = gate(tries=0, words_done=True, hook="x", new=[1], own={"2": [.3, .3]}, new_s={}); assert "really moves" in r["waits"] and st["now"]["tries"] == tries and bool(st.get("rest")) is (word == "TRUE" and not asked)
