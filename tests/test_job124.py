"""JOB 124 (1 Jan 2027): a finished film or Short always gets out, once, whole. Eight faults of the publishing code, each red on desk/last-2jan. Offline, WI_FAKE=1."""
import datetime as dt, json

import pytest
from whatifs import core, publish as PUB, release as REL, publicdoor as DOOR, shown as SHOWN, setfilm as SF, postlist as PL, scenecut as SC, meta_keys as MK

NOW = dt.datetime(2027, 1, 2, 12, 0, tzinfo=dt.timezone.utc)
H = lambda n: dt.timedelta(hours=n)


# ------------------------------------------------------------------ the whole film on the Facebook page (points 1 to 3)
@pytest.fixture
def films(monkeypatch, tmp_path):
    """Two public long films that are due, the older first; every send to Facebook is kept."""
    rows = []
    for i, age in ((1, 60), (2, 30)):
        f = tmp_path / f"film{i}.mp4"; f.write_bytes(b"not a real video %d" % i)
        rows.append({"ts": core.iso(NOW - H(age + 5)), "made": core.iso(NOW - H(age + 5)), "id": f"LF{i}", "kind": SF.KIND, "format": "comic", "title": f"A film {i}",
                     "yt_id": f"vidLF{i}", "status": "POSTED", "file": str(f), "sec": 600})
    core.store().append("Specials", rows)
    b = {"sends": [], "listed": [], "door": {}, "file_fault": set()}
    def video(path, title, *a, **k): b["sends"].append(title); return "FBV" + title[-1]
    monkeypatch.setattr(PUB, "fb_video", video)
    monkeypatch.setattr(PUB, "fb_page_videos", lambda: list(b["listed"]))
    monkeypatch.setattr(PUB, "fb_read", lambda vid: {"published": True, "permalink": ""})
    monkeypatch.setattr(SHOWN, "long_films", lambda now: [(r, NOW - H(a)) for r, a in zip(core.store().rows("Specials"), (60, 30))])
    monkeypatch.setattr(DOOR, "may_go_public", lambda fid, *a, **k: b["door"].get(fid, (True, "pass")))
    real_file = REL._fb_film_file
    def file(row, wd):
        if row["id"] in b["file_fault"]: raise OSError("Drive did not answer")
        return real_file(row, wd)
    monkeypatch.setattr(REL, "_fb_film_file", file)
    return b


def _fb(fid): return next((r for r in REL.records(fid) if r["platform"] == "facebook" and r.get("kind") == "film"), None)


@pytest.mark.parametrize("how", ["door", "file"])
def test_1_a_no_for_the_older_film_uses_no_try_waits_its_hours_and_the_newer_film_goes_in_the_same_pass(films, how):
    if how == "door": films["door"]["LF1"] = (False, "the whole film on the Facebook page: no film verdict")
    else: films["file_fault"].add("LF1")
    REL.fb_film(NOW)
    assert films["sends"] == ["A film 2"]                                           # the newer film did not wait behind the older one
    rec = _fb("LF1"); assert int(rec["tries"] or 0) == 0 and rec["state"] == REL.RETRY
    assert ("verdict" if how == "door" else "Drive did not answer") in rec["note"] and rec["checked"] == core.iso(NOW)
    films["door"].clear(); films["file_fault"].clear()
    REL.fb_film(NOW + H(1)); assert films["sends"] == ["A film 2"]               # not asked again before FB_FILM_RETRY_H
    REL.fb_film(NOW + H(REL.FB_FILM_RETRY_H)); assert films["sends"] == ["A film 2", "A film 1"]


def test_1_a_cover_that_is_named_but_missing_waits_its_hours_and_then_the_film_goes_without_it(films, monkeypatch):
    core.store().update("Specials", "id", "LF1", {"cover": "drive:gone"})
    monkeypatch.setattr(PUB, "drive_download", lambda fid, dst: (_ for _ in ()).throw(OSError("no such file")))
    REL.fb_film(NOW); assert films["sends"] == ["A film 2"] and int(_fb("LF1")["tries"] or 0) == 0 and "cover" in _fb("LF1")["note"]
    t = NOW
    for _ in range(REL.FB_FILM_TRIES): t += H(REL.FB_FILM_RETRY_H); REL.fb_film(t)
    assert films["sends"] == ["A film 2", "A film 1"]


