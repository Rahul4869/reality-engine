"""K91: two behaviours built on job 103 and never merged: a deep voice is lifted where a phone hears it, and a great blow a phone would not play gets a body. Made sounds only (WI_FAKE)."""
import os, subprocess

import numpy as np
import pytest
import soundfile as sf

from whatifs import breath as BR, comicfilm as CF, core, stagesound as SO

SR = 48000


@pytest.fixture(autouse=True)
def _on(setting):
    setting("DEEP_VOICE_ON", "TRUE"); setting("PHONE_BLOW_ON", "TRUE"); setting("PHONE_BLOW_DB", "10"); setting("SOUND_NEW_ON", "FALSE")


def _noise(n, seed=1): return np.random.default_rng(seed).standard_normal(n)


def _band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))


def _db(x): return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-12)


def _thump(n, at):
    """A blow that lives under 350 Hz: on a phone it is silence."""
    t = np.arange(n) / SR - at; return np.where(t >= 0, 0.8 * np.sin(2 * np.pi * 60 * t) * np.exp(-np.clip(t, 0, None) / 0.15), 0.0)


def _full(n, at):
    t = np.arange(n) / SR - at; return np.where(t >= 0, 0.6 * _noise(n) * np.exp(-np.clip(t, 0, None) / 0.12), 0.0)


def _two(under_db):
    """The narrator's line, then a giant's whose phone part stands under_db under it, his deep part loud."""
    units = [{"line": 0, "who": "", "start": 0.2, "end": 2.2, "words": [{"w": "so", "s": 0.2, "e": 2.2}]}, {"line": 1, "who": "Giant", "start": 2.6, "end": 4.6, "words": [{"w": "no", "s": 2.6, "e": 4.6}]}]
    y = np.zeros(5 * SR); a, b, i, j = int(.2 * SR), int(2.2 * SR), int(2.6 * SR), int(4.6 * SR); y[a:b] = 0.1 * _band(_noise(b - a, 7), 400, 4000)
    t = np.arange(j - i) / SR; y[i:j] = 0.3 * np.sin(2 * np.pi * 70 * t) + 10 ** (-under_db / 20) * 0.1 * _band(_noise(j - i, 8), 400, 4000)
    return y, units, [{"say": "so", "who": ""}, {"say": "no", "who": "Giant"}], (a, b, i, j)


def test_a_deep_line_is_lifted_where_a_phone_hears_and_nothing_else_is_touched():
    y, units, lines, (a, b, i, j) = _two(11.0); z = BR.deep_voices(y, units, lines, SR)
    gap = lambda w: _db(_band(w[a:b], 350, 24000)) - _db(_band(w[i:j], 350, 24000))
    assert gap(y) > 10 and gap(z) < gap(y) - 3 and abs(_db(z[i:j]) - _db(y[i:j])) <= 1.0
    k = i - int(.03 * SR); assert np.allclose(z[:k], y[:k], atol=1e-6)      # the narrator and the silence before the giant (his line begins 20 ms early)


def test_a_line_a_phone_already_hears_and_the_switch_off_change_nothing(setting):
    y, units, lines, _w = _two(3.0); assert np.array_equal(BR.deep_voices(y, units, lines, SR), y)
    y, units, lines, _w = _two(11.0); setting("DEEP_VOICE_ON", "FALSE"); assert BR.deep_voices(y, units, lines, SR) is y


def test_the_films_real_voice_road_lifts_the_deep_lines(monkeypatch, setting, tmp_path):
    monkeypatch.setenv("FAL_KEY", "dummy-offline")
    for k, v in (("VOICE_BREATH_ON", "TRUE"), ("TTS_CACHE_ON", "FALSE"), ("BUDGET_FLOOR_INR", "20000"), ("BUDGET_CEILING_INR", "20000")): setting(k, v)
    seen = []; real = BR.other_voices
    monkeypatch.setattr(BR, "other_voices", lambda wave, units, lines, sr, **kw: seen.append(kw.get("even", True)) or real(wave, units, lines, sr, **kw))
    lines = [{"who": "", "say": "The king had one night left.", "place": "hall"}, {"who": "Giant", "say": "You will not have it.", "place": "hall"}]
    CF.speak({"id": "SCK91", "title": "t", "plan": {}}, lines, str(tmp_path))
    assert seen == [False]      # the lift alone: no speaker is made louder or softer as a whole


