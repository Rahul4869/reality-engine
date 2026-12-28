"""THE PIPELINE PAINTS THE WAY WE PAINT (28 Dec 2026): no catalogue poses, a camera in every field, our own style picture first among the references."""
import os

import pytest

from whatifs import paintbuy as PB, paintplan as PP

LOOK = "A lean young man of eighteen, black hair, green jacket"
DEEDS = [("hero_plants", "plants his feet wide before the danger, seen from low down"), ("hero_shields", "throws himself down on one knee, one arm flung back as a shield, from the side"),
         ("hero_points", "lunges straight at us, the pointing hand huge"), ("hero_shouts", "head thrown back, mouth torn open, seen from below")]


def _sheet(pairs, **k):
    return dict({"id": "fig_hero", "kind": "figure", "of": "hero", "look": LOOK, "layout": "row", "ground": "magenta", "fields": [{"name": n, "text": t} for n, t in pairs]}, **k)


def _said(pairs):
    return [w for w in PP.sheet_faults([_sheet(pairs)], {}) if "catalogue" in w or "camera" in w]


def test_deeds_pass_and_catalogue_poses_do_not(monkeypatch):
    monkeypatch.setattr(PP, "_deeds_on", lambda: True)
    assert _said(DEEDS) == []
    dull = [(n, t) for n, t in zip([d[0] for d in DEEDS], ["standing still", "standing upright, calm", "arm out, body motionless", "mouth open"])]
    said = _said(dull); assert any("catalogue" in w for w in said) and any("camera" in w for w in said)
    one = [DEEDS[0], DEEDS[1], DEEDS[2], ("hero_shouts", "standing still, seen from the front")]
    assert _said(one) == []
    monkeypatch.setattr(PP, "_deeds_on", lambda: False)
    assert _said(dull) == []


def test_the_order_asks_for_deeds_and_the_planner_is_told():
    text = PP.order(_sheet(DEEDS)); assert "No catalogue poses" in text and "exactly five fingers" in text and "front view" not in text
    asked = PP.sheets_system(); asked = asked if isinstance(asked, str) else str(asked)
    assert "NO CATALOGUE POSES" in asked and "AT ITS VERY PEAK" in asked and "three-quarter front view" not in asked


@pytest.mark.parametrize("kind,want", [("figure", "people.jpg"), ("place", "place.jpg")])
def test_our_style_picture_goes_first(monkeypatch, tmp_path, kind, want):
    style = tmp_path / "style"; style.mkdir()
    for n in ("people.jpg", "place.jpg"): (style / n).write_bytes(b"x" * 10)
    monkeypatch.setattr(PB, "STYLE_DIR", str(style)); own = tmp_path / "own.png"; own.write_bytes(b"y" * 10); got = []

    def buy(k, text, ep, path, refs=()):
        got.append((text, [os.path.basename(str(r)) for r in refs])); open(path, "wb").write(b"z" * 10)

    on = {"PAINT_STYLE_PICTURE_ON": True}; real = PB.S
    monkeypatch.setattr(PB, "S", lambda k, *a, **kw: on.get(k) if k in on else real(k, *a, **kw))
    sheet = _sheet(DEEDS, id=f"s_{kind}", kind=kind, text="THE ORDER")
    assert PB.buy_sheet("SCSTYLE1", sheet, wd=str(tmp_path / "a"), buy=buy, skip_pays=True, refs=[str(own)])
    text, refs = got[-1]; assert refs == [want, "own.png"] and text.startswith(PB.STYLE_SENTENCE) and "SECOND attached picture" in text and "THE ORDER" in text
    on["PAINT_STYLE_PICTURE_ON"] = False
    assert PB.buy_sheet("SCSTYLE2", dict(sheet, id=f"t_{kind}"), wd=str(tmp_path / "b"), buy=buy, skip_pays=True, refs=[str(own)])
    text, refs = got[-1]; assert refs == ["own.png"] and PB.STYLE_SENTENCE not in text and "reference picture" in text


