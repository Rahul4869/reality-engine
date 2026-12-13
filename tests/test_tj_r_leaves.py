"""TOOLS JOIN PART B, list R (the rework of Duet's 847c53e and 2f2e430; his item 638: a matter settled leaves WhatsApp and the dashboard by
itself): the "Recharge fal" card leaves once fal answers again (the next fal call that works), and the same for Claude and Google (the next
text call that works); the "Your dashboard is not updating" note leaves once the dashboard's store takes an update again. Before this, the card
stayed up to its 72 hours and the note up to INFORM_KEEP_H after the matter was settled. Fake mode; nothing outside is called."""
import json, pytest
from whatifs import core, notify as NT, steward as ST, dash as DS, models as M
from tests import duet_outage_kit as K
from tests.test_duet_outage_text import live, OK_CLAUDE, NO_CREDIT, ANTH, GEM          # noqa: F401 (live is a fixture)

STILL = "fal-ai/flux/schnell"
BROKE = "fal submit 403: {\"detail\": \"User is locked. Reason: Exhausted balance. Top up your balance at fal.ai/dashboard/billing.\"}"


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    getattr(ST, "_ANSWERED", set()).clear()                     # one look a process: each case starts fresh


def _cards(kind, key=None):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind and (key is None or r.get("dedupe_key") == key)]


def test_the_recharge_card_leaves_when_fal_answers_again(setting):
    setting("MODEL_STEWARD_ON", "TRUE")
    ST.report_success(STILL)                                         # an earlier fal call of this job worked
    assert ST.tell_account("fal", RuntimeError(BROKE))
    (c,) = _cards("recharge"); assert c["status"] == "OPEN"
    ST.report_success(STILL)                                         # he recharged; the next fal call works
    (c,) = _cards("recharge"); assert c["status"] == "ANSWERED" and c["answer"] == "done: fal answers again", c
    assert NT.answer(c["id"], "SEEN").startswith(NT.SETTLED)          # a late tap on it changes nothing


def test_the_recharge_card_of_claude_leaves_when_claude_answers_again(live, monkeypatch):
    core.set_setting("REFUSAL_HOLD_MIN", "0")
    state = {"broke": True}
    def answer(method, url, kw):
        if ANTH in url: return NO_CREDIT if state["broke"] else K.Resp(200, OK_CLAUDE)
        if GEM in url: return K.Resp(503, {"error": {"code": 503, "message": "overloaded", "status": "UNAVAILABLE"}})
        raise AssertionError(url)
    K.install(monkeypatch, answer); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): M.ask("bench", "You are a test.", "Say ok.", want_json=True, max_tokens=200)
    (c,) = _cards("recharge", "recharge|claude"); assert c["status"] == "OPEN"
    state["broke"] = False
    assert M.ask("bench", "You are a test.", "Say ok.", want_json=True, max_tokens=200) == {"ok": 1}
    (c,) = _cards("recharge", "recharge|claude"); assert c["status"] == "ANSWERED" and c["answer"] == "done: Claude answers again", c


def test_the_dashboard_note_leaves_when_its_store_takes_updates_again(setting):
    setting("DASH_DOWN_TELL_AFTER", "3")
    for _ in range(3): DS._down(False)
    (c,) = _cards("dash_down"); assert c["status"] == "OPEN"
    DS._down(True)
    (c,) = _cards("dash_down"); assert c["status"] == "ANSWERED" and c["answer"] == "done: the dashboard updates again", c
    for _ in range(3): DS._down(False)                               # a later outage is told again, once
    assert [r["status"] for r in _cards("dash_down")] == ["ANSWERED", "OPEN"]
