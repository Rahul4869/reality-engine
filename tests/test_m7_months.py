"""JOB M7: faults found by living 1 January to 31 March (tools/m7_months.py). Offline, WI_FAKE=1; every film and word here is invented."""
import datetime as dt, json

from whatifs import core

NOW = dt.datetime(2027, 2, 3, 19, 0, tzinfo=dt.timezone.utc)


# ------------------------------------------------------------------ 1. the ideas ran out after the 24 wishes of our own: no long film after 31 January
def _kept(CI, n, wish, state="taken"):
    core.store().append("Stories", [{"ts": core.iso(NOW - dt.timedelta(days=90 - n)), "kind": CI.IDEA, "id": f"CIm7-{n}",
                                     "json": json.dumps({"title": f"What If You Filed Report Number {n}", "wish": wish, "state": state})}])

def _idea(wish):
    return {"title": "What If You Waved At Every Bus", "wish": wish, "engine": "grows", "palette": "warm", "opening": "thing", "ending": "gift",
            "rule": "every wave is answered", "catch": "one wave a day is lost", "stakes": "your home", "pitch": "x"}

def test_a_wish_of_long_ago_may_be_told_again(setting):
    from whatifs import comicidea as CI
    setting("WORLDS_ON", "FALSE"); setting("CLICK_RULES_ON", "FALSE")
    for n, w in enumerate(CI.OWN_WISHES): _kept(CI, n, w)      # every wish of our own has had its film
    stand, out = CI.screen([_idea(CI.OWN_WISHES[0])])
    assert [i["wish"] for i in stand] == [CI.OWN_WISHES[0]], out

def test_the_wish_of_a_late_film_or_of_a_waiting_idea_is_still_not_told_twice(setting):
    from whatifs import comicidea as CI
    setting("WORLDS_ON", "FALSE"); setting("CLICK_RULES_ON", "FALSE")
    _kept(CI, 0, CI.OWN_WISHES[0], state="waiting")      # the oldest of all, and it still waits
    for n, w in enumerate(CI.OWN_WISHES[1:], 1): _kept(CI, n, w)
    for wish in (CI.OWN_WISHES[0], CI.OWN_WISHES[-1], CI.OWN_WISHES[-CI.WISH_AGAIN]):
        stand, out = CI.screen([_idea(wish)])
        assert stand == [] and "wish" in out[0][1], (wish, out)

def test_the_window_leaves_a_full_stock_a_free_wish_of_our_own(setting):
    from whatifs import comicidea as CI
    setting("COMIC_FILMS_MONTH", "20")
    assert CI.stock() + CI.WISH_AGAIN < len(CI.OWN_WISHES)


# ------------------------------------------------------------------ 2. a paper paid to its last step was refused because the mend of its refused shot rows had no room
def test_no_room_for_the_mend_of_the_shot_rows_leaves_it_out_and_the_paper_stands(tmp_path, setting):
    from whatifs import comicwrite as CW
    from tests import test_comicwrite as T
    setting("COMIC_DRAWER", "cutout")
    w = T.Shooter()      # a refused row in each part of the shot table
    spent = lambda ep: CW.STOP_INR - CW.KEEP_INR - 0.01 if T.steps(w).count("shots") == 3 else 0.0      # after the table, not a rupee for its mend
    got = CW.run(T.IDEA, "E-m7", ask=w, spent=spent, work=str(tmp_path))
    assert "reshoot" not in T.steps(w) and CW.rows_faults(got["rows"], got["lines"]) == []      # stood in for by code, as a row the mend did not mend
    assert not [r for r in got["rows"] if r["kind"] == "dance"]


def test_the_stage_writer_too_goes_on_without_the_mend_of_its_rows(tmp_path):
    from whatifs import comicwrite as CW, stagewrite as ST
    from tests import test_stagewrite as TS
    def shots(prompt):
        got = TS.Planted().shots(prompt); got["rows"][1] = dict(got["rows"][1], camera={"view": "nowhere"}); return got      # one refused row in each part
    w = TS.Planted(shots=shots)
    spent = lambda ep: CW.STOP_INR - CW.KEEP_INR - 0.01 if w.steps().count("shots") == 3 else 0.0
    purse, book = TS.box(tmp_path, spent=spent)
    got = ST.run(TS.SPINE, TS.paper(), [{"name": "spoons", "line": 0}], book, purse, w)
    assert "reshoot" not in w.steps() and got["rows"] and TS.hard(got) == []


# ------------------------------------------------------------------ 3. no Short could be made and the card blamed the films: "no film has a scene to draw now", with SCENE_ON FALSE and no 3D story
def test_the_card_of_the_missing_shorts_names_the_switch_that_stops_them(setting, monkeypatch):
    from whatifs import facts, governor as G
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SCENE_ON", "FALSE"), ("STORY_3D_ON", "FALSE")): setting(k, v)
    monkeypatch.setattr(G, "shorts_plan", lambda now=None: 20); said = []
    monkeypatch.setattr(facts, "_say", lambda key, text: said.append(text))
    facts._shorts(NOW + dt.timedelta(days=20))
    assert len(said) == 1 and "SCENE_ON" in said[0] and "no film has a scene" not in said[0], said
    setting("SCENE_ON", "TRUE"); del said[:]
    facts._shorts(NOW + dt.timedelta(days=20))
    assert len(said) == 1 and "no film has a scene to draw now" in said[0] and "SCENE_ON" not in said[0], said
