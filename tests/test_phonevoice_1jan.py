"""Job 103 (1 Jan 2027): the great blow is heard on a phone speaker, a deep voice is lifted where a phone hears, and the narrator is the same man in every film. Made sounds only (WI_FAKE)."""
import os
import numpy as np
import pytest
import soundfile as sf

from whatifs import phonesound as PH

SR = 48000


def _noise(n, seed=1): return np.random.default_rng(seed).standard_normal(n)


def _thump(n, at, sr=SR, hz=60.0, amp=0.8):
    """A blow that lives under 350 Hz: on a phone it is silence."""
    t = np.arange(n) / sr - at; return np.where(t >= 0, amp * np.sin(2 * np.pi * hz * t) * np.exp(-np.clip(t, 0, None) / 0.15), 0.0)


def _full(n, at, sr=SR, amp=0.6):
    """A blow of every pitch: a phone plays it."""
    t = np.arange(n) / sr - at; return np.where(t >= 0, amp * _noise(n) * np.exp(-np.clip(t, 0, None) / 0.12), 0.0)


def _write(path, y, sr=SR): sf.write(path, np.stack([y, y], 1).astype(np.float32), sr); return path


def _bytes(p): return open(p, "rb").read()


def test_a_60_hz_thump_loses_its_blow_on_a_phone_and_gets_a_body(tmp_path, setting):
    setting("PHONE_BLOW_DB", "10")
    p = _write(str(tmp_path / "mix.wav"), 0.01 * _noise(4 * SR) + _thump(4 * SR, 2.0))
    rows = PH.blows(p, [{"t": 2.0, "name": "thud"}], [])
    r = rows[0]
    assert r["loss_db"] > 10 and r["body"] is True and r["after_loss_db"] < r["loss_db"] - 10, r
    assert r["after_loss_db"] <= 10, r                      # now a phone plays it
    w, _h, after = PH.phone_loss(sf.read(p)[0].mean(1), SR, 2.0); assert after == r["after_loss_db"]


def test_a_full_hit_is_left_alone(tmp_path, setting):
    setting("PHONE_BLOW_DB", "10")
    p = _write(str(tmp_path / "mix.wav"), 0.01 * _noise(4 * SR, 3) + _full(4 * SR, 2.0)); before = _bytes(p)
    r = PH.blows(p, [{"t": 2.0, "name": "thud"}], [])[0]
    assert r["loss_db"] < 10 and r["body"] is False and _bytes(p) == before, r


def test_a_word_under_the_hit_stops_the_body(tmp_path, setting):
    setting("PHONE_BLOW_DB", "10")
    p = _write(str(tmp_path / "mix.wav"), 0.01 * _noise(4 * SR) + _thump(4 * SR, 2.0)); before = _bytes(p)
    r = PH.blows(p, [{"t": 2.0, "name": "thud"}], [{"w": "no", "t0": 1.9, "t1": 2.3}])[0]
    assert r["loss_db"] > 10 and r["body"] is False and "word" in r["why"] and _bytes(p) == before, r


def test_the_blow_in_minute_nine_is_treated_like_the_one_in_minute_one(tmp_path, setting):
    setting("PHONE_BLOW_DB", "10"); sr = 8000; n = 570 * sr
    p = _write(str(tmp_path / "mix.wav"), 0.01 * _noise(n) + _thump(n, 60.0, sr) + _thump(n, 540.0, sr), sr)
    a, b = PH.blows(p, [{"t": 540.0, "name": "thud"}, {"t": 60.0, "name": "thud"}], [])
    assert (a["t"], b["t"]) == (60.0, 540.0) and a["body"] and b["body"], (a, b)
    assert abs(a["loss_db"] - b["loss_db"]) < 1.0 and abs(a["after_loss_db"] - b["after_loss_db"]) < 1.0, (a, b)


def _voice(n, units, sr=SR, f0=120.0, gain=0.1, seed=5):
    """A made voice: harmonics of f0 where a unit speaks, nothing between."""
    y = np.zeros(n); t = np.arange(n) / sr
    for u in units:
        i, j = int(u["start"] * sr), int(u["end"] * sr); tt = t[i:j]
        y[i:j] += gain * sum(np.sin(2 * np.pi * f0 * k * tt) / k for k in range(1, 16))
    return y


