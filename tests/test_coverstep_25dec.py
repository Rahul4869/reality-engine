"""25 Dec 2026, board L107: the pipeline's own cover step. A story with the field "cover" (draw, words, figures) gets ONE picture of its own, the letters are set by code and checked by code, a failed picture is made once more, then the film's
frame with the words is used. Stand-in makers and eyes only: no key, no network, no money."""
import numpy as np, pytest
from PIL import Image
from whatifs import core, storycover as COV, storypics as SP, storyshort as ST
from tests.test_covers_24dec import _is_shot, eye, fine, job, tale      # noqa: F401 (fixtures)

SCENE = "Down the aisle of a sunny city bus runs somebody one cannot see, only a flowered hat and one orange sock; the young woman stares at the sock, the old lady looks calmly up at the hat."

def story(words="1 SOCK LEFT", **c):
    st = tale("invisible"); st["cover"] = {"draw": SCENE, "words": words, "figures": ["YOU", "MAYA", "LADY"], **c}; return st

@pytest.fixture(autouse=True)
def on(setting): setting("STORY_COVER_ON", "TRUE")

def _letters(path):
    a = np.asarray(Image.open(path).convert("RGB"), dtype=int); m = ((a[:, :, 0] > 225) & (a[:, :, 1] > 200) & (a[:, :, 2] < 60)) | (a.min(2) > 240)
    y, x = np.nonzero(m); return (x.min(), y.min(), x.max(), y.max(), a.shape[1], a.shape[0]) if len(y) else None

def test_the_story_with_a_cover_gets_one_picture_of_its_own_from_it():
    t = COV.wanted(story()); assert t["own"]["start"] == SCENE and t["own"]["figures"] == ["YOU", "MAYA", "LADY"] and t["words"] == "1 SOCK LEFT" and t["word"] == "" and t["shot"] == 3 and COV.pictures(story()) == 2
    w = SP.picture_words(COV._alone(story(), t, t["own"]), 1, short=True); assert w.startswith(SCENE) and COV.COVER_FRAME in w and "no text, no letters" in w and "SOCK LEFT" not in w

def test_the_switch_and_a_story_without_the_field_leave_the_cover_as_it_was(setting):
    bare = {k: v for k, v in story().items() if k != "cover"}; assert "words" not in COV.wanted(bare); setting("STORY_COVER_ON", "FALSE"); assert COV.wanted(story()) == COV.wanted(bare)

def test_code_sets_the_letters_on_the_bought_picture(job, eye):
    p, note = job.go(story()); assert note["status"] == "good" and note["bought"] == 1 == len(job.bought) == len(eye.asked)
    x0, y0, x1, y1, w, h = _letters(p); assert y1 < 0.8 * h and y0 >= 0.08 * h and x1 <= 0.9 * w and x0 >= 0.1 * w and (x1 - x0) > 0.5 * w

@pytest.mark.parametrize("size", [(1080, 1920), (1920, 1080)])
@pytest.mark.parametrize("words", ["1 SOCK LEFT", "SHOES DON'T LIE", "1 SNORE = GOLD", "TAP = X2"])
def test_the_letters_read_at_110_dots_and_leave_the_lowest_fifth_and_the_right_edge(tmp_path, size, words):
    p = str(tmp_path / "c.jpg"); Image.new("RGB", size, (20, 60, 90)).save(p); assert COV.set_words(p, words) == []
    x0, y0, x1, y1, w, h = _letters(p); assert y1 < 0.8 * h and x1 <= 0.9 * w

@pytest.mark.parametrize("words", ["", "ONE TWO THREE FOUR", "INCOMPREHENSIBILITIES UNQUESTIONABLY INDISTINGUISHABLE"])
def test_words_that_do_not_pass_are_not_set(tmp_path, words):
    p = str(tmp_path / "c.jpg"); Image.new("RGB", (1080, 1920), (20, 60, 90)).save(p); assert COV.set_words(p, words) and _letters(p) is None

def test_a_bad_picture_is_made_once_more_then_the_films_frame_carries_the_words(job, eye):
    eye.line = [fine(clear="no")]; p, note = job.go(story()); assert note["status"] == "the film's frame with the words" and note["bought"] == 2 == len(job.bought) and _letters(p)

def test_a_scene_is_not_asked_to_be_one_huge_thing(job, eye):
    eye.line = [fine(huge="no", whole="no")]; assert job.go(story())[1]["status"] == "good" and len(job.bought) == 1

def test_a_film_never_waits_for_its_cover(job, eye):
    job.says = (False, "the month is full"); p, note = job.go(story()); assert note["status"] == "the film's frame with the words" and not job.bought and _letters(p)
