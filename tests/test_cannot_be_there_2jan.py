"""WHAT CANNOT BE THERE (2 Jan 2027): the paid look at a painted page also says what stands in a picture that cannot be there; that picture goes to the film's mending page, and no page is painted again for it. No key, no network."""
import pytest

from tests.test_deed_not_page_2jan import painted      # noqa: F401 (a fixture)
from tests.test_k30_faces import deed_run

ODD = ["", "windows over the tall one's coat", "None.", "a joint down the middle of the wall"]


@pytest.mark.parametrize("ok, fault", [(True, ""), (False, "windows are painted over somebody in field 2")])
def test_it_goes_to_the_mending_page_and_no_page_is_bought_again(tmp_path, monkeypatch, painted, ok, fault):
    rec, orders, asked, _p = deed_run(tmp_path, monkeypatch, painted, [{"ok": ok, "fault": fault, "deed": [True] * 4, "cannot": ODD}], name=f"ODD{ok}")
    assert 'And "cannot"' in asked[0] and len(asked) == len(orders) == 1 and rec["ready"] and len(rec["fields"]) == 4
    assert [(ODD[1] in m["why"], ODD[3] in m["why"], m["lost"]) for m in rec["mend"]] == [(True, False, False), (False, True, False)]


def test_without_a_mending_page_it_is_a_note(tmp_path, monkeypatch, painted, setting):
    setting("PAINT_MEND_PAGE", "FALSE"); rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [{"deed": [True] * 4, "cannot": ODD}], name="ODDNOTE"); assert rec["ready"] and len(orders) == 1


@pytest.mark.parametrize("said", ["windows", ["windows"], ["", "no", "nothing", "-"], None])
def test_nothing_or_an_unreadable_word_changes_nothing(tmp_path, monkeypatch, painted, said):
    rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [{"deed": [True] * 4, "cannot": said}], name="ODDNO" + str(len(str(said)))); assert rec["ready"] and len(orders) == 1 and not rec.get("mend")
