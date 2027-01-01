"""K74 (1 Jan 2027): the whole film on our Facebook page gets the .srt that goes to YouTube, once Facebook has taken the film."""
import datetime as dt

import pytest
from whatifs import core, publish as PUB, release as REL, comicfilm as CF, meta_keys as MK, setfilm as SF

NOW = dt.datetime(2027, 1, 2, 12, 0, tzinfo=dt.timezone.utc)
H = lambda n: dt.timedelta(hours=n)
SRT = "1\n00:00:00,000 --> 00:00:01,000\nhello\n"


@pytest.fixture
def box(monkeypatch, tmp_path):
    """The offline page with one whole film taken, its caption file, every call and log line kept."""
    b = {"calls": [], "logs": [], "says": (True, ""), "taken": True, "srt": str(tmp_path / "words.srt"), "dead": []}
    open(b["srt"], "w").write(SRT)
    def captions(vid, path):
        b["calls"].append((vid, open(path).read()))
        if b["says"] == "killed": raise KeyboardInterrupt
        return b["says"]
    monkeypatch.setattr(PUB, "fb_captions", captions)
    monkeypatch.setattr(PUB, "meta_ready", lambda: True)
    monkeypatch.setattr(PUB, "fb_read", lambda vid: {"published": b["taken"], "permalink": ""})
    monkeypatch.setattr(CF, "_srt", lambda fid, wd: b["srt"])
    monkeypatch.setattr(MK, "mark_dead", lambda *a, **k: b["dead"].append(a))
    monkeypatch.setattr(REL, "log", lambda text, level="INFO", *a, **k: b["logs"].append((level, str(text))))
    core.store().append("Specials", [{"ts": core.iso(NOW - H(30)), "id": "LF1", "kind": SF.KIND, "format": "comic", "title": "A film", "yt_id": "vidLF1", "status": "POSTED", "file": ""}])
    return b


def _sent(hours=1, fid="LF1"): REL._save(fid, "facebook", NOW - H(hours), kind="film", native_id="FBV1", state=REL.DONE)
def _rec(): return next(r for r in REL.records("LF1") if r.get("kind") == "film")
def _warns(b): return [t for level, t in b["logs"] if level == "WARN"]


def test_taken_once_and_never_again(box):
    _sent()
    assert REL.fb_film_captions(NOW) == ["LF1"] and box["calls"] == [("FBV1", SRT)]
    assert REL.fb_film_captions(NOW + H(30)) == [] and len(box["calls"]) == 1
    assert _rec()["receipts"]["captions"][0] == REL.SENT and _rec()["state"] == REL.DONE


def test_no_try_while_facebook_is_still_taking_the_film(box):
    _sent(); box["taken"] = False
    REL.fb_film_captions(NOW)
    assert box["calls"] == [] and "captions" not in _rec()["receipts"]
    box["taken"] = True
    assert REL.fb_film_captions(NOW + H(1)) == ["LF1"]


def test_refused_twice_is_one_warn_line_and_nothing_else(box):
    _sent(); box["says"] = (False, "(#100) no")
    cards = len(core.store().rows("Owner_Actions"))
    REL.fb_film_captions(NOW); REL.fb_film_captions(NOW + H(23))
    assert len(box["calls"]) == 1 and _warns(box) == []
    for h in (24, 25, 49, 200): REL.fb_film_captions(NOW + H(h))
    assert len(box["calls"]) == 2 and len(_warns(box)) == 1
    assert _rec()["state"] == REL.DONE and _rec()["receipts"]["captions"][0] == REL.REFUSED
    assert box["dead"] == [] and len(core.store().rows("Owner_Actions")) == cards


def test_the_second_try_is_made_when_the_first_was_near_the_seventh_day(box):
    _sent(hours=167); box["says"] = (False, "no")
    REL.fb_film_captions(NOW); REL.fb_film_captions(NOW + H(24))
    assert len(box["calls"]) == 2