def test_a_flying_being_may_take_the_wide_fields(monkeypatch):
    monkeypatch.setattr(PP, "_deeds_on", lambda: True)
    said = PP.sheet_faults([_sheet(DEEDS, layout="grid")], {}); assert not [w for w in said if "layout" in w]
    assert "two above, two below" in PP.order(_sheet(DEEDS, layout="grid")) and "side by side" in PP.order(_sheet(DEEDS))
    assert isinstance(PP.CAMERAS, dict)      # the film's own camera words keep their name


def test_a_missing_pose_is_asked_once_more_and_then_only_noted(monkeypatch):
    monkeypatch.setattr(PP, "_deeds_on", lambda: True)
    dull = _sheet([(d[0], "standing still") for d in DEEDS]); read = PP._sheet_reader({})
    with pytest.raises(ValueError, match="catalogue"): read({"sheets": [dull]})
    assert read({"sheets": [dull]})[0]["id"] == "fig_hero"
    broken = dict(dull, fields=dull["fields"][:2]); read = PP._sheet_reader({})
    for _ in range(2):
        with pytest.raises(ValueError): read({"sheets": [broken]})


def _drawn(path, shapes, ground=(255, 0, 255)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1600, 900), ground); d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, c in shapes: d.ellipse((x0, y0, x1, y1), fill=c)
    im.save(path); return str(path)


def test_a_wide_deed_is_cut_round_its_own_body(tmp_path):
    from PIL import Image
    import numpy as np
    red, blue, sand, teal = (200, 30, 30), (30, 60, 200), (200, 170, 110), (20, 130, 130)
    shapes = [(40, 200, 430, 860, red), (445, 60, 790, 860, blue), (815, 60, 1190, 860, sand), (1215, 100, 1560, 860, teal), (60, 120, 90, 150, red)]
    pic = _drawn(tmp_path / "sheet.png", shapes); sheet = _sheet(DEEDS)
    got = PB.cut(pic, sheet, out_dir=str(tmp_path / "f"), fid="SCCUT1")
    assert not [f for f in got["faults"] if "crosses" in f], got["faults"]
    first = np.array(Image.open(got["fields"][0]["file"]).convert("RGBA")); shown = first[first[..., 3] > 200][:, :3].astype(int)
    assert len(shown) and (np.abs(shown - np.array(red)).sum(1) < 60).mean() > 0.97      # nothing of the blue neighbour hangs in it
    plain = _drawn(tmp_path / "plain.png", [(60 + 400 * i, 80, 340 + 400 * i, 860, c) for i, c in enumerate((red, blue, sand, teal))])
    assert PB._own_fields(Image.open(plain).convert("RGB"), [(400 * i, 0, 400 * i + 400, 900) for i in range(4)], "figure", "magenta") is None
    stuck = _drawn(tmp_path / "stuck.png", [(40, 200, 460, 860, red), (440, 60, 790, 860, red)] + [s for s in shapes[2:4]])
    assert PB._own_fields(Image.open(stuck).convert("RGB"), [(400 * i, 0, 400 * i + 400, 900) for i in range(4)], "figure", "magenta") is None


def test_a_cut_figure_is_shown_on_plain_grey(tmp_path):
    import base64, io
    import numpy as np
    from PIL import Image
    a = np.zeros((40, 40, 4), np.uint8); a[:, :, 0] = 200; a[10:30, 10:30] = (20, 120, 40, 255)      # dirt under the clear part
    p = tmp_path / "x.png"; Image.fromarray(a, "RGBA").save(p)
    mime, b = PB._images([str(p)])[0]; im = np.array(Image.open(io.BytesIO(base64.b64decode(b))).convert("RGB")).astype(int)
    assert mime == "image/jpeg" and abs(im[2, 2] - 226).max() < 8 and abs(im[20, 20] - np.array([20, 120, 40])).max() < 30
    q = tmp_path / "y.png"; Image.new("RGB", (10, 10), (1, 2, 3)).save(q); assert PB._shown(str(q)) == str(q)
