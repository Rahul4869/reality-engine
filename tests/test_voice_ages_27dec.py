"""Tests for PART A: EVERY FIGURE SOUNDS ITS AGE (whatifs/storyvoice.py)."""
from __future__ import annotations
import json, math, os, shutil
import numpy as np
import pytest
import soundfile as sf

from whatifs import core as C, storysound as SS, storyvoice as SV, voice as V


SR = 48000


def _sine(freq, sec, amp=0.25, sr=SR):
    t = np.arange(int(round(sec * sr)), dtype=np.float64) / sr
    return (amp * np.sin(2.0 * math.pi * freq * t)).astype(np.float32)


def _peak_hz(x, sr=SR):
    x = np.asarray(x, np.float64)
    if len(x) < 64:
        return 0.0
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    return float(freqs[int(np.argmax(spec))])


def _rms(x):
    x = np.asarray(x, np.float64)
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def _one_line_track(seg, w0=0.05, w1=1.05, speaker="FIG", direction="", text="hello world"):
    rows = [{
        "i": 0, "text": text, "tag": "none", "speaker": speaker, "speed": 1.0,
        "start": 0.0, "end": round(len(seg) / SR, 3),
        "words": [{"w": "hello", "s": w0, "e": (w0 + w1) / 2.0}, {"w": "world", "s": (w0 + w1) / 2.0, "e": w1}],
        "direction": direction,
    }]
    return rows


def test_pitch_ratio_within_2_percent():
    assert SV.AGE_FILTERS["CHILD"] == "rubberband=pitch=1.33484:formant=shifted:pitchq=quality:channels=together"
    assert SV.AGE_FILTERS["MAN"] == "rubberband=pitch=0.89090:formant=shifted:pitchq=quality:channels=together"
    assert SV.AGE_FILTERS["OLDMAN"] == "rubberband=pitch=0.89090:formant=shifted:pitchq=quality:channels=together,vibrato=f=6:d=0.12"
    assert SV.AGE_FILTERS["OLDWOMAN"] == "rubberband=pitch=0.94387:formant=preserved:pitchq=quality:channels=together,vibrato=f=7:d=0.18,tremolo=f=6.5:d=0.18"
    expected = {"CHILD": 1.33484, "MAN": 0.89090, "OLDMAN": 0.89090, "OLDWOMAN": 0.94387}
    f_in = 440.0
    seg = np.concatenate([np.zeros(int(0.05 * SR), np.float32), _sine(f_in, 1.0), np.zeros(int(0.12 * SR), np.float32)])
    rows = _one_line_track(seg)
    for kind, exp_ratio in expected.items():
        out = SV.age_track(seg, SR, rows, {"FIG": kind})
        mid = out[int(0.25 * SR):int(0.85 * SR)]
        f_out = _peak_hz(mid, SR)
        ratio = f_out / f_in
        assert abs(ratio - exp_ratio) / exp_ratio <= 0.02, f"{kind}: got {ratio:.5f}, want {exp_ratio:.5f}"


def test_length_exact_to_the_sample():
    # Odd sample count to verify exact sample preservation
    seg = np.concatenate([np.zeros(int(0.05 * SR), np.float32), _sine(440.0, 0.73), np.zeros(int(0.12 * SR) + 7, np.float32)])
    rows = _one_line_track(seg, w0=0.05, w1=0.78)
    for kind in ("CHILD", "MAN", "OLDMAN", "OLDWOMAN"):
        out = SV.age_track(seg, SR, rows, {"FIG": kind})
        assert len(out) == len(seg), f"{kind}: {len(out)} != {len(seg)}"


