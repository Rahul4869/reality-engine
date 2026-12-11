"""THE MEND LIST after the one review (desk e60af892, 11 Dec 2026; NOTES/LIVE_AUDIT/MEND_BRIEF.md): K1 the release rule holds for every Short; K2 the
three honest states of a row that is not PASS; K3 a kept Short costs him no Short; K4..K9 and K11 the stranger's eye. Every rule through the real code path."""
import json
from whatifs import core, notify as NT, contract as CON
from tests.test_v12_owner import _short8, _cards8, _sp_row, _gates8, _GATES8, _SC8, _later


def _queued(monkeypatch):
    from whatifs import release as REL
    q = []
    monkeypatch.setattr(REL, "queue", lambda sid, now=None: q.append(("queue", sid)))
    monkeypatch.setattr(REL, "short", lambda sid, path=None, cover_path=None, now=None: q.append(("short", sid)) or {})
    return q


# ------------------------------------------------------------------ K1 (review 1 and 2): the release rule holds for EVERY Short
def test_k1_the_fourth_short_that_could_not_look_is_kept_never_queued_on_both_switches(monkeypatch, setting):
    """Review 1: after the first SHORTS_REVIEW_FIRST_N any Short whose file gate did not FAIL went to REL.queue / REL.short - a void look, a gate that
    never ran, a waived row were posted from the 4th Short on. Review 2: with TWO_SCREENS_ON FALSE each of the first three got an Approve. MENDED: the
    rule `_not_checked` decides first for every Short, whatever `reviewed` and TWO_SCREENS_ON say."""
    n = 0
    for on in ("TRUE", "FALSE"):
        for gates, words in ((_gates8(short_look=(CON.NA, "the look bar could not run: TimeoutError")), "the look of its pictures"),
                             ((_GATES8[0], None), "not all of its checks ran"),
                             (_gates8(short_sound=(CON.WAIVED, "waived by the owner (x)")), "sound from the very first second")):
            for reviewed in (0, 3, 7):
                n += 1; SH, SP, sid, posted = _short8(monkeypatch, setting, on=on, sid=f"SH2099121101{n:02d}"); q = _queued(monkeypatch)
                upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, reviewed, core.now_utc(), gates=gates)
                c = _cards8(sid)
                assert q == [] and len(c) == 1 and c[0]["kind"] == "special_held" and json.loads(c[0]["buttons"]) == [] and not NT.asks(c[0]), (on, reviewed, q, c)
                assert words in c[0]["text"] and "Approve" not in c[0]["text"] and NT.klass(c[0]["kind"]) == NT.INFORM, c[0]          # the check in plain words; nothing waits for him
                assert upd["status"].startswith("HELD (") and _sp_row(sid)["status"] == upd["status"] and "checks" not in upd, upd
                NT.expire_defaults(now=_later(24 * 365)); SP.ready_sweep(); assert posted == [], posted


def test_k1_a_fully_checked_fourth_short_is_queued_and_the_first_three_get_the_pass(monkeypatch, setting):
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110201"); q = _queued(monkeypatch)
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 3, core.now_utc(), gates=_GATES8)
    assert q == [("queue", sid), ("short", sid)] and _cards8(sid) == [], (q, _cards8(sid))
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110202"); q = _queued(monkeypatch)
    upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 2, core.now_utc(), gates=_GATES8)
    assert q == [] and _cards8(sid)[0]["kind"] == "special_ready" and upd["checks"] == "pass", (q, upd)


def test_k1_a_kept_short_does_not_close_the_review_window():
    """Review 1: kept Shorts counted toward `reviewed` - live, the window of the first three closed after one more."""
    import inspect
    from whatifs import shorts2 as SH
    assert "reviewed = sum(1 for r in _rows() if not _unmade(r) and not _kept(r))" in inspect.getsource(SH.run)
    core.store().append("Specials", [{"ts": core.iso(), "id": "SHK1A", "kind": "short", "status": "HELD (short_look)", "made": core.iso()},
                                     {"ts": core.iso(), "id": "SHK1B", "kind": "short", "status": "FILE_HELD (short_sound)", "made": core.iso()},
                                     {"ts": core.iso(), "id": "SHK1C", "kind": "short", "status": "POSTED", "made": core.iso()},
                                     {"ts": core.iso(), "id": "SHK1D", "kind": "short", "status": "HELD (short_open)", "made": ""}])
    assert [r["id"] for r in SH._rows() if SH._kept(r)] == ["SHK1A", "SHK1B"]


