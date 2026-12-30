"""RULES 68 (30 Dec 2026): a close-up that fills its field is taken; after the second painting one bad field never costs the whole paid sheet. No key, no network, no money."""
import numpy as np
import pytest
from whatifs import paintbuy as PB

FACES = {"id": "faces_hero", "kind": "faces", "of": "hero", "layout": "grid", "ground": "green", "look": "a boy", "fields": [{"name": n, "text": n} for n in ("still", "talk", "fear", "joy")]}


def _field(head=(200, 40, 600, 330), low=300, side=False, half=False):
    """One close-up, 800 by 450 on green: a head, and a coat that fills the lower part from side to side."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (800, 450), (0, 255, 0)); d = ImageDraw.Draw(im)
    d.ellipse(head, fill=(210, 160, 120)); d.rectangle((0, low, 799, 449), fill=(120, 70, 40)); d.rectangle((30, 120, 770, 449), fill=(120, 70, 40))
    if side: d.rectangle((0, 0, 799, 449), fill=(210, 160, 120)); d.rectangle((0, 0, 799, 60), fill=(0, 255, 0))
    if half: d.ellipse((-300, 10, 300, 440), fill=(210, 160, 120))
    return np.array(im)


def _sheet(path, fields):
    from PIL import Image
    im = Image.new("RGB", (1600, 900), (0, 255, 0))
    for i, f in enumerate(fields): im.paste(Image.fromarray(f), ((i % 2) * 800, (i // 2) * 450))
    im.save(path); return str(path)


@pytest.fixture(autouse=True)
def _on(monkeypatch): monkeypatch.setattr(PB, "_faces_fill", lambda: True)


def test_a_face_that_fills_its_field_with_a_coat_from_side_to_side_is_taken():
    faults, info = PB._checks(_field(low=290), "fear", "faces", "green")
    assert faults == [] and info["ground_share"] < PB.GROUND_MIN      # this very share refused the whole sheet before


def test_half_a_head_is_still_no_face():
    assert PB._checks(_field(half=True), "fear", "faces", "green")[0]
    assert PB._checks(_field(head=(100, -200, 700, 330)), "fear", "faces", "green")[0]      # cut through at the top
    assert PB._checks(_field(side=True), "fear", "faces", "green")[0]


def test_a_figure_keeps_its_strict_ground(monkeypatch):
    assert PB._checks(_field(low=290), "run", "figure", "green")[0]
    monkeypatch.setattr(PB, "_faces_fill", lambda: False); assert PB._checks(_field(low=290), "fear", "faces", "green")[0]


def _road(monkeypatch, tmp_path, pictures):
    """sheet_ready with a stand-in seller that gives these pictures one after the other, and a look that says yes."""
    bought = []
    def buy_sheet(fid, trial, folder, **k):
        p = str(tmp_path / f"s{len(bought)}.png"); bought.append(p); return _sheet(p, pictures[min(len(bought), len(pictures)) - 1])
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet); monkeypatch.setattr(PB, "_points_sheet", lambda files, sheet, look, ep: ([{} for _ in files], True, None))
    import copy
    sheet = copy.deepcopy(FACES); return PB.sheet_ready("SCF9", sheet, wd=str(tmp_path / "w"), buy=lambda *a, **k: None), sheet, bought


def test_after_the_second_painting_the_good_fields_are_used(monkeypatch, tmp_path):
    good, bad = _field(low=290), _field(half=True)
    got, sheet, bought = _road(monkeypatch, tmp_path, [[good, bad, good, good]])
    assert got["ready"] and len(bought) == 2 and [f["name"] for f in got["fields"]] == ["still", "fear", "joy"] == [f["name"] for f in sheet["fields"]]


def test_with_one_good_field_the_sheet_is_lost_as_before(monkeypatch, tmp_path):
    good, bad = _field(low=290), _field(half=True)
    got, _s, bought = _road(monkeypatch, tmp_path, [[good, bad, bad, bad]])
    assert not got["ready"] and len(bought) == 2


def test_a_good_first_painting_is_never_bought_twice(monkeypatch, tmp_path):
    got, _s, bought = _road(monkeypatch, tmp_path, [[_field(low=290)] * 4]); assert got["ready"] and len(got["fields"]) == 4 and len(bought) == 1
