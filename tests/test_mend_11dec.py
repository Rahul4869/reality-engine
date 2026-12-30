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
                             ((_GATES8[0], None), "could not run, so it is not a checked video"),      # JOINB J1 (a71fb44): the gate that could not run, by name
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


# ------------------------------------------------------------------ K11 (his item 623): THE STRANGER'S EYE - one call sees ONLY the finished film; CODE decides
_PREM = "What if the Moon left Earth tonight?"
_TITLE = "The night the Moon left"

def _ans(**k):
    from whatifs import stranger as STRG
    a = STRG.fake_answer(_PREM, _TITLE); a.update(about="A video about the Moon leaving Earth tonight and what the tides do next.")
    for x, v in k.items():
        if x == "clear": a["voice"] = dict(a["voice"], clear=v)
        else: a[x] = v
    return a

def test_k11_code_decides_pass_each_way_to_fail_and_could_not_look(setting):
    from whatifs import stranger as STRG
    setting("SHORT_WATCH_HOLDS", "TRUE")                                                         # 23 Dec 2026: the score holds only once an exam has proven it (tests/test_ow3_watch.py); its bar is judged here
    st, why, line = STRG.verdict(_ans(), _PREM, _TITLE)
    assert (st, why) == ("pass", "") and line == 'A stranger who saw only the film: "A video about the Moon leaving Earth tonight and what the tides do next." - understood at 2 s, would watch again 7/10. The voice fitted.', line      # the join (V6): his line says whether the voice fitted
    for odd, said in ((dict(about="A cat plays the piano in a kitchen."), "it did not say what it is about"),
                      (dict(understood_at_s=8), "it understood the topic only at 8 s (by 5 s)"), (dict(understood_at_s=None), "it never understood the topic"),
                      (dict(mismatch=[2, 4]), "2 scenes do not show what the voice says (at most 1)"), (dict(clear="no"), "the voice is not clear"),
                      (dict(watch=5), "it would watch again only 5/10 (at least 6)")):
        st, why, line = STRG.verdict(_ans(**odd), _PREM, _TITLE)
        assert st == "fail" and said in why and line.endswith(f"It missed: {why}.") and line.startswith("A stranger who saw only the film: "), (odd, why, line)
    assert STRG.verdict(_ans(mismatch=[3]), _PREM, _TITLE)[0] == "pass"                          # one scene off is inside SHORT_MISMATCH_MAX
    for bad in (None, "not json", {}, {"about": ""}, dict(_ans(), voice="fine"), dict(_ans(), watch="many"), dict(_ans(), mismatch="none")):
        assert STRG.verdict(bad, _PREM, _TITLE)[0] == "unread", bad                              # COULD NOT LOOK
    assert STRG.verdict(dict(_ans(), understood_at_s=14, watch=6), _PREM, _TITLE, "long")[0] == "pass" and STRG.verdict(dict(_ans(), understood_at_s=16), _PREM, _TITLE, "long")[1].startswith("it understood the topic only at 16 s (by 15 s)")
    ear = {k: v for k, v in _ans().items() if k not in ("mismatch", "music")}
    assert STRG.verdict(ear, _PREM, _TITLE, "ear")[0] == "pass" and STRG.verdict(ear, _PREM, _TITLE, "ear")[2].startswith("A stranger who heard only the voice: ")

def test_k11_the_row_of_every_short_format_and_what_his_card_says(monkeypatch, setting):
    from whatifs import stranger as STRG
    assert ("short_stranger", "short_file") in [(f[0], f[1]) for f in CON.FEATURES] and ("film_stranger", "final") in [(f[0], f[1]) for f in CON.FEATURES]
    pas = {"status": "pass", "line": STRG.verdict(_ans(), _PREM, _TITLE)[2]}; fai = dict(zip(("status", "why", "line"), STRG.verdict(_ans(understood_at_s=9, watch=3), _PREM, _TITLE)))
    assert CON._stranger({"stranger": pas}) == (CON.PASS, pas["line"]) and CON._stranger({"stranger": fai}) == (CON.FAIL, fai["line"])
    for r in ({"status": "unread", "why": "the stranger's answer could not be read"}, None):
        st, ev = CON._stranger({"stranger": r} if r else {}); assert st == CON.NA and ev.startswith("could not look: ") and getattr(CON._stranger({}), "part", True) is True     # part of the run: it keeps the Short
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110301"); q = _queued(monkeypatch)
    g = _gates8(short_stranger=(CON.PASS, pas["line"])); g[1]["rows"].append({"feature": "short_stranger", "status": CON.PASS, "evidence": pas["line"]})
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=g)
    c = _cards8(sid); assert len(c) == 1 and pas["line"] in c[0]["text"] and "drive.google.com/file/d/f8c" in c[0]["text"], c          # the line on the card that asks his Approve
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110302"); q = _queued(monkeypatch)
    g = _gates8(); g[1]["rows"].append({"feature": "short_stranger", "status": CON.NA, "evidence": "could not look: the stranger's answer could not be read"})
    upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 7, core.now_utc(), gates=g)
    c = _cards8(sid); assert q == [] and upd["status"] == "HELD (short_stranger)" and SP.SHORT_CHECK_WORDS["short_stranger"] in c[0]["text"] and not NT.asks(c[0]), c      # COULD NOT LOOK = kept

