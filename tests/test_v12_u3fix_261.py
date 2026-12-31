"""U3Q-261 (DEFERRED_TRIAGE 261; J11 register G10-F4): click-through, the 30-s hold, % watched (and subs per 1,000 views) showed 0 when nothing was
read - a number nobody measured. A tile with nothing read now says "no reading yet" with "-"; a tile with readings shows their mean."""
from whatifs import core

TILES = ("ctr", "rel30", "apv", "subs1k")


def test_a_tile_with_nothing_read_says_no_reading_never_0():
    from whatifs import dash as DSH
    k = DSH._progress()["kpis"]
    for n in TILES:
        assert (k[n]["v"], k[n]["unit"], k[n]["good"]) == ("-", "", "no reading yet"), (n, k[n])
        assert k[n]["v"] != 0
    assert k["ctr"]["label"] == "Click-through" and k["rel30"]["label"] == "30-s hold" and k["apv"]["label"] == "Average % watched" and k["subs1k"]["label"] == "Subs per 1,000 views"


def test_only_the_tiles_with_readings_show_a_number():
    from whatifs import dash as DSH
    core.store().append("Analytics", [{"episode_id": "EPN1", "yt_id": "epn1", "views": "2000", "ctr": "5", "subs": "4"},
                                      {"episode_id": "EPN2", "yt_id": "epn2", "views": "2000", "ctr": "7", "subs": "0"}])
    k = DSH._progress()["kpis"]
    assert (k["ctr"]["v"], k["ctr"]["unit"], k["ctr"]["good"]) == (6.0, "%", "higher is better"), k["ctr"]
    assert (k["subs1k"]["v"], k["subs1k"]["good"]) == (1.0, "rising is the goal"), k["subs1k"]
    assert (k["rel30"]["v"], k["rel30"]["good"]) == ("-", "no reading yet") and (k["apv"]["v"], k["apv"]["good"]) == ("-", "no reading yet"), (k["rel30"], k["apv"])
