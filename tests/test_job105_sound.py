"""Job 105 items 11 and 12 (1 Jan 2027): the narrator written as "NARRATOR" is the narrator; the build to the great moment is never dropped for a small one. Made sounds only (WI_FAKE)."""
import numpy as np
import soundfile as sf

from whatifs import phonesound as PH, stagesound as SO
from tests.test_phonevoice_1jan import SR, _noise, _write, _voice, _units
from tests.test_k19_voice_sound import _painted


def _nar_and_giant(tmp_path, nar_who):
    """The narrator's line (written as nar_who), then a giant's line far under him on a phone, his deep part loud."""
    nar = {"line": 0, "who": nar_who, "start": 0.2, "end": 2.2, "words": [{"w": "so", "s": 0.2, "e": 2.2}]}
    gi = {"line": 1, "who": "Giant", "start": 2.6, "end": 4.6, "words": [{"w": "no", "s": 2.6, "e": 4.6}]}
    n = 5 * SR; y = np.zeros(n); i, j = int(2.6 * SR), int(4.6 * SR); a, b = int(0.2 * SR), int(2.2 * SR)
    y[a:b] = 0.1 * PH.band(_noise(b - a, 7), SR, 400, 4000)
    t = np.arange(j - i) / SR; y[i:j] = 0.3 * np.sin(2 * np.pi * 70 * t) + 10 ** (-11.0 / 20) * 0.1 * PH.band(_noise(j - i, 8), SR, 400, 4000)
    return _write(str(tmp_path / "voice.wav"), y), [nar, gi]


def test_a_narrator_written_NARRATOR_is_never_lifted_and_still_measures_the_others(tmp_path):
    for k, who in enumerate(("NARRATOR", " narrator ", "Narrator", "  ")):
        d = tmp_path / f"v{k}"; d.mkdir(); p, us = _nar_and_giant(d, who); y0 = sf.read(p)[0].mean(1)
        r = PH.deep_lines(p, us, "")
        assert [x["who"] for x in r] == ["Giant"] and r[0]["lift_db"] > 0, (who, r)      # he is the yardstick, not a character to lift
        y1 = sf.read(p)[0].mean(1); assert np.allclose(y1[:int(2.6 * SR)], y0[:int(2.6 * SR)], atol=1e-4), who      # his own line untouched


def test_a_narrator_written_NARRATOR_is_measured(tmp_path):
    us = _units(2.5, who="NARRATOR"); n = int((us[-1]["end"] + 0.5) * SR); p = _write(str(tmp_path / "n.wav"), _voice(n, us))
    m = PH.voice_measure(p, us, ""); assert m and m["wpm"] > 0, m
    gi = [dict(u, who="Giant") for u in us]; assert PH.voice_measure(p, gi, "") is None      # a character is never taken for him


def test_the_build_to_the_great_moment_stays_when_a_small_moment_lands_just_before_it():
    script, clock, total = _painted()
    script["paper"]["moments"] = [{"line": 9, "word": "", "at": 0, "out_from": -1.2, "out_to": 0, "hit_sound": "thud"},
                                  {"line": 14, "word": "", "at": 3.5, "out_from": -1.2, "out_to": 0, "hit_sound": "thud"},      # lands 104.4 s, just before the silence of the deep one
                                  {"line": 15, "word": 0, "at": 1.0, "out_from": -1.2, "out_to": 0, "hit_sound": "thud"}]       # the deep one, 106 s
    got = SO.grows(script, clock, total, "SCJ105")
    assert got and got[-1][1]["line"] == 15, [(h, m["line"]) for h, m in got]      # the great one keeps its build
    g = got[-1][1]["build"][0]; assert g["gain"] == 1.0 and g["to"] - g["from"] == max(m["build"][0]["to"] - m["build"][0]["from"] for _h, m in got)
    assert SO.GROW_S[0] - 1e-6 <= g["to"] - g["from"] <= SO.GROW_S[1] + 1e-6
    spans = sorted((h + m["build"][0]["from"], h + m["build"][0]["to"], h) for h, m in got)
    assert all(b[0] >= a[2] + 0.5 - 1e-6 for a, b in zip(spans, spans[1:])), spans      # no build starts before the moment ahead of it has landed
    assert len(got) >= 2 and got[0][1]["line"] == 9      # the small one that has room keeps its own
