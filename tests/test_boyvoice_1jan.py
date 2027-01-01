"""A boy speaks as a child too (1 Jan 2027): a girl under 13 has a real child's voice, a boy a grown one made younger by the cells VOICE_CHILD_THROAT and VOICE_CHILD_PITCH."""
import numpy as np
from whatifs import storyvoice as SV


def _heard(setting, **cells):
    for k, v in cells.items(): setting(k, v)
    sr = 24000; t = np.arange(4 * sr) / sr; raw = (0.2 * sum(np.sin(2 * np.pi * 130 * k * t) / k for k in range(1, 9))).astype(np.float32)
    return SV.lifts_of(raw, sr, [{"speaker": "TOM", "start": 0.0, "end": 4.0}], {"Tom": 9}, sold={"TOM": "Sawyer"})["Tom"]


def test_a_boy_of_nine_is_made_younger_and_by_the_cells(setting):
    throat, pitch = _heard(setting); assert throat > 1.05 and 240 <= 130 * pitch <= 310 or pitch == SV.CHILD_PITCH_MOST and throat > 1.05
    assert _heard(setting, VOICE_CHILD_THROAT="1.3")[0] == 1.3 > throat
