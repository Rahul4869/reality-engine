"""A red spot on a cheek that reads as blood is made a pale smear by our own program: no second painting, no second cover, no further look is paid for it. See docs/CURRENT/SYSTEM.md."""
import os, re
import cv2, numpy as np, pytest
from whatifs import loudcover as LC, paintbuy as PB, paintletters as LT

SKIN, RED = (128, 172, 226), (38, 28, 196)      # BGR


def face(path, spot=(700, 420), colour=RED, skin=SKIN, w=1360, h=768):
    """A painted head on a dusk wall; a red spot on its cheek, and a red scarf well below it."""
    im = np.full((h, w, 3), (92, 70, 52), np.uint8); cv2.circle(im, (660, 360), 210, skin, -1, cv2.LINE_AA); cv2.circle(im, (660, 360), 210, (20, 20, 24), 6, cv2.LINE_AA)
    for x in (590, 730): cv2.ellipse(im, (x, 330), (16, 26), 0, 0, 360, (12, 12, 12), -1, cv2.LINE_AA)
    cv2.rectangle(im, (520, 600), (800, 700), (40, 30, 190), -1)
    if spot: cv2.ellipse(im, spot, (18, 13), 20, 0, 360, colour, -1, cv2.LINE_AA)
    cv2.imwrite(str(path), im); return im


def reddest(im, x, y, r=34): q = cv2.cvtColor(im[y - r:y + r, x - r:x + r].astype(np.float32) / 255, cv2.COLOR_BGR2LAB); return float(q[..., 1].max())


@pytest.mark.parametrize("skin", [SKIN, (70, 104, 150), (52, 74, 110)])
def test_the_spot_goes_and_nothing_else_moves(tmp_path, skin):
    f = tmp_path / "a.png"; was = face(f, skin=skin); said = [[[700 / 1360, 420 / 768, 20 / 1360]]]
    done = LT.clean([str(f)], [[]], sheet="s1", ep="EP", red=said); now = cv2.imread(str(f)); assert list(done) == ["a.png"] and done["a.png"][0][4] == "red"
    assert reddest(was, 700, 420) > 50 and reddest(now, 700, 420) < 32
    far = np.hypot(*(np.mgrid[0:768, 0:1360] - np.array([420, 700])[:, None, None])) > 70; assert np.array_equal(was[far], now[far])      # eyes, scarf and wall as painted


def test_what_is_no_spot_is_left_and_told(tmp_path):
    f = tmp_path / "a.png"; was = face(f, spot=None)
    for at in ([0.515, 0.55, 0.02], [660 / 1360, 650 / 768, 0.03], [0.5, 0.5, 0.4], ["x"], None):      # plain skin, the scarf, half the picture, nonsense
        assert LT.clean([str(f)], [[]], red=[[at]]) == {}
    assert np.array_equal(was, cv2.imread(str(f)))


def test_it_is_laid_again_with_the_letters_wherever_the_sheet_is_cut_anew(tmp_path):
    f = tmp_path / "a.png"; sheet = tmp_path / "sheet.png"; im = face(f); big = np.zeros((768, 2720, 3), np.uint8); big[:, 1360:] = im; cv2.imwrite(str(sheet), big)
    done = LT.clean([str(f)], None, red=[[[700 / 1360, 420 / 768, 20 / 1360]]])
    assert LT.clean_sheet(str(sheet), [{"file": "a.png", "at": [1360, 0, 1360, 768]}], {k: [list(q) for q in v] for k, v in done.items()}) and reddest(cv2.imread(str(sheet)), 2060, 420) < 32      # out of the store it comes as lists


@pytest.mark.parametrize("fault, alone", [("a red drop on his cheek looks like blood", True), ("Blood on the boy's face", True), ("a red spot on the hand", True), ("blood on his cheek and a hand with six fingers", False),
                                          ("the mother is missing", False), ("her face is broken", False), ("", False)])
def test_only_a_red_spot_is_no_fault(fault, alone): assert LT.only_red(fault) is alone


def test_a_painting_with_a_red_spot_on_a_cheek_costs_no_second_order(tmp_path, setting):
    setting("PAINTED_ON", "TRUE"); files = []
    for i in range(4): files.append(str(tmp_path / f"f{i}.png")); face(files[-1], spot=(700, 420) if i == 2 else None)
    asked = []
    def look(system, prompt, images, episode=None):
        asked.append(prompt); return {"ok": False, "fault": "a red smear on his cheek could be blood", "faces": [[[.48, .47]]] * 4, "eyes": [[]] * 4, "shape": [""] * 4, "wrong": [False, False, True, False], "letters": [[]] * 4, "red": [[], [], [[700 / 1360, 420 / 768, .015]], []]}
    sheet = {"id": "s1", "beings": ["Tom"], "fields": [{"name": f"f{i}", "text": "Tom eats"} for i in range(4)]}
    assert PB._check_moment(files, sheet, look, "EP") == (True, "") and len(asked) == 1 and '"red"' in asked[0] and not sheet.get("_wrong") and not sheet.get("_deed")
    assert reddest(cv2.imread(files[2]), 700, 420) < 32


def test_the_painter_is_told_about_food_at_the_door_and_the_order_keeps_its_key():
    assert PB.FOOD.search("Tom eats the giant's cake") and not PB.FOOD.search("Tom repeats his jump over the wall") and "never red" in PB.FOOD_SAY
    sheet = {"text": "Tom eats the cake"}; assert PB.order_key(sheet) == PB.order_key(dict(sheet)) and PB.FOOD_SAY not in sheet["text"]


def test_a_cover_with_a_red_spot_is_made_pale_and_not_bought_again(tmp_path, monkeypatch, setting):
    f = tmp_path / "loud1.jpg"; face(f); monkeypatch.setattr(LC, "_kept_rows", lambda p: {}); c = {"n": 1, "path": str(f), "part": "loudcover1", "idea": {}}
    assert LC._pale(c, [[700 / 1360, 420 / 768, .015]], {"id": "EP"}, str(tmp_path)) is True and reddest(cv2.imread(str(f)), 700, 420) < 34
    assert LC._pale(c, [], {"id": "EP"}, str(tmp_path)) is False and LC._pale(c, [[.5, .5, .5]], {"id": "EP"}, str(tmp_path)) is False      # nothing named, or no spot: it is the fault it was