@pytest.mark.parametrize("length,made_after,found", [(30, True, False), (600, False, False), (590, True, True), (None, True, False)])
def test_2_a_video_of_the_same_title_is_the_film_only_by_its_length_and_its_time(films, length, made_after, found):
    core.store().update("Specials", "id", "LF1", {"status": "X"})                 # only LF1 is looked at
    made = core.parse_iso(core.store().rows("Specials")[0]["made"])
    films["listed"] = [{"id": "PV9", "title": "A film 1", "permalink": "", "length": length, "created_time": core.iso(made + (H(1) if made_after else -H(1)))}]
    REL.fb_film(NOW)
    assert (films["sends"] == []) is found and (_fb("LF1")["native_id"] == "PV9") is found


def test_2_an_id_of_ours_is_always_the_film(films):
    REL._save("LF1", "facebook", NOW - H(5), kind="film", native_id="PV7", state=REL.RETRY, tries=1, checked=core.iso(NOW - H(5)))
    films["listed"] = [{"id": "PV7", "title": "another title", "permalink": "", "length": 5, "created_time": core.iso(NOW - H(500))}]
    REL.fb_film(NOW); assert "A film 1" not in films["sends"] and _fb("LF1")["state"] == REL.DONE


def test_3_a_third_try_killed_while_sending_is_looked_for_and_then_sent_not_skipped_for_ever(films):
    core.store().update("Specials", "id", "LF2", {"status": "X"})
    REL._save("LF1", "facebook", NOW - H(3), kind="film", state=REL.SENDING, tries=REL.FB_FILM_TRIES, checked=core.iso(NOW - H(3)), note="fb_film")
    REL.fb_film(NOW)
    assert films["sends"] == ["A film 1"] and _fb("LF1")["state"] == REL.DONE


def test_3_found_on_the_page_it_is_not_sent_again(films):
    REL._save("LF1", "facebook", NOW - H(3), kind="film", state=REL.SENDING, tries=REL.FB_FILM_TRIES, checked=core.iso(NOW - H(3)), note="fb_film", sent={"container": "PV5"})
    films["listed"] = [{"id": "PV5", "title": "A film 1", "permalink": "", "length": 600, "created_time": core.iso(NOW - H(3))}]
    REL.fb_film(NOW)
    assert "A film 1" not in films["sends"] and _fb("LF1")["state"] == REL.DONE and _fb("LF1")["native_id"] == "PV5"


# ------------------------------------------------------------------ 4. the AI answer of the post list follows release.ai_answer
@pytest.mark.parametrize("kind,row_kind,want", [("yt_long", SF.KIND, False), ("yt_short", "short", None)])
def test_4_the_post_list_never_sets_an_ai_label_against_the_answer_we_give(monkeypatch, kind, row_kind, want):
    from whatifs import wholefilm as WF
    row = {"id": "P1", "kind": row_kind, "title": "t", "format": "comic"}
    want = REL.ai_answer(row) if want is None else want
    labels = []; state = {"ai": False}                 # YouTube shows no label of ours
    monkeypatch.setattr(WF, "finish", lambda vid, w, srt: {k: [REL.KEPT, "was there"] for k in ("title", "description", "cover", "captions", "playlist", "kids")})
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"ai": state["ai"], "description": ""})
    monkeypatch.setattr(PUB, "yt_set_label", lambda vid, on: labels.append(on) or state.update(ai=on) or True)
    monkeypatch.setattr(PL, "_want", lambda r, k: {"description": "", "tags": [], "category": "", "playlist": "p"})
    rc = PL.youtube(row, "V1", kind, send=True)
    if not want: assert labels == [] and rc["ai"][0] == REL.KEPT                 # a drawn film says no; YouTube's own label is no fault
    else: assert labels == [True] and rc["ai"][0] == REL.FIXED


