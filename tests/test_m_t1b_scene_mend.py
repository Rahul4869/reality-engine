"""T1b of job 26 (DE; F1, F34): a Short held at its finished file ONLY for a jump inside a named scene has that scene made again, once, through
the file mend's own money door, and is judged again; a missing scene is not mended there (F35); the scene words travel from shortab's problem
text through the check's evidence to the mend's reading of them."""
from whatifs import core
from tests.test_audit_15dec import _made_short, _specials, PASS, T0

JUMP = "8 scenes found on the file, the plan holds 7 (an unplanned jump at 9.4 s inside scene 3)"
MISSING = "scene 3 (planned at 7.5 s) is missing: no cut within 0.2 s of its start"


def _judge_calibrated():
    """This file meets the real public door (it is not a legacy file): the film judge is calibrated, as its own calibration run would write it."""
    from whatifs import publicdoor as DOOR, formats as FMT
    from whatifs import filmjudge as FJ_D          # JOB 39: the design row below
    for f in [x for x in FMT.SHORTS if x != "D"] + ["D"]:      # STAGE 1 D12 (job 30 E10): a Short asks the judge of its OWN form - the judge here is calibrated for every form of the table, as tests/test_m9_public_door.py plants it
        DOOR._put("JUDGE-" + f, DOOR.CALIBRATED, "pass", {"form": "test", "version": DOOR._judge_version() or "t1b", "mark": 1, "marks": [], "rupees": 0, "run": "t1b"})
        DOOR._put(f"JUDGE-{f}-design", FJ_D.DESIGN_FEATURE, "pass", {"form": f, "door_version": DOOR._judge_version(), "design_version": FJ_D.design_version(), "marks": "test", "rupees": 0, "run": "t1b"})          # JOB 39: the M4 caller patch - the door also needs a passing design row (filmjudge.design_ready)
        from whatifs import stillsproof as SPF_J; DOOR._put(DOOR.STILLS_EP, DOOR.STILLS_PROOF, "pass", {"version": SPF_J.version(), "marks": "test", "rupees": 0, "run": "t"})      # MOVED BY JOB 45: the door also needs a passing stills proof row


def _scenes_once(monkeypatch, problems):
    """shortab.scenes_report says `problems` on its first measure, then what the file really holds."""
    from whatifs import shortab as AB
    real, n = AB.scenes_report, {"k": 0}
    def rep(path, pl, fmt):
        n["k"] += 1; r = real(path, pl, fmt)
        if n["k"] == 1: r = dict(r, problems=list(problems))
        return r
    monkeypatch.setattr(AB, "scenes_report", rep)
    return n


def test_a_file_held_for_one_jump_inside_scene_k_has_scene_k_made_again_once(monkeypatch, setting):
    from whatifs import shorts2 as SH
    spy = _made_short(monkeypatch, setting, [PASS]); n = _scenes_once(monkeypatch, [JUMP]); _judge_calibrated()
    asked = []; real_ok = SH._budget_ok; seen = []; real_redo = SH._file_redo
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), real_ok(est, now))[1])      # desk A3: the stand-in takes the run's day
    monkeypatch.setattr(SH, "_file_redo", lambda gf, sg, pl: (lambda r: (seen.append((pl, r)), r)[1])(real_redo(gf, sg, pl)))
    r = SH.run(force=True, publish=False, now=T0); ep = r["id"]
    row = _specials(ep)[0]
    assert r.get("ok") and not str(row["status"]).startswith("FILE_HELD") and n["k"] == 2, (row["status"], n["k"])      # judged again, and passed
    assert len(seen) == 1 and seen[0][1], seen                                     # one mend
    pl, redo = seen[0]
    scene3 = {int(s["i"]) for s in pl["shots"] if s.get("scene") == 2 and s.get("src") not in ("same", "loop")}
    assert scene3 and scene3 <= set(redo) and all(int(s["i"]) in scene3 or (int(s["i"]) - 1 in redo) for s in pl["shots"] if int(s["i"]) in redo), (redo, scene3)
    again = {int(sd.split("|")[1]) for sd, _ in spy["stills"] if sd.endswith("|file")}
    assert again and again <= set(redo), (again, redo)
    assert asked, "the money door was not asked"
    assert [l for l in spy["log"] if "held at its finished file (short_scenes) - shot(s)" in l], spy["log"][-6:]
    assert ep in SH._FILE_MENDED
    core.flush_costs()                                                             # the newest cost rows wait in the buffer until six are due
    rows = [(x.get("role"), x.get("item"), x.get("inr")) for x in core.store().rows("Cost_Log") if x.get("episode_id") == ep]
    assert SH.FILE_MEND in {str(r[0]).split(":")[0] for r in rows}, rows


