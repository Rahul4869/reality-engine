"""DASH1 C (his word of 13 Dec 2026: "Stale budget and plan data"): the plan's figures are readings of their cells, never typed words - the
Shorts a week in the plan line (the push's rate while his push runs) and the long videos each spending mode makes; each mode's words say what
its tap changes and what no tap means. Fake mode."""
import time_machine
from whatifs import dash as DS, owner_view as OV

def _slot(monkeypatch):
    monkeypatch.setattr(OV, "today", lambda now=None: {"next_slot": {"ist": "Sat 19 Dec, 7:05 pm"}})

def _line(): return next(l for l in OV.strategy()["plan"] if l.startswith("Next slot"))

def test_the_plan_line_reads_the_cadence_in_force(setting, monkeypatch):
    _slot(monkeypatch)
    setting("SHORTS_PER_WEEK", "4")
    assert "(four Shorts a week, each a topic of its own)" in _line()
    setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "2099-01-31"); setting("PUSH_SHORTS_PER_WEEK", "5")
    setting("PUSH_WEEK_SHORTS", "{}")                                                 # 5 is the shipped value: in a month with its own entry (January 2027: 6) the entry stands (push.week_rate)
    with time_machine.travel("2026-12-31T12:00:00Z", tick=True): assert "(five Shorts a week, each a topic of its own)" in _line()      # his push: its own rate, up to its last month
    with time_machine.travel("2027-01-01T12:00:00Z", tick=True): assert "(four Shorts a week, each a topic of its own)" in _line()      # ruling 28 (push.LAST_MONTH): from January the push has no counts of its own

def test_the_modes_read_their_cells_and_say_what_a_tap_does(setting):
    setting("RUNWAY_MAX_LONG_PER_MONTH", "4"); setting("STANDARD_MAX_LONG_PER_MONTH", "4"); setting("SHORTS_PER_MONTH", "12")
    m = {x["id"]: x["text"] for x in DS._money()["modes"]}
    assert m["lean"].startswith("At most 4 long films and 12 Shorts a month") and m["standard"].startswith("At most 4 long films and 12 Shorts a month")      # K56: "long films", his word
    assert all("with no tap the mode you are in stays" in m[k] for k in ("lean", "standard")) and "A tap here lets it switch by itself again" in m["growth"]      # REST W2 (a pin moved by design)
    assert not any("a week (Saturdays)" in t or "(Tue + Sat)" in t for t in m.values())       # the old typed cadence never shows

def test_the_cell_off_keeps_the_words_as_before(setting, monkeypatch):
    _slot(monkeypatch); setting("DASH_TIDY_ON", "FALSE"); setting("SHORTS_PER_WEEK", "4")
    assert "(three Shorts a week" in _line()
    assert DS._money()["modes"][0]["text"].startswith("One long film a week (Saturdays)")
