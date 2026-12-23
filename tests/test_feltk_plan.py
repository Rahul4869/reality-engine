"""FELTK 2 to 4 (23 Dec 2026): the plan of ONE ORDEAL, by code from its script and the real voice: eight shots, one clip each, a clip that goes on starts on the last frames of the one before and the
camera goes on with it, the worst on the screen in the last 12%. And the length and the pace of this form: recorded, not held."""
import json, os
import pytest
from whatifs import core, felt as FELT, filmjudge as FJ, governor as G, looks as LK, ordeal as ORD, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _films(): return json.load(open(os.path.join(ROOT, "whatifs", "data", "ordeal_offline.json"), encoding="ascii"))


@pytest.fixture(autouse=True)
def _the_form(monkeypatch, setting):
    setting("FELT_FORM_ON", "TRUE"); setting("FELT_LONG_ON", "FALSE"); setting("SHORT_WPS", core.DEFAULTS["SHORT_WPS"][0]); setting("SHORT_CLIP_KIND", core.DEFAULTS["SHORT_CLIP_KIND"][0])
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 12 * LK.clip_s())


def _tl(sc, word=1 / 3.0, tail=0.35):
    """The voice's timeline as felt.breathe leaves it: every word `word` long, the hush with the hit behind shot 1, the held breath before the worst shot."""
    t, us = 0.05, []; ends = [0]
    for s in sc["shots"]: ends.append(ends[-1] + len(s["say"].split()))
    k = 0
    for b in sc["beats"]:
        ws = []
        for w in b["line"].split():
            t += 0.8 if k == ends[1] else 0.9 if k == ends[sc["worst"] - 1] else 0.0; ws.append({"w": w, "s": round(t, 3), "e": round(t + word * 0.95, 3)}); t += word; k += 1
        us.append({"text": b["line"], "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws})
    return {"units": us, "duration": round(t + tail, 3)}


def _plan(film=0, **k): sc = FELT.carry(_films()[film]); return sc, SH.plan(sc, _tl(sc, **k), "D")


def test_eight_shots_and_the_loop_cover_every_second():
    sc, pl = _plan(); ss = pl["shots"]; assert [s["src"] for s in ss] == ["picture", "picture", "chain", "picture", "picture", "chain", "chain", "chain", "loop"]
    assert ss[0]["start"] == 0.0 and ss[-1]["end"] == pl["seconds"] and all(a["end"] == b["start"] for a, b in zip(ss, ss[1:])) and 26 <= pl["seconds"] <= 34, pl["seconds"]
    assert [s["kind"] for s in ss[:-1]] == [s["kind"] for s in sc["shots"]] and [s.get("after") for s in ss[:-1]] == [None, None, 1, None, None, 4, 5, 6]
    assert all(s["buy"] == LK.clip_s() for s in ss[:-1]) and ss[-1]["end"] - ss[-1]["start"] <= ORD.LOOP_S + 0.35


def test_the_hit_stands_by_second_two_and_the_worst_to_the_end():
    sc, pl = _plan(); f = pl["felt"]; assert 1.2 <= pl["shots"][1]["start"] <= 2.1 and f["flip"]["shot"] == 1 and f["flip"]["hush"][1] == pl["shots"][1]["start"] and 0.3 <= f["flip"]["hush"][1] - f["flip"]["hush"][0]
    w = pl["shots"][sc["worst"] - 1]; assert w["end"] / pl["seconds"] >= 1 - ORD.PEAK and abs(FELT.hole(pl)[1] - w["start"]) <= 0.1 and FELT.hole(pl)[1] - FELT.hole(pl)[0] >= 0.8, (w, FELT.hole(pl))
    q = FELT.cues(pl); assert [c["worst"] for c in q].count(True) == 1 and q[-1]["worst"] and len(q) == 1 + 7


def test_the_camera_goes_on_where_the_clip_does_and_a_goes_on_is_no_cut():
    _sc, pl = _plan(); ss = pl["shots"]
    for i in (2, 5, 6, 7):
        a, b = ss[ss[i]["after"]]["camera"], ss[i]["camera"]; assert b["zoom"][0] == a["zoom"][1] and b["look"][0] == a["look"][1] and b["roll"][0] == a["roll"][1] and b["blur"] == 0 and b["zoom"][1] >= b["zoom"][0], (i, a, b)
        assert not AB.cut_seen(ss[i - 1], ss[i])
    assert all(AB.cut_seen(ss[i - 1], ss[i]) for i in (1, 3, 4, 8)); assert [round(s["start"], 2) for s in pl["scenes"]] == [round(ss[i]["start"], 2) for i in (0, 1, 3, 4)]
    assert ss[7]["camera"]["shake"] > ss[4]["camera"]["shake"]


def test_the_other_kinds_in_the_plan():
    _sc, pl = _plan(1); ss = pl["shots"]; assert [s["src"] for s in ss] == ["picture", "picture", "picture", "chain", "chain", "same", "chain", "picture", "loop"]
    assert ss[5]["of"] == 4 and ss[5]["buy"] == 0 and "color=black" in FELT.effect(ss[5], pl, 1080, 1920) and "enable" not in FELT.effect(ss[5], pl, 1080, 1920); assert FELT.effect(ss[4], pl, 1080, 1920) == ""
    assert ss[6]["after"] == 4 and ss[7]["edit"] == 2 and ss[7]["inside"]["what"]; assert AB.cut_seen(ss[4], ss[5]) and AB.cut_seen(ss[5], ss[6])


def test_a_slow_guide_never_slows_a_clip_past_the_limit_unsaid():
    _sc, pl = _plan(word=0.55); assert any("slower than it was made" in p for p in SEAT.shape_report(_sc, "D", _tl(_sc, word=0.55)["units"], pl)["problems"])


# ------------------------------------------------------------------ point 3: the length and the pace are recorded, not held - the judge's table stays whole
GATES = {"length_s": (45.0, 75.0), "median_shot_s": (1.3, 1.9), "longest_shot_s": (None, 6.7), "third_rate_per_10s": (3.5, None), "first_change_s": (None, 2.8), "last_shot_s": (None, 4.1), "frame0_light": (75.0, None), "words_per_s": (2.6, 3.2)}
FILM = {"length_s": 30.0, "median_shot_s": 3.9, "longest_shot_s": 12.0, "third_rate_per_10s": 1.0, "first_change_s": 1.8, "last_shot_s": 1.0, "frame0_light": 120.0, "words_per_s": 2.7, "fade": False}


def test_the_film_judges_table_is_not_touched():
    assert {k: tuple(v) for k, v in FJ.GATES.items() if k in GATES} == GATES and set(FJ.code_gates(FILM)) == {"length_s", "median_shot_s", "longest_shot_s", "third_rate_per_10s"}
    assert FJ.version()[:12] == "6c6385c10ac3", FJ.version()


def test_thirty_seconds_are_recorded_and_not_held(setting):
    pl = {"felt": {"ordeal": "cold"}}; bad = FJ.code_gates(FILM); assert FELT.held(bad, pl) == [] and FELT.recorded(bad, pl) == bad
    worse = FJ.code_gates(dict(FILM, words_per_s=1.0, frame0_light=20.0, first_change_s=5.0)); assert set(FELT.held(worse, pl)) == {"words_per_s", "frame0_light", "first_change_s"}      # what this form does promise is held as for any Short
    assert FELT.held(bad, {"felt": {"worst": 6}}) == bad and FELT.held(bad, {}) == bad and FELT.held(bad, None) == bad      # any other film: every gate as before
    setting("FELT_LENGTH_HOLDS", "TRUE"); assert set(FELT.held(bad, pl)) == {"length_s"}


def test_the_plan_of_an_ordeal_passes_the_seat_and_its_pace_is_on_the_record():
    for film in (0, 1):
        sc, pl = _plan(film); r = SEAT.shape_report(sc, "D", _tl(sc)["units"], SEAT.shape(pl, sc, "D")); assert r["problems"] == [], r["problems"]
        p = AB.pace_report(pl, "D"); assert p["problems"] == [] and not p["in_pace"] and "one shot stays" in " ".join(p["recorded"]), p
    assert SEAT.script_issues(sc, "D", []) == [], SEAT.script_issues(sc, "D", [])


def test_a_film_whose_worst_leaves_early_on_the_real_voice_is_held():
    sc = FELT.carry(_films()[0]); tl = _tl(sc, tail=6.0); pl = SH.plan(sc, tl, "D"); pl["shots"][7]["end"] = pl["shots"][8]["start"] = round(pl["seconds"] * 0.8, 2)
    assert any("12%" in p for p in AB.pace_report(pl, "D")["problems"])


def test_any_other_short_is_paced_as_before(setting):
    shots = [{"i": i, "beat": i, "start": 4.0 * i, "end": 4.0 * (i + 1), "type": "kling", "src": "picture", "figure": False} for i in range(8)]; r = AB.pace_report({"seconds": 32.0, "shots": shots}, "D")
    assert any("median" in p for p in r["problems"]) and "recorded" not in r


# ------------------------------------------------------------------ point 3 where the finished file is judged: before the looks (shorts2._film_pace) and by the film judge (filmjudge.film_verdict)
def test_the_finished_file_of_an_ordeal_is_not_held_for_its_length(monkeypatch):
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(FILM)); pl = {"felt": {"ordeal": "cold"}}
    assert SH._film_pace("x.mp4", "", "D", "SHK1", pl) == [] and "its length" in dict(SH._film_pace("x.mp4", "", "D", "SHK1"))["film_pace"]
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(FILM, words_per_s=1.0)); got = dict(SH._film_pace("x.mp4", "", "D", "SHK1", pl)); assert "words a second" in got["film_pace"] and "length" not in got["film_pace"]
    assert "_film_pace(made[\"path\"], rec[\"script\"], fmt, ep, pl)" in open(SH.__file__, encoding="utf-8").read().split("def run(")[1]


