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
