"""FOUR SMALL ONES (25 Dec 2026, L24): only the shot whose words are too long is stretched; the music stops with the place and is measured; a clip that is whole for as long as its shot is used before a new one is bought; a repair that failed
leaves the shots of the first film. Fake mode, no keys, no money."""
import copy, os
import numpy as np
import pytest
from whatifs import models as M, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS, storyvoice as SV
from tests.test_motion_25dec import FPS, acts, write
from tests.test_story_pics import first


# ------------------------------------------------------------------ the words stay on their pictures
def test_only_the_shot_whose_words_are_too_long_gets_longer_and_the_next_keeps_its_length_and_its_line():
    at, secs = SV._part([2.0, 2.0], [(0, "N", 3.0), (1, "N", 0.8)], 0.1, 0.3); assert secs == [pytest.approx(3.1), 2.0] and at[0] == pytest.approx(0.1) and at[1] >= secs[0]
    at, secs = SV._part([2.0, 2.0, 2.0], [(0, "N", 1.0), (1, "N", 3.0), (2, "N", 0.8)], 0.1, 0.3); assert secs[0] == secs[2] == 2.0 and secs[1] == pytest.approx(3.1) and at[2] >= secs[0] + secs[1]

def test_a_line_over_several_shots_stretches_them_and_a_run_with_room_stays_as_planned():
    at, secs = SV._part([1.0, 1.0, 1.0, 1.0], [(0, "N", 3.0), (1, "N", 0.5)], 0.1, 0.3); assert secs == [pytest.approx(1.55), pytest.approx(1.55), 1.0, 1.0] and at[1] >= 3.1
    assert SV._part([2.0, 2.0], [(0, "N", 1.0), (1, "N", 0.8)], 0.1, 0.3) == ([0.1, 2.1], [2.0, 2.0]) and SV._part([2.0, 2.0], [], 0.1, 0.3) == ([], [2.0, 2.0])


# ------------------------------------------------------------------ from a stop to its go
def _stopped(go=True):
    st = copy.deepcopy(first()); b = next(b for b in st["beats"] if sum(x["seconds"] for x in b["shots"]) >= 3 and not b["sound"]["inside_of"]); n = len(b["shots"]); b["sound"].update(hits=[{"shot": 1, "at": 0.5, "what": SS.STOP}] + ([{"shot": n, "at": b["shots"][-1]["seconds"] - 0.2, "what": SS.GO}] if go else []), heart=None, breath=False, event="", silence=0)
    c = SS.plain_clock(st); return st, c, c[-1]["end"]

def test_the_music_stops_with_the_place_and_is_back_with_it(tmp_path, monkeypatch):
    import soundfile as sf
    st, c, t = _stopped(); sc = SS.score(st, c, t); (a, e), = sc["shut"]; monkeypatch.setattr(SS, "music_at", lambda st, k: "bed"); tone = lambda mood, n: np.sin(2 * np.pi * 220 * np.arange(n) / SS._SR)
    got = SS.track(st, c, t, "S1", str(tmp_path / "bed.wav"), music=tone); y, r = sf.read(got["music"]); loud = lambda p, q: float(np.sqrt(np.mean(y[int(p * r):int(q * r)] ** 2))); assert e - a > 1.0 and loud(a + 0.05, e - 0.05) < 1e-4 < 0.01 < loud(max(0.0, a - 0.4), a - 0.05) and loud(e + 0.02, e + 0.15) > 0.01

def test_a_stop_without_a_go_leaves_the_music_and_the_body_goes_on_in_a_stop():
    st, c, t = _stopped(go=False); sc = SS.score(st, c, t); assert sc["dead"] and sc["shut"] == []
    st, c, t = _stopped(); b = next(b for b in st["beats"] if any(h["what"] == SS.STOP for h in b["sound"]["hits"])); b["sound"]["heart"] = [90, 120]; sc = SS.score(st, c, t); (a, e), = sc["shut"]; assert any(a < q[0] < e for q in sc["hearts"])

