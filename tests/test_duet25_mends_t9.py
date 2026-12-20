"""JOB 25 PART D - a second reading of T9 (2fba723) and T9b (8054dba): no dead end in silence. Runs against branch mends-18dec (8054dba).
Every test here FAILS on 8054dba for the reason its docstring gives. No keys, no network: fake mode (tests/conftest.py)."""
import datetime as dt
import time_machine
from whatifs import core

OLD_WORDS = "UPLOAD_WAITING (the hand-over failed; made too long ago to hand again)"      # what THE ONE PR R1 wrote (rows on record carry it)
REMADE = "HELD (his word: a new one was asked for)"


def _card(sid, kind="short"):
    from whatifs import notify as NT
    core.store().update("Specials", "id", sid, {"status": "AWAITING_APPROVAL", "checks": "pass"})
    return NT.send("special_ready", "Your new Short waits for your Approve (nothing is posted yet).", [("Approve", f"SPECIAL APPROVE {sid}"), ("Remake", f"SPECIAL REMAKE {kind}")],
                   tier="now", urgent=True, episode=sid, default="posted after 72 hours when its checks passed", expires_h=72, dedupe_key=f"special|{sid}")


def _held_lines():
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "special_held"]


def test_the_line_about_kept_shorts_is_never_lost_when_it_fails_to_send(monkeypatch, setting):
    """When the one line about Shorts kept after a failed hand-over fails to send once, he is never told about them at all."""
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209911150910")
    old = core.iso(core.now_utc() - dt.timedelta(days=30))
    core.store().update("Specials", "id", sid, {"status": OLD_WORDS, "checks": "pass", "made": old, "ts": old, "file": "drive:fX1"})
    real, failed = NT.send, []
    def once_down(kind, *a, **k):
        if kind == "special_held" and not failed: failed.append(1); raise RuntimeError("the Sheet did not answer")
        return real(kind, *a, **k)
    monkeypatch.setattr(NT, "send", once_down)
    SH.hand_again()                                                                                   # the tick whose line could not be written
    monkeypatch.setattr(NT, "send", real)
    SH.hand_again(); SH.hand_again()                                                                  # the next ticks
    assert failed == [1] and _sp_row(sid)["status"] == SH.HANDOVER_OLD and posted == []
    assert len(_held_lines()) == 1, _held_lines()                                                     # he is told once, even when the first try to tell him failed


def test_the_kept_line_never_says_the_short_is_older_than_it_is(monkeypatch, setting):
    """With CARD_OLD_DAYS raised to 30, a Short made 20 days ago is kept by its old words and his line says it was made more than 30 days ago."""
    from tests.test_v12_owner import _short8
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209911280910")
    setting("CARD_OLD_DAYS", "30"); made = core.iso(core.now_utc() - dt.timedelta(days=20))
    core.store().update("Specials", "id", sid, {"status": OLD_WORDS, "checks": "pass", "made": made, "ts": made, "file": "drive:fX2"})
    SH.hand_again()
    lines = _held_lines()
    assert len(lines) == 1, lines
    assert "more than 30 days ago" not in lines[0]["text"], lines[0]["text"]                           # 20 days old: the line must not say more than 30


def test_a_short_handed_over_late_is_never_posted_by_silence_past_the_age_limit(monkeypatch, setting):
    """A Short whose hand-over kept failing is handed over on day 13 and his silence then posts it on day 17, older than CARD_OLD_DAYS (14) days."""
    from tests.test_v12_owner import _short8, _sp_row, _cards8
    from whatifs import notify as NT
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912040910")
    t0 = core.now_utc().replace(microsecond=0)
    made = core.iso(t0 - dt.timedelta(days=13, hours=12)); tried = core.iso(t0 - dt.timedelta(days=2))
    core.store().update("Specials", "id", sid, {"status": f"UPLOAD_WAITING (the hand-over failed; tried again {tried})", "checks": "pass", "made": made, "ts": made,
                                                "file": "drive:fX3", "script": "You wake up at noon."})
    assert SH.hand_again(now=t0) == [sid] and _sp_row(sid)["status"] == "AWAITING_APPROVAL"           # day 13.5: handed over, a card whose silence posts it
    assert [c["kind"] for c in _cards8(sid)] == ["special_ready"], _cards8(sid)
    with time_machine.travel(t0 + dt.timedelta(hours=100), tick=False):                               # day 17.7: his silence ran out
        NT.expire_defaults(); SP.ready_sweep(); SP.ready_sweep()
    assert posted == [], posted                                                                       # made more than CARD_OLD_DAYS ago: never posted by a default


