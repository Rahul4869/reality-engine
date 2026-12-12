"""TOOLS JOIN PART B, list R (job 16 T4, the part of Duet's 4bb2f7a that REVIEW1 A11 left): a row of an old "Needs you" list (payload CARD|<id>) on a
card that is already settled never asks its question again with "(answered)" after it - he reads what happened to it, in the words a late tap
gets (notify.settled: "That was already settled: ..."), with no id. A card still open, and a note with no buttons, are sent as before. Fake mode."""
from whatifs import core, notify as NT, wa as WA


def _said(monkeypatch):
    said = []
    monkeypatch.setattr(WA, "send_text", lambda t, kind=None, now=None: said.append(("text", t)) or "wamid.T")
    monkeypatch.setattr(WA, "send_buttons", lambda t, b, kind=None, now=None: said.append(("buttons", t)) or "wamid.T")
    monkeypatch.setattr(WA, "send_list", lambda t, b, rows, header="", kind=None, now=None: said.append(("list", t)) or "wamid.T")
    return said


def _row(aid):
    return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)


def test_an_old_list_row_of_a_settled_card_says_what_happened_and_never_asks_again(monkeypatch):
    aid = NT.send("model_dead", "The still model stopped working. Pick what to do.", [("Discuss", "DISCUSS model still"), ("Leave it", "LEAVE")],
                  tier="now", default="videos continue with what still works", expires_h=72, dedupe_key="tj-r|t4")
    NT.answer(aid, "LEAVE", who="wa"); assert _row(aid)["status"] == "ANSWERED"
    said = _said(monkeypatch); WA.send_card(aid)
    assert len(said) == 1 and said[0][0] == "text", said
    t = said[0][1]
    assert t == NT.settled(_row(aid)) and t.startswith(NT.SETTLED), t
    assert "Pick what to do" not in t and "(answered)" not in t and aid not in t, t


def test_an_open_card_is_still_asked_with_its_buttons(monkeypatch):
    aid = NT.send("model_dead", "The still model stopped working. Pick what to do.", [("Discuss", "DISCUSS model still"), ("Leave it", "LEAVE")],
                  tier="now", default="videos continue with what still works", expires_h=72, dedupe_key="tj-r|t4o")
    said = _said(monkeypatch); WA.send_card(aid)
    assert len(said) == 1 and said[0][0] == "buttons" and "Pick what to do" in said[0][1], said
