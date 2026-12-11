"""REVIEW1 LIST S (the Fable desk, 11 Dec 2026; NOTES/LIVE_AUDIT/REVIEW1_MEND_BRIEF.md): the faults the code review found in how a Short is made.
Each test fails on ec6203f for its case and passes after the mend."""
import datetime as dt
import json
from whatifs import core


def _sp(now, *spec):
    """Specials rows: (id, hours ago, status, made?, premise)."""
    core.store().append("Specials", [{"ts": (now - dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ"), "id": sid, "kind": "short", "status": status,
                                      "made": core.iso(now - dt.timedelta(hours=h)) if made else "", "premise": prem, "file": f"drive:f{sid[-3:]}"}
                                     for sid, h, status, made, prem in spec])


# ------------------------------------------------------------------ S1: a kept follow-up is never paid again and again
def test_s1_a_follow_up_made_and_kept_is_tried_once_more_then_never_paid_again(monkeypatch, setting):
    """Review 1 area 1 no. 1: a follow-up Short made and KEPT left its order open; order_due handed it out again after ORDER_WAIT_H (6 h) until the order
    lapsed (about 16 whole Shorts paid). The 'nothing is paid a third time' guard counted only Shorts held BEFORE they were made. MENDED: a kept try
    counts as a held one - after SHORT_HOLD_RETRIES more tries (1 as shipped) the order is no longer handed out."""
    from whatifs import shorts2 as SH, ladder as LAD
    now = core.now_utc(); setting("SHORT_HOLD_RETRIES", "1")
    q = {"video_key": "SHWIN1", "status": "ORDERED", "plan": f"1 follow-up Short; last try {core.iso(now - dt.timedelta(hours=7))}: made and kept"}
    monkeypatch.setattr(LAD, "open_orders", lambda: [q]); monkeypatch.setattr(SH, "_order_premise", lambda o: "The Moon Stops")
    assert SH.order_due(now) == q                                                                                  # no try yet
    _sp(now, ("BRK209912110001", 20, "HELD (short_stranger)", True, "the moon stops"))
    assert SH.order_due(now) == q                                                                                  # one kept try: tried once more (as a held one is)
    _sp(now, ("BRK209912110002", 8, "FILE_HELD (short_moving)", True, "the moon stops"))
    assert SH.order_due(now) is None                                                                               # two kept tries: nothing is paid a third time
    assert SH.order_due(now + dt.timedelta(hours=30)) is None                                                      # ... ever, not after the next 6 hours either


def test_s1_one_held_and_one_kept_try_also_end_the_order_and_a_posted_one_or_a_crash_does_not_count(monkeypatch, setting):
    from whatifs import shorts2 as SH, ladder as LAD
    now = core.now_utc(); setting("SHORT_HOLD_RETRIES", "1")
    q = {"video_key": "SHWIN2", "status": "ORDERED", "plan": ""}
    monkeypatch.setattr(LAD, "open_orders", lambda: [q]); monkeypatch.setattr(SH, "_order_premise", lambda o: "a sky of glass")
    _sp(now, ("BRK209912110011", 30, "FAILED (boom)", False, "a sky of glass"), ("SH209912110012", 30, "POSTED", True, "another topic"))
    assert SH.order_due(now) == q                                                                                  # a crash says nothing about the topic; another topic's Short is not this order's
    _sp(now, ("BRK209912110013", 20, "HELD (short_open)", False, "a sky of glass"))
    assert SH.order_due(now) == q
    _sp(now, ("BRK209912110014", 10, "HELD (short_look)", True, "a sky of glass"))
    assert SH.order_due(now) is None                                                                               # held once + kept once = two paid tries
    setting("SHORT_HOLD_RETRIES", "2"); assert SH.order_due(now) == q                                              # the cell still decides how many
