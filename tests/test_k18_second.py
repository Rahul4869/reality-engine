"""STORY (job K18, second pass): the five things the first pass missed or left half done. Offline: fake asks, made-up stories only."""
import json
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, direction as DIR, longlearn, lessons as LS, marketeye as ME, telling as TL, tellkind as TK
from tests.test_comicfilm import NOW, road                                              # noqa: F401  (fixture)
from tests.test_telling_29dec import IDEA, SPINE
from tests.test_k18_story import _book, _film, _first


@pytest.fixture(autouse=True)
def _on(monkeypatch, setting):
    for k in ("TELLING_ON", "TELL_KINDS_ON", "PAINTED_ON"): setting(k, "TRUE")
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)


# 1 -------------------------------------------------------------- a lesson this film is judged on reaches its writer
def test_a_full_lesson_book_never_drops_a_lesson_this_film_is_trying(monkeypatch):
    holds = [f"LESSON (holds, in 4 of 5 of our films): hold {n}" for n in range(8)]
    trials = ["LESSON (trying, in 0 of 0 of our films): T1", "LESSON (trying, in 1 of 1 of our films): T2", "MARKET LOOK (trying, on this film): T3"]
    monkeypatch.setattr(LS, "writer_lines", lambda **kw: holds + trials[:2]); monkeypatch.setattr(ME, "writer_lines", lambda ids=None: trials[2:])
    monkeypatch.setattr(longlearn, "lines", lambda n=8: [f"our viewers left {k}" for k in range(8)])
    got = CW.learned(["a", "b", "m"]).splitlines()[1:]
    assert len(got) <= 12 and set(trials) <= set(got) and sum(x.startswith("our viewers") for x in got) >= 4 and holds[0] in got


# 2 -------------------------------------------------------------- the guides do not pull against the kind, and say a thing once
def test_the_order_for_a_love_story_holds_no_thriller_and_says_each_thing_once(tmp_path):
    system = _first(tmp_path, "G1")[1].log[0]["system"]; low = system.lower()
    for word in ("mightier foe", "strong and clever", "before more eyes", "another place", "sure of every word", "its one exception", "nothing is counted", "short lines", "a child understands"):
        assert word not in low, word
    assert "SOUND:" not in system and "SOUND:" in TK.note({"tell_kind": "LOVE"})
    assert low.count("sends to a friend") == 1 and system.count("THE WAY OUT") == 1 and low.count("day before") + low.count("earlier day") == 1


# 3 -------------------------------------------------------------- stories in stock are unlike each other
def test_a_story_written_ahead_is_remembered_by_the_next_one(tmp_path):
    CF._keep({"id": "SC-W1", "title": "What If The Stored Story", "step": "ready", "opened": "The bridge sang my name."})
    CF._keep({"id": "SC-X1", "title": "What If The Refused One", "step": "script", "opened": "Never filmed."}); CF._close({"id": "SC-X1", "title": "What If The Refused One"}, "refused: no")
    prompt = _first(tmp_path, "W1")[1].log[0]["prompt"]
    assert "The Stored Story, which began: The bridge sang my name." in prompt and "Refused One" not in prompt


def test_a_story_told_after_its_plot_is_not_asked_for_another_place_than_its_deeds(tmp_path):
    _film("SC01", "2026-11-01T00:00:00Z", "What If Film One")
    from tests.test_telling_29dec import Ask, purse
    ask = Ask(); TL.tell(IDEA, dict(SPINE, scenes=[{"what": "He walks into the river."}]), purse(), ask, _book(tmp_path, "W2"))
    assert "He walks into the river." in ask.log[0]["prompt"] and "OUR LAST" not in ask.log[0]["prompt"]


def test_the_road_keeps_the_first_sentence_on_the_paper(road, setting):
    setting("PAINTED_ON", "FALSE"); setting("COMIC_DRAWER", "cutout"); CF.run(NOW)
    from whatifs import storyshort as ST
    got = [json.loads(r["json"]) for r in ST.rows("comicfilm")]
    assert got and got[0]["opened"].startswith("the man puts the kettle down")


# 4 -------------------------------------------------------------- what was chosen to make this film unlike the last is said to its teller
def test_the_teller_hears_how_this_film_opens_what_drives_it_and_how_it_ends(tmp_path):
    prompt = _first(tmp_path, "V1", dict(IDEA, opening="chase", engine="visitor", ending="riddle"))[1].log[0]["prompt"]
    assert "open on a chase" in prompt and "a visitor" in prompt and "end on a riddle" in prompt
    assert "open on" not in _first(tmp_path, "V2")[1].log[0]["prompt"]


# 5 -------------------------------------------------------------- what the viewer of a finished film missed reaches the next teller
def test_nothing_quoted_to_the_teller_ends_in_half_a_word(tmp_path):
    DIR.note_next("SC01", "nothing is felt " * 12)
    said = next(p for p in _first(tmp_path, "H0")[1].log[0]["prompt"].split("\n\n") if p.startswith("A VIEWER"))
    assert said.split(": ", 1)[1].split()[-1] in ("nothing", "is", "felt") and len(said.split(": ", 1)[1]) <= 150


def test_the_viewers_one_thing_reaches_the_next_teller_and_grows_stale(tmp_path):
    DIR.note_next("SC01", "her face is never seen"); DIR.note_next("SH9", "a Short's matter")
    prompt = _first(tmp_path, "N1")[1].log[0]["prompt"]
    assert "her face is never seen" in prompt and "a Short's matter" not in prompt and "viral" not in prompt
    _film("SC01", "2099-01-01T00:00:00Z", "What If The Judged One"); _film("SC10", "2099-01-02T00:00:00Z", "What If Later 0"); _film("SC11", "2099-01-03T00:00:00Z", "What If Later 1")
    assert "her face is never seen" in _first(tmp_path, "N3")[1].log[0]["prompt"]      # the judged film's own record does not count
    _film("SC12", "2099-01-04T00:00:00Z", "What If Later 2")
    assert "her face is never seen" not in _first(tmp_path, "N2")[1].log[0]["prompt"]