def test_k11_the_one_call_is_given_only_a_small_copy_of_the_made_file_with_its_sound_inline(monkeypatch, tmp_path):
    import subprocess
    from whatifs import stranger as STRG, models as M
    src = str(tmp_path / "made.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=30:duration=3", "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
                    "-shortest", "-c:v", "libx264", "-c:a", "aac", src], check=True)
    sent = []; monkeypatch.setattr(STRG, "FAKE", False); monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: sent.append((role, system, prompt, k)) or json.dumps(_ans()))
    from whatifs import governor as G; monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    r = STRG.look(src, _PREM, _TITLE, "SH209912110401", str(tmp_path))
    assert r["status"] == "pass" and r["answer"]["watch"] == 7 and len(sent) == 1, r
    role, system, prompt, k = sent[0]; part = k["parts"][0]["inlineData"]
    assert role == "gem_pro" and part["mimeType"] == "video/mp4" and k["video"][2] == "low" and k["think"] == STRG.THINK
    assert _PREM not in system + prompt and _TITLE not in system + prompt and "Moon" not in system + prompt          # no title, no script, no premise
    small = str(tmp_path / "stranger.mp4"); o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width", "-of", "json", small], capture_output=True, text=True).stdout)
    assert {s["codec_type"] for s in o["streams"]} == {"video", "audio"} and [s["width"] for s in o["streams"] if s["codec_type"] == "video"] == [360]
    import base64, os
    assert base64.b64decode(part["data"]) == open(small, "rb").read() and os.path.getsize(small) < M.INLINE_MAX
    monkeypatch.setattr(M, "INLINE_MAX", 100); sent.clear()
    r = STRG.look(src, _PREM, _TITLE, "SH209912110402", str(tmp_path)); assert sent == [] and r["status"] == "unread", r      # too large to send inline: not sent = COULD NOT LOOK
    monkeypatch.setattr(M, "INLINE_MAX", 20 * 1024 * 1024); monkeypatch.setattr(M, "_gemini", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("503")))
    monkeypatch.setattr(STRG.time, "sleep", lambda s: None)                                                    # REVIEW1 B2 (ii): it looks again after its waits - not slept here
    assert STRG.look(src, _PREM, _TITLE, "SH209912110403", str(tmp_path))["status"] == "unread"                    # a failed call = COULD NOT LOOK (after its 2 more tries: REVIEW1 B2 (ii))

def test_k11_k14_the_cost_of_one_call_from_the_price_cells_and_the_money_door_counts_it():
    from whatifs import stranger as STRG, costguard as CG, direction as DIR      # RULES 15 (V1): the direction heads his question and is priced
    u = core.S("USD_INR", float); pin, pout = core.S("PRICE_GEM_PRO_IN", float), core.S("PRICE_GEM_PRO_OUT", float)
    for s in (30, 55, 90): assert STRG.inr(s) == round(((s * 100 + STRG.IN_TOK + DIR.tokens()) * pin + (STRG.ANSWER + core.S("STRANGER_PLAN_THINK_TOK", int)) * pout) / 1e6 * u, 2)      # REVIEW1 B1a: the plan prices the answer room and the planned thinking (was STRG.OUT_TOK, which is now the room the call carries)
    assert (STRG.inr(30), STRG.inr(55), STRG.inr(90), STRG.inr(30, picture=False), STRG.inr(55, picture=False)) == (4.45, 5.04, 5.86, 3.95, 4.13)      # RULES 15 (V1): with the picture his question carries the direction, 3 paise; JOB 34 Z2 (E4: a dollar is Rs 117; each counts more): it was (3.74, 4.24, 4.93, 3.34, 3.5) at the cells of 11 Dec (Rs 99 a dollar, 2 / 12 a million)
    L = {l["key"]: l for l in CG.lines("short", fmt="S1")}; sec = CG.short_shots("S1")[3]
    assert L["stranger"]["inr"] == STRG.inr(sec) and L["stranger_ear"]["inr"] == STRG.inr(sec, picture=False)
    assert {l["key"]: l["inr"] for l in CG.lines("long")}["stranger"] == STRG.inr(90)


# ------------------------------------------------------------------ K11b: the same eye on a long video's opening - his silence never posts a miss
def test_k11_the_new_module_names_no_retired_concept_so_the_long_videos_script_gate_passes():
    """FOUND in the wide run: 'K11' in whatifs/stranger.py's module docstring is a retired kernel-rule number to the docs_current check of the
    long video's script gate - every long video was held at its script. The module now names no retired concept."""
    from whatifs import truth as T
    assert [h for h in T.scan() if h["file"] == "whatifs/stranger.py"] == []
    mine = ("stranger", "STRANGER_", "GET_IT_BY_S", "WATCH_MIN", "MISMATCH_MAX", "LONG_STRANGER_S")
    assert [x for x in T.issues(runtime=True) if any(m in str(x) for m in mine)] == []            # one-line module docstring; every new cell read by a call

def test_k11b_his_silence_never_posts_a_long_video_the_stranger_did_not_pass(monkeypatch):
    from whatifs import stranger as STRG, episode as EP
    import inspect
    st = core.store(); ep = "EP209912110931"
    st.append("Episodes", [{"episode_id": ep, "status": "AWAITING_APPROVAL", "title": "t", "yt_id": "y931"}])
    for status, ev in ((CON.NA, "could not look: the stranger's answer could not be read"), (CON.FAIL, 'A stranger who saw only the opening: "x" - never understood, would keep watching 3/10. It missed: it never understood the topic.')):
        st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": ep, "stage": "final", "feature": "film_stranger", "status": status, "evidence": ev}])
        ok, why = CON.clear_to_post(ep); assert not ok and why.startswith("the stranger's eye did not pass it: ") and ev[:40] in why, why
    st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": ep, "stage": "final", "feature": "film_stranger", "status": CON.PASS, "evidence": "A stranger ..."}])
    assert "stranger" not in CON.clear_to_post(ep)[1]
    st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": ep, "stage": "final", "feature": "film_stranger", "status": CON.FAIL, "evidence": "A stranger ... It missed: x."}])
    assert not CON.clear_to_post(ep)[0] and "stranger" not in CON.clear_to_post(ep, his=True)[1]                              # his Approve on the silence row: his word over the eye
    assert "clear_to_post(parts[1], his=True)" in inspect.getsource(CON._answer)
    s, ev = CON.p_film_stranger({}); assert s == CON.NA and getattr(CON.p_film_stranger({}), "part", True) is False and ev.startswith("not asked")      # never asked = not part of the run
    assert STRG.long_card({"stranger": {"status": "pass", "line": "x"}}) == ""
    c = STRG.long_card({"stranger": {"status": "fail", "line": "A stranger who saw only the opening: \"y\" - understood at 20 s, would keep watching 4/10. It missed: z."}})
    assert c.startswith("A stranger who saw only the opening") and "Approve posts it, Hold keeps it private. If you do nothing: it is not posted, and the next long video takes its place this month." in c      # REVIEW1 B2 (i): was "Your silence does not post it: ..." - on his silence it is now dropped, and the card says so
    assert "could not look at its opening (it did not run)" in STRG.long_card({})
    src = inspect.getsource(EP._finish)
    assert 'if [f for f, _ in g["failed"] if f != STRG.KEY_LONG]:' in src and "if _sg: rev = True" in src and src.index("cctx[\"stranger\"] = _stranger_look(") < src.index('g = ORG.work("D8", "final_gate"')      # REVIEW1 B4: was STRG.look( under `if not pre["failed"]` - now the floor's condition and the verdict kept by the master's hash


