"""THE VIEWER (27 Dec 2026): a long film that looks lame is seen by a tired viewer and by code beside it; the stretches both name (or the viewer names dark, empty, cannot read it or face missing) are drawn again, at most VIEWER_MENDS_MOST rounds, clock and sound untouched; what stays lame is written on the film's record and in the lesson book, never a hold; no scene Short begins in a named stretch. Offline, WI_FAKE=1, fake sellers, no keys, no net."""
import base64, copy, io, json, os, subprocess
import numpy as np
import pytest
from PIL import Image
from whatifs import comicfilm as CF, core, scenecut as SC, viewer as VW
from tests import test_scenecut_26dec as TSC


@pytest.fixture(autouse=True)
def _asked_again(setting): setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the tired viewer's sheets are silent beside the one viewer; these tests are of the sheets themselves

QUESTION = ("You clicked this film because of its title and have seen the biggest hits of its kind; a hundred others wait one tap away. "      # RULES 40
            "For each stretch: would you stay? "
            "Name every stretch where you would swipe: from second, to second, and why in five words: dark, empty, "
            "same picture too long, nothing happens, cannot read it, face missing, ugly, confusing, made for children. Do not be kind. "
            "Name also the three strongest seconds.")


def _samples(spec):
    """Samples at two a second from [(row, light, mean, seen, same, seconds)]: neighbouring pictures
    of one "same" picture differ by almost nothing (TELLS: by mean difference, never by exact hash)."""
    out, t, prev = [], 0.0, None
    for row, light, mean, seen, same, secs in spec:
        for _k in range(int(round(secs * 2))):
            diff = 0.4 if same is not None and same == prev else 25.0
            out.append({"t": round(t, 3), "mean": float(mean), "seen": int(seen), "row": row,
                        "light": light, "place": f"place{row}", "diff": diff}); t += 0.5; prev = same
    return out


def _script(rows_n=2, secs=2.0):
    """A made-up long film drawn and voiced: rows with a line and a word each, two people and a thing in every row, a real clock."""
    words, clock_lines, rows = [], [], []
    for i in range(rows_n):
        first = len(words)
        for j in range(int(secs * 2)):
            words.append({"w": f"word{j}", "t0": i * secs + j * 0.5, "t1": i * secs + (j + 1) * 0.5})
        clock_lines.append({"first": first, "last": len(words) - 1, "who": "hero"})
        rows.append({"line": i, "word": 0, "kind": "scene", "place": "kitchen", "set": "kitchen", "light": "day",
                     "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                     "who": [{"person": "hero", "action": "talk", "face": "calm"}, {"person": "Nina", "action": "listen", "face": "calm"}],
                     "things": [{"what": "kettle"}], "insert": None, "beats": [], "wants": "he wants tea", "sound": ""})
    return {"rows": rows, "lines": [{"say": "one two three four", "who": "hero", "place": "kitchen"} for _ in rows],
            "paper": {}, "rooms": [{"place": "kitchen", "set": "kitchen"}]}, {"words": words, "lines": clock_lines}


def _clip(path, dark, secs=4.0):
    """A moving test pattern (never the same picture twice), made dark or bright."""
    filt = f"testsrc2=s=320x180:d={secs}:r=12" + (",eq=brightness=-0.48:saturation=0" if dark else "") + ",format=yuv420p"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", filt,
                    "-c:v", "libx264", str(path)], check=True, timeout=120)
    return str(path)


# ------------------------------------------------------------------ the switches and the code beside the viewer
def test_the_switches_ship_true_and_the_mends_most_is_two(setting):
    assert core.DEFAULTS["VIEWER_ON"][0] == "TRUE" and core.DEFAULTS["VIEWER_MENDS_MOST"][0] == "2"
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "2")
    assert VW.on() and VW.rounds() == 2
    setting("VIEWER_ON", "FALSE"); assert not VW.on()


