"""The accent of a scene change that falls in the pause before a line stays at its level (28 Dec 2026): the ramp down to the line must not eat it."""
import numpy as np

from whatifs import voiceheard as VH

SR = 16000


def test_the_ramp_to_the_next_line_leaves_a_scene_changes_accent_alone_and_never_opens_on_a_word():
    t = np.arange(SR * 3) / SR
    voice = np.where((t >= 1.0) & (t < 2.0), 0.02 * np.sin(2 * np.pi * 700 * t), 0.0)
    other = 0.2 * np.sin(2 * np.pi * 900 * t)
    cut = 0.86
    plain, _ = VH.gain_for(voice, other, SR, [(1.0, 2.0)])
    kept, _ = VH.gain_for(voice, other, SR, [(1.0, 2.0)], keep=[cut])
    i, j = int((cut - 0.02) * SR), int((cut + 0.11) * SR)
    assert plain[i:j].min() < 0.9 and kept[i:j].min() > 0.999, (plain[i:j].min(), kept[i:j].min())
    a, b = int(1.0 * SR), int(2.0 * SR)
    assert np.allclose(plain[a:b], kept[a:b])
    inside, _ = VH.gain_for(voice, other, SR, [(1.0, 2.0)], keep=[1.5])
    assert np.allclose(inside[a:b], plain[a:b]), "a scene change during a line is ducked as before"
