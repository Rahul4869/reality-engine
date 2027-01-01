"""30 Dec 2026: every order of a painted sheet was refused at the sellers' door as too long (2,400 letters), at full price and at half price alike, and no test saw it because the stand-in
painter takes anything. So the orders are held to the REAL door here: the length a sheet of four full fields has, the loud cover with a fault to mend, and the real request body."""
import base64, io
import pytest
from PIL import Image
from whatifs import loudcover as LC, paintbuy as PB, samplekinds as SK, sellers as SL

FIELD = ("field {n}: deed_{n} - Camera from low down. The figure throws its whole weight forward over the front foot, chest out, one arm stretched high and far, the wrist twisted hard over, "
         "the fingers just opening round a small brass key which already tips downward. The other arm is thrown out for balance, the coat swinging wide. One eyebrow up, a smirk just starting to slide off. ")
LOOK = "Look, the same in every field: " + "a tall thin person with slick grey hair, pale eyes, a long dark coat, a plum waistcoat with a watch on a chain, " * 5
TAIL = "Drawn like a top cartoon film with cinematic light: bold clean ink lines of changing width, rich painted shading in flat steps, hot rim light from one side and cold rim light from the other. " * 3


def sheet_order():
    return "\n".join([PB.STYLE_SENTENCE, LOOK, "Ground: plain flat green everywhere behind the subject. " * 4] + [FIELD.format(n=n) for n in (1, 2, 3, 4)] + [TAIL, f"Use the SECOND attached picture: {PB.REF_SENTENCE}."])


def png():
    b = io.BytesIO(); Image.new("RGB", (64, 36), (40, 90, 200)).save(b, "PNG"); return b.getvalue()


@pytest.mark.parametrize("kind", [PB.KIND, PB.FALLBACK_KIND])
def test_the_order_of_a_full_sheet_passes_the_real_door(monkeypatch, kind):
    monkeypatch.setattr(SK, "_key", lambda p: "k"); t = sheet_order(); two = [(png(), "image/png")] * 2
    assert 3200 < len(t) < 5000 and SK._refused(kind, t, None, two, None) == ""
    assert "too long" in SK._refused(kind, "a " * SK.WIDE_TEXT_MOST, None, two, None)      # the door still has a limit


def test_a_full_sheet_reaches_the_painter_with_every_word_and_comes_back_as_a_picture(monkeypatch):
    monkeypatch.setattr(SK, "_key", lambda p: "k"); sent = []; t = sheet_order()

    class R:
        status_code = 200; headers = {}; text = ""
        def json(self): return {"status": "completed", "steps": [{"content": [{"type": "image", "mime_type": "image/png", "data": base64.b64encode(png()).decode()}]}], "usage": {}}

    class H:
        def post(self, url, **k): sent.append(k["json"]); return R()
        def get(self, url, **k): return R()
    r = SK.call(PB.KIND, t, refs=[(png(), "image/png")], http=H())
    assert t[-200:].split("\n")[-1] in str(sent[0]) and "deed_4" in str(sent[0]) and r["why"] != "the words are empty, not plain or too long", r["why"]


def test_the_loud_cover_keeps_its_last_words_and_the_fault_to_mend():
    long = "a very large and very clearly described thing that everybody knows " * 3
    idea = {"moment": long, "hero_does": long, "hero_face": "huge grin, " * 10, "other": long, "sky_and_colours": long, "word": "NOW", "in_the_air": ["one spoon", "two hats", "three chairs", "four pots", "five shoes"],
            "being_colour": "warm red " * 12, "behind_colour": "cold blue " * 12, "looks": long}
    t = LC.order(idea, {"title": "T"}, "the thing is hidden behind the hand")
    assert "no logo, no border." in t and t.rstrip().endswith("the thing is hidden behind the hand.") and len(t) <= SK.text_most(LC.WIDE_KIND)
    assert "two hats" not in t and "a muted background with one warm accent, never black" in t      # nothing flies about for its own sake, and what is lit pops


def test_a_busy_corner_is_noted_after_its_one_more_try_and_a_dark_picture_is_not():
    assert LC._colour_only({"faults": [("corner", ""), ("contrast", "")]}) and not LC._colour_only({"faults": [("corner", ""), ("brightness", "")]}) and not LC._colour_only({"faults": []})