def test_code_names_the_dark_the_empty_and_the_too_long_but_a_bright_film_passes():
    dark = _samples([(0, "day", 200, 3, None, 4.0), (1, "day", 10, 3, None, 4.0), (2, "night", 50, 3, None, 4.0),
                     (3, "night", 30, 3, None, 4.0), (4, "day", 200, 1, None, 4.0), (5, "day", 200, 3, "same", 4.0)])
    got = {(x["row"], x["why"]) for x in VW.code_stretches(dark)}
    assert got == {(1, "dark"), (3, "dark"), (4, "empty"), (5, "same picture too long")}, got      # 50 at night passes (under 45 is dark); 70 by day is the day line
    bright = _samples([(0, "day", 220, 3, "a", 2.0), (1, "night", 120, 2, "b", 2.0), (2, "day", 255, 4, "c", 2.0)])
    assert VW.code_stretches(bright) == []


def test_only_what_both_name_or_the_viewers_dark_empty_unreadable_faceless_is_drawn_again():
    code = [{"row": 1, "why": "dark", "from": 4.0, "to": 8.0, "place": "kitchen"},
            {"row": 2, "why": "empty", "from": 8.0, "to": 12.0, "place": "kitchen"}]
    said = VW.said_of({"swipe": [{"from": 4, "to": 6, "why": "dark"}, {"from": 20, "to": 24, "why": "ugly"},
                                 {"from": 28, "to": 32, "why": "cannot read it"}, {"from": 36, "to": 40, "why": "confusing"}],
                       "strongest": [1, 9, 15]})
    assert said["strongest"] == [1.0, 9.0, 15.0]
    intervals = [(i * 4.0, (i + 1) * 4.0, i) for i in range(11)]
    rows = [{"place": "kitchen"} for _ in range(11)]
    got = VW.plan(code, said, intervals, rows)
    assert [(m["rows"], m["why"]) for m in got["mend"]] == [([1], "dark"), ([7], "cannot read it")], got["mend"]      # row 2 code alone, ugly and confusing alone: not drawn again
    assert {(x["row"], x["why"]) for x in got["lame"]} >= {(1, "dark"), (2, "empty"), (5, "ugly"), (7, "cannot read it"), (9, "confusing")}


# ------------------------------------------------------------------ the sheets, the question, the words
def test_one_question_takes_all_sheets_of_a_stretch_48_a_sheet_with_their_seconds_and_the_words():
    thumbs = [np.full((90, 160, 3), 12, np.uint8) for _ in range(50)]
    secs = [i * 0.5 for i in range(50)]
    sheet = VW.sheet_of(thumbs[:48], secs[:48])
    assert sheet.shape == (6 * VW.THUMB[1], 8 * VW.THUMB[0], 3)
    calls = []
    def ask(system, prompt, images, ep):
        calls.append((system, prompt, images, ep))
        return {"swipe": [{"from": secs[0], "to": secs[47], "why": "dark"}], "strongest": [0.0, 1.0, 2.0]}
    said = VW.ask_sheets(thumbs, secs, ["word"] * 50, "SCVIEW", ask=ask)      # L357: one question, its sheets together
    assert VW.PER_SHEET == 48 and len(calls) == 1
    _system, prompt, images, ep = calls[0]
    assert ep == "SCVIEW" and len(images) == 2 and QUESTION in prompt and "Answer as JSON" in prompt and "word" in prompt
    im = Image.open(io.BytesIO(base64.b64decode(images[0][1]))); assert im.size[0] >= 8 * 80
    assert said["swipe"][0]["why"] == "dark" and said["strongest"] == [0.0, 1.0, 2.0]


def test_a_long_film_is_shown_one_picture_a_second_after_the_first_thirty():
    assert VW.shown(240) == list(range(240))
    got = VW.shown(1000)
    assert got[:60] == list(range(60)) and got[60:63] == [60, 62, 64] and len(got) == 60 + 470