# ------------------------------------------------------------------ K14 the ear test, K15 the three hand-overs - through a whole fake Short
def _bench2(*premises):
    core.store().append("Premise_Bench", [{"bench_id": f"BK{i}", "premise": p, "status": "READY", "combined": 9 - i, "added": core.iso()} for i, p in enumerate(premises)])

def _made_short(monkeypatch, setting, hear, ep, gate_holds_second=False):
    from whatifs import shorts2 as SH, stranger as STRG, models as M, contract as CON_, publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(STRG, "hear", lambda wav, premise, title, e: dict(hear, heard=wav))
    subs = []; rv = SH.voice; monkeypatch.setattr(SH, "voice", lambda sc, e, wd, sub="voice": subs.append(sub) or rv(sc, e, wd, sub))
    asks = []; ra = M.ask
    def ask(role, system, prompt, **k):
        out = ra(role, system, prompt, **k)
        if "WHAT A STRANGER UNDERSTOOD" in str(prompt) and isinstance(out, dict): out = dict(out, title="Heard again: " + str(out.get("title")))
        asks.append((role, str(prompt), k.get("fake_key"), out)); return out
    monkeypatch.setattr(M, "ask", ask)
    real = CON_.run; n = []
    def run_(stage, ctx, e, **k):
        if stage != "short" or (ctx.get("short") or {}).get("text_only"): return real(stage, ctx, e, **k)      # T10 (job 26): the free text checks before a voice are not the gate's run
        n.append(1)
        if gate_holds_second and len(n) == 2: return {"ok": False, "failed": [("short_plain", "too hard on one listen")], "rows": []}
        return real(stage, ctx, e, **k)
    monkeypatch.setattr(CON_, "run", run_)
    r = SH.run(force=True, publish=False, episode_id=ep)
    row = next(x for x in core.store().rows("Specials") if x["id"] == ep)
    return r, row, subs, asks

_MISS = {"status": "fail", "why": "it understood the topic only at 9 s (by 5 s)", "line": "x",
         "answer": {"about": "Something about the sky.", "understood_at_s": 9, "watch": 4, "watch_why": "I lost the thread", "voice": {"clear": "yes", "person": "yes", "same_tone": "yes", "why": "flat"}}}

def test_k14_a_pass_and_a_call_that_could_not_hear_go_on_and_k15_the_bench_and_the_tags(monkeypatch, setting):
    from whatifs import premise as PRM, brain as BR
    setting("PREMISE_BENCH_ON", "TRUE"); setting("PREMISE_BENCH_MIN", "2"); setting("PSYCHE_TAGS_ON", "TRUE")
    _bench2("What if the Moon left Earth tonight?", "What if every ocean froze at noon?")
    tried = []; monkeypatch.setattr(PRM, "_bench_make", lambda want, episode=None: tried.append(want) or None)
    assert PRM.refill_bench() == 0 and tried == []                                              # two READY rows: at the floor, no refill
    tags = []; rt = BR.tag; monkeypatch.setattr(BR, "tag", lambda *a, **k: tags.append(k.get("drives")) or rt(*a, **k))
    for i, hear in enumerate(({"status": "pass", "why": "", "line": "", "answer": {"about": "a"}}, {"status": "unread", "why": "the stranger's answer could not be read", "line": "", "answer": None})):
        r, row, subs, asks = _made_short(monkeypatch, setting, hear, f"SH20991211050{i}")
        assert r["ok"] and subs == ["voice"] and not [a for a in asks if "WHAT A STRANGER UNDERSTOOD" in a[1]], (subs, r)       # no rewrite: the making goes on
        assert json.loads(row["stranger"])["ear"]["status"] == hear["status"]                                              # every answer on the Short's record
    used = [b for b in core.store().rows("Premise_Bench") if b.get("status") == "USED"]
    assert len(used) == 2 and {b["episode_id"] for b in used} == {"SH209912110500", "SH209912110501"}, used                 # K15a: marked used when MADE
    _bench2("What if the Sun went dark for a minute?")
    assert PRM.refill_bench() == 0 and tried == [core.S("PREMISE_BENCH_TARGET", int) - 1]                                     # one READY row now: the refill fires
    assert tags and all(isinstance(t, dict) and t for t in tags), tags                                                     # K15c: the psyche tags reach the brain

def test_k14_a_miss_is_rewritten_once_from_the_strangers_own_words_and_the_rewrite_is_made(monkeypatch, setting):
    _bench2("What if the Moon left Earth tonight?")
    r, row, subs, asks = _made_short(monkeypatch, setting, _MISS, "SH209912110510")
    ear = [a for a in asks if "WHAT A STRANGER UNDERSTOOD" in a[1]]
    assert r["ok"] and subs == ["voice", "voice_ear"] and len(ear) == 1 and ear[0][0] == "short_writer", (subs, len(ear))
    assert '"Something about the sky."' in ear[0][1] and "understood at 9 s" in ear[0][1] and "I lost the thread" in ear[0][1] and "WHAT IT MISSED: it understood the topic only at 9 s (by 5 s)." in ear[0][1]
    assert row["title"].startswith("Heard again: ") and json.loads(row["stranger"])["ear"]["status"] == "fail", row["title"]          # the rewrite is the Short that was made

