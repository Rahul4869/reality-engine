"""1 JAN 2027, two jobs joined: a Short's standing question (Job 96) and the teaser for its film at the end (Job 109) never stand in one picture. Offline."""
import inspect
import numpy as np
from whatifs import filmteaser as FT, scenecut as SC
from tests.test_job96_question import Q, _film, _frame


def test_the_question_ends_where_the_teaser_begins_and_without_one_stands_to_the_end_over_no_other_words(tmp_path):
    silent, wav = _film(tmp_path); ass = SC.captions([], str(tmp_path / "c.ass")); png = str(tmp_path / "stand.png"); _lines, box = SC.stand_overlay(Q, png); x0, y0, x1, y1 = (int(v) for v in box)
    hook = str(tmp_path / "hook.png"); SC.hook_overlay("BRICKS FALL ON THE BOSS", hook); bare = SC.join(silent, wav, ass, str(tmp_path / "bare.mp4"), 4.0)
    stands = lambda path, t: np.abs(_frame(path, t, tmp_path)[y0:y1, x0:x1] - _frame(bare, t, tmp_path)[y0:y1, x0:x1]).mean() > 20
    for name, back, top in (("a", False, hook), ("b", True, hook), ("c", False, None)):
        got = SC.join(silent, wav, ass, str(tmp_path / f"{name}.mp4"), 4.0, hook_png=top, back=back, stand_png=png, stand_to=3.2)
        assert stands(got, 2.8) and not stands(got, 3.35) and not stands(got, 3.85), name
    (a, b, words, _x, y, an), = SC.small_writing({}, "SC1", "What If You Could Freeze Time", "", 30.0, "Who winds the last clock?", standing=True)      # no teaser: the film is named low, and no second question stands beside the first
    assert (b - a, y, an) == (2.0, FT.WORDS_Y, 2) and "Full film on YouTube:" in words and "winds" not in words and y > box[3] + 600
    src = inspect.getsource(SC._finish); assert "low = low if low or place == \"meta\" else small_writing(" in src and "stand_to=film_line[0][0] if film_line else None" in src
