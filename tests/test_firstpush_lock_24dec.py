"""Row L41 (24 Dec 2026): "two finished films may wait until one had 900 views at 48 hours" must never stop the channel for good. A film that can no longer go out is not one that waits. Offline."""
import pytest
from whatifs import core, publicdoor as PD, release as REL, shorts2 as SH
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from tests.test_ownhand_24dec import LATER, WEEK, film, judge, may, ready, row, seen, title, waiting      # noqa: F401 - fixtures

DAY = TR.H(24)
OLD = core.iso(LATER - 32 * DAY)

@pytest.mark.parametrize("status", [SH.HAND_WAITS, "APPROVED", "UPLOAD_WAITING (YouTube could not be asked)"])
def test_films_past_the_window_in_which_they_are_sent_hold_nothing_back(film, status):
    """After a long pause: release.settle sends no film made more than LADDER_WINDOW_DAYS ago, so two of them would wait, and hold every start back, for ever."""
    sid, *_ = film; waiting(sid, 6, status=status, made=OLD); assert may() == (True, "") or may()[0]
    core.store().update("Specials", "id", "SHW0", {"made": core.iso(LATER)}); assert not may()[0]      # one of today beside the one that waits: two

def test_films_youtube_took_no_try_of_are_not_waiting(film):
    sid, *_ = film; waiting(sid, 2, status="UPLOAD_WAITING (YouTube videos 400)")
    assert not may()[0]
    for i in (0, 1): REL._save(f"SHW{i}", "youtube", LATER, state=REL.FAILED, checked=core.iso(LATER))
    assert may()[0]

def test_a_film_that_failed_for_good_does_not_keep_the_others_off_the_channel(ready):
    """The pipeline puts up the oldest film nobody put up, but not while another one is on its way: a failed one was on its way for thirty days."""
    sid, channel, sent = ready; core.store().append("Specials", [dict(row(sid), id="SHBAD", status="UPLOAD_WAITING (YouTube videos 400)", script="Other words. All of them.", sha="f" * 64)]); REL._save("SHBAD", "youtube", LATER, state=REL.FAILED, checked=core.iso(LATER))
    SH.posted_by_hand(WEEK); REL.settle(WEEK); assert sent.count("yt_upload") == 1 and row(sid)["yt_id"]

@pytest.mark.parametrize("status", [SH.TRIAL_KEPT, PD.NO_VERDICT, "HELD (his word: Don't publish)", "POSTED"])
def test_a_film_held_for_ever_is_not_one_that_waits(film, status):
    sid, *_ = film; waiting(sid, 6, status=status); assert may()[0]
