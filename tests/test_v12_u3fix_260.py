"""U3Q-260 (DEFERRED_TRIAGE 260; J11 register G10-F3): "trend": "flat" was a constant on all six tiles - his phone said "Steady." whatever the
numbers did. Each tile's trend is now the mean of its newest three readings against the three before (within 5% = steady); with fewer than six
readings no trend is said, and the page then prints no trend word."""
from whatifs import core


def _long(vals):
    core.store().append("Analytics", [{"episode_id": f"EPT{i}", "yt_id": f"ept{i}", "views": str(v), "ctr": str(c), "ret30": str(r), "avg_view_pct": str(a),
                                       "avg_view_sec": str(s), "subs": str(sb)} for i, (v, c, r, a, s, sb) in enumerate(vals)])


def test_the_trend_rule_compares_the_newest_three_readings_with_the_three_before():
    from whatifs import dash as DSH
    assert DSH._trend([4, 4, 4, 6, 6, 6]) == "up" and DSH._trend([6, 6, 6, 4, 4, 4]) == "down"
    assert DSH._trend([5, 5, 5, 5, 5, 5.2]) == "flat"                                  # +1.3%: steady
    assert DSH._trend([1, 1, 1, 1, 1, 1, 5, 5, 5]) == "up"                              # only the last six count
    assert DSH._trend([4, 4, 4, 6, 6]) == "" and DSH._trend([]) == ""                    # five readings: no trend said


def test_each_tile_carries_its_own_trend_from_its_own_readings():
    from whatifs import dash as DSH
    k = DSH._progress()["kpis"]
    assert {n: t["trend"] for n, t in k.items()} == {n: "" for n in ("ctr", "rel30", "apv", "stay", "subs1k", "hours_week")}, k      # nothing read: no trend
    _long([(1000, 4, 0.5, 40, 100, 5)] * 3 + [(1000, 6, 0.3, 40, 300, 1)] * 3)          # click-through up, 30-s hold down, % watched steady, hours up, subs down
    k = DSH._progress()["kpis"]
    got = {n: k[n]["trend"] for n in ("ctr", "rel30", "apv", "subs1k", "hours_week")}
    assert got == {"ctr": "up", "rel30": "down", "apv": "flat", "subs1k": "down", "hours_week": "up"}, got
    core.store().append("Analytics", [{"episode_id": f"SHT{i}", "yt_id": f"sht{i}", "views": "1000", "engaged_views": str(e), "days": "3"}
                                      for i, e in enumerate((700, 700, 700, 500, 500, 500))])
    assert DSH._progress()["kpis"]["stay"]["trend"] == "down"


def test_the_page_prints_no_trend_word_for_a_tile_without_a_trend(monkeypatch, setting, tmp_path):
    from tests.test_v12_owner_face import _full, _render
    s = _full(monkeypatch, setting)
    tiles = {"ctr": "up", "rel30": "down", "apv": "flat", "stay": ""}
    s["progress"]["kpis"] = {n: {"v": "-", "unit": "", "label": f"Tile {n}", "good": f"good words {n}", "trend": tr} for n, tr in tiles.items()}
    d = _render(s, tmp_path, "trend"); plan = d["videos"] + d.get("growth", "")      # JOB 23 Part 2: with the one list the tiles are under Growth (Videos on the older page)
    assert "Rising. Good words ctr" in plan and "Slipping. Good words rel30" in plan and "Steady. Good words apv" in plan, plan[-900:]
    assert "Good words stay" in plan and "Steady. Good words stay" not in plan, plan[-900:]