def test_the_row_of_an_ordeal_says_so_and_the_film_judge_reads_the_row(monkeypatch, fresh_store):
    sc, pl = _plan(); SH.step("SHK2", "gate", "1"); SH._note_open("SHK2", pl); SH._put({"kind": "short", "id": "SHK2", "format": "D", "ts": core.iso(), "status": "MADE", "made": "yes", "script": "x"}); row = next(r for r in core.store().rows("Specials") if r["id"] == "SHK2")
    assert json.loads(row["steps"])["form"] == "ordeal" and FELT.held(["length_s"], row) == [] and FELT.held(["length_s"], dict(row, steps="")) == ["length_s"]
    from whatifs import publicdoor as PD, release as REL
    monkeypatch.setattr(PD, "judge_ready", lambda form: (True, "")); monkeypatch.setattr(REL, "master", lambda r, p=None: ("x.mp4", "d")); monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(FILM)); monkeypatch.setattr(PD, "stills_answer", lambda i: ("none", {"why": "not asked"}))
    v, ev = FJ.film_verdict("SHK2", "short", "x.mp4"); assert v == "void" and "stills" in ev["why"], (v, ev)      # past the code gates: it waits for its stills, it is not failed for 30 s
    core.store().update("Specials", "id", "SHK2", {"steps": ""}); v, ev = FJ.film_verdict("SHK2", "short", "x.mp4"); assert v == "fail" and "length_s" in ev["gates"]


