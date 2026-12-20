"""TOOLS JOIN PART B, LIST D (D6) - an outside review (job 8, F6): a checked Short whose hand-over failed was left "UPLOAD_WAITING (the hand-over
failed)" - nothing tried it again and nobody was told, while it counted as a Short of the month. MENDED: it keeps its pass and is handed over ONCE
more at the next tick on the same road (his eye card from the film it has in Drive - never a second upload); a retry that fails too keeps it (it
costs the month no Short) and he gets ONE plain line. T9 (18 Dec, ruling 7 of v2): a retry that fails too is tried again once a day until
CARD_OLD_DAYS from its making, then kept with ONE grouped line (tests/test_m7_dead_ends.py). No keys, no network."""
from whatifs import core, contract as CON


def test_d6_a_failed_hand_over_is_tried_once_more_at_the_next_tick_and_then_he_is_told_once(monkeypatch, setting):
    from tests.test_v12_owner import _short8, _sp_row, _cards8, _SC8, _GATES8
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121001")      # the shipped cell (tests/conftest.py runs older tests with his eye off)
    core.store().update("Specials", "id", sid, {"file": "drive:fH1", "script": "You wake up at noon."})
    real = SP._await_review; fails = [1]
    def flaky(*a, **k):
        if fails[0]: fails[0] -= 1; raise RuntimeError("the Sheet did not answer")
        return real(*a, **k)
    monkeypatch.setattr(SP, "_await_review", flaky)
    upd = SH._hand_over({"id": sid, "file": "drive:fH1"}, _SC8, "x.mp4", None, 5, core.now_utc(), gates=_GATES8)
    assert upd == {"status": "UPLOAD_WAITING (the hand-over failed)", "checks": "pass"} and not _cards8(sid), upd                 # its pass kept for the retry
    SP.ready_sweep()                                                                                           # the next tick
    row = _sp_row(sid); c = [x for x in _cards8(sid) if x["kind"] == "special_ready"]
    assert row["status"] == "AWAITING_APPROVAL" and row["checks"] == "pass" and len(c) == 1, (row["status"], _cards8(sid))      # FAILED before: stuck, nobody told
    assert "drive.google.com/file/d/fH1/view" in c[0]["text"] and "Good" in c[0]["buttons"], c[0]                 # his eye card, the film it has in Drive
    sid2 = "SH209912121002"
    core.store().append("Specials", [{"ts": core.iso(), "id": sid2, "kind": "short", "title": "t", "status": "MADE", "made": core.iso(), "file": "drive:fH2"}])
    monkeypatch.setattr(SP, "_await_review", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the Sheet did not answer")))
    SH._hand_over({"id": sid2, "file": "drive:fH2"}, _SC8, "x.mp4", None, 5, core.now_utc(), gates=_GATES8)
    SP.ready_sweep(); SP.ready_sweep()
    row = _sp_row(sid2); held = [x for x in _cards8(sid2) if x["kind"] == "special_held"]
    assert row["status"].startswith("UPLOAD_WAITING (the hand-over failed; tried again ") and not SH._kept(row) and row["checks"] == "pass", row["status"]      # T9 (F38): tried again the next day - never kept for ever after two passing failures
    assert held == [], held                                                                                     # T9: nothing to tell yet - it is still handed over (the one line comes when it is kept: tests/test_m7_dead_ends.py)
    assert posted == [] and SH.made_this_month() == 2, posted                                                    # nothing posted; T9: still to be handed, it counts as made until it is kept
    sid3 = "SH209912121003"                                                                                    # a Short the rule keeps stays kept, as before
    core.store().append("Specials", [{"ts": core.iso(), "id": sid3, "kind": "short", "title": "t", "status": "MADE", "made": core.iso()}])
    monkeypatch.setattr(SP, "keep_short", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    from tests.test_v12_owner import _gates8
    assert SH._hand_over({"id": sid3}, _SC8, "x.mp4", None, 5, core.now_utc(), gates=_gates8(short_look=(CON.NA, "could not look"))) == {"status": "HELD (short_look)"}
