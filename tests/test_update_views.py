"""UPDATE 1 U17 (13 Dec 2026): the biggest and fastest AI-made channels change the picture every 1.2 to 2 seconds; a scenes Short showed one picture a
scene (3 to 4 s). Each scene is cut into views of about SHORT_VIEW_S (1.8 s) - the same picture or clip in a new framing - and nothing is bought."""
from tests.test_job3_short_formats import made_a, script
from whatifs import costguard as CG, core, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT


def test_the_cell_ships_at_1_8_seconds():
    assert core.DEFAULTS["SHORT_VIEW_S"][0] == "1.8"


def test_every_scene_is_cut_into_views_of_about_1_8_s_and_nothing_more_is_bought(setting):
    import tempfile
    from tests.test_job3_short_formats import live
    live(setting); setting("SHORT_VIEW_S", "0"); sc = script(); tl = SH.voice(sc, "SHV1", tempfile.mkdtemp())["timeline"]
    before = SEAT.shape(SH.plan(sc, tl, "A"), sc, "A")
    setting("SHORT_VIEW_S", "1.8"); after = SEAT.shape(SH.plan(sc, tl, "A"), sc, "A")
    assert after["scenes"] == before["scenes"] and after["sounds"] == before["sounds"] and after["loop_at"] == before["loop_at"]      # the scenes, labels, sounds as planned
    body = [s for s in after["shots"] if s.get("src") != "loop"]
    assert len(body) > len([s for s in before["shots"] if s.get("src") != "loop"])
    assert max(float(s["end"]) - float(s["start"]) for s in body) <= 1.8 * 1.2 + 0.01
    per10 = 10.0 * len(body) / float(after["loop_at"]); assert per10 >= 5.0, per10                    # 5 to 9 changes per 10 s, as the winners
    k = lambda pl: [s.get("type") for s in pl["shots"] if s.get("src") not in ("same",)]
    assert k(after) == k(before) and not after.get("seat")                                           # no still turned into a paid clip by the seat
    assert CG.total(CG.lines("short", fmt="A", shots=after["shots"], seconds=after["seconds"])) == CG.total(CG.lines("short", fmt="A", shots=before["shots"], seconds=before["seconds"]))
    for s in body:
        if s.get("src") == "same":
            assert s["of"] < s["i"] and after["shots"][s["of"]].get("part") is None and after["shots"][s["of"]]["src"] != "same"
            assert (s.get("move") in SEAT.STILL_MOVES) if s["type"] == "still" else s["zoom"] == (AB.VIEW_ZOOM if s["part"] % 2 else 1.0)


def test_off_is_one_picture_a_scene_as_before(setting):
    setting("SHORT_VIEW_S", "0")
    shots = [{"i": 0, "start": 0.0, "end": 4.0, "type": "kling", "src": "picture"}, {"i": 1, "start": 4.0, "end": 8.0, "type": "still", "src": "picture", "move": "orbit"}]
    assert AB.views(shots) is shots
    setting("SHORT_VIEW_S", "1.8"); out = AB.views(shots)
    assert [(s["start"], s["end"], s.get("src")) for s in out] == [(0.0, 1.33, "picture"), (1.33, 2.67, "same"), (2.67, 4.0, "same"), (4.0, 5.33, "picture"), (5.33, 6.67, "same"), (6.67, 8.0, "same")]
    assert out[0]["scene_s"] == 4.0 and out[1]["zoom"] == AB.VIEW_ZOOM and out[2]["zoom"] == 1.0 and out[4]["move"] == "push_parallax" and out[4]["detail"] and not out[5]["detail"]


def test_a_made_short_with_views_passes_its_scene_count_and_shows_more_cuts(tmp_path, setting):
    setting("SHORT_VIEW_S", "1.8")
    sc, v, pl, m, wd = made_a(tmp_path, setting, ep="SHV2")
    from whatifs import contract as CON
    ctx = {"ep": "SHV2", "short": {"script": sc, "format": "A"}, "short_file": {"path": m["path"], "units": v["timeline"]["units"], "plan": pl, "format": "A"}}
    r = AB.scenes_report(m["path"], pl, "A"); assert r["problems"] == [] and r["found"] == len(pl["scenes"]), r
    every = [c for c in AB.cuts_of(m["path"], float(pl["loop_at"]) - 0.1) if c > 0.15]
    assert len(every) > len(pl["scenes"]) - 1, (every, pl["scenes"])                                   # views are seen on the file as cuts
    assert m["pictures"] <= len(pl["scenes"]) + 1                                                       # no new picture made for a view
    res = CON.p_short_scenes(ctx); assert res[0] == CON.PASS, res