# ------------------------------------------------------------------ the blow
def _mix(tmp_path, blow, seed=1):
    p = str(tmp_path / "mix.wav"); y = 0.01 * _noise(4 * SR, seed) + blow; sf.write(p, np.stack([y, y], 1).astype(np.float32), SR); return p


def test_a_blow_a_phone_would_lose_gets_a_body_and_a_full_one_or_one_under_a_word_does_not(tmp_path):
    from whatifs import phonesound as PHS
    p = _mix(tmp_path, _thump(4 * SR, 2.0)); before = open(p, "rb").read()
    r = PHS.blows(p, [{"t": 2.0, "name": "thud"}], [{"w": "no", "t0": 1.9, "t1": 2.3}])[0]
    assert r["loss_db"] > 10 and not r["body"] and "word" in r["why"] and open(p, "rb").read() == before
    r = PHS.blows(p, [{"t": 2.0, "name": "thud"}], [])[0]
    assert r["body"] and r["after_loss_db"] <= 10, r
    p = _mix(tmp_path, _full(4 * SR, 2.0), 3); before = open(p, "rb").read()
    r = PHS.blows(p, [{"t": 2.0, "name": "thud"}], [])[0]
    assert r["loss_db"] < 10 and not r["body"] and open(p, "rb").read() == before


def _sound(monkeypatch, tmp_path, fid):
    wd = str(tmp_path / fid); os.makedirs(wd)
    units = [{"line": 0, "who": "", "start": 0.2, "end": 1.0, "text": "hello", "words": [{"w": "hello", "s": 0.2, "e": 1.0}]}]
    x = np.zeros(4 * SR); x[int(.2 * SR):SR] = 0.1 * _band(_noise(int(.8 * SR), 5), 300, 3000); sf.write(os.path.join(wd, "voice.wav"), x.astype(np.float32), SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x36:r=30", "-t", "4", "-c:v", "libx264", "-preset", "ultrafast", os.path.join(wd, "silent.mp4")], check=True, timeout=120)

    def bed(script, clock, total, f, path, rate):
        SO.LAST["blows"] = [{"t": 2.4, "name": "thud", "deep": True, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False}]
        sf.write(path, (0.001 * _noise(int(total * rate)) + _thump(int(total * rate), 2.4)).astype(np.float32), rate); return [[2.4, "thud"]]
    monkeypatch.setattr(CF, "bed", bed); monkeypatch.setattr(CF, "papers", lambda: []); monkeypatch.setattr(SO, "lift", lambda path: None)
    p = {"id": fid}; CF.sound(p, {"rows": [], "lines": [], "plan": {"palette": "warm"}, "painted": {}}, {"seconds": 4.0, "clock": CF.clock_of(units), "units": units}, wd, reader=lambda _p: None)
    return p


def test_the_films_real_sound_road_gives_the_great_blow_its_body(monkeypatch, tmp_path, setting):
    p = _sound(monkeypatch, tmp_path, "ON")
    assert p["phone_blows"] and p["phone_blows"][0]["t"] == 2.4 and p["phone_blows"][0]["body"], p.get("phone_blows")
    setting("PHONE_BLOW_ON", "FALSE"); assert "phone_blows" not in _sound(monkeypatch, tmp_path, "OFF")


def test_what_the_two_switches_ship_as_and_their_books_hold_them():
    from whatifs import decided as DEC
    assert core.DEFAULTS["DEEP_VOICE_ON"][0] == "TRUE" and core.DEFAULTS["PHONE_BLOW_ON"][0] == "FALSE"      # heard blind on 1 Jan 2027: the body under a blow sounds false
    assert {"DEEP_VOICE_ON", "PHONE_BLOW_ON"} <= set(DEC.NO_TRACE_NEEDED)
