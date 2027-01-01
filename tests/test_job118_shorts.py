"""JOB 118 points 4 and 5: up to three Shorts a day and three a film, by cells; a refused Short steps back and costs its film no try. Fake mode."""
import datetime as dt

import pytest

from whatifs import core, release as REL, scenecut as SC, storyshort as ST

NOW = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
H = dt.timedelta(hours=1)


def test_the_cells_keep_today_s_numbers(setting):
    assert [core.DEFAULTS[k][0] for k in ("PUBLIC_GAP_H", "LONG_SHORT_GAP_H", "SHORT_DAY_H", "SHORTS_DAY_MOST", "SCENE_SHORTS", "SCENE_AFTER_D")] == ["20", "6", "20", "2", "3", "1,3,5"]
    assert (REL.day_h(), SC.limit(), [SC.after_d(n) for n in (1, 2, 3)]) == (20, 3, [1, 3, 5])
    setting("SCENE_SHORTS", "3"); setting("SCENE_AFTER_D", "1,2,4"); assert (SC.limit(), [SC.after_d(n) for n in (1, 2, 3)]) == (3, [1, 2, 4])


@pytest.mark.parametrize("most,h,waits", [("2", "5", True), ("3", "5", False), ("3", "7", True)])
def test_a_third_short_of_a_day_goes_out_where_the_cells_say_so(monkeypatch, setting, most, h, waits):
    setting("SHORTS_DAY_MOST", most); setting("SHORT_DAY_H", h)
    core.store().append("Specials", [{"id": "SHNEW", "ts": core.iso(NOW), "kind": "short", "slate": f"{ST.MARK}x.1", "turns": ""}])
    monkeypatch.setattr(REL, "outs", lambda *a, **k: [("SHa", NOW), ("SHb", NOW + 6 * H)])      # 6 h and 0 h before the one asked for (India day: all three on 5 Jan)
    assert REL._same_day("SHNEW", NOW + 12 * H) is waits


@pytest.fixture
def two_films(monkeypatch, setting):
    setting("SCENE_ON", "TRUE"); films = [{"id": "LA", "yt_id": "a"}, {"id": "LB", "yt_id": "b"}]
    monkeypatch.setattr(SC, "films", lambda now=None: films); monkeypatch.setattr(SC, "follow_due", lambda now: "")
    SC._keep("LA", {"made": [], "now": {"ep": "SHA", "scene": 1, "tries": 1, "since": core.iso(NOW)}, "plan": [], "no": ""}, NOW)


def test_a_short_that_got_no_answer_steps_back_and_its_try_is_given_back(two_films):
    assert SC.due(NOW) == "LA"      # begun: it goes first, and held every other
    SC._step_back("LA", NOW)
    assert SC.due(NOW) == "LB" and SC._state("LA")["now"]["tries"] == 0 and SC._state("LA")["now"]["since"] == core.iso(NOW)      # its days run on
    assert SC.due(NOW + 7 * H) == "LA"
