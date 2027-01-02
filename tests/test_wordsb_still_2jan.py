"""The quiet round the greatest line, measured on the finished sound with the cells as shipped (2 Jan 2027). A tone for the voice, another for the music: no network, no key."""
import numpy as np, soundfile as sf

from whatifs import breath as BR, comicfilm as CF, core, eyemend as EYE, musicmade as MM, paintfilm as PF, stagesound as SO, storysound as SS, voiceheard as VH

R = 48000


def _film():
    """Four lines of one second, a quarter of a second between them; the second is the greatest line, the greatest strike lands on the last word of the fourth."""
    wave = np.zeros(int(5.5 * R), np.float32); units = []
    for i in range(4):
        a = .25 + 1.25 * i; t = np.arange(R) / R; wave[int(a * R):int(a * R) + R] = .2 * np.sin(2 * np.pi * 200 * t)
        units.append({"line": i, "who": "", "start": a, "end": a + 1.0, "words": [{"w": "it", "s": a, "e": a + .5}, {"w": "down.", "s": a + .5, "e": a + 1.0}]})
    return wave, units, [{}, {"climax": True}, {}, {}]


def _finished(d, monkeypatch, wave, units, still):
    d.mkdir(); sf.write(str(d / "voice.wav"), wave, R); clock = CF.clock_of(units); none = lambda *a, **k: None
    if still: clock["still"] = still
    for m, n in ((MM, "ready"), (VH, "check_file")): monkeypatch.setattr(m, n, none)
    monkeypatch.setattr(EYE, "ducks", lambda s, v: {}); monkeypatch.setattr(PF, "is_painted", lambda s: True); monkeypatch.setattr(CF, "missed", lambda *a: [])
    monkeypatch.setattr(CF, "music", lambda mood, n, fid: .05 * np.sin(2 * np.pi * 3000 * np.arange(n) / SS._SR)); real = CF.subprocess.run
    monkeypatch.setattr(CF.subprocess, "run", lambda cmd, **k: open(cmd[-1], "w").close() if str(cmd[-1]).endswith(".mp4") else real(cmd, **k))
    CF.sound({"id": "CFx"}, {"lines": [], "moments": [{"line": 3, "word": "down.", "hit_sound": "thud"}]}, {"clock": clock, "seconds": len(wave) / R, "units": units}, str(d))
    y = sf.read(str(d / "mix.wav"))[0]; return y.mean(1) if y.ndim > 1 else y


def _music(y, a, b):
    x = y[int(a * R):int(b * R)]; return 20 * np.log10(2 * abs(np.dot(x, np.exp(-2j * np.pi * 3000 * np.arange(len(x)) / R))) / len(x) + 1e-9)


def test_the_greatest_line_and_the_greatest_strike_are_quiet_with_the_cells_as_shipped(tmp_path, monkeypatch, setting):
    for c in ("SOUND_NEW_ON", "VOICE_BREATH_ON", "LAST_MENDS_ON", "SCORE_ON"): setting(c, core.DEFAULTS[c][0])
    assert core.DEFAULTS["SOUND_NEW_ON"][0] == "FALSE" and not BR.new_sound()
    wave, units, lines = _film(); y, moved, _alone, still = BR.greatest_quiet(wave, units, lines, R)
    assert len(still) == 2 and all(b - a >= .49 for a, b in still) and len(y) > len(wave)
    got = _finished(tmp_path / "a", monkeypatch, y, moved, still); without = _finished(tmp_path / "b", monkeypatch, y, moved, None)
    for a, b in still: assert _music(got, a + .08, b - .05) < _music(without, a + .08, b - .05) - 20
    t = moved[3]["words"][1]["s"]; assert _music(got, t - .45, t - .02) < _music(got, .02, .2) - 20      # out before the strike, against the film's open start
    assert abs(_music(got, .02, .2) - _music(without, .02, .2)) < 1      # elsewhere as it was
    plain = BR.greatest_quiet(wave, units, [{}, {}, {}, {}], R); assert plain[0] is wave and plain[3] == []