def _units(words_per_s, lines=3, who=""):
    out, at = [], 0.2
    for k in range(lines):
        ws, w = [], at
        for _ in range(8): ws.append({"w": "word", "s": round(w, 3), "e": round(w + 1.0 / words_per_s, 3)}); w += 1.0 / words_per_s
        out.append({"line": k, "who": who, "start": round(at, 3), "end": round(w, 3), "words": ws}); at = w + 0.6
    return out


def _measure(tmp_path, name, f0, wps):
    us = _units(wps); n = int((us[-1]["end"] + 0.5) * SR); p = _write(str(tmp_path / f"{name}.wav"), _voice(n, us, f0=f0)); return PH.voice_measure(p, us, "")


def test_a_voice_a_third_higher_and_faster_gives_one_card_not_two(tmp_path, monkeypatch):
    from whatifs import notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append((a, k)) or "card")
    first = [_measure(tmp_path, f"f{k}", 120.0 + k, 2.5) for k in range(3)]
    m = _measure(tmp_path, "new", 160.0, 3.5)
    assert abs(m["pitch_st"] - first[0]["pitch_st"]) > 4, (m, first[0])
    got = PH.same_man("C9", "The test film", m, first)
    assert len(got) >= 2 and len(sent) == 1 and "The test film" in sent[0][0][1], (got, sent)
    PH.same_man("C9", "The test film", m, first); assert sent[0][1]["dedupe_key"] == sent[-1][1]["dedupe_key"]      # once for the film
    assert PH.same_man("C8", "Same", _measure(tmp_path, "same", 121.0, 2.5), first) == []


def test_two_films_give_no_card(tmp_path, monkeypatch):
    from whatifs import notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a) or "card")
    first = [_measure(tmp_path, f"f{k}", 120.0, 2.5) for k in range(2)]
    assert PH.same_man("C9", "x", _measure(tmp_path, "new", 160.0, 3.5), first) == [] and sent == []


def _two(tmp_path, under_db):
    """The narrator's line, then a giant's line whose phone part stands under_db under it, his deep part loud."""
    sr = SR; nar = {"line": 0, "who": "", "start": 0.2, "end": 2.2, "words": [{"w": "so", "s": 0.2, "e": 2.2}]}
    gi = {"line": 1, "who": "Giant", "start": 2.6, "end": 4.6, "words": [{"w": "no", "s": 2.6, "e": 4.6}]}
    n = 5 * sr; y = np.zeros(n); i, j = int(2.6 * sr), int(4.6 * sr); a, b = int(0.2 * sr), int(2.2 * sr)
    y[a:b] = 0.1 * PH.band(_noise(b - a, 7), sr, 400, 4000)
    t = np.arange(j - i) / sr; y[i:j] = 0.3 * np.sin(2 * np.pi * 70 * t) + 10 ** (-under_db / 20) * 0.1 * PH.band(_noise(j - i, 8), sr, 400, 4000)
    return _write(str(tmp_path / "voice.wav"), y), [nar, gi]


def test_a_deep_line_11_db_under_the_narrator_is_lifted_and_its_level_kept(tmp_path):
    p, us = _two(tmp_path, 11.0); y0 = sf.read(p)[0].mean(1)
    r = PH.deep_lines(p, us, "")
    assert len(r) == 1 and r[0]["who"] == "Giant" and r[0]["gap_db"] > 10 and 0 < r[0]["lift_db"] <= 5 and r[0]["after_gap_db"] < r[0]["gap_db"], r
    y1 = sf.read(p)[0].mean(1); i, j = int(2.6 * SR), int(4.6 * SR)
    assert abs(PH._db(y1[i:j]) - PH._db(y0[i:j])) <= 1.0                     # the whole-speaker level within 1 dB
    assert np.allclose(y1[:i], y0[:i], atol=1e-4)                             # the narrator is never touched


def test_a_deep_line_4_db_under_is_untouched(tmp_path):
    p, us = _two(tmp_path, 4.0); before = _bytes(p)
    r = PH.deep_lines(p, us, "")
    assert r[0]["gap_db"] <= 6 and r[0]["lift_db"] == 0 and _bytes(p) == before, r


