"""26 Dec 2026: NO 3D STORY SHORT ANY MORE. A Short of a story is a scene of a long film of the stage, drawn again by an upright camera; the road that buys warm 3D pictures and clips begins nothing, whoever asks (cell STORY_3D_ON)."""
from whatifs import core, storyrun as STR, storyshort as ST


def test_the_road_begins_nothing_and_says_why(monkeypatch):
    monkeypatch.setattr(STR, "_run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a 3D story was begun")))
    assert core.DEFAULTS["STORY_3D_ON"][0] == "FALSE"
    for k in ({}, {"force": True}, {"episode_id": "BRK1"}, {"skip_wait": True}):
        r = STR.run(**k); assert r["ok"] is False and r["skipped"] == "no 3D" and "stage" in r["why"]


def test_a_trial_obeys_the_switch_and_only_the_cell_runs_it(monkeypatch, setting):
    seen = []; monkeypatch.setattr(STR, "_run", lambda *a, **k: seen.append(a) or {"ok": True})
    assert not STR.run(rehearse=True)["ok"] and not STR.run(own=600.0)["ok"] and seen == []      # 31 Dec 2026: a trial and a film ordered by hand ask the switch too
    setting("STORY_3D_ON", "TRUE"); assert STR.run()["ok"] and STR.run(rehearse=True)["ok"] and STR.run(own=600.0)["ok"] and len(seen) == 3


def test_no_job_is_started_for_it_either(monkeypatch, setting):
    from whatifs import shorts2 as SH
    import datetime as dt
    now = dt.datetime(2026, 12, 28, 14, 0, tzinfo=dt.timezone.utc)
    for k, v in (("SHORTS_TRACK_ON", "TRUE"), ("PAUSED", "FALSE"), ("SHORTS_NEED_MASTERS", "FALSE"), ("STORY_ON", "TRUE")): setting(k, v)
    monkeypatch.setattr(SH, "voice_waiting", lambda *a, **k: None); monkeypatch.setattr(SH, "extra_due", lambda *a, **k: None); monkeypatch.setattr(SH, "cadence", lambda *a, **k: (True, "due"))
    assert SH.due(now) is False
    setting("STORY_3D_ON", "TRUE"); assert SH.due(now) is True