def test_the_price_is_exactly_the_looks_asked_and_the_second_road_only_when_the_first_brought_nothing(tmp_path, monkeypatch):
    from whatifs import models as M
    script, clock = _script()
    path = _clip(tmp_path / "bright.mp4", False)
    calls = []
    def vision(system, prompt, images, episode=None, roles=M.VISION_ROLES, think=None):
        calls.append((tuple(roles), len(images), think, VW.look_inr(len(images), len(system) + len(prompt), roles[0])))
        return {"swipe": [], "strongest": [1.0]}
    monkeypatch.setattr(M, "ask_vision", vision)
    VW.measure(path, script, clock, "SCVIEW")
    assert len(calls) == 3 and {c[0] for c in calls} == {M.VISION_ROLES[:1]} and {c[2] for c in calls} == {M.THINK_ROOM_BY_EFFORT["low"]}      # the strips, the two halves
    assert 0.0 < sum(c[3] for c in calls) <= VW.inr(4.0, len(script["rows"])) + 1e-9
    del calls[:]
    VW.measure(path, script, clock, "SCVIEW", only={1})
    assert len(calls) == 1 and calls[0][3] <= VW.inr(4.0, 2, only_s=2.0) + 1e-9
    del calls[:]; asked = []
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, episode=None, roles=(), think=None: calls.append(tuple(roles)))
    VW.measure(path, script, clock, "SCVIEW", only={1}, more=lambda n: asked.append(n) or False)
    assert calls == [M.VISION_ROLES[:1]] and len(asked) == 1
    del calls[:]
    VW.measure(path, script, clock, "SCVIEW", only={1}, more=lambda n: True)
    assert calls == [M.VISION_ROLES[:1], M.VISION_ROLES[1:2]]


def test_a_made_up_dark_film_is_named_and_a_bright_one_passes(tmp_path):
    script, clock = _script()
    def dark_viewer(system, prompt, images, ep):
        assert QUESTION in prompt
        return {"swipe": [{"from": 0, "to": 4, "why": "dark"}], "strongest": [2.0]}
    dark = VW.measure(_clip(tmp_path / "dark.mp4", True), script, clock, "SCVIEW", ask=dark_viewer)
    assert {x["why"] for x in dark["code"]} == {"dark"} and {tuple(m["rows"]) for m in dark["mend"]} == {(0,), (1,)}, dark
    assert dark["strongest"] == [2.0]
    def kind_viewer(system, prompt, images, ep):
        return {"swipe": [], "strongest": [0.5, 1.5, 3.0]}
    bright = VW.measure(_clip(tmp_path / "bright.mp4", False), script, clock, "SCVIEW", ask=kind_viewer)
    assert bright["code"] == [] and bright["mend"] == [] and bright["lame"] == [] and bright["strongest"] == [0.5, 1.5, 3.0]


# ------------------------------------------------------------------ drawn again, the clock and the sound untouched, never a hold
def _viewer_film(tmp_path):
    script, clock = _script()
    script["pictures"] = [{"key": "kitchen", "file": "place_kitchen.png", "words": "A kitchen in day light.", "who": []}]
    wd = tmp_path / "film"; wd.mkdir()
    return script, {"seconds": 4.0, "clock": clock, "units": []}, str(wd)