def test_the_cells_ship_on_and_the_older_tests_see_them_off():
    from whatifs import core
    assert core.DEFAULTS["PHONE_BLOW_ON"][0] == core.DEFAULTS["DEEP_VOICE_ON"][0] == core.DEFAULTS["VOICE_SAME_ON"][0] == "TRUE"
    assert core.DEFAULTS["PHONE_BLOW_DB"][0] == "10"


def test_with_the_switches_off_the_film_is_made_as_today(tmp_path, monkeypatch, setting):
    """Off: nothing of phonesound runs, the voice is not rewritten, the mix is the mix of today."""
    import subprocess
    from whatifs import comicfilm as CF, stagesound as SO
    for c in ("PHONE_BLOW_ON", "DEEP_VOICE_ON", "VOICE_SAME_ON"): setting(c, "FALSE")
    def boom(*a, **k): raise AssertionError("phonesound ran with its switch off")
    for f in ("blows", "deep_lines", "voice_measure", "same_man"): monkeypatch.setattr(PH, f, boom)
    wd = str(tmp_path); units = [{"line": 0, "who": "", "start": 0.2, "end": 1.8, "text": "hello", "words": [{"w": "hello", "s": 0.2, "e": 1.8}]}]
    _write(os.path.join(wd, "voice.wav"), _voice(2 * SR, units)); before = _bytes(os.path.join(wd, "voice.wav"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x36:r=30", "-t", "2", "-c:v", "libx264", "-preset", "ultrafast", os.path.join(wd, "silent.mp4")], check=True)
    def bed(script, clock, total, fid, path, rate):
        SO.LAST["blows"] = [{"t": 1.0, "name": "thud", "deep": True, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False}]; sf.write(path, _thump(int(total * rate), 1.0, rate).astype(np.float32), rate); return [[1.0, "thud"]]
    monkeypatch.setattr(CF, "bed", bed)
    p = {"id": "OFF1"}
    CF.sound(p, {"rows": [], "plan": {"palette": "warm"}, "painted": {}}, {"seconds": 2.0, "clock": CF.clock_of(units), "units": units}, wd, reader=lambda _p: None)
    assert _bytes(os.path.join(wd, "voice.wav")) == before and not {"phone_blows", "deep_lines", "voice_measure"} & set(p)


def test_switched_on_a_painted_film_gets_the_body_and_its_numbers_on_the_paper(tmp_path, monkeypatch, setting):
    import subprocess
    from whatifs import comicfilm as CF, stagesound as SO
    for c in ("PHONE_BLOW_ON", "DEEP_VOICE_ON", "VOICE_SAME_ON"): setting(c, "TRUE")
    setting("PHONE_BLOW_DB", "10"); monkeypatch.setattr(CF, "papers", lambda: [])
    wd = str(tmp_path); units = [{"line": 0, "who": "", "start": 0.2, "end": 1.2, "text": "hello", "words": [{"w": "hello", "s": 0.2, "e": 1.2}]}]
    _write(os.path.join(wd, "voice.wav"), _voice(3 * SR, units))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x36:r=30", "-t", "3", "-c:v", "libx264", "-preset", "ultrafast", os.path.join(wd, "silent.mp4")], check=True)
    def bed(script, clock, total, fid, path, rate):
        SO.LAST["blows"] = [{"t": 2.0, "name": "thud", "deep": True, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False}]; sf.write(path, (0.01 * _noise(int(total * rate)) + _thump(int(total * rate), 2.0, rate)).astype(np.float32), rate); return [[2.0, "thud"]]
    monkeypatch.setattr(CF, "bed", bed)
    p = {"id": "ON1"}
    CF.sound(p, {"rows": [], "plan": {"palette": "warm"}, "painted": {}}, {"seconds": 3.0, "clock": CF.clock_of(units), "units": units}, wd, reader=lambda _p: None)
    assert p["phone_blows"] and p["phone_blows"][0]["t"] == 2.0, p.get("phone_blows")
    assert "voice_measure" in p and p.get("deep_lines") == []
