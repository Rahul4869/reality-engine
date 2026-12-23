"""23 Dec 2026: the whole-day film went up from a 720 x 1280 copy and YouTube shows it in SD (help desk 4, 13:40Z). The pipeline sends the full 1080 x 1920 file, and reads its size back from YouTube
after the upload. Fake mode, no keys, no network."""
import datetime as dt
import pytest
from whatifs import core, publicdoor as DOOR, publish as PUB, release as REL
from tests.test_v12_release import _recs, _shipped_cells, _short

NOW = dt.datetime(2026, 12, 28, 6, 0, tzinfo=dt.timezone.utc)
OK = {"w": 1080, "h": 1920, "sec": 60.0, "fps": 30.0}


@pytest.fixture(autouse=True)
def _clean(monkeypatch, setting):
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); setting("SHORT_LOCALIZE_ON", "FALSE")
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()


def test_a_file_under_1080_wide_is_never_sent_to_youtube():
    assert REL.fit("youtube", OK, small=False) == [] and REL.fit("youtube", dict(OK, h=1080), small=False) == []
    said = REL.fit("youtube", dict(OK, w=720, h=1280), small=False); assert len(said) == 1 and "720 x 1280" in said[0] and "1080" in said[0]
    assert REL.fit("youtube", {"w": 360, "h": 640, "sec": 60.0, "fps": 30.0}, small=True) == []      # the rehearsal's third-size render counts as full size


class _R:
    def __init__(self, body, code=200): self._b, self.status_code, self.text = body, code, "{}"
    def json(self): return self._b


def test_the_size_is_read_from_youtubes_own_word_on_the_file_it_holds(monkeypatch):
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); asked = []
    def web(body, code=200): monkeypatch.setattr(PUB.requests, "get", lambda url, **k: asked.append(url) or _R(body, code))
    web({"items": [{"fileDetails": {"videoStreams": [{"widthPixels": 1080, "heightPixels": 1920}]}}]}); assert PUB.yt_size("ytA") == (1080, 1920)
    assert len(asked) == 1 and "part=fileDetails" in asked[0] and "id=ytA" in asked[0]
    for body, code in (({"items": []}, 200), ({"items": [{"fileDetails": {"fileName": "x"}}]}, 200), ({"items": [{}]}, 200), ({"error": {}}, 403)):
        web(body, code); assert PUB.yt_size("ytA") is None, body      # not said: never "full size", never "small"
    monkeypatch.setattr(PUB.requests, "get", lambda *a, **k: (_ for _ in ()).throw(OSError("no line"))); assert PUB.yt_size("ytA") is None


def _asked(monkeypatch, size, processed=True, late=False):
    monkeypatch.setattr(PUB, "yt_size", lambda vid: size)
    return REL._size_receipt("ytA", {"processed": processed}, late)


def test_after_the_upload_the_sheet_says_the_size_youtube_holds(monkeypatch):
    assert _asked(monkeypatch, (1080, 1920)) == [REL.KEPT, "1080 x 1920"]
    st, why = _asked(monkeypatch, (720, 1280)); assert st == REL.DRIFT and "720 x 1280" in why and REL.state_of({"size": [st, why]}) == REL.FLAWED
    assert _asked(monkeypatch, None)[0] == REL.WAITING and _asked(monkeypatch, None, late=True)[0] == REL.SKIPPED      # YouTube never said it: closed with those words, not called right
    monkeypatch.setattr(PUB, "yt_size", lambda vid: pytest.fail("asked before YouTube had processed it")); assert REL._size_receipt("ytA", {"processed": False}, False)[0] == REL.WAITING


def test_a_real_short_offline_has_the_row_and_a_small_one_is_told_once(monkeypatch, setting):
    _short(monkeypatch, setting, "SHSZ1", now=NOW); assert _recs("SHSZ1")["youtube"]["receipts"]["size"][0] == REL.KEPT and "size" in REL.rows_of("youtube")
    monkeypatch.setattr(PUB, "yt_size", lambda vid: (720, 1280)); _short(monkeypatch, setting, "SHSZ2", now=NOW, premise="What if the wind stopped?")
    y = _recs("SHSZ2")["youtube"]; assert y["state"] == REL.FLAWED and y["receipts"]["size"][0] == REL.DRIFT
    said = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "short_part|SHSZ2"]; assert len(said) == 1 and "full size" in said[0]["text"] and "720 x 1280" in said[0]["text"]

def test_a_full_size_file_that_youtube_still_shows_in_sd_is_no_good_film(monkeypatch):
    """23 Dec 2026 (help desk 4: two films stood as SD 13 and 5 hours after posting): the file YouTube holds may be full size while its viewers get SD. It waits its settling time, then the row is bad."""
    monkeypatch.setattr(PUB, "yt_size", lambda vid: (1080, 1920)); sd, hd = {"processed": True, "hd": False}, {"processed": True, "hd": True}
    assert REL._size_receipt("ytA", hd, False)[0] == REL.KEPT and REL._size_receipt("ytA", hd, True)[0] == REL.KEPT
    assert REL._size_receipt("ytA", sd, False)[0] == REL.WAITING
    st, why = REL._size_receipt("ytA", sd, True); assert st == REL.DRIFT and "SD" in why
    monkeypatch.setattr(PUB, "yt_size", lambda vid: None); assert REL._size_receipt("ytA", sd, True)[0] == REL.DRIFT and REL._size_receipt("ytA", hd, True)[0] == REL.SKIPPED      # the size never said: SD is still SD
    monkeypatch.setattr(PUB, "yt_size", lambda vid: (720, 1280)); assert "720 x 1280" in REL._size_receipt("ytA", sd, False)[1]      # a small file is told at once, with its size

def test_a_short_still_in_sd_after_its_day_is_flawed_and_told_once(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"sd": True}; _short(monkeypatch, setting, "SHSD1", now=NOW, premise="What if the wind stopped?")
    y = _recs("SHSD1")["youtube"]; assert y["receipts"]["size"][0] == REL.WAITING and y["state"] == REL.OPEN
    said = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "short_part|SHSD1"]; REL.settle(now=NOW + dt.timedelta(hours=5)); assert _recs("SHSD1")["youtube"]["state"] == REL.OPEN and not said()
    for h in (25, 26): REL.settle(now=NOW + dt.timedelta(hours=h))
    y = _recs("SHSD1")["youtube"]; assert y["receipts"]["size"][0] == REL.DRIFT and y["state"] == REL.FLAWED and len(said()) == 1 and "SD" in said()[0]["text"]


def test_a_short_that_turns_hd_within_its_day_is_good(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"sd": True}; _short(monkeypatch, setting, "SHSD2", now=NOW, premise="What if the wind stopped?"); PUB.FAKE_FAULTS.clear()
    REL.settle(now=NOW + dt.timedelta(hours=3)); assert _recs("SHSD2")["youtube"]["receipts"]["size"] == [REL.KEPT, "1080 x 1920"]
