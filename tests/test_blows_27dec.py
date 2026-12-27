"""27 Dec 2026: the ending of our first long film, mixed: its greatest slap peaked 15 dB UNDER a speaking voice, because every sound lies in the bed and the bed is set under the voice; and the slap that stops the world was not laid at all, being the fourth slap in two minutes. A blow is laid over the finished mix against the voice, and is never left out."""
import numpy as np
import soundfile as sf

from tests.test_stillsound_27dec import SR, _moment, _row, _run
from whatifs import comicfilm as CF, shortab as AB, stagesound as SG, storysound as SS

P = lambda x, a, b: 20 * np.log10(np.max(np.abs(x[int(a * SR):int(b * SR)])) + 1e-9)


def _mixed(tmp_path, monkeypatch, moments, rows, times, total=30.0):
    laid, bed, _p = _run(tmp_path, monkeypatch, rows, times, moments, total=total, music="const"); b, v, m = (str(tmp_path / f) for f in ("bed.wav", "voice.wav", "mix.wav"))
    t = np.arange(int(total * SR)) / SR; voice = 0.5 * np.sin(2 * np.pi * 180 * t) * np.sin(2 * np.pi * 2 * t) ** 24 * ((t > 1) & (t < 9)); sf.write(b, bed, SR); sf.write(v, voice, SR); AB.mix(b, v, m, under_db=17.0)
    was = sf.read(m)[0][:, 0]; SG.lift(m); return laid, was, sf.read(m)[0][:, 0]


def test_the_greatest_blow_is_as_loud_as_a_voice_and_the_others_a_little_less(tmp_path, monkeypatch):
    rows = [_row(0), _row(1), _row(2), _row(3)]; _l, was, x = _mixed(tmp_path, monkeypatch, [_moment(1, "slap"), _moment(2, "slap")], rows, [1.0, 14.0, 24.0, 28.0])
    voice = P(x, 2, 8); assert P(was, 24, 24.4) < voice - 5, "the fault: a blow in the bed"
    assert abs(P(x, 24, 24.4) - voice) < 2 and -6.5 < P(x, 14, 14.4) - voice < -2, (voice, P(x, 14, 14.4), P(x, 24, 24.4))
    assert abs(P(x, 18, 20) - P(was, 18, 20)) < 1.5, "what is no blow stays where it was"


def test_a_blow_on_a_spoken_word_leaves_the_word_to_be_heard(tmp_path, monkeypatch):
    rows = [_row(0), _row(1), _row(2)]; _l, was, x = _mixed(tmp_path, monkeypatch, [_moment(1, "slap"), _moment(2, "slap")], rows, [1.0, 5.0, 24.0])
    assert P(x, 5, 5.3) < P(x, 24, 24.4) + 4


def test_the_greatest_blow_does_not_push_everything_else_down(tmp_path, monkeypatch):
    rows = [_row(0), _row(1), _row(2), _row(3)]; go = lambda ms: _run(tmp_path, monkeypatch, rows, [1.0, 6.0, 14.0, 24.0], ms, total=30.0, music=lambda n: 0.3 * np.sin(np.arange(n) / 20))[1]
    assert abs(P(go([]), 8, 12) - P(go([_moment(2, "slap")]), 8, 12)) < 0.2


def test_a_moments_blow_is_never_left_out_and_every_sound_left_out_is_named(tmp_path, monkeypatch):
    times = [0.5] + [4.0 + 9 * i for i in range(7)]; rows = [_row(0)] + [_row(i, "slap" if i < 5 else "") for i in range(1, 8)]
    laid, _x, _p = _run(tmp_path, monkeypatch, rows, times, [_moment(6, "slap"), _moment(7, "slap")], total=70.0)
    assert [t for t, n in laid if n == "slap"] == times[1:5] + times[6:8], laid      # a blow that is seen is heard, varied from the third time on
    laid, _x, _p = _run(tmp_path, monkeypatch, [_row(0)] + [_row(i, "paper") for i in range(1, 8)], times, total=70.0)
    assert sum("same sound: paper" in n for n in SG.LAST["notes"]) == 7 - sum(n == "paper" for _t, n in laid) > 1


def test_the_film_lifts_its_blows_before_it_is_made_as_loud_as_every_film():
    import inspect; s = inspect.getsource(CF.sound); assert s.index("AB.mix(") < s.index("SO.lift(") < s.index("SS.loud(")


def test_the_world_that_comes_back_and_what_he_does_while_it_stands_are_heard(tmp_path, monkeypatch):
    rows = [_row(0), _row(1, "steps_wood", still=True), _row(2, "truck_by"), _row(3, "car_brake"), _row(4, "car_brake")]
    _l, was, x = _mixed(tmp_path, monkeypatch, [_moment(2, "slap")], rows, [1.0, 12.0, 18.0, 20.0, 26.0]); voice = P(x, 2, 8)
    assert -9 < P(x, 18.4, 19.9) - voice < -3 and -9 < P(x, 20, 21.9) - voice < -3, "the world is back"
    assert P(x, 12, 14) > P(was, 12, 14) + 0.2 and -13.5 < P(x, 12, 14) - voice < -10.5, "his steps are heard, under a voice"
    assert abs(P(x, 26, 29) - P(was, 26, 29)) < 0.5, "four seconds after the blow all is as in every scene"


def test_the_hush_before_a_blow_stays_empty_and_what_grows_before_the_greatest_is_heard(tmp_path, monkeypatch):
    m = dict(_moment(3, "slap", out_from=-1.0), build=[{"from": -4.0, "to": -1.0, "sound": "heart_race", "cut": True}])
    rows = [_row(0), _row(1, still=True), _row(2, "paper", still=True), _row(3)]; _l, was, x = _mixed(tmp_path, monkeypatch, [m], rows, [1.0, 12.0, 19.5, 20.0]); voice = P(x, 2, 8)
    assert abs(P(x, 19.4, 19.95) - P(was, 19.4, 19.95)) < 0.5, "nothing is lifted into the hush"
    assert -9.5 < P(x, 16.5, 18.9) - voice < -6, "the heart is heard"