def test_k14_a_rewrite_the_gate_holds_leaves_the_passing_first_version_made(monkeypatch, setting):
    _bench2("What if the Moon left Earth tonight?")
    r, row, subs, asks = _made_short(monkeypatch, setting, _MISS, "SH209912110520", gate_holds_second=True)
    assert r["ok"] and subs == ["voice", "voice_ear"] and len([a for a in asks if "WHAT A STRANGER UNDERSTOOD" in a[1]]) == 1
    assert not row["title"].startswith("Heard again: ") and not str(row["status"]).startswith("HELD (short_plain"), row           # the first version, made
    newest = {}
    for x in core.store().rows("Feature_Ledger"):
        if x.get("episode_id") == "SH209912110520" and x.get("stage") == "short": newest[x["feature"]] = x["status"]
    assert newest and CON.FAIL not in newest.values(), newest                                                                       # the ledger's newest rows are the made version's

def test_k15b_the_judges_weakest_point_of_the_winner_reaches_the_one_fix_when_code_found_nothing(monkeypatch):
    from whatifs import shorts2 as SH, room2 as R2, models as M
    from whatifs.org import shortseat as SEAT
    monkeypatch.setattr(R2, "jury", lambda texts, rubric, ctx, ep, kind: (0, {"scores": [1.0] * len(texts), "notes": {0: ["the payoff comes too late"], 1: ["a loser's note"]}}))
    monkeypatch.setattr(SEAT, "script_issues", lambda sc, fmt, hist: [])
    asks = []; ra = M.ask; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asks.append((str(prompt), k.get("fake_key"))) or ra(role, system, prompt, **k))
    SH.write({"premise": "What if the Moon left Earth tonight?", "origin": "bench"}, "S1", "question", "SH209912110601", [])
    fix = [p for p, key in asks if key == "short_fix"]
    assert len(fix) == 1 and "THE BLIND JUDGES FOUND THIS WEAKEST IN IT - mend it too:\n- the payoff comes too late" in fix[0] and "a loser's note" not in fix[0], fix


# ------------------------------------------------------------------ K3: a kept Short costs him no Short (HELD_WAIT_H=24, SHORT_STOP_AFTER=3, SHORT_STOP_WAIT_H=72)
def _kept_rows(now, *spec):
    import datetime as dt
    core.store().append("Specials", [{"ts": (now - dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ"), "id": sid, "kind": "short", "status": status, "made": core.iso(),
                                      "file": f"drive:f{sid[-3:]}"} for sid, h, status in spec])

def _rp_on(setting):
    for k in ("REPAIR_LOOP_ON", "ORG_ON", "PALACE_ON"): setting(k, "TRUE")
    setting("SPLIT_ON", "FALSE")

def test_k3_a_kept_short_is_not_counted_and_waits_held_wait_h_as_a_held_one(monkeypatch, setting):
    from whatifs import shorts2 as SH
    _rp_on(setting); now = core.now_utc()
    _kept_rows(now, ("SH209912110701", 2, "HELD (short_look)"))
    ok, why = SH.cadence(now); assert not ok and why.startswith("a Short was held or failed 2 hours ago"), why      # before: "the last Short is 2 hours old" - it counted as made
    assert SH.cadence(now + __import__("datetime").timedelta(hours=25))[0] and SH.made_this_month(now) == 0
    _kept_rows(now, ("SH209912110702", 1, "FILE_HELD (short_moving)")); assert SH.made_this_month(now) == 0
    setting("SHORTS_WEEKLY_CAP", "1"); from whatifs import ladder as LAD
    monkeypatch.setattr(LAD, "open_orders", lambda: [{"video_key": "SHW1", "plan": ""}]); monkeypatch.setattr(SH, "_order_premise", lambda q: "a new topic")
    assert SH.order_due(now) == {"video_key": "SHW1", "plan": ""}                                            # the weekly cap counts no kept Short
    import inspect; src = inspect.getsource(SH.run)
    assert src.index("elif publish: rec.update(_hand_over(") < src.index("LAD.order_done(topic[\"follow_of\"], ep, now, kept=") and "made and kept" not in src.split("LAD.order_done(topic[\"follow_of\"], ep, now, kept=")[0].split("elif publish: rec.update(_hand_over(")[1]      # (a); LIST D (D4): a kept follow-up closes its order (tests/test_partb_d_reorder.py)

def test_k3_the_stop_after_three_kept_shorts_sends_one_card_and_either_answer_clears_it(monkeypatch, setting):
    import datetime as dt
    from whatifs import shorts2 as SH, specials as SP
    _rp_on(setting); SP.register(); now = core.now_utc(); posted = []
    monkeypatch.setattr(SP, "approve", lambda sid, replace=False, kept=False: posted.append((sid, kept)) or f"posted {sid}")
    for run, answer in ((("SH209912110711", "SH209912110712", "SH209912110713"), "KEEP"), (("SH209912110721", "SH209912110722", "SH209912110723"), "POST")):
        _kept_rows(now, (run[0], 30, "HELD (short_stranger)"), (run[1], 29, "FILE_HELD (short_moving)"), (run[2], 28, "HELD (short_look, short_stranger)"))
        from whatifs import release as REL          # DUET 20 (3): a judgement's FAIL carries the judge's own first words (pin moved BY DESIGN)
        core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": run[2], "stage": "short_file", "feature": f, "status": "FAIL", "evidence": dict(REL.JUDGED_SAYS)[f] + "x"} for f in ("short_look", "short_stranger")])      # REVIEW1 S3: Post it only for judgements that ran and said FAIL
        for _ in range(2):
            ok, why = SH.cadence(now); assert not ok and why.startswith("3 Shorts in a row were held or crashed: the next try waits 72 hours"), why
        c = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "shorts_kept" and r.get("status") not in ("ANSWERED",)]
        assert len(c) == 1 and c[0]["text"].startswith("Shorts are being kept: 3 of the last 3 Shorts were made and kept") and c[0].get("expires_at"), c      # ONE card, once; REVIEW1 S11 (a pin moved BY DESIGN): its clock is the stop's wait (was: no clock - it never left his list)
        assert SP.SHORT_CHECK_WORDS["short_look"] in c[0]["text"] and f"Watch: https://drive.google.com/file/d/f{run[2][-3:]}/view" in c[0]["text"]
        assert [b[0] for b in json.loads(c[0]["buttons"])] == ["Post it", "Keep it"] and NT.name("shorts_kept") == "Shorts are being kept"
        NT.answer(c[0]["id"], f"SHORTS KEPT {answer} {run[2]}")
        core.store().update("Owner_Actions", "id", c[0]["id"], {"answered_at": core.iso(now)})              # he answers at this run's hour (the second run lies 40 h ahead of the clock)
        ok, why = SH.cadence(now + dt.timedelta(minutes=1)); assert ok, why                                   # either answer clears the stop
        now = now + dt.timedelta(hours=40)                                                                  # the next run comes after his answer
    assert posted == [("SH209912110723", True)], posted                                                      # Post it: the existing approve path, his word over the check

