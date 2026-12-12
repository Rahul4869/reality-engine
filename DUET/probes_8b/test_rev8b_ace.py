"""rev8b stranger review probes (faults a/c/e). Each probe FAILS while its fault stands."""
import datetime as dt
import json
from whatifs import core


def _ledger(sid, stage, feature, status):
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": stage, "feature": feature, "status": status, "evidence": "x"}])


def test_rev8b_file_held_post_it_ignores_a_check_that_could_not_look(monkeypatch, setting):
    """A Short whose FILE gate failed ONLY on the stranger (FAIL) while the look bar of the same gate COULD NOT LOOK (N/A, part of the run):
    _file_hold names only the failed checks (FILE_HELD (short_stranger)), judged_only reads only the named ones, so 'Post it' posts it with
    kept_ok=True - a film whose look check could not look is released on his tap."""
    from tests.test_mend_11dec import _kept_rows, _rp_on
    from whatifs import shorts2 as SH, specials as SP
    _rp_on(setting); SP.register(); now = core.now_utc(); posted = []
    monkeypatch.setattr(SP, "approve", lambda sid, replace=False, kept=False: posted.append((sid, kept)) or f"posted {sid}")
    sid = "SH209912130101"
    _kept_rows(now, ("SH209912130100", 30, "HELD (short_stranger)"), (sid, 28, "FILE_HELD (short_stranger)"))
    _ledger(sid, "short_file", "short_look", "N/A")          # could not look (a void session), part of the run
    _ledger(sid, "short_file", "short_stranger", "FAIL")
    row = next(r for r in SH._rows() if r["id"] == sid)
    SP._kept_answer({}, f"SHORTS KEPT POST {sid}")
    assert posted == [], f"posted on his tap although its look could not look: {posted} (judged_only={SH.judged_only(row)})"


def test_rev8b_a_checked_short_whose_hand_over_failed_is_never_taken_up(monkeypatch, setting):
    """A fully checked Short in the review window (reviewed < SHORTS_REVIEW_FIRST_N) whose _await_review raises (Drive or the Sheet down) is
    written UPLOAD_WAITING (the hand-over failed) - but no Release_Sheet record exists and no card was sent, so Publishing's pass (release.settle)
    and ready_sweep never see it: it waits for ever and he is never told."""
    from tests.test_v12_owner import _short8, _sp_row, _gates8, _SC8
    from whatifs import release as REL
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912130201")
    def down(*a, **k): raise RuntimeError("the Sheet did not answer")
    monkeypatch.setattr(SP, "_await_review", down)
    upd = SH._hand_over({"id": sid, "file": "drive:fK4"}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_gates8())
    REL.settle(); SP.ready_sweep()
    recs = [r for r in REL.records(sid)]
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid]
    assert recs or cards, f"stuck with no road out: status {_sp_row(sid).get('status')!r}, no Release_Sheet record, no card"


def test_rev8b_self_review_with_one_score_of_six_passes(monkeypatch, setting):
    """REVIEW1 B3: a film with no stored critic verdict gets one self-review call. If its answer carries ONE of the six scores (the others missing
    or unreadable, e.g. "8/10"), _self_review_call keeps it and p_critique PASSES on that one score - the review did not look at five of its six points."""
    from whatifs import contract as CON, models as M
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"hook": 8, "clarity": "8/10", "humour": "n/a", "notes": "fine"})
    cr = CON.critique({"title": "t", "room": {}}, "EP209912130301")
    st, ev = CON.p_critique({"critique": cr})
    assert st != CON.PASS, f"self_review PASSES on {cr}: {ev}"


def test_rev8b_kept_shorts_card_is_sent_again_after_it_expires(monkeypatch, setting):
    """REVIEW1 S11 gave the kept-Shorts card a clock (SHORT_STOP_WAIT_H) and took it out of WAITS. NT.send dedupes only against OPEN rows and
    cadence() calls _breaker on every tick while the run stands (before the wait check). So when the card expires unanswered, the next tick
    sends him the SAME card again (same run, same key) - and again every SHORT_STOP_WAIT_H while the run is not broken."""
    from tests.test_mend_11dec import _kept_rows, _rp_on
    from whatifs import shorts2 as SH, specials as SP, notify as NT
    _rp_on(setting); SP.register(); now = core.now_utc()
    _kept_rows(now, ("SH209912130401", 30, "HELD (short_stranger)"), ("SH209912130402", 20, "HELD (short_stranger)"), ("SH209912130403", 10, "HELD (short_stranger)"))
    SH.cadence(now)
    cards = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "shorts_kept"]
    assert len(cards()) == 1, cards()
    later = now + dt.timedelta(hours=73)
    NT.expire_defaults(later)
    SH.cadence(later)
    assert len(cards()) == 1, f"the same kept-Shorts card was sent {len(cards())} times: {[(c['dedupe_key'], c['status']) for c in cards()]}"