# ------------------------------------------------------------------ K2 (review 3 + the desk's ruling on the look kit): three honest states of a row that is not PASS
_FEATS = list(CON.FEATURES)

def _gates_real(monkeypatch, real, ctx_short=None, ctx_file=None, ep="SHK2"):
    """The Short's two gates through the real `contract.run`: every check of both stages a PASS stand-in, but those named in `real` (their own probe)."""
    ok = lambda c: (CON.PASS, "ok")
    monkeypatch.setattr(CON, "FEATURES", [(f, s, (p if f in real else ok), w) for f, s, p, w in _FEATS if s in ("short", "short_file")])
    return CON.run("short", ctx_short or {}, ep, write=False), CON.run("short_file", ctx_file or {}, ep, write=False)

def _look_of(monkeypatch, tmp_path, refs=""):
    """The look bar's real run on a made file with the cell LOOK_REFS as given (not the fake stand-in kit: a real run's road)."""
    from whatifs.org import look as LOOK
    monkeypatch.setattr(LOOK, "on", lambda: True); monkeypatch.setattr(LOOK, "FAKE", False); core.set_setting("LOOK_REFS", refs)
    return LOOK.plain(LOOK.run(None, "SHK2", str(tmp_path / "f.mp4"), str(tmp_path), "short"))

def _file_ctx(tmp_path, look, fmt="S1"):
    from whatifs import motion as MOT
    p = tmp_path / "f.mp4"; p.write_bytes(b"x")
    return {"ep": "SHK2", "short_file": {"path": str(p), "units": [], "format": fmt, "plan": {}}, "look": look}

def test_k2_no_look_kit_is_not_part_of_the_run_and_the_short_is_released(monkeypatch, setting, tmp_path):
    from whatifs import motion as MOT
    monkeypatch.setattr(MOT, "on", lambda: True)
    lk = _look_of(monkeypatch, tmp_path)                                                       # cell LOOK_REFS blank: he filed no reference pictures
    assert lk["status"] == "void" and lk.get("kit") == "no look kit", lk
    lines = []; monkeypatch.setattr(CON, "log", lambda m, *a, **k: lines.append(str(m)))
    gates = _gates_real(monkeypatch, {"short_look"}, ctx_file=_file_ctx(tmp_path, lk))
    row = next(r for r in gates[1]["rows"] if r["feature"] == "short_look")
    assert row["status"] == CON.NA and row["part"] is False and row["evidence"] == CON.LOOK_OFF, row
    fl = next(l for l in lines if l.startswith("contract short_file"))
    n = len(gates[1]["rows"]) - 1
    assert fl == f"contract short_file: {n}/{n} pass; the look check is off: no reference pictures are filed", fl      # only the checks that are part are counted
    from whatifs import shorts2 as SH
    assert SH._not_checked(gates) == ""
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110301"); q = _queued(monkeypatch)
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 3, core.now_utc(), gates=gates); assert q == [("queue", sid), ("short", sid)], q      # released

def test_k2_a_kit_filed_but_unreadable_could_not_look_and_keeps_the_short(monkeypatch, setting, tmp_path):
    from whatifs import motion as MOT, publish as PUB
    monkeypatch.setattr(MOT, "on", lambda: True)
    def gone(*a, **k): raise OSError("drive said 404")
    monkeypatch.setattr(PUB, "drive_download", gone)
    lk = _look_of(monkeypatch, tmp_path, refs=json.dumps([{"name": "his bar", "file": "fileX", "sha": "abc", "keys": ["frame"]}]))
    assert lk["status"] == "void" and "kit" not in lk and "could be read" in lk["why"], lk
    gates = _gates_real(monkeypatch, {"short_look"}, ctx_file=_file_ctx(tmp_path, lk))
    row = next(r for r in gates[1]["rows"] if r["feature"] == "short_look"); assert row["status"] == CON.NA and "part" not in row, row
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110302"); q = _queued(monkeypatch)
    upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 3, core.now_utc(), gates=gates)
    assert q == [] and upd["status"] == "HELD (short_look)" and "the look of its pictures" in _cards8(sid)[0]["text"], (q, upd)

