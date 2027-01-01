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
    made, lost, shorts, _wasted, left = K.month_of_films(doors, monkeypatch, tmp_path, 1, 31)
    print(f"January with Rs {more:.0f} more a film: films {made}, lost {lost}, left Rs {left}")
    assert made >= 8 and shorts >= made and not lost and left >= 0      # eight films, each with its own Short (governor.unit_shorts, 1 Jan 2027): at every one of these prices the same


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


@pytest.mark.parametrize("more", [10.0, 20.0, 45.0, 80.0])
def test_a_film_that_is_begun_is_finished_at_the_other_small_steps_too(doors, monkeypatch, tmp_path, more):
    """1 Jan 2027: with a machine start of its own for the brake's first scenes (b997740d) each film cost USD 0.48 more than the plan counts: the month's last one or two were begun, paid, and a quarter of their views stood still."""
    test_a_little_dearer_film_takes_no_two_films_from_january(doors, monkeypatch, tmp_path, more)


def test_a_whole_film_is_one_start_of_the_machine(doors, monkeypatch, tmp_path):
    """The brake looks at the first twelve while the machine makes the next: the film pays one start, what the plan counts (PA.FILM_USD), and no second."""
    from whatifs import cloud_motion as CM, freemotion as FM
    from tests import test_k23_second_pass as K
    starts, looked, take = [], [], doors.take
    def watched(what, jobs, ep, film=None, watch=None):
        starts.append(len(jobs)); got = take(what, jobs, ep, film=film); made = {}
        for j in jobs: made[j["key"]] = got.get(j["key"], []); looked.append((len(made), watch(dict(made)))) if watch else None
        return got
    monkeypatch.setattr(doors, "take", watched); _p, _s, moved = K.one_film(doors, tmp_path, "SC1", 560.0)
    scene = CM.take_s({"w": PA.CLIP_W, "h": PA.CLIP_H, "n": CM.grid(4.4 + PA.BREATH_S), "sharp": True}) * CM.RATE
    assert len(starts) == 1 and moved == 1.0 and not any(no for _n, no in looked) and FM.used_usd() == pytest.approx(K.BOOT_USD + starts[0] * scene, abs=1e-3) and FM.used_usd() <= PA.FILM_USD + 0.03
