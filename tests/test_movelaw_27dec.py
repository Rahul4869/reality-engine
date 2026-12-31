"""THE MOVE LAW (27 Dec 2026): a pipeline notices a slideshow itself. Rows are mended before drawing
(whatifs/stagewrite.py), the finished silent film is measured after drawing (whatifs/moves.py, the
measure of oc/motion_beside.py), weak rows only are drawn again, a Short is cut only from rows that
move. Made-up clips and rows only."""
import copy, math, os, shutil

import cv2
import numpy as np
import pytest

from whatifs import core, moves as MV


# ------------------------------------------------------------------ made-up clips
def _canvas():
    rng = np.random.default_rng(7)
    img = np.full((420, 760, 3), (90, 110, 130), np.uint8)
    for _ in range(260):
        x, y = int(rng.integers(0, 740)), int(rng.integers(0, 400))
        w, h = int(rng.integers(6, 34)), int(rng.integers(6, 30))
        c = tuple(int(v) for v in rng.integers(20, 240, 3))
        cv2.rectangle(img, (x, y), (x + w, y + h), c, -1)
    cv2.GaussianBlur(img, (3, 3), 0, dst=img)
    return img


def _wave_frame(base, i):
    f = base.copy()
    cv2.rectangle(f, (60, 60), (120, 180), (30, 30, 200), -1)          # body
    cv2.circle(f, (90, 42), 22, (30, 30, 200), -1)                     # head
    a = 0.9 * math.sin(i * 0.55)                                       # the arm waves
    hand = (int(120 + 95 * math.cos(a)), int(60 - 95 * math.sin(a)))
    cv2.line(f, (120, 66), hand, (200, 40, 30), 26)
    cv2.circle(f, hand, 17, (200, 40, 30), -1)
    return f


def clip(path, kind, n=48, fps=8):
    """A small made-up clip: 'pan' is one still picture with the camera moving, 'wave' a figure
    waving on a still background, 'still' one held picture."""
    base = _canvas()
    wr = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (320, 180))
    assert wr.isOpened()
    for i in range(n):
        if kind == "pan":
            f = base[40:220, 20 + 3 * i:340 + 3 * i]
        elif kind == "wave":
            f = _wave_frame(base[40:220, 20:340], i)
        else:
            f = base[40:220, 20:340]
        wr.write(f)
    wr.release()
    return str(path)


def _row(line=0, word=0, who=None, size="waist", move="still", on=None, beats=None, place="kitchen", **more):
    who = who if who is not None else [{"person": "hero", "spot": "left", "to_spot": None, "action": "talk",
                                        "target": None, "faces": "you", "face": "calm", "holds": None}]
    r = {"line": line, "word": word, "kind": "scene", "place": place, "set": place, "light": "day",
         "camera": {"view": "front", "on": on or who[0]["person"], "size": size, "move": move},
         "who": who, "things": [], "insert": None, "beats": beats or [], "wants": "he wants to see it", "sound": ""}
    r.update(more)
    return r


def _lines(*says):
    from whatifs import comicwrite as CW
    return [CW.read_line({"say": s, "who": "hero", "place": "kitchen", "face": "calm"}) for s in says]


LONG = "the hero waits by the door and says nothing much at all today friend"
POINT = "the hero points at the fridge and tells nina to look at the bright door"


# ------------------------------------------------------------------ the cells and the measure
def test_the_cells_ship_as_the_job_says():
    assert core.DEFAULTS["MOVE_LAW_ON"][0] == "TRUE"
    assert core.DEFAULTS["MOVE_MIN"][0] == "2.5"
    assert core.DEFAULTS["MOVE_MOMENTS"][0] == "60"


def test_a_still_picture_with_a_camera_move_is_called_still(tmp_path):
    got = MV.measure(clip(tmp_path / "pan.mp4", "pan"))
    assert got["share"] < 1.0 and got["moments"] < 60
    rows = MV.measure(clip(tmp_path / "pan2.mp4", "pan"), spans=[(0.0, 2.0), (2.0, 4.0), (4.0, 6.0)])
    assert rows["rows"] and all(v is not None and v < 1.0 for v in rows["rows"])


def test_a_figure_that_waves_is_not_called_still(tmp_path):
    got = MV.measure(clip(tmp_path / "wave.mp4", "wave"))
    assert got["share"] >= 2.5 and got["moments"] >= 60


