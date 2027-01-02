"""Job 125 point 1 (1 Jan 2027): a look that gives no answer on "same being" is asked once more and never buys another painting. No key, no network, no money."""
import copy
import pytest
from whatifs import paintbuy as PB
from tests.test_facesfill_30dec import FACES, _field, _sheet


@pytest.fixture(autouse=True)
def _on(monkeypatch): monkeypatch.setattr(PB, "_faces_fill", lambda: True)


def _road(monkeypatch, tmp_path, answers):
    """sheet_ready with a stand-in seller (one good sheet each time) and a look that gives these "same" answers one after the other."""
    bought, asked = [], []
    def buy_sheet(fid, trial, folder, **k):
        p = str(tmp_path / f"s{len(bought)}.png"); bought.append(p); return _sheet(p, [_field(low=290)] * 4)
    def points(files, sheet, look, ep):
        asked.append(1); return [{} for _ in files], answers[min(len(asked), len(answers)) - 1], None
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet); monkeypatch.setattr(PB, "_points_sheet", points)
    sheet = copy.deepcopy(FACES)
    return PB.sheet_ready("SCJ125", sheet, wd=str(tmp_path / "w"), buy=lambda *a, **k: None), bought, asked


def test_1_no_answer_on_the_same_being_is_asked_once_more_and_the_answer_is_used(monkeypatch, tmp_path):
    got, bought, asked = _road(monkeypatch, tmp_path, [None, True])
    assert got["ready"] and len(bought) == 1 and len(asked) == 2 and not got.get("unlooked")


def test_1_two_looks_without_an_answer_keep_the_painting_with_a_note(monkeypatch, tmp_path):
    got, bought, asked = _road(monkeypatch, tmp_path, [None, None])
    assert got["ready"] and len(bought) == 1 and len(asked) == 2 and got.get("unlooked") is True


def test_1_only_a_not_the_same_answer_buys_again(monkeypatch, tmp_path):
    got, bought, asked = _road(monkeypatch, tmp_path, [False, True])
    assert len(bought) == 2
