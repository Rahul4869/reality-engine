"""A LONG FILM FINISHED ALREADY GOES UP BY THE PROGRAM (28 Dec 2026): a film handed in
outside the pipeline (film_<name>.mp4/.jpg/.srt/.json in the draft "painted" release, taken
into Drive by tools/art_in.py) is made a row on tab Specials and sent by comicfilm.send()
once, with its own texts word for word, its thumbnail and its captions; with a future
public_at it is scheduled for that hour, else private, never public at once; nothing is
written, voiced, drawn or bought, and no check of our own films holds it."""
import datetime as dt, io, json, os
import pytest
from PIL import Image
from tools import art_in as AI
from whatifs import core
from whatifs import ladder as LAD

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
TITLE = "A Distinctive Handed Title"
DESC = "A distinctive handed description, word for word."
TAGS = ["kettle", "handed in"]
SRT = b"1\n00:00:00,000 --> 00:00:02,000\nHello kettle\n"


def _mp4(pad=512):
    return b"\x00\x00\x00\x18ftypmp42" + b"\x00" * pad


def _jpg(size=(1280, 720)):
    b = io.BytesIO(); Image.new("RGB", size, (120, 80, 40)).save(b, "JPEG"); return b.getvalue()


def _film_json(**kw):
    d = {"title": TITLE, "description": DESC, "tags": list(TAGS), "seconds": 612}
    d.update(kw); return json.dumps(d).encode()


def _hand_in(capsys, assets):
    """assets: [(name, bytes or meta-size)] through art_in.main with a faked release/download/store.
    An int asset stands for a meta size with that many bytes of mp4 behind it."""
    store, fetched = {}, []
    metas = []
    for i, (n, data) in enumerate(assets):
        size = data if isinstance(data, int) else len(data)
        metas.append({"name": n, "url": f"u{i}", "size": size})
    blobs = {m["url"]: (_mp4() if isinstance(a[1], int) else a[1]) for m, a in zip(metas, assets)}
    def put(name, blob):
        was = name in store; store[name] = blob; return was
    assert AI.main([], fetch_release=lambda repo, tok: metas,
                   download=lambda m: fetched.append(m["url"]) or blobs[m["url"]], put=put) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1, out
    return store, out, fetched


# ------------------------------------------------------------------ the hand-in (tools/art_in.py)
def test_a_good_handed_film_goes_in(capsys):
    store, out, _fetched = _hand_in(capsys, [("film_kettle.mp4", _mp4()), ("film_kettle.jpg", _jpg()),
                                            ("film_kettle.json", _film_json()), ("film_kettle.srt", SRT)])
    assert set(store) == {"film_kettle.mp4", "film_kettle.jpg", "film_kettle.json", "film_kettle.srt"}, out
    assert out.startswith("4 new, 0 replaced, 0 refused"), out
    assert TITLE not in out and DESC not in out and "kettle" not in TITLE


def test_a_film_without_captions_still_goes_in(capsys):
    store, out, _f = _hand_in(capsys, [("film_kettle.mp4", _mp4()), ("film_kettle.jpg", _jpg()),
                                      ("film_kettle.json", _film_json())])
    assert set(store) == {"film_kettle.mp4", "film_kettle.jpg", "film_kettle.json"}, out


def test_a_bad_mp4_header_is_named_and_left_out(capsys):
    store, out, _f = _hand_in(capsys, [("film_kettle.mp4", b"this is not a film at all, honestly"),
                                      ("film_kettle.jpg", _jpg()), ("film_kettle.json", _film_json())])
    assert "film_kettle.mp4" not in store and "film_kettle.mp4:" in out and "mp4" in out, out
    assert TITLE not in out


def test_an_mp4_over_two_gb_is_refused_from_its_size_and_never_fetched(capsys):
    big = 2 * 1024 * 1024 * 1024 + 1
    store, out, fetched = _hand_in(capsys, [("film_kettle.mp4", big)])
    assert store == {} and "film_kettle.mp4:" in out and "2 GB" in out, out
    assert fetched == [], fetched


def test_the_thumbnail_must_be_16_to_9_and_at_least_1280_wide(capsys):
    for bad in (_jpg((640, 360)), _jpg((1280, 800))):
        store, out, _f = _hand_in(capsys, [("film_kettle.jpg", bad)])
        assert store == {} and "film_kettle.jpg:" in out, out
    assert AI._check("film_kettle.jpg", _jpg()) == ""


