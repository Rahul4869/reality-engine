"""31 Dec 2026, the first real minute: a struck sound on a soft syllable took its whole line's music down with it, and itself out of hearing."""
import numpy as np
from whatifs import voiceheard as VH
SR = 24000


def _line():
    t = np.arange(4 * SR) / SR; tone = np.sin(2 * np.pi * 700 * t); voice = np.where((t >= .5) & (t < 3.5), .2, 0.0)
    voice[(t >= 2.0) & (t < 2.4)] *= .32      # one soft syllable
    music = .2 * 10 ** (-17 / 20) * np.sin(2 * np.pi * 900 * t); hit = np.where((t >= 2.0) & (t < 2.3), .2 * 10 ** (-6 / 20), 0.0) * np.sin(2 * np.pi * 1300 * t)
    return voice * tone, music + hit, t


def test_a_blow_on_a_soft_syllable_does_not_take_the_music_of_its_line_down():
    v, o, t = _line(); g, _ = VH.gain_for(v, o, SR, [(.5, 3.5)], hits=[2.0], local=True); db = 20 * np.log10(g)
    assert db[(t > .7) & (t < 1.6)].min() > -1.0 and db[(t > 2.9) & (t < 3.4)].min() > -1.0      # the line's music stays
    assert db[(t > 2.03) & (t < 2.12)].max() < -3.0      # the blow itself still gives way
    m = VH.measure(v, o * g, SR, [(.5, 3.5)]); assert 14.0 <= m["db"] <= 17.0, m      # and stands under every word as far as the law asks


def test_without_it_every_other_mix_is_as_before():
    v, o, _ = _line(); a, _ = VH.gain_for(v, o, SR, [(.5, 3.5)], hits=[2.0]); assert 20 * np.log10(a.min()) < -10


def test_the_film_asks_for_it():
    import inspect
    from whatifs import comicfilm as CF
    assert "local=True" in inspect.getsource(CF.sound).split("VH.duck_file(")[1].split("\n")[0]
