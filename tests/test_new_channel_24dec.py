"""24 Dec 2026: what a young channel cannot do yet never makes a film FLAWED and never holds it. YouTube's own pages (Help 171664, 9890437, 57407): own covers only after the phone check; pinned
comments, clickable links, chapters, dubs and its A/B test only with the advanced features; fewer uploads a day than an old channel. Fake mode, no keys, no network."""
import datetime as dt
import pytest
from whatifs import core, drift as DR, publicdoor as DOOR, publish as PUB, release as REL
from tests.test_v12_release import NOW, _rc, _recs, _shipped_cells, _short


@pytest.fixture(autouse=True)
def _clean(monkeypatch, setting):
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); setting("SHORT_LOCALIZE_ON", "FALSE")
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()


class _A:
    def __init__(self, code, reason): self.status_code, self.text, self.headers = code, '{"error": {"errors": [{"reason": "%s"}]}}' % reason, {}
    def json(self): return {}


def _told(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "short_part"]


# ------------------------------------------------------------------ its own cover, before the phone check
def test_a_channel_that_may_not_set_a_cover_yet_has_whole_shorts_and_he_is_told_once(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"young": True}
    for sid, h, what in (("SHYNG1", 0, "What if the Moon left tonight?"), ("SHYNG2", 48, "What if rain fell upward?")):
        _short(monkeypatch, setting, sid, now=NOW + dt.timedelta(hours=h), premise=what); t = _rc(sid, "youtube", "thumbnail")
        assert t[0] == REL.OFF and "phone" in t[1] and _recs(sid)["youtube"]["state"] == REL.DONE, (sid, _recs(sid)["youtube"])
    assert len(_told()) == 1 and "youtube.com/verify" in _told()[0]["text"], _told()


def test_only_a_plain_no_to_the_channel_is_taken_for_not_yet(monkeypatch, tmp_path):
    """None = the channel may not (403); False = this cover was refused, or the day's units are spent: still a missing part."""
    p = tmp_path / "c.jpg"; p.write_bytes(b"x"); monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(PUB, "_thumb_fit", lambda x: x)
    for a, want in ((_A(403, "forbidden"), None), (_A(403, "quotaExceeded"), False), (_A(400, "invalidImage"), False), (_A(429, "uploadRateLimitExceeded"), False), (_A(200, ""), True)):
        monkeypatch.setattr(PUB.requests, "post", lambda *x, _a=a, **k: _a); assert PUB.yt_thumbnail("vid", str(p)) is want, a.text


# ------------------------------------------------------------------ a refused translation is no fault of the film
def test_a_refused_translation_is_no_flaw(): assert REL.state_of({"title": [REL.KEPT, ""], "translations": [REL.REFUSED, ""]}) == REL.DONE and REL.state_of({"captions": [REL.REFUSED, ""]}) == REL.FLAWED


# ------------------------------------------------------------------ the day's uploads of a young channel
def test_over_the_channels_own_uploads_a_day_the_film_waits_and_is_asked_once(monkeypatch, tmp_path):
    """QuotaHeld: release.py counts no try, a finished film is never thrown away for it."""
    asked = []; v = tmp_path / "v.mp4"; v.write_bytes(b"x"); monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(core.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB.requests, "post", lambda *a, **k: asked.append(1) or _A(400, "uploadLimitExceeded"))
    with pytest.raises(DR.QuotaHeld, match="no more uploads"): PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False, ledger=False, now=NOW)
    assert asked == [1]


# ------------------------------------------------------------------ nothing else of the kind is ever judged
def test_no_part_of_a_film_that_code_judges_needs_the_advanced_features():
    judged = [r[1] + " " + r[4] for r in REL.SHEET if r[0] == "youtube" and r[2] == "code"]; assert judged
    assert not [x for x in judged for w in ("pinned", "chapter", "clickable", "dub", "a/b", "test & compare") if w in x.lower()]
