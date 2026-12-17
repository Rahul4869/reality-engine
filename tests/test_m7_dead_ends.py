"""T9 of the mends plan of 18 Dec (M7, ruling 7 of v2; F15, F16, F38, F48 Remake): no dead end in silence.
F15: a failed hand-over made more than CARD_OLD_DAYS ago was only logged and still counted as made; rows already written carry the old words.
F38: a hand-over was retried once only - two passing failures kept it for ever. F16: "Remake" dispatched with no skip_wait and said "is being made"
while the old Short's card stayed. F48: a Remake in a pause started a paid job. MENDED: old rows are kept with ONE grouped line that asks nothing; a
failed hand-over is tried once a day until CARD_OLD_DAYS from its making; "Remake" keeps the old Short in his word's family, closes its card,
dispatches with skip_wait and says "asked for"; in a pause it only replies. No keys, no network: fake mode (tests/conftest.py)."""
import datetime as dt, json
from whatifs import core

OLD_WORDS = "UPLOAD_WAITING (the hand-over failed; made too long ago to hand again)"      # what THE ONE PR R1 wrote on 1f7a1e6 (rows on record carry it)
KEPT_OLD = "HELD (the hand-over failed; made too long ago to hand again)"


def _new_rows(before): return core.store().rows("Owner_Actions")[before:]


def test_an_old_failed_hand_over_from_last_month_is_kept_with_one_line(monkeypatch, setting):
    from tests.test_v12_owner import _short8, _sp_row, _cards8
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209911150900")
    old = core.iso(core.now_utc() - dt.timedelta(days=30))
    core.store().update("Specials", "id", sid, {"status": OLD_WORDS, "checks": "pass", "made": old, "ts": old, "file": "drive:fO1", "script": "You wake up at noon."})
    before = len(core.store().rows("Owner_Actions"))
    SP.ready_sweep(); SP.ready_sweep()                                                                            # two ticks: converted once
    row = _sp_row(sid)
    assert row["status"] == KEPT_OLD and SH._kept(row) and row["made"] == old and row["file"] == "drive:fO1", row
    new = _new_rows(before)
    assert len(new) == 1 and json.loads(new[0]["buttons"]) == [] and new[0]["status"] == "OPEN", new                  # ONE line, no button: nothing is asked
    t = new[0]["text"]
    assert t.startswith("1 Short is kept, not posted: its hand-over failed and it was made more than 14 days ago.") and "Nothing is asked." in t and "made up" not in t, t
    assert posted == [] and not [c for c in _cards8(sid) if c["kind"] in ("special_ready", "special_review")]          # nothing posted, no card whose silence posts it


def test_two_old_rows_give_one_line(monkeypatch, setting):
    from tests.test_v12_owner import _short8, _sp_row
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209911150901")
    old = core.iso(core.now_utc() - dt.timedelta(days=30)); older = core.iso(core.now_utc() - dt.timedelta(days=20))
    tried = "UPLOAD_WAITING (the hand-over failed; tried again " + core.iso(core.now_utc() - dt.timedelta(days=1)) + ")"
    core.store().update("Specials", "id", sid, {"status": OLD_WORDS, "checks": "pass", "made": old, "ts": old, "file": "drive:fO2"})
    core.store().append("Specials", [{"ts": older, "id": "SH209911250900", "kind": "short", "title": "t2", "status": SH.HANDOVER_FAILED, "checks": "pass", "made": older, "file": "drive:fO3"},
                                     {"ts": older, "id": "SH209911250901", "kind": "short", "title": "t3", "status": tried, "checks": "pass", "made": older, "file": "drive:fO4"}])
    before = len(core.store().rows("Owner_Actions"))
    SP.ready_sweep()
    assert [_sp_row(i)["status"] for i in (sid, "SH209911250900", "SH209911250901")] == [KEPT_OLD] * 3
    new = _new_rows(before)
    assert len(new) == 1 and new[0]["text"].startswith("3 Shorts are kept, not posted: their hand-over failed and they were made more than 14 days ago."), new
    SP.ready_sweep(); assert len(_new_rows(before)) == 1 and posted == []                                            # converted once: never told twice