def test_the_marks_so_far_are_in_every_picture_that_is_made():
    sc, pl = _plan(); ss = pl["shots"]; assert ss[0]["picture"] == sc["shots"][0]["seen"].strip()
    b = ss[4]["picture"]; assert b.startswith(sc["shots"][4]["seen"].strip().rstrip(".")) and all(m in b for m in sc["shots"][3]["marks"]) and sc["shots"][4]["mark"] not in b      # its own mark comes with its last picture
    assert "On him" not in SH.plan(FELT.carry(_films()[1]), _tl(FELT.carry(_films()[1])), "D")["shots"][7]["picture"]      # a look inside keeps the picture it is drawn from


# ------------------------------------------------------------------ the camera's own shake is no cut (23 Dec 2026: a whole film of the paid road was held for "an unplanned jump at 7.6 s inside scene 2" - the code's hand on a white stripe)
def _shaken(path, pics, n=60, w=360, h=640):
    """A film of still pictures, n frames each, under the code's own hand (takes._view): a jolt of the hardest shake's size every ten frames."""
    import cv2
    from whatifs import takes as TK
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, (w, h)); j = 0
    for p in pics:
        im = cv2.resize(cv2.imread(p), (w, h))
        for _ in range(n): u = 1 if j % 20 >= 10 else -1; out.write(TK._view(im, w, h, 1.2, .5, .5, .8 * u, .012 * u, .012 * u)); j += 1
    out.release(); return str(path)


def test_the_hand_that_shakes_is_no_cut_and_a_cut_under_it_is_still_found(tmp_path):
    from whatifs import shortab as AB
    from tests.test_cuts_22dec import PICS
    false = 0
    for q, p in enumerate(PICS[:6]): f = _shaken(tmp_path / f"one{q}.mp4", [p]); false += len(AB.cuts_of(f, 2.0)); assert AB.cuts_of(f, 2.0, shaken=True) == [], p
    assert false                                                      # the finder as it was sees cuts in the shake: what held the film
    f = _shaken(tmp_path / "three.mp4", [PICS[0], PICS[1], PICS[2]]); assert [round(x, 1) for x in AB.cuts_of(f, 6.0, shaken=True)] == [2.0, 4.0]
