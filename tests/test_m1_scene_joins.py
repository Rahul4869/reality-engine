"""T1 (job 26): the scene count of a made Short is strict - every planned scene start has its cut, and a jump inside a scene is named."""
from whatifs import shortab as AB

STARTS = [0.0, 3.3, 6.6, 9.9, 13.2, 16.5, 19.8, 23.1]


def _plan():
    sc = [{"start": a, "end": (STARTS[k + 1] if k + 1 < len(STARTS) else 26.0)} for k, a in enumerate(STARTS)]
    return {"scenes": sc, "shots": [dict(s) for s in sc], "loop_at": 26.0, "seconds": 28.0}


def _cuts(monkeypatch, cuts):
    monkeypatch.setattr(AB, "cuts_of", lambda path, until, strength=False: [(c, 0.3) if strength else c for c in cuts if c < until])


def test_a_missing_scene_fails_even_when_a_flash_fills_the_count(monkeypatch):
    _cuts(monkeypatch, [3.3, 6.6, 7.9, 9.9, 16.5, 19.8, 23.1])          # no cut near 13.2; a flash at 7.9 makes the count right
    r = AB.scenes_report("x.mp4", _plan(), "A")
    assert r["found"] == r["planned"] == 8, r
    assert any("scene 5 (planned at 13.2 s) is missing: no cut within 0.2 s of its start" in x for x in r["problems"]), r


def test_an_extra_jump_inside_a_scene_still_fails_and_names_its_scene(monkeypatch):
    _cuts(monkeypatch, [3.3, 6.6, 7.9, 9.9, 13.2, 16.5, 19.8, 23.1])
    r = AB.scenes_report("x.mp4", _plan(), "A")
    assert any(x == "9 scenes found on the file, the plan holds 8 (an unplanned jump at 7.9 s inside scene 3)" for x in r["problems"]), r
    assert r["extra"] == [(7.9, 3)], r
