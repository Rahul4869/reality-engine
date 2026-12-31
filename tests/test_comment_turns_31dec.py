"""31 Dec 2026: a long film's first comment asks by turns for an answer to its dare, for its hidden thing, or for the viewer's own what-if. Offline, made-up stories only."""
import datetime as dt, json
import pytest
from whatifs import core, comicidea as CI, ladder as LAD, names as NM, publish as PUB, setplan as SPL

NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc)
DARE = {"claim": "Nobody can whistle at this kettle", "ask": "Who would you send to try?"}


def long(fid, ago=10, hidden="Did you spot the spoon?", dare=DARE):
    at = core.iso(NOW - dt.timedelta(hours=ago))
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "status": "POSTED", "yt_id": "yt" + fid, "title": "What if " + fid, "ts": at, "posted": at}])
    SPL._row(CI.REC, fid, NOW - dt.timedelta(hours=ago), title=fid, json=json.dumps({"id": fid, **({"dare": dare} if dare else {}), **({"hidden": hidden} if hidden else {})}))


@pytest.fixture
def said(monkeypatch, setting):
    got = []; monkeypatch.setattr(PUB, "yt_comment", lambda v, t: got.append((v, t)) or f"c{len(got)}")
    setting("PAUSED", "FALSE"); setting("SHORT_OWN_COMMENT_ON", "TRUE"); return got


def kind(text): return "wish" if LAD.WISH_ASK in text else "dare" if DARE["ask"] in text else "hidden" if "spoon" in text else "other"


def test_three_films_get_three_different_asks_and_never_two_in_a_row_the_same(said):
    for i, ago in enumerate((30, 20, 10, 5)):
        long(f"F{i}", ago); assert LAD.own_comment(NOW) == 1
    got = [kind(t) for _v, t in said]
    assert got == ["dare", "hidden", "wish", "dare"], got
    assert "spoon" not in said[0][1] and DARE["ask"] not in said[1][1] and len(said[2][1].split()) <= 30


def test_a_missing_part_is_passed_over_without_repeating(said):
    long("F0", 30, hidden=""); long("F1", 20, hidden=""); long("F2", 10, hidden=""); long("F3", 5, hidden="", dare=None)
    got = []
    for _ in range(4): LAD.own_comment(NOW)
    got = [kind(t) for _v, t in said]
    assert len(got) == 4 and all(a != b for a, b in zip(got, got[1:])), got


def test_the_wish_ask_leads_to_a_wish_that_is_read(setting):
    assert CI.wish_from_comment("What if my cat could vote for one day?") and '"What if' in LAD.WISH_ASK
    setting("NAMES_IN_FILM_ON", "FALSE"); long("F9", 30)
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"ytF9": [{"id": "1", "author": "Ana", "text": "What if my cat could vote for one day?", "published": core.iso(NOW)}]}}
    NM.tick(NOW)
    assert [w["wish"] for w in CI.waiting_comment_wishes()] == ["What if my cat could vote for one day?"]
    PUB.FAKE_FAULTS.clear()


def test_off_keeps_the_old_comment_and_reads_no_wishes(said, setting):
    setting("COMMENT_TURNS_ON", "FALSE"); setting("NAMES_IN_FILM_ON", "FALSE"); long("F0")
    assert LAD.next_turn() is None and NM.tick(NOW) == 0 and LAD.own_comment(NOW) == 1
    assert DARE["ask"] in said[0][1] and "spoon" in said[0][1]
