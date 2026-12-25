"""THE WIDE FILM GOES NEAR (25 Dec 2026): one look at a picture finds everything its shots go near to, that look and the bought sheets stand in the price, and its pictures are enlarged by our own code before parts of them fill the screen.
Offline only, nothing is paid (WI_FAKE=1)."""
import json, os
import pytest
from whatifs import models as MDL, setfilm as SF, setplan as SPL, storylarge as LARGE, storytake as TK
from tests.test_job61_maker import _film, _frame, _png, _shot


def _near(**kw): return _shot(same=1, take="picture", **kw)

@pytest.fixture
def looks(monkeypatch):
    """What was asked, one entry a look; the blue half is found on the right, a hat is nowhere."""
    asked = []
    def ask(system, prompt, images, episode=None, **k):
        asked.append(prompt); names = [l.split(". ", 1)[1] for l in prompt.splitlines() if l[:1].isdigit()]
        return {"boxes": {str(i): [] if "hat" in n else [450, 700, 550, 900] for i, n in enumerate(names, 1)}}
    monkeypatch.setattr(MDL, "ask_vision", ask); return asked

def test_one_look_finds_everything_the_shots_of_a_picture_go_near_to(looks, tmp_path, monkeypatch):
    wd = str(tmp_path); _png(os.path.join(wd, "p001.png")); kept = []; monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.append(what))
    p, clock = _film([_shot(), _near(near="the blue wall"), _near(near="a hat"), _near(near="the blue wall", flip=True)]); assert SF.extra(p)["asks"] == 1
    SF.places(p, wd, "SF1"); assert len(looks) == 1 and kept == ["places"]
    right, middle, mirrored = (_frame(SF._cut(p, k, clock, [], wd, {}, "SF1")) for k in (2, 3, 4)); assert len(looks) == 1      # no shot asks again
    assert right[540, 300][0] > 200 and middle[540, 300][2] > 200 and mirrored[540, 1600][0] > 200      # the blue half fills the first; what is not there is seen from the middle; the mirror turns the place with the picture
    SF.places(p, wd, "SF1"); assert len(looks) == 1 and kept == ["places"]      # a later job, or the second mix, asks nothing
    _png(os.path.join(wd, "p001.png"), left=(0, 255, 0)); SF.places(p, wd, "SF1"); assert len(looks) == 2      # a picture drawn anew is looked at anew

def test_a_look_that_fails_stops_nothing(monkeypatch, tmp_path):
    wd = str(tmp_path); _png(os.path.join(wd, "p001.png")); monkeypatch.setattr(MDL, "ask_vision", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: pytest.fail("nothing was found, nothing is kept"))
    p, clock = _film([_shot(), _near(near="the blue wall")]); SF.places(p, wd, "SF1"); assert _frame(SF._cut(p, 2, clock, [], wd, {}, "SF1")).shape[:2] == (1080, 1920)

def test_the_price_holds_the_bought_sheets_and_the_looks_for_what_it_goes_near_to():
    a = SF.price(10, 1, 60, 60, writing=False); b = SF.price(10, 1, 60, 60, writing=False, sheets=5, asks=8); from whatifs import looks as LK, storyrun as STR; from whatifs.core import S
    assert b["lines"]["pictures"] - a["lines"]["pictures"] == pytest.approx(5 * LK.plan_usd() * S("USD_INR", float), abs=0.2) and b["lines"]["looks at them"] - a["lines"]["looks at them"] == pytest.approx(13 * STR.look_inr(), abs=0.2)
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: p = SPL.read(json.load(f))
    fs = p["film"]["script"]; fs["figures"].append({"id": "BAKER", "who": "the baker", "voice": "HE", "words": "A baker."}); p["alone"] = True; n = SF.extra(p)["sheets"]; fs["beats"][0]["shots"][0]["figures"] = ["BAKER"]
    assert SF.extra(p)["sheets"] == n + 1 and SF.extra(p, {"people": {}})["sheets"] == 0 and SF.extra(p, {"places": {}})["asks"] == 2 < SF.extra(p)["asks"]      # two of its near shots stand on a clip: each is looked at by itself

def test_a_picture_is_enlarged_in_squares_without_a_seam_and_keeps_what_it_shows(tmp_path, monkeypatch):
    """The squares and the drawn picture laid back; the net itself is a stand-in (onnxruntime is no part of a test machine: test_v12_b0b.ONLY_IN_PRODUCTION)."""
    import cv2, numpy as np
    class Net:
        def get_inputs(self): return [type("I", (), {"name": "x"})]
        def run(self, _out, fed): return [fed["x"].repeat(4, 2).repeat(4, 3)]
    monkeypatch.setattr(LARGE, "_NET", [Net()])
    f = _png(str(tmp_path / "p.png"), w=344, h=192); out = LARGE.larger(f, str(tmp_path / "big.png")); g, b = cv2.imread(f), cv2.imread(out); assert b.shape[:2] == (4 * 192, 4 * 344)
    small = cv2.resize(b, (344, 192), interpolation=cv2.INTER_AREA); assert np.abs(small.astype(int) - g.astype(int)).mean() < 3 and not np.array_equal(small[:, :150], small[:, 194:])      # the same picture, no colour moved, no seam

def test_the_film_is_cut_from_the_enlarged_pictures_and_goes_on_without_them(tmp_path, monkeypatch):
    wd = str(tmp_path); _png(os.path.join(wd, "p001.png")); p, clock = _film([_shot(), _near()]); monkeypatch.setattr(LARGE, "on", lambda: True); monkeypatch.setattr(LARGE, "larger", lambda pic, out: _png(out, left=(0, 255, 0), right=(0, 255, 0), w=3840, h=2144))
    SF.enlarged(p, wd, "SF1"); assert all(_frame(SF._cut(p, k, clock, [], wd, {}, "SF1"))[540, 960][1] > 200 for k in (1, 2))
    os.remove(os.path.join(wd, "p001_big.png")); monkeypatch.setattr(LARGE, "larger", lambda pic, out: 1 / 0); SF.enlarged(p, wd, "SF1"); assert _frame(SF._cut(p, 1, clock, [], wd, {}, "SF1"))[540, 300][2] > 200

def test_the_enlargers_file_is_the_one_we_know(): assert LARGE.right()
