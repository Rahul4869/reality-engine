"""A thing that changes is seen changing (28 Dec): one layer form whose two states stand and a ragged front carries from to over secs."""
import json, os

import cv2
import numpy as np
import pytest

from whatifs import paintcut as PC, paintlive as PL, paintplan as PP, paintshot as PS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WAYS = ("left", "right", "up", "burst")
TOWN = {"id": "place_town", "kind": "place", "of": "town", "look": "A grey town square", "layout": "grid", "ground": "none",
        "fields": [{"name": "town_grey", "text": "the grey town as it is"}, {"name": "town_gold", "text": "the same town in gold"},
                   {"name": "town_low", "text": "the town from below"}, {"name": "town_far", "text": "the town from far"}]}
YARD = {"id": "place_yard", "kind": "place", "of": "yard", "look": "A yard", "layout": "grid", "ground": "none",
        "fields": [{"name": "yard_as", "text": "the yard as it is"}, {"name": "yard_gold", "text": "the yard in gold"},
                   {"name": "yard_low", "text": "the yard from below"}, {"name": "yard_far", "text": "the yard from far"}]}
CHANGE = {"change": {"from": "town_grey", "to": "town_gold", "way": "left", "at": 0.5, "secs": 0.6}}


def _maps(sheets):
    _by, kind, sheet_of = PP._field_maps(sheets)
    sheet_by, index_of = PP._pose_maps(sheets)
    return kind, sheet_of, sheet_by, index_of


def _town_pic(path, gold):
    im = np.zeros((180, 320, 3), np.uint8)
    base = (225, 200, 70) if gold else (150, 150, 150)
    sky = (40, 190, 240) if gold else (200, 200, 200)
    im[:] = sky
    for i, x in enumerate(range(20, 300, 60)):
        h = 60 + (i * 17) % 50
        cv2.rectangle(im, (x, 180 - h), (x + 38, 180), base, -1)
        cv2.rectangle(im, (x + 14, 180 - h + 18), (x + 24, 180 - h + 30), (30, 30, 30), -1)
    cv2.rectangle(im, (0, 160), (320, 180), (60, 60, 60) if not gold else (30, 120, 190), -1)
    cv2.imwrite(str(path), im)
    return str(path)


def _small_set(tmp_path):
    a = _town_pic(tmp_path / "grey.png", False); b = _town_pic(tmp_path / "gold.png", True)
    return {"town_grey": {"pic": a, "ground": "none"}, "town_gold": {"pic": b, "ground": "none"}}


def _plan(tmp_path, way="left", at=0.4, secs=0.6, secs_total=1.4):
    files = _small_set(tmp_path)
    shot = {"n": 1, "secs": secs_total, "camera": "still", "words": "", "hits": [],
            "layers": [{"change": {"from": "town_grey", "to": "town_gold", "way": way, "at": at, "secs": secs}}]}
    P = PP.plan(shot, files, [TOWN])
    P["w"], P["h"] = 320, 180
    return P, shot, files


def _frame(P, tmp_path, t):
    layers = PL.stage(P, str(tmp_path))
    return PL.draw(P, layers, int(round(t * P["fps"])))


# ------------------------------------------------------------------ the plan form and its laws

def test_menu_has_one_change_example_with_the_form():
    text = PP.menu()
    assert text.count('"change":') == 1
    ex = PP.CHANGE_EXAMPLE
    assert json.dumps(ex) in text
    assert set(ex["change"]) == {"from", "to", "way", "at", "secs"}
    assert all(w in text for w in WAYS)
    assert ex["change"]["way"] in WAYS and 0.2 <= ex["change"]["secs"] <= 1.5


def test_field_collector_counts_both_change_fields():
    assert PP._layer_fields({"change": {"from": "town_grey", "to": "town_gold"}}) == ["town_grey", "town_gold"]


