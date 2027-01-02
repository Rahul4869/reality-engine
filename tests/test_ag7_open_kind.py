"""AG7: opening kind labels from plain code, median skip/watch stats, one plain line for Shorts writer and reel planner, welcome for other kinds, quiet once-a-day errors."""
import datetime as dt, json
import pytest
from whatifs import breakout as BR, core, publish as PUB, scenecut as SC, shorthook as SHH, shorts2 as SH

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
def ago(h): return core.iso(NOW - dt.timedelta(hours=h))


def _add_reel(sid, kind, hours=72, views=400, skip=None, watch_ms=None, sec=30.0):
    sig = {}
    if skip is not None: sig["reels_skip_rate"] = skip
    if watch_ms is not None: sig["ig_reels_avg_watch_time"] = watch_ms
    turns = f"open_kind={kind}" if kind else ""
    core.store().append("Specials", [{"ts": ago(hours), "id": sid, "kind": "short", "status": "POSTED",
                                      "made": ago(hours), "sec": sec, "turns": turns, "title": sid}])
    plays = {"now": views, "48": views, "at": ago(1), **({"sig": sig} if sig else {})}
    core.store().append("Release_Sheet", [{"ts": ago(hours), "id": sid, "platform": "instagram",
                                           "kind": "short", "native_id": f"ig{sid}", "plays": json.dumps(plays)}])


# ------------------------------------------------------------------ 1. ONE label per piece, plain code, unsure = empty
def test_1_open_kind_labeled_when_planned_and_kept_in_turns():
    assert BR.open_kind({"seen": "A bridge collapses behind the bus"}, "Nobody made it across.") == "danger"
    assert BR.open_kind({"danger": True}, "He stepped outside.") == "danger"
    assert BR.open_kind({}, {"who": "maya", "say": "Leave the door open."}) == "line"
    assert BR.open_kind({}, '"Watch the floor," she whispered.') == "line"
    assert BR.open_kind({}, {"who": "narrator", "say": "Why do shadows stretch before dusk?"}) == "question"
    assert BR.open_kind({"seen": "A bicycle floats ten feet above the road"}, "Every bike stopped touching the ground.") == "wonder"
    assert BR.open_kind({"seen": "Maya slams the iron gate shut"}, "She did not look back.") == "act"
    assert BR.open_kind({"seen": "A quiet room"}, "Because air thins at altitude, your ears pop first.") == "telling"
    assert BR.open_kind({"seen": "A quiet grey street"}, "Rain fell on Tuesday.") == ""
    assert BR.open_kind({}, "") == ""
    # Kept in the existing turns cell (no new tab or column)
    t = BR.turns_with_open_kind("story_scene_of=SF1;story_scene=1", "act")
    assert t == "story_scene_of=SF1;story_scene=1;open_kind=act"
    assert BR.open_kind_of({"turns": t}) == "act"
    assert BR.open_kind_of({"turns": "open_kind=bogus"}) == ""
    # Wired into scenecut.turns_of and shorthook.before_spend
    assert "open_kind=wonder" in SC.turns_of("SF1", {"scene": 2, "open_kind": "wonder"})
    rec = {}
    SHH.before_spend({"beats": [{"picture": "Maya grabs the rope", "line": "Hold on."}]}, "A", "EP1", [], rec)
    assert BR.open_kind_of(rec) == "act"


# ------------------------------------------------------------------ 2. medians, 48h, 200 views, >=4 pieces, >=8 points diff
def test_2_opening_stats_median_thresholds_and_filters():
    # act: 4 eligible pieces, median skip = 34 (all median = 48.5 -> diff -14.5 >= 8), median watch = 21600/30000 = 72%
    for i, (sk, wm) in enumerate([(30, 21000), (33, 21300), (35, 21900), (38, 22200)]):
        _add_reel(f"A{i}", "act", hours=72, views=400, skip=sk, watch_ms=wm, sec=30)
    # telling: 4 eligible pieces, median skip = 58 (diff +9.5 >= 8), median watch = 12000/30000 = 40%
    for i, (sk, wm) in enumerate([(56, 11400), (57, 11700), (59, 12300), (62, 12600)]):
        _add_reel(f"T{i}", "telling", hours=72, views=400, skip=sk, watch_ms=wm, sec=30)
    # wonder: 4 eligible pieces near the middle (skip 48 -> diff 0.5 < 8 -> silent)
    for i, sk in enumerate([47, 48, 48, 49]):
        _add_reel(f"W{i}", "wonder", hours=72, views=400, skip=sk, watch_ms=16500, sec=30)
    # danger: only 3 eligible pieces (4th is too young, 5th has <200 views -> silent)
    for i in range(3): _add_reel(f"D{i}", "danger", hours=72, views=400, skip=10, watch_ms=27000, sec=30)
    _add_reel("D_YOUNG", "danger", hours=40, views=900, skip=10, watch_ms=27000, sec=30)
    _add_reel("D_LOW", "danger", hours=96, views=199, skip=10, watch_ms=27000, sec=30)
    stats = BR.opening_stats(NOW)
    assert stats["total"] == 15  # 12 + 3 eligible (young and low-view excluded)
    assert set(stats["speaking"]) == {"act", "telling"}
    assert round(stats["kinds"]["act"]["skip"]) == 34 and round(stats["kinds"]["act"]["watch"]) == 72
    assert round(stats["kinds"]["telling"]["skip"]) == 58 and round(stats["kinds"]["telling"]["watch"]) == 40
    assert "wonder" not in stats["speaking"] and "danger" not in stats["speaking"]