def test_word_onset_within_20ms_and_clock_untouched():
    # Two words at 0.30..0.65 s and 0.90..1.25 s inside a 1.50 s track
    total = int(1.50 * SR)
    raw = np.zeros(total, np.float32)
    b1 = _sine(440.0, 0.35, amp=0.3)
    b2 = _sine(440.0, 0.35, amp=0.3)
    raw[int(0.30 * SR):int(0.30 * SR) + len(b1)] = b1
    raw[int(0.90 * SR):int(0.90 * SR) + len(b2)] = b2
    rows = [{
        "i": 0, "text": "one two", "tag": "none", "speaker": "FIG", "speed": 1.0,
        "start": 0.25, "end": 1.37,
        "words": [{"w": "one", "s": 0.30, "e": 0.65}, {"w": "two", "s": 0.90, "e": 1.25}],
        "direction": "",
    }]
    before_rows = json.dumps(rows)
    for kind in ("CHILD", "MAN", "OLDMAN", "OLDWOMAN"):
        out = SV.age_track(raw, SR, rows, {"FIG": kind})
        assert json.dumps(rows) == before_rows
        for target_s, lo_s, hi_s in ((0.30, 0.20, 0.50), (0.90, 0.80, 1.10)):
            sl_in = raw[int(lo_s * SR):int(hi_s * SR)]
            sl_out = out[int(lo_s * SR):int(hi_s * SR)]
            on_in = lo_s + int(np.argmax(np.abs(sl_in) > 0.05)) / SR
            on_out = lo_s + int(np.argmax(np.abs(sl_out) > 0.05)) / SR
            assert abs(on_out - on_in) <= 0.020, f"{kind} word at {target_s}: onset shifted by {(on_out - on_in) * 1000:.1f} ms"


def test_rms_within_0_5_db():
    seg = np.concatenate([np.zeros(int(0.05 * SR), np.float32), _sine(440.0, 1.0, amp=0.22), np.zeros(int(0.12 * SR), np.float32)])
    rows = _one_line_track(seg)
    r_in = _rms(seg)
    for kind in ("CHILD", "MAN", "OLDMAN", "OLDWOMAN"):
        out = SV.age_track(seg, SR, rows, {"FIG": kind})
        r_out = _rms(out)
        db = 20.0 * math.log10(r_out / r_in)
        assert abs(db) <= 0.5, f"{kind}: RMS shifted by {db:+.2f} dB"


def test_untouched_kind_and_narrator_identical_and_switch_off(monkeypatch):
    assert "STORY_AGES_ON" in C.DEFAULTS and C.DEFAULTS["STORY_AGES_ON"][0] == "TRUE"
    seg = np.concatenate([np.zeros(int(0.05 * SR), np.float32), _sine(440.0, 0.8, amp=0.25), np.zeros(int(0.12 * SR), np.float32)])
    rows = _one_line_track(seg, w0=0.05, w1=0.85)
    for kind in ("HE", "SHE", "WOMAN", "BIGMAN", "NARRATOR", ""):
        out = SV.age_track(seg, SR, rows, {"FIG": kind})
        assert np.array_equal(out, seg), f"{kind} should be untouched byte-for-byte"
    # Switch FALSE leaves even treated kinds untouched byte-for-byte
    orig_s = C.S
    monkeypatch.setattr(SV, "S", lambda k, t=str: False if k == "STORY_AGES_ON" else orig_s(k, t))
    for kind in ("CHILD", "MAN", "OLDMAN", "OLDWOMAN"):
        out = SV.age_track(seg, SR, rows, {"FIG": kind})
        assert np.array_equal(out, seg), f"{kind} should be untouched when STORY_AGES_ON=FALSE"


