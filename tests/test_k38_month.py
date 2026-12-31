"""JOB K38c: the month's count of films never rises when a film costs more, and Rs 34 more never takes two. See docs/CURRENT/SYSTEM.md."""
import json
import pytest
from whatifs import comicfilm as CF, core, governor as G, paintalive as PA
from tests.test_k23_month_money import JAN1, jan, pay      # jan is a fixture
from tests.test_k23_second_pass import doors      # a fixture


@pytest.mark.parametrize("more", [0.0, 34.0, 60.0])
def test_a_little_dearer_film_takes_no_two_films_from_january(doors, monkeypatch, tmp_path, more):
    """31 Dec 2026: nine films at Rs 0 more, seven at Rs 34, nine again at Rs 60 (51467f61): the stop was asked about clips the films had not bought, with the keep's tenth on top."""
    from tests import test_k23_second_pass as K
    inner = K.one_film
    monkeypatch.setattr(K, "one_film", lambda d, tmp, fid, had: inner(d, tmp, fid, had + more))
    made, lost, _shorts, _wasted, left = K.month_of_films(doors, monkeypatch, tmp_path, 1, 31)
    print(f"January with Rs {more:.0f} more a film: films {made}, lost {lost}, left Rs {left}")
    assert made >= 9 and not lost and left >= 0


def finished(k, inr, clips):
    fid = f"SC{k}"; core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(JAN1), "status": "POSTED"}])
    pay(fid, inr, JAN1); [pay(fid, 45.0, JAN1, item="hero_clip") for _ in range(clips)]
    core.store().append(CF.ST.TAB, [{"ts": core.iso(JAN1), "kind": CF.PAPER, "id": fid, "short_id": "made", "json": json.dumps({"id": fid})}])


@pytest.mark.parametrize("clips", [0, 2, 4])
def test_what_a_film_asks_of_its_stop_moves_with_its_cost_and_not_with_the_clips_it_bought(jan, clips):
    for k in range(3): finished(k, 700.0, clips)
    assert G.films_bare_inr() == pytest.approx(700.0)      # a film that bought fewer clips is no dearer and no cheaper to hold under its stop
    pay("SC1", 34.0, JAN1)
    assert G.films_bare_inr() == pytest.approx(734.0) and PA.bare_film_inr() >= 734.0


def test_fewer_than_three_finished_films_say_nothing(jan):
    finished(0, 700.0, 1)
    assert G.films_bare_inr() is None