def test_what_is_ordered_to_be_heard_in_a_stop_is_no_fault_and_the_rest_has_to_be_silent(tmp_path):
    sc = {"shut": [(2.0, 8.0)], "hits": [(3.0, "thud")]}; assert SS.closed(sc, [{"start": 5.0, "end": 6.0}]) == [(2.0, 2.95), (4.5, 5.0), (6.1, 8.0)] and SS.closed({"silences": []}, []) == []
    import soundfile as sf
    r = 8000; t = np.arange(r * 8) / r; line = (t >= 1) & (t < 3); say = {}
    for name, inside in (("music", 0.1), ("still", 0.0)):
        v = 0.2 * np.sin(2 * np.pi * 440 * t) * line; b = np.sin(2 * np.pi * 700 * t) * np.where((t > 4) & (t < 7), inside, 0.02); p = lambda k: str(tmp_path / f"{name}_{k}.wav")
        for k, x in (("v", v), ("b", b), ("m", v + b)): sf.write(p(k), np.stack([x, x], 1), r)
        say[name] = STR.heard({"path": p("m"), "stems": {"voice": p("v"), "bed": p("b")}, "score": {"silences": [], "shut": [(4.0, 7.0)]}}, [{"text": "one line", "start": 1.0, "end": 3.0}])[0]
    assert "not silent" in say["music"] and "not silent" not in say["still"]


# ------------------------------------------------------------------ a clip that is whole long enough
def _saw(monkeypatch, *says):
    asked = []; monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, episode=None, roles=(): asked.append(prompt) or (says[min(len(asked), len(says)) - 1])); monkeypatch.setattr(SP, "_DEEDS", {}); monkeypatch.setattr(SP, "_HEARD", {}); return asked

BAD = {"count": "one", "faults": [{"kind": "text", "what": "a word comes in", "moment": 19}], "appeal": 7, "draw": "", "deed": {"begins": 2, "ends": 8}}; WHOLE = {"count": "one", "faults": [], "appeal": 7, "draw": "", "deed": {"begins": 2, "ends": 8}}

def test_a_clip_faulty_only_in_its_last_second_is_cut_and_looked_at_again_and_nothing_is_bought(tmp_path, monkeypatch):
    st = first(); k = next(k for k in ST.filmed(st) if k > 1); p = write(tmp_path / "a.mp4", acts(5.0, 0.2, 4.8)); asked = _saw(monkeypatch, WHOLE); monkeypatch.setattr(SP, "_sure", lambda *a: (True, "yes")); see = lambda f: SP.look(f, st, k, None, "SHC1")
    first_ = {"faults": [("text", "a word comes in")], "when": [18 / 19], "appeal": 7.0, "draw": ""}; out = SP.whole_run(p, first_, 2.0, see, k, "SHC1"); assert out["faults"] == [] and len(asked) == 1 and 3.9 < STR._long(p) < 4.6 and STR._long(p[:-4] + "_bought.mp4") == pytest.approx(5.0, abs=0.1)

def test_the_moment_of_a_fault_is_kept(tmp_path, monkeypatch):
    st = first(); k = next(k for k in ST.filmed(st) if k > 1); p = write(tmp_path / "a.mp4", acts(5.0, 0.2, 4.8)); _saw(monkeypatch, BAD); monkeypatch.setattr(SP, "_sure", lambda *a: (True, "yes")); said = SP.look(p, st, k, None, "SHC2"); assert said["faults"] and said["when"] == [pytest.approx(18 / 19)]
    _saw(monkeypatch, WHOLE); assert "when" not in SP.look(p, st, k, None, "SHC2")

