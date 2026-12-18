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
    assert FJ.BAR["M1"] == (6, 6) and FJ.BAR["M3_planted"] == (9, 10) and FJ.BAR["M3_clean"] == (9, 10) and FJ.BAR["M4_tops"] == (6, 6)
    assert FJ.BAR["M4_figure"] == (4, 4) and FJ.BAR["M4_design"] == (1, 1) and FJ.BAR["M5"] == (7, 8) and FJ.BAR["M6_agree"] == (9, 10)
    assert FJ.MIN_OURS == 3 and FJ.CALIB_MOST_INR == 600.0
    raw = open(FJ.SET_PATH, encoding="utf-8").read().lower()
    for word in ("threshold", "bar", "mark\"", "limit"): assert word not in raw.replace("the numbers", ""), word
