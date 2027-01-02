"""FEWER PAID LOOKS (2 Jan 2027, row 93): a told story is heard once, what he names is told anew once, nobody hears it again; the finished film is not held beside a hit. Offline, made-up stories only."""
import pytest
from whatifs import besidehit as BH, core, costguard as CG, decided as D, tellexample as EX, telling as TL
from tests import test_listener_1jan as L
from tests.test_mix_2jan import Ask


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "JUDGED_ON"): setting(k, "TRUE")
    setting("OPENINGS_ON", "FALSE")
    for k, n in (("shortest_words", 1400), ("least_words", 1200), ("too_long_words", 1650)): monkeypatch.setattr(TL, k, lambda *a, n=n: n)


def test_one_hearing_one_mend_whatever_he_says(tmp_path):
    every = {"clear": False, "stay": False, "stretches": L.rows(s2={"new": False})}; ask = Ask(every, every, every, anew={2: L.sung("tea", 9)}); got, book = L.told(tmp_path, ask)
    assert ask.steps() == ["telling", "telling_reader", "telling_mend"] and "sang for tea" in got and not book.has("telling_read2")
    again = Ask(); assert L.told(tmp_path, again)[0] == got and again.log == [], "a later job pays nothing and tells the same words"


def test_a_ready_story_takes_its_one_mend_and_no_second_hearing(tmp_path):
    from whatifs import comicwrite as CW
    ask = Ask({"stretches": L.rows(s4={"new": False})}, anew={4: L.sung("tea", 9)}); got = TL.first(dict(L.IDEA, told=L.STORY), [], CW.Purse("R", lambda ep: 0.0, 0, 1e9), ask, CW.Book("R", str(tmp_path / "R")))
    assert ask.steps() == ["telling_reader", "telling_mend"] and "sang for tea" in got and [p for p in L.parts() if p not in got] == [L.parts()[3]]


def test_the_look_beside_a_hit_ships_off_and_is_no_law_in_name_only(setting):
    assert core.DEFAULTS["BESIDE_HIT_ON"][0] == "FALSE"; e = next(x for x in D.load() if x.get("id") == "BESIDE_HIT_ON"); snap = {"settings": [], "films": [], "by_id": {}, "trace": [], "rows": {}, "errors": set()}
    assert D._answer_switch(e, snap) == (D.NOT_THERE, {"off": True}) and not any(D._answer_switch(x, snap)[1].get("accidental") for x in [e]); setting("BESIDE_HIT_ON", "FALSE"); assert not BH.on() and BH.still_inr({"id": "x"}) == 0.0


def test_the_price_list_counts_one_hearing():
    import inspect; src = inspect.getsource(CG); assert '("telling_reader", 1, 1)' in src and '("telling_mend", 1, 2)' in src
