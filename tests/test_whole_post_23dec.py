"""His items 1195 and 1200 (23 Dec 2026): a film counts as posted only when every part of it was read back from YouTube, and a film that is up already is finished without a hand.
Only what is EMPTY is set: his title, his words, his tags, his cover, the category and the AI answer stay (help desk 4, 23 Dec 11:45Z). Fake mode, no keys, no network."""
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
def test_only_what_is_empty_is_set():
    got = {"title": "his own title", "description": " ", "tags": [], "category": "22", "kids": True, "language": None, "audio_language": None, "ai": None, "cover": False}
    assert PUB.finish_fields(got, WANT) == {"description": WANT["description"], "tags": WANT["tags"], "language": "en", "audio_language": "en"}


def test_what_he_wrote_stays_as_he_wrote_it():
    got = {"title": "x", "description": "his own words", "tags": ["My Tag"], "category": "22", "kids": False, "language": "hi", "audio_language": "hi", "ai": None}
    assert PUB.finish_fields(got, dict(WANT, ai=True)) == {}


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
    assert PUB.yt_finish("ytX", WANT) == ["audio_language", "description", "language", "tags"]
    puts = [a for a in asked if a[0] == "PUT"]; assert len(puts) == 1 and puts[0][1].endswith("videos?part=snippet")
    sn = puts[0][2]["snippet"]; assert sn == {"title": "his own title", "description": WANT["description"], "tags": WANT["tags"], "categoryId": "22", "defaultLanguage": "en", "defaultAudioLanguage": "en"} and "status" not in puts[0][2]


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
def test_a_film_he_uploaded_by_hand_gets_its_missing_words_captions_and_playlist_and_the_second_pass_sends_nothing(tmp_path, monkeypatch):
    vid = _up(category="24", thumbnail="his.jpg"); _c, srt = _files(tmp_path); rc = WF.finish(vid, WANT, srt); ok, left = WF.whole(rc)
    assert ok and not left and set(rc) == set(WF.PARTS), rc
    got = PUB.yt_read(vid); assert got["title"] == "What if your shadow left?" and got["tags"] == WANT["tags"] and got["description"] == WANT["description"]
    for f in ("yt_finish", "yt_captions", "yt_playlist"): monkeypatch.setattr(PUB, f, lambda *a, f=f, **k: pytest.fail(f"{f} was sent again"))
    assert WF.whole(WF.finish(vid, WANT, srt)) == (True, [])


def test_the_cover_the_category_and_the_audience_are_read_and_named_but_never_touched(tmp_path, monkeypatch):
    vid = _up("ytOWN", category="22", kids=True); _c, srt = _files(tmp_path)
    for f in ("yt_thumbnail", "yt_set_title", "yt_set_label"): monkeypatch.setattr(PUB, f, lambda *a, f=f, **k: pytest.fail(f"{f} was sent to a film he put up himself"))
    rc = WF.finish(vid, WANT, srt); got = PUB.yt_read(vid)
    assert WF.whole(rc) == (False, ["category", "kids", "cover"]) and got["category"] == "22" and got["kids"] is True, rc


def test_a_caption_file_that_was_never_made_is_missing_and_named():
    vid = _up("ytMISS", category="24", thumbnail="his.jpg"); assert WF.whole(WF.finish(vid, WANT, "")) == (False, ["captions"])


@pytest.mark.parametrize("fault,part", [("captions", "captions"), ("playlist", "playlist"), ("finish", "tags")])
def test_a_part_youtube_refused_is_missing_and_named(tmp_path, monkeypatch, fault, part):
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": (fault,)}); vid = _up("ytREF" + fault, category="24", thumbnail="his.jpg"); _c, srt = _files(tmp_path)
    ok, left = WF.whole(WF.finish(vid, WANT, srt)); assert not ok and part in left


def test_a_film_youtube_does_not_show_is_not_judged_and_nothing_is_sent(tmp_path, monkeypatch):
    _c, srt = _files(tmp_path)
    for f in ("yt_finish", "yt_captions", "yt_playlist"): monkeypatch.setattr(PUB, f, lambda *a, f=f, **k: pytest.fail(f"{f} was sent to a film nobody saw"))
    rc = WF.finish("ytNOWHERE", WANT, srt); assert WF.whole(rc)[0] is False and {v[0] for v in rc.values()} == {"WAITING"}


