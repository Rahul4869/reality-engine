"""H6 (the open rows, row 21, 23 Dec 2026): cold start and the floor of a paid follow-up follow the niche's own pile-up, as the 900 / 1,500 steps do - while their cell still holds the shipped
number; a number he typed himself stands. The niche tracker's rows are planted; offline, Rs 0."""
import datetime as dt

import pytest

from whatifs import breakout as BRK, coldstart as CS, core, lifetime as LIFE

NOW = dt.datetime(2027, 2, 10, 12, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def clean(setting):
    LIFE._LINES.clear(); setting("JUDGED_ON", "TRUE"); setting("JUDGE_FROM", "2027-01-01T00:00:00Z"); setting("COLD_VIEWS_48H", "900"); setting("WINNER_FLOOR_VIEWS", "1500"); yield; LIFE._LINES.clear()


def niche(foot=600, n=24):
    """`n` Shorts of small channels that stopped between `foot` and `foot` x 1.67, and a few far away on both sides."""
    ends = [foot + int(foot * 0.6 * i / n) for i in range(n)] + [40, 90, 4000, 30000]
    core.store().append(LIFE.NICHE_TAB, [{"id": f"N{i}", "kind": "short", "video_id": f"n{i}", "published": core.iso(NOW - dt.timedelta(days=15)), "v14": v} for i, v in enumerate(ends)])


def ours(*views):
    for i, v in enumerate(views):
        at = core.iso(NOW - dt.timedelta(days=9 - i)); core.store().append("Specials", [{"id": f"SH{i}", "kind": "short", "ts": at, "status": "POSTED"}])
        core.store().append("Monitor48", [{"video_key": f"SH{i}", "yt_id": f"y{i}", "kind": "short", "published": at, "v48": v}])


def test_three_shorts_at_700_are_no_cold_start_where_the_niche_stops_at_600():
    ours(700, 700, 700); assert CS.cold_start()["on"]                               # the typed 900
    niche(); LIFE._LINES.clear(); c = CS.cold_start(); assert LIFE.lines() == (600, 1000) and not c["on"] and c["line"] == 600


def test_a_number_he_typed_himself_stands(setting):
    ours(700, 700, 700); niche(); setting("COLD_VIEWS_48H", "800"); assert CS.cold_start()["on"] and CS.cold_start()["line"] == 800
    setting("WINNER_FLOOR_VIEWS", "2000"); assert not BRK.short_winner(1900, [100, 100, 100, 100, 100])[0]


def test_the_floor_of_a_paid_follow_up_is_the_niches_too():
    hist = [100, 100, 100, 100, 100]; assert not BRK.short_winner(1200, hist)[0]; niche(); LIFE._LINES.clear(); assert BRK.short_winner(1200, hist)[0] and not BRK.short_winner(990, hist)[0]


def test_the_question_every_rule_asks_uses_the_same_line():
    at = NOW - dt.timedelta(days=5); assert LIFE.judged(700, at) == "untested"; niche(); LIFE._LINES.clear(); assert LIFE.judged(700, at) == "tested" and LIFE.judged(1100, at) == "passed" and LIFE.judged(500, at) == "untested"
    assert LIFE.step({"2": [2, 700]}, [], 2, 3)["step"] == 2


def test_no_pile_or_a_switch_off_leaves_the_typed_lines(setting):
    niche(n=10); assert LIFE.lines() == (900, 1500); niche(foot=100, n=30); LIFE._LINES.clear(); assert LIFE.lines() == (900, 1500)
    niche(); LIFE._LINES.clear(); setting("NICHE_LINES_ON", "FALSE"); assert LIFE.lines() == (900, 1500)


def test_a_near_winner_held_back_is_told_the_line_that_really_held_it(monkeypatch, setting):
    from whatifs import ladder as LAD
    niche(); LIFE._LINES.clear(); setting("LADDER_ON", "TRUE"); setting("SHORTS_BREAKOUT_X", "3"); setting("BREAKOUT_MIN_HISTORY", "3"); setting("JUDGED_ON", "FALSE"); st = core.store()
    for i, h in enumerate((24 * 20, 24 * 21, 24 * 22, 30)):
        k, up = f"K{i}", core.iso(NOW - dt.timedelta(hours=h))
        st.append(LAD.TAB, [{"id": k, "premise": f"p{i}", "yt_id": f"z{i}", "made": up, "published": up, "status": "WAITING"}])
        st.append("Specials", [{"id": k, "kind": "short", "ts": up, "status": "POSTED", "yt_id": f"z{i}"}])
        if h > 48: st.append("Monitor48", [{"yt_id": f"z{i}", "video_key": k, "kind": "short", "published": up, "v24": 100, "v48": 100}])
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: 950 for y in ids}); BRK.monitor(NOW)
    assert "under the 1,000 a follow-up needs" in str(LAD.row("K3").get("note")), LAD.row("K3")
