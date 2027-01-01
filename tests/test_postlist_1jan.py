"""JOB 110: one strict list for every post, and what is missing is made (whatifs/postlist.py). Offline, WI_FAKE=1, invented posts."""
import datetime as dt, json

import pytest
from whatifs import core, manage as MG, postlist as PL, publish as PUB, release as REL
from whatifs.release import DRIFT, FIXED, KEPT, WAITING

T = dt.datetime(2027, 1, 3, 10, 0, tzinfo=dt.timezone.utc)
LID = "SC20270101090000"
SCRIPT = "Hello there friend. Come with me now."
MAP = json.dumps([[0.0, 2.0, 0, "", False, "Hello there friend."], [2.0, 4.0, 1, "", False, "Come with me now."]])


def _film():
    core.store().append("Specials", [{"ts": core.iso(T - dt.timedelta(days=2)), "id": LID, "kind": "setfilm", "format": "comic", "title": "What if the moon stayed?", "yt_id": "vidLONG01", "status": "POSTED"}])


def _short(sid="SH1", yt="vidSHORT1", ig="", fb="", film=True, **more):
    row = {"ts": core.iso(T), "id": sid, "kind": "short", "format": "D", "title": "The moon waits for you", "yt_id": yt, "ig": ig, "fb": fb, "status": "POSTED", "script": SCRIPT, "line_map": MAP,
           "cover": "drive:cov1", "made": core.iso(T), **({"slate": f"story:{LID}.2", "turns": f"story_scene_of={LID};story_scene=2;tease=a;tease_at=30.00;tease_line="} if film else {"hook": "story"}), **more}
    core.store().append("Specials", [row])
    from whatifs import release as REL
    for plat, nid in (("youtube", yt), ("instagram", ig), ("facebook", fb)):
        if nid: REL._save(sid, plat, T, state="DONE", native_id=nid)      # the program put it up (a film a person posted whole is never written to)
    return row


def _on_youtube(vid, captions=False, playlist="", description="Full story: https://youtu.be/vidLONG01", ai=True, title="The moon waits for you"):
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": title, "description": description, "tags": ["moon"], "categoryId": "24", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
                                        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": ai}}, thumbnail="cov1.jpg",
                  **({"captions": "words.srt"} if captions else {}), **({"playlist": playlist} if playlist else {}))


@pytest.fixture
def on(setting, monkeypatch):
    setting("POST_LIST_ON", "TRUE"); setting("OWN_COMMENT_STATE", json.dumps([{"short": "SH1", "cid": "C1", "yt": "vidSHORT1"}]))
    monkeypatch.setattr(MG, "paused", lambda: False)
    sent = []
    real = PUB.yt_captions; monkeypatch.setattr(PUB, "yt_captions", lambda vid, srt: sent.append(("captions", vid)) or real(vid, srt))
    realp = PUB.yt_playlist; monkeypatch.setattr(PUB, "yt_playlist", lambda vid, name, d="": sent.append(("playlist", vid)) or realp(vid, name, d))
    monkeypatch.setattr(PUB, "yt_set_title", lambda *a, **k: pytest.fail("a public post's title is never changed here"))
    monkeypatch.setattr(PUB, "yt_dress", lambda *a, **k: pytest.fail("a public post's words are never written over"))
    return sent


def rows(key=None): return [dict(r, ev=json.loads(r["evidence"])) for r in core.store().rows("Feature_Ledger") if r.get("stage") == PL.STAGE and (key is None or r.get("episode_id") == key)]


def test_a_short_public_without_its_captions_gets_them_once_and_the_row_says_so(on):
    _film(); row = _short(); _on_youtube("vidSHORT1", playlist=PL._want(row, "yt_short")["playlist"], ai=REL.ai_answer(row))      # READ3 2: uploaded with release's own answer (release._one)
    PL.tick(T + dt.timedelta(hours=2, minutes=5))
    got = rows("yt_short:vidSHORT1"); assert len(got) == 1 and got[0]["ev"]["look"] == 2
    assert got[0]["ev"]["parts"]["captions"][0] == FIXED and got[0]["ev"]["sent"] == {"captions": 1} and on == [("captions", "vidSHORT1")]
    assert got[0]["status"] == "whole" and got[0]["ev"]["line"] == "whole"
    PL.tick(T + dt.timedelta(hours=3)); assert len(rows("yt_short:vidSHORT1")) == 1 and on == [("captions", "vidSHORT1")]      # the second run sends nothing again
    PL.tick(T + dt.timedelta(hours=25)); last = rows("yt_short:vidSHORT1")[-1]
    assert last["ev"]["look"] == 24 and last["ev"]["parts"]["captions"][0] == KEPT and last["ev"]["sent"] == {} and on == [("captions", "vidSHORT1")]

