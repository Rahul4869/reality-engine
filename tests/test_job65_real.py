"""JOB 65 part 2 - REAL FIGURES BEFORE A GUESS: the next story's writer reads where an AI viewer would have left our last films (leavelook.writer_line).
As soon as a film has REAL figures on tab Lifetime (who played on, the second where most viewers left, the share watched), those are shown for that
film and the guess is not; none = the guess, named as a guess. No real figure is made up. Fake mode, no keys."""
import json

import pytest

from whatifs import core, leavelook as LL, lifetime as LIFE


@pytest.fixture(autouse=True)
def _asked_again(setting): setting("REPEAT_JUDGES_ON", "TRUE")      # 1 Jan 2027: while the guess is not asked for (it ships so) the writer is shown real figures alone (leavelook.real_line); these tests are of the two side by side


def _short(sid, leave_s, why, at):
    rec = {"leave": {"status": "read", "answer": {"leave_s": leave_s, "why": why}, "at": at}}
    core.store().append("Specials", [{"ts": at, "id": sid, "kind": "short", "title": f"Film {sid}", "format": "D", "status": "PUBLIC", "sec": "30", "stranger": json.dumps(rec)}])

def _life(sid, views, held=None):
    core.store().append(LIFE.TAB, [{"yt_id": "Y" + sid, "video_key": sid, "kind": "short", "published": "2026-12-20T10:00:00Z",
                                    "days": json.dumps([[0, views, views * 3 // 4, round(views * 0.62, 1), 2, 0]]), "held": json.dumps(held or {}), "at3": ""}])


def test_a_film_with_real_figures_shows_them_and_not_the_guess():
    _short("RF1", 4, "Nothing moves after the first picture.", "2026-12-20T10:00:00Z")
    _short("RF2", 9, "The middle drags.", "2026-12-21T10:00:00Z")
    _life("RF1", 2000, {"1": 90, "3": 72, "5": 40, "end": 18})
    line = LL.writer_line()
    one = line.split("'Film RF1'")[1].split("'Film RF2'")[0]
    assert "Nothing moves" not in one and "guess" not in one                         # the guess of a film with real figures is not shown
    assert "75 of 100" in one and "62%" in one and "between second 3 and second 5" in one, one      # who played on, the share watched, where most left
    two = line.split("'Film RF2'")[1]
    assert "guess" in two and "at 9 s (The middle drags.)" in two                    # no figures: the guess, named as a guess
    assert "\n" not in line


def test_too_few_views_or_no_row_is_no_real_figure_and_nothing_is_made_up():
    _short("RF3", 5, "The first picture is dark.", "2026-12-22T10:00:00Z")
    _life("RF3", 40, {"1": 90, "3": 10})                                              # under the views a share needs
    line = LL.writer_line(); assert "guess" in line and "of 100" not in line and "%" not in line
    _short("RF4", 6, "Slow.", "2026-12-23T10:00:00Z"); _life("RF4", 1000)             # views enough, no curve read: only what was read is said
    four = LL.writer_line().split("'Film RF4'")[1]
    assert "75 of 100" in four and "62%" in four and "between second" not in four