@pytest.mark.parametrize("bad", [
    {"title": ""}, {"title": "x" * 101}, {"title": TITLE, "description": "d" * 5000},
    {"title": "has <angle>"}, {"title": TITLE, "description": "has > angle"},
    {"title": TITLE, "tags": ["ok", "bad <tag>"]}, {"title": TITLE, "tags": "not a list"},
])
def test_a_bad_film_json_is_named_and_left_out_without_its_words(capsys, bad):
    store, out, _f = _hand_in(capsys, [("film_kettle.json", _film_json(**bad))])
    assert store == {} and "film_kettle.json:" in out, out
    assert TITLE not in out and DESC not in out
    for word in ("has <angle>", "bad <tag>"):
        assert word not in out


def test_the_checks_of_a_film_file_directly():
    assert AI._check("film_kettle.mp4", _mp4()) == "" and AI._check("film_kettle.mp4", b"junkjunkjunk")
    assert AI._why_name_size("film_kettle.mp4", 100) == ""
    assert AI._why_name_size("film_kettle.mp4", 2 * 1024 * 1024 * 1024)
    assert AI._why_name_size("film_kettle.jpg", 100) == "" and AI._why_name_size("notes.txt", 1)


def test_the_mp4_is_streamed_and_never_held_whole(monkeypatch):
    class Resp:
        def raise_for_status(self): pass
        def iter_content(self, size): yield _mp4()[:8]; yield _mp4()[8:]
        def close(self): pass
        @property
        def content(self): raise AssertionError("the mp4 was held whole")
    monkeypatch.setattr(AI.requests, "get", lambda url, headers=None, stream=False, timeout=None: stream is True and Resp())
    path = AI._download({"name": "film_kettle.mp4", "url": "u"}, "tok")
    try: assert open(path, "rb").read() == _mp4()
    finally: os.remove(path)


def test_painted_pictures_are_treated_as_today(capsys):
    b = io.BytesIO(); Image.new("RGB", (64, 36), (90, 140, 200)).save(b, "PNG")
    store, out, _f = _hand_in(capsys, [("painted_street_day_front.png", b.getvalue())])
    assert set(store) == {"painted_street_day_front.png"} and out.startswith("1 new, 0 replaced, 0 refused"), out


# ------------------------------------------------------------------ the order and the send
@pytest.fixture
def handed(monkeypatch, tmp_path, setting):
    from whatifs import comicfilm as CF, publish as PUB, sellers as SL, spinoff as SPO
    from whatifs import comicwrite as CW, models as M, storyvoice as SV
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work"))
    setting("COMIC_ON", "FALSE"); setting("PAUSED", "TRUE")
    cap = {"ups": [], "thumbs": [], "caps": [], "paid": [], "door": []}
    def yt_upload(path, title, desc, tags, **k):
        cap["ups"].append({"path": path, "title": title, "desc": desc, "tags": list(tags), "kw": k}); return "vidHAND1"
    def yt_thumb(vid, path):
        cap["thumbs"].append((vid, open(path, "rb").read())); return True
    def yt_caps(vid, path):
        cap["caps"].append((vid, open(path, "rb").read())); return True
    monkeypatch.setattr(PUB, "yt_upload", yt_upload)
    monkeypatch.setattr(PUB, "yt_thumbnail", yt_thumb)
    monkeypatch.setattr(PUB, "yt_captions", yt_caps)
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: cap["door"].append((a, k)) or {"yt_id": "vidDOOR", "status": "PUBLIC"})
    for mod, fn in ((SL, "buy"), (M, "ask"), (M, "ask_vision"), (CW, "run"), (SV, "speak")):
        monkeypatch.setattr(mod, fn, (lambda name: lambda *a, **k: cap["paid"].append(name) or (_ for _ in ()).throw(RuntimeError("a paid call")))(fn))
    def lay(name="kettle", mp4=True, jpg=True, srt=True, **kw):
        d = PUB._fake_drive(); os.makedirs(d, exist_ok=True)
        for kind, on in (("mp4", mp4), ("jpg", jpg), ("srt", srt)):
            p = os.path.join(d, f"film_{name}.{kind}")
            if on: open(p, "wb").write(_mp4() if kind == "mp4" else _jpg() if kind == "jpg" else SRT)
            elif os.path.exists(p): os.remove(p)
        open(os.path.join(d, f"film_{name}.json"), "wb").write(_film_json(**kw))
    cap["lay"] = lay
    return cap


def _run():
    from whatifs import setfilm as SF
    return SF.run(NOW, by_hand=True)


def _row(fid=None):
    rows = core.store().rows("Specials")
    return next((r for r in rows if r.get("id") == fid), rows[0] if rows and fid is None else None)


