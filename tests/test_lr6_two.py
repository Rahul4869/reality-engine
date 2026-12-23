"""A HIT MAY GET TWO SHORTS ON ONE DAY (the last rows, order 6, 23 Dec 2026): cell HIT_SHORTS_A_DAY, 1 as it ships. At 2 the second follow-up of an India day comes only when the PROVEN topic judge
passed both subjects and the month still pays one more planned Short; else one a day, as before. The month makes no Short more. And the four marks of a good Short are
one line of the weekly mail: aims, they hold nothing. Walked hour by hour through the real shorts2.run (tests/test_hitjoin_22dec.py). Offline."""
import collections
import datetime as dt
import inspect
import json

from tests.test_hitjoin_22dec import HIT_JAN, T, case, fresh, hit, india, world  # noqa: F401 (the fixture)
import pytest
from whatifs import brain as BR, core, digests as DG, shorts2 as SH, topicgate as TPG, topicroad as ROAD


def judge(monkeypatch, says):
    """The proven topic judge, its answers planted: says(premise) -> pass | fail | void. Returns the premises it was asked about."""
    asked = []
    def ans(topic, *a, **k): asked.append(topic); st = says(topic); TPG._put(TPG.pid(topic), st, {"fp": "", "version": TPG.version(), "why": "planted"}); return st, "planted"
    monkeypatch.setattr(ROAD, "holds", lambda: True); monkeypatch.setattr(TPG, "judge", ans); return asked


def per_day(rs): return collections.Counter(india(r) for r in rs)
def walk(w): return case(w, HIT_JAN, 3, HIT_JAN, push=False)      # the hit's own first days: enough for a second one of the day


def test_two_on_a_day_only_with_the_cell_and_both_passed(world, setting, monkeypatch):
    asked = judge(monkeypatch, lambda p: "pass"); one = walk(world); assert one and max(per_day(one).values()) == 1
    fresh(world); setting("HIT_SHORTS_A_DAY", "2"); got = walk(world); d = per_day(got)
    assert max(d.values()) == 2 and len(got) > len(one) and len({r["premise"] for r in got}) == len(got), d
    assert all(r["premise"] in asked for r in got if d[india(r)] == 2)      # both subjects of such a day stood before the judge


def test_a_first_subject_the_judge_did_not_pass_leaves_one_a_day(world, setting, monkeypatch):
    setting("HIT_SHORTS_A_DAY", "2"); judge(monkeypatch, lambda p: "pass"); now = world.now = T("2027-01-05 16:00"); hit(world)(); one_made(now)
    for st in ("fail", "void"):
        TPG._put(TPG.pid("What if thing 0 vanished?"), st, {"fp": "", "version": TPG.version(), "why": "planted"}); assert SH.second_today(now) is None and SH.second_today(now, ask=True) is None, st


def one_made(now):
    """Today's first follow-up of the hit is made and nine hours old."""
    t = core.iso(now - dt.timedelta(hours=9)); core.store().append("Specials", [{"ts": t, "id": "SH1", "kind": "short", "format": "D", "status": "POSTED", "made": t, "premise": "What if thing 0 vanished?", "follow_of": "SHOLD"}])


def test_every_door_of_the_second_one(world, setting, monkeypatch):
    now = world.now = T("2027-01-05 16:00"); hit(world)(); one_made(now); asked = judge(monkeypatch, lambda p: "pass"); assert SH.second_today(now, ask=True) is None       # the cell at 1
    setting("HIT_SHORTS_A_DAY", "2"); assert SH.second_today(now) and asked == [] and SH.second_today(now, ask=True) and "What if thing 0 vanished?" in asked      # the tick asks the judge nothing
    m = pytest.MonkeyPatch(); m.setattr(ROAD, "holds", lambda: False); got = SH.second_today(now); m.undo(); assert got is None                                                            # no proven judge
    m = pytest.MonkeyPatch(); m.setattr(SH, "room_for_one", lambda now=None: False); got = SH.second_today(now); m.undo(); assert got is None                                              # no room in the month
    m = pytest.MonkeyPatch(); m.setattr(SH, "_new_subject", lambda *a: None); got = SH.second_today(now, ask=True); m.undo(); assert got is None                                                # no second subject the judge passes
    core.store().append("Specials", [{"ts": core.iso(now), "id": "SH2", "kind": "short", "status": "HELD (short gate: short_open)", "made": "", "premise": "x", "follow_of": "SHOLD"}]); assert SH.second_today(now) is None      # its one try of the day is spent


def test_it_never_makes_one_more_in_the_month(world, setting, monkeypatch):
    now = world.now = T("2027-01-05 16:00"); setting("SHORTS_PER_MONTH", "1"); setting("SHORTS_PER_WEEK", "1"); hit(world)(); one_made(now); monkeypatch.setattr(SH, "second_today", lambda *a, **k: {"video_key": "SHOLD"}); assert SH.cadence(now, True)[0] is False


def test_the_cell_ships_at_one_and_the_live_callers():
    assert core.DEFAULTS["HIT_SHORTS_A_DAY"][0] == "1" and "second_today(" in inspect.getsource(SH.due) and "second_today(" in inspect.getsource(SH.run) and "second_today(" in inspect.getsource(SH.planned_follow)


def ana(i, views, engaged, pct, subs, day="2027-01-10"):
    core.store().append("Specials", [{"id": f"SHA{i}", "kind": "short", "yt_id": f"ya{i}", "status": "POSTED", "made": f"{day}T05:00:00Z", "ts": f"{day}T05:00:00Z"}])
    core.store().append("Analytics", [{"episode_id": f"SHA{i}", "yt_id": f"ya{i}", "views": views, "engaged_views": engaged, "avg_view_pct": pct, "subs": subs, "days": 9, "first_json": json.dumps({"views": views, "engaged": engaged})}])


def test_the_four_marks_are_one_line_and_hold_nothing():
    now = T("2027-01-24 05:00"); assert BR.aims_line(now) == []
    ana(1, 1000, 500, 64, 1); ana(2, 2000, 1200, 104, 4); assert BR.aims_line(now) == []            # two Shorts say nothing
    ana(3, 4000, 2800, 81, 4); ana(4, 50, 50, 300, 9); ana(5, 9000, 9000, 200, 90, "2026-11-01"); line, = BR.aims_line(now)      # one too small to read, one too old
    for w in ("3 Shorts", "60%", "aim 60%", "81%", "aim 70%", "1 of 3", "1.3", "aim 1"): assert w in line, (w, line)
    assert "aims_line" in inspect.getsource(DG.own_lines) and "aims_line" not in inspect.getsource(SH)
