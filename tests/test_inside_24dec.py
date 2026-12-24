"""Row L5 (24 Dec 2026): the finished film is asked whether its voices and what lies under them are really IN it, at their places: a practice film whose sound was a constant tone passed every check of its separate tracks. Offline."""
import numpy as np, pytest, soundfile as sf
from whatifs import storyrun as STR

R = 44100; SEC = 8.0; LINES = [{"text": "one line", "start": 0.4, "end": 2.6}, {"text": "two", "start": 3.4, "end": 4.6}, {"text": "three", "start": 5.6, "end": 7.4}]

def noise(seed, level, low, high, on=None):
    """Noise of one band that swells and falls as speech or a street does, `on` = only in these stretches."""
    n = int(SEC * R); g = np.random.default_rng(seed); f = np.fft.rfft(g.standard_normal(n)); hz = np.fft.rfftfreq(n, 1 / R); f[(hz < low) | (hz > high)] = 0; x = np.fft.irfft(f, n); x /= np.sqrt(np.mean(x ** 2))
    t = np.arange(n) / R; x *= 0.6 + 0.4 * np.sin(2 * np.pi * (1.3 + seed % 3) * t)
    if on is not None: m = np.zeros(n); [m.__setitem__(slice(int(a * R), int(b * R)), 1.0) for a, b in on]; x *= m
    return level * x

@pytest.fixture
def film(tmp_path):
    """heard(mix) -> (what is broken, what was found) of a film whose sound is mix(voice, bed)."""
    v = noise(1, 0.12, 150, 3500, [(u["start"], u["end"]) for u in LINES]); b = noise(2, 0.02, 60, 6000)
    def heard(mix, name="film"):
        p = {}
        for k, x in (("voice", v), ("bed", b), (name, mix(v, b))): p[k] = str(tmp_path / f"{k}.wav"); sf.write(p[k], np.clip(x, -1, 1).astype(np.float32), R)
        return STR.heard({"path": p[name], "stems": {"voice": p["voice"], "bed": p["bed"]}, "score": {"silences": []}}, LINES)
    return heard

def bent(x): return np.where(np.abs(x) > 0.3, np.sign(x) * (0.3 + 0.2 * np.tanh((np.abs(x) - 0.3) / 0.2)), x)

@pytest.mark.parametrize("mix", [lambda v, b: v + b, lambda v, b: bent(1.9 * (v + b)), lambda v, b: np.roll(v + b, int(0.03 * R))], ids=["as mixed", "made louder and bent", "30 ms late, as a file's coder may"])
def test_a_film_with_its_voices_and_its_bed_in_it_is_whole(film, mix): bad, found = film(mix); assert bad == "" and "in the finished film" in found

@pytest.mark.parametrize("mix, says", [(lambda v, b: 0.1 * np.sin(2 * np.pi * 220 * np.arange(len(v)) / R), "its voices are not in the finished film"), (lambda v, b: 6 * b, "its voices are not in the finished film"),
                                       (lambda v, b: v, "what lies under its voices is not in the finished film"), (lambda v, b: np.roll(v, int(0.7 * R)) + b, "its voices are not in the finished film"),
                                       (lambda v, b: np.where(np.arange(len(v)) > 5 * R, 0, v) + b, "its voices are not in the finished film")],
                         ids=["a constant tone", "the bed alone", "the voices alone", "the voices 0.7 s late", "the last line lost"])
def test_a_film_that_lost_one_of_them_is_held(film, mix, says): bad, _ = film(mix); assert says in bad
