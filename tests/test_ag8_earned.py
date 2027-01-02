"""AG8: PROGRAM_UPLOADS_ON ships EARNED; three-step trust machine (person -> private draft -> program watched for good) for Shorts and long films apart. Offline, no money."""
import datetime as dt, json, re
import pytest
from whatifs import comicfilm as CF, core, handback as HB, hdgate as HG, lastday as LD, notify as NT, publicdoor as DOOR, publish as PUB, release as REL, shorts2 as SH, spinoff as SPO

T0 = dt.datetime(2027, 1, 10, 18, 0, tzinfo=dt.timezone.utc)
H = lambda h: dt.timedelta(hours=h)
D = lambda d: dt.timedelta(days=d)


def _earned(setting, **more):
    vals = {"PROGRAM_UPLOADS_ON": "EARNED", "POST_BY_HAND_ON": "TRUE", "POST_BY_HAND_H": "24", "LONG_BY_HAND": "private",
            "PAUSED": "FALSE", "JUDGE_FROM": "", "TWO_SCREENS_ON": "FALSE", "YT_REFUSED_ON": "", "HD_GATE_ON": "TRUE",
            "QUIET_HOURS_IST": "00:00-00:00", "NOTIFY_NOW_MAX_PER_DAY": "50", **more}
    for k, v in vals.items(): setting(k, v)