def test_a_job_killed_after_the_film_and_before_the_captions_sends_the_film_once(box, monkeypatch):
    sends = []
    REL._save("LF1", "facebook", NOW - H(5), kind="film", state=REL.SENDING, tries=1, checked=core.iso(NOW - H(5)), sent={"container": "FBV1"})
    monkeypatch.setattr(PUB, "fb_video", lambda *a, **k: sends.append(a))
    monkeypatch.setattr(PUB, "fb_page_videos", lambda: [{"id": "FBV1", "title": "A film", "permalink": ""}])
    from whatifs import shown as SHOWN
    monkeypatch.setattr(SHOWN, "long_films", lambda now: [(core.store().rows("Specials")[0], NOW - H(30))])
    assert REL.fb_film(NOW)["found"] == "FBV1"
    assert REL.fb_film_captions(NOW) == ["LF1"] and len(box["calls"]) == 1
    REL.fb_film(NOW + H(3))                                                          # the next pass: the film is on record, nothing is sent again
    assert sends == []


def test_a_job_killed_inside_a_try_has_used_it(box):
    _sent(); box["says"] = "killed"
    for h in (0, 24):
        with pytest.raises(KeyboardInterrupt): REL.fb_film_captions(NOW + H(h))
    box["says"] = (True, "")
    REL.fb_film_captions(NOW + H(48)); REL.fb_film_captions(NOW + H(72))
    assert len(box["calls"]) == 2 and len(_warns(box)) == 1


def test_a_film_a_person_put_up_gets_none(box):
    row = core.store().rows("Specials")[0]      # job 124 (2): a title counts with the film's time and length
    assert REL._fb_film_found("LF1", NOW, [{"id": "HAND", "title": "A film", "created_time": core.iso(NOW - H(1))}], None, "A film", row)["found"] == "HAND"
    REL.fb_film_captions(NOW)
    assert box["calls"] == []


@pytest.mark.parametrize("srt", ["", "/nowhere/words.srt"])
def test_no_file_no_call(box, srt):
    _sent(); box["srt"] = srt
    assert REL.fb_film_captions(NOW) == [] and box["calls"] == [] and _warns(box) == []
    assert _rec()["receipts"]["captions"][0] == REL.OFF


def test_a_film_sent_eight_days_ago_gets_none(box):
    _sent(hours=8 * 24)
    REL.fb_film_captions(NOW)
    assert box["calls"] == []


def test_nothing_in_a_pause_or_with_the_cell_off(box, monkeypatch):
    _sent(); monkeypatch.setattr(core, "pause_state", lambda: (True, ""))
    REL.fb_film_captions(NOW)
    monkeypatch.setattr(core, "pause_state", lambda: (False, "")); core.set_setting("FB_FILM_ON", "FALSE")
    REL.fb_film_captions(NOW)
    assert box["calls"] == []


def test_a_set_films_file_is_its_kept_words(monkeypatch, tmp_path):
    from whatifs import setplan as SPL
    core.store().append("Specials", [{"id": "SET1", "kind": SF.KIND, "format": "set"}])
    monkeypatch.setattr(SPL, "sets", lambda: [{"id": "S", "over": "SET1"}])
    def back(p, wd, only=""):
        open(f"{wd}/words.srt", "w").write(SRT); return {"words": {}}
    monkeypatch.setattr(SF, "_back", back)
    assert open(REL._fb_film_srt("SET1")).read() == SRT
    monkeypatch.setattr(SF, "_back", lambda *a, **k: {})
    assert REL._fb_film_srt("GONE") == ""


def test_the_request_is_the_one_meta_describes_and_a_refusal_touches_no_key(monkeypatch, tmp_path):
    p = tmp_path / "words.srt"; p.write_text(SRT); seen = {}; dead = []
    class Reply:
        def json(self): return {"error": {"code": 190, "message": "no"}}
    def post(url, headers=None, data=None, files=None, timeout=None):
        seen.update(url=url, data=data, name=files["captions_file"][0]); return Reply()
    monkeypatch.setattr(PUB, "FAKE", False)
    monkeypatch.setattr(PUB.requests, "post", post)
    monkeypatch.setattr(MK, "mark_dead", lambda *a, **k: dead.append(a))
    assert PUB.fb_captions("123", str(p)) == (False, "no")
    assert seen["url"].endswith("/123/captions") and seen["data"] == {"default_locale": "en_US"} and seen["name"] == "film.en_US.srt" and dead == []
