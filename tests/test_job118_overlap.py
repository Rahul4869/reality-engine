"""JOB 118 point 1: while the film in hand only waits for an outside answer, a job carries the next film one step; at most three open, the eldest first. Fake mode, the film's making stood in."""
import datetime as dt, json

import pytest

from whatifs import comicfilm as CF, core, models as M, scenecut as SC, setfilm as SF, stagejob as SJB

NOW = dt.datetime(2026, 12, 2, 9, 0, tzinfo=dt.timezone.utc)
H = dt.timedelta(hours=1)


def idea(k): return {"ts": core.iso(NOW - dt.timedelta(days=9 - k)), "kind": "comicidea", "id": f"idea-{k}", "json": json.dumps({"title": f"Film {k}", "wish": "a kettle that flies", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})}


@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    setting("COMIC_ON", "TRUE"); setting("COMIC_FILMS_MONTH", "28"); setting("COMIC_WEEK_FIRST", "7"); setting("COMIC_WEEK_THEN", "7"); setting("COMIC_OPEN_MOST", "3"); setting("COMIC_LINE", "0")
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); core.store().append("Stories", [idea(k) for k in range(6)])
    did, how = [], {}
    def make(p, wd, now, have=None):
        did.append(p["title"]); raise how.get(p["title"], lambda: M.BatchLater("its order is out"))()
    monkeypatch.setattr(CF, "make", make)
    return did, how


def papers(): return {p["title"]: p for p in CF.open_films()}


def test_a_film_that_waits_for_its_order_lets_the_next_one_go_a_step_and_three_are_the_most(road):
    did, _how = road
    assert CF.due(NOW) == "film"; CF.run(NOW); assert did == ["Film 0", "Film 1"]      # the order of the first is out: the same job carries the next, one more and no further
    CF.run(NOW + H / 4); assert did == ["Film 0", "Film 1", "Film 2"] and len(CF.open_films()) == 3
    assert CF.due(NOW + H) == "" and CF.run(NOW + H)["ok"] is False and len(CF.open_films()) == 3      # all three wait: no fourth


def test_the_eldest_goes_first_once_its_answer_may_be_read(road):
    did, _how = road
    CF.run(NOW); assert did == ["Film 0", "Film 1"]
    del did[:]; CF.run(NOW + 5 * H); assert did[0] == "Film 0" and CF.current()["title"] == "Film 0"      # both may be read again


def test_the_eldest_is_the_film_begun_first_wherever_its_day_is_written(road):
    def row(fid, ts, **p): return {"ts": core.iso(ts), "kind": CF.PAPER, "id": fid, "json": json.dumps(dict({"id": fid, "title": fid, "step": "script"}, **p))}
    core.store().append("Stories", [row("SCahead", NOW - 99 * H, begun=core.iso(NOW)), row("SCidea", NOW - 5 * H)])      # written ahead long ago and begun now; begun five hours ago from an idea
    assert [p["id"] for p in CF.open_films()] == ["SCidea", "SCahead"] and CF.current()["id"] == "SCidea"


def test_a_wait_for_our_money_holds_the_next_film_back(road):
    did, how = road
    how["Film 0"] = lambda: CF.Waits("money: the month's is spent")
    CF.run(NOW); assert CF.due(NOW + H) == "" and did == ["Film 0"] and len(CF.open_films()) == 1


def test_a_killed_job_leaves_both_films_whole(road):
    did, how = road
    class Killed(BaseException): pass
    how["Film 1"] = Killed
    with pytest.raises(Killed): CF.run(NOW)      # the job carries Film 0, then dies in Film 1
    first = papers()["Film 0"]; assert set(papers()) == {"Film 0", "Film 1"} and first["after"] and papers()["Film 1"]["step"]
    del how["Film 1"]; del did[:]; CF.run(NOW + H); assert did[0] == "Film 1" and papers()["Film 0"] == first


def test_the_drawing_machines_take_a_film_that_is_not_the_eldest(road):
    CF.run(NOW)
    p, why = SJB._film(papers()["Film 1"]["id"], NOW + H); assert why == "" and p["title"] == "Film 1"


