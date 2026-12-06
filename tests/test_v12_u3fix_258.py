"""U3Q-258 (DEFERRED_TRIAGE 258; J11 register G10-F1): the Shorts tile showed one reading - the last row (`round(stay[-1])`) - under the label
"Shorts: engaged views per view". It now shows every Short's engaged views over every Short's views, with his own median beside it."""
from whatifs import core


def _shorts(rows):
    core.store().append("Analytics", [{"episode_id": f"SHQ{i}", "yt_id": f"shq{i}", "pulled": f"2026-11-1{i}T09:00:00Z", "views": str(v),
                                       "engaged_views": str(e), "days": "3", "data_note": "ok (short)"} for i, (v, e) in enumerate(rows)])


def test_the_shorts_tile_is_every_shorts_engaged_views_over_every_shorts_views_not_the_last_row():
    from whatifs import dash as DSH
    _shorts([(1000, 900), (3000, 1500), (1000, 400)])                  # shares 90%, 50%, 40%: last 40, median 50, mean of shares 60, all of them 2800/5000 = 56
    core.store().append("Analytics", [{"episode_id": "EPLQ", "yt_id": "lngq", "views": "9000", "engaged_views": "100", "avg_view_sec": "200"}])   # a long video: not a Short
    t = DSH._progress()["kpis"]["stay"]
    assert (t["v"], t["unit"], t["good"]) == (56, "%", "your own median: 50% over 3 Shorts"), t
    assert t["label"] == "Shorts: engaged views per view (a proxy)"


def test_a_new_short_moves_the_tile_by_its_weight_not_to_its_own_reading():
    from whatifs import dash as DSH
    _shorts([(1000, 600), (1000, 600), (1000, 600)])
    assert DSH._progress()["kpis"]["stay"]["v"] == 60
    core.store().append("Analytics", [{"episode_id": "SHQ9", "yt_id": "shq9", "views": "1000", "engaged_views": "200", "days": "3", "data_note": "ok (short)"}])
    t = DSH._progress()["kpis"]["stay"]
    assert (t["v"], t["good"]) == (50, "your own median: 60% over 4 Shorts"), t          # (1800 + 200) / 4000 = 50, never the new Short's 20
