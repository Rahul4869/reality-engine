"""26 Dec 2026: NO 3D STORY SHORT ANY MORE. A Short of a story is a scene of a long film of the stage, drawn again by an upright camera; the road that buys warm 3D pictures and clips begins nothing, whoever asks (cell STORY_3D_ON)."""
from whatifs import core, storyrun as STR, storyshort as ST


def test_the_road_begins_nothing_and_says_why(monkeypatch):
    monkeypatch.setattr(STR, "_run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a 3D story was begun")))
    assert core.DEFAULTS["STORY_3D_ON"][0] == "FALSE"
    for k in ({}, {"force": True}, {"episode_id": "BRK1"}, {"skip_wait": True}):
        r = STR.run(**k); assert r["ok"] is False and r["skipped"] == "no 3D" and "stage" in r["why"]


def test_a_rehearsal_a_film_ordered_by_hand_and_the_cell_still_run_it(monkeypatch, setting):
    seen = []; monkeypatch.setattr(STR, "_run", lambda *a, **k: seen.append(a) or {"ok": True})
    assert STR.run(rehearse=True)["ok"] and STR.run(own=600.0)["ok"]
    setting("STORY_3D_ON", "TRUE"); assert STR.run()["ok"] and len(seen) == 3