def test_4_a_drawn_film_that_shows_no_label_is_whole():
    row = {"id": "P2", "kind": SF.KIND}
    assert REL.ai_answer(row) is False


# ------------------------------------------------------------------ 5. what still waits is finished before a bad row ends the record
def test_5_a_waiting_cover_beside_a_bad_row_keeps_the_record_open():
    assert REL.state_of({"thumbnail": [REL.WAITING, "processing"], "tags": [REL.DRIFT, "other tags"]}) == REL.OPEN
    assert REL.state_of({"thumbnail": [REL.REFUSED, "late"], "tags": [REL.DRIFT, "other tags"]}) == REL.FLAWED
    assert REL.state_of({"thumbnail": [REL.SENT, ""], "tags": [REL.KEPT, ""]}) == REL.DONE


# ------------------------------------------------------------------ 6. a third Short reaches YouTube when Instagram and Facebook are both off
from tests.test_job88_pieces import _piece as _p88


def _release_piece(monkeypatch, setting):
    sent = []
    row = dict(_p88(3, NOW - dt.timedelta(days=6), f";{SC.NO_YT}"), status="MADE", file="drive:SH3.mp4")
    core.store().append("Specials", [row])
    monkeypatch.setattr(REL, "master", lambda r, path=None: ("/tmp/SH3.mp4", "d" * 64))
    for name, val in (("rule", lambda *a, **k: ""), ("_door", lambda *a, **k: None), ("_there", lambda *a, **k: {}), ("_off_the_row", lambda *a, **k: ""),
                      ("_near", lambda *a, **k: False), ("_same_day", lambda *a, **k: False), ("cover", lambda r, c=None: "/tmp/c.jpg"), ("probe", lambda p: {}),
                      ("texts", lambda r: {}), ("_look_for", lambda *a, **k: False)):
        monkeypatch.setattr(REL, name, val)
    from whatifs import launch as LA, manage as MG
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); monkeypatch.setattr(MG, "paused", lambda *a, **k: False)
    monkeypatch.setattr(SC, "post_wait", lambda r, now=None: ""); monkeypatch.setattr(SHOWN, "may_follow", lambda now: (True, ""))
    def one(platform, r, path, digest, cov, pr, tx, rec, now):
        sent.append(platform)
        st = REL.OFF if platform != "youtube" and REL.connected(platform) else REL.DONE
        REL._save(r["id"], platform, now, state=st, native_id=f"N_{platform}" if st == REL.DONE else ""); return st
    monkeypatch.setattr(REL, "_one", one)
    return sent


def test_6_both_meta_platforms_off_the_third_short_goes_to_youtube(monkeypatch, setting):
    setting("META_ON", "FALSE")
    sent = _release_piece(monkeypatch, setting)
    got = REL._release("SH3", None, None, NOW)
    assert "youtube" in sent and got["states"]["youtube"] == REL.DONE
    assert next(r for r in core.store().rows("Specials") if r["id"] == "SH3")["yt_id"] == "N_youtube"


def test_6_a_key_dead_for_more_than_three_days_counts_as_off_one_dead_a_day_does_not(monkeypatch, setting):
    monkeypatch.setattr(MK, "dead", lambda key, now=None, platform=None: True)
    for p in ("instagram", "facebook"):
        REL._save("SH3", p, NOW - dt.timedelta(days=4), state=REL.RETRY, note=REL.META_WAIT, receipts={"meta_key": [REL.WAITING, REL.META_WAIT]})
    assert REL._meta_gone("SH3", NOW) is True
    for p in ("instagram", "facebook"): core.store().update_where(REL.TAB, {"id": "SH3", "platform": p}, {"ts": core.iso(NOW - dt.timedelta(days=1))})
    assert REL._meta_gone("SH3", NOW) is False


