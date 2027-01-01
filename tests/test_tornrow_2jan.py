"""Two films whose scenes our own drawing did not make: it is the program, so no further film is painted; both are drawn again for nothing, and the first that comes whole ends it. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import pytest
from whatifs import comicfilm as CF, notify as NT, setplan as SPL, storyshort as ST
from whatifs.core import iso, store
from tests.test_after_hit_1jan import NOW, D, idea, month, paper      # noqa: F401 - the month with every other door open


def torn(fid, laid=NOW - 2 * D, open_=False):
    store().append(ST.TAB, [{"ts": iso(laid), "kind": CF.PAPER, "id": fid, "short_id": "" if open_ else "none: laid aside: still", "json": SPL._js({"id": fid, "idea": "i" + fid if open_ else "", "idea_back": "i" + fid, "title": fid, "step": "painted_up" if open_ else "voice", "begun": iso(laid), "closed": iso(laid), "own_torn": 5, "own_torn_since": iso(laid), "plan": {}})}])
    if not open_: idea("i" + fid, laid, laid=iso(laid), kept=fid)


@pytest.fixture
def cards(monkeypatch):
    got = {}; monkeypatch.setattr(NT, "send", lambda kind, text, **k: got.setdefault(k["dedupe_key"], text)); monkeypatch.setattr(NT, "close_key", lambda key, why="": got.pop(key, None)); return got


def test_one_such_film_stops_nobody(month, cards):
    torn("A", laid=NOW - D / 2); paper("N", iso(NOW)); CF._torn_told(); assert not CF._torn_row() and not cards and CF.begin(NOW)["id"] == "N"


def test_after_the_second_no_new_film_is_begun_and_the_two_are_drawn_again_once_a_day(month, cards):
    torn("A"); torn("B", laid=NOW - D / 2); paper("N", iso(NOW)); idea("fresh")
    assert CF._torn_row() and CF._film_due(NOW) == "film" and CF._again_due(NOW)[1]["kept"] == "A"      # its day is over, the other's is not; the paper that lies ready is no reason any more
    CF._torn_told(); CF._torn_told(); assert list(cards) == [CF.TORN_CARD] and "it is the program" in cards[CF.TORN_CARD]
    assert CF.begin(NOW)["id"] == "A"


def test_while_neither_has_its_day_no_job_starts_and_nothing_is_bought(month, cards):
    torn("A", laid=NOW - D / 2); torn("B", laid=NOW - D / 3); paper("N", iso(NOW)); assert CF._film_due(NOW) == "" and CF.begin(NOW) is None and CF._line_next(NOW) is None


def test_the_first_that_comes_whole_ends_it(month, cards):
    torn("A"); torn("B", open_=True); CF._torn_told(); assert CF._torn_row() and cards
    CF._torn_told(but="B"); assert not cards and not CF._torn_row(but="B")      # ownfilm._whole says so the moment its scenes move
