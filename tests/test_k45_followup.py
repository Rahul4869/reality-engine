"""K45 item 1: a scene Short that takes off gets its follow-up: the next unused scene of its film, and the nearest waiting idea goes first. Offline, on the scene road of test_scenecut_26dec."""
import datetime as dt, json

import pytest
from whatifs import breakout as B, comicfilm as CF, core, ladder as LAD, publicdoor as DOOR, scenecut as SC, setfilm as SF, setplan as SPL, shorts2 as SH
from tests.test_scenecut_26dec import LID, LINE_S, GAP, NOW, _kept, _long, film, road      # noqa: F401 (road is a fixture)

H = dt.timedelta(hours=1)


def two_scenes():
    """A longer harness film with a second question and answer on the roof: two scenes can be cut of it."""
    script, voice = film(n=36, answer=34)
    for i, said in ((26, "So where did the spoon go now?"), (27, "The spoon hides, and it hides well.")):
        script["lines"][i]["say"] = said; line = voice["clock"]["lines"][i]; ws = said.split(); d = LINE_S / len(ws); a = i * (LINE_S + GAP)
        for k in range(line["first"], line["last"] + 1):
            j = k - line["first"]; w = voice["clock"]["words"][k]
            w.update(w=ws[j] if j < len(ws) else "", t0=round(a + min(j, len(ws)) * d, 3), t1=round(a + min(j + 1, len(ws)) * d, 3))
    return script, voice


def _ideas():
    SPL._row(CF.PAPER, LID, NOW - 40 * H, json=json.dumps({"id": LID, "step": "done", "plan": {"world": "home", "form": "comedy"}}))
    for iid, when, title, world in (("I1", NOW - 30 * H, "What if the sea were jelly?", "sea"), ("I2", NOW - 20 * H, "What if your bed could walk?", "home")):
        SPL._row(CF.IDEA, iid, when, json=json.dumps({"title": title, "state": "waiting", "world": world, "form": "comedy"}))


def _first(iid): return bool(json.loads(next(r for r in core.store().rows("Stories") if r.get("id") == iid and r.get("kind") == CF.IDEA)["json"]).get("first"))
def _row(ep): return next(r for r in core.store().rows("Specials") if r.get("id") == ep)
def _orders(): return core.store().rows(LAD.QUEUE)
def _card(): return next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "breakout")
def _made(): return [x for x in SC._state(LID)["made"] if not x.get("failed")]


def _hit(tmp_path, kept):
    """The first scene Short is made and takes off three hours later."""
    _long(); _kept(tmp_path, *kept); _ideas()
    first = SC.run(LID, NOW); assert first["ok"], first
    core.store().update("Specials", "id", first["id"], {"yt_id": "vidS1", "status": "POSTED"})
    assert SC.due(NOW + H) == ""                                                          # by the ordinary rules a second scene waits days
    assert LAD.order_followup(first["id"], "vidS1", 4000.0, 900.0, 24, NOW + 3 * H)
    return first["id"]


def test_the_next_unused_scene_is_cut_within_the_clock_and_the_order_is_done(road, tmp_path, setting):
    ep = _hit(tmp_path, two_scenes())
    said = _card()["text"]
    assert "same film" in said and "new subject" not in said and "a day" not in said and "What if your bed could walk?" in said, said
    assert _first("I2") and not _first("I1")                                              # the waiting idea of its world goes first
    assert SC.due(NOW + 4 * H) == LID
    got = SC.run(LID, NOW + 4 * H)
    assert got["ok"] and got["id"] != ep, got
    row = _row(got["id"])
    assert f"follow_up={ep}" in row["turns"] and SC.scene_of(row) == LID and SC.mark(row)[1] != SC.mark(_row(ep))[1]
    assert SC.post_wait(row, NOW + 4 * H) == ""                                           # it does not wait the days of an ordinary second scene
    q, = _orders(); assert q["status"] == "DONE" and q["done"] == got["id"], q
    said = _card()["text"]; assert row["title"] in said and "What if your bed could walk?" in said, said
    assert LAD.order_followup(ep, "vidS1", 9000.0, 900.0, 48, NOW + 5 * H) is None        # never twice for one order
    assert SC.due(NOW + 5 * H) == "" and len(_made()) == 2 and len(road) == 2


def test_a_film_with_no_unused_scene_only_puts_the_idea_first(road, tmp_path):
    ep = _hit(tmp_path, film())
    assert SC.due(NOW + 4 * H) == LID
    got = SC.run(LID, NOW + 4 * H)
    assert not got.get("ok") and len(_made()) == 1 and len(road) == 1, got
    q, = _orders(); assert q["status"] == "DONE" and not q["done"].startswith("SH") and _first("I2"), q
    said = _card()["text"]; assert "No unused scene" in said and "no follow-up Short" in said, said
    assert SC.due(NOW + 5 * H) == ""


def test_a_pause_a_full_month_a_shut_door_and_his_stop_hold_it_as_they_hold_every_short(road, tmp_path, setting, monkeypatch):
    ep = _hit(tmp_path, two_scenes())
    setting("PAUSED", "TRUE"); assert SC.due(NOW + 4 * H) == ""
    setting("PAUSED", "FALSE"); setting("SCENE_SHORTS_MONTH", "1"); assert SC.due(NOW + 4 * H) == ""      # the month's scene Shorts are made
    setting("SCENE_SHORTS_MONTH", "20"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (False, "a door is shut"))
    got = SC.run(LID, NOW + 4 * H); q, = _orders()
    assert got.get("skipped") == "no room" and len(road) == 1 and q["status"] == "ORDERED" and "a door is shut" in q["plan"], (got, q)
    assert SC.hurried(NOW + 5 * H) is False                                               # a try that found no room does not hold up the long film
    B._answer({}, f"BREAKOUT NO {ep}")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    assert not SC.run(LID, NOW + 12 * H)["ok"] and SC._state(LID)["now"] is None and len(road) == 1      # his Stop: the scene begun for it is left
    assert SC.due(NOW + 12 * H) == ""


def test_the_sets_job_draws_an_owed_follow_up_before_the_next_step_of_a_long_film(road, tmp_path, monkeypatch):
    _hit(tmp_path, two_scenes()); ran = []
    monkeypatch.setattr(CF, "due", lambda now=None: True); monkeypatch.setattr(CF, "run", lambda *a, **k: ran.append("comic") or {"ok": True})
    monkeypatch.setattr(SC, "run", lambda lid, now=None, but=(): ran.append(lid) or {"ok": True})
    assert SC.hurried(NOW + 4 * H) is True
    SF.run(NOW + 4 * H)
    assert ran == [LID], ran


def test_with_scene_shorts_off_the_card_promises_none(road, tmp_path, setting):
    _long(); _kept(tmp_path, *film()); _ideas(); first = SC.run(LID, NOW); setting("SCENE_ON", "FALSE")
    assert LAD.order_followup(first["id"], "vidS1", 4000.0, 900.0, 24, NOW + 3 * H)
    assert "switched off" in _card()["text"] and "no follow-up Short" in _card()["text"] and _orders()[0]["status"] == "DONE"
