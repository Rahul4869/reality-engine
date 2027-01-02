"""K65 (1 Jan 2027): the whole long film and every upright video over 90 s go to the Facebook page by the page video road (publish.fb_video), once, behind the public door."""
import datetime as dt, json, os

import pytest
from whatifs import core, publish as PUB, release as REL, publicdoor as DOOR, scenecut as SC, setfilm as SF

NOW = dt.datetime(2027, 1, 2, 12, 0, tzinfo=dt.timezone.utc)
PAGE = "https://www.facebook.com/examplepage/videos/"
TITLE = "What if your kettle could fly?"
ROAD_NAME = "the whole film on the Facebook page"
UP120 = {"w": 1080, "h": 1920, "sec": 120.0, "fps": 30.0}
UP60 = {"w": 1080, "h": 1920, "sec": 60.0, "fps": 30.0}
H = lambda n: dt.timedelta(hours=n)


def _road():
    return next(k for k, v in DOOR.ROADS.items() if v == ROAD_NAME)


def _file(tmp_path, name="film.mp4"):
    p = tmp_path / name; p.write_bytes(b"not a real video, never decoded"); return str(p)


def _film(fid="LF1", hours=23, path="", title=TITLE, status="POSTED", kind=None, vid=None):
    core.store().append("Specials", [{"ts": core.iso(NOW - H(hours)), "id": fid, "kind": kind or SF.KIND, "format": "comic", "title": title,
                                      "yt_id": vid or "vid" + fid, "status": status, "file": path}])
    return fid


def _recs(fid="LF1"): return [r for r in REL.records(fid) if r.get("kind") == "film" and r.get("platform") == "facebook"]


@pytest.fixture
def road(monkeypatch):
    """The door open (and asked), no page videos yet, one stand-in for fb_video that keeps its calls; nothing real is called."""
    box = {"video": [], "asked": [], "events": [], "page": [], "logs": [], "fail": False}
    def video(path, title, description, cover=None, ref=None, before=None):
        box["events"].append("send"); box["video"].append({"path": path, "title": title, "description": description, "cover": cover, "ref": ref})
        if before: before({"container": "FBV_" + str(ref), "at": core.iso(NOW)})
        if box["fail"]: raise RuntimeError(box["fail"] if isinstance(box["fail"], str) else "FB finish: offline fault")
        return "FBV_" + str(ref)
    def may(fid, road_, path=None, kind="short", now=None):
        box["asked"].append((fid, road_)); box["events"].append("ask")
        return (True, "pass")
    monkeypatch.setattr(PUB, "fb_video", video, raising=False)
    monkeypatch.setattr(PUB, "fb_page_videos", lambda: list(box["page"]), raising=False)
    monkeypatch.setattr(PUB, "fb_read", lambda vid: {"description": "d", "published": True, "permalink": PAGE + str(vid)})
    monkeypatch.setattr(DOOR, "may_go_public", may)
    monkeypatch.setattr(REL, "log", lambda *a, **k: box["logs"].append(str(a[0]) if a else ""))
    box["may"] = may
    return box


# ------------------------------------------------------------------ the roads and the cells
def test_the_door_has_a_road_for_the_whole_film_and_the_cells_ship_on_at_22_hours():
    assert ROAD_NAME in DOOR.ROADS.values()
    assert core.S("FB_FILM_ON", bool) is True and core.S("FB_FILM_AFTER_H", int) == 22
    assert core.DEFAULTS["FB_FILM_ON"][0] == "TRUE" and core.DEFAULTS["FB_FILM_AFTER_H"][0] == "22"


def test_release_fit_no_longer_refuses_a_long_upright_file_for_facebook_but_still_refuses_a_clip_of_two_seconds():
    assert REL.fit("facebook", UP120, small=False) == []
    assert REL.fit("facebook", dict(UP120, sec=600.0), small=False) == []
    assert REL.fit("facebook", dict(UP120, sec=2.0), small=False) != []


# ------------------------------------------------------------------ publish.fb_video (offline stand-in)
def test_fb_video_offline_records_before_it_finishes_reads_back_and_is_listed_on_the_page(tmp_path):
    seen = []
    vid = PUB.fb_video(_file(tmp_path), TITLE, "the description", None, "LFX", lambda box: seen.append(dict(box)))
    assert str(vid).startswith("FAKE_FB") and seen and seen[0].get("container")
    assert PUB.fb_read(vid).get("description") == "the description"
    assert any(v.get("title") == TITLE and v.get("id") == vid for v in PUB.fb_page_videos())