def _short(i, at, days=(100, 100, 100), covered=3, sources=True, program=False, extra=None):
    y, k = f"YS{i:09d}", f"SH{i}"
    src = {"SHORTS": [[d, v, v // 2] for d, v in enumerate(days)]}
    if extra: src.update(extra)
    core.store().append("Lifetime", [{"yt_id": y, "video_key": k, "kind": "short", "published": core.iso(at),
                                      "sources": json.dumps(src) if sources else "", "covered": covered}])
    if program: core.store().append("Upload_Hashes", [{"ts": core.iso(at), "yt_id": y, "kind": "short", "file_sha": "x", "script_sha": "y", "public_at": ""}])
    return k


def _long(i, at, src_views=(40, 30, 30), covered=7, sources=True, by="person", extra=None):
    y, k = f"YL{i:09d}", f"LF{i}"
    src = {}
    if src_views:
        sub, rel, sea = src_views
        src = {"SUBSCRIBER": [[0, sub, 0]], "RELATED_VIDEO": [[1, rel, 0]], "YT_SEARCH": [[2, sea, 0]]}
    if extra: src.update(extra)
    core.store().append("Specials", [{"id": k, "kind": "setfilm", "format": "comic", "title": f"Long {i}", "status": "POSTED", "ts": core.iso(at), "yt_id": y}])
    from whatifs import setplan as SPL
    if by != "person": core.store().append("Upload_Hashes", [{"ts": core.iso(at), "yt_id": y, "kind": "long", "file_sha": "x", "script_sha": "y", "public_at": ""}])      # every upload of ours has its line
    if by: SPL._row(CF.SENDS, f"{k}|send", at, json=SPL._js({"hand": {"state": "done" if by == "person" else "program", "by": by}}))
    core.store().append("Lifetime", [{"yt_id": y, "video_key": k, "kind": "long", "published": core.iso(at),
                                      "sources": json.dumps(src) if sources else "", "days": json.dumps([[0, 999, 0]]), "covered": covered}])
    return k


def _told(word=""):
    return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(f"plan_turn|handback|{word}")]


def _plain(text):
    assert text.isascii() and "\n" not in text and not re.search(r"\b[A-Z]+_[A-Z_]+\b|\w+\.py|None|TRUE|FALSE", text), text


def _draft_cards(fid=""):
    return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(f"draft|{fid}")]


# ------------------------------------------------------------------ default & (f) FALSE
def test_earned_ships_and_with_no_figures_behaves_like_false(tmp_path, setting):
    assert core.DEFAULTS["PROGRAM_UPLOADS_ON"][0] == "EARNED"
    _earned(setting)
    f = tmp_path / "f.mp4"; f.write_bytes(b"video")
    for short in (True, False):
        with pytest.raises(PUB.ByHand): PUB.yt_upload(str(f), "A film", "words", [], short=short, privacy="private")
    assert HB.step("short") == 1 and HB.step("long") == 1 and HB.hours() == 0.0 and HB.by_hand() and HB.long_word() == "private"


def test_f_false_refuses_whatever_the_state_says(tmp_path, setting):
    for mode in ("trial", "draft", "program"):
        setting("PROGRAM_UPLOADS_ON", "FALSE")
        setting("POST_BY_HAND_ON", "FALSE"); setting("POST_BY_HAND_H", "24"); setting("LONG_BY_HAND", "")
        setting("POST_BY_HAND_STATE", json.dumps({"mode": mode, "base": 500, "program_from": "2026-01-01T00:00:00+00:00"}))
        setting("LONG_BY_HAND_STATE", json.dumps({"mode": mode, "base": 500, "program_from": "2026-01-01T00:00:00+00:00"}))
        f = tmp_path / "f.mp4"; f.write_bytes(b"video")
        for short in (True, False):
            with pytest.raises(PUB.ByHand): PUB.yt_upload(str(f), "A film", "words", [], short=short, privacy="private")
        assert not HB.program() and not HB.program("short", "private") and not HB.program("long", "private")
        assert HB.hours() == 0.0 and HB.by_hand() and HB.long_word() == "public" and HB.daily(T0) == "" and HB.long_daily(T0) == ""


# ------------------------------------------------------------------ (g) old states
def test_g_old_states_are_read(setting):
    _earned(setting)
    for raw, want in [('{"mode":"trial"}', 2), ('{"mode":"program"}', 3), ('{"mode":"hand"}', 1),
                      ('{}', 1), ('', 1), ('not-json', 1), ('{"mode":"weird"}', 1)]:
        setting("POST_BY_HAND_STATE", raw); setting("LONG_BY_HAND_STATE", raw)
        assert HB.step("short") == want and HB.step("long") == want, (raw, want)


# ------------------------------------------------------------------ (a) zeros never move a step
def test_a_zeros_never_move_a_step(setting):
    _earned(setting)
    for i in range(12): _short(i, T0 + D(i), days=(0, 0, 0), extra={"YT_CHANNEL": [[0, 999, 0]], "EXT_URL": [[0, 999, 0]], "NO_LINK_OTHER": [[0, 999, 0]]})
    for i in range(6): _long(i, T0 + D(i), src_views=(0, 0, 0), extra={"YT_CHANNEL": [[0, 999, 0]], "EXT_URL": [[0, 999, 0]], "NO_LINK_OTHER": [[0, 999, 0]]})
    assert HB.daily(T0 + D(30)) == "" and HB.long_daily(T0 + D(30)) == ""
    assert HB.step("short") == 1 and HB.step("long") == 1 and not _told()
    # A planted step-2 state with base=0 passes once its days are full (help desk 6, 2 Jan 2027: it cannot be worse than nothing; posting by hand may never last for ever)
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 0, "film": "SH50", "trials": ["SH50"], "draft_ok": 2}))
    _short(50, T0 + D(31), days=(0, 0, 0), program=True)
    assert HB.daily(T0 + D(36)) == "yes" and HB.step("short") == 3
    setting("LONG_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 0, "film": "LF50", "trials": ["LF50"], "draft_ok": 2}))
    _long(50, T0 + D(31), src_views=(0, 0, 0), by="program")
    assert HB.long_daily(T0 + D(40)) == "yes" and HB.step("long") == 3


# ------------------------------------------------------------------ (b) not enough or unseen newest
def test_b_nine_shorts_three_longs_or_unseen_newest_do_not_move(setting):
    _earned(setting)
    for i in range(9): _short(i, T0 + D(i), days=(150, 150, 150))
    for i in range(3): _long(i, T0 + D(i), src_views=(50, 50, 50))
    assert HB.daily(T0 + D(20)) == "" and HB.long_daily(T0 + D(20)) == ""
    assert HB.step("short") == 1 and HB.step("long") == 1
    # 10th Short has 0 views from SHORTS (even though median of last 5 is 450 >= 300)
    _short(9, T0 + D(9), days=(0, 0, 0))
    assert HB.daily(T0 + D(20)) == "" and HB.step("short") == 1
    # 4th long film has 0 views from home/suggested/search (even though median of 4 could be checked)
    _long(3, T0 + D(3), src_views=(0, 0, 0))
    assert HB.long_daily(T0 + D(20)) == "" and HB.step("long") == 1


def test_b_below_median_or_missing_sources_do_not_move(setting):
    _earned(setting)
    for i in range(10): _short(i, T0 + D(i), days=(100, 100, 99))      # 299 < 300
    assert HB.daily(T0 + D(20)) == "" and HB.step("short") == 1
    core.store().update("Lifetime", "yt_id", "YS000000009", {"sources": ""})      # no figure
    assert HB.daily(T0 + D(21)) == "" and HB.step("short") == 1
    for i in range(4): _long(i, T0 + D(i), src_views=(33, 33, 33))      # 99 < 100
    assert HB.long_daily(T0 + D(20)) == "" and HB.step("long") == 1


# ------------------------------------------------------------------ (c) steady moves each kind alone
def test_c_ten_steady_shorts_and_four_steady_long_films_move_each_for_its_own_kind(setting):
    _earned(setting)
    for i in range(10): _short(i, T0 + D(i), days=(100, 100, 100))
    assert HB.daily(T0 + D(20)) == "draft" and HB.step("short") == 2 and HB.step("long") == 1
    assert HB.hours() == 0.0 and not HB.program("short") and HB.program("short", "private") and not HB.program("long", "private")
    s1, = _told(); _plain(s1["text"]); assert "300" in s1["text"] and "private" in s1["text"].lower()
    for i in range(4): _long(i, T0 + D(i), src_views=(40, 30, 30))
    assert HB.long_daily(T0 + D(20)) == "draft" and HB.step("long") == 2
    assert HB.program("long", "private") and not HB.program("long")
    assert len(_told()) == 2; _plain(_told()[1]["text"])


# ------------------------------------------------------------------ (d) draft private, never public, card & daily reminder, 3 pass / 2 fail
def test_d_draft_card_once_a_day_reminder_and_hdgate_never_opens(setting, monkeypatch):
    _earned(setting)
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 300, "film": "SH50", "trials": ["SH50"]}))
    core.store().append("Specials", [{"id": "SH50", "kind": "short", "title": "Draft Short", "status": "PRIVATE (draft)", "yt_id": "VIDdraft001", "made": core.iso(T0)}])
    PUB._fake_put("youtube", "VIDdraft001", sent={"snippet": {"title": "Draft Short"}, "status": {"privacyStatus": "private"}})
    # hdgate refuses to ever make a draft public
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    ok, why = HG.go_public("VIDdraft001", T0)
    assert not ok and "draft" in why.lower()
    # card holds ONE Studio link and ONE sentence with what to press and at which hour
    delivered = []; monkeypatch.setattr(NT, "_deliver_now", lambda r: delivered.append(r) or True)
    cid = HB.draft_card({"id": "SH50", "title": "Draft Short"}, "VIDdraft001", T0 + H(6), T0)
    assert cid and HB.draft_card({"id": "SH50", "title": "Draft Short"}, "VIDdraft001", T0 + H(6), T0) is None
    c, = _draft_cards("SH50"); txt = c["text"]
    assert len(re.findall(r"https://", txt)) == 1 and "https://studio.youtube.com/video/VIDdraft001/edit" in txt
    assert "\n" not in txt and "Publish" in txt and "India time" in txt
    assert txt.count(". ") == 0 and txt.endswith(".")
    # reminder at most once a day
    core.store().update("Owner_Actions", "id", c["id"], {"created": core.iso(T0), "last_at": core.iso(T0)})
    delivered.clear()
    assert HB.draft_remind(T0 + H(12)) == 0 and delivered == []
    assert HB.draft_remind(T0 + H(25)) == 1 and len(delivered) == 1
    assert HB.draft_remind(T0 + H(30)) == 0 and len(delivered) == 1


