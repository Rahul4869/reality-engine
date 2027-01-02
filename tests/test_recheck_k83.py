"""Second reading of K83 (whatifs/firsttry.py and its makers). Fake mode, no keys, no network."""
import pytest

from whatifs import core, firsttry as FT, flowplan as FP, paintbuy as PB


@pytest.fixture(autouse=True)
def _on(setting):
    setting("FIRST_GO_ON", "TRUE"); core.set_setting("FIRST_GO_ON", "TRUE")


def _sheet(more=""):
    people = FP.people_of([{"name": "Mira", "called": "the tall woman in the blue coat", "look": "a woman of thirty", "clothes": "a blue coat, black trousers, brown boots"},
                           {"name": "Tom", "called": "the short man in the red jacket", "look": "a man of fifty", "clothes": "a red jacket, grey trousers, black shoes"}])
    scenes = [{"n": k, "place": "a wooden bridge at night", "view": "from the front", "first": "The tall woman in the blue coat pulls the short man in the red jacket up. " + more, "who": ["Mira", "Tom"]} for k in range(1, 5)]
    return FP.scene_sheets(scenes, people)[0]


def _three_kinds():
    for fid in ("F0", "F1"):
        for n, why in enumerate(["Mira is missing", "the man is missing", "a hand is melted", "a hand is melted", "a dog comes from nowhere", "a dog comes from nowhere"]):
            FT.sheet(fid, f"s{n}", [why], names=["Mira"])
        FT.record({"id": fid, "closed": "2026-12-29T10:00:00Z"}, ended=True)


def _fields(text):
    words, _pics = PB._mended(PB.KIND, {}, text, [], "/tmp")
    return [l for l in words.split("\n") if l.startswith("field ")]


def test_the_painters_lesson_never_shortens_a_long_orders_fields():
    long = " ".join(f"step {i}: she lifts the lantern high over the dark water" for i in range(300))
    before = FP.order(_sheet(long))
    _three_kinds()
    assert len(FT.active()) == 3
    after = FP.order(_sheet(long))
    assert _fields(after) == _fields(before)      # the painter takes 8000 letters: what is over is cut off the longest field, its clothes last
    assert PB.order_key({"text": after}) == PB.order_key({"text": before})


def test_a_short_order_still_carries_all_three_sentences():
    _three_kinds()
    text = FP.order(_sheet())
    line = next(l for l in text.split("\n") if l.startswith(FT.SEE))
    assert all(s in line for k, _w, s in FT.KINDS if k in FT.active())