def test_gap_silence_30ms_edges_and_sound_tag_protection():
    # Two lines separated by 1.2 s gap filled with rushing noise; line 1 also has an internal 0.7 s pause between its own two words
    total = int(3.5 * SR)
    rng = np.random.default_rng(7)
    raw = (0.04 * rng.standard_normal(total)).astype(np.float32)
    raw[int(0.10 * SR):int(0.30 * SR)] = _sine(330.0, 0.20, amp=0.25)
    raw[int(1.00 * SR):int(1.20 * SR)] = _sine(330.0, 0.20, amp=0.25)
    raw[int(2.40 * SR):int(2.70 * SR)] = _sine(330.0, 0.30, amp=0.25)
    rows = [
        {"i": 0, "text": "first part", "tag": "none", "speaker": "A", "speed": 1.0, "start": 0.05, "end": 1.25,
         "words": [{"w": "first", "s": 0.10, "e": 0.30}, {"w": "part", "s": 1.00, "e": 1.20}], "direction": "calm"},
        {"i": 1, "text": "next line", "tag": "none", "speaker": "B", "speed": 1.0, "start": 2.35, "end": 2.75,
         "words": [{"w": "next", "s": 2.40, "e": 2.55}, {"w": "line", "s": 2.55, "e": 2.70}], "direction": "calm"},
    ]
    kinds = {"A": "HE", "B": "SHE"}
    # Gap: 1.20 + 0.25 = 1.45 s to 2.40 - 0.12 = 2.28 s (0.83 s >= 0.3 s)
    out = SV.age_track(raw, SR, rows, kinds)
    # Middle of gap (1.55..2.18 s) is silenced
    assert float(np.max(np.abs(out[int(1.55 * SR):int(2.18 * SR)]))) < 1e-6
    # 30 ms fade edge at 1.45..1.48 s is neither untouched nor abruptly zeroed at sample 0
    edge_ratio = _rms(out[int(1.45 * SR):int(1.48 * SR)]) / (_rms(raw[int(1.45 * SR):int(1.48 * SR)]) + 1e-9)
    assert 0.2 < edge_ratio < 0.85
    # Internal pause inside line 1 (0.40..0.90 s) is NEVER silenced
    assert np.array_equal(out[int(0.40 * SR):int(0.90 * SR)], raw[int(0.40 * SR):int(0.90 * SR)])

    # Sound tags (laugh, breath, sigh) keep the gap untouched
    for meta in (
        {"mark": "[laughs]", "direction": "laughing", "text": "ha ha"},
        {"mark": "[breathless]", "direction": "breathless", "text": "wait"},
        {"mark": "", "direction": "", "text": "fine [sighs]"},
        {"mark": "[exhales]", "direction": "", "text": "okay"},
    ):
        kept = SV.age_track(raw, SR, rows, kinds, metas=[meta, {"mark": "", "direction": "", "text": "next line"}])
        assert np.array_equal(kept[int(1.55 * SR):int(2.18 * SR)], raw[int(1.55 * SR):int(2.18 * SR)]), f"gap silenced despite sound tag {meta}"

    # Short gap (< 0.3 s between last+0.25 and next-0.12) is NOT silenced
    rows_short = [
        {"i": 0, "text": "one", "tag": "none", "speaker": "A", "speed": 1.0, "start": 0.05, "end": 1.25,
         "words": [{"w": "one", "s": 0.10, "e": 1.20}], "direction": ""},
        {"i": 1, "text": "two", "tag": "none", "speaker": "B", "speed": 1.0, "start": 1.65, "end": 2.00,
         "words": [{"w": "two", "s": 1.70, "e": 1.95}], "direction": ""},
    ]
    # 1.20+0.25 = 1.45, 1.70-0.12 = 1.58 -> span 0.13 s < 0.3 s
    out_short = SV.age_track(raw, SR, rows_short, kinds)
    assert np.array_equal(out_short, raw)


def _mini_story(kind="MAN", say="Hello there friend"):
    return {
        "figures": [{"id": "BOSS", "voice": kind, "words": ""}],
        "beats": [{
            "lines": [{"who": "BOSS", "say": say, "tone": ""}],
            "shots": [{"seconds": 2.0}],
            "sound": {"silence": 0, "inside_of": "", "rooms": [], "hits": []},
        }],
    }