def test_d_short_draft_uploaded_private_without_hd_wait(tmp_path, setting, monkeypatch):
    _earned(setting, ANTI_MYTH_ON="FALSE")
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 300, "film": "SH50", "trials": ["SH50"]}))
    f = tmp_path / "draft.mp4"; f.write_bytes(b"mp4data")
    cov = tmp_path / "cov.jpg"; cov.write_bytes(b"jpgdata")
    monkeypatch.setattr(DOOR, "ask", lambda *a, **k: None)
    monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None)
    monkeypatch.setattr(REL, "_extras_youtube", lambda vid, rc, *a, **k: rc)
    row = {"id": "SH50", "kind": "short", "title": "My Draft", "script": "Hello world.", "made": core.iso(T0), "file": "drive:x"}
    tx = {"youtube": {"title": "My Draft", "description": "Desc", "tags": ["t"], "category": "24"}}
    vid, body, got, rc = REL._youtube(row, str(f), "sha", str(cov), tx, {}, T0)
    assert vid and body["status"]["privacyStatus"] == "private"
    assert not any(r.get("vid") == vid for r in core.store().rows(HG.TAB))
    assert _draft_cards("SH50") and "studio.youtube.com/video/" in _draft_cards("SH50")[0]["text"]
    assert PUB._fake_get("youtube", vid)["sent"]["status"]["privacyStatus"] == "private"