def test_a_part_that_stays_empty_is_sent_three_times_in_all_then_named(on, monkeypatch):
    _film(); row = _short(); _on_youtube("vidSHORT1", playlist=PL._want(row, "yt_short")["playlist"])
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"youtube": {"refuse": ("captions",)}})
    for h in (3, 25, 73): PL.tick(T + dt.timedelta(hours=h))
    got = rows("yt_short:vidSHORT1"); assert [r["ev"]["look"] for r in got] == [2, 24, 72] and len(on) == 3
    assert "named: 3 tries" in got[-1]["ev"]["parts"]["captions"][1] and got[-1]["status"] == "open" and got[-1]["ev"]["line"].startswith("missing captions since ")

def test_a_reel_whose_platform_does_not_answer_waits_and_is_not_called_missing(on):
    _film(); _short(yt="", ig="IGM1")
    PL.tick(T + dt.timedelta(hours=3)); got = rows("ig_reel:IGM1")
    assert len(got) == 1 and got[0]["status"] == "waiting" and all(v[0] == WAITING for v in got[0]["ev"]["parts"].values())
    assert "missing" not in got[0]["ev"]["line"] and got[0]["ev"]["line"].startswith("waiting for ")

def test_the_24_hour_look_after_a_pause_of_two_days_happens_once_not_twice(on, monkeypatch):
    _film(); row = _short(); _on_youtube("vidSHORT1", captions=True, playlist=PL._want(row, "yt_short")["playlist"])
    PL.tick(T + dt.timedelta(hours=3))
    monkeypatch.setattr(MG, "paused", lambda: True)
    for h in range(4, 51, 6): assert PL.tick(T + dt.timedelta(hours=h)) == 0
    monkeypatch.setattr(MG, "paused", lambda: False)
    PL.tick(T + dt.timedelta(hours=51)); PL.tick(T + dt.timedelta(hours=52)); PL.tick(T + dt.timedelta(hours=60))
    assert [r["ev"]["look"] for r in rows("yt_short:vidSHORT1")] == [2, 24]
    PL.tick(T + dt.timedelta(hours=75)); assert [r["ev"]["look"] for r in rows("yt_short:vidSHORT1")] == [2, 24, 72]

def test_a_late_run_makes_only_the_newest_look_that_is_due():
    assert PL.due(T, [], T + dt.timedelta(hours=80)) == 72 and PL.due(T, [72], T + dt.timedelta(hours=90)) is None
    assert PL.due(T, [2], T + dt.timedelta(hours=30)) == 24 and PL.due(T, [], T + dt.timedelta(hours=1)) is None and PL.due(None, [], T) is None

def test_a_public_post_s_title_cover_and_audience_are_read_and_named_never_changed(on):
    _film(); row = _short(); _on_youtube("vidSHORT1", captions=True, playlist=PL._want(row, "yt_short")["playlist"], title="A title someone typed")
    PUB._fake_put("youtube", "vidSHORT1", thumbnail=None)
    PL.tick(T + dt.timedelta(hours=3)); ev = rows("yt_short:vidSHORT1")[0]["ev"]
    assert PUB.yt_read("vidSHORT1")["title"] == "A title someone typed" and ev["parts"]["title"] == [KEPT, "never changed here"] and ev["parts"]["cover"][0] == DRIFT and "left as it is" in ev["parts"]["cover"][1]

def test_a_short_of_a_story_of_its_own_is_not_blamed_for_the_missing_link(on):
    core.set_setting("OWN_COMMENT_STATE", json.dumps([{"short": "SH2", "cid": "C2"}]))
    row = _short("SH2", "vidOWN2", film=False); _on_youtube("vidOWN2", captions=True, playlist=PL._want(row, "yt_short")["playlist"], description="A story of its own")
    PL.tick(T + dt.timedelta(hours=3)); ev = rows("yt_short:vidOWN2")[0]["ev"]
    assert ev["parts"]["film_link"][0] == PL.NA and "film_link" not in ev["line"] and rows("yt_short:vidOWN2")[0]["status"] == "whole"

def test_a_scene_short_whose_long_film_is_named_nowhere_says_so(on):
    core.set_setting("OWN_COMMENT_STATE", "[]")
    _film(); row = _short(); _on_youtube("vidSHORT1", captions=True, playlist=PL._want(row, "yt_short")["playlist"], description="no link here")
    PL.tick(T + dt.timedelta(hours=3)); ev = rows("yt_short:vidSHORT1")[0]["ev"]
    assert ev["parts"]["film_link"][0] == DRIFT and ev["parts"]["first_comment"][0] == WAITING

def test_a_film_a_person_posted_whole_is_read_and_never_written_to(on, monkeypatch):
    from whatifs import release as REL
    _film(); _short(); _on_youtube("vidSHORT1"); REL._save("SH1", "youtube", T, note=REL.PUT_UP)
    PL.tick(T + dt.timedelta(hours=3)); ev = rows("yt_short:vidSHORT1")[0]["ev"]
    assert on == [] and ev["sent"] == {} and ev["parts"]["captions"][0] == DRIFT

def test_paused_nothing_is_sent(on, monkeypatch):
    _film(); _short(); _on_youtube("vidSHORT1")
    monkeypatch.setattr(MG, "paused", lambda: True)
    assert PL.tick(T + dt.timedelta(hours=3)) == 0 and on == [] and rows() == []