def test_the_cell_forms_read_as_before_and_file_is_a_new_one(setting):
    from whatifs import comicfilm as CF
    setting("LONG_ALONE", "comic kettle"); assert CF.asked() == ("kettle", None), CF.asked()
    setting("LONG_ALONE", "comic kettle voices 84"); assert CF.asked() == ("kettle", 84.0)
    setting("LONG_ALONE", ""); assert CF.asked() is None
    setting("LONG_ALONE", "comic kettle file"); got = CF.asked(); assert got[0] == "kettle" and len(got) == 3 and got[2] == "file", got
    assert CF.OWN.fullmatch("comic kettle file")
    with pytest.raises(ValueError):
        setting("LONG_ALONE", "comic kettle voices 0"); CF.asked()


def test_a_handed_film_without_an_hour_goes_up_private_once(handed, setting, capsys):
    from whatifs import comicfilm as CF
    handed["lay"](); setting("LONG_ALONE", "comic kettle file")
    r = _run(); out = capsys.readouterr().out
    assert r.get("ok"), r
    assert len(handed["ups"]) == 1 and handed["paid"] == [] and handed["door"] == []
    up = handed["ups"][0]; assert up["kw"].get("privacy") == "private" and not up["kw"].get("publish_at"), up
    assert (up["title"], up["desc"], up["tags"]) == (TITLE, DESC + "\n\n" + LAD.WISH_ASK, TAGS), up      # K46c: his words word for word, and under every long film the one invitation
    row = _row(r["id"]); assert row is not None, r
    assert (row["kind"], row["format"], row["title"]) == (CF.KIND, CF.FORMAT, TITLE)
    assert row["file"].startswith("drive:") and float(row["sec"]) == 612 and row["yt_id"] == "vidHAND1"
    assert handed["thumbs"] == [("vidHAND1", _jpg())], handed["thumbs"]
    assert handed["caps"] == [("vidHAND1", SRT)], handed["caps"]
    assert "handed in finished" in out and TITLE not in out and DESC not in out


def test_a_handed_film_with_a_future_hour_is_scheduled_for_it(handed, setting):
    handed["lay"](public_at=core.iso(NOW + dt.timedelta(days=2))); setting("LONG_ALONE", "comic kettle file")
    r = _run(); assert r.get("ok"), r
    assert len(handed["ups"]) == 1 and handed["door"] == [] and handed["paid"] == []
    up = handed["ups"][0]
    assert up["kw"].get("publish_at") == core.iso(NOW + dt.timedelta(days=2)), up
    assert up["kw"].get("privacy") != "public" and up["title"] == TITLE


def test_a_handed_film_with_an_hour_in_the_past_goes_up_private(handed, setting):
    handed["lay"](public_at=core.iso(NOW - dt.timedelta(days=1))); setting("LONG_ALONE", "comic kettle file")
    assert _run().get("ok")
    assert handed["ups"][0]["kw"].get("privacy") == "private" and not handed["ups"][0]["kw"].get("publish_at")


def test_a_second_start_sends_nothing(handed, setting):
    handed["lay"](); setting("LONG_ALONE", "comic kettle file")
    assert _run().get("ok") and len(handed["ups"]) == 1
    again = _run(); assert again.get("ok") and len(handed["ups"]) == 1
    assert len(handed["thumbs"]) == 1 and len(handed["caps"]) == 1 and _row()["yt_id"] == "vidHAND1"


def test_a_broken_upload_follows_the_sends_own_rules(handed, setting, monkeypatch):
    from whatifs import publish as PUB
    handed["lay"](); setting("LONG_ALONE", "comic kettle file")
    tries = []
    def broken(path, title, desc, tags, **k):
        tries.append(k); raise RuntimeError("the upload broke")
    monkeypatch.setattr(PUB, "yt_upload", broken)
    r = _run(); assert not r.get("ok") and len(tries) == 1 and _row()["status"] == "SENDING"
    assert not _run().get("ok") and len(tries) == 1          # its day first: nothing is sent again at once
    monkeypatch.setattr(PUB, "yt_upload", lambda path, title, desc, tags, **k: handed["ups"].append({"kw": k}) or "vidHAND2")
    from whatifs import setfilm as SF
    r = SF.run(NOW + dt.timedelta(hours=25), by_hand=True); assert r.get("ok"), r
    assert _row()["yt_id"] == "vidHAND2" and len(handed["ups"]) == 1


def test_without_the_film_in_drive_nothing_is_sent(handed, setting):
    handed["lay"](mp4=False); setting("LONG_ALONE", "comic kettle file")
    r = _run(); assert not r.get("ok") and handed["ups"] == [] and core.store().rows("Specials") == []