@pytest.mark.parametrize("when, need, deed, again", [([18 / 19], 4.5, None, "none"), ([None], 2.0, None, "none"), ([0.5], 1.5, (1.0, 4.0), "none"), ([18 / 19], 2.0, None, "bad")])
def test_else_the_clip_stays_as_it_was_said_to_be(tmp_path, monkeypatch, when, need, deed, again):
    """Too short a rest, a fault without a moment, a deed that would be cut, a rest that is faulty too."""
    p = write(tmp_path / "a.mp4", acts(5.0, 0.2, 4.8)); was = open(p, "rb").read(); monkeypatch.setattr(SP, "_DEEDS", {SP._print(p): deed} if deed else {}); said = {"faults": [("text", "x")], "when": when}
    see = (lambda f: pytest.fail("nothing is looked at")) if again == "none" else (lambda f: {"faults": [("arm", "y")]}); assert SP.whole_run(p, said, need, see, 2, "SHC3") is said and open(p, "rb").read() == was

def test_the_first_shot_never_loses_the_picture_the_film_opens_on(tmp_path, monkeypatch):
    p = write(tmp_path / "a.mp4", acts(5.0, 0.2, 4.8)); monkeypatch.setattr(SP, "_DEEDS", {}); said = {"faults": [("text", "x")], "when": [0.05]}; looked = []; see = lambda f: looked.append(f) or {"faults": []}
    assert SP.whole_run(p, said, 2.0, see, 1, "SHC4") is said and not looked and SP.whole_run(p, said, 2.0, see, 2, "SHC4")["faults"] == [] and len(looked) == 1

def test_the_makers_eye_asks_for_it_before_a_clip_is_ordered_again():
    import inspect
    assert 'whole_run(f, look(f, st, k, refs.get(k), ep), ST.used(st, k, secs)' in inspect.getsource(SP.make)


# ------------------------------------------------------------------ a repair that failed
def test_after_a_worse_repair_the_shots_of_the_first_film_lie_where_the_archive_takes_them(setting, monkeypatch, tmp_path):
    st = first(); wd = str(tmp_path); put = lambda n, x: open(os.path.join(wd, n), "wb").write(x); names = ("c0.mp4", "c1_rest.mp4", "c2_laid.mp4", "f1.png"); [put(n, b"first " + n.encode()) for n in names]; put("SHR1.mp4", b"film one"); setting("PAUSED", "FALSE")
    made = {"path": os.path.join(wd, "SHR1.mp4"), "seconds": 40.0, "cover": "", "stems": {}}; gf = {"ok": False, "failed": [("short_stranger", "missed")], "rows": []}; bad = {"ok": False, "failed": [("story_film", "it is a row of standing pictures")], "rows": []}
    v = {"secs": [2.5] * len(ST.shots(st)), "clock": [], "timeline": {"units": []}}; pl = {"shots": [{"i": i, "clip": f"c{i}.mp4", "slow": 1.0} for i in range(len(ST.shots(st)))], "seconds": 40.0}; was = copy.deepcopy(pl)
    monkeypatch.setattr(STR, "_wrong", lambda *a: {"story": copy.deepcopy(st), "said": "shot 2 is made again", "wrong": None}); monkeypatch.setattr(SP, "once_more", lambda *a, **k: True); monkeypatch.setattr(STR, "_tight", lambda *a: None); monkeypatch.setattr(STR, "_line_map", lambda *a: None)
    def make(*a, **k): [put(n, b"second") for n in names]; pl["shots"][1].update(clip="c1.mp4", slow=2.0); return {"clips": [], "pictures": [], "stood_in": [], "uncut": {}}
    monkeypatch.setattr(SP, "make", make); monkeypatch.setattr(STR, "film", lambda *a, **k: dict(made)); monkeypatch.setattr(STR, "judged", lambda *a, **k: bad)
    out = STR._mended(st, dict(ST.script(st)), made, gf, v, pl, {}, {"id": "SHR1"}, "SHR1", wd, []); assert out[3] is gf and all(open(os.path.join(wd, n), "rb").read() == b"first " + n.encode() for n in names) and pl == was
