"""TOOLS JOIN PART B, LIST D (D1, D2) - an outside review (job 8: F1, F1b, F2) found that a Short could reach the platforms without a fresh pass of the
release rule. MENDED: release.rule is asked AT THE MOMENT OF SENDING by every path (his Good, his silence, ready_sweep, his Post it, settle, the
hand-over: all reach release._release), a look that could not look never lets a Short out whatever its record says, and his Post it is his word over
a JUDGEMENT only - asked again at the moment of sending, also when its upload is retried. Real offline Shorts; the uploads that really leave are
counted. No keys, no network."""
import datetime as dt
from whatifs import core, release as REL, specials as SP, shorts2 as SH, notify as NT, launch as LA, publish as PUB


def _row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)

def _cards(sid, kind): return [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid and r.get("kind") == kind]

def _void_look(sid):
    """What the older code left: its record says pass, its own ledger shows the look could not look (newest row)."""
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": "short_look", "status": "N/A",
                                            "evidence": "the judge could not be calibrated"}])

def _eye_short(monkeypatch, setting, sid):
    """One real offline Short, checked and waiting for his eye (SHORT_EYE_ON ships TRUE): its card Good / Don't publish, its record `checks` pass."""
    from tests.test_v12_release import _short, _count
    PUB.FAKE_FAULTS.clear(); SP.register()
    setting("SHORT_EYE_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")      # the shipped cells (tests/conftest.py runs the older tests with his eye off)
    _short(monkeypatch, setting, sid, now=core.now_utc(), premise=f"What if the Moon left tonight, take {sid[-2:]}?")      # a premise of its own (a used one leaves no topic)
    row = _row(sid); assert row["status"] == "AWAITING_APPROVAL" and row["checks"] == "pass" and len(_cards(sid, "special_ready")) == 1, row
    return _count(monkeypatch)


def test_d2_his_good_his_silence_and_the_sweep_send_nothing_when_a_look_could_not_look(monkeypatch, setting):
    """Job 8 F1: an older row says checks=pass while its look could not look - his tap or his silence posted it. Each path, the release rule asked now."""
    for sid, how in (("SH209912120911", "good"), ("SH209912120912", "silence"), ("SH209912120913", "sweep")):
        n = _eye_short(monkeypatch, setting, sid); _void_look(sid); card = _cards(sid, "special_ready")[0]
        if how == "good": said = NT.answer(card["id"], f"SPECIAL GOOD {sid}")
        elif how == "silence": NT.expire_defaults(core.parse_iso(card["expires_at"]) + dt.timedelta(minutes=1)); said = _cards(sid, "special_ready")[0]["status"]      # DASH1 L: at its own end (80 h with no tick = a card the pause left, never posted by itself)
        else: core.store().update("Owner_Actions", "id", card["id"], {"status": "DEFAULTED"}); said = SP.ready_sweep()
        assert n == {"youtube": 0, "instagram": 0, "facebook": 0}, (how, n, said)                                   # FAILED before: posted on all three
        row = _row(sid); assert row["status"] == "HELD (short_look)" and SH._kept(row) and not row["yt_id"], (how, row["status"])      # kept: it costs the month no Short
        held = _cards(sid, "special_held"); assert len(held) == 1 and "kept, not posted" in held[0]["text"], (how, held)              # the one held line he knows
        assert all(r["state"] == REL.SKIPPED and r["checked"] for r in REL.records(sid)), (how, REL.records(sid))                   # nothing left for settle to send

def test_d2_a_checked_short_still_goes_out_on_his_good_and_on_the_hand_over(monkeypatch, setting):
    """The rule keeps nothing that passed: his Good posts a fully checked Short, and so does the hand-over when his eye is switched off."""
    n = _eye_short(monkeypatch, setting, "SH209912120921"); card = _cards("SH209912120921", "special_ready")[0]
    said = NT.answer(card["id"], "SPECIAL GOOD SH209912120921")
    assert said == "posted SH209912120921" and n["youtube"] == 1 and _row("SH209912120921")["status"] == "POSTED", (said, n)
    from tests.test_v12_release import _short, _count
    setting("SHORT_EYE_ON", "FALSE"); n2 = _count(monkeypatch)
    _short(monkeypatch, setting, "SH209912120922", now=core.now_utc(), premise="What if the Moon left tonight, take 22?")
    assert n2["youtube"] == 1 and _row("SH209912120922")["status"] == "POSTED" and _row("SH209912120922")["checks"] == "pass", (n2, _row("SH209912120922")["status"])

