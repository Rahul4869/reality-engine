"""The open rows, row 19 (23 Dec 2026): two lives in which he is away - he taps nothing after his Resume, and he taps nothing from day 10 - and the table names every place that still waits for him. Offline."""
import datetime as dt, json

import pytest

from tools import livesim as L, livesim_checks as C
from whatifs import core, notify as NT

SENT = dt.datetime(2026, 12, 28, tzinfo=dt.timezone.utc)


class Life:
    days, seq = 70, 0
    def __init__(self, name): self.special = dict(L.LIVES[name]); self.put_ = []; self.world = type("W", (), {"rows": lambda s, tab: self.tabs.get(tab, [])})(); self.tabs = {}; self.end = L.START + 70 * 86400


def test_the_two_lives_are_there_and_say_what_he_does():
    assert L.LIVES["e"]["taps"] == 0 and L.LIVES["e"]["money"] == "before" and L.LIVES["f"]["taps"] == 10 and "nothing" in L.LIVES["e"]["said"] and "day 10" in L.LIVES["f"]["said"]
    assert not [k for k in "abcds" if "taps" in L.LIVES[k]]      # the older lives are as they were


def test_he_answers_once_a_day_up_to_his_last_day_and_never_after_it():
    for name, n in (("e", 0), ("f", 10), ("a", 0)):
        got = []; L.his_days(Life(name), lambda t, *a: got.append(t)); assert len(got) == n and all(t < L.START + 10 * 86400 for t in got)


def test_his_answer_is_the_first_button_of_every_card_that_waits(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); seen = []; monkeypatch.setattr(NT, "answer", lambda i, c, who="": seen.append((c, who)) or "done"); core.store().replace("Owner_Actions", [])
    NT.send("fact_wrong", "A?", [("Take it down", "A YES"), ("Leave it", "A NO")], tier="week", default="no", expires_h=72, dedupe_key="fact_wrong|a"); NT.send("fact_wrong", "B?", [("Open", "https://example.com/x"), ("Leave it", "B KEEP")], tier="week", default="no", expires_h=72, dedupe_key="fact_wrong|b")
    NT.send("occasion", "C?", [("Yes", "C YES")], tier="week", default="no", expires_h=72, dedupe_key="occasion|c")      # one the pipeline decides itself: he never sees it
    L.tap_all(); assert sorted(seen) == [("A YES", "dash"), ("B KEEP", "dash")]


def test_the_table_names_what_waits_for_him_for_ever(monkeypatch):
    f = Life("e"); row = lambda kind, day, exp, st="OPEN": {"kind": kind, "created": day, "expires_at": exp, "status": st}
    f.tabs = {"Owner_Actions": [row("hd_blocked", "2027-01-02T00:00:00Z", ""), row("hd_blocked", "2027-02-02T00:00:00Z", ""), row("advisor", "2027-03-04T00:00:00Z", "2027-03-10T00:00:00Z"), row("split", "2027-01-02T00:00:00Z", "", "ANSWERED"), row("strategy", "2027-01-02T00:00:00Z", "")],
              "Specials": [{"kind": "short", "status": "POSTED", "ts": "2027-01-02T00:00:00Z"}, {"kind": "short", "status": "AWAITING_APPROVAL", "ts": "2027-01-02T00:00:00Z"}, {"kind": "short", "status": "AWAITING_APPROVAL", "ts": "2027-03-05T00:00:00Z"}]}
    w = C.waits(f); assert w == ["hd_blocked: 2 cards without an end, the oldest from 2027-01-02", "Shorts 'AWAITING_APPROVAL': 1 for more than 15 days"]
