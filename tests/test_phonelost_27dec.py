"""THE PHONE IS GONE (27 Dec 2026): WhatsApp answers stop, and only his
dashboard tap (after its PIN, the road every dashboard tap takes) turns them
back on.

He can stop them from the dashboard's Controls tap, or from the link in the
regular mail (the digest), which is the mail road every other answer takes:
a pre-filled GitHub issue titled "ACT <card> WALOST", opened from his own
account. While stopped, WhatsApp messages are still read (kept on WA_Chat)
but never obeyed, whatever they say or tap; messages out still go, without
buttons that decide anything. The stop is confirmed by mail.
"""
import base64
import json
import os

import pytest

from whatifs import core, dash as DS, notify as NT, publish as PUB, wa as WA


@pytest.fixture(autouse=True)
def screens(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE")
    setting("CARDS_RULE_ON", "TRUE")
    setting("PAUSED", "FALSE")
    setting("CARDS_OLD_CLOSED", "2026-01-01T00:00:00Z")
    setting("WA_ANSWERS_ON", "TRUE")
    mails = []
    monkeypatch.setattr(PUB, "email", lambda subject, html, **k: mails.append((subject, html)) or True)
    key = base64.b64encode(bytes(range(32))).decode()
    monkeypatch.setenv("WA_RELAY_KEY", key)
    monkeypatch.setenv("GH_REPO", "me/reality-engine")
    return mails


def _wa_payload(mid, payload="", text=""):
    return json.dumps(DS.encrypt({"messages": [{"id": mid, "payload": payload, "text": text}], "statuses": []}))


def _dash_tap(aid, verb):
    return json.dumps(DS.encrypt({"id": aid, "verb": verb, "ts": 1, "src": "dash"}))


def test_the_dashboard_tap_stops_whatsapp_answers_and_mails_him(screens):
    assert WA.answers_on()
    ok, note = DS.route("WALOST")
    assert ok and not WA.answers_on() and core.S("WA_ANSWERS_ON", bool) is False
    assert "stopped" in note
    assert [s for s, _h in screens if "WhatsApp answers stopped" in s], screens


def test_a_whatsapp_tap_or_word_is_read_but_never_obeyed_while_stopped(monkeypatch):
    WA.stop_answers()
    calls = []
    monkeypatch.setattr(DS, "route", lambda verb: (_ for _ in ()).throw(AssertionError(f"route obeyed {verb}")))
    monkeypatch.setattr(WA, "send_buttons", lambda *a, **k: calls.append(("buttons", a)) or "wamid.x")
    monkeypatch.setattr(WA, "send_list", lambda *a, **k: calls.append(("list", a)) or "wamid.x")
    texts = []
    monkeypatch.setattr(WA, "send_text", lambda t, *a, **k: texts.append(t) or "wamid.x")
    assert WA.handle_inbound(_wa_payload("m1", payload="ACT|A20260101000000000001|0")) == 1
    assert WA.handle_inbound(_wa_payload("m2", text="pause")) == 1
    chat = core.store().rows("WA_Chat")
    assert [r["text"] for r in chat if r.get("who") == "owner"] == ["ACT|A20260101000000000001|0", "pause"]   # read and kept
    assert not calls and texts and all("stopped" in t for t in texts), (calls, texts)                      # never obeyed, no deciding buttons
    assert core.S("PAUSED", bool) is False


def test_only_the_dashboard_tap_turns_whatsapp_answers_back_on():
    WA.stop_answers()
    assert DS.route("WABACK")[0] is False                                  # the shared router never resumes
    assert DS.route("SET|wa_answers|true")[0] is False                     # neither does a switch word
    assert not WA.answers_on()
    assert WA.handle_inbound(_wa_payload("m9", payload="WABACK")) == 1     # a WhatsApp word cannot either
    assert not WA.answers_on()
    assert DS.handle_action(_dash_tap("d-back", "WABACK"))                 # his dashboard tap, after the PIN gate
    assert WA.answers_on() and core.S("WA_ANSWERS_ON", bool) is True


def test_the_mail_link_stops_whatsapp_answers(screens):
    from whatifs import preview as PV

    row = WA.phone_row()
    assert row and "WALOST" in row["buttons"]
    out = PV.decide(f"ACT {row['id']} WALOST")
    assert not WA.answers_on() and "stopped" in out
    assert [s for s, _h in screens if "WhatsApp answers stopped" in s], screens


def test_the_digest_mail_carries_the_stop_link_only_while_answers_are_on(screens):
    assert NT.digest(force=True)
    html = screens[-1][1]
    assert "My phone is lost: stop WhatsApp" in html and "WALOST" in html, html[-600:]
    WA.stop_answers()
    screens.clear()
    assert NT.digest(force=True)
    assert "WALOST" not in screens[-1][1], screens[-1][1][-600:]


def test_messages_still_go_out_without_deciding_buttons_while_stopped(monkeypatch, setting):
    WA.stop_answers()
    setting("WA_LAST_INBOUND_AT", core.iso())                            # inside the 24-hour window, a plain text may go
    bodies = []
    monkeypatch.setattr(WA, "_wire", lambda body: bodies.append(body) or "wamid.test")
    WA.send_buttons("A card", [("Approve money", "ACT|A1|0")])
    WA.send_list("A list", "Open", [("A decision", "CARD|A1", "")])
    assert bodies and all(b.get("type") == "text" for b in bodies), bodies


def test_the_snapshot_says_whether_whatsapp_answers_are_on():
    assert DS.build_snapshot()["switches"]["wa_answers"] is True
    WA.stop_answers()
    assert DS.build_snapshot()["switches"]["wa_answers"] is False


def test_the_dashboard_page_has_the_phone_lost_tap():
    page = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mission_control", "mission_control.html"), encoding="utf-8").read()
    assert "My phone is lost: stop WhatsApp" in page and "WABACK" in page and "WALOST" in page
