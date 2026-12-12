"""THIRD PR T14 (the desk, 12 Dec 2026): the push's Start card as he reads it. WhatsApp cuts a reply button at 20 characters (wa.send_buttons), so
every button of the card is whole there; after his tap, WhatsApp and the dashboard say "Done: " and a plain sentence (dash.route, the one road of
both), never "Done: True"."""
import datetime as dt
import json

import pytest

from whatifs import core
from whatifs import dash as DS
from whatifs import governor as G
from whatifs import push as PU
from whatifs import wa as WA

NOW = dt.datetime(2026, 12, 12, 6, 0, tzinfo=dt.UTC)

@pytest.fixture
def at_now(monkeypatch):
    for mod in (G, PU): monkeypatch.setattr(mod, "now_utc", lambda: NOW)
    for k, v in (("PUSH_OFFERED", ""), ("MONTH_CAP_OVERRIDES", "2026-11=5226")): core.set_setting(k, v)

def _rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]

def test_every_button_of_the_push_card_is_whole_on_whatsapp(at_now, monkeypatch):
    PU.daily(NOW); b = json.loads(_rows("push")[0]["buttons"])
    assert b == [["Start", "PUSH START"], ["Keep present plan", "PUSH KEEP"]] and all(len(t) <= 20 for t, _ in b), b
    sent = []; monkeypatch.setattr(WA, "_go", lambda body, kind=None, now=None: sent.append(body) or "wamid")
    WA.send_buttons("The push", [tuple(x) for x in b])
    assert [x["reply"]["title"] for x in sent[0]["interactive"]["action"]["buttons"]] == ["Start", "Keep present plan"], sent

def test_his_start_and_his_stop_are_answered_in_a_sentence_on_both_channels(at_now):
    aid = PU.daily(NOW)
    assert DS.route(f"ACT|{aid}|0") == (True, "the push is on until 31 Jan.") and core.S("PUSH_ON", bool)        # WhatsApp: "Done: the push is on until 31 Jan."
    line = _rows("push_on")[0]
    assert DS.route(f"ACT|{line['id']}|0") == (True, "the push is stopped; the month limits are back as they were.") and not core.S("PUSH_ON", bool)

def test_his_keep_is_answered_in_a_sentence_and_nothing_turns_on(at_now):
    aid = PU.daily(NOW)
    assert DS.route(f"ACT|{aid}|1") == (True, "the present plan stays.") and not core.S("PUSH_ON", bool)
