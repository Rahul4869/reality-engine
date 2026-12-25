"""JOB 62 part 5, THE DEED IN A CLIP: a bought clip that is longer than its shot was cut where most of its pixels change (storypics._moves_at), so a quiet look before a loud splash was
cut away. Now the one cheap look every clip already gets - its moments six on a sheet, with the shot's own words (storypics.look) - also names the moment at which the deed begins and
ends, and the cut follows it; no answer = the old way; never a second look and never a second purchase. Fake mode, no keys, no money."""
import inspect
import numpy as np
import pytest
from whatifs import costguard as CG, models as M, sellers as SL, storypics as SP, storyrun as RUN, storyshort as ST
from tests.test_story_pics import first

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
    got = []; say = [{"count": "nobody", "faults": [], "appeal": 7, "draw": "", "deed": {"begins": 5, "ends": 15}}]
    def look(system, prompt, images, episode=None, roles=()): got.append((prompt, images)); return say[0]
    monkeypatch.setattr(M, "ask_vision", look); monkeypatch.setattr(SL, "buy", lambda *a, **k: (_ for _ in ()).throw(AssertionError("nothing is bought for it")))
    monkeypatch.setattr(SP, "_DEEDS", {}); return type("L", (), {"got": got, "say": say})

def _shot(st): return next(k for k in ST.filmed(st) if k > 1)

def test_the_old_way_cuts_the_quiet_look_away(clip):
    assert SP._moves_at(clip, 2.5) > 2.0      # the window of most change lies on the splash: the look at the water, the start of the deed, is lost

def test_the_clips_own_look_names_its_deed_and_the_cut_follows_it(clip, looked):
    st = first(); k = _shot(st); SP.look(clip, st, k, None, "SD1"); (prompt, images), = looked.got
    assert '"deed"' in prompt and ST.seen(ST.shots(st)[k - 1]).replace('"', "'") in prompt and len(images) == 4      # 20 moments, six on a sheet: four sheets in the one look
    assert SP._start(clip, 2.5) == pytest.approx(1.05, abs=0.05)                                                          # moments 5 and 15 of 20 lie at 1.05 s and 3.68 s

def test_a_deed_shorter_than_what_is_shown_is_in_its_middle(clip, looked):
    looked.say[0] = dict(looked.say[0], deed={"begins": 9, "ends": 12}); st = first(); SP.look(clip, st, _shot(st), None, "SD2")
    b, e = 8 * 5.0 / 19, 11 * 5.0 / 19; assert SP._start(clip, 2.5) == pytest.approx(b - (2.5 - (e - b)) / 2, abs=0.05)

def test_no_answer_or_a_wrong_one_is_the_old_way(clip, looked):
    old, st = SP._moves_at(clip, 2.5), first()
    for bad in (None, {}, {"begins": 9, "ends": 3}, {"begins": "x", "ends": 1}, {"begins": 0, "ends": 4}, {"begins": 2, "ends": 99}):
        SP._DEEDS.clear(); looked.say[0] = dict(looked.say[0], deed=bad); SP.look(clip, st, _shot(st), None, "SD3"); assert SP._start(clip, 2.5) == pytest.approx(old), bad

def test_a_picture_is_never_asked_for_a_deed_and_the_fit_asks_the_clips_answer():
    assert inspect.getsource(SP.look).count("_keep_deed(") == 1 and "_start(src, keep)" in inspect.getsource(SP._fit) and "deed=DEED_ASK if clip else" in inspect.getsource(SP.look)

def test_it_costs_nothing_more_no_new_line_and_no_new_look():
    keys = [x["key"] for x in RUN.lines(CG.lines("short", fmt="D"))]; assert not any("deed" in k for k in keys)
    assert "ask_vision" not in inspect.getsource(SP._start) + inspect.getsource(SP._keep_deed)
