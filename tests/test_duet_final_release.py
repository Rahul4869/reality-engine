"""DUET job 8 review (faults only): each test proves one finding of DUET/REPORT_JOB_8.md (F1, F1b, F2, F3) and fails while the fault stands."""
import datetime as dt, json
from whatifs import core, notify as NT


def _later(h): return (core.now_utc() - dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_f1_a_short_whose_look_could_not_look_is_posted_by_silence_when_its_record_says_pass(monkeypatch, setting):
    """A Short handed over by the code before this change: its row says checks=pass (the old rule counted a void look as passed),
    its ledger shows the look could not look and no stranger row. After the merge his silence posts it."""
    from whatifs import release as REL, specials as SP, launch as LA
    setting("TWO_SCREENS_ON", "TRUE"); setting("RELEASE_SHEET_ON", "TRUE")
    monkeypatch.setattr(LA, "uploads_open", lambda: True)
    went = []; monkeypatch.setattr(REL, "short", lambda sid, path=None, cover_path=None, now=None: went.append(sid) or {"yt_id": "y1"})
    st = core.store(); SP.register(); sid = "SH209912100900"
    st.append("Specials", [{"ts": _later(80), "id": sid, "kind": "short", "title": "t", "status": "AWAITING_APPROVAL", "made": _later(80), "file": "drive:f1", "checks": "pass"}])
    st.append("Feature_Ledger", [{"ts": _later(80), "episode_id": sid, "stage": "short_file", "feature": "short_look", "status": "N/A", "evidence": "the judge could not be calibrated"}])
    aid = NT.send("special_ready", "Your new Short waits for your Approve.", [("Approve", f"SPECIAL APPROVE {sid}")], tier="now", episode=sid,
                  default="posted after 72 hours when its checks passed", expires_h=72, dedupe_key=f"special|{sid}")
    st.update("Owner_Actions", "id", aid, {"status": "DEFAULTED"})
    n = SP.ready_sweep()
    assert went == [] and n == 0, (went, n)          # FAILS: the void look is not looked at again; the record's word "pass" is trusted


def test_f1b_the_release_pass_sends_a_queued_short_whose_record_carries_no_pass(monkeypatch, setting):
    """A Short on the release sheet (queued by the older hand-over) with no `checks` at all: settle sends it - the release rule is not asked."""
    from whatifs import release as REL, launch as LA
    setting("RELEASE_SHEET_ON", "TRUE"); monkeypatch.setattr(LA, "uploads_open", lambda: True)
    went = []; monkeypatch.setattr(REL, "short", lambda sid, path=None, cover_path=None, now=None: went.append(sid) or {})
    st = core.store(); sid = "SH209912100901"
    st.append("Specials", [{"ts": _later(5), "id": sid, "kind": "short", "title": "t", "status": "UPLOAD_WAITING (uploads are not confirmed open)", "made": _later(5), "file": "drive:f2"}])
    REL.queue(sid)
    REL.settle()
    assert went == [], went                          # FAILS: settle posts it


def test_f2_the_kept_shorts_card_outlives_its_run_and_a_late_tap_posts_a_stale_short(monkeypatch, setting):
    from whatifs import shorts2 as SH, specials as SP, release as REL
    for k in ("REPAIR_LOOP_ON", "ORG_ON", "PALACE_ON", "RELEASE_SHEET_ON"): setting(k, "TRUE")
    setting("SPLIT_ON", "FALSE"); SP.register(); now = core.now_utc(); st = core.store()
    went = []; monkeypatch.setattr(REL, "short", lambda sid, path=None, cover_path=None, now=None: went.append(sid) or {"yt_id": "y"})
    for sid, h, s in (("SH209912100711", 30, "HELD (short_stranger)"), ("SH209912100712", 29, "FILE_HELD (short_moving)"), ("SH209912100713", 28, "HELD (short_look)")):
        st.append("Specials", [{"ts": _later(h), "id": sid, "kind": "short", "status": s, "made": _later(h), "file": f"drive:f{sid[-3:]}"}])
    assert not SH.cadence(now)[0]
    card = [r for r in st.rows("Owner_Actions") if r.get("kind") == "shorts_kept"]; assert len(card) == 1
    st.append("Specials", [{"ts": _later(1), "id": "SH209912100800", "kind": "short", "status": "POSTED", "made": _later(1), "yt_id": "yy"}])      # the run ends: a Short goes out
    NT.expire_defaults(now + dt.timedelta(days=90))
    left = [r for r in st.rows("Owner_Actions") if r.get("kind") == "shorts_kept" and r.get("status") in ("OPEN", "QUEUED")]
    st.update("Specials", "id", "SH209912100713", {"made": (now - dt.timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ")})
    said = NT.answer(card[0]["id"], "SHORTS KEPT POST SH209912100713")
    assert not left and went == [], (left and left[0]["status"], went, said)      # FAILS: the card is still open 90 days on, and his tap posts a 90-day-old kept Short


def test_f3_a_short_whose_pictures_are_near_copies_reads_pass_and_counts_as_fully_checked(monkeypatch, setting, tmp_path):
    from whatifs import contract as CON, lookalike as LIKE, motion as MOT, shorts2 as SH
    setting("LOOK_GUARD_ON", "TRUE"); setting("LOOK_HOLD_ON", "FALSE"); monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(MOT, "on", lambda: True)
    monkeypatch.setattr(LIKE, "signature", lambda p: "sig"); monkeypatch.setattr(LIKE, "check", lambda sig, ep, kind: (0.95, "SH209912010000"))
    f = tmp_path / "s.mp4"; f.write_bytes(b"x")
    st, ev = CON.p_short_variety({"ep": "SH1", "short_file": {"path": str(f)}})
    rows = [{"feature": "short_variety", "status": st, "evidence": ev}]
    why = SH._not_checked(({"rows": [{"feature": "short_open", "status": "PASS"}]}, {"rows": rows}))
    print("ROW", st, ev, "WHY", why)
    assert why, (st, ev)      # FAILS: 95% near-copies is PASS ("MEASURED, NOT HELD") and the Short counts as fully checked
