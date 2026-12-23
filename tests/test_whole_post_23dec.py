"""His items 1195 and 1200 (23 Dec 2026): a film counts as posted only when every part of it was read back from YouTube, and a film that is up already is finished without a hand.
Only what is empty or wrong is set; his title and his own words stay. Fake mode, no keys, no network."""
import json, os
import pytest
from whatifs import core, publish as PUB, wholefilm as WF

WANT = {"title": "What If Your Shadow Left?", "description": "What if your shadow left you for one day?\n\n#whatif", "tags": ["what if your shadow left", "shadow", "what if"], "category": "24", "playlist": "What If Stories"}


def _up(vid="ytHAND1", **got):
    """A film he uploaded by hand: his title, nothing else (offline stand-in)."""
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": got.pop("title", "What if your shadow left?"), "description": got.pop("description", ""), "tags": got.pop("tags", []), "categoryId": got.pop("category", "22")},
                                        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": got.pop("kids", False)}}, **got)
    return vid


def _files(tmp_path):
    from PIL import Image
    c, s = str(tmp_path / "cover.jpg"), str(tmp_path / "film.srt"); Image.new("RGB", (108, 192), (200, 120, 60)).save(c)
    with open(s, "w", encoding="utf-8", newline="\n") as f: f.write("1\n00:00:00,000 --> 00:00:01,500\nWhat if your shadow left?\n")
    return c, s


# ------------------------------------------------------------------ what has to be set, and what is left alone
def test_only_what_is_empty_or_wrong_is_set_and_never_the_title():
    got = {"title": "his own title", "description": "", "tags": [], "category": "22", "kids": False, "language": None, "audio_language": None, "ai": None}
    todo = PUB.finish_fields(got, WANT)
    assert todo == {"description": WANT["description"], "tags": WANT["tags"], "category": "24", "language": "en", "audio_language": "en"} and "title" not in todo


def test_his_own_words_and_tags_stay_and_only_missing_tags_are_added():
    got = {"title": "x", "description": "his own words", "tags": ["My Tag", "Shadow"], "category": "24", "kids": False, "language": "en", "audio_language": "en"}
    assert PUB.finish_fields(got, WANT) == {"tags": ["My Tag", "Shadow", "what if your shadow left", "what if"]}


def test_a_film_with_everything_asks_for_nothing():
    got = {"title": "x", "description": "d", "tags": WANT["tags"], "category": "24", "kids": False, "language": "en-GB", "audio_language": "en"}
    assert PUB.finish_fields(got, WANT) == {}


def test_full_tags_are_left_as_they_are():
    full = [f"tag number {i:02d} is long enough" for i in range(17)]
    got = {"title": "x", "description": "d", "tags": full, "category": "24", "kids": False, "language": "en", "audio_language": "en"}
    assert PUB.finish_fields(got, WANT) == {}


def test_made_for_kids_is_put_right_and_the_ai_answer_only_when_one_is_given():
    got = {"title": "x", "description": "d", "tags": WANT["tags"], "category": "24", "kids": True, "language": "en", "audio_language": "en", "ai": None}
    assert PUB.finish_fields(got, WANT) == {"kids": False}
    assert PUB.finish_fields(dict(got, kids=False), dict(WANT, ai=True)) == {"ai": True} and PUB.finish_fields(dict(got, kids=False), dict(WANT, ai=False)) == {}


# ------------------------------------------------------------------ the one call to YouTube
class _R:
    def __init__(self, js, code=200): self._js, self.status_code, self.text = js, code, json.dumps(js)
    def json(self): return self._js


def _web(monkeypatch, answer, put=None):
    asked = []
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB.requests, "get", lambda url, **k: (asked.append(("GET", url, k.get("params"))), answer(url, k.get("params") or {}))[1])
    monkeypatch.setattr(PUB.requests, "put", lambda url, **k: (asked.append(("PUT", url, k.get("json"))), put or _R({}))[1])
    return asked


SNIP = {"title": "his own title", "description": "", "categoryId": "22", "channelId": "c", "thumbnails": {}}
STAT = {"privacyStatus": "public", "embeddable": True, "license": "youtube", "selfDeclaredMadeForKids": False}