def test_a_missing_scene_is_not_mended_here(monkeypatch, setting):
    """F35: a planned scene with no cut is not a scene to make again - the hold stands as before, nothing is bought again."""
    from whatifs import shorts2 as SH
    pl = {"shots": [{"i": 0, "src": "picture", "scene": 0, "picture": "a"}, {"i": 1, "src": "picture", "scene": 1, "picture": "b"},
                    {"i": 2, "src": "picture", "scene": 2, "picture": "c"}, {"i": 3, "src": "loop", "scene": 2}], "seconds": 20}
    assert SH._file_redo({"ok": False, "failed": [("short_scenes", MISSING)]}, PASS, pl) == {}
    assert SH._file_redo({"ok": False, "failed": [("short_scenes", MISSING + "; " + JUMP)]}, PASS, pl) == {}       # every problem must name a jump in a scene
    assert SH._file_redo({"ok": False, "failed": [("short_scenes", "8 scenes (format A: 7 to 10)")]}, PASS, pl) == {}
    spy = _made_short(monkeypatch, setting, [PASS]); _scenes_once(monkeypatch, [MISSING]); _judge_calibrated()
    r = SH.run(force=True, publish=False, now=T0); ep = r["id"]
    assert str(_specials(ep)[0]["status"]).startswith("FILE_HELD") and not [sd for sd, _ in spy["stills"] if sd.endswith("|file")]


def test_the_scene_words_travel(monkeypatch, setting):
    """shortab's own words for a jump (scenes_report) -> contract.p_short_scenes's evidence -> _file_redo's reading: one test pins both ends."""
    from whatifs import shorts2 as SH, shortab as AB, contract as CON
    pl = {"scenes": [{"start": 3.0 * k} for k in range(8)], "shots": [{"i": k, "src": "picture", "scene": k, "picture": "abcdefgh"[k], "start": 3.0 * k} for k in range(8)],
          "seconds": 24, "loop_at": 24}
    monkeypatch.setattr(AB, "cuts_of", lambda path, until, strength=False: [(3.0 * k, 0.5) for k in range(1, 8)] + [(7.5, 0.5)])
    rep = AB.scenes_report("f.mp4", pl, "A")
    assert any("inside scene 3" in p for p in rep["problems"]), rep["problems"]
    monkeypatch.setattr(CON, "_ab_file", lambda ctx: ({"path": "f.mp4", "plan": pl, "format": "A"}, None))
    import cv2
    class Cap:
        def __init__(self, *a): pass
        def get(self, k): return 720.0 if k == cv2.CAP_PROP_FRAME_COUNT else 30.0
        def release(self): pass
    monkeypatch.setattr(cv2, "VideoCapture", Cap)
    status, ev = CON.p_short_scenes({})
    assert status == CON.FAIL and "inside scene 3" in ev, ev
    redo = SH._file_redo({"ok": False, "failed": [("short_scenes", ev)]}, PASS, pl)
    assert set(redo) == {2}, redo                         # scene 3's own picture (every shot here is a picture of its own)
