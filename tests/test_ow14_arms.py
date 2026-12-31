"""List 2, row 9 (23 Dec 2026, rulings 5 to 7): one fair test at a time. The desk's two bets wait in the list; ten Shorts a side, read by how many passed 900 views; none in the first five;
at ten bad Shorts in a row the running bet is told to every Short; and whether a topic is a thing the viewer touches every week is noted, never asked. Offline."""
import datetime as dt, json

import pytest

from whatifs import core, data, digests, playbook as PB, shorts2 as SH, topicroad as ROAD

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _ship(setting, monkeypatch):
    for k in ("SHORT_TRIAL_ON", "SHORT_PLAYBOOK_RULES", "SHORT_TRIAL_GAP_900", "TOPIC_ROAD_ON"): setting(k, core.DEFAULTS[k][0])
    setting("PLAYBOOK_ON", "TRUE"); setting("JUDGE_FROM", core.iso(NOW - dt.timedelta(days=60))); monkeypatch.setattr(core, "now_utc", lambda: NOW); monkeypatch.setattr(SH, "now_utc", lambda: NOW)


def short(i, views, trial="", day=20):
    t = core.iso(NOW - dt.timedelta(days=day)); core.store().append("Specials", [{"ts": t, "id": i, "kind": "short", "format": "D", "premise": f"What if {i}?", "made": t, "status": "POSTED", "yt_id": "y" + i, "trial": trial}])
    core.store().append("Lifetime", [{"yt_id": "y" + i, "video_key": i, "kind": "short", "published": t, "marks": json.dumps({"2": [2.0, views]}) if day > 2 else "{}"}])


def running():
    PB.short_daily(NOW - dt.timedelta(days=30)); return PB.short_trial()


def test_the_list_holds_the_two_bets_in_their_order_and_both_pass_the_rulebooks_door():
    assert len(data.SHORT_TRIALS) == 2 and "climb" in data.SHORT_TRIALS[0]["rule"] and "first picture" in data.SHORT_TRIALS[1]["rule"]
    r = running(); assert r["rule"] == data.SHORT_TRIALS[0]["rule"] and [x["status"] for x in PB.rows() if PB.is_short(x)] == ["trial", "queued"]


@pytest.mark.parametrize("on,off,want", [(7, 2, "active"), (4, 3, "retired"), (2, 7, "retired")])
def test_ten_a_side_are_read_by_how_many_passed_900(on, off, want):
    r = running(); rid = r["rule_id"]
    for n in range(10): short(f"SHA{n}", 1500 if n < on else 400, f"{rid}:on"); short(f"SHB{n}", 1500 if n < off else 400, f"{rid}:off")
    PB.short_daily(NOW); x = next(q for q in PB.rows() if q["rule_id"] == rid); assert x["status"] == want and f"{on} of 10" in x["note"] and f"{off} of 10" in x["note"], x["note"]


def test_nine_a_side_is_no_verdict_and_an_unread_short_does_not_count():
    r = running(); rid = r["rule_id"]
    for n in range(9): short(f"SHA{n}", 1500, f"{rid}:on"); short(f"SHB{n}", 100, f"{rid}:off")
    short("SHA9", 1500, f"{rid}:on"); short("SHB9", 100, f"{rid}:off", day=1); PB.short_daily(NOW); assert PB.short_trial()["rule_id"] == rid


def test_no_bet_rides_in_the_first_five():
    running(); assert SH._trial_arm("SHX") == ""
    for n in range(5): short(f"SH{n}", 1500)
    assert SH._trial_arm("SHX").endswith(":on")


def test_at_ten_bad_shorts_in_a_row_the_running_bet_is_told_to_every_short(monkeypatch):
    from whatifs import coldstart as RSK
    r = running(); [short(f"SH{n}", 100, f"{r['rule_id']}:on") for n in range(10)]
    monkeypatch.setattr(RSK, "state", lambda c=None: "topic"); assert SH._trial_arm("SHX").endswith(":off")
    monkeypatch.setattr(RSK, "bad_run", lambda: True); assert SH._trial_arm("SHX").endswith(":on")


def test_ten_in_a_row_is_read_from_the_shorts_themselves(setting):
    from whatifs import coldstart as RSK
    setting("COLD_VIEWS_48H", "900"); setting("COLD_OPENING_AT", "10")
    def mon(i, v): core.store().append("Monitor48", [{"yt_id": "y" + i, "kind": "short", "video_key": i, "published": core.iso(NOW - dt.timedelta(days=20)), "v48": v}])
    for n in range(9): short(f"SH{n}", 300); mon(f"SH{n}", 300)
    assert not RSK.bad_run(); short("SH9", 300); mon("SH9", 300); assert RSK.bad_run()


def test_a_thing_the_viewer_touches_is_noted_on_the_topic_row_and_read_at_twenty():
    from whatifs import premise as PRM
    row = PRM._bench_row({"premise": "What if a plastic bottle never stopped sinking?", "headline": "h", "family": "", "ptype": "body", "combined": 9}, "bench"); assert row["touched"] == "yes" and core.TABS["Premise_Bench"][-1] == "touched"
    assert ROAD.touched("What if a black hole passed Earth?") == "no" and ROAD.touched("What if your phone never died?") == "yes"
    for n in range(19): short(f"SH{n}", 100 * n); core.store().append("Premise_Bench", [{"bench_id": f"B{n}", "status": "USED", "premise": f"What if SH{n}?", "touched": "yes" if n % 2 else "no"}])
    assert not ROAD.touch_line(NOW); short("SH19", 1900); core.store().append("Premise_Bench", [{"bench_id": "B19", "status": "USED", "premise": "What if SH19?", "touched": "yes"}])
    (line,) = ROAD.touch_line(NOW); assert "10 of" in line and line in digests.own_lines(NOW)
