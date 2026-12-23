"""FELTM (23 Dec 2026): his heart and breath under a felt film - they rise to the worst shot and are back at its end, the hush stays a hush, the held breath leaves the heart alone, a bought breath is
cut into its breaths and used. Measured on the samples; how it sounds is nobody's claim here."""
import numpy as np, pytest, soundfile as sf
from whatifs import bodytrack as B, shortab as AB

SR, T, WORST = B.SR, 30.0, (25.2, 29.0)
def _rms(y, a, b): return float(np.sqrt(np.mean(y[int(a * SR):int(b * SR)] ** 2)) + 1e-12)
def _db(a, b): return 20 * np.log10(a / b)
def _part(y, lo, hi): f = np.fft.rfftfreq(len(y), 1 / SR); return np.fft.irfft(np.fft.rfft(y) * ((f >= lo) & (f < hi)), len(y))
def _take(sr=24000):
    """Four made-up breaths, each louder than the one before, all above 3 kHz, with silence between them."""
    x = np.zeros(6 * sr); r = np.random.default_rng(1)
    for i, g in enumerate((.1, .2, .4, .8)): n = int(.5 * sr); y = r.standard_normal(n); f = np.fft.rfftfreq(n, 1 / sr); y = np.fft.irfft(np.fft.rfft(y) * (f > 3000), n); x[int((.4 + 1.4 * i) * sr):][:n] = g * y * np.hanning(n)
    return x, sr


def test_it_rises_to_the_worst_shot_and_ends_where_it_began():
    real = sf.read(B.BREATH); y = B.track(T, WORST, take=real); assert len(y) == int(T * SR) and np.isfinite(y).all() and (y == B.track(T, WORST, take=real)).all()
    assert _db(_rms(y, 25.5, 28.5), _rms(y, 0, 4)) > 7 and abs(_db(_rms(y, 29.4, 30), _rms(y, 0, 2))) < 6      # the loop joins
    y = B.track(T, WORST); at = []                                                                          # no breath = the heart alone
    e = np.abs(y); w = int(.02 * SR); e = np.convolve(e, np.ones(w) / w, "same")[::w]
    for a, b in ((0, 5), (25.3, 28.8)):
        q = e[int(a / .02):int(b / .02)]; on = q > .3 * q.max(); at.append(int((on[1:] & ~on[:-1]).sum()) / (b - a))
    assert at[1] > 1.5 * at[0] > 0, at                                                                      # the knocks begin more often


def test_the_hush_is_silent_and_the_held_breath_leaves_the_heart():
    y = B.track(T, WORST, hush=[(1.5, 2.0)], held=[(24.3, 25.2)], take=_take()); assert _db(_rms(y, 1.52, 1.98), _rms(y, 2.1, 6)) < -40
    hi, lo = _part(y, 3300, 12000), _part(y, 30, 600); assert _db(_rms(hi, 24.35, 25.15), _rms(hi, 25.3, 28)) < -25 and _rms(lo, 24.35, 25.15) > .3 * _rms(lo, 25.3, 28)


def test_a_bought_breath_is_cut_into_its_breaths_and_the_hardest_one_ends_in_the_worst_shot():
    b = B.breaths(*_take()); assert len(b) == 4 and all(.2 < len(x) / SR < .7 for x in b) and [np.abs(x).max() for x in b] == sorted(np.abs(x).max() for x in b)
    assert B.breaths(np.zeros(SR), SR) == [] and B.breaths(np.ones(8 * SR) * .1, SR) == []                 # silence, or one endless tone: nothing, and the track is made without it
    assert (B.track(T, WORST, take=(np.zeros(SR), SR)) == B.track(T, WORST)).all() and _db(_rms(_part(B.track(T, WORST, take=_take()), 3300, 12000), 0, 30), _rms(_part(B.track(T, WORST), 3300, 12000), 0, 30)) > 6


def test_the_breath_that_ships_is_a_mans_and_free_to_use():
    x, r = sf.read(B.BREATH); assert r == SR and len(B.breaths(x, r)) == 7
    with open(B.BREATH.replace("breath.flac", "README.txt"), encoding="ascii") as f: t = f.read()
    assert t.count("CC0 1.0") >= 1 and all(n in t for n in ("547126", "401333"))      # both recordings named with their licence


def test_it_stands_back_while_a_word_is_said_and_a_phone_plays_it():
    a, b = B.track(T, WORST), B.track(T, WORST, words=[(10, 14)]); assert _db(_rms(b, 10.2, 13.8), _rms(a, 10.2, 13.8)) == pytest.approx(B.UNDER_WORDS_DB, abs=.2) and _db(_rms(b, 16, 20), _rms(a, 16, 20)) == pytest.approx(0, abs=.01)
    h = _part(B._thump(64, 44, .2, 1), 150, 20000); assert _db(np.sqrt(np.mean(h ** 2)), np.sqrt(np.mean(B._thump(64, 44, .2, 1) ** 2))) > -9      # a phone's speaker begins at about 150 to 200 Hz


def test_it_is_laid_into_the_bed_and_keeps_its_length(tmp_path):
    bed, out, take = (str(tmp_path / n) for n in ("bed.wav", "out.wav", "take.wav")); r = 44100; x = np.random.default_rng(3).standard_normal((12 * r, 2)) * .05; sf.write(bed, x, r); sf.write(take, *_take())
    assert B.add(bed, out, (9, 11.5), hush=[(1.5, 2)], take=take) == out; y, q = sf.read(out); assert q == r and y.shape == x.shape and B.BED_RMS == AB.BED_RMS
    assert np.sqrt(np.mean((y - x)[int(1.55 * r):int(1.95 * r)] ** 2)) < 1e-3 < .02 < np.sqrt(np.mean((y - x)[9 * r:11 * r] ** 2)) and B.sample(str(tmp_path / "s.wav"), 6.0)


def test_a_made_plan_says_where_it_goes(tmp_path):
    bed, out = str(tmp_path / "bed.wav"), str(tmp_path / "out.wav"); sf.write(bed, np.zeros((12 * SR, 2)), SR); shots = [{"i": i, "start": 3.0 * i, "end": 3.0 * i + 3} for i in range(4)]
    pl = {"felt": {"worst": 4}, "shots": shots, "sounds": {"hush": [1.5, 2.0, .06], "hits": [{"at": 6.0}], "hole": [8.2, 9.0]}}
    assert B.lay(pl, [{"start": 3.0, "end": 4.0}], bed, out) == out; y = sf.read(out)[0][:, 0]; hi = _part(y, 1500, 9000)
    assert max(_rms(y, 1.55, 1.95), _rms(y, 5.55, 5.95)) < 1e-3 < _rms(y, 8.25, 8.95) and _rms(hi, 8.3, 8.95) < .2 * _rms(hi, 9.0, 11.5)
    assert B.lay(dict(pl, felt={}), [], bed, out) == bed      # another form's plan: the bed as it was
