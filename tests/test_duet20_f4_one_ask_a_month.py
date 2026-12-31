"""DUET 20 finding 4: a held repair's card goes ONCE a month. After he answers it ("Wait for the 1st"), or it lapses, the same repair asked again by
the next failed run sends nothing new: builds.wait sends no card when a row with its key (build_wait|<build>|<month>) already exists this month, in
any state. A new month's card still goes (the second month's own card). Fake mode."""
import datetime as dt, json
import pytest
from whatifs import core, builds as BLD

REPAIR = {"spec": "REPAIR. a traceback", "kind": "repair"}


def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "build_wait"]


@pytest.fixture(autouse=True)
def holds(monkeypatch): monkeypatch.setattr(BLD, "holds_at", lambda est, room, repair=False: 6200)


@pytest.mark.parametrize("state", ["ANSWERED", "DEFAULTED", "EXPIRED", "OPEN"])
def test_the_same_repair_asked_again_sends_no_second_card_this_month(state):
    BLD.wait(REPAIR, 300.0, room=0.0); c, = _cards()
    core.store().update("Owner_Actions", "id", c["id"], {"status": state, "answer": "Wait for the 1st" if state == "ANSWERED" else ""})
    BLD.wait(REPAIR, 300.0, room=0.0); BLD.wait(REPAIR, 300.0, room=0.0)
    assert len(_cards()) == 1, [(r["status"], r["dedupe_key"]) for r in _cards()]
    assert [x["key"] for x in BLD.waiting()] == [BLD._key(REPAIR)]                    # it still waits for the 1st, once


def test_his_drop_of_this_month_stands_when_it_is_asked_again():
    from whatifs import notify as NT
    BLD.wait(REPAIR, 300.0, room=0.0); c, = _cards(); k = BLD._key(REPAIR)
    NT.answer(c["id"], f"DROP {k}"); assert BLD.waiting() == []
    BLD.wait(REPAIR, 300.0, room=0.0)
    assert len(_cards()) == 1 and BLD.waiting() == []                                  # no second card, and it is not quietly queued for the 1st


def test_a_new_month_still_gets_its_card():
    now = core.now_utc(); k = BLD._key(REPAIR); pm = (now.replace(day=1) - dt.timedelta(days=1))
    BLD.wait(REPAIR, 300.0, now=pm, room=0.0); c, = _cards()
    core.store().update("Owner_Actions", "id", c["id"], {"status": "DEFAULTED"})
    BLD.wait(REPAIR, 300.0, now=now, room=0.0)
    keys = sorted(r["dedupe_key"] for r in _cards())
    assert keys == sorted([f"build_wait|{k}|{pm:%Y-%m}", f"build_wait|{k}|{now:%Y-%m}"]), keys
    assert "could not be built on the 1st either" in next(r for r in _cards() if r["dedupe_key"].endswith(f"{now:%Y-%m}"))["text"]


def test_another_repair_gets_its_own_card():
    BLD.wait(REPAIR, 300.0, room=0.0)
    BLD.wait({"spec": "REVERT. another fault", "kind": "repair"}, 300.0, room=0.0)
    assert len(_cards()) == 2 and len({json.dumps(r["dedupe_key"]) for r in _cards()}) == 2