# ------------------------------------------------------------------ 7. an unfinished day-two title is settled whatever the film's age
def test_7_a_title_youtube_took_before_the_job_died_reaches_the_sheet_after_168_hours(monkeypatch, setting):
    from whatifs import daytwo as DT, setplan as SPL, longcold as LC
    setting("DAY_TWO_ON", "TRUE"); setting("CLICK_RULES_ON", "TRUE"); setting("LONG_COLD_ON", "TRUE")
    pub = NOW - H(200)
    core.store().append("Specials", [{"id": "K1", "kind": SF.KIND, "format": "comic", "status": "POSTED", "yt_id": "yt_K1", "ts": core.iso(pub), "title": "First title", "sec": 600}])
    SPL._row(DT.KIND, "K1", NOW - H(150), json=json.dumps({"vid": "yt_K1", "pub": core.iso(pub), "doing": {"old_title": "First title", "new_title": "New title", "src": "second"}}))
    monkeypatch.setattr(LC, "_films", lambda now: [(r, pub) for r in core.store().rows("Specials") if r["id"] == "K1"])
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"title": "New title", "privacy": "public"})
    monkeypatch.setattr(PUB, "yt_set_title", lambda *a, **k: pytest.fail("nothing is sent again"))
    DT.read(NOW)
    assert next(r for r in core.store().rows("Specials") if r["id"] == "K1")["title"] == "New title"
    rec = DT.row("K1"); assert "doing" not in rec and rec["change"]["new_title"] == "New title" and rec["change"]["old_title"] == "First title"


def test_7_a_title_youtube_did_not_take_leaves_the_old_one_and_no_doing(monkeypatch, setting):
    from whatifs import daytwo as DT, setplan as SPL, longcold as LC
    setting("DAY_TWO_ON", "TRUE"); setting("CLICK_RULES_ON", "TRUE"); setting("LONG_COLD_ON", "TRUE")
    pub = NOW - H(400)
    core.store().append("Specials", [{"id": "K2", "kind": SF.KIND, "format": "comic", "status": "POSTED", "yt_id": "yt_K2", "ts": core.iso(pub), "title": "First title", "sec": 600}])
    SPL._row(DT.KIND, "K2", NOW - H(300), json=json.dumps({"vid": "yt_K2", "pub": core.iso(pub), "doing": {"old_title": "First title", "new_title": "New title", "src": "second"}}))
    monkeypatch.setattr(LC, "_films", lambda now: [(r, pub) for r in core.store().rows("Specials") if r["id"] == "K2"])
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"title": "First title", "privacy": "public"})
    DT.read(NOW)
    assert next(r for r in core.store().rows("Specials") if r["id"] == "K2")["title"] == "First title" and "doing" not in DT.row("K2") and "change" not in DT.row("K2")


# ------------------------------------------------------------------ 8. a look without any answer is no look
def test_8_no_answer_is_not_a_look_is_asked_the_next_day_and_the_dashboard_names_it(monkeypatch, setting):
    setting("POST_LIST_ON", "TRUE")
    row = {"id": "S8", "kind": "short", "title": "A short", "status": "POSTED", "yt_id": "V8"}
    core.store().append("Specials", [row])
    monkeypatch.setattr(PL, "youtube", lambda r, v, k, send=True, now=None: {p: [REL.WAITING, "YouTube did not show the post"] for p in PL.parts_of(k)})
    monkeypatch.setattr(PL, "numbers", lambda *a, **k: {})
    key = "yt_short:V8"
    PL.look(key, "yt_short", "V8", row, NOW - H(3), 2, NOW)
    assert 2 not in PL.done_looks(key) and PL.due(NOW - H(3), PL.done_looks(key), NOW) == 2
    assert PL.unread_today(key, NOW + H(5)) and not PL.unread_today(key, NOW + H(25))
    line = PL.board_line(NOW + H(1))
    assert "each has all its parts" not in line and "did not answer" in line and "A short" in line
