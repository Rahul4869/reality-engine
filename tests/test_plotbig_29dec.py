"""RULES 42 (29 Dec 2026, the film the pipeline made alone): its writer hung up trousers on the Titanic, because the plot's order still spoke of a small stage, a list of props, a fixed cast and everyday wishes, while its readers threw out small everyday tricks. A painted and told film's plot is ordered with the law it is judged by, and nothing in it is small."""
import json
import pytest
from whatifs import comicwrite as CW, telling as TL
from tests.test_comicwrite import spine as make_spine

STAGE = ("jointed people", "WHAT WE CAN SHOW", "THE CAST:", "the camera stands still", "everyday wish")


def cells(setting, painted):
    setting("COMIC_DRAWER", "stage"); setting("TELLING_ON", "TRUE"); setting("PAINTED_ON", "TRUE" if painted else "FALSE"); setting("POWER_LAW_ON", "TRUE")


def ordered(tmp_path, spine, idea, step):
    seen = {}
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        seen.setdefault(step, system); return json.dumps(spine)
    purse = CW.Purse("T42", spent=lambda ep: 0.0, keep=0.0, stop=9999.0); book = CW.Book("T42", work=str(tmp_path))
    if step == "spine": CW.spine_step(idea, purse, ask, book)
    else: CW.mend_step(spine, ["scene 3: raise it"], purse, ask, book)
    return seen[step]


@pytest.mark.parametrize("step", ["spine", "mend"])
def test_a_painted_films_plot_is_ordered_big_and_by_the_law_it_is_judged_by(tmp_path, setting, step):
    cells(setting, True); setting("PROMISE_ON", "FALSE"); d = make_spine(); d["people"][1]["name"] = "Ilse"; d["power"] = True      # a free name: the painter knows no cast
    s = ordered(tmp_path, d, {"title": "What If the Sea Obeyed You?", "wish": "the sea obeys"}, step)
    assert not [w for w in STAGE if w in s]
    assert TL.law() in s and CW.plot_law().strip() in s and CW.power_law().strip() in s
    if step == "spine": assert "at a size nobody has ever seen" in s and "never a household chore" in s


def test_a_plain_painted_film_reads_no_power_law_and_an_unsaid_one_reads_it_with_an_if(setting):
    cells(setting, True)
    assert CW.power_law().strip() not in CW._plot_system("X", power=False) and "IF THE WISH IS A POWER" in CW._plot_system("X", power=None) and "IF THE WISH IS A POWER" not in CW._plot_system("X", power=True)


def test_the_words_of_a_painted_film_are_divided_without_our_stage(setting):
    cells(setting, True); s = CW._system("X")
    assert not [w for w in STAGE if w in s] and CW.law().strip()[:80] in s


def test_a_film_of_our_own_stage_is_ordered_as_before(tmp_path, setting):
    cells(setting, False)
    assert CW._plot_system("X", power=True) == CW._system("X", power=True) and "THE CAST:" in CW._plot_system("X")
    with pytest.raises(ValueError, match="not of the cast"): CW._in_cast("Ilse")


def test_every_small_sentence_of_the_order_is_really_replaced():
    assert all(CW.SPINE.count(old) == 1 for old, _new in CW.PLOT_WORDS) and "everyday" not in CW.plot_step(CW.SPINE)
