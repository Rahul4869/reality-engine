"""BUILD LIST row 18 (24 Dec 2026): his screen calls no Short under YouTube's first test (900 views: lifetime.STEP_TESTED) good or bad: 40 views beside three films of 20 were "Strong"."""
from whatifs import dash as DS

def test_a_short_under_the_first_test_is_not_tested_yet_whatever_its_peers():
    assert [DS._verdict(x, [20, 25, 30], "short") for x in (0, 40, 899)] == ["Not tested yet"] * 3 and DS._verdict(None, [20, 25, 30], "short") == "Waiting"

def test_a_tested_short_is_held_only_against_tested_ones():
    assert DS._verdict(1000, [20, 25, 30, 1000], "short") == "" and DS._verdict(3000, [20, 1000, 2000, 1500], "short") == "Strong" and DS._verdict(900, [1000, 2000, 1500], "short") == "Below"

def test_a_long_video_is_judged_as_before():      # K19 (try/last86-29dec, the second base): a long film too is judged only once YouTube has tested it
    assert DS._verdict(40, [20, 25, 30], "long") == "Not tested yet" and DS._verdict(4000, [1000, 2000, 2500], "long") == "Strong" and DS._verdict(40, [20, 25, 30]) == "Strong"