def test_a_due_scene_short_gets_a_job_while_films_would_take_every_one(road, monkeypatch):
    did, _how = road
    monkeypatch.setattr(SC, "due", lambda now=None, but=(): "SCX"); cut = []
    monkeypatch.setattr(SC, "run", lambda lid, now=None: cut.append(lid) or {"ok": True}); monkeypatch.setattr(SC, "hurried", lambda now=None: False)
    SF.run(NOW); assert did[0] == "Film 0" and not cut      # no film is in the making: one is begun
    SF.run(NOW + H / 2); assert cut == ["SCX"] and "Film 2" not in did      # the eldest rests: its slot is the Short's before a younger film's
    SF.run(NOW + 9 * H); assert cut == ["SCX"] and did[-2:] == ["Film 0", "Film 1"]      # the eldest may go on: its job is never given away


def test_a_younger_film_never_makes_the_eldest_wait(road, monkeypatch):
    did, how = road; rest = lambda h: CF._keep(dict(CF.current(), after=core.iso(NOW + h * H)))
    how["Film 0"] = lambda: CF.Waits("the next job goes on with it"); CF.run(NOW); del did[:]
    for h, want in ((0.5, ""), (1.9, ""), (2.1, "film")):      # a younger film's job lasts up to an hour and a half, and no other starts for two
        rest(h); assert CF.due(NOW) == want, h
    rest(1); CF.run(NOW); assert did == []
    CF._keep(dict(CF.current(), after=core.iso(NOW + 20 * H), holds="money")); assert CF.runnable(NOW) is None and not CF.may_begin(NOW)      # what comes in is the eldest's


def test_one_is_the_most_as_before(road, setting):
    did, _how = road; setting("COMIC_OPEN_MOST", "1")
    CF.run(NOW); assert did == ["Film 0"] and CF.due(NOW + H / 4) == ""


def test_a_younger_film_is_begun_only_when_it_is_directed(road, monkeypatch, setting):
    from whatifs import flowplan as FP
    did, _how = road; CF.run(NOW); CF._close(papers()["Film 1"], "broken: a test", NOW); setting("COMIC_LINE", "2"); setting("PAINTED_ON", "TRUE"); monkeypatch.setattr(FP, "on", lambda: True)
    line = []; monkeypatch.setattr(CF, "_line", lambda: line); monkeypatch.setattr(CF, "_hit_next", lambda: None)
    assert not CF.may_begin(NOW)      # nothing stands in the line
    line.append({"id": "SCLINE", "step": "voiced"}); assert not CF.may_begin(NOW)
    line[0]["step"] = "directed"; assert CF.may_begin(NOW)


def test_the_money_holds_with_two_films_open_and_the_elder_asks_first(monkeypatch):
    """Two films in the making, Rs 1,000 left: the elder still needs 400, the younger 500."""
    from whatifs import governor as G, outbook as OB
    films = [{"id": "SCELD"}, {"id": "SCYOUNG"}]; paid = {"SCELD": 300.0, "SCYOUNG": 200.0}
    monkeypatch.setattr(G, "road", lambda name: CF); monkeypatch.setattr(CF, "open_films", lambda: films); monkeypatch.setattr(CF, "_had", lambda fid: paid.get(fid, 0.0)); monkeypatch.setattr(CF, "stop", lambda p, *a: 700.0)
    monkeypatch.setattr(CF, "_line", lambda: []); monkeypatch.setattr(G, "S", lambda k, t=str: {"COMIC_ON": True, "SET_ON": False}.get(k, core.S(k, t)))
    monkeypatch.setattr(OB, "others_inr", lambda **k: 0.0); monkeypatch.setattr(OB, "held", lambda ref: ({}, set())); monkeypatch.setattr(G, "begun_shorts", lambda now=None: []); monkeypatch.setattr(G, "production_room_inr", lambda: 1000.0)
    monkeypatch.setattr(G, "long_first", lambda: True); kept = [2]; monkeypatch.setattr(G, "long_kept", lambda now=None, **k: kept[0])
    from whatifs import setplan as SPL
    monkeypatch.setattr(SPL, "alone", lambda: None)
    assert G.film_room_inr("SCELD") == 1000.0      # the younger one's rest is never kept from the elder
    assert G.film_room_inr("SCYOUNG") == 600.0      # the elder's 400 are
    assert G.film_room_inr() == 1000.0      # both stand among the films long_kept keeps for: not taken twice
    kept[0] = 1; assert G.film_room_inr() == 500.0      # it keeps for one: the younger one's rest is kept here
    kept[0] = 0; assert G.film_room_inr() == 100.0
    assert G._line_ids() == ["SCYOUNG"] and G._begun_fid() == "SCELD"      # what both have paid counts in the month's sums
