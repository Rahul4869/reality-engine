"""Job 115 (hostile reading of update 3), finding: release.fb_film takes a page video whose finish Facebook did not answer (publish.Unsure: "it is asked again, not sent again") as a failed try, and
two hours later sends the whole film again wherever the page's list does not show the first one yet. RED until mended. No key, no network; every id is invented."""
import datetime as dt

from whatifs import publicdoor as DOOR, publish as PUB, release as REL, shown as SHOWN

NOW = dt.datetime(2027, 2, 3, 12, 0, tzinfo=dt.timezone.utc)


def test_a_page_video_facebook_did_not_answer_about_is_asked_again_never_sent_again(monkeypatch, tmp_path):
    film = tmp_path / "film.mp4"; film.write_bytes(b"film")
    row = {"id": "FILMX", "title": "An invented title", "yt_id": "AAAAAAAAAAA", "file": str(film)}
    monkeypatch.setattr(SHOWN, "long_films", lambda now: [(row, NOW - dt.timedelta(days=2))])
    monkeypatch.setattr(REL, "_fb_blocked", lambda now: "")
    monkeypatch.setattr(REL, "_fb_film_text", lambda row: "words")
    monkeypatch.setattr(REL, "_fb_film_cover", lambda row, wd: None)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    monkeypatch.setattr(PUB, "fb_page_videos", lambda: [])                      # the page's list does not show the video yet
    monkeypatch.setattr(PUB, "reel_out", lambda platform, box: (_ for _ in ()).throw(PUB.Unsure("Facebook has not said yet")))
    sent = []
    def fb_video(path, title, description, cover=None, ref=None, before=None):
        sent.append(title); before({"container": "FBV1", "at": "2027-02-03T12:00:00Z"})
        raise PUB.Unsure("Facebook has not said yet whether the video went out: it is asked again, not sent again")
    monkeypatch.setattr(PUB, "fb_video", fb_video)
    REL.fb_film(NOW)
    REL.fb_film(NOW + dt.timedelta(hours=3))
    assert len(sent) == 1, f"the whole film went to the Facebook page {len(sent)} times"


def _page(monkeypatch, tmp_path, said):
    film = tmp_path / "film.mp4"; film.write_bytes(b"film"); row = {"id": "FILMX", "title": "An invented title", "yt_id": "AAAAAAAAAAA", "file": str(film)}; sent = []
    for o, k, v in ((SHOWN, "long_films", lambda now: [(row, NOW - dt.timedelta(days=2))]), (REL, "_fb_blocked", lambda now: ""), (REL, "_fb_film_text", lambda row: "words"), (REL, "_fb_film_cover", lambda row, wd: None),
                    (DOOR, "may_go_public", lambda *a, **k: (True, "")), (PUB, "fb_page_videos", lambda: []), (PUB, "reel_out", said), (PUB, "fb_read", lambda v: {})): monkeypatch.setattr(o, k, v)
    return sent


def test_a_job_killed_in_the_finish_call_asks_facebook_first(monkeypatch, tmp_path):
    asked = []; sent = _page(monkeypatch, tmp_path, lambda platform, box: asked.append(box["container"]) or "FBV1")
    class Killed(BaseException): pass
    def fb_video(path, title, description, cover=None, ref=None, before=None):
        sent.append(title); before({"container": "FBV1", "at": "2027-02-03T12:00:00Z"}); raise Killed()
    monkeypatch.setattr(PUB, "fb_video", fb_video)
    try: REL.fb_film(NOW)
    except Killed: pass
    got = REL.fb_film(NOW + dt.timedelta(hours=3))
    assert asked == ["FBV1"] and len(sent) == 1 and got["ok"] and got["video"] == "FBV1"


def test_a_job_killed_before_anything_was_finished_sends_it_again(monkeypatch, tmp_path):
    sent = _page(monkeypatch, tmp_path, lambda platform, box: (_ for _ in ()).throw(AssertionError("nothing was finished: nothing to ask")))
    class Killed(BaseException): pass
    def fb_video(path, title, description, cover=None, ref=None, before=None):
        sent.append(title)
        if len(sent) == 1: raise Killed()
        return "FBV2"
    monkeypatch.setattr(PUB, "fb_video", fb_video)
    try: REL.fb_film(NOW)
    except Killed: pass
    got = REL.fb_film(NOW + dt.timedelta(hours=3)); assert len(sent) == 2 and got["ok"]