def test_one_update_sends_his_title_back_untouched_and_leaves_the_status_alone(monkeypatch):
    asked = _web(monkeypatch, lambda url, q: _R({"items": [{"snippet": dict(SNIP), "status": dict(STAT)}]}))
    assert PUB.yt_finish("ytX", WANT) == ["audio_language", "category", "description", "language", "tags"]
    puts = [a for a in asked if a[0] == "PUT"]; assert len(puts) == 1 and puts[0][1].endswith("videos?part=snippet")
    sn = puts[0][2]["snippet"]; assert sn == {"title": "his own title", "description": WANT["description"], "tags": WANT["tags"], "categoryId": "24", "defaultLanguage": "en", "defaultAudioLanguage": "en"} and "status" not in puts[0][2]


def test_the_status_goes_along_whole_when_made_for_kids_is_wrong(monkeypatch):
    asked = _web(monkeypatch, lambda url, q: _R({"items": [{"snippet": dict(SNIP), "status": dict(STAT, selfDeclaredMadeForKids=True, publishAt="2027-01-04T10:00:00Z", privacyStatus="private")}]}))
    PUB.yt_finish("ytX", WANT); p = next(a for a in asked if a[0] == "PUT")
    assert p[1].endswith("videos?part=snippet,status") and p[2]["status"]["selfDeclaredMadeForKids"] is False and p[2]["status"]["privacyStatus"] == "private" and p[2]["status"]["publishAt"] == "2027-01-04T10:00:00Z"


def test_nothing_to_set_sends_nothing_and_a_refusal_or_an_unread_film_is_none(monkeypatch):
    whole = {"title": "t", "description": "d", "tags": WANT["tags"], "categoryId": "24", "defaultLanguage": "en", "defaultAudioLanguage": "en"}
    asked = _web(monkeypatch, lambda url, q: _R({"items": [{"snippet": whole, "status": dict(STAT)}]})); assert PUB.yt_finish("ytX", WANT) == [] and not [a for a in asked if a[0] == "PUT"]
    _web(monkeypatch, lambda url, q: _R({"items": [{"snippet": dict(SNIP), "status": dict(STAT)}]}), put=_R({"error": {}}, 400)); assert PUB.yt_finish("ytX", WANT) is None
    asked = _web(monkeypatch, lambda url, q: _R({"items": []})); assert PUB.yt_finish("ytX", WANT) is None and not [a for a in asked if a[0] == "PUT"]


# ------------------------------------------------------------------ the read-back of the three parts nobody read
def test_the_read_back_says_whether_a_cover_of_our_own_is_set(monkeypatch):
    for has, want in ((True, True), (False, False), (None, None)):
        cd = {"definition": "hd"} if has is None else {"definition": "hd", "hasCustomThumbnail": has}
        _web(monkeypatch, lambda url, q, cd=cd: _R({"items": [{"snippet": dict(SNIP), "status": dict(STAT), "contentDetails": cd}]})); assert PUB.yt_read("ytX")["cover"] is want


def test_youtubes_own_captions_are_not_our_caption_file(monkeypatch):
    track = lambda kind, lang: {"snippet": {"trackKind": kind, "language": lang}}
    for items, want in (([], False), ([track("asr", "en")], False), ([track("ASR", "en")], False), ([track("standard", "es")], False), ([track("asr", "en"), track("standard", "en-US")], True)):
        _web(monkeypatch, lambda url, q, items=items: _R({"items": items})); assert PUB.yt_has("ytX")["captions"] is want, items
    _web(monkeypatch, lambda url, q: _R({"error": {}}, 403)); assert PUB.yt_has("ytX")["captions"] is None      # not read: never "there", never "missing"


