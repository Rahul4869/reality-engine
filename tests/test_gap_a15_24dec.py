"""GAP A, row 15 (24 Dec 2026): a film has one length wherever the writer reads of it: the one our own waiting stories have, never under 45 seconds. Fake mode, no keys."""
import re
import pytest
from whatifs import storyshort as ST
from whatifs.storyshort import first_list as SHIPPED
from tests.test_story_write import raw

LENGTH = re.compile(r"\b(\d\d(?:\.\d)?)(?: to (\d\d(?:\.\d)?))? seconds")

def test_the_book_and_the_form_name_one_length():
    lo, hi = ST.AIM_S; want = f"{lo} to {hi} seconds"; assert (lo, hi) == (45, 48)
    assert f'You write "What if" Shorts of {want}' in ST.book() and f"{want} in all" in " ".join(ST.form().split())
    said = {(a, b) for a, b in LENGTH.findall(ST._file("STORY_BRAIN.md") + ST.form()) if float(b or a) >= 40}; assert said == {(str(lo), str(hi)), ("45", "")}, said      # ("45", ""): what we counted, "45 seconds and more did better than short ones"
    assert "59" not in ST._file("STORY_BRAIN.md") + ST.form()

def test_it_is_the_length_of_our_own_sixteen():
    secs = [ST.seconds(st) for st in SHIPPED()]; assert len(secs) == 16 and max(secs) <= ST.AIM_S[1] and sum(ST.AIM_S[0] <= round(s) for s in secs) >= 12 and ST.AIM_S[0] >= 45

def test_a_story_of_a_wrong_length_is_told_the_same_one(monkeypatch):
    st = ST.read(raw()); monkeypatch.setattr(ST, "seconds", lambda st: 39.0); assert any("it must run 45 to 48" in say for say in ST.broken(ST.faults(st)))

def test_the_words_and_the_pace_the_form_asks_for_fit_that_length():
    a, b = re.search(r"([\d.]+) to ([\d.]+) words a second over the whole film", " ".join(ST.form().split())).groups(); lo, hi = ST.AIM_S
    assert float(a) == round(ST.WORDS_S[0] / hi, 1) and float(b) == round(ST.WORDS_S[1] / lo, 1)      # 100 words in 48 seconds, 110 in 45
