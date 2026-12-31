"""1 Jan 2027: voices equally loud, and a deep one heard on a phone (job 103 C, order 8.5). Offline, made sounds."""
import numpy as np, pytest
from whatifs import breath as BR, storyvoice as SV

R = 48000


def _voice(secs, f=140.0, a=.1, dull=0.0):
    """A made voice: harmonics of f; dull = dB an octave lost above 200 Hz."""
    t = np.arange(int(secs * R)) / R; y = sum(np.sin(2 * np.pi * f * k * t) / k * 10 ** (-dull * max(0.0, np.log2(f * k / 200)) / 20) for k in range(1, int(6000 / f))); return y * a / np.sqrt(np.mean(y ** 2))


def _film(parts):
    """parts = [(who, tone, sound)]: (wave, units, lines)."""
    x, units, lines, t = [np.zeros(R // 10)], [], [], .1
    for i, (who, tone, y) in enumerate(parts):
        d = len(y) / R; k = R // 100; y = y.copy(); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); units.append({"line": i, "who": who, "start": t, "end": t + d, "words": [{"w": "so." if tone != "shout" else "so!", "s": t, "e": t + d}], "take": f"{i}.0"}); lines.append({"say": "so", "who": who, "tone": tone}); x += [y, np.zeros(R // 4)]; t += d + .25
    return np.concatenate(x), units, lines


def _of(x, u): return x[int((u["start"] + .03) * R):int((u["end"] - .03) * R)]
_all = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)))


def test_a_giants_line_is_no_longer_lost_on_a_phone_and_keeps_its_size():
    x, u, L = _film([("NARRATOR", "", _voice(2)), ("GIANT", "", _voice(2, f=70, dull=5.0)), ("NARRATOR", "", _voice(2)), ("GIRL", "", _voice(2, f=230))]); y = BR.other_voices(x, u, L, R)
    gap = lambda z: BR._over_350(_of(z, u[0]), R) - BR._over_350(_of(z, u[1]), R); assert gap(x) > 9 and gap(y) <= 6.3 and _all(_of(y, u[1])) - _all(_of(x, u[1])) < 7.1
    assert np.array_equal(_of(x, u[0]), _of(y, u[0])) and len(y) == len(x)      # the narrator is not touched


def test_a_lift_is_five_db_at_most_and_a_clear_voice_is_left_alone():
    x, u, L = _film([("NARRATOR", "", _voice(2)), ("OLD", "", _voice(2, f=150, a=.098)), ("NARRATOR", "", _voice(2))]); assert np.allclose(_of(BR.other_voices(x, u, L, R), u[1]), _of(x, u[1]), atol=1e-6)
    x, u, L = _film([("NARRATOR", "", _voice(2)), ("DEEP", "", _voice(2, f=60, dull=9.0, a=.012))]); y = BR.other_voices(x, u, L, R); mid = lambda z: (lambda p, f: 10 * np.log10(p[(f > 1200) & (f < 2800)].sum() / p[(f > 100) & (f < 400)].sum()))(np.abs(np.fft.rfft(_of(z, u[1]))) ** 2, np.fft.rfftfreq(len(_of(z, u[1])), 1 / R)); assert 2.5 < mid(y) - mid(x) < 5.3


def test_two_calm_speakers_one_deep_come_out_within_two_db():
    x, u, L = _film([("NARRATOR", "", _voice(2)), ("GOD", "", _voice(2, f=75, dull=1.5, a=.1)), ("NARRATOR", "", _voice(2)), ("GOD", "shout", _voice(2, f=75, dull=1.5, a=.2))]); y = BR.other_voices(x, u, L, R); d = [SV._speaking_db(_of(y, q)) for q in u]
    assert abs(d[1] - d[0]) <= 2.0 and d[3] - d[1] > 5      # his shout stays a shout


def test_a_level_is_measured_where_a_phone_hears_it():
    rumble = np.sin(2 * np.pi * 60 * np.arange(2 * R) / R) * .3; assert SV._speaking_db(_voice(2) + rumble) == pytest.approx(SV._speaking_db(_voice(2)), abs=.4)
    g = SV.speaker_gains([_voice(2), _voice(2, f=70, dull=4.0), _voice(2)], ["ANN"] * 3); d = [SV._speaking_db(p) + q for p, q in zip([_voice(2), _voice(2, f=70, dull=4.0), _voice(2)], g)]; assert max(d) - min(d) <= 2.0


def test_a_film_of_one_voice_is_untouched():
    x, u, L = _film([("NARRATOR", "", _voice(1)), ("", "", _voice(1))]); assert BR.other_voices(x, u, L, R) is x