def test_k3_a_breaker_card_closed_by_itself_is_no_answer_of_his_and_never_clears_the_stop():
    """DUET dash 23 (mend 3): whatifs/settle.py closes a shorts_kept card BY ITSELF (ANSWERED, channel "self", "closed by itself: ...") when its Short
    goes public or is dropped; _breaker_said read every ANSWERED card of the run as his answer, so that close cleared the Shorts stop without his word.
    MENDED: a self-closed card is no answer; the same card answered by his tap (channel "dash") still is."""
    import datetime as dt
    from whatifs import shorts2 as SH, settle as SE
    now = core.now_utc(); run = ("SH209912140101", "SH209912140102", "SH209912140103")
    _kept_rows(now, (run[0], 30, "HELD (short_stranger)"), (run[1], 29, "FILE_HELD (short_moving)"), (run[2], 28, "HELD (short_look)"))
    run_rows = [(core.parse_iso(r["ts"]), r) for r in core.store().rows("Specials") if r.get("id") in run]; at = core.iso(now - dt.timedelta(hours=1))
    core.store().append("Owner_Actions", [{"id": "OA_K3_SELF", "created": core.iso(now - dt.timedelta(hours=27)), "kind": SH.BREAKER, "episode_id": run[2], "dedupe_key": f"{SH.BREAKER}|{run[2]}",
                                           "status": "ANSWERED", "answered_at": at, "answer": SE.PREFIX + "the video is public", "channel": "self"}])
    assert len(run_rows) == 3 and SH._breaker_said(run_rows) is None                                          # closed by itself: the stop stands
    core.store().update("Owner_Actions", "id", "OA_K3_SELF", {"channel": ""}); assert SH._breaker_said(run_rows) is None      # no channel, the self-closed words: still not his
    core.store().update("Owner_Actions", "id", "OA_K3_SELF", {"channel": "dash", "answer": f"SHORTS KEPT KEEP {run[2]}"})
    assert SH._breaker_said(run_rows) == core.parse_iso(at)                                                   # his tap on the same card: its time, as before


# ------------------------------------------------------------------ K12 (his item 625): a Merge card lives exactly as long as its pull request is open
def _merge_cards(monkeypatch, setting, *prs, kind="feature"):
    from whatifs import builds as BD
    setting("AUTO_MERGE_TWEAKS_ON", "TRUE"); setting("NOTIFY_NOW_MAX_PER_DAY", "99")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)                                        # every card delivered (OPEN), none queued by the hour
    return {n: BD.build_ready(n, kind) for n in prs}

def _card(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)

def test_k12_each_tick_closes_the_card_of_a_pull_request_merged_or_closed_on_github_and_keeps_open_and_unread(monkeypatch, setting):
    from whatifs import builds as BD
    ids = _merge_cards(monkeypatch, setting, "1", "10", "12", "13", "19")
    def state(n):
        if n == "13": raise RuntimeError("GitHub 502")
        return {"merged": n == "1", "state": {"1": "closed", "10": "closed"}.get(n, "open"), "checks": "green"}
    asked = []; monkeypatch.setattr(BD, "pr_state", lambda n: asked.append(n) or state(n))
    assert BD.sweep() == 2 and sorted(asked) == ["1", "10", "12", "13", "19"]                                  # one GitHub read a card
    assert (_card(ids["1"])["status"], _card(ids["1"])["answer"]) == ("ANSWERED", "merged on GitHub") and _card(ids["10"])["answer"] == "closed on GitHub"
    assert all(_card(ids[n])["status"] == "OPEN" for n in ("12", "13", "19"))                                  # open: it stays; unread: it stays (could not look)
    import inspect
    from whatifs import manage as MG, dash as DS
    assert inspect.getsource(MG).count("from whatifs import builds as BDS; BDS.sweep()") == 2 and 'return BD.tap(parts[1], head, "dash")' in inspect.getsource(DS)

def test_k12_a_merge_tap_closes_its_card_only_when_the_merge_happened_and_never_another_number(monkeypatch, setting):
    from whatifs import builds as BD
    BD.ensure_registered(); ids = _merge_cards(monkeypatch, setting, "1", "10", "11")
    res = {"1": (True, "merged #1"), "10": (False, "#10 not merged: checks are pending"), "11": (False, "#11 not merged: GitHub said 405 not mergeable")}
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="owner": res[n])
    assert BD.tap("1", "MERGE", "dash") == (True, "merged #1")
    assert _card(ids["1"])["status"] == "ANSWERED" and _card(ids["10"])["status"] == "OPEN" and _card(ids["11"])["status"] == "OPEN"      # #1 never closes #10 to #19
    ok, msg = BD.tap("10", "MERGE", "dash"); c = _card(ids["10"])
    assert not ok and "its checks are still running" in msg and c["status"] == "OPEN" and c["text"].endswith("Not merged yet: its checks are still running."), (msg, c)
    e11 = _card(ids["11"])["expires_at"]; said = NT.answer(ids["11"], "MERGE #11"); c = _card(ids["11"])                                             # the tap on WhatsApp: open again with GitHub's reason
    assert c["status"] == "OPEN" and c["text"].endswith("Not merged yet: GitHub refused it (405 not mergeable).") and "not merged" in said, (said, c)
    assert c["expires_at"] == e11 and e11, c                                                                  # its clock as it was