def test_a_second_hand_over_failure_is_tried_again_the_next_day(monkeypatch, setting):
    from tests.test_v12_owner import _short8, _sp_row, _cards8, _SC8, _GATES8
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121006")
    core.store().update("Specials", "id", sid, {"file": "drive:fH6", "script": "You wake up at noon."})
    real = SP._await_review; tries = []
    def down(*a, **k): tries.append(1); raise RuntimeError("the Sheet did not answer")
    monkeypatch.setattr(SP, "_await_review", down)
    SH._hand_over({"id": sid, "file": "drive:fH6"}, _SC8, "x.mp4", None, 5, core.now_utc(), gates=_GATES8)
    assert _sp_row(sid)["status"] == SH.HANDOVER_FAILED and len(tries) == 1
    before = len(core.store().rows("Owner_Actions"))
    SP.ready_sweep(); SP.ready_sweep()                                                                            # the next tick tries once more; the tick after it, the same day, does not
    row = _sp_row(sid)
    assert row["status"].startswith("UPLOAD_WAITING (the hand-over failed; tried again ") and len(tries) == 2, (row["status"], tries)
    assert not SH._kept(row) and row["checks"] == "pass" and posted == [] and _new_rows(before) == [] and not _cards8(sid)      # still to be handed: not kept, nothing told yet
    d1 = core.now_utc().replace(microsecond=0) + dt.timedelta(days=1, minutes=1)
    assert SH.hand_again(now=d1) == [] and len(tries) == 3                                                         # the next day: tried again, failed again
    assert _sp_row(sid)["status"] == f"UPLOAD_WAITING (the hand-over failed; tried again {core.iso(d1)})"
    assert SH.hand_again(now=d1 + dt.timedelta(hours=3)) == [] and len(tries) == 3                                  # once a day
    monkeypatch.setattr(SP, "_await_review", real)
    assert SH.hand_again(now=d1 + dt.timedelta(days=1)) == [sid]                                                     # the day after: handed over
    row = _sp_row(sid)
    assert row["status"] == "AWAITING_APPROVAL" and len([x for x in _cards8(sid) if x["kind"] == "special_ready"]) == 1 and posted == [], (row["status"], _cards8(sid))


def _card(sid):
    from whatifs import notify as NT
    core.store().update("Specials", "id", sid, {"status": "AWAITING_APPROVAL", "checks": "pass"})
    return NT.send("special_ready", "Your new Short waits for your Approve (nothing is posted yet).", [("Approve", f"SPECIAL APPROVE {sid}"), ("Remake", "SPECIAL REMAKE short")],
                   tier="now", urgent=True, episode=sid, default="posted after 72 hours when its checks passed", expires_h=72, dedupe_key=f"special|{sid}")


def test_remake_keeps_the_old_short_and_never_says_being_made(monkeypatch, setting):
    from tests.test_v12_owner import _short8, _sp_row, _cards8
    from whatifs import notify as NT, builds as BL
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121007"); aid = _card(sid)
    sent = []; monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    out = NT.answer(aid, "SPECIAL REMAKE short")
    assert sent == [("special.yml", {"kind": "short", "skip_wait": "true"})], sent
    row = _sp_row(sid)
    assert row["status"] == "HELD (his word: a new one was asked for)" and SH._refused(row) and SH._kept(row) and posted == [], row["status"]
    assert out == "a new short is asked for: it is made at the next start the cadence allows; you get its card" and "being made" not in out, out
    assert not [c for c in _cards8(sid) if c.get("status") in ("OPEN", "QUEUED")]                                   # its card is closed
    sid2 = "SH209912121008"
    core.store().append("Specials", [{"ts": core.iso(), "id": sid2, "kind": "short", "title": "t", "status": "MADE", "made": core.iso()}]); aid2 = _card(sid2)
    monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": False)                                       # GitHub did not take the job
    out2 = NT.answer(aid2, "SPECIAL REMAKE short")
    assert out2.startswith("remake could not start") and "asked for" not in out2 and _sp_row(sid2)["status"] == "HELD (his word: a new one was asked for)", out2      # never posted after his Remake


def test_remake_in_a_pause_dispatches_nothing(monkeypatch, setting):
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT, builds as BL
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121009"); aid = _card(sid)
    setting("PAUSED", "TRUE")
    sent = []; monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    out = NT.answer(aid, "SPECIAL REMAKE short")
    assert sent == [] and _sp_row(sid)["status"] == "AWAITING_APPROVAL" and posted == [], (sent, _sp_row(sid)["status"])
    assert "paused" in out and "asked for" not in out and "being made" not in out, out
