"""JOB 93 (31 Dec 2026): the great moment of a painted film is heard coming - it grows, narrows, stops dead, then the silence and the blow. Offline, made-up stories only."""
import numpy as np
import pytest
import soundfile as sf
from whatifs import comicfilm as CF, score as SC, stagesound as SO, storysound as SS
from tests.test_k19_voice_sound import _painted      # 20 lines of 7 s, the strike on line 15 (its hit at 106 s), 140 s

RATE = 8000


def _bed(tmp_path, monkeypatch, setting, script, clock, total, on, name):
    setting("SCORE_ON", "TRUE"); setting("BUILDUP_ON", "TRUE" if on else "FALSE")
    monkeypatch.setattr(SC, "wave", lambda s, c, t, fid, blow=None: (np.zeros(int(t * SS._SR)), []))      # the music held still, so only what this job adds differs
    path = str(tmp_path / f"{name}.wav"); laid = CF.bed(script, clock, total, "SCJ93", path, RATE)
    y, r = sf.read(path, dtype="float64"); return y, laid, [dict(b) for b in SO.LAST["blows"]], list(SO.LAST["plan"])


def _rms(x, a, b): i, j = int(a * RATE), int(b * RATE); return float(np.sqrt(np.mean(x[i:j] ** 2))) if j > i else 0.0


def test_the_sound_grows_before_the_silence_stops_dead_and_the_blow_still_lands(tmp_path, monkeypatch, setting):
    script, clock, total = _painted()
    off, laid0, blows0, _p = _bed(tmp_path, monkeypatch, setting, script, clock, total, False, "off")
    on, laid1, blows1, plan1 = _bed(tmp_path, monkeypatch, setting, script, clock, total, True, "on")
    d = on - off; g = [e for e in plan1 if e["whence"] == "build"]
    assert len(g) == 1 and [b for b in blows1 if b["deep"]] == [b for b in blows0 if b["deep"]] and [b["t"] for b in blows1 if b["deep"]] == [106.0]      # the blow as today
    h, m = SO.grows(dict(script, moments=[SO.told_moment(script, clock, [{"t": 106.0, "name": "thud"}])]), clock, total, "SCJ93")[0]
    start, silence = g[0]["t"], h + m["build"][0]["to"]; assert h == 106.0 and silence == pytest.approx(SO.hush_window(h, m, True)[0]) and start == pytest.approx(h + m["build"][0]["from"])
    assert 3.0 - 1e-6 <= silence - start <= 6.0 + 1e-6
    words = [(w["t0"], w["t1"]) for w in clock["words"]]
    free = [t for t in np.arange(start + 0.25, silence - 0.25, 0.25) if not any(a - 0.2 < t + 0.25 and t - 0.2 < b for a, b in words)]
    levels = [_rms(d, t, t + 0.2) for t in free]
    assert len(levels) >= 6 and all(b > a for a, b in zip(levels, levels[1:])) and levels[-1] > 1.8 * levels[0]      # it grows steadily where nobody speaks (+5 dB and more in the heard part alone; the music rose 2.5 dB)
    assert _rms(d, silence + 0.01, 106.0) < 1e-4 and _rms(d, 106.0, total) < 1e-4 and _rms(d, 0.0, start - 0.01) < 1e-4      # it stops dead: the silence and the blow are today's
    assert [round(t, 2) for t, n in laid1 if n == SO.RISER] == [round(start, 2)]


def test_a_build_never_covers_a_word_so_the_voice_is_as_clear_as_today(tmp_path, monkeypatch, setting):
    script, clock, total = _painted()
    off = _bed(tmp_path, monkeypatch, setting, script, clock, total, False, "off")[0]; on = _bed(tmp_path, monkeypatch, setting, script, clock, total, True, "on")[0]
    for w in clock["words"]:
        i, j = int(w["t0"] * RATE), int(w["t1"] * RATE); assert np.max(np.abs(on[i:j] - off[i:j]), initial=0.0) < 1e-4, w      # the bed under every word is today's, sample for sample


def test_at_most_three_builds_a_film_and_the_last_is_the_largest():
    script, clock, total = _painted()
    script["paper"]["moments"] = [{"line": k, "word": "", "at": 0, "out_from": -1.2, "out_to": 0, "hit_sound": "thud"} for k in (3, 6, 9, 12, 15)]
    got = SO.grows(script, clock, total, "SCJ93")
    assert [m["line"] for _h, m in got] == [9, 12, 15] and len(got) <= SO.GROWS_MOST
    gains = [m["build"][0]["gain"] for _h, m in got]; lengths = [m["build"][0]["to"] - m["build"][0]["from"] for _h, m in got]
    assert gains == sorted(gains) and gains[-1] == 1.0 and lengths[-1] == max(lengths) and all(SO.GROW_S[0] - 1e-6 <= x <= SO.GROW_S[1] + 1e-6 for x in lengths)
    assert all(m["build"][0]["sound"] == SO.RISER and m["build"][0]["cut"] for _h, m in got)      # our own sound, cut dead


def test_a_film_without_a_great_moment_is_unchanged_byte_for_byte(tmp_path, monkeypatch, setting):
    script, clock, total = _painted(); script["lines"][15].pop("strike")
    _bed(tmp_path, monkeypatch, setting, script, clock, total, False, "off"); p0 = list(SO.LAST["plan"]); a = open(tmp_path / "off.wav", "rb").read()
    _bed(tmp_path, monkeypatch, setting, script, clock, total, True, "on"); p1 = list(SO.LAST["plan"]); b = open(tmp_path / "on.wav", "rb").read()
    assert a == b and p0 == p1 and SO.grows(script, clock, total) == []


def test_nothing_is_bought_for_a_build(tmp_path, monkeypatch, setting):
    import whatifs.models as M, whatifs.media as MD
    paid = []
    for mod, name in ((M, "ask"), (MD, "still"), (MD, "animate")): monkeypatch.setattr(mod, name, lambda *a, _n=name, **k: paid.append(_n))
    script, clock, total = _painted(); _bed(tmp_path, monkeypatch, setting, script, clock, total, True, "on")
    assert paid == [] and len(SO.riser(800, RATE, "x")) == 800 and float(np.max(np.abs(SO.riser(800, RATE, "x")))) == pytest.approx(1.0)
