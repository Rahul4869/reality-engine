"""Job 67 part 1, THE ORDER OF THE FILMS: of two ready films of the same kind the one made first goes public first, also when it was held for a tick or two by a passing fault (Drive did not answer, a try
that failed); an older film that cannot go for long (its door is shut, its platform says no every time) holds nobody: after six hours at most the next one passes, the same day. Fake mode, no keys, no network."""
import pytest
from whatifs import core, launch as LA, publicdoor as DOOR, publish as PUB, release as REL
from tests.test_follow2_gap import _clean      # noqa: F401 - fixture: the gap of 4 hours, no translations, the old door
from tests.test_v12_release import H, NOW, _row, _short

OLD, NEW = "SHORD1", "SHORD2"

@pytest.fixture
def two(monkeypatch, setting):
    """Two finished Shorts that wait for uploads to open: OLD made two hours before NEW."""
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False)
    _short(monkeypatch, setting, OLD, now=NOW - 2 * H, premise="What if the Moon left tonight?"); _short(monkeypatch, setting, NEW, now=NOW - H, premise="What if rain fell upward?")
    assert not _row(OLD)["yt_id"] and not _row(NEW)["yt_id"]
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)

def _first_out(upto):
    """The ids in the order YouTube got them, ticks an hour apart from NOW + 1 h to NOW + upto h."""
    order = []
    for h in range(1, upto + 1):
        REL.settle(NOW + h * H)
        order += [s for s in (OLD, NEW) if _row(s)["yt_id"] and s not in order]
    return order

def _drive_misses(monkeypatch, sid, times):
    left = [1] * times; real = REL.master
    def master(row, path=None):
        if row["id"] == sid and left: left.pop(); raise REL.Unread("Google Drive did not answer just now")
        return real(row, path)
    monkeypatch.setattr(REL, "master", master)

@pytest.mark.parametrize("ticks", [1, 2])
def test_the_older_film_held_for_a_tick_or_two_by_a_passing_fault_is_public_first(monkeypatch, two, ticks):
    _drive_misses(monkeypatch, OLD, ticks)
    REL.settle(NOW + H); assert not _row(NEW)["yt_id"], "the newer film passed the older one that Drive held for one tick"
    assert _first_out(12) == [OLD, NEW]

def test_the_order_is_the_order_they_were_made_not_the_order_of_their_rows(monkeypatch, two):
    rows = core.store().rows(REL.TAB); core.store().replace(REL.TAB, [r for r in rows if r["id"] == NEW] + [r for r in rows if r["id"] != NEW])      # the newer one was handed over first
    assert _first_out(12) == [OLD, NEW]

def test_the_older_film_whose_door_stays_shut_holds_the_newer_one_six_hours_at_most(monkeypatch, two):
    real = DOOR.may_go_public; monkeypatch.setattr(DOOR, "may_go_public", lambda sid, *a, **k: (False, "no film verdict") if sid == OLD else real(sid, *a, **k))
    REL.settle(NOW + H); assert not _row(NEW)["yt_id"]
    out = _first_out(8); assert out == [NEW] and not _row(OLD)["yt_id"]      # the same day, by NOW + 8 h

def test_the_older_film_that_youtube_refuses_every_time_holds_nobody_once_its_record_is_closed(monkeypatch, two):
    real = PUB.yt_upload
    def up(*a, **k):
        if "Moon" in str(a[1] if len(a) > 1 else k.get("title")): raise RuntimeError("400 invalidTitle")
        return real(*a, **k)
    monkeypatch.setattr(PUB, "yt_upload", up)
    out = _first_out(8); assert out == [NEW] and REL.records(OLD)[0]["state"] == REL.FAILED

def test_a_hits_next_film_still_goes_before_all(monkeypatch, two):
    core.store().update("Specials", "id", NEW, {"follow_of": "SHX"})
    REL.settle(NOW + H); assert _row(NEW)["yt_id"] and not _row(OLD)["yt_id"]
