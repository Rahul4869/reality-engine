"""Job 89 part 5: the shortest honest road from a public film's numbers to the next paper. One film gives birth to one lesson at most, and a lesson that held is taken back when later films speak against it. Offline, WI_FAKE=1."""
from __future__ import annotations

import datetime as dt

from tests.test_lessons_27dec import NOW, _curve_leaving_at, _make_paper, fresh_store  # noqa: F401 - the store of that file, for these tests too
from whatifs import comicwrite as CW, lessons as LS


def _teach(fid, day, gap_long=True, drop=0.35, views=2000):
    return LS.teach_ours(fid, _curve_leaving_at(180.0, (75.0, 115.0), drop_size=drop), 180.0, paper=_make_paper(worry_gap_long=gap_long), views=views, now=NOW + dt.timedelta(days=day))


def test_one_film_gives_birth_to_one_lesson_at_most():
    """The fourth of these films is the fourth vote for two lessons at once (the worry gap and the laugh gap): it may start one, the next film the other."""
    born = []
    for i in range(5):
        new = _teach(f"F_{i}", i); born.append([lid for lid, _l in new]); assert len(new) <= 1, (i, new)
    assert born[3] == ["LSN-worry_gap_s-low-ours"], born      # the first of the book's features with the most votes
    assert dict(LS.load_lessons())["LSN-worry_gap_s-low-ours"]["for"] == [f"F_{i}" for i in range(5)], "kept with its proof: the films that voted for it"


def test_a_lesson_that_held_is_taken_back_when_later_films_speak_against_it():
    for i in range(5): _teach(f"F_{i}", i)
    lid = "LSN-worry_gap_s-low-ours"; book = dict(LS.load_lessons()); l = book[lid]; l["state"] = "holds"; LS.save_lesson(lid, l, now=NOW)
    assert any(l["say"] in x for x in LS.writer_lines()), "while it holds, the writer is given it"
    def later(i):      # a later film whose viewers left where the worry came soon: its vote on the worry gap is the other way
        LS._save_obs(f"ours:G_{i}", {"from": "ours", "ref": f"G_{i}", "ts": (NOW + dt.timedelta(days=10 + i)).isoformat(), "views": 2000, "votes": {"worry_gap_s": "high"}, "paper": {}, "drop_top3": 0.1, "drop_mean": 0.05}, now=NOW + dt.timedelta(days=10 + i))
        return LS._promote_from_obs("ours", LS.OURS_WINDOW, LS.OURS_NEED, LS.OURS_MIN_FILMS, now=NOW + dt.timedelta(days=10 + i))
    for i in range(3): later(i)      # three against out of the last five is not yet enough
    assert dict(LS.load_lessons())[lid]["state"] == "holds"
    later(3)                         # the fourth against in the last five: taken back
    l = dict(LS.load_lessons())[lid]; assert l["state"] == "dropped" and l.get("taken_back") and len(l["against"]) >= LS.OURS_NEED, l
    assert not any(l["say"] in x for x in LS.writer_lines()) and l["say"] not in CW.learned(), "the next paper no longer hears it"
