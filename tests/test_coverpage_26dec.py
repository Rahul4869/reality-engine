"""L165 (26 Dec 2026): what a page shows of an upright cover. Instagram's page shows the middle 3:4 and YouTube's the middle 2:3, so words, face and thing lie between line 260 and line 1660 of 1920."""
import numpy as np
import pytest
from PIL import Image

from whatifs import shorts2 as SH, storycover as COV
FIRST, LAST = 260 / 1920, 1660 / 1920

def _rows(path, plain):
    """The first and the last row that is not the plain ground, in parts of the height."""
    a = np.asarray(Image.open(path).convert("RGB"), dtype=int); hit = np.where((np.abs(a - np.array(plain)).sum(2) > 90).any(1))[0]; return hit[0] / a.shape[0], (hit[-1] + 1) / a.shape[0]

@pytest.mark.parametrize("words", ["CAUGHT", "NOBODY MOVES", "1 SOCK LEFT"])
def test_the_words_of_an_upright_cover_lie_where_both_pages_show_them(tmp_path, words):
    p = str(tmp_path / "c.jpg"); Image.new("RGB", (1080, 1920), (40, 90, 140)).save(p, quality=95); assert COV.set_words(p, words) == []; a, b = _rows(p, (40, 90, 140)); assert FIRST <= a and b <= LAST, (a, b)

def test_the_promise_on_the_plain_cover_lies_there_too(tmp_path):
    f = str(tmp_path / "f.png"); Image.new("RGB", (1080, 1920), (40, 90, 140)).save(f); p = SH.cover(f, "what if nobody ever slept", str(tmp_path / "c.jpg")); a, b = _rows(p, (40, 90, 140)); assert FIRST <= a and b <= LAST, (a, b)

def test_the_named_thing_lies_there_too():
    assert COV.EDGE >= FIRST - 1e-9 and 1 - COV.EDGE <= LAST + 1e-9
    for box in ([0.3, 0.3, 0.7, 0.6], [0.2, 0.05, 0.6, 0.5], [0.5, 0.6, 0.9, 0.95]):
        l, t, w, h = COV.window((1080, 1920), {"box": box}); assert t + FIRST * h <= box[1] * 1920 + 1 and box[3] * 1920 <= t + LAST * h + 1, box

def test_a_wide_cover_keeps_its_place(tmp_path):
    p = str(tmp_path / "w.jpg"); Image.new("RGB", (1280, 720), (40, 90, 140)).save(p, quality=95); assert COV.set_words(p, "NOBODY MOVES") == [] and _rows(p, (40, 90, 140))[0] < 0.12