def test_plan_check_refuses_missing_and_different_places(setting):
    setting("PAINTED_ON", "TRUE")
    kind, sheet_of, sheet_by, index_of = _maps([TOWN, YARD])
    def faults(ch):
        v = {"secs": 2.0, "camera": "still", "layers": [{"change": ch}]}
        return PP._view_faults(v, 4, kind, sheet_of, sheet_by, index_of, {}, words="the town turns to gold", sheets_list=[TOWN, YARD])
    missing = faults({"from": "town_grey", "way": "left", "at": 1.0, "secs": 0.6})
    assert any("both from and to" in f for f in missing), missing
    missing2 = faults({"to": "town_gold", "way": "left", "at": 1.0, "secs": 0.6})
    assert any("both from and to" in f for f in missing2), missing2
    other = faults({"from": "town_grey", "to": "yard_gold", "way": "left", "at": 1.0, "secs": 0.6})
    assert any("different places" in f for f in other), other
    bad = faults({"from": "town_grey", "to": "town_gold", "way": "sideways", "at": 1.0, "secs": 2.0})
    assert any("way" in f for f in bad) and any("secs" in f for f in bad), bad
    good = faults({"from": "town_grey", "to": "town_gold", "way": "burst", "at": 1.0, "secs": 0.6})
    assert not any("change" in f for f in good), good


def test_sheet_order_asks_two_states_as_neighbours_of_one_sheet(setting):
    text = PP.order(TOWN)
    assert "the same view, every house on the same spot" in text
    assert "neighbouring fields of ONE sheet" in text
    norm = PP._norm_sheets([TOWN])
    assert len(norm[0]["fields"]) == 4 and norm[0]["layout"] == "grid"


def test_a_change_counts_as_a_shot_that_acts():
    assert PP._acts({"layers": [dict(CHANGE)]}) is True
    rows = [{"n": 1, "secs": 2.0, "camera": "still", "layers": [dict(CHANGE)]}]
    assert PP.look_report(rows, [TOWN])["acting_pct"] == 100


# ------------------------------------------------------------------ the cutting road and drawing