def test_k12_a_default_never_says_ran_by_default_for_a_refused_merge_and_never_expires_while_open(monkeypatch, setting):
    from whatifs import builds as BD
    BD.ensure_registered(); tw = _merge_cards(monkeypatch, setting, "21", kind="tweak")["21"]; ft = _merge_cards(monkeypatch, setting, "22", "23")
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="owner": (False, f"#{n} not merged: checks are red"))
    monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": n == "23", "state": "closed" if n == "23" else "open", "checks": "red"})
    NT.expire_defaults(now=_later(25))                                                                       # DASH1 L: a running pipeline ticks through the days - the tweak's 24 h end at its own tick
    NT.expire_defaults(now=_later(24 * 8))                                                                   # (a card 48 h past its end with no tick between is one the pause left: it never runs by itself)
    c = _card(tw)
    assert c["status"] == "OPEN" and c["text"].endswith("Not merged yet: a check failed.") and c["expires_at"], c          # tried again in 24 h, never "ran by default"
    c = _card(ft["22"]); assert c["status"] == "OPEN" and c["expires_at"] and BD._left_h(c) > 0, c            # open on GitHub: it waits - TO2 (a pin moved BY DESIGN): until its 7 days from the card end, then the change and the card close (tests/test_partb_to.py)
    c = _card(ft["23"]); assert c["status"] == "DEFAULTED" and c["answer"] == "merged on GitHub", c


# ------------------------------------------------------------------ K4: the one rewrite of a format B Short kept its bar and its series? (it did not)
def test_k4_a_rewrite_of_a_format_b_short_keeps_its_bar_and_its_series(monkeypatch):
    """FOUND: the one fix showed the writer title, promise, beats, payoff, subject, verdict - never `series` or `bar` - and kept its answer whole: a
    writer that rewrites what it was shown dropped format B's bar and series (valid() asks only the shape), and the series check then held the Short."""
    from whatifs import shorts2 as SH, models as M
    from whatifs.org import shortseat as SEAT
    monkeypatch.setattr(SEAT, "script_issues", lambda sc, fmt, hist: [] if sc.get("echo") else ["the second line is too long for one breath"])
    ra = M.ask
    def ask(role, system, prompt, **k):
        if k.get("fake_key") == "short_fix": return dict(json.loads(str(prompt).split("The Short:\n", 1)[1]), echo=1)      # a writer that rewrites exactly what it was shown
        return ra(role, system, prompt, **k)
    monkeypatch.setattr(M, "ask", ask)
    sc = SH.write({"premise": "What if you woke up on Mars?", "origin": "bench"}, "B", "question", "SH209912110801", [])
    assert sc.get("echo") == 1 and sc["_write"]["fixed"] == 1, sc.get("_write")                              # the fix was taken
    assert str(sc.get("bar") or "").strip() and str(sc.get("series") or "").lower().startswith("your"), {k: sc.get(k) for k in ("bar", "series", "title")}


# ------------------------------------------------------------------ K6: format A and B never need SHORT_SIGHTS_ON for their moving stills
def test_k6_a_scenes_short_buys_the_same_clips_and_costs_the_same_with_the_sights_lever_false_or_true(monkeypatch, setting, tmp_path):
    from whatifs import shorts2 as SH, costguard as CG
    from whatifs.org import shortseat as SEAT
    from whatifs import governor as G
    monkeypatch.setattr(G, "short_clip_s_max", lambda now=None: core.S("SHORT_CLIP_S_MAX", float))      # JOINB (34adf3c, the desk's ruling: seconds, never the count): the month's bridge held still - here the lever alone moves
    out = {}
    for fmt in ("A", "B"):
        sc = SH.write({"premise": "What if you woke up on Mars?", "origin": "bench"}, fmt, "question", f"SH20991211090{len(out)}", [])
        v = SH.voice(sc, f"SH20991211090{len(out)}", str(tmp_path))
        for lever in ("FALSE", "TRUE"):
            setting("SHORT_SIGHTS_ON", lever)
            pl = SEAT.shape(SH.plan(sc, v["timeline"], fmt), sc, fmt)
            paid = [s for s in pl["shots"] if s.get("src") != "loop" and s.get("type") != "still"]
            out[(fmt, lever)] = (len(paid), CG.total(CG.lines("short", fmt=fmt, shots=pl["shots"], seconds=pl.get("seconds"))), [x for x in pl.get("seat") or [] if "animated" in x])
    for fmt in ("A", "B"):
        assert out[(fmt, "FALSE")] == out[(fmt, "TRUE")] and out[(fmt, "FALSE")][2] == [], out                    # no still was made a paid clip with the lever FALSE


