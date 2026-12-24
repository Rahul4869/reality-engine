"""JOB 62 part 5, THE DEED IN A CLIP: a bought clip that is longer than its shot was cut where most of its pixels change (storypics._moves_at), so a quiet look before a loud splash was
cut away. Now one cheap look - six moments of the clip on ONE sheet, with the shot's own words - names the second at which the deed begins and ends, and the cut follows it; no answer = the
old way; one look a clip, and never a second purchase. Fake mode, no keys, no money."""
import base64, inspect, os
import numpy as np
import pytest
from whatifs import models as M, sellers as SL, storycut as CUT, storypics as SP

WORDS = "She looks down at the water, then jumps in"

@pytest.fixture
def clip(tmp_path):
    """Five seconds at 12 pictures a second: a slow look (a small square drifts) for 3.5 s, then a loud splash (the whole picture flickers)."""
    import cv2
    p = str(tmp_path / "c.mp4"); w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"mp4v"), 12, (54, 96))
    for i in range(60):
        im = np.full((96, 54, 3), 90, np.uint8)
        if i < 42: x = 5 + i // 3; im[40:50, x:x + 8] = 200
        else: im[:] = 30 if i % 2 else 230
        w.write(im)
    w.release(); return p

@pytest.fixture
def looked(monkeypatch):
    got = []; say = [{"begins_s": 1.0, "ends_s": 3.5}]
    def look(system, prompt, images, episode=None, roles=()): got.append((system + " " + prompt, images, roles)); return say[0]
    monkeypatch.setattr(M, "ask_vision", look); monkeypatch.setattr(SL, "buy", lambda *a, **k: (_ for _ in ()).throw(AssertionError("nothing is bought for a look")))
    return type("L", (), {"got": got, "say": say})

def test_the_old_way_cuts_the_quiet_look_away(clip):
    assert SP._moves_at(clip, 2.5) > 2.0      # the window of most change lies on the splash: the look at the water, the start of the deed, is lost

def test_one_look_at_six_moments_on_one_sheet_with_the_shots_words_and_the_cut_follows_the_deed(clip, looked):
    at = SP._start(clip, 2.5, WORDS, "SD1"); (text, images, roles), = looked.got
    assert len(images) == 1 and WORDS in text and "begins" in text and "ends" in text and roles == ("gem_flash",)
    import cv2
    sheet = cv2.imdecode(np.frombuffer(base64.b64decode(images[0][1]), np.uint8), 1); assert sheet.shape[1] > sheet.shape[0]      # the six moments side by side, in rows
    assert at == pytest.approx(1.0, abs=0.05)

def test_a_deed_longer_than_the_shot_begins_at_its_start_and_one_inside_is_centred(clip, looked):
    looked.say[0] = {"begins_s": 0.5, "ends_s": 4.8}; assert SP._start(clip, 2.5, WORDS, "SD2") == pytest.approx(0.5, abs=0.05)
    os.remove(clip + ".deed.json"); looked.say[0] = {"begins_s": 2.0, "ends_s": 3.0}; assert SP._start(clip, 2.5, WORDS, "SD3") == pytest.approx(1.25, abs=0.05)      # its 1 s in the middle of the 2.5 s shown

def test_no_answer_or_a_wrong_one_is_the_old_way(clip, looked):
    old = SP._moves_at(clip, 2.5)
    for bad in (None, {}, {"begins_s": 3, "ends_s": 2}, {"begins_s": "x", "ends_s": 1}, {"begins_s": 0, "ends_s": 9}):
        looked.say[0] = bad; assert SP._start(clip, 2.5, WORDS, "SD4") == pytest.approx(old); os.remove(clip + ".deed.json")
    assert SP._start(clip, 2.5, "", "SD5") == pytest.approx(old)      # no words of the shot: nothing to ask

def test_one_look_a_clip_never_a_second(clip, looked):
    SP._start(clip, 2.5, WORDS, "SD6"); SP._start(clip, 2.5, WORDS, "SD6"); assert len(looked.got) == 1

def test_the_shots_own_words_reach_the_cut():
    assert "_start(" in inspect.getsource(SP._fit) and "SP.shot_words(_words(st, k))" in inspect.getsource(CUT.shown)

def test_its_look_is_a_line_of_the_films_own_bill_before_the_film_is_whole():
    from whatifs import costguard as CG, storyrun as RUN
    line = next(x for x in RUN.lines(CG.lines("short", fmt="D")) if x["key"] == "deed_looks"); assert line["unit_inr"] == SP.deed_inr() and 0 < line["inr"] <= 5 and "deed_looks" in RUN.BEFORE
