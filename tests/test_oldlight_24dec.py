"""24 Dec 2026: the light, the look and the words that every order carries may change; a film that was stopped before such a change still gets its paid pictures and clips back: they are known by what is drawn and what happens in them
(storypics._drawn_is), never by the words of the style. Stand-in makers only."""
import pytest

from whatifs import storypics as SP, storyshort as ST
from tests.test_paid_24dec import _asked, _stop, eye, first, pics      # noqa: F401 - fixtures

SEC = lambda st: [2.0] * len(ST.shots(st))

def _older(monkeypatch):
    """The orders as they went out before 24 Dec 2026, 14:00: one light for each mood, a blurred place behind everybody, and in no clip somebody may come in."""
    monkeypatch.setattr(SP, "light", lambda st, k: SP.LIGHT[SP._mood(st, k)]); monkeypatch.setattr(SP, "_look", lambda words, mood: words); monkeypatch.setattr(SP, "ENTERS", SP.re.compile(r"(?!)"))

def _back(st, tmp_path):
    d = tmp_path / "again"; d.mkdir(exist_ok=True); SP.back(st, str(d)); return SP.paid(st, SEC(st), str(d)), str(d)

@pytest.mark.parametrize("mood", ["TENDER", "EPIC", "MYSTERY"])
def test_what_was_paid_under_the_older_light_is_found_again(pics, eye, tmp_path, mood):
    st = first(); st["mood"] = dict(st["mood"], main=mood, second="", turn_beat=0, back_beat=0); own = ST.pictures(st); gone = own[1:3]
    m = pytest.MonkeyPatch()
    try: _older(m); was = {k: SP.picture_words(st, k) for k in own}; _stop(pics, eye, tmp_path, st, gone)
    finally: m.undo()
    assert any(was[k] != SP.picture_words(st, k) for k in own if k not in gone)      # the words of the order are others now
    (had, _clips), wd = _back(st, tmp_path); assert set(had) >= {k for k in own if k not in gone and ST.like(st, k) not in gone} and 1 in had
    by, _go = pics(st); SP.make(st, SEC(st), "SHS2", wd); assert not set(had) & set(_asked(by, "pictures"))

def test_a_clip_paid_before_somebody_was_allowed_to_come_in_is_found_again(pics, eye, tmp_path):
    st = first(); k = next(k for k in ST.filmed(st) if ST.shots(st)[k - 1]["figures"] and not ST.turned(st, k)); ST.shots(st)[k - 1]["act"] += ", a bus rolls into the picture"
    m = pytest.MonkeyPatch()
    try: _older(m); by, go = pics(st); go(); SP.save(st, "SHST", str(tmp_path / "wd")); was = SP.clip_words(st, k)
    finally: m.undo()
    assert was != SP.clip_words(st, k); (had, clips), _wd = _back(st, tmp_path); assert k in clips

def test_what_is_drawn_or_done_otherwise_is_not_taken_for_the_same(pics, eye, tmp_path):
    st = first(); by, go = pics(st); go(); SP.save(st, "SHST", str(tmp_path / "wd")); free = [k for k in ST.filmed(st) if k in ST.pictures(st) and not ST.turned(st, k) and not ST.like(st, k)]; a, b = free[0], free[1]
    ST.shots(st)[a - 1]["start"] += ", a red balloon on the left"; ST.shots(st)[b - 1]["act"] += ", and laughs out loud"; (had, clips), _wd = _back(st, tmp_path); assert a not in had and b in had and b not in clips
    st = first(); st["never"] = "a red balloon"; assert 1 not in _back(st, tmp_path)[0][0]      # what must not be seen is a part of what is drawn

def test_the_wide_look_speaks_of_the_far_background_alone():
    assert all("far background" in wide and not wide.startswith("A wide, deep picture, sharp") for wide in SP.WIDE.values())      # the nearest of three depths is soft (the order says so itself): this line leaves it be