def test_d_three_passing_drafts_move_to_step_3_and_two_failing_in_a_row_go_back(setting):
    _earned(setting)
    for i in range(10): _short(i, T0 + D(i), days=(100, 100, 100))
    assert HB.daily(T0 + D(15)) == "draft"
    # 1 pass, 1 fail (still step 2), 2 more passes -> step 3
    HB.by_hand({"id": "SH50", "made": core.iso(T0 + D(15))}, take=True)
    _short(50, T0 + D(16), days=(40, 30, 30), program=True)      # 100 >= 300/3
    assert HB.daily(T0 + D(20)) == "draft" and HB.step("short") == 2 and HB.state()["draft_ok"] == 1
    HB.by_hand({"id": "SH51", "made": core.iso(T0 + D(20))}, take=True)
    _short(51, T0 + D(21), days=(10, 10, 10), program=True)      # 30 < 100
    assert HB.daily(T0 + D(25)) == "draft" and HB.step("short") == 2 and HB.state()["draft_fail_row"] == 1
    HB.by_hand({"id": "SH52", "made": core.iso(T0 + D(25))}, take=True)
    _short(52, T0 + D(26), days=(50, 30, 20), program=True)      # 100 >= 100 (resets fail row)
    assert HB.daily(T0 + D(30)) == "draft" and HB.state()["draft_ok"] == 2 and HB.state()["draft_fail_row"] == 0
    HB.by_hand({"id": "SH53", "made": core.iso(T0 + D(30))}, take=True)
    _short(53, T0 + D(31), days=(50, 50, 50), program=True)
    assert HB.daily(T0 + D(35)) == "yes" and HB.step("short") == 3 and "nothing" in _told("yes")[0]["text"].lower()
    # Two failing drafts in a row -> back to step 1 with 30-day wait
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 300, "film": "", "trials": []}))
    HB.by_hand({"id": "SH60", "made": core.iso(T0 + D(40))}, take=True)
    _short(60, T0 + D(41), days=(10, 10, 10), program=True)
    assert HB.daily(T0 + D(45)) == "draft" and HB.step("short") == 2
    HB.by_hand({"id": "SH61", "made": core.iso(T0 + D(45))}, take=True)
    _short(61, T0 + D(46), days=(10, 10, 10), program=True)
    assert HB.daily(T0 + D(50)) == "no" and HB.step("short") == 1 and HB.daily(T0 + D(79)) == ""


