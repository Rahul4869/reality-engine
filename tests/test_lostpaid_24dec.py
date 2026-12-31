"""Row 19 (24 Dec 2026): the Sheet was put back to an older copy of itself: the row that knew a stopped film's paid pictures is gone or names an archive that a newer one replaced, the files are in Drive. The next try finds them there: no picture
is paid twice. Stand-in makers and Drive only."""
import os
import pytest, requests
from whatifs import core, publish as PUB, storypics as SP, storyshort as ST
from whatifs import shorts2 as SH
from tests.test_paid_24dec import _asked, _stop, eye, first, pics      # noqa: F401 - fixtures
from tests.test_alarms_24dec import CARDS, _stops, go, job, quick, road      # noqa: F401 - fixtures

def _rows(): return [r for r in core.store().rows(ST.TAB) if r["kind"] == SP.PAID]
def _back(st, tmp_path, n):
    d = tmp_path / f"wd{n}"; d.mkdir(); SP.back(st, str(d)); return SP.paid(st, [2.0] * len(ST.shots(st)), str(d))[0], str(d)

@pytest.fixture
def stopped(pics, eye, tmp_path):
    """A film whose first try was stopped by three pictures; what it paid for the others lies in Drive."""
    st = first(); _stop(pics, eye, tmp_path, st, ST.pictures(st)[1:4]); assert len(_rows()) == 1 and _rows()[0]["short_id"]; return st

def test_the_row_is_gone_and_the_pictures_are_found_in_drive(stopped, pics, tmp_path):
    st = stopped; had = set(_back(st, tmp_path, 2)[0]); fid = _rows()[0]["short_id"]; core.store().replace(ST.TAB, [r for r in core.store().rows(ST.TAB) if r["kind"] != SP.PAID])
    got, wd = _back(st, tmp_path, 3); assert set(got) == had and len(had) > 2 and [r["short_id"] for r in _rows()] == [fid]      # and the row knows them again
    by, _go = pics(st); SP.make(st, [2.0] * len(ST.shots(st)), "SHS2", wd); assert not had & set(_asked(by, "pictures"))

def test_a_row_that_names_an_archive_a_newer_one_replaced_leads_to_the_newer_one(stopped, tmp_path):
    st = stopped; had = set(_back(st, tmp_path, 2)[0]); fid = _rows()[0]["short_id"]; core.store().update(ST.TAB, "id", _rows()[0]["id"], {"short_id": "an-older-one"})
    assert set(_back(st, tmp_path, 3)[0]) == had and [r["short_id"] for r in _rows()] == [fid]

def test_a_film_that_was_made_and_a_story_that_paid_for_nothing_get_nothing(stopped, tmp_path):
    st = stopped; SP.spent(st); assert _back(st, tmp_path, 2)[0] == {}
    other = dict(st, id="another-story"); assert _back(other, tmp_path, 3)[0] == {} and not [r for r in _rows() if "another" in r["id"]]

def test_a_drive_that_does_not_answer_stops_no_film(stopped, tmp_path, monkeypatch):
    core.store().replace(ST.TAB, []); from whatifs import storymask as CUT; monkeypatch.setattr(CUT, "_in_store", lambda *a: 1 / 0); assert _back(stopped, tmp_path, 2)[0] == {}

# ------------------------------------------------------------------ the hour in which the Sheet or Drive takes nothing (24 Dec 2026, a watched life: seven clips were paid twice)
def _less(src, to):
    """The same archive without its pictures and clips: an earlier, smaller one."""
    import json, zipfile
    with zipfile.ZipFile(src) as a: held = {n: a.read(n) for n in a.namelist()}
    with zipfile.ZipFile(to, "w") as b: [b.writestr(n, json.dumps(dict(json.loads(x), pictures={}, clips={})) if n == SP.BACK else x) for n, x in held.items()]

def test_the_newer_archive_is_taken_when_the_sheet_could_not_be_told_of_it(stopped, tmp_path):
    """The clips went into a new archive, then the Sheet did not answer: its row still names the older archive, which is still there and holds less."""
    st = stopped; had = set(_back(st, tmp_path, 2)[0]); row = _rows()[0]; old = os.path.join(PUB._fake_drive(), "paid_older.zip"); _less(os.path.join(PUB._fake_drive(), row["short_id"]), old)
    core.store().update(ST.TAB, "id", row["id"], {"short_id": "paid_older.zip"})
    assert set(_back(st, tmp_path, 3)[0]) == had and had and [r["short_id"] for r in _rows()] == [row["short_id"]] and not os.path.exists(old)

@pytest.mark.parametrize("newest", ["holds less", "is half written"])
def test_a_newer_archive_that_holds_less_or_does_not_open_never_wins_over_the_fuller_one_its_row_names(stopped, tmp_path, newest):
    st = stopped; had = set(_back(st, tmp_path, 2)[0]); row = _rows()[0]; new = os.path.join(PUB._fake_drive(), row["short_id"]); full = os.path.join(PUB._fake_drive(), "paid_fuller.zip"); os.replace(new, full)
    if newest == "holds less": _less(full, new)
    else: open(new, "wb").write(open(full, "rb").read()[:4000])
    core.store().update(ST.TAB, "id", row["id"], {"short_id": "paid_fuller.zip"})
    assert set(_back(st, tmp_path, 3)[0]) == had and had and [r["short_id"] for r in _rows()] == ["paid_fuller.zip"] and os.path.exists(full)

def test_no_clip_is_bought_while_what_was_paid_cannot_be_kept(pics, eye, monkeypatch):
    st = first(); by, go_ = pics(st); monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: 1 / 0)
    with pytest.raises(SP.Held) as e: go_()
    assert SH.WAITS in str(e.value) and _asked(by, "pictures") and not _asked(by, "clips")      # it waits, and that is no failed try of the story

def test_no_picture_is_bought_while_drive_takes_nothing(job, monkeypatch, tmp_path):
    monkeypatch.setattr(PUB, "drive_upload", _stops(requests.ConnectionError("gone"), tmp_path, "requests")); monkeypatch.setattr(SP, "frame_zero", lambda *a, **k: pytest.fail("a picture was bought")); r = go()
    assert r["skipped"] == "unkept" and "held:" not in r["why"] and [c["dedupe_key"] for c in CARDS("slot_skipped")] == ["special|lost|outside"], (r, CARDS())