def test_rows_marked_frozen_are_left_out_of_both_numbers(tmp_path):
    p = clip(tmp_path / "half.mp4", "wave", n=24)
    wr = cv2.VideoWriter(str(tmp_path / "half2.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 8, (320, 180))
    base = _canvas()[40:220, 20:340]
    for i in range(24):
        wr.write(_wave_frame(base, i) if i < 12 else base[0:180, 0:320])
    wr.release()
    spans = [(0.0, 1.5), (1.5, 3.0)]
    got = MV.measure(str(tmp_path / "half2.mp4"), spans=spans, frozen=[False, True])
    assert got["rows"][1] is None and got["rows"][0] is not None and got["share"] >= 2.5


# ------------------------------------------------------------------ before anything is drawn: the rows' law
def test_code_invents_no_deed_for_a_quiet_long_row(setting):
    # TELLS (27 Dec 2026): code never invents a deed - "points at the fridge" in the words lays no
    # pointing; the row is told to the writer (stagewrite.tells_rewrite) and the fault stands until then.
    from whatifs import stagewrite as ST
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(POINT, LONG)
    r = _row(things=[{"what": "fridge", "at": "front", "state": "", "text": ""}])
    r["who"][0]["target"] = "fridge"
    rows = [r, _row(line=1, word=0)]
    got = ST.move_mend(rows, lines)
    assert got[0]["who"][0]["action"] == "talk"
    assert all(not b.get("action") for b in got[0]["beats"])
    assert any(f.startswith("row 0:") and "tells nothing" in f for f in ST.move_faults(got, lines))


def test_code_lays_no_gesture_beats(setting):
    from whatifs import comicwrite as CW, stagewrite as ST
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines((LONG + " ") * 2, "short")
    rows = [_row(), _row(line=1)]
    clock = CW.estimate(lines)
    d = CW.lengths(rows, lines, dict(clock, said=lines))
    assert d[0] > 2.6
    got = ST.move_mend(rows, lines)
    assert all(not b.get("action") for r in got for b in r["beats"])      # no pointing or reaching every 1.2 s: movement for its own sake is gone


def test_no_camera_only_row_and_no_deed_invented_for_neighbours(setting):
    from whatifs import stagewrite as ST
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines("the hero walks to the door and points at the door now please hurry",
                   "the hero walks to the door and points at the door now please hurry",
                   LONG)
    w = lambda act: [{"person": "hero", "spot": "left", "to_spot": "right" if act == "walk" else None,
                      "action": act, "target": "fridge", "faces": "you", "face": "calm", "holds": None}]
    rows = [_row(who=w("walk"), things=[{"what": "fridge", "at": "front", "state": "", "text": ""}]),
            _row(line=1, who=w("walk"), things=[{"what": "fridge", "at": "front", "state": "", "text": ""}]),
            _row(line=2, who=w("talk"), move="push_in")]
    got = ST.move_mend(rows, lines)
    deeds = [r["who"][0]["action"] for r in got]
    assert deeds == ["walk", "walk", "talk"]                       # neighbours may share a deed; code invents none
    assert got[2]["camera"]["move"] == "still"                     # only the camera moved there: it stands
    faults = ST.move_faults(got, lines)
    assert any(f.startswith("row 2:") and "tells nothing" in f for f in faults) and not any("same deed" in f for f in faults)


def test_the_acting_figure_fills_half_the_picture_unless_the_row_shows_the_place(setting):
    from whatifs import stagewrite as ST
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(LONG, LONG, LONG)
    walker = [{"person": "hero", "spot": "left", "to_spot": "right", "action": "walk", "target": None,
               "faces": "you", "face": "calm", "holds": None}]
    rows = [_row(who=copy.deepcopy(walker), size="room"),
            _row(line=1, who=copy.deepcopy(walker) + [{"person": "nina", "spot": "right", "to_spot": None,
                                                        "action": "talk", "target": None, "faces": "you",
                                                        "face": "calm", "holds": None}], size="room", on="all"),
            _row(line=2, who=copy.deepcopy(walker), size="room")]
    got = ST.move_mend(rows, lines)
    assert got[0]["camera"]["size"] != "room"
    assert got[1]["camera"]["size"] == "room"


def test_the_writer_is_told_the_move_law_in_five_lines(setting):
    from whatifs import stagewrite as ST
    setting("MOVE_LAW_ON", "TRUE")
    system = ST.shots_system({"hero"})
    for line in ("what does he WANT here, what does he DO about it, what CHANGES?",
                 "Standing and talking is the last choice", "Never a gesture for its own sake",
                 "What flies, falls, breaks or runs is in the row when the words speak of it",
                 "at most one row in six"):
        assert line in system
    setting("MOVE_LAW_ON", "FALSE")
    assert "what does he WANT here" not in ST.shots_system({"hero"})


def test_with_the_switch_off_the_rows_are_left_as_written():
    from whatifs import stagewrite as ST
    lines = _lines(LONG, LONG)
    rows = [_row(move="push_in"), _row(line=1)]
    assert ST.move_mend(rows, lines) == rows
    assert ST.move_faults(rows, lines) == []


# ------------------------------------------------------------------ a Short is cut only from rows that move
def test_a_short_is_cut_only_from_rows_that_move(setting):
    from tests.test_scenecut_26dec import film
    from whatifs import scenecut as SC
    script, voice = film()
    setting("MOVE_LAW_ON", "FALSE")
    assert SC.choose(script, voice) is not None
    setting("MOVE_LAW_ON", "TRUE")
    assert SC.choose(script, voice) is None
    for i, r in enumerate(script["rows"]):
        for p in r["who"]:
            p["action"] = "walk" if i % 2 else "jump"
    assert SC.choose(script, voice) is not None


# ------------------------------------------------------------------ after drawing: mend the weakest rows only
def test_the_measure_only_finds_the_still_places_and_redraws_nothing(tmp_path, setting):
    # TELLS: the measured share never chooses a deed and never redraws a row by code (the viewer's
    # strips do that, through the writer); moves holds the measure and nothing else.
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(LONG, LONG)
    rows = [_row(sound="a door"), _row(line=1, sound="a bell")]
    still = clip(tmp_path / "still.mp4", "pan")
    got = MV.measure(still, spans=[(0.0, 3.0), (3.0, 6.0)])
    assert got["share"] < 2.5 and MV.weak_rows(got, [(0.0, 3.0), (3.0, 6.0)]) == [0, 1]
    assert not hasattr(MV, "mend_rounds") and not hasattr(MV, "mend_rows")
    for r in rows: assert r["who"][0]["action"] == "talk"          # measured, never mended by code


def test_still_weak_rows_are_recorded_and_the_film_is_never_held(tmp_path, setting):
    setting("MOVE_LAW_ON", "TRUE")
    lines = _lines(LONG, LONG)
    rows = [_row(), _row(line=1)]
    still = clip(tmp_path / "still.mp4", "pan")
    got = MV.measure(still, spans=[(0.0, 3.0), (3.0, 6.0)])
    texts = MV.still_texts(rows, got, [(0.0, 3.0), (3.0, 6.0)])
    assert texts and all(t.startswith("still: row ") and "deed" in t and "place kitchen" in t for t in texts)
    assert MV.record_stills("F1", texts) == texts
    told = MV.writer_lines()
    assert told and told[0].startswith("still:") and "kitchen" in told[0]


def test_the_films_record_carries_what_is_still_weak(setting):
    from whatifs import comicfilm as CF
    p = {"id": "F9", "title": "a film", "plan": {}, "move": {"share": 0.1, "moments": 0.0},
         "move_still": ["still: row 1, deed talk, place kitchen"]}
    script = {"lines": _lines(LONG), "rows": [_row()], "drawer": "cutout"}
    v = {"seconds": 4.0, "clock": {"words": [], "lines": []}, "units": []}
    rec = CF.record(p, script, v, {"sounds": [], "missed": []})
    assert rec["move"]["still"] == p["move_still"]


def test_a_broken_measurement_never_holds_a_film(tmp_path, setting):
    from whatifs import comicfilm as CF
    setting("MOVE_LAW_ON", "TRUE"); setting("WHOLE_LOOK_ON", "TRUE")
    script = {"lines": _lines(LONG), "rows": [_row()], "drawer": "cutout"}
    v = {"seconds": 4.0, "clock": {"words": [], "lines": []}}
    assert CF._move_mend({"id": "F8", "title": "a film"}, script, v, str(tmp_path)) is None


def test_the_whole_look_place_measures_and_redraws_nothing_by_code(tmp_path, monkeypatch, setting):
    from tests.test_scenecut_26dec import film
    from whatifs import comicfilm as CF, setfilm as SF
    setting("MOVE_LAW_ON", "TRUE"); setting("WHOLE_LOOK_ON", "TRUE")
    script, voice = film(n=6, ask=None, answer=None, places=lambda i: "kitchen")
    script["drawer"] = "cutout"
    v = {"seconds": voice["seconds"], "clock": voice["clock"]}
    wave = clip(tmp_path / "wave.mp4", "wave")
    calls = []

    def fake_scenes(p, sc, vv, wd):
        calls.append(copy.deepcopy(sc["rows"]))
        shutil.copy(wave, os.path.join(wd, "silent.mp4"))
        return os.path.join(wd, "silent.mp4")

    monkeypatch.setattr(CF, "scenes", fake_scenes)
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    shutil.copy(clip(tmp_path / "still.mp4", "pan"), os.path.join(str(tmp_path), "silent.mp4"))      # the film as drawn, still moving only its camera
    old = copy.deepcopy(script["rows"])
    p = {"id": "F7", "title": "a film"}
    got = CF._move_mend(p, script, v, str(tmp_path))
    assert got is not None and calls == []                          # measured only: no scene is drawn again by code
    assert script["rows"] == old
    assert p["move"]["share"] < 2.5 and p["move_still"]             # the numbers stand in the film's record
