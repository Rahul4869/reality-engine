"""Job 125 (pC): money already paid is never paid twice. lookfirst.places writes each lot down as it comes and keeps a second question under its own key;
musicmade._buy hears a paid piece that lies there before it buys; sellers' picture batch asks a paid answer once more by its id before the full price. Fake only: no key, no network."""
import base64, datetime as dt, io, json, os
import pytest
from PIL import Image
from whatifs import core, lookfirst as LF, models as M, sellers as SL


class Killed(BaseException):      # a job killed mid-way: not an Exception, nothing catches it
    pass


# ------------------------------------------------------------------ point 5: lookfirst.places
@pytest.fixture
def own(tmp_path, monkeypatch, setting):
    from whatifs import recipes as R
    setting("LOOK_FIRST_ON", "TRUE")
    monkeypatch.setattr(LF, "_shown", lambda path: ("image/jpeg", "eA=="))
    monkeypatch.setattr(R, "read", lambda answer, scenes: {s["scene"]: {"ok": True, "n": answer} for s in scenes})
    wd = str(tmp_path / "w"); os.makedirs(wd)
    def job(n, **more):
        first = os.path.join(wd, f"pic{n}.png"); open(first, "wb").write(b"painting %d" % n)
        return {"key": f"v{n:02d}", "first": first, "secs": 2.0, "scene": {"does": "a figure waves"}, **more}
    return wd, job


def test_a_lot_paid_before_the_job_is_killed_is_written_down_and_not_asked_again(own):
    wd, job = own; jobs = [job(n) for n in range(7)]; asked = []
    def ask(system, prompt, pics, ep):
        asked.append(len(pics))
        if len(asked) == 2: raise Killed()
        return len(asked)
    with pytest.raises(Killed): LF.places({"id": "FX1"}, jobs, wd, ask=ask)
    assert sorted(k for k in LF._known(wd) if k.startswith("own|")) == [f"own|v{n:02d}" for n in range(LF.OWN_LOT)]
    asked.clear(); got = LF.places({"id": "FX1"}, jobs, wd, ask=lambda *a: asked.append(len(a[2])) or 9)
    assert asked == [7 - LF.OWN_LOT] and len(got) == 7


def test_a_second_question_of_a_scene_is_kept_under_its_own_key_beside_the_first(own):
    wd, job = own; first = job(1); asked = []
    ask = lambda *a: asked.append(1) or len(asked)
    LF.places({"id": "FX2"}, [first], wd, ask=ask); LF.places({"id": "FX2"}, [dict(first, again=2)], wd, ask=ask)
    assert len(asked) == 2 and "own|v01" in LF._known(wd) and len([k for k in LF._known(wd) if k.startswith("own|v01")]) == 2
    got = LF.places({"id": "FX2"}, [first], wd, ask=ask); got2 = LF.places({"id": "FX2"}, [dict(first, again=2)], wd, ask=ask)
    assert len(asked) == 2 and got["v01"]["n"] == 1 and got2["v01"]["n"] == 2      # neither is paid twice