def test_fb_video_offline_fault_raises_so_the_caller_can_look_for_the_post_again(tmp_path, monkeypatch):
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"facebook": {"fail": True}})
    with pytest.raises(RuntimeError): PUB.fb_video(_file(tmp_path), TITLE, "d", None, "LFY", None)


# ------------------------------------------------------------------ release._facebook: 3 to 90 s upright = Reel, longer = page video
def _facebook(monkeypatch, tmp_path, probe, calls):
    monkeypatch.setattr(REL, "probe", lambda p: dict(probe))
    monkeypatch.setattr(DOOR, "ask", lambda *a, **k: "pass")
    monkeypatch.setattr(PUB, "fb_reel", lambda *a, **k: calls.append("fb_reel") or "FBR1")
    monkeypatch.setattr(PUB, "fb_video", lambda *a, **k: calls.append("fb_video") or "FBV1", raising=False)
    monkeypatch.setattr(PUB, "fb_read", lambda vid: {})
    p = _file(tmp_path, "up.mp4")
    return REL._facebook({"id": "SH1", "title": "T"}, p, "a" * 64, None, {"facebook": {"description": "d"}}, None, NOW)


def test_an_upright_story_of_120_seconds_goes_by_the_page_video_road(monkeypatch, tmp_path):
    calls = []; _facebook(monkeypatch, tmp_path, UP120, calls)
    assert calls == ["fb_video"]


def test_an_upright_story_of_60_seconds_goes_by_the_reel_road_as_before(monkeypatch, tmp_path):
    calls = []; _facebook(monkeypatch, tmp_path, UP60, calls)
    assert calls == ["fb_reel"]


# ------------------------------------------------------------------ release.fb_film(now)
def test_a_public_film_22_hours_old_is_sent_once_with_the_door_asked_first_and_recorded(road, tmp_path):
    fid = _film(path=_file(tmp_path), hours=23)
    REL.fb_film(NOW)
    assert len(road["video"]) == 1 and road["video"][0]["ref"] == fid and road["video"][0]["title"] == TITLE
    assert road["events"][:2] == ["ask", "send"] and (fid, _road()) in road["asked"]
    r = _recs(fid); assert len(r) == 1 and r[0]["state"] == REL.DONE and r[0]["native_id"] == "FBV_" + fid
    REL.fb_film(NOW + H(1)); REL.fb_film(NOW + H(30))
    assert len(road["video"]) == 1                                                  # sent once


def test_a_film_is_not_sent_before_hour_22(road, tmp_path):
    _film(path=_file(tmp_path), hours=21)
    REL.fb_film(NOW)
    assert road["video"] == [] and _recs() == []


def test_a_film_that_is_private_held_or_joined_out_of_others_is_never_sent(road, tmp_path):
    p = _file(tmp_path)
    _film("LFH", path=p, status="HELD (no film verdict)"); _film("LFP", path=p, status="PRIVATE"); _film("LFC", path=p, kind="compilation")
    REL.fb_film(NOW)
    assert road["video"] == []


def test_a_closed_door_sends_nothing_and_is_asked_again_by_the_next_pass(road, monkeypatch, tmp_path):
    _film(path=_file(tmp_path))
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: road["asked"].append(a[:2]) or (False, "the film judge said fail"))
    REL.fb_film(NOW)
    assert road["video"] == [] and road["asked"] and not [r for r in _recs() if r.get("state") == REL.DONE]


def test_a_pause_sends_nothing(road, tmp_path):
    _film(path=_file(tmp_path)); core.set_setting("PAUSED", "TRUE")
    REL.fb_film(NOW)
    assert road["video"] == [] and road["asked"] == []


def test_switch_off_is_today_nothing_asked_nothing_sent_nothing_recorded(road, tmp_path):
    _film(path=_file(tmp_path)); core.set_setting("FB_FILM_ON", "FALSE")
    REL.fb_film(NOW)
    assert road["video"] == [] and road["asked"] == [] and _recs() == []


