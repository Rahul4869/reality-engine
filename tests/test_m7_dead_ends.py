"""T9 of the mends plan of 18 Dec (M7, ruling 7 of v2; F15, F16, F38, F48 Remake): no dead end in silence.
F15: a failed hand-over made more than CARD_OLD_DAYS ago was only logged and still counted as made; rows already written carry the old words.
F38: a hand-over was retried once only - two passing failures kept it for ever. F16: "Remake" dispatched with no skip_wait and said "is being made"
while the old Short's card stayed. F48: a Remake in a pause started a paid job. MENDED: old rows are kept with ONE grouped line that asks nothing; a
failed hand-over is tried once a day until CARD_OLD_DAYS from its making; "Remake" keeps the old Short in his word's family, closes its card,
dispatches with skip_wait and says "asked for"; in a pause it keeps the old Short (closed card) and starts nothing. No keys, no network: fake mode (tests/conftest.py)."""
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


REMADE = "HELD (his word: a new one was asked for)"
PAUSED_REPLY = "nothing was started: the pipeline is paused. The old short is kept, not posted; a new one is made after your Resume, at the next start its schedule allows"


def test_remake_in_a_pause_dispatches_nothing(monkeypatch, setting):
    """T9b (R-a): a Remake in a pause starts nothing, and the old Short is his refusal at once - kept, never posted, not counted (was: left waiting)."""
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT, builds as BL
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121009"); aid = _card(sid)
    assert SH.made_this_month() == 1
    setting("PAUSED", "TRUE")
    sent = []; monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    out = NT.answer(aid, "SPECIAL REMAKE short")
    row = _sp_row(sid)
    assert sent == [] and row["status"] == REMADE and SH._refused(row) and SH._kept(row) and posted == [], (sent, row["status"])
    assert out == PAUSED_REPLY and "being made" not in out, out
    assert SH.made_this_month() == 0                                                                                # not counted: its place is free


def test_remake_in_a_pause_then_resume_leaves_no_dead_end(monkeypatch, setting):
    """T9b (R-a; the reader's probe): pause, Remake, Resume, 80 hours, the sweeps - the old Short is kept and not counted, the month has room for
    the new one, and no Short waits for an approval that has no card."""
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT, builds as BL
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121011"); aid = _card(sid)
    sent = []; monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    setting("PAUSED", "TRUE"); NT.answer(aid, "SPECIAL REMAKE short"); setting("PAUSED", "FALSE")
    NT.expire_defaults(core.now_utc() + dt.timedelta(hours=80)); SP.ready_sweep(); SP.ready_sweep()
    row = _sp_row(sid)
    assert row["status"] == REMADE and SH._kept(row) and posted == [] and sent == [], (row["status"], posted, sent)
    assert SH.made_this_month() == 0 < core.S("SHORTS_PER_MONTH", int)
    open_eps = {r.get("episode_id") for r in NT.open_rows()}
    assert not [r["id"] for r in core.store().rows("Specials") if r.get("status") == "AWAITING_APPROVAL" and r["id"] not in open_eps]


def test_remake_on_a_short_already_public_is_refused(monkeypatch, setting):
    """T9b (R-d): his Remake reaches a Short that is public already - nothing changes on it and nothing starts; he is told plainly."""
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT, builds as BL
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121012"); aid = _card(sid)
    core.store().update("Specials", "id", sid, {"status": "POSTED", "yt_id": "yt12"})
    sent = []; monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    out = NT.answer(aid, "SPECIAL REMAKE short")
    assert out == "not changed: that short is posted - no new one is asked for" and sent == [] and _sp_row(sid)["status"] == "POSTED", (out, sent)


def test_kept_old_hand_overs_never_ring_the_kept_shorts_alarm(monkeypatch, setting):
    """T9b (R-b; the reader's probe): three old failed hand-overs are kept with ONE line - the cadence never counts them as a run of held Shorts,
    so no "Shorts are being kept" card and no stop; the schedule is due."""
    from whatifs import shorts2 as SH
    for k in ("REPAIR_LOOP_ON", "ORG_ON", "PALACE_ON"): setting(k, "TRUE")                                       # as core.py ships them
    now = core.now_utc()
    def ago(d): return core.iso(now - dt.timedelta(days=d))
    core.store().append("Specials", [{"ts": ago(25), "id": "SH209911230900", "kind": "short", "title": "p", "status": "POSTED", "checks": "pass", "made": ago(25)}]
                        + [{"ts": ago(d), "id": f"SH2099112{d}0900", "kind": "short", "title": f"o{d}", "status": OLD_WORDS, "checks": "pass", "made": ago(d), "file": f"drive:fK{d}"} for d in (22, 21, 20)])
    before = len(core.store().rows("Owner_Actions"))
    SH.hand_again(now=now); due = SH.cadence(now)
    assert [r["kind"] for r in _new_rows(before)] == ["special_held"], _new_rows(before)
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == SH.BREAKER] and due == (True, ""), due


def test_old_words_are_kept_when_the_age_cell_was_raised(monkeypatch, setting):
    """T9b (R-e): the old words were written only past CARD_OLD_DAYS (1f7a1e6); with the cell raised since (30), such a row 20 days old is still
    kept by its words - never handed again, no card whose silence posts it."""
    from tests.test_v12_owner import _short8, _sp_row, _cards8
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209911280900")
    setting("CARD_OLD_DAYS", "30"); made = core.iso(core.now_utc() - dt.timedelta(days=20))
    core.store().update("Specials", "id", sid, {"status": OLD_WORDS, "checks": "pass", "made": made, "ts": made, "file": "drive:fO5", "script": "You wake up at noon."})
    SP.ready_sweep()
    row = _sp_row(sid)
    assert row["status"] == KEPT_OLD and posted == [] and not [c for c in _cards8(sid) if c["kind"] in ("special_ready", "special_review")], (row["status"], _cards8(sid))