# ------------------------------------------------------------------ 3. ONE plain line for Shorts writer and reel planner
def test_3_one_plain_line_for_shorts_writer_and_reel_planner(monkeypatch):
    # Under the counts: empty line
    for i in range(3): _add_reel(f"A{i}", "act", skip=34, watch_ms=21000, sec=30)
    assert BR.opening_line(NOW) == ""
    _add_reel("A3", "act", skip=34, watch_ms=21000, sec=30)
    for i in range(4): _add_reel(f"T{i}", "telling", skip=58, watch_ms=12000, sec=30)
    monkeypatch.setattr(BR, "now_utc", lambda: NOW)
    line = BR.opening_line(NOW)
    assert line.startswith("Our last 8 reels:")
    assert "openings where somebody acts were skipped by 34 in 100" in line
    assert "openings where the narrator explains first were skipped by 58 in 100" in line
    assert "watched 70 in 100" in line and "watched 40 in 100" in line
    for banned in ("must ", "always ", "never ", "rule", "promise"):
        assert banned not in line.lower()
    # Reaches Shorts writer (_company)
    assert line in SH._company({"premise": "what if gravity blinked"}, "EP1")
    # Reaches reel planner (scenecut.look_pick)
    seen_prompts = []
    script = {"lines": [{"say": "A bridge cracks open.", "place": "bridge"}, {"say": "Run now.", "place": "bridge"}], "rows": [{}, {}]}
    cands = [{"i": 0, "j": 1, "places": ["bridge"], "seconds": 30}]
    monkeypatch.setattr("whatifs.comicfilm._had", lambda lid: 0.0)
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda *a, **k: (True, ""))
    SC.look_pick(script, {}, cands, "SF1", limit=1, ask=lambda r, s, p, **k: seen_prompts.append(p) or {"picks": [{"index": 0}]})
    assert seen_prompts and line in seen_prompts[0]


# ------------------------------------------------------------------ 4. one in four stays free / other kinds stay welcome
def test_4_line_welcomes_other_kinds_and_planner_stays_open():
    for i in range(4): _add_reel(f"A{i}", "act", skip=34, watch_ms=21000, sec=30)
    for i in range(4): _add_reel(f"T{i}", "telling", skip=58, watch_ms=12000, sec=30)
    line = BR.opening_line(NOW)
    assert "other kinds stay welcome" in line.lower()
    assert SC.FREE_EVERY == 4
    _weights, free, _turn = SC._learn_plan([], 3)
    assert free is True


# ------------------------------------------------------------------ 5. missing data, empty tabs, IG down -> silent & <=1 error/day
def test_5_missing_data_empty_tabs_and_errors_logged_once_a_day(monkeypatch):
    logged = []
    monkeypatch.setattr(BR, "log", lambda msg, level="INFO", *a, **k: logged.append((level, msg)))
    BR._OPEN_ERR_DAY.clear()
    # Empty tabs: absent, nothing logged
    assert BR.opening_line(NOW) == "" and logged == []
    # Missing sig / missing numbers / zero duration: absent, nothing logged
    for i in range(4): _add_reel(f"M{i}", "act", skip=None, watch_ms=None, sec=0)
    assert BR.opening_line(NOW) == "" and logged == []
    # IG failing across repeated ticks on the same day: logged at most once a day
    core.store().replace("Release_Sheet", [
        {"ts": ago(50), "id": "R1", "platform": "instagram", "kind": "short", "native_id": "igR1", "plays": ""},
        {"ts": ago(50), "id": "R2", "platform": "instagram", "kind": "short", "native_id": "igR2", "plays": ""},
    ])
    monkeypatch.setattr(PUB, "ig_signals", lambda mid: ({}, "Instagram did not answer: timeout"))
    BR.reels(NOW); BR.reels(NOW + dt.timedelta(hours=1))
    assert len([x for x in logged if x[0] in ("WARN", "ERROR")]) == 1
    # Unexpected error inside opening_line: caught, returns "", logged at most once a day
    logged.clear()
    def boom(): raise RuntimeError("sheet unavailable")
    monkeypatch.setattr(BR, "store", boom)
    assert BR.opening_line(NOW) == ""
    assert BR.opening_line(NOW + dt.timedelta(hours=2)) == ""
    assert len([x for x in logged if x[0] in ("WARN", "ERROR")]) == 1
    # Next day logs once again
    assert BR.opening_line(NOW + dt.timedelta(days=1)) == ""
    assert len([x for x in logged if x[0] in ("WARN", "ERROR")]) == 2


# ------------------------------------------------------------------ 6. the number's scale; the small stories of our own (2 Jan 2027)
@pytest.mark.parametrize("scale", [1.0, 0.01])
def test_6_a_skip_rate_told_as_a_share_is_read_as_one_of_a_hundred(scale):      # Meta marks the number "in development" and does not write its scale
    for k, rates in {"act": (30, 33, 35, 38), "telling": (56, 57, 59, 62)}.items():
        for i, s in enumerate(rates): _add_reel(f"{k}{i}", k, skip=s * scale)
    s = BR.opening_stats(NOW); assert (round(s["kinds"]["act"]["skip"]), round(s["kinds"]["telling"]["skip"])) == (34, 58) and set(s["speaking"]) == {"act", "telling"} and "skipped by 34 in 100" in BR.opening_line(NOW)


def test_7_a_small_story_of_our_own_bears_its_opening_kind():
    from tests.test_story_write import raw
    from whatifs import storyrun as STR, storyshort as ST
    st = ST.read(raw()); st["beats"][0]["lines"][0].update(who="narrator", say="What would you do?"); ST.shots(st)[0]["start"] = "A quiet room."; rec = {"turns": "stake=x"}
    STR.opened_by(rec, st); assert rec["turns"] == "stake=x;open_kind=question"