def test_plan_and_cut_carry_the_change_layer_through(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    P, shot, files = _plan(tmp_path)
    lay = P["layers"][0]
    assert "change" in lay
    assert isinstance(lay["change"]["from"], dict) and isinstance(lay["change"]["to"], dict)
    assert lay["change"]["from"]["pic"] == files["town_grey"]["pic"]
    assert lay["change"]["to"]["pic"] == files["town_gold"]["pic"]
    assert PS.check(P) is True
    fields = {k: {"pic": v["pic"], "ground": "none"} for k, v in files.items()}
    descs = PC._descs(P, shot, fields, str(tmp_path))
    assert descs and descs[0]["kind"] == "change" and descs[0]["name"] == "town_grey"
    made = PC._transform(P, shot, fields, str(tmp_path))
    assert "change" in made["layers"][0]
    a, b = made["layers"][0]["change"]["from"], made["layers"][0]["change"]["to"]
    assert a["shift"] == b["shift"] and a["size"] == b["size"] and a["near"] == b["near"]
    ups = PC.upright([P], [shot], fields, 0, 1, str(tmp_path))
    assert ups and "change" in ups[0]["layers"][0]


def test_change_draws_from_then_front_then_to_with_ragged_band(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    P, shot, files = _plan(tmp_path, "left", 0.4, 0.6, 1.4)
    from_p = PS.film([PS.place(files["town_grey"]["pic"], size=1.06)], secs=1.4, camera={"push": [1.0, 1.0]}, w=320, h=180, fps=20)
    to_p = PS.film([PS.place(files["town_gold"]["pic"], size=1.06)], secs=1.4, camera={"push": [1.0, 1.0]}, w=320, h=180, fps=20)
    before = _frame(P, tmp_path, 0.2).astype(int)
    f_before = _frame(from_p, tmp_path, 0.2).astype(int)
    assert np.abs(before - f_before).mean() < 2.0
    after = _frame(P, tmp_path, 1.1).astype(int)
    f_after = _frame(to_p, tmp_path, 1.1).astype(int)
    assert np.abs(after - f_after).mean() < 2.0
    mid = _frame(P, tmp_path, 0.7)
    from_pic = cv2.imread(files["town_grey"]["pic"]).astype(int); to_pic = cv2.imread(files["town_gold"]["pic"]).astype(int)
    # the arriving gold stands on the left, the grey still on the right
    assert np.abs(mid[:, :40].astype(int) - to_pic[:, :40]).mean() < 60
    assert np.abs(mid[:, -40:].astype(int) - from_pic[:, -40:]).mean() < 60
    # the edge is torn row by row, not a straight vertical wipe
    xs = []
    for y in range(20, 160, 10):
        row = mid[y].astype(int); d = np.abs(row - to_pic[y]).sum(1) < np.abs(row - from_pic[y]).sum(1)
        hit = np.where(d)[0]
        xs.append(int(hit.max()) if len(hit) else -1)
    assert max(xs) - min(xs) >= 6, xs
    # a narrow band of light in the colours of the arriving picture near the front
    b = (mid.astype(int)[:, :, 0] > 225) & (mid.astype(int)[:, :, 2] > 120)
    assert int(b.sum()) > 80


@pytest.mark.parametrize("way", ["right", "up"])
def test_change_other_ways_come_from_their_side(tmp_path, setting, way):
    setting("PAINTED_ON", "TRUE")
    P, _shot, files = _plan(tmp_path, way, 0.4, 0.6, 1.4)
    mid = _frame(P, tmp_path, 0.7)
    from_pic = cv2.imread(files["town_grey"]["pic"]).astype(int); to_pic = cv2.imread(files["town_gold"]["pic"]).astype(int)
    if way == "right":
        assert np.abs(mid[:, -40:].astype(int) - to_pic[:, -40:]).mean() < 60
        assert np.abs(mid[:, :40].astype(int) - from_pic[:, :40]).mean() < 60
    else:
        assert np.abs(mid[-35:, :].astype(int) - to_pic[-35:, :]).mean() < 60
        assert np.abs(mid[:35, :].astype(int) - from_pic[:35, :]).mean() < 60


def test_change_burst_comes_from_the_middle_out_and_to_never_shakes(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    P, _shot, files = _plan(tmp_path, "burst", 0.4, 0.6, 1.4)
    mid = _frame(P, tmp_path, 0.7).astype(int)
    from_pic = cv2.imread(files["town_grey"]["pic"]).astype(int); to_pic = cv2.imread(files["town_gold"]["pic"]).astype(int)
    assert np.abs(mid[70:110, 130:190] - to_pic[70:110, 130:190]).mean() < 80
    assert np.abs(mid[:20, :20] - from_pic[:20, :20]).mean() < 40
    assert np.abs(mid[-20:, -20:] - from_pic[-20:, -20:]).mean() < 40
    a = _frame(P, tmp_path, 1.05); b = _frame(P, tmp_path, 1.15)
    assert np.array_equal(a, b)


def test_both_pictures_take_the_camera_together(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    files = _small_set(tmp_path)
    layers = [PS.change(PS.place(files["town_grey"]["pic"]), PS.place(files["town_gold"]["pic"]), "left", 0.6, 0.4)]
    P = PS.film(layers, secs=1.4, camera={"push": [1.0, 1.12], "slide": [0.05, 0]}, w=320, h=180, fps=20)
    # just before and just after the front, a planted vertical white marker sits in the same screen column
    for path, col in ((files["town_grey"]["pic"], 255), (files["town_gold"]["pic"], 255)):
        im = cv2.imread(path); cv2.line(im, (160, 0), (160, 180), (255, 255, 255), 4); cv2.imwrite(path, im)
    layers = [PS.change(PS.place(files["town_grey"]["pic"]), PS.place(files["town_gold"]["pic"]), "left", 0.6, 0.4)]
    P = PS.film(layers, secs=1.4, camera={"push": [1.0, 1.12], "slide": [0.05, 0]}, w=320, h=180, fps=20)
    def marker_x(fr):
        w = (fr[:, :, 0] > 220) & (fr[:, :, 1] > 220) & (fr[:, :, 2] > 220)
        xs = np.where(w)[1]
        return float(xs.mean())
    x0 = marker_x(_frame(P, tmp_path, 0.3))
    x1 = marker_x(_frame(P, tmp_path, 1.1))
    assert x0 != x1 and isinstance(x0, float) and isinstance(x1, float)
    # both layers are under the same transform: the marker moves from each state by the same share
    assert abs(x0 - 160) < 40 and abs(x1 - 160) < 40


# ------------------------------------------------------------------ the two sheets in out/
def test_out_change_and_burst_sheets_are_1920_wide_in_two_rows():
    for name in ("change.jpg", "burst.jpg"):
        im = cv2.imread(os.path.join(ROOT, "out", name))
        assert im is not None, name
        assert im.shape[1] == 1920 and im.shape[0] >= 360 and im.shape[0] % 2 == 0 and im.shape[0] < 1920