def test_the_same_title_on_the_page_is_recorded_as_put_up_by_hand_and_not_sent(road, tmp_path):
    fid = _film(path=_file(tmp_path))
    road["page"].append({"id": "HAND9", "title": TITLE, "permalink": PAGE + "HAND9", "created_time": core.iso(NOW - H(1))})      # job 124 (2): a title counts with the film's time (and its length, where the row keeps one)
    REL.fb_film(NOW); REL.fb_film(NOW + H(2))
    assert road["video"] == []
    r = _recs(fid); assert len(r) == 1 and r[0]["native_id"] == "HAND9" and r[0]["state"] == REL.DONE


def test_a_film_whose_file_is_gone_is_recorded_and_never_rendered_or_sent(road, monkeypatch, tmp_path):
    fid = _film(path=str(tmp_path / "gone.mp4"))
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("gone")), raising=False)
    REL.fb_film(NOW); n = len(REL.records(fid)); REL.fb_film(NOW + H(2))
    assert road["video"] == [] and len(_recs(fid)) == 1 and len(REL.records(fid)) == n


def test_a_failed_finish_is_found_again_on_the_page_and_the_film_is_not_sent_twice(road, tmp_path):
    fid = _film(path=_file(tmp_path)); road["fail"] = True
    REL.fb_film(NOW)
    assert len(road["video"]) == 1 and not [r for r in _recs(fid) if r.get("state") == REL.DONE]
    road["fail"] = False; road["page"].append({"id": "FBV_" + fid, "title": TITLE, "permalink": PAGE + "FBV_" + fid})
    REL.fb_film(NOW + H(2)); REL.fb_film(NOW + H(4))
    assert len(road["video"]) == 1
    r = _recs(fid); assert len(r) == 1 and r[0]["native_id"] == "FBV_" + fid and r[0]["state"] == REL.DONE


def test_a_refusal_is_tried_three_times_then_told_once_in_one_plain_line_and_never_loops(road, tmp_path):
    fid = _film(path=_file(tmp_path)); road["fail"] = "(#100) Invalid parameter"
    for k in range(3): REL.fb_film(NOW + H(2 * k))
    assert len(road["video"]) == 3
    told = len([m for m in road["logs"] if fid in m])
    for k in range(3, 9): REL.fb_film(NOW + H(2 * k))
    assert len(road["video"]) == 3 and len([m for m in road["logs"] if fid in m]) == told and told >= 1
    assert len([m for m in road["logs"] if fid in m and "\n" not in m]) == told


def test_one_film_a_pass_only(road, tmp_path):
    p = _file(tmp_path); _film("LFA", path=p, hours=30); _film("LFB", path=p, hours=25)
    REL.fb_film(NOW)
    assert len(road["video"]) == 1


def test_the_early_road_sends_a_film_nobody_was_shown_before_the_hour_and_not_one_that_was_shown(road, tmp_path):
    core.set_setting("FB_FILM_AFTER_H", "72"); p = _file(tmp_path)
    _film("LFN", path=p, hours=50, vid="vidNOBODY"); _film("LFS", path=p, hours=50, vid="vidSHOWN")
    core.store().append("Monitor48", [{"yt_id": "vidNOBODY", "v24": "20", "v48": "40"}, {"yt_id": "vidSHOWN", "v24": "900", "v48": "5000"}])
    REL.fb_film(NOW)
    assert [v["ref"] for v in road["video"]] == ["LFN"]


def test_the_text_of_the_film_has_no_youtube_link_its_question_first_and_the_film_cover(road, tmp_path):
    fid = _film(path=_file(tmp_path))
    REL.fb_film(NOW)
    d = road["video"][0]["description"]
    assert "youtu.be" not in d and "youtube.com" not in d.lower() and d.splitlines()[0].strip() == TITLE


# ------------------------------------------------------------------ seo.texts: no YouTube link in any Facebook text
def _story(monkeypatch):
    monkeypatch.setattr(SC, "scene_of", lambda r: "LONG1"); monkeypatch.setattr(SC, "long_of", lambda r: "VIDLONG1")
    core.store().append("Specials", [{"ts": core.iso(NOW - H(30)), "id": "LONG1", "kind": SF.KIND, "format": "comic", "title": "Mina and the tide",
                                      "yt_id": "VIDLONG1", "status": "POSTED", "file": ""}])
    return {"id": "SHSC1", "kind": "short", "slate": "story:X1", "title": "Mina and the tide",
            "script": "Mina counted the tide.\nThe harbour bell rang twice.\nWould you wait?"}