def _stub_eleven(monkeypatch, tmp_path, freq=440.0):
    """Stubs ElevenBackend with deterministic 440 Hz tone + real disk cache, no paid call."""
    from whatifs import eleven as EL
    calls = {"buy": 0}
    cache_dir = tmp_path / "el_cache"
    cache_dir.mkdir(exist_ok=True)

    class StubBackend:
        engine = "eleven"
        def __init__(self, voices, episode=None, take=False, model=None):
            self.spk = dict(voices)
            self.ep = episode
            self.seed = 0      # storyvoice.speak moves it on for a reading said again (1 Jan 2027)
            self.parts = {}
            self.align = {}
            self.notes = []
            self.stats = {"requests": 0, "cache_hits": 0}
            self.figures = set()
            self.whole = False
        def prime(self, units):
            for i, u in enumerate(units):
                key = f"{u.speaker}_{i}.npz"
                p = cache_dir / key
                if p.exists():
                    d = np.load(p)
                    a = d["a"].astype(np.float32)
                    self.stats["cache_hits"] += 1
                else:
                    calls["buy"] += 1
                    a = np.concatenate([np.zeros(int(0.05 * V.SR), np.float32), _sine(freq, 0.9, amp=0.25, sr=V.SR), np.zeros(int(0.12 * V.SR), np.float32)])
                    np.savez(p, a=a)
                    self.stats["requests"] += 1
                self.parts[i] = a
        def take(self, i, u):
            a = self.parts[i]
            ws = u.text.split()
            dur = 0.9 / max(1, len(ws))
            words = [{"w": w, "s": 0.05 + k * dur, "e": 0.05 + (k + 1) * dur} for k, w in enumerate(ws)]
            return a.copy(), words

    monkeypatch.setattr(EL, "ElevenBackend", StubBackend)
    monkeypatch.setattr(EL, "wanted", lambda short=False: True)
    return calls, cache_dir


def test_no_rubberband_filter_makes_film_untreated_and_logs_once(monkeypatch, tmp_path):
    calls, _ = _stub_eleven(monkeypatch, tmp_path, freq=440.0)
    monkeypatch.setattr(SV, "has_rubberband", lambda: False)
    monkeypatch.setattr(SV, "_NO_RB_LOGGED", False)
    logs = []
    monkeypatch.setattr(SV, "log", lambda msg, level="INFO", ep=None: logs.append((level, msg)))
    # Bypass loudnorm/mastering EQ only to inspect raw->wav cleanly, or let real _master run
    st = _mini_story(kind="MAN")
    res = SV.speak(st, "EP_NORB", str(tmp_path / "wd1"))
    assert os.path.exists(res["wav"]) and res["seconds"] > 0
    # Second call should NOT spam the log line again
    res2 = SV.speak(st, "EP_NORB2", str(tmp_path / "wd2"))
    assert os.path.exists(res2["wav"])
    rb_logs = [m for _lvl, m in logs if "rubberband" in m.lower()]
    assert len(rb_logs) == 1
    # Pitch remained ~440 Hz (untreated)
    wav, r = sf.read(res["wav"], dtype="float32")
    assert abs(_peak_hz(wav[int(0.25 * r):int(0.85 * r)], r) - 440.0) < 15.0