def test_k2_psyche_tags_off_and_an_s3_short_are_released(monkeypatch, setting, tmp_path):
    from whatifs import motion as MOT
    from whatifs.org import shortseat as SEAT
    monkeypatch.setattr(MOT, "on", lambda: True); monkeypatch.setattr(SEAT, "on", lambda: True)
    setting("PSYCHE_TAGS_ON", "FALSE")
    gates = _gates_real(monkeypatch, {"short_psyche"}, ctx_short={"short": {"script": {}, "format": "S1"}})
    assert [(r["status"], r.get("part")) for r in gates[0]["rows"] if r["feature"] == "short_psyche"] == [(CON.NA, False)]
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110303"); q = _queued(monkeypatch)
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 3, core.now_utc(), gates=gates); assert q == [("queue", sid), ("short", sid)], q
    setting("SHORT_SIGHTS_ON", "TRUE")                                                          # S3: one continuous move - its sights and A/B's scenes are no check of it
    real = {"short_sights", "short_story", "short_type", "short_open_move", "short_scenes", "short_bed"}
    sh = {"short": {"script": {"title": "t", "beats": []}, "format": "S3", "units": [{"text": "x", "start": 0, "end": 1}], "plan": {"shots": []}}}
    gates = _gates_real(monkeypatch, real, ctx_short=sh, ctx_file=_file_ctx(tmp_path, None, fmt="S3"))
    assert {r["feature"]: (r["status"], r.get("part")) for x in gates for r in x["rows"] if r["feature"] in real} == {f: (CON.NA, False) for f in real}
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110304"); q = _queued(monkeypatch)
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 3, core.now_utc(), gates=gates); assert q == [("queue", sid), ("short", sid)], q


# ------------------------------------------------------------------ K13 (the face audit's F7): an Approve card of the older code never posts a Short that is not checked
def test_k13_an_old_open_review_of_a_short_that_failed_a_check_is_closed_and_a_tap_on_it_posts_nothing(monkeypatch, setting):
    from whatifs import release as REL, specials as SP, launch as LA, publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(LA, "uploads_open", lambda: True)
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, public=False: ("f13", "u13"))
    went = []; monkeypatch.setattr(REL, "short", lambda sid, path=None, cover_path=None, now=None: went.append(sid) or {"yt_id": "y"})
    st = core.store(); SP.register(); sid = "SH209912110131"
    st.append("Specials", [{"ts": core.iso(), "id": sid, "kind": "short", "title": "t", "status": "FILE_HELD (short_moving)", "made": core.iso(), "file": "drive:f13"}])      # main's record
    st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": "short_moving", "status": "FAIL", "evidence": "3 of 60 half seconds do not move"}])
    aid = NT.send("special_review", "Your new Short waits for your Approve. Watch: https://drive.google.com/file/d/f13/view", [("Approve", f"SPECIAL APPROVE {sid}")],
                  tier="now", episode=sid, default="not posted: it has no check on record", dedupe_key=f"special|{sid}")      # the older code's card: an Approve, no expiry
    said = SP.approve(sid); assert went == [] and "not posted" in said, said                                    # a tap on it posts nothing (the rule asked at release)
    assert SP.ready_sweep() == 0 and went == []
    card = next(r for r in st.rows("Owner_Actions") if r["id"] == aid); assert card["status"] == "ANSWERED" and card["channel"] == "self", card
    held = [r for r in st.rows("Owner_Actions") if r.get("kind") == "special_held" and r.get("episode_id") == sid]
    assert len(held) == 1 and "movement in every second" in held[0]["text"] and "Approve" not in held[0]["text"] and not NT.asks(held[0]), held
    assert next(r for r in st.rows("Specials") if r["id"] == sid)["status"] == "HELD (short_moving)"
    assert "already" in NT.answer(aid, f"SPECIAL APPROVE {sid}") and went == []                               # the closed card: his late tap changes nothing
    assert SP.ready_sweep() == 0 and len([r for r in st.rows("Owner_Actions") if r.get("kind") == "special_held"]) == 1      # once
    st.update("Specials", "id", sid, {"checks": "pass"}); assert str(SP.approve(sid)).startswith("posted") and went == [sid]      # a Short that carries its pass goes out on his tap