# ------------------------------------------------------------------ K7: the voice trial only after a Short was really made, never in a pause, through the money door
def test_k7_the_voice_trial_waits_in_a_pause_and_when_the_money_door_refuses_and_runs_only_after_a_made_short(monkeypatch, setting):
    import inspect
    from whatifs import voice_trial as VL, governor as G, cli as CLI, tts_gemini as TG
    setting("VOICE_TRIAL_ON", "TRUE"); setting("VOICE_TRIAL_AT", ""); made = []
    monkeypatch.setattr(VL, "_trial", lambda row: made.append(1) or {"voices": 3})      # the join (K12 V5): the trial voices the newest MADE Short's lines
    core.store().append("Specials", [{"ts": "2099-12-11T09:00:00Z", "id": "SH209912110900", "kind": "short", "status": "AWAITING_APPROVAL", "made": "2099-12-11T09:00:00Z",
                                      "script": "In ten seconds the Moon touches the sea.\nYou feel the floor tilt under you.\nThe tide never comes back."}])
    setting("PAUSED", "TRUE"); assert VL.trial() == {} and made == [] and not core.S("VOICE_TRIAL_AT")             # a pause: nothing paid, nothing stamped
    setting("PAUSED", "FALSE"); asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: asked.append(est) or (False, "the 90% guard"))
    assert VL.trial() == {} and made == [] and not core.S("VOICE_TRIAL_AT") and asked and asked[0] > 0, asked      # the money door refused: it waits
    sec = len(" ".join(VL._lines(VL._newest())).split()) / core.S("WPM_ESTIMATE", float) * 60.0      # the join (K12 V5): three takes of that Short's lines, the 2nd on the Pro voice model
    assert asked[0] == round(2 * TG.est_inr(sec) + TG.est_inr(sec, "pro-tts"), 2) and asked[0] > round(3 * TG.est_inr(sec), 2), asked
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok"))
    assert VL.trial() == {"voices": 3} and made == [1] and core.S("VOICE_TRIAL_AT")
    assert 'if out_s.get("ok") and str(out_s.get("made") or "").strip(): VL.trial(short=out_s)' in inspect.getsource(CLI)          # only in a job that really made a Short


# ------------------------------------------------------------------ K5: every card about a made film says "Watch: <link>", whole, outside the three lines
def test_k5_a_card_about_a_made_film_shows_its_watch_link_whole_on_the_phone_in_the_mail_and_on_the_dashboard(setting):
    from whatifs import dash as D
    setting("PHONE_SHAPE_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")
    link = "https://drive.google.com/file/d/f8cWATCH/view"
    long = ("Your new Short is kept, not posted - its pictures could not be checked. " * 5) + f"Nothing for you to do. Watch it: {link}"
    aid = NT.send("special_held", long, [], episode="SH209912111001", tier="week"); row = _card(aid)
    ph = NT.phone(row); lines = ph.split("\n")
    assert f"Watch: {link}" in lines and len([x for x in lines[1:] if not x.startswith("Watch: ")]) <= NT.PHONE_LINES, ph      # its own line, never one of the three
    assert f"<br>Watch: <a href='{link}'>{link}</a>" in NT._email_body(row), NT._email_body(row)
    assert D._text(row).endswith(f" Watch: {link}") and D._text(row).count(link) == 1, D._text(row)
    plain = NT.send("special_held", "A card with no film.", [], episode="SH209912111002", tier="week")
    assert "Watch" not in NT.phone(_card(plain)) and "Watch" not in D._text(_card(plain))