def test_switched_off_nothing_is_read(on, setting, monkeypatch):
    setting("POST_LIST_ON", "FALSE"); _film(); _short(); monkeypatch.setattr(PUB, "yt_read", lambda *a: pytest.fail("nothing is read while it is off"))
    assert PL.tick(T + dt.timedelta(hours=3)) == 0 and rows() == []

def test_before_its_hour_the_list_is_read_once_and_no_post_is_held(on, monkeypatch):
    from whatifs import release as REL
    _film(); _short(status="UPLOAD_PENDING", yt_id=""); REL.queue("SH1", T)
    PL.tick(T); PL.tick(T + dt.timedelta(hours=1)); assert len(rows("yt_short:SH1")) == 1
    ev = rows("yt_short:SH1")[0]["ev"]; assert ev["look"] == "before" and ev["parts"]["captions"][0] == FIXED and set(ev["parts"]) == set(PL.parts_of("yt_short"))
    assert next(r for r in core.store().rows("Specials") if r["id"] == "SH1")["status"] == "UPLOAD_PENDING"      # no new hold: the row is as it was

def test_the_numbers_are_copied_from_what_is_kept_and_no_judge_is_asked(on, monkeypatch):
    from whatifs import daytwo as D2, models as M
    monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("no judge")); _film(); row = _short(); _on_youtube("vidSHORT1", captions=True, playlist=PL._want(row, "yt_short")["playlist"])
    core.store().append("Reach", [{"video_id": "vidSHORT1", "date": "2027-01-03", "impressions": "1200", "ctr": "4.5"}])
    core.store().append("Lifetime", [{"video_key": "SH1", "kind": "short", "at3": "71"}])
    PL.tick(T + dt.timedelta(hours=73)); n = rows("yt_short:vidSHORT1")[-1]["ev"]["numbers"]
    assert n == {"shown": 1200, "clicked": 4.5, "stayed": "71"}

def test_every_kind_has_its_list_and_the_dashboard_line(on):
    assert {k for k, _p, _x in PL.LISTS} == {"yt_long", "yt_short", "ig_reel", "fb_reel", "fb_long"}
    _film(); row = _short(fb="FBV1"); _on_youtube("vidSHORT1", captions=True, playlist=PL._want(row, "yt_short")["playlist"])
    PUB._fake_put("facebook", "FBV1", sent={"description": "The moon waits. Full story: https://youtu.be/vidLONG01", "video_state": "PUBLISHED"})
    PL.tick(T + dt.timedelta(hours=3)); b = dict(PL.board())
    assert b["fb_reel:FBV1"] == "whole" and b["yt_short:vidSHORT1"] == "whole" and "yt_long:vidLONG01" in b


def test_the_first_day_reads_only_the_last_days_a_few_a_tick_and_never_the_uploads_units(on, setting, monkeypatch):
    from whatifs import drift as DR; setting("YT_QUOTA_ON", "TRUE")
    for k in range(5): _short(f"SHN{k}", yt=f"vidNEW{k}00", film=False, made=core.iso(T)); _on_youtube(f"vidNEW{k}00")
    _short("SHOLD", yt="vidOLD0001", film=False, made=core.iso(T - dt.timedelta(days=40))); _on_youtube("vidOLD0001")
    from whatifs import shown as SHOWN
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {str(r["id"]): T - dt.timedelta(days=40) if r["id"] == "SHOLD" else T for r in rows})
    monkeypatch.setattr(DR, "yt_left", lambda b, now=None: 1000); assert PL.tick(T + dt.timedelta(hours=3)) == 0 and rows() == []      # what is left is the day's uploads'
    monkeypatch.setattr(DR, "yt_left", lambda b, now=None: 9000)
    assert [PL.tick(T + dt.timedelta(hours=3, minutes=m)) for m in (1, 11, 21)] == [PL.TICK_MOST, 2, 0] and rows("yt_short:vidOLD0001") == []


def test_the_dashboard_says_in_one_plain_line_what_lacks_where(on, monkeypatch):
    from whatifs import dash as D
    assert PL.board_line(T) == ""
    row = _short(film=False, ig="", fb="777000111"); _on_youtube("vidSHORT1", captions=True, playlist=PL._want(row, "yt_short")["playlist"])
    PL.look("yt_short:vidSHORT1", "yt_short", "vidSHORT1", row, T, 2, T + dt.timedelta(hours=3))
    said = D._posts_line(T + dt.timedelta(hours=4)); assert said.startswith("Posts of the last 7 days: 1 read back, each has all"), said
    monkeypatch.setattr(PUB, "fb_read", lambda pid: {"description": "", "published": True})
    PL.look("fb_reel:777000111", "fb_reel", "777000111", row, T, 2, T + dt.timedelta(hours=3))
    said = D._posts_line(T + dt.timedelta(hours=4)); assert "1 lack something" in said and "on Facebook lacks its words" in said and "The moon waits" in said, said