def test_cached_paid_piece_not_bought_again_and_not_treated_twice(monkeypatch, tmp_path):
    calls, cache_dir = _stub_eleven(monkeypatch, tmp_path, freq=440.0)
    age_calls = {"n": 0}
    orig_age = SV.age_track
    def spy_age(*a, **kw):
        age_calls["n"] += 1
        return orig_age(*a, **kw)
    monkeypatch.setattr(SV, "age_track", spy_age)
    # Bypass V._master so we measure exact pitch from voice.wav without EQ distortion, while keeping real _write_wav
    monkeypatch.setattr(V, "_master", lambda src, dst: shutil.copyfile(src, dst))

    st = _mini_story(kind="MAN")
    wd1 = str(tmp_path / "wd1")
    v1 = SV.speak(st, "EP_CACHE", wd1)
    assert calls["buy"] == 1 and age_calls["n"] == 1
    # Raw paid piece in cache is untouched (still 440 Hz)
    raw_cached = np.load(cache_dir / "BOSS_0.npz")["a"]
    assert abs(_peak_hz(raw_cached[int(0.2 * V.SR):int(0.8 * V.SR)], V.SR) - 440.0) < 10.0
    # Output wav has MAN pitch (~392 Hz = 440 * 0.89090)
    w1, r1 = sf.read(v1["wav"], dtype="float32")
    f1 = _peak_hz(w1[int(0.25 * r1):int(0.85 * r1)], r1)
    assert abs(f1 / 440.0 - 0.89090) / 0.89090 <= 0.02

    # Keep voice and re-run in same wd: neither bought again nor treated again
    assert SV.keep(v1, wd1) is True
    v2 = SV.speak(st, "EP_CACHE", wd1)
    assert calls["buy"] == 1 and age_calls["n"] == 1 and v2.get("kept") is True
    w2, r2 = sf.read(v2["wav"], dtype="float32")
    f2 = _peak_hz(w2[int(0.25 * r2):int(0.85 * r2)], r2)
    assert abs(f2 / 440.0 - 0.89090) / 0.89090 <= 0.02

    # Fresh wd (no kept_voice.wav), but raw paid piece is in cache: NOT bought again, treated ONCE (not twice!)
    wd3 = str(tmp_path / "wd3")
    v3 = SV.speak(st, "EP_CACHE", wd3)
    assert calls["buy"] == 1 and age_calls["n"] == 2
    w3, r3 = sf.read(v3["wav"], dtype="float32")
    f3 = _peak_hz(w3[int(0.25 * r3):int(0.85 * r3)], r3)
    assert abs(f3 / 440.0 - 0.89090) / 0.89090 <= 0.02


def test_comicfilm_and_shorts_road_both_go_through_storyvoice_before_master(monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, setfilm as SF
    _stub_eleven(monkeypatch, tmp_path, freq=440.0)
    order = []
    orig_age = SV.age_track
    orig_master = V._master
    def spy_age(*a, **kw):
        order.append("age_track")
        return orig_age(*a, **kw)
    def spy_master(src, dst):
        order.append("master")
        return orig_master(src, dst)
    monkeypatch.setattr(SV, "age_track", spy_age)
    monkeypatch.setattr(V, "_master", spy_master)

    # 1. Shorts' story road (storyrun.py calls SV.speak directly)
    SV.speak(_mini_story(kind="CHILD"), "SH_ROAD", str(tmp_path / "short_wd"))
    assert order == ["age_track", "master"]

    # 2. Long comic film road (comicfilm.speak calls SV.speak per piece)
    order.clear()
    monkeypatch.setattr(SF, "_clock", lambda m: None)
    monkeypatch.setattr(SF, "_store", lambda *a, **kw: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **kw: None)
    monkeypatch.setattr(CF, "_sent", lambda *a, **kw: None)
    monkeypatch.setattr(CF, "_back_in", lambda *a, **kw: None)
    p = {"id": "SC_TEST", "title": "Test", "flags": {}}
    lines = [{"who": "grubb", "say": "Get back to work.", "tone": ""}]
    wd = str(tmp_path / "comic_wd")
    os.makedirs(wd, exist_ok=True)
    res = CF.speak(p, lines, wd, people=[{"name": "grubb", "voice": "MAN"}])
    assert res["seconds"] > 0 and order == ["age_track", "master"]
    # Re-running comicfilm.speak with voice0.json already on disk neither buys nor treats again
    order.clear()
    res2 = CF.speak(p, lines, wd, people=[{"name": "grubb", "voice": "MAN"}])
    assert res2["seconds"] == res["seconds"] and order == []
