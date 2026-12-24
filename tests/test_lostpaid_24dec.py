"""Row 19 (24 Dec 2026): the Sheet was put back to an older copy of itself: the row that knew a stopped film's paid pictures is gone or names an archive that a newer one replaced, the files are in Drive. The next try finds them there: no picture
is paid twice. Stand-in makers and Drive only."""
import os
import pytest
from whatifs import core, publish as PUB, storypics as SP, storyshort as ST
from tests.test_paid_24dec import _asked, _stop, eye, first, pics      # noqa: F401 - fixtures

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

# ------------------------------------------------------------------ a MADE film that is refused for one thing (storypics.brought, asked by storyview before its mend)
def test_what_a_made_film_was_paid_as_is_really_found_in_drive_for_its_mend(stopped, tmp_path):
    st = stopped; had = set(_back(st, tmp_path, 2)[0]); SP.spent(st); d = tmp_path / "mend"; d.mkdir()      # its film is made: the row is closed, the archive still lies there
    assert SP.brought(st, str(d)) is True and set(SP.paid(st, [2.0] * len(ST.shots(st)), str(d))[0]) == had
    e = tmp_path / "none"; e.mkdir(); assert SP.brought(dict(st, id="another-story"), str(e)) is False

def test_a_fault_in_the_asking_is_told_by_its_kind_and_never_as_a_drive_that_was_not_asked(stopped, tmp_path, monkeypatch):
    from whatifs import storymask as MASK
    said = []; monkeypatch.setattr(SP, "log", lambda t, *a, **k: said.append(t)); monkeypatch.delattr(MASK, "_in_store"); core.store().replace(ST.TAB, [])
    d = tmp_path / "d"; d.mkdir(); assert SP.brought(stopped, str(d)) is False; SP.back(stopped, str(d))
    assert len(said) == 2 and all("AttributeError" in t and "Drive was not asked" not in t for t in said)