def test_d2_settle_asks_the_rule_before_it_sends_a_queued_short(monkeypatch, setting):
    """Job 8 F1b: a Short on the release sheet with no pass on its record (queued by an older hand-over), and one whose look could not look:
    settle sent both. Now each is kept and its records are closed; a Short with its pass still goes out."""
    for sid, plant in (("SH209912120931", "no pass"), ("SH209912120932", "void look"), ("SH209912120933", "")):
        n = _eye_short(monkeypatch, setting, sid); st = core.store()
        if plant == "no pass": st.update("Specials", "id", sid, {"checks": "", "status": "UPLOAD_WAITING (uploads are not confirmed open)"})
        if plant == "void look": _void_look(sid)
        if not plant: st.update("Specials", "id", sid, {"status": "APPROVED"})
        REL.queue(sid); done = REL.settle()
        if plant:
            assert n["youtube"] == 0 and _row(sid)["status"].startswith("HELD (") and SH._kept(_row(sid)), (plant, n, _row(sid)["status"])      # FAILED before: sent
            assert REL.settle() == [] and n["youtube"] == 0, plant                                                         # closed: never asked again
        else: assert done == [sid] and n["youtube"] == 1 and _row(sid)["status"] == "POSTED", (done, n)

def test_d1_post_it_is_his_word_over_a_judgement_only_asked_again_at_the_moment_of_sending(monkeypatch, setting):
    """Job 8 F2: "Post it" posted a kept Short with no fresh look (release.approved(kept_ok=True) asked nothing). Now his word overrules a judgement
    that ran and said FAIL - never a look that could not look; the card has its clock and a tap after it posts nothing; his word survives a retry."""
    st = core.store()
    def kept(sid, void):
        n = _eye_short(monkeypatch, setting, sid)
        st.update("Specials", "id", sid, {"status": "FILE_HELD (short_stranger)", "checks": ""}); NT.close_key(f"special|{sid}", "kept")
        st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": "short_stranger", "status": "FAIL", "evidence": "A stranger who saw only the film did not get it"}])      # DUET 20 (3): the judge's own first words (pin moved BY DESIGN)
        if void: _void_look(sid)
        return n
    n = kept("SH209912120941", void=True)
    said = SP._kept_answer({}, "SHORTS KEPT POST SH209912120941")
    assert said.startswith("kept: it has a fault the pipeline found") and n["youtube"] == 0 and _row("SH209912120941")["status"] == "FILE_HELD (short_stranger)", (said, n)      # FAILED before: posted
    assert REL.rule("SH209912120941", word=True) and not SH.judged_only(_row("SH209912120941"))
    n = kept("SH209912120942", void=False)                                                                            # a judgement alone: his word posts it -
    monkeypatch.setattr(LA, "uploads_open", lambda: False)                                                           # uploads closed at his tap: it waits
    said = SP._kept_answer({}, "SHORTS KEPT POST SH209912120942")
    assert " is approved and waits" in said and n["youtube"] == 0 and _row("SH209912120942")["checks"] == "his word (short_stranger)", (said, _row("SH209912120942"))
    monkeypatch.setattr(LA, "uploads_open", lambda: True)
    assert REL.settle() == ["SH209912120942"] and n["youtube"] == 1 and _row("SH209912120942")["status"] == "POSTED", n      # - and the retry asks the same rule, on his word
    rows = [{"id": f"SH20991212094{i}", "ts": core.iso(core.now_utc() - dt.timedelta(hours=30 - i)), "kind": "short", "made": core.iso(),
             "status": "HELD (short_stranger)", "file": "drive:fx"} for i in (5, 6, 7)]
    st.append("Specials", rows); [st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": r["id"], "stage": "short_file", "feature": "short_stranger", "status": "FAIL", "evidence": "x"}]) for r in rows]
    aid = SH._breaker(rows); card = next(r for r in st.rows("Owner_Actions") if r["id"] == aid)
    assert card["expires_at"] and card["default_action"], card                                                        # the card has its clock (REVIEW1 S11, 85d43b2)
    NT.expire_defaults(core.parse_iso(card["expires_at"]) + dt.timedelta(minutes=1))
    n2 = n["youtube"]; said = NT.answer(aid, "SHORTS KEPT POST SH209912120947")
    assert n["youtube"] == n2 and _row("SH209912120947")["status"] == "HELD (short_stranger)" and "already settled" in said, said      # a tap after the clock posts nothing
