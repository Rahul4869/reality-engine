"""DUET 20 finding 14 (words only): his "Set Rs X" tap writes the cap cells (eleven._budget_answer: BUDGET_FLOOR_INR and BUDGET_CEILING_INR), so it
is his budget for this month AND every month after until he changes it - both cards that offer it say so: the month's "budget reached" alarm
(governor.cap_reached_tell) and a held build's card (builds.wait: a repair's, and the second month's). Inside the limits their senders keep: the
WhatsApp body (1024 characters), the card row (1500), a button's title (20). Fake mode."""
import datetime as dt, json
from whatifs import core, governor as G, builds as BLD

SAYS = "your budget for this month and every month after, until you change it"


def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


def _fits(row):
    assert len(row["text"]) <= 1024 and all(len(b[0]) <= 20 for b in json.loads(row["buttons"])), row


def test_the_budget_reached_alarm_says_the_tap_holds_for_every_later_month(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("BUDGET_FLOOR_INR", "5800"); setting("BUDGET_CEILING_INR", "5800")
    G.cap_reached_tell("test"); c, = _cards("money_stop")
    assert SAYS in c["text"] and f"Tap Set Rs {G.cells_most_inr():,}" in c["text"], c["text"]
    _fits(c)
    from whatifs import eleven as EL, notify as NT
    assert any(SAYS in x for x in NT.phone_lines(c["text"], buttons=NT.labels(c))[0])      # his phone keeps the sentence of the tap, whole
    EL._budget_answer(c, f"BUDGETSET {G.cells_most_inr()}")
    assert core.S("BUDGET_FLOOR_INR") == core.S("BUDGET_CEILING_INR") == str(G.cells_most_inr())      # what the words say: the cap cells, not this month's alone


def test_a_held_repairs_card_says_it(setting, monkeypatch):
    monkeypatch.setattr(BLD, "holds_at", lambda est, room, repair=False: 6200)
    BLD.wait({"spec": "REPAIR. a traceback", "kind": "repair"}, 300.0, room=0.0); c, = _cards("build_wait")
    assert SAYS in c["text"] and "Rs 6,200" in c["text"] and "starts at once" in c["text"], c["text"]
    _fits(c)


def test_the_second_months_card_says_it(setting, monkeypatch):
    monkeypatch.setattr(BLD, "holds_at", lambda est, room, repair=False: 6200)
    now = core.now_utc(); pm = (now.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    k = BLD._key({"spec": "a new title card", "kind": "tweak"})
    core.set_setting("BUILD_WAITING", json.dumps([{"key": k, "month": pm, "inputs": {"spec": "a new title card", "kind": "tweak"}}]))
    BLD.wait({"spec": "a new title card", "kind": "tweak"}, 300.0, now=now, room=0.0); c, = _cards("build_wait")
    assert "could not be built on the 1st either" in c["text"] and SAYS in c["text"] and "Rs 6,200" in c["text"], c["text"]
    _fits(c)