# ------------------------------------------------------------------ (e) step 3 watched for good, strike, refusal, removal
def test_e_step_3_falls_back_on_drop_even_after_good_check(setting):
    _earned(setting)
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "program", "base": 300, "program_from": core.iso(T0), "trials": []}))
    for j in range(3): _short(70 + j, T0 + D(1 + j), days=(50, 50, 50), program=True)
    assert HB.daily(T0 + D(10)) == "kept" and HB.step("short") == 3
    # Later drop: newest 3 are under 100 median -> back to step 1, try again after 30 days
    for j in range(3): _short(80 + j, T0 + D(11 + j), days=(10, 10, 10), program=True)
    assert HB.daily(T0 + D(20)) == "back" and HB.step("short") == 1
    assert HB.state()["next"] == core.iso(T0 + D(50))
    _plain(_told("back")[0]["text"])


@pytest.mark.parametrize("kind", ["strike", "refusal", "removed"])
def test_e_step_3_falls_back_on_strike_refusal_and_removal(setting, kind):
    _earned(setting)
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "program", "base": 300, "program_from": core.iso(T0), "trials": []}))
    setting("LONG_BY_HAND_STATE", json.dumps({"mode": "program", "base": 100, "program_from": core.iso(T0), "trials": []}))
    if kind == "strike":
        LD.send_strike(T0 + D(1), vid="v1", now=T0 + D(1))
    elif kind == "refusal":
        setting("YT_REFUSED_ON", (T0 + D(1)).date().isoformat())
    else:
        core.store().append("Owner_Actions", [{"id": "OA1", "created": core.iso(T0 + D(1)), "kind": "risk_gone", "dedupe_key": "risk_gone|v1", "status": "OPEN", "answer": ""}])
    assert HB.daily(T0 + D(2)) == "back" and HB.step("short") == 1
    assert HB.long_daily(T0 + D(2)) == "back" and HB.step("long") == 1
    assert len(_told("back")) >= 1


def test_e_long_step_3_falls_back_on_drop_even_after_good_check(setting):
    _earned(setting)
    setting("LONG_BY_HAND_STATE", json.dumps({"mode": "program", "base": 150, "program_from": core.iso(T0), "trials": []}))
    for j in range(3): _long(70 + j, T0 + D(1 + j), src_views=(30, 15, 15), by="program")      # 60 >= 50
    assert HB.long_daily(T0 + D(12)) == "kept" and HB.step("long") == 3
    for j in range(3): _long(80 + j, T0 + D(13 + j), src_views=(10, 5, 5), by="program")      # 20 < 50
    assert HB.long_daily(T0 + D(24)) == "back" and HB.step("long") == 1
    assert HB.long_state()["next"] == core.iso(T0 + D(54))
    _plain(_told("long_back")[0]["text"])


def test_d_long_draft_private_and_hand_own_h_stays_zero(setting, monkeypatch):
    _earned(setting)
    setting("LONG_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 100, "film": "", "trials": []}))
    assert HB.own_hours("long") == 0 and HB.own_hours("short") == 0
    assert HB.long_trial("LF99") is True and HB.long_trial("LF100") is False
    assert HB.is_draft("LF99", "long") and not HB.is_draft("LF100", "long")
    assert HB.program("long", "private") and not HB.program("long", "public")
    assert HB.own_hours("long") == 0