def test_the_playlist_is_asked_for_this_very_film(monkeypatch):
    def answer(there):
        return lambda url, q: _R({"items": [{"id": "PL9", "snippet": {"title": "What If Stories"}}]}) if "playlists" in url else _R({"items": [{"id": "i"}] if there else []}) if "playlistItems" in url else _R({"items": []})
    asked = _web(monkeypatch, answer(True)); assert PUB.yt_has("ytX", "What If Stories")["playlist"] is True
    q = next(a for a in asked if "playlistItems" in a[1]); assert "videoId=ytX" in q[1] and "playlistId=PL9" in q[1]
    _web(monkeypatch, answer(False)); assert PUB.yt_has("ytX", "What If Stories")["playlist"] is False
    _web(monkeypatch, answer(True)); assert PUB.yt_has("ytX", "A list that is not there")["playlist"] is False


# ------------------------------------------------------------------ a film that is up is finished, once, and judged by what YouTube shows
def test_a_film_he_uploaded_by_hand_gets_every_missing_part_and_the_second_pass_sends_nothing(tmp_path, monkeypatch):
    vid = _up(); cov, srt = _files(tmp_path); rc = WF.finish(vid, WANT, cov, srt); ok, left = WF.whole(rc)
    assert ok and not left and set(rc) == set(WF.PARTS), rc
    got = PUB.yt_read(vid); assert got["title"] == "What if your shadow left?" and got["tags"] == WANT["tags"] and got["category"] == "24" and got["description"] == WANT["description"]
    for f in ("yt_finish", "yt_thumbnail", "yt_captions", "yt_playlist"): monkeypatch.setattr(PUB, f, lambda *a, f=f, **k: pytest.fail(f"{f} was sent again"))
    assert WF.whole(WF.finish(vid, WANT, cov, srt)) == (True, [])


def test_his_own_cover_stays(tmp_path, monkeypatch):
    vid = _up(thumbnail="his.jpg"); cov, srt = _files(tmp_path); monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: pytest.fail("his cover was replaced"))
    assert WF.whole(WF.finish(vid, WANT, cov, srt))[0]


@pytest.mark.parametrize("part", ["cover", "captions"])
def test_a_part_that_was_never_made_is_missing_and_named(tmp_path, part):
    vid = _up("ytMISS" + part); cov, srt = _files(tmp_path); rc = WF.finish(vid, WANT, "" if part == "cover" else cov, "" if part == "captions" else srt)
    ok, left = WF.whole(rc); assert not ok and left == [part], rc


@pytest.mark.parametrize("fault,part", [("thumbnail", "cover"), ("captions", "captions"), ("playlist", "playlist"), ("finish", "tags")])
def test_a_part_youtube_refused_is_missing_and_named(tmp_path, monkeypatch, fault, part):
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": (fault,)}); vid = _up("ytREF" + fault); cov, srt = _files(tmp_path)
    ok, left = WF.whole(WF.finish(vid, WANT, cov, srt)); assert not ok and part in left


def test_a_film_youtube_does_not_show_is_not_judged_and_nothing_is_sent(tmp_path, monkeypatch):
    cov, srt = _files(tmp_path)
    for f in ("yt_finish", "yt_thumbnail", "yt_captions", "yt_playlist"): monkeypatch.setattr(PUB, f, lambda *a, f=f, **k: pytest.fail(f"{f} was sent to a film nobody saw"))
    rc = WF.finish("ytNOWHERE", WANT, cov, srt); assert WF.whole(rc)[0] is False and {v[0] for v in rc.values()} == {"WAITING"}


def test_the_cover_waits_while_youtube_still_works_on_the_film(tmp_path, monkeypatch):
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"processing": True}); vid = _up("ytPROC"); cov, srt = _files(tmp_path)
    rc = WF.finish(vid, WANT, cov, srt); assert rc["cover"][0] == "WAITING" and WF.whole(rc) == (False, ["cover"])


def test_a_cover_youtube_says_nothing_about_is_never_replaced_on_a_guess(tmp_path, monkeypatch):
    vid = _up("ytMUTE"); cov, srt = _files(tmp_path); read = PUB.yt_read; monkeypatch.setattr(PUB, "yt_read", lambda v: dict(read(v), cover=None))
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: pytest.fail("a cover was sent on a guess"))
    rc = WF.finish(vid, WANT, cov, srt); assert rc["cover"][0] == "WAITING" and WF.whole(rc) == (False, ["cover"])
