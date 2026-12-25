"""Job 70: the comic shots (whatifs/comicshots.py). Rows of shots on the voice's clock become a film without sound. Made-up examples only (a man and a kettle).
comicfig is another job's file: these tests put a stand-in module under the name whatifs.comicfig (plain coloured round-head figures)."""
import copy, json, os, subprocess, sys, types

import pytest

from whatifs import comicshots as CS

K = CS.WORDS["kind"]; MV = CS.WORDS["move"]; CAM = CS.WORDS["camera"]; MO = CS.WORDS["motion"]; CROPS = CS.WORDS["crop"]


# ------------------------------------------------------------------ made-up clocks and rows
def clock(lines=30, per=5, step=0.4, who=("", "hero")):
    """A voice of `lines` lines of `per` words, a word every `step` s (0.35 s sounding, then quiet)."""
    words, out = [], []
    for i in range(lines):
        out.append({"first": len(words), "last": len(words) + per - 1, "who": who[i % len(who)]})
        for j in range(per): t = len(words) * step; words.append({"w": f"w{len(words)}", "t0": round(t, 3), "t1": round(t + step - 0.05, 3)})
    return {"words": words, "lines": out}

def row(i, **kw):
    r = {"line": i, "word": i % 3, "kind": K[i % len(K)], "place": "abc"[i % 3], "crop": CROPS[i % 4], "light": "day",
         "who": [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}], "move": MV[i % len(MV)], "camera": CAM[i % len(CAM)],
         "thing": {"what": "kettle", "at": [0.65, 0.75], "motion": MO[i % len(MO)]} if i % 2 else None, "words": "a kettle" if i == 0 else "", "sound": "thud_soft" if i % 5 == 1 else ""}
    r.update(kw); return r

def good(n=30): return [row(i) for i in range(n)]

def faults(rows, c=None): return CS.check(rows, c or clock())


# ------------------------------------------------------------------ part 1: the check
def test_words_are_the_interface():
    assert CS.WORDS == {"kind": ("pair", "face", "hand", "crowd", "walk", "map", "count", "split", "word", "sign", "thought"), "crop": ("whole", "left", "middle", "right"),
                        "light": ("day", "night", "dusk"), "move": ("walk", "run", "turn", "point", "grab", "lift", "throw", "fall", "jump", "hug", "shiver", "laugh", "hide", "freeze"),
                        "camera": ("snap", "whip", "follow", "pull", "jolt", "drift"),
                        "motion": ("still", "comes", "goes", "flies", "drops", "leans", "nods", "hops", "shakes", "becomes", "blows", "bursts", "drains", "covers")}

def test_a_good_set_has_no_fault():
    assert faults(good()) == []

def _one(rows, c, word):
    got = faults(rows, c)
    assert got, f"no fault found, wanted: {word}"
    assert any(word in f for f in got), got
    assert all(f.startswith("row ") and " s: " in f for f in got), got
    return got

def test_a_word_not_in_words():
    for field, bad in (("kind", "chase"), ("crop", "top"), ("light", "noon"), ("move", "dance"), ("camera", "zoom")):
        rs = good(); rs[4][field] = bad; got = _one(rs, clock(), "not a word"); assert any(f.startswith("row 4 at ") for f in got)
    rs = good(); rs[3]["thing"]["motion"] = "spins"; _one(rs, clock(), "not a word")

def test_a_missing_field():
    rs = good(); del rs[6]["camera"]; got = _one(rs, clock(), "missing"); assert "row 6 at " in got[0]
    rs = good(); del rs[7]["who"][0]["at"]; _one(rs, clock(), "missing")
    rs = good(); del rs[5]["word"]; assert faults(rs) == []      # "word" may be absent: 0

def test_line_or_word_outside_the_clock():
    rs = good(); rs[29]["line"] = 30; _one(rs, clock(), "outside the clock")
    rs = good(); rs[8]["word"] = 5; _one(rs, clock(), "outside the clock")

def test_rows_out_of_order():
    rs = good(); rs[10], rs[11] = rs[11], rs[10]; got = _one(rs, clock(), "out of order"); assert any("row 11 at " in f for f in got)

def test_a_shot_over_four_and_a_half_seconds():
    rs = good(); del rs[12]; del rs[12]; got = _one(rs, clock(), "over 4.5"); assert any("row 11 at " in f for f in got)

def test_under_seventeen_changes_in_a_minute():
    c = clock(lines=40, per=5, step=0.4)                        # 80 s; a shot every 2 lines = 4 s: 15 changes a minute
    rs = [row(2 * i, word=0, words="") for i in range(20)]
    for i, r in enumerate(rs): r["kind"] = K[i % len(K)]; r["crop"] = CROPS[i % 4]; r["place"] = "abc"[i % 3]
    _one(rs, c, "changes in the minute")

def test_two_neighbours_with_the_same_kind_and_crop():
    rs = good(); rs[9]["kind"], rs[9]["crop"] = rs[8]["kind"], rs[8]["crop"]; got = _one(rs, clock(), "same kind and crop"); assert any("row 9 at " in f for f in got)
    rs = good(); rs[9]["kind"] = rs[8]["kind"]; assert faults(rs) == []      # the same kind in another crop is fine

def test_one_kind_over_35_per_cent():
    rs = good()
    for i in range(0, 30, 2): rs[i]["kind"] = "pair"
    _one(rs, clock(), "35 per cent")

def test_a_place_back_with_the_same_light_and_crop():
    rs = good(); rs[3]["crop"] = rs[0]["crop"]; rs[3]["kind"] = "map"; got = _one(rs, clock(), "comes back"); assert any("row 3 at " in f for f in got)
    rs[3]["light"] = "night"; assert faults(rs) == []

def test_words_on_the_picture_too_long():
    rs = good()
    for i in (3, 9, 15): rs[i]["words"] = "the kettle"
    _one(rs, clock(), "8 per cent")

def test_a_person_outside_the_frame():
    rs = good(); rs[13]["who"][0]["at"] = [1.2, 0.9]; got = _one(rs, clock(), "outside the frame"); assert "row 13 at " in got[0]

def test_a_sound_the_library_has_not():
    rs = good(); rs[14]["sound"] = "kettle_song_9"; got = _one(rs, clock(), "no recording"); assert "row 14 at " in got[0]

def test_the_second_is_the_rows_start():
    rs = good(); rs[13]["who"][0]["at"] = [-0.1, 0.9]; c = clock()
    t = c["words"][c["lines"][13]["first"] + 13 % 3]["t0"]
    assert faults(rs, c)[0].startswith(f"row 13 at {t:.2f} s: ")