# ------------------------------------------------------------------ K8: three small ones (review 10, 11, 12)
def test_k8_the_ab_card_only_for_a_long_video_of_the_last_14_days_and_at_most_two_on_its_first_tick(setting):
    import datetime as dt
    from whatifs import packaging as PK
    setting("NATIVE_TEST_REMINDER_ON", "TRUE"); st = core.store(); now = core.now_utc()
    for ep, days in (("EPK8A", 1), ("EPK8B", 3), ("EPK8C", 6), ("EPK8OLD", 20)):
        st.append("Episodes", [{"episode_id": ep, "yt_id": f"v{ep}", "slot_et": (now - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"), "status": "LIVE", "title": ep}])      # REVIEW1 A3: a public status (was "PUBLISHED", none a long video takes)
        st.append("Packaging_Tests", [{"episode_id": ep, "yt_id": f"v{ep}", "variant": k, "title": f"T {k}", "thumb_file": ""} for k in "AB"])
    told = lambda: [r["episode_id"] for r in st.rows("Owner_Actions") if r.get("kind") == "ab_ready"]
    assert PK.ab_ready(now) == 2 and told() == ["EPK8A", "EPK8B"]                                       # its first tick: the two newest
    assert PK.ab_ready(now) == 1 and told() == ["EPK8A", "EPK8B", "EPK8C"] and PK.ab_ready(now) == 0     # then the one left in 14 days; never the 20-day-old one

def test_k8_no_title_card_for_a_short_that_is_only_made_or_kept(setting):
    from whatifs import packaging as PK, specials as SP
    from tests.test_job4b_face import _made_short as made
    setting("SHORT_TITLE_PICK_ON", "TRUE"); st = core.store(); now = core.now_utc()
    for sid, status in (("SH209912111011", "MADE"), ("SH209912111012", SP.kept_status("not every gate ran")), ("SH209912111013", "QUEUED")): made(sid, status=status)
    PK.short_title_ready(now)
    assert [r["episode_id"] for r in st.rows("Owner_Actions") if r.get("kind") == "short_title"] == ["SH209912111013"]

def test_k8_a_viewers_comment_is_escaped_in_the_mail_on_both_paths(setting):
    from whatifs import community as CM
    setting("TWO_SCREENS_ON", "TRUE"); st = core.store(); setting("COMMENT_REPLY_ASK_ON", "TRUE")      # REVIEW1 A1: the ask ships OFF; its escaping is tested with it on
    for k, phone in enumerate(("TRUE", "FALSE")):
        setting("PHONE_SHAPE_ON", phone)
        st.append("Comment_Queue", [{"episode_id": f"EPK8M{k}", "comment_id": f"c{k}", "text": "<img src=x onerror=alert(1)> <b>wow</b> & more", "draft": "Thanks!", "status": "QUEUED"}])
        assert CM.reply_ready({"episode_id": f"EPK8M{k}"}) == 1
        row = next(r for r in st.rows("Owner_Actions") if r.get("kind") == "comment_reply" and r.get("episode_id") == f"EPK8M{k}")
        body = NT._email_body(row)
        assert "<img" not in body and "<b>" not in body and "& more" not in body and "&amp; more" in body, (phone, body)


# ------------------------------------------------------------------ K9: the three shipped switches are run by something inside the suite
def test_k9_a_short_is_made_told_and_its_memo_waits_with_the_three_cells_as_shipped(monkeypatch, setting):
    """tests/conftest.py switches SHORT_SIGHTS_ON, PHONE_SHAPE_ON and OWNER_ACT_ONLY_ON off for the older tests. Here all three are the shipped value
    (core.DEFAULTS, not a typed TRUE), with the shipped clip and motion cells: an S1 Short is made with a sight a sentence and passes every gate, its
    card reads on a phone, and a late department memo stays below him while no long video is in the making. (Outside the suite: the rehearsal and
    tests/test_patch2_shipped_s1..s5 run in a fresh process with no conftest cell.)"""
    import inspect
    from tests.conftest import OLD_CLIPS, OLD_MOTION, OLD_SIGHTS, OLD_FACE, OLD_JOB2B
    from tests.test_v12_org import problem, H
    from whatifs import shorts2 as SH, publish as PUB, formats as FMT
    from whatifs.org import memos as MEM
    import tools.rehearsal as RH, tools.sweep as SW
    three = ("SHORT_SIGHTS_ON", "PHONE_SHAPE_ON", "OWNER_ACT_ONLY_ON")
    for k in list(OLD_CLIPS) + list(OLD_MOTION) + list(OLD_SIGHTS) + list(OLD_FACE) + list(OLD_JOB2B): setting(k, core.DEFAULTS[k][0])
    setting("MONTH_CAP_OVERRIDES", "")
    assert all(core.S(k, bool) for k in three) and not any(k in SW.TEST_SETTINGS or f'"{k}"' in inspect.getsource(RH) for k in three)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(FMT, "short_pick", lambda ep, hist, premise="": "S1"); _bench2("What if the Moon left Earth tonight?")
    r = SH.run(force=True, publish=True, episode_id="SH209912111101")
    led = {x["feature"]: x["status"] for x in core.store().rows("Feature_Ledger") if x.get("episode_id") == "SH209912111101"}
    assert r.get("ok") and led.get("short_sights") == "PASS" and led.get("short_first") == "PASS" and led.get("short_stranger") == "PASS", led
    cards = [x for x in core.store().rows("Owner_Actions") if x.get("episode_id") == "SH209912111101"]
    assert cards, "no card was sent about the made Short"
    for row in cards:
        body = [l for l in NT.phone(row).split("\n")[1:] if not l.startswith("Watch: ")]
        assert len(body) <= NT.PHONE_LINES, NT.phone(row)
    # REVIEW1 B12 (review 1 area 4 no. 3): NT.phone never reads PHONE_SHAPE_ON, and the switch acts only with TWO_SCREENS_ON (notify.phone_on), which
    # the suite's conftest turns off - so the lines above held whatever the switch said. As shipped (both ON) what the switch changes is asserted:
    # the e-mail is the phone shape (at most PHONE_LINES lines, the film's link on its own line) and a technical note never reaches him; the
    # switch alone OFF, the e-mail carries every word and the note is sent.
    setting("TWO_SCREENS_ON", "TRUE"); assert NT.phone_on()
    five = {"id": "B12", "kind": "ab_ready", "buttons": "[]", "text": "One is said. Two is said. Three is said. Four is said. Five is said. Watch: https://youtu.be/b12x"}
    on = NT._email_body(five)
    assert "Four is said" not in on and "(whole text: your dashboard)" in on and "<br>Watch: <a href='https://youtu.be/b12x'>" in on, on
    for row in cards:
        words = NT._email_body(row).split("</p>")[0][3:].split("<br>")
        assert len([w for w in words if not w.startswith("Watch: ")]) <= NT.PHONE_LINES, words
    n0 = len(core.store().rows("Owner_Actions"))
    assert NT.send("card_rule", "A rule of the cards changed: the desk reads it in the log.") == "" and len(core.store().rows("Owner_Actions")) == n0
    setting("PHONE_SHAPE_ON", "FALSE"); assert not NT.phone_on()                                       # the switch alone, off: the shape and the suppression go
    assert "Four is said" in NT._email_body(five) and "whole text" not in NT._email_body(five), NT._email_body(five)
    assert NT.send("card_rule", "A rule of the cards changed: the desk reads it in the log.") and len(core.store().rows("Owner_Actions")) == n0 + 1
    setting("PHONE_SHAPE_ON", "TRUE"); setting("TWO_SCREENS_ON", "FALSE")                               # the memo below runs as before
    t0 = core.now_utc(); mid = MEM.write(problem(), now=t0)["id"]
    assert MEM.watchdog(now=t0 + 3 * H)["escalated"] == [] and MEM.get(mid)["level"] == 0                        # no long video in the making: below him


def test_k0_an_offline_shorts_clip_starts_on_its_upright_picture_whatever_its_id(tmp_path):
    """K0 (MEND list, the desk's verdict 4 on tests/test_patch2_shipped_s2): the sweep's Short under test carries its EP id, and its offline clip was
    drawn from the PROMPT (a sideways camera over another picture), so frame 1 of its film was not the picture measured before the buy (the made
    picture: mean grey 96.7, spread 32.7; the film's frame 1: 94.6, 5.2). A Short is known by its upright picture: the clip starts on it whatever its id."""
    import cv2, numpy as np
    from whatifs import media as MD, shorts2 as SH2
    sw, sh = SH2._still_size(); pic = str(tmp_path / "f0.png"); MD.fake_image(pic, sw, sh, "EP209901010900|0", "x", fine=True)
    firsts = []
    for ep in ("SHK0209901010900", "EP209901010900"):
        out = str(tmp_path / f"{ep}.mp4"); MD.animate(None, pic, "a prompt that would draw another picture", out, ep, hero=True, seconds=5)
        cap = cv2.VideoCapture(out); ok, fr = cap.read(); cap.release(); assert ok; firsts.append(fr.astype(np.float32))
    assert firsts[0].shape == firsts[1].shape and float(np.abs(firsts[0] - firsts[1]).mean()) < 2.0