def test_no_facebook_text_carries_a_youtube_link_and_says_the_film_is_on_youtube_by_its_title(monkeypatch):
    t = REL.texts(_story(monkeypatch))
    fb = t["facebook"]["description"]
    assert "youtu.be" not in fb and "youtube.com" not in fb.lower() and "The full film is on YouTube: Mina and the tide" in fb
    assert "Full film on this channel: Mina and the tide" in t["youtube"]["description"]          # on YouTube by its name since 1 Jan 2027: an address is dead under a Short
    assert REL.text_issues("facebook", fb) == []


def test_when_the_film_stands_on_the_page_the_facebook_text_links_its_permalink(monkeypatch):
    row = _story(monkeypatch); link = PAGE + "FBV_LONG1"
    REL._save("LONG1", "facebook", NOW, kind="film", native_id="FBV_LONG1", state=REL.DONE, sent={"permalink": link})
    fb = REL.texts(row)["facebook"]["description"]
    assert f"Full film: {link}" in fb and "youtu.be" not in fb and "The full film is on YouTube" not in fb
    assert REL.text_issues("facebook", fb) == []                                    # our one line to our own page is not 'a link' to flag
    assert "youtu.be" not in REL.texts(row)["instagram"]["caption"]


def test_the_weekly_line_names_a_film_whose_facebook_send_is_unconfirmed():
    fid = _film("LFU", hours=60)
    REL._save(fid, "facebook", NOW, kind="film", state=REL.SENDING, sent={"container": "X", "at": core.iso(NOW - dt.timedelta(days=2))})
    line = REL.unanswered(NOW)
    assert TITLE in line and '""' not in line and "Facebook" in line


def test_a_refused_ai_label_sends_the_film_once_more_without_it_and_tells_metas_words(monkeypatch, tmp_path):
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "MH", lambda: {}); monkeypatch.setattr(PUB, "graph_version", lambda: "v1")
    monkeypatch.setattr(PUB, "S", lambda k, *a: True if k == "META_AI_LABEL_ON" else "PAGE")
    logs, posts = [], []
    monkeypatch.setattr(PUB, "log", lambda m, *a, **k: logs.append(m))
    class R:
        def __init__(s, d): s.d = d
        def json(s): return s.d
    def post(url, data=None, **kw):
        posts.append(dict(data)); ph = data["upload_phase"]
        if ph == "start": return R({"upload_session_id": "S", "video_id": "V1", "start_offset": "0", "end_offset": "0"})
        if "is_ai_generated" in data: return R({"error": {"message": "(#100) Param is_ai_generated is not allowed for this Page", "code": 100}})
        return R({"success": True})
    monkeypatch.setattr(PUB.requests, "post", post)
    assert PUB.fb_video(_file(tmp_path), TITLE, "d") == "V1"
    fins = [p for p in posts if p["upload_phase"] == "finish"]
    assert len(fins) == 2 and "is_ai_generated" in fins[0] and "is_ai_generated" not in fins[1]
    assert len([m for m in logs if "is_ai_generated is not allowed" in m]) == 1


def test_offline_stand_in_with_the_ai_label_refused_goes_out_once_without_it(monkeypatch, tmp_path):
    monkeypatch.setitem(PUB.FAKE_FAULTS, "facebook", {"ai_refused": True})
    monkeypatch.setattr(PUB, "S", lambda k, *a: True if k == "META_AI_LABEL_ON" else "x")
    vid = PUB.fb_video(_file(tmp_path), TITLE, "d", None, "LAI")
    assert "is_ai_generated" not in PUB._fake_get("facebook", vid).get("sent", {}) and PUB.fb_read(vid)


def test_a_cover_too_large_for_the_thumb_field_is_left_off_and_the_film_still_goes(tmp_path):
    big = tmp_path / "big.jpg"; big.write_bytes(b"x" * (REL.FB_THUMB_MAX + 1)); ok = tmp_path / "ok.jpg"; ok.write_bytes(b"x" * 10)
    assert REL._fb_film_cover({"cover": str(big)}, str(tmp_path)) is None
    assert REL._fb_film_cover({"cover": str(ok)}, str(tmp_path)) == str(ok)
