"""JOB 28 J1: the set holds ids and numbers only; the bar is in code, not in the set."""
import json, os, re
from whatifs import filmjudge as FJ
SET = json.load(open(FJ.SET_PATH, encoding="utf-8"))

def test_the_set_holds_ids_and_numbers_only():
    """Nothing of theirs but an id, a channel name, a view count and a role: no title, no caption, no word of what they said."""
    ok = {"id", "channel", "views", "realistic", "recorded", "role", "pair", "hit", "hit_views", "flop", "flop_views"}
    rows = SET["tops"] + SET["design_tops"] + SET["pairs"]
    for r in rows:
        assert set(r) <= ok, set(r) - ok
        for k in ("id", "hit", "flop"):
            if k in r: assert re.fullmatch(r"[A-Za-z0-9_-]{11}", r[k]), r[k]
        assert all(len(str(v)) < 60 for v in r.values() if not isinstance(v, dict)), r

def test_at_most_two_pairs_a_channel():
    from collections import Counter
    assert max(Counter(p["channel"] for p in SET["pairs"]).values()) <= 2 and len(SET["pairs"]) == 8

def test_a_pair_is_one_channel():
    """A hit and its flop are the same channel's: the hit's own channel is named once per pair and its views are above the flop's."""
    tops = {t["id"]: t["channel"] for t in SET["tops"]}
    for p in SET["pairs"]:
        assert p["hit_views"] > 3 * p["flop_views"], p
        if p["hit"] in tops: assert tops[p["hit"]] == p["channel"], p

def test_the_bar_is_in_code_not_in_the_set():
    """M1 to M6 are constants of filmjudge.py, pinned here; the set carries no threshold."""
    assert FJ.BAR["M1"] == (6, 6) and FJ.BAR["M3_planted"] == (9, 10) and FJ.BAR["M3_clean"] == (9, 10) and FJ.BAR["M4_tops"] == (6, 6) and FJ.BAR["M7"] == (7, 8)
    assert FJ.BAR["M4_figure"] == (4, 4) and FJ.BAR["M4_design"] == (1, 1) and FJ.BAR["M5"] == (7, 8) and FJ.BAR["M6_pro"] == (9, 10) and FJ.BAR["M6_ours"] == 0 and "M6_agree" not in FJ.BAR
    assert FJ.MIN_OURS == 3 and FJ.CALIB_MOST_INR == 600.0
    raw = open(FJ.SET_PATH, encoding="utf-8").read().lower()
    for word in ("threshold", "bar", "mark\"", "limit"): assert word not in raw.replace("the numbers", ""), word

FOUR = ("length_s", "median_shot_s", "longest_shot_s", "first_change_s")
DESIGN_5_1 = {"9_WNQtFkz3U": (74, 1.75, 4.4, 1.1), "jXH8kEj7Lks": (73, 1.7, 4.7, 1.9), "T2IXHs8UKd0": (46, 1.5, 4.2, 2.1),
              "hzKoTQZznos": (59, 1.4, 3.0, 0.8), "GNI6NRZRIes": (70, 1.7, 5.0, 1.4), "0hZsdQiiGtc": (63, 1.7, 6.4, 2.5)}      # DESIGN_18DEC 5.1, film by film

def test_the_tops_recorded_numbers_are_the_designs_own_and_nothing_is_invented():
    """R1: each top carries ONLY the four values the design gives film by film (length, median shot, longest shot, first change); words a second,
    the last shot, the thirds, frame-0 light and the fade have a range for the tops and no value of their own: they stay null, never filled."""
    assert [t["id"] for t in SET["tops"]] == list(DESIGN_5_1) and FJ.M1_PROVEN_ON == FOUR
    for t in SET["tops"]:
        r = t["recorded"]; assert set(r) == set(FJ.GATES) | {"fade"}, r
        assert tuple(r[k] for k in FOUR) == DESIGN_5_1[t["id"]], t["id"]
        assert all(r[k] is None for k in r if k not in FOUR), t["id"]
