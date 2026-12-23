"""STAGE 1, row 8 (23 Dec 2026): the places of the first set are heard - brushing, pigeons and their wings, a bus door, drips, a phone, a lift's bell, a park, and rain that carries a moment without music. All made by code."""
import numpy as np, pytest, soundfile as sf
from whatifs import shortab as AB, storyshort as ST, storysound as SS
from tests.test_story_sound import story

NEW = ("brushing", "coo", "wings", "hiss", "drip", "phone", "lift")

def top(x):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))); return float(np.fft.rfftfreq(len(x), 1 / SS._SR)[int(np.argmax(X))])
def share(x, lo, hi):
    X = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SS._SR); return float(X[(f > lo) & (f < hi)].sum() / X.sum())
def bursts(x, least=0.35):
    """How often it swells: the times the 20 ms loudness climbs over `least` of its top."""
    k = SS._SR // 50; e = np.array([np.sqrt(np.mean(x[i:i + k] ** 2)) for i in range(0, len(x) - k, k)]); on = e > least * e.max(); return int(np.sum(on[1:] & ~on[:-1]) + on[0])
def snd(what): return SS.hit(what, SS._rng(what))

def test_each_new_sound_is_found_by_its_name():
    assert set(NEW) <= set(ST.HITS) and all(n in ST.form() for n in NEW)
    for n in NEW: assert len(snd(n)) > 0.4 * SS._SR, n
    xs = {n: snd(n) for n in ST.HITS}; assert len({x.tobytes() for x in xs.values()}) == len(ST.HITS)      # no two names are one sound

def test_brushing_goes_to_and_fro_and_is_all_bristle():
    x = snd("brushing"); assert 5 <= bursts(x) <= 14 and share(x, 1500, 9000) > 0.7 and 1.2 < len(x) / SS._SR < 2.6

def test_pigeons_coo_low_and_round_and_their_wings_beat():
    x = snd("coo"); assert 280 < top(x) < 620 and share(x, 200, 1400) > 0.85 and bursts(x, 0.2) >= 2
    w = snd("wings"); assert bursts(w) >= 5 and share(w, 300, 7000) > 0.7

def test_a_bus_door_breathes_out_drips_fall_and_a_lift_rings_clean():
    h = snd("hiss"); assert share(h, 1500, 12000) > 0.6
    d = snd("drip"); assert bursts(d) >= 3 and share(d, 500, 4000) > 0.7
    b = snd("lift"); assert share(b, top(b) - 25, top(b) + 25) > 0.3 and top(b) < 1000 < top(snd("bell")) and bursts(snd("phone")) >= 4

def test_a_park_is_no_room_with_a_clock():
    assert [SS.room_kind(w) for w in ("the park", "pigeons in a park", "a garden with birds", "night", "rain in the park", "a car park")] == ["park", "park", "park", "air", "rain", "street"]
    x = SS.room("the park", 12 * SS._SR, SS._rng("p")); assert float(np.sqrt(np.mean(x ** 2))) == pytest.approx(AB.BED_RMS, rel=0.01) and share(x, 280, 620) > 0.15

def test_rain_carries_a_moment_without_music_and_lies_low_beside_it(tmp_path):
    level = {}
    for how in ("bed", "out"):
        st = story(room="rain", music=how, silence=0); ck = SS.plain_clock(st); x = sf.read(SS.track(st, ck, ck[-1]["end"], "S", str(tmp_path / f"{how}.wav"), music=lambda m, n: np.zeros(n))["path"])[0][:, 0]; c = [c for c in ck if c["beat"] == 3]; a, e = c[0]["start"] + 0.6, c[-1]["end"] - 0.6
        level[how] = float(np.sqrt(np.mean(x[int(a * SS._SR):int(e * SS._SR)] ** 2)))
    assert level["out"] == pytest.approx(SS.RAIN_ALONE * AB.BED_RMS, rel=0.35) and level["out"] > 2 * level["bed"]