def test_a_remade_short_leaves_its_place_to_be_made_up(monkeypatch, setting):
    """After his Remake the old Short is kept and never posted, yet the month's make-up counts it as made, so its place is never made up."""
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT, builds as BL, makeup as MU
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912180910"); aid = _card(sid)
    monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": True)
    NT.answer(aid, "SPECIAL REMAKE short")
    assert _sp_row(sid)["status"] == REMADE and SH.made_this_month() == 0                              # the cadence: not made
    setting("SHORTS_PER_MONTH", "1"); mk = core.now_utc().strftime("%Y-%m")
    assert (MU.short_lost(mk), MU.short_left_over(mk)) == (1, 1), (MU.short_lost(mk), MU.short_made(mk))      # the make-up must see the same lost place


def test_a_remake_whose_write_fails_leaves_no_short_waiting_without_a_card(monkeypatch, setting):
    """When the Sheet refuses the Remake's write once, the old Short waits for his Approve for ever with its card closed, and it still counts as made."""
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT, builds as BL
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912180911"); aid = _card(sid)
    sent = []; monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": sent.append(wf) or True)
    st = core.store(); real = st.update; failed = []
    def once_down(tab, *a, **k):
        if tab == "Specials" and not failed: failed.append(1); raise RuntimeError("the Sheet did not answer")
        return real(tab, *a, **k)
    monkeypatch.setattr(st, "update", once_down)
    out = NT.answer(aid, "SPECIAL REMAKE short")
    monkeypatch.setattr(st, "update", real)
    assert failed == [1] and out.startswith("remake could not start"), out
    NT.expire_defaults(core.now_utc() + dt.timedelta(hours=80)); SP.ready_sweep(); SP.ready_sweep()      # the ticks after
    open_eps = {r.get("episode_id") for r in NT.open_rows()}
    stuck = [r["id"] for r in core.store().rows("Specials") if r.get("status") == "AWAITING_APPROVAL" and r["id"] not in open_eps]
    assert stuck == [], (stuck, _sp_row(sid)["status"], SH.made_this_month())                          # no Short waits for an approval that has no card


def test_a_remake_of_the_cast_intro_in_a_pause_never_promises_a_new_one(monkeypatch, setting):
    """In a pause his Remake on the cast intro's card says a new one is made after his Resume, but nothing ever starts a cast intro by itself."""
    from tests.test_v12_owner import _short8, _sp_row
    from whatifs import notify as NT, builds as BL
    SH, SP, _sid, posted = _short8(monkeypatch, setting, sid="SH209912180912")
    cid = "SP209912180913"
    core.store().append("Specials", [{"ts": core.iso(), "id": cid, "kind": "cast_intro", "title": "Meet the court", "status": "MADE", "made": core.iso()}]); aid = _card(cid, kind="cast_intro")
    setting("PAUSED", "TRUE")
    sent = []; monkeypatch.setattr(BL, "dispatch", lambda wf, inputs, ref="main": sent.append(wf) or True)
    out = NT.answer(aid, "SPECIAL REMAKE cast_intro")
    assert sent == [] and _sp_row(cid)["status"] == REMADE, (sent, _sp_row(cid)["status"])
    assert "made after your Resume" not in out, out                                                   # the cast intro is started by hand only (special.yml:3): no schedule makes it


def test_shorts_kept_by_the_older_twice_failed_hand_over_never_ring_the_kept_shorts_alarm(monkeypatch, setting):
    """Three Shorts the code before T9 kept as 'HELD (the hand-over failed twice)' still send him the 'Shorts are being kept' alarm card, which the newer kept hand-overs never do."""
    from whatifs import shorts2 as SH
    for k in ("REPAIR_LOOP_ON", "ORG_ON", "PALACE_ON"): setting(k, "TRUE")                                # as core.py ships them
    now = core.now_utc()
    def ago(d): return core.iso(now - dt.timedelta(days=d))
    core.store().append("Specials", [{"ts": ago(12), "id": "SH209912060900", "kind": "short", "title": "p", "status": "POSTED", "checks": "pass", "made": ago(12)}]
                        + [{"ts": ago(d), "id": f"SH20991210{d}0900", "kind": "short", "title": f"o{d}", "status": "HELD (the hand-over failed twice)", "checks": "pass",
                            "made": ago(d), "file": f"drive:fT{d}"} for d in (9, 8, 7)])
    due = SH.cadence(now)
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == SH.BREAKER] and due == (True, ""), due
