"""RULES 73: where the picture itself strikes, the sound is as large as what is hit: a ship that stopped in mid-air sounded like a dropped pan."""
import os; os.environ.setdefault("WI_FAKE", "1")
import numpy as np
from whatifs import paintfilm as PF, stagesound as SO, storysound as SS


def _entry(t, name="metal_clang", **kw): return dict({"t": t, "name": name, "deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": 1.0, "x": None, "build": False}, **kw)


def test_the_strikes_of_the_picture_are_read_from_the_shots_views():
    s = {"painted": {"shots": [{"t0": 0.0, "secs": 3.0, "layers": [{"place": "a"}, {"piece": "hit", "at": [.5, .5], "t0": 1.0}]},
                               {"t0": 3.0, "secs": 4.0, "layers": [{"place": "a"}], "cuts": [{"secs": 1.5, "layers": [{"place": "a"}]}, {"secs": 2.5, "layers": [{"place": "b"}, {"piece": "hit", "at": [.5, .5], "t0": .5}, {"piece": "bolts", "t0": .1}]}]}],
                     "plans": [{"secs": 3.0, "layers": []}, {"secs": 4.0, "layers": []}]}, "lines": []}
    assert PF.strikes(s, {"seconds": 7.0}) == [1.0, 5.0] and PF.strikes({}) == []


def test_the_nearest_sound_takes_the_strike_and_great_blows_stay_rare():
    blows = [_entry(1.1), _entry(2.0, "drip"), _entry(3.0, "thud"), _entry(12.3, "table_bang"), _entry(12.0, "panting_man"), _entry(20.0, deep=True, under=0.0)]
    assert SO.great_blows([1.0, 3.0, 12.0, 20.1, 30.0], blows) == [1.1, 12.3, 20.0, 30.0]      # the one two seconds after another is not great
    assert blows[0]["great"] and blows[0]["under"] == SO.GREAT_UNDER_DB and "great" not in blows[2] and blows[5]["great"] and blows[5]["under"] == 0.0      # the greatest blow of a long film stays the greatest, and since order 3 (1 Jan 2027) it has the great body and room too
    assert "great" not in blows[4] and blows[-1]["name"] == "thud" and blows[-1]["great"] and blows[-1]["t"] == 30.0      # a strike nobody gave a sound


def test_a_strike_in_a_silence_goes_before_its_neighbours_and_a_struck_camera_strikes():
    blows = [_entry(10.0), _entry(12.0)]; assert SO.great_blows([10.0, 12.0], blows, [(11.9, 13.0)]) == [12.0] and "great" not in blows[0]
    s = {"painted": {"shots": [{"t0": 0.0, "secs": 3.0, "camera": "punch", "layers": [{"place": "a"}], "hits": [{"t": 1.2, "what": "thud"}, {"t": 2.0, "what": "drip"}]}], "plans": [{"secs": 3.0, "layers": []}]}, "lines": []}
    assert PF.strikes(s, {"seconds": 3.0}) == [1.2]


def test_a_great_blow_is_lower_and_longer_and_the_music_steps_back_before_it():
    r = SS._SR; a, b = np.zeros(4 * r), np.zeros(4 * r); SO.blow(a, 0.0, {"hit_sound": "metal_clang"}); SO.blow(b, 0.0, {"hit_sound": "metal_clang"}, great=True)
    def low(x): f = np.abs(np.fft.rfft(x)) ** 2; k = np.fft.rfftfreq(len(x), 1 / r); return f[(k > 25) & (k < 140)].sum()
    assert a.any() and low(b) > 8 * low(a) and np.abs(b[int(1.2 * r):]).sum() > 1.5 * np.abs(a[int(1.2 * r):]).sum()
    g = SO.before([2.0], 4 * r, r); assert g[r] == 1.0 and g[int(1.9 * r)] < .25 and g[int(2.3 * r)] < .25 and g[int(3.1 * r)] == 1.0


def test_the_blow_lands_in_the_silence_its_line_leaves():
    """RULES 74: the narrator talked over every deed, and under a word no blow is ever large."""
    from whatifs import paintplan as PP
    times = [(0.0, 2.0), (2.7, 4.0), (4.1, 6.0)]
    s = [{"n": 1, "t0": 0.0, "t1": 2.7, "layers": [{"place": "a"}, {"piece": "hit", "at": [.5, .5], "t0": .8, "t1": 1.2}], "hits": [{"t": .8, "what": "thud"}, {"t": 2.4, "what": "drip"}]},
         {"n": 2, "t0": 2.7, "t1": 6.0, "layers": [{"place": "a"}, {"piece": "hit", "at": [.5, .5], "t0": .5}], "hits": [{"t": 3.2, "what": "thud"}]}]
    PP.into_silence(s, times)
    assert s[0]["layers"][1]["t0"] == 2.03 and s[0]["layers"][1]["t1"] == 2.43 and s[0]["hits"] == [{"t": 2.03, "what": "thud"}, {"t": 2.4, "what": "drip"}]
    assert s[1]["layers"][1]["t0"] == .5 and s[1]["hits"][0]["t"] == 3.2      # no silence there: it stays
    s = [{"n": 1, "t0": 0.0, "t1": 2.7, "layers": [{"place": "a"}], "cuts": [{"secs": 1.0, "layers": [{"piece": "hit", "t0": .2}]}, {"secs": 1.7, "layers": [{"piece": "hit", "t0": .1}]}], "hits": [{"t": 1.1, "what": "thud"}]}]
    PP.into_silence(s, times); assert s[0]["cuts"][0]["layers"][0]["t0"] == .2 and s[0]["cuts"][1]["layers"][0]["t0"] == 1.03 and s[0]["hits"][0]["t"] == 2.03


def test_a_huge_thing_creaks_deep_and_groans_after_the_blow():
    """A listener's words (30 Dec 2026): what is huge squeaked like a chair, and stopped without a groan."""
    s = {"painted": {"shots": [{"t0": 0.0, "secs": 2.0, "lines": [1], "layers": [{"place": "deck"}]}, {"t0": 2.0, "secs": 2.0, "lines": [2], "layers": [{"alive": "cook_calm"}]}], "plans": [{"secs": 2.0, "layers": []}, {"secs": 2.0, "layers": []}]},
         "lines": [{"say": "It stops.", "seen": "The giant looks down."}, {"say": "He laughs.", "seen": "A cook laughs."}]}
    spans = PF.huge(s, {"seconds": 4.0}); assert len(spans) == 1 and spans[0][0] == 0.0
    blows = [_entry(.5, "chair_creak"), _entry(.9, "gulp"), _entry(2.5, "chair_creak")]; SO.sized(blows, spans)
    assert [b["pitch"] for b in blows] == [SO.SIZED, 0, 0]
    a, b = np.zeros(4 * 48000), np.zeros(4 * 48000); SO.blow(a, 0.0, {"hit_sound": "metal_clang"}, great=True); SO.blow(b, 0.0, {"hit_sound": "thud"}, great=True)
    late = slice(int(2.2 * 48000), int(3.2 * 48000)); assert np.sqrt(np.mean(a[late] ** 2)) > 1.5 * np.sqrt(np.mean(b[late] ** 2))