# ------------------------------------------------------------------ point 7: musicmade._buy
@pytest.fixture
def music(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF, governor as G, musicmade as MM
    setting("FILM_MUSIC_MAX_USD", "5")
    monkeypatch.setattr(CF, "_keep", lambda p: None); monkeypatch.setattr(CF, "_fits", lambda *a: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(MM, "mended", lambda *a: ("", []))
    bought = []
    def buy(kind, words, fid, path, refs=()):
        bought.append(path); open(path, "wb").write(b"new piece")
    monkeypatch.setattr(SL, "buy", buy)
    return MM, bought, str(tmp_path)


@pytest.mark.parametrize("asked", [1, 2])
def test_a_piece_paid_before_a_kill_is_heard_and_kept_not_bought_again(music, asked):
    MM, bought, wd = music; path = os.path.join(wd, "music_1.mp3"); open(path, "wb").write(b"paid piece")
    p = {"id": "FM1", "music": {"n": 1, "asked": {"0": asked}, "usd": 0.5 * asked, "faults": [], "pieces": []}}
    got = MM._buy(p, 0, {"secs": 30, "words": "ORDER", "a": 0, "b": 30, "at": 1}, wd, None, None)
    assert got == path and bought == [] and open(path, "rb").read() == b"paid piece"
    assert [x["k"] for x in p["music"]["pieces"]] == [0] and p["music"]["asked"]["0"] == asked and p["music"]["usd"] == 0.5 * asked


def test_a_bad_paid_piece_stays_until_the_new_one_is_there(music, monkeypatch):
    MM, bought, wd = music; path = os.path.join(wd, "music_1.mp3"); open(path, "wb").write(b"paid piece"); there = []
    monkeypatch.setattr(MM, "mended", lambda pth, *a: ("a voice in it", []) if open(pth, "rb").read() == b"paid piece" else ("", []))
    monkeypatch.setattr(SL, "buy", lambda kind, words, fid, pth, refs=(): there.append(os.path.isfile(pth)) or open(pth, "wb").write(b"new piece"))
    p = {"id": "FM2", "music": {"n": 1, "asked": {"0": 1}, "usd": 0.5, "faults": [], "pieces": []}}
    assert MM._buy(p, 0, {"secs": 30, "words": "ORDER", "a": 0, "b": 30, "at": 1}, wd, None, None) == path
    assert there == [True] and open(path, "rb").read() == b"new piece"


# ------------------------------------------------------------------ point 8: a paid batch picture that cannot be read
NOW = dt.datetime(2026, 12, 20, 10, 0, tzinfo=dt.timezone.utc)
PAPER = {"id": "CF202612201000001", "ahead": True, "step": "voice", "title": "Test Film", "slot_at": core.iso(NOW + dt.timedelta(hours=60))}


def _png():
    buf = io.BytesIO(); Image.new("RGB", (64, 36), (30, 120, 200)).save(buf, "PNG"); return buf.getvalue()


class _Rsp:
    def __init__(self, js, code=200): self.status_code, self._js, self.text = code, js, json.dumps(js)
    def json(self): return self._js


class Seller:
    def __init__(self): self.state, self.key, self.fail_gets, self.gets, self.direct = "JOB_STATE_PENDING", "", 0, 0, []
    def post(self, url, headers=None, json=None, timeout=None, **kw):
        if ":batchGenerateContent" in url:
            req0 = (((json["batch"].get("input_config") or {}).get("requests") or {}).get("requests") or [{}])[0]
            self.key = (req0.get("metadata") or {}).get("key") or json["batch"].get("display_name")
            return _Rsp({"name": "batches/pic_1", "metadata": {"state": self.state}})
        if url.endswith(":cancel"): return _Rsp({})
        raise AssertionError(url)
    def get(self, url, headers=None, timeout=None, **kw):
        self.gets += 1
        if self.fail_gets: self.fail_gets -= 1; raise ConnectionError("the seller is not reached")
        out = {"name": "batches/pic_1", "metadata": {"state": self.state}}
        if self.state == "JOB_STATE_SUCCEEDED":
            out["response"] = {"inlinedResponses": {"inlinedResponses": [{"metadata": {"key": self.key}, "response": {
                "candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": base64.b64encode(_png()).decode()}}]}}],
                "usageMetadata": {"promptTokenCount": 500, "candidatesTokenCount": 1120, "thoughtsTokenCount": 200}}}]}}
        return _Rsp(out)


def test_a_paid_picture_unreadable_for_two_days_is_asked_once_more_by_its_id_before_the_full_price(monkeypatch, setting, tmp_path):
    import requests
    seller = Seller()
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(SL, "now_utc", lambda: NOW)
    monkeypatch.setenv("GEMINI_KEY", "fake-test-key"); monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    monkeypatch.setattr(requests, "post", seller.post); monkeypatch.setattr(requests, "get", seller.get)
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, refs=(): seller.direct.append(path) or open(path, "wb").write(_png()) and path)
    setting("PICTURE_HALF_PRICE_ON", "TRUE"); setting("USD_INR", "117"); setting("PRICE_BATCH_DISCOUNT", "0.5")
    dest = str(tmp_path / "skin.png"); slot = f"{PAPER['id']}|skin|k.png|0"; key = SL.PIC_LATER + slot
    call = lambda now: SL.picture_later("pic_google_wide", "a wall", PAPER["id"], dest, name="k.png", slot=slot, pays=lambda _: True, p=PAPER, now=now)
    with pytest.raises(M.BatchLater): call(NOW)
    seller.state = "JOB_STATE_SUCCEEDED"
    assert call(NOW + dt.timedelta(hours=1)) == dest and len(core.store().rows("Cost_Log")) == 1
    os.remove(dest); core.store().update("Text_Batches", "key", key, {"ts": core.iso(NOW - dt.timedelta(hours=50))})
    seller.fail_gets = 1      # the first read of the day fails; asked once more by its id, the paid answer is there
    assert call(NOW + dt.timedelta(hours=2)) == dest and os.path.isfile(dest)
    assert seller.direct == [] and len(core.store().rows("Cost_Log")) == 1