def test_what_youtube_does_not_say_is_waited_for_and_never_sent_on_a_guess(tmp_path, monkeypatch):
    vid = _up("ytMUTE", category="24"); _c, srt = _files(tmp_path); read = PUB.yt_read; monkeypatch.setattr(PUB, "yt_read", lambda v: dict(read(v), cover=None))
    monkeypatch.setattr(PUB, "yt_has", lambda v, name="": {"captions": None, "playlist": None})
    for f in ("yt_captions", "yt_playlist"): monkeypatch.setattr(PUB, f, lambda *a, f=f, **k: pytest.fail(f"{f} was sent on a guess"))
    rc = WF.finish(vid, WANT, srt); assert {k: rc[k][0] for k in ("cover", "captions", "playlist")} == dict.fromkeys(("cover", "captions", "playlist"), "WAITING")


# ------------------------------------------------------------------ the films he made and put up by hand (whatifs/data/hand_films.json), after his Resume
TITLE = "What If Your Girlfriend Could Feel Everything You Feel?"


def _rows(): return [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == WF.STAGE]


def test_the_list_holds_the_whole_day_film_with_words_youtube_takes():
    f = next(x for x in WF.hand_films() if x["title"] == TITLE); t, d, _tags = PUB.clean_meta(f["title"], f["description"], [])
    assert (t, d) == (f["title"], f["description"]) and d.startswith("What if your girlfriend could feel everything you feel?") and f["category"] == "24" and "will you" not in t.lower()


def test_what_the_desk_set_on_the_whole_day_film_by_hand_is_never_sent_again(monkeypatch):
    """Help desk 4, 23 Dec 13:40Z (his items 1206, 1207): its language, our English captions and the title's language were set in Studio; its tags stay as they are, empty or not."""
    f = next(x for x in WF.hand_films() if x["title"] == TITLE); assert not f.get("tags") and not f["srt"]
    vid = _up("ytDONE", title=TITLE, description="his words", tags=[], category="24", fixed={"language": "en", "audio_language": "en"}, thumbnail="his.jpg", captions="English", playlist=f["playlist"])
    for n in ("yt_finish", "yt_captions"): monkeypatch.setattr(PUB, n, lambda *a, n=n, **k: pytest.fail(f"{n} was sent"))
    ok, left = WF.whole(WF.finish(vid, f, f["srt"])); assert (ok, left) == (True, []) and PUB.yt_read(vid)["tags"] == []


def _hand(monkeypatch, tmp_path, vid="ytWHOLE"):
    monkeypatch.setattr(WF, "hand_films", lambda: [dict(WANT, title=TITLE, srt=_files(tmp_path)[1])]); monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: vid if title == TITLE else "")


def test_a_hand_made_film_is_finished_once_and_then_left_alone(tmp_path, monkeypatch):
    vid = _up("ytWHOLE", title=TITLE, category="24", thumbnail="his.jpg"); _hand(monkeypatch, tmp_path); assert WF.hand() == 1
    assert [r["status"] for r in _rows()] == ["whole"] and PUB.yt_read(vid)["tags"] == WANT["tags"] and PUB.yt_has(vid, "What If Stories") == {"captions": True, "playlist": True}
    monkeypatch.setattr(PUB, "on_channel", lambda *a, **k: pytest.fail("a finished film was looked for again")); assert WF.hand() == 0


def test_one_that_stays_unfinished_is_tried_once_a_day_three_days_and_says_what_is_missing(tmp_path, monkeypatch):
    import datetime as dt
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": ("captions",)}); _up("ytSTAYS", title=TITLE, category="24", thumbnail="his.jpg"); _hand(monkeypatch, tmp_path, "ytSTAYS")
    t0 = dt.datetime(2027, 1, 4, 6, 0, tzinfo=dt.timezone.utc); got = [WF.hand(t0 + dt.timedelta(hours=h)) for h in (0, 5, 24, 48, 72, 96)]
    assert got == [1, 0, 1, 1, 0, 0] and [r["status"] for r in _rows()] == ["open"] * 3 and all(json.loads(r["evidence"])["missing"] == ["captions"] for r in _rows())


def test_a_film_not_found_by_its_exact_title_touches_nothing(tmp_path, monkeypatch):
    _hand(monkeypatch, tmp_path, vid=""); monkeypatch.setattr(WF, "finish", lambda *a, **k: pytest.fail("a film was guessed")); assert WF.hand() == 1
    r = _rows()[-1]; assert r["status"] == "open" and "not on the channel" in r["evidence"]


def test_the_step_hangs_in_the_tick_after_the_pause_has_returned():
    src = open(os.path.join(os.path.dirname(core.__file__), "manage.py"), encoding="utf-8").read()
    assert src.count("WFH.hand()") == 1 and src.index("WFH.hand()") > src.index('return {"action": "paused"}')


def test_every_file_the_list_names_is_kept_by_git():
    import subprocess
    for f in WF.hand_films(): assert not f["srt"] or subprocess.run(["git", "check-ignore", "-q", f["srt"]], cwd=os.path.dirname(core.__file__)).returncode == 1, f["srt"]
