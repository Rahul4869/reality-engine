"""Job 116 B: the ask is a joke of the story's own rule and it pays off at the end; a film made from a viewer's comment names who asked; somebody of an earlier film comes back. Offline, made-up stories only."""
import pytest
from whatifs import comicwrite as CW

JOKE = "Subscribe. I already drew you doing it."
ASK = "Subscribe. Draw it yourself."


def test_the_writer_is_asked_for_two_lines_the_joke_and_its_answer():
    t = CW.SUB_ASK
    assert '"sub_joke"' in t and '"sub_ask"' in t and "12 and 40 per cent" in t and "impossible rule" in t and "hero" in t and "answers" in t
    assert "never please, like or share" in t


@pytest.mark.parametrize("joke", ["Please subscribe, the pencil is waiting", "Like and subscribe for the pencil", "Subscribe", "", None, {"a": 1}, ASK])
def test_both_lines_go_through_the_same_bans_and_a_bad_joke_is_simply_not_written(joke):
    assert CW.sub_lines({"sub_joke": joke, "sub_ask": ASK}) == ("", ASK)


def test_a_good_pair_stands_and_either_one_may_be_missing():
    assert CW.sub_lines({"sub_joke": f" {JOKE} ", "sub_ask": ASK}) == (JOKE, ASK)
    assert CW.sub_lines({"sub_joke": JOKE}) == (JOKE, "") and CW.sub_lines({}) == ("", "") and CW.sub_lines(None) == ("", "")


def test_a_mend_that_forgets_the_two_lines_keeps_the_spines_and_asks_nothing_again(monkeypatch):
    calls = []
    monkeypatch.setattr(CW, "ask_read", lambda *a, **k: calls.append(a) or {"title": "t", "scenes": []})
    book = type("B", (), {"get": lambda self, key, purse, fn: fn()})()
    out = CW.mend_step({"title": "t", "scenes": [], "sub_joke": JOKE, "sub_ask": ASK}, ["a note"], None, None, book)
    assert out["sub_joke"] == JOKE and out["sub_ask"] == ASK and len(calls) == 1
