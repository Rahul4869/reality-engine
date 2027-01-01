"""THIRD PR (the desk, 12 Dec 2026; Duet's review of 7a5a1fa, finding 10): his WhatsApp list of the decisions that wait shows each card's default
"at <his time>" (wa._decision); a list row's description is cut at 72 characters (wa.send_list), so a long default lost the time - "... message at
Sat 12 Dec, 9:" for the cards' own fallback default. The time is always whole: a long default is shortened at a word, with "...", never the time."""
import datetime as dt
import pytest
from whatifs import notify as NT
from whatifs import wa as WA

AT = "2026-12-12T04:28:00Z"        # 9:58 am in India
LONG = "nothing changes; it is reported in the morning message"      # the fallback default of 12 Dec 2026, too long for the row; since 1 Jan 2027 (few messages, no morning one) it is shorter and fits whole


@pytest.fixture(autouse=True)
def _clock_before_at(monkeypatch):
    """21E (Duet E1-6): the row's time is still ahead (the tests were written on 12 Dec; past AT, DASH1 L shows "Its time ended")."""
    monkeypatch.setattr(NT, "now_utc", lambda: dt.datetime(2026, 12, 12, 3, 0, tzinfo=dt.timezone.utc))


def _row(default): return {"id": "A-F10", "kind": "push", "default_action": default, "expires_at": AT}


def test_f10_the_time_of_a_long_default_is_whole_in_his_list():
    at = WA._hhmm(AT); assert at == "Sat 12 Dec, 9:58 am", at
    for d in (NT.CARD_FALLBACK, LONG, "x" * 70, "the present plan stays and nothing is bought for the push in this month or the next one"):
        desc = WA._decision(_row(d))[2]
        assert desc.endswith(" at " + at) and len(desc) <= WA.LIST_DESC, (d, desc)
    assert WA._decision(_row(NT.CARD_FALLBACK))[2] == NT.CARD_FALLBACK + " at " + at      # today's fallback default: whole
    assert WA._decision(_row(LONG))[2] == "nothing changes; it is reported in the morning... at Sat 12 Dec, 9:58 am"      # shortened at a word
    assert WA._decision(_row("posts go on"))[2] == "posts go on at Sat 12 Dec, 9:58 am"                                              # a short one: as before
    assert WA._decision({"id": "A-F10", "kind": "push", "default_action": NT.CARD_FALLBACK, "expires_at": ""})[2] == NT.CARD_FALLBACK  # no clock: as before


def test_f10_the_row_as_whatsapp_gets_it_ends_on_the_whole_time(monkeypatch):
    sent = []; monkeypatch.setattr(WA, "_go", lambda body, kind=None, now=None: sent.append(body) or "wamid")
    WA.send_list("Needs you", "Choose", [WA._decision(_row(NT.CARD_FALLBACK)), WA._decision(_row("x" * 70))])
    rows = sent[0]["interactive"]["action"]["sections"][0]["rows"]
    assert [r["description"][-23:] for r in rows] == [" at Sat 12 Dec, 9:58 am"] * 2, rows
