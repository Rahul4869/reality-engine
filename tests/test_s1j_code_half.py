"""JOB 28 J2: the code half reads numbers from the FILE and holds them to the 5.1 table."""
import copy, pytest
from whatifs import filmjudge as FJ
from tests.s1j_kit import make_film, words, GOOD

def test_m1_the_six_tops_recorded_numbers_pass_every_gate():
    """M1's rule on a fixture of six tops inside the table: 6 of 6 pass. (The real recorded numbers are the desk's: while a top has none, m1 counts it unproven.)"""
    tops = [{"id": f"t{i}", "recorded": copy.deepcopy(GOOD)} for i in range(6)]
    assert FJ.m1(tops)[:2] == (6, 6)
    tops[0]["recorded"] = None; assert FJ.m1(tops)[:2] == (5, 6)
    tops[1]["recorded"]["median_shot_s"] = 2.4; assert FJ.m1(tops)[:2] == (4, 6)

def test_a_film_cut_every_3_4_seconds_fails_pace(tmp_path):
    f = make_film(tmp_path / "slow.mp4", 60, shot=3.4); m = FJ.measures(f, words(174))
    bad = FJ.code_gates(m)
    assert "median_shot_s" in bad and "third_rate_per_10s" in bad, (bad, m)

def test_a_film_cut_every_1_6_seconds_passes_every_gate(tmp_path):
    f = make_film(tmp_path / "fast.mp4", 60, shot=1.6); m = FJ.measures(f, words(174))
    assert FJ.code_gates(m) == [], (FJ.code_gates(m), m)

def test_a_fade_at_the_end_fails(tmp_path):
    f = make_film(tmp_path / "fade.mp4", 60, shot=1.6, fade=True); m = FJ.measures(f, words(174))
    assert m["fade"] is True and "fade" in FJ.code_gates(m)

def test_a_dark_frame_0_fails(tmp_path):
    f = make_film(tmp_path / "dark.mp4", 60, shot=1.6, dark=True); m = FJ.measures(f, words(174))
    assert "frame0_light" in FJ.code_gates(m), m

def test_no_gate_is_wider_than_the_table():
    """The table of 5.1, pinned: a widened gate is red."""
    assert FJ.GATES == {"length_s": (45.0, 75.0), "median_shot_s": (1.3, 1.9), "longest_shot_s": (None, 6.7), "third_rate_per_10s": (3.5, None),
                        "first_change_s": (None, 2.8), "last_shot_s": (None, 4.1), "frame0_light": (75.0, None), "words_per_s": (2.6, 3.2)} and FJ.NO_FADE is True
    for k in GOOD:
        if k == "fade": continue
        v = copy.deepcopy(GOOD); lo, hi = FJ.GATES[k]
        if hi is not None: v[k] = [hi + 0.1] * 3 if k == "third_rate_per_10s" else hi + 0.1; assert k in FJ.code_gates(v), k
        if lo is not None: v[k] = [lo - 0.1] * 3 if k == "third_rate_per_10s" else lo - 0.1; assert k in FJ.code_gates(v), k

def test_a_number_that_is_missing_fails_its_gate():
    v = copy.deepcopy(GOOD); v["words_per_s"] = None; v["fade"] = None
    assert "words_per_s" in FJ.code_gates(v) and "fade" in FJ.code_gates(v)

def test_m1_holds_a_top_only_to_the_gates_it_has_a_value_for():
    """R1: a range-only gate (no value of the top's own) never fails a top in M1; a missing value on one of the four proven gates does; a value that IS
    recorded is always held to its gate. OUR measured film is held as before: a missing number fails its gate."""
    rec = dict({k: None for k in list(FJ.GATES) + ["fade"]}, length_s=60.0, median_shot_s=1.6, longest_shot_s=4.0, first_change_s=1.5)
    tops = [{"id": f"t{i}", "recorded": dict(rec)} for i in range(6)]
    assert FJ.m1(tops)[:2] == (6, 6)
    tops[0]["recorded"]["first_change_s"] = None; assert FJ.m1(tops)[:2] == (5, 6)
    tops[1]["recorded"]["words_per_s"] = 3.5; assert FJ.m1(tops)[:2] == (4, 6)
    tops[2]["recorded"]["fade"] = True; assert FJ.m1(tops)[:2] == (3, 6)
    assert set(FJ.code_gates(rec)) == {"third_rate_per_10s", "last_shot_s", "frame0_light", "words_per_s", "fade"}

def test_a_check_that_could_not_look_never_passes(tmp_path):
    """Finding 12: ffmpeg that could not read the film raises in _cuts (no cut read is never 'one long shot'); a fade test that read fewer than 8 values is
    None (not read), never False (no fade) - so code_gates fails it and M2 never counts it as a measured number."""
    bad = tmp_path / "x.mp4"; bad.write_bytes(b"not a film")
    with pytest.raises(RuntimeError): FJ._cuts(bad)
    assert FJ._ends_in_fade(bad, 10.0) is None
    short = make_film(tmp_path / "short.mp4", 1.5, shot=0.5); m = FJ.measures(short, words(4))
    assert m["fade"] is None and "fade" in FJ.code_gates(m) and "fade" not in FJ.failed_measured(m), m