def test_the_named_rows_are_drawn_again_with_what_was_missing_told_to_the_drawer(tmp_path, monkeypatch, setting):
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "2")
    script, v, wd = _viewer_film(tmp_path); p = {"id": "SCVIEW", "title": "t", "plan": {}, "flags": {}}
    bought, drew, sounded, clock0 = [], [], [], copy.deepcopy(v["clock"])
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "buy", lambda p_, x, wd_: bought.append(dict(x)) or open(os.path.join(wd_, x["file"]), "wb").write(b"x"))
    monkeypatch.setattr(CF, "scenes", lambda p_, s_, v_, wd_: drew.append(1))
    monkeypatch.setattr(CF, "sound", lambda p_, s_, v_, wd_, under=0.0: sounded.append(under) or {"path": os.path.join(wd_, "film.mp4"), "missed": [], "sounds": []})
    measures = iter([{"mend": [{"rows": [0], "why": "dark", "from": 0.0, "to": 2.0, "place": "kitchen"}], "lame": [], "strongest": [0.5]},
                     {"mend": [], "lame": [], "strongest": [0.5]}])
    made = CF._viewer(p, script, v, wd, measure=lambda *a, **k: next(measures))
    assert made is not None and len(bought) == 1 and "[viewer: dark]" in bought[0]["words"] and "brighter" in bought[0]["words"]
    assert drew == [1] and sounded == [0.0] and v["clock"] == clock0 and not script.get("lame")      # only row 0's picture bought again; the clock and the sound untouched


def test_at_most_viewer_mends_most_rounds_and_what_stays_lame_is_written_and_never_held(tmp_path, monkeypatch, setting):
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "2")
    script, v, wd = _viewer_film(tmp_path); p = {"id": "SCVIEW", "title": "t", "plan": {}, "flags": {}}
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "buy", lambda p_, x, wd_: open(os.path.join(wd_, x["file"]), "wb").write(b"x"))
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: None)
    monkeypatch.setattr(CF, "sound", lambda p_, s_, v_, wd_, under=0.0: {"path": os.path.join(wd_, "film.mp4"), "missed": [], "sounds": []})
    lame = [{"why": "dark", "row": 1, "place": "kitchen", "from": 2.0, "to": 4.0}]
    made = CF._viewer(p, script, v, wd, measure=lambda *a, **k: {"mend": [{"rows": [1], "why": "dark", "from": 2.0, "to": 4.0, "place": "kitchen"}], "lame": lame, "strongest": []})
    assert made is not None and p["viewer_rounds"] == 2                                           # two rounds at most, however lame it stays
    assert script["lame"] == lame and VW.lame_lines(script["lame"]) == ["lame: dark, row 1, kitchen"]
    lessons = [r["lesson"] for r in core.store().rows("Lessons") if str(r.get("lesson") or "").startswith("lame:")]
    assert lessons == ["lame: dark, row 1, kitchen"] and core.store().rows("Lessons")[-1]["evidence"] == "SCVIEW"
    rec = CF.record(p, script, v, {"sounds": [], "missed": []}); assert rec["lame"] == lame        # on the film's record
    def boom(*a, **k): raise RuntimeError("the eye is shut")
    assert CF._viewer(dict(p, viewer_done=False), script, v, wd, measure=boom) is None            # a broken viewer never holds the film


def test_the_stage_drawer_is_told_too_and_the_next_film_is_told_the_three_commonest(tmp_path, monkeypatch, setting):
    setting("VIEWER_ON", "TRUE")
    VW.note("SC1", [{"why": "dark", "row": 0, "place": "kitchen"}, {"why": "dark", "row": 1, "place": "park"}, {"why": "empty", "row": 2, "place": "office"}])
    assert VW.commonest() == ["dark", "empty"] and "dark, empty" in VW.drawer_note()
    script, clock = _script(); script.pop("drawer", None)
    assert "dark, empty" in CF.wanted(script, clock)[0]["words"]                                  # the next film's picture drawer is told
    stage, v, wd = _viewer_film(tmp_path); stage["drawer"] = "stage"
    stage["rows"][0]["own"] = "w1"; stage["own"] = {"files": {"w1": "w1.js"}, "notes": []}
    p = {"id": "SCVIEW", "title": "t", "plan": {}, "flags": {}}
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: None)
    monkeypatch.setattr(CF, "sound", lambda p_, s_, v_, wd_, under=0.0: {"path": os.path.join(wd_, "film.mp4"), "missed": [], "sounds": []})
    measures = iter([{"mend": [{"rows": [0], "why": "empty", "from": 0.0, "to": 2.0, "place": "kitchen"}], "lame": [], "strongest": []},
                     {"mend": [], "lame": [], "strongest": []}])
    CF._viewer(p, stage, v, wd, measure=lambda *a, **k: next(measures))
    assert "[viewer:" not in stage["rows"][0]["wants"] and "own" not in stage["rows"][0] and any(t.get("what") == "door" for t in stage["rows"][0]["things"])       # TELLS: empty is mended with a thing the stage has, really drawn, and the scene is drawn again plain


def test_the_next_stage_films_shot_writer_is_told_the_three_commonest(tmp_path, setting):
    from whatifs import comicwrite as CW, stagewrite as ST
    from tests import test_wholelook_27dec as TWL
    setting("VIEWER_ON", "TRUE")
    assert VW.drawer_note() == ""
    VW.note("SC9", [{"why": "dark", "row": 0, "place": "kitchen"}])
    lines, rooms, ask = TWL._writer_lines(30), [{"place": p, "set": p} for p in ("kitchen", "street", "office", "park")], TWL._Ask()
    ST.shots_step(lines, {}, rooms, CW.Purse("VW1", spent=lambda ep: 0.0), ask, CW.Book("VW1", str(tmp_path / "vw")))
    assert any("Avoid the viewer's lame stretches: dark" in prompt for _step, prompt in ask.calls)


def test_off_is_nothing_asked(setting):
    setting("VIEWER_ON", "FALSE")
    def boom(*a, **k): raise AssertionError("asked while off")
    assert CF._viewer({"id": "SCVIEW"}, {"rows": []}, {"seconds": 1.0, "clock": {}}, "/nonexistent", measure=boom) is None


# ------------------------------------------------------------------ a Short never begins in a named stretch
def test_a_scene_short_never_begins_in_a_stretch_the_viewer_named(setting):
    setting("VIEWER_ON", "TRUE")
    from tests import test_sceneshort_27dec as TSS
    script, voice = TSS._rich_film()
    picks = SC.pick_scenes(script, voice, n=3); assert picks
    first = picks[0]; lame = [{"why": "dark", "row": 1, "place": "kitchen", "from": first["t0"], "to": first["t0"] + 2.0}]
    script["lame"] = lame
    got = SC.pick_scenes(script, voice, n=3)
    assert all(not VW.begins_in(c["t0"], lame) for c in got) and all(c["i"] != first["i"] or c["t0"] != first["t0"] for c in got)
    script2, voice2 = TSC.film()
    cands = SC.candidates(script2, voice2); assert cands
    lame2 = [{"why": "dark", "row": 1, "place": "kitchen", "from": cands[0]["t0"], "to": cands[0]["t0"] + 2.0}]
    script2["lame"] = lame2
    got2 = SC.candidates(script2, voice2)
    assert all(not VW.begins_in(c["t0"], lame2) for c in got2) and all(c["t0"] != cands[0]["t0"] for c in got2)


def test_a_painted_films_stand_in_rows_never_call_its_pictures_empty(tmp_path):
    """30 Dec 2026: a practice life booked about fifty "empty" stretches a painted film; no Short may begin in one."""
    script, clock = _script()
    for r in script["rows"]: r["who"] = []; r["things"] = []; r.pop("crowd", None); r["animals"] = []; r.pop("insert", None)
    path, nobody = _clip(tmp_path / "bright.mp4", False), lambda *a, **k: {"swipe": [], "strongest": [1.0]}
    assert "empty" in {x["why"] for x in VW.measure(path, script, clock, "SCVIEW", ask=nobody)["code"]}
    assert "empty" not in {x["why"] for x in VW.measure(path, dict(script, painted={"plans": []}), clock, "SCVIEW", ask=nobody)["code"]}
