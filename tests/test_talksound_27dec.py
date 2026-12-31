"""27 Dec 2026: THE SOUND AND THE LIPS OF OUR TALKING SCENES. Five faults heard in one office scene, each proved by numbers on synthetic voices (bursts with known times) and on our own recordings: mouths that talk on into silence, a room clatter that comes back every recording, a bed under the talk as loud as between lines, one speaker at several levels, and a dry opening slap. No network, no key (WI_FAKE=1 from conftest)."""
import copy, os, subprocess
import numpy as np, pytest, soundfile as sf
from whatifs import comicfilm as CF, shortab as AB, stagesound as SO, storysound as SS, storyvoice as SV

SR = SS._SR
SYN = 16000


def _wave(total, spans, rate=SYN, amp=0.3, seed=7):
    """Silence with noise bursts of RMS `amp` on [a, b] (seconds)."""
    x = np.zeros(int(round(total * rate))); rng = np.random.default_rng(seed)
    for a, b in spans:
        i, j = int(round(a * rate)), int(round(b * rate)); seg = rng.standard_normal(j - i); x[i:j] = seg * (amp / max(1e-9, float(np.sqrt(np.mean(seg ** 2)))))
    return x


def _db(x, a, b, rate=SYN):
    seg = np.asarray(x)[int(a * rate):int(b * rate)]
    return 20 * np.log10(float(np.sqrt(np.mean(np.asarray(seg, np.float64) ** 2))) + 1e-12) if len(seg) else -180.0


def _no_overlap(words):
    assert all(w["e"] <= n["s"] + 1e-9 for w, n in zip(words, words[1:])), words
    assert all(w["s"] <= w["e"] for w in words), words; return True


# ------------------------------------------------------------------ 1. lips that talk on
def test_heard_pulls_late_words_back_onto_the_sound_and_captions_follow_the_same_clock():
    x = _wave(5.0, [(1.0, 2.0)])
    units = [{"line": 0, "who": "A", "start": 1.1, "end": 2.6,
              "words": [{"w": "one", "s": 1.1, "e": 1.35}, {"w": "two", "s": 1.35, "e": 1.75}, {"w": "three", "s": 1.75, "e": 2.6}]},
             {"line": 1, "who": "", "start": 3.0, "end": 4.0,
              "words": [{"w": "", "s": 3.0, "e": 4.0}]}]
    was = copy.deepcopy(units); got = CF.heard(units, x, SYN)
    assert units == was                                                     # pure: the caller's units are untouched
    assert got[1] == was[1]                                                 # a wordless silent entry is untouched
    w = got[0]["words"]; assert [q["w"] for q in w] == ["one", "two", "three"] and _no_overlap(w)
    assert abs(w[0]["s"] - 1.0) <= 0.04, w                                  # the first word begins where the sound begins
    assert 1.95 <= w[-1]["e"] <= 2.04, w                                    # the last ends where its sound ends (the seller said 2.60)
    clock = CF.clock_of(got); caps = CF.line_units([{"say": "one two three"}, {"say": ""}], clock)
    assert caps[0]["start"] == w[0]["s"] and caps[0]["end"] == w[-1]["e"]   # captions read the same corrected clock


def test_heard_puts_a_word_wholly_in_long_silence_on_the_nearest_sound_of_its_line():
    x = _wave(4.0, [(1.0, 1.4), (1.9, 2.8)])
    units = [{"line": 0, "who": "A", "start": 1.0, "end": 2.8,
              "words": [{"w": "one", "s": 1.0, "e": 1.4}, {"w": "two", "s": 1.68, "e": 1.85}, {"w": "three", "s": 2.1, "e": 2.8}]}]
    w = CF.heard(units, x, SYN)[0]["words"]; _no_overlap(w)
    assert w[1]["s"] >= 1.86 and w[1]["e"] <= w[2]["s"] + 1e-9, w           # off the 0.5 s silence, on the next burst


def test_heard_does_not_steal_the_next_lines_sound_when_a_clock_runs_late_into_it():
    x = _wave(3.4, [(0.5, 1.5), (1.9, 2.9)])
    units = [{"line": 0, "who": "A", "start": 0.5, "end": 2.1,
              "words": [{"w": "one", "s": 0.5, "e": 0.9}, {"w": "two", "s": 0.9, "e": 1.3}, {"w": "three", "s": 1.3, "e": 2.1}]},
             {"line": 1, "who": "B", "start": 1.9, "end": 2.9,
              "words": [{"w": "four", "s": 1.9, "e": 2.4}, {"w": "five", "s": 2.4, "e": 2.9}]}]
    got = CF.heard(units, x, SYN)
    assert got[0]["words"][-1]["e"] <= 1.54, got
    assert got[1]["words"][0]["s"] >= 1.86, got


def test_two_who_answer_each_other_at_once_keep_to_their_own_words():
    """No silence lies between them: the clock of the first runs 0.4 s late, its lips stop where the other begins, and the other's words stay where they are."""
    x = _wave(4.0, [(0.5, 2.5), (3.0, 3.6)])
    units = [{"line": 0, "who": "A", "start": 0.5, "end": 1.5, "words": [{"w": "no", "s": 0.5, "e": 1.0}, {"w": "way", "s": 1.0, "e": 1.5}]},
             {"line": 1, "who": "B", "start": 1.5, "end": 2.9, "words": [{"w": "yes", "s": 1.5, "e": 2.2}, {"w": "way", "s": 2.2, "e": 2.9}]},
             {"line": 2, "who": "A", "start": 3.0, "end": 3.6, "words": [{"w": "oh", "s": 3.0, "e": 3.6}]}]
    got = CF.heard(units, x, SYN); w = [(q["s"], q["e"]) for u in got for q in u["words"]]
    assert all(a[1] <= b[0] + 1e-6 for a, b in zip(w, w[1:])) and got[0]["words"][-1]["e"] <= 1.51 and got[1]["words"][0]["s"] >= 1.49, w
    assert got[1]["words"][-1]["e"] <= 2.55, w


def test_heard_leaves_a_file_with_no_silence_between_the_words_alone():
    """No >=60 ms silence anywhere: no sound edge can be found, so the seller's clock stands (the offline stand-in voices)."""
    t = np.arange(4 * SYN) / SYN; x = 0.3 * np.sin(2 * np.pi * 220 * t)
    units = [{"line": 0, "who": "A", "start": 0.0, "end": 2.0,
              "words": [{"w": "one", "s": 0.0, "e": 0.8}, {"w": "two", "s": 0.9, "e": 2.0}]}]
    assert CF.heard(units, x, SYN) == units


# ------------------------------------------------------------------ 2. a clatter that comes back
def _ac_max(x):
    """(largest |autocorrelation| at lags 2..20 s, its lag) of one channel."""
    y = np.asarray(x, np.float64); y = y - y.mean(); n = len(y); N = 1 << int(np.ceil(np.log2(2 * n)))
    ac = np.fft.irfft(np.abs(np.fft.rfft(y, N)) ** 2, N)[:n]
    if ac[0] <= 0: return 0.0, 0.0
    ac = ac / ac[0]; lo = 2 * SR; seg = np.abs(ac[lo:20 * SR]); i = int(np.argmax(seg)); return float(seg[i]), (lo + i) / SR


def test_every_room_over_40_seconds_has_no_period_left():
    places = sorted(n for n, v in SS.library().items() if v.get("place")); assert places
    worst = (0.0, ""); loud = []
    for name in places:
        x = SS.room(name, 40 * SR, SS._rng("talksound-" + name)); ac, lag = _ac_max(x)
        if ac > worst[0]: worst = (ac, f"{name} at {lag:.2f} s")
        loud.append(abs(float(np.sqrt(np.mean(x ** 2))) - AB.BED_RMS))
    assert max(loud) <= 0.02 * AB.BED_RMS, loud                             # still the bed's own level
    assert worst[0] <= 0.35, worst                                          # before: the recording's length, at about 0.55..0.81


def test_the_loudest_knocks_of_a_room_are_turned_down_to_9_db_over_the_median():
    c = SS._rec("cafe"); tamed = SS._tame(c); w = int(0.01 * SR)
    peaks = lambda y: np.max(np.abs(y[:len(y) // w * w].reshape(-1, w)), axis=1)
    assert 20 * np.log10(peaks(c).max() / np.median(peaks(c))) > 15         # the crockery really is loud
    assert 20 * np.log10(peaks(tamed).max() / np.median(peaks(c))) <= 9.05
    x = SS.room("cafe", 40 * SR, SS._rng("talksound-cafe")); p = peaks(x)
    assert 20 * np.log10(p.max() / np.median(p)) <= 9.5                     # and in the laid room (crossfades may add a little)


def test_a_room_shorter_than_its_recording_stays_as_it_was():
    c = SS._rec(SS.place("office")); n = 2 * SR; rng = SS._rng("short-room"); x = SS.room("office", n, rng)
    again = SS._rng("short-room"); want = SS._rms(np.resize(np.roll(c, -int(again.integers(len(c)))), n), AB.BED_RMS)
    assert np.allclose(x, want)


# ------------------------------------------------------------------ 3. the room under the talk
def _voice8():
    x = np.zeros(8 * SYN); t = np.arange(8 * SYN) / SYN; m = (t >= 2.0) & (t < 5.0); x[m] = 0.3 * np.sin(2 * np.pi * 220 * t[m]); return x


def test_the_talk_duck_attacks_in_80_ms_releases_in_250_ms_and_does_not_pump():
    g = CF._talk_gain(_voice8(), SYN, 8 * SYN); db = lambda t: 20 * np.log10(g[int(t * SYN)])
    assert db(2.04) == pytest.approx(-1.5, abs=0.7) and db(2.12) <= -2.7     # 80 ms down, no faster
    assert db(4.5) == pytest.approx(-3.0, abs=0.15)
    assert db(5.13) == pytest.approx(-1.44, abs=0.6) and db(5.3) >= -0.4     # 250 ms back
    x = _voice8(); x[int(3.0 * SYN):int(3.06 * SYN)] = 0.0                  # a 60 ms hole inside the line
    g2 = CF._talk_gain(x, SYN, len(x))
    assert 20 * np.log10(g2[int(3.05 * SYN)]) <= -2.0                        # still ducked: no pumping in the hole


def test_in_the_mix_the_bed_lies_7_db_lower_under_talk_and_speech_stays_over_it(tmp_path, monkeypatch, setting):
    setting("SHORT_BED_UNDER_DB", "14")
    def music(mood, n, name):                                                                             # a smooth bed: resampling white noise would swing its level by itself
        t = np.arange(n) / SR; y = 0.6 * np.sin(2 * np.pi * 220 * t) + 0.4 * np.sin(2 * np.pi * 331 * t) + 0.25 * np.sin(2 * np.pi * 554 * t)
        return y * (AB.BED_RMS / float(np.sqrt(np.mean(y ** 2))))
    monkeypatch.setattr(CF, "music", music)
    wd = str(tmp_path); sf.write(os.path.join(wd, "voice.wav"), _voice8().astype(np.float32), SYN)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=30", "-t", "8", "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(wd, "silent.mp4")], check=True)
    units = [{"line": 0, "who": "A", "start": 2.0, "end": 5.0, "words": [{"w": "talk", "s": 2.0, "e": 5.0}]}]
    out = CF.sound({"id": "SCDUCK"}, {"rows": [], "plan": {"palette": "warm"}}, {"seconds": 8.0, "clock": CF.clock_of(units), "units": units}, wd)
    stems = AB.stem_paths(os.path.join(wd, "mix.wav")); bed = sf.read(stems["bed"], dtype="float64")[0]
    bed = bed.mean(1) if bed.ndim > 1 else bed; rate = sf.info(stems["bed"]).samplerate
    assert _db(bed, 2.5, 4.5, rate) - _db(bed, 0.8, 1.8, rate) == pytest.approx(-7.0, abs=0.5)      # 1 Jan 2027 (order 8.3): 3 dB of ducking as before, and in a gap of 0.6 s and more the music comes 4 dB forward
    voice = sf.read(stems["voice"], dtype="float64")[0]; voice = voice.mean(1) if voice.ndim > 1 else voice
    for a in (2.0, 3.0, 4.0):                                               # every spoken second: speech at least 14 dB over the bed
        assert _db(voice, a, a + 1.0, rate) - _db(bed, a, a + 1.0, rate) >= 14.0, a
    assert out["path"]


# ------------------------------------------------------------------ 4. one voice, one level
def _hum(db, rate=48000):
    return (np.sin(2 * np.pi * 220 * np.arange(rate) / rate) * (10 ** (db / 20) * np.sqrt(2))).astype(np.float32)


def _level_of(x):
    w = 480; n = len(x) // w; r = np.sqrt(np.mean(np.asarray(x, np.float64)[:n * w].reshape(n, w) ** 2, axis=1))
    top = np.quantile(r, 0.75); sp = r[r > top * 10 ** (-30 / 20)]
    return 20 * np.log10(float(np.sqrt(np.mean(sp ** 2))))


def test_each_line_is_brought_to_its_speakers_median_and_a_whisper_or_shout_keeps_its_place():
    parts = [_hum(db) for db in (-20, -26, -14, -20, -20)]; who = ["ANN"] * 5
    gains = SV.speaker_gains(parts, who, [""] * 5)
    assert [round(_level_of(p) + g, 1) for p, g in zip(parts, gains)] == pytest.approx([-20.0, -21.0, -19.0, -20.0, -20.0], abs=0.15)      # only what lies further than 1 dB is brought back, to that: the play inside stays
    parts = [_hum(db) for db in (-20, -20.9, -19.2)]; assert SV.speaker_gains(parts, ['ANN'] * 3, [''] * 3) == pytest.approx([0.0] * 3, abs=0.02)
    parts = [_hum(db) for db in (-20, -23, -20)]; assert SV.speaker_gains(parts, ['ANN'] * 3, ['', 'softly', ''])[1] == pytest.approx(2.0, abs=0.05)      # 1 Jan 2027 (order 8.5): calm lines lie 2 dB apart at most, a soft one too; only a shout leaves that
    parts = [_hum(db) for db in (-20, -32, -20)]; gains = SV.speaker_gains(parts, ["ANN"] * 3, ["", "whisper", ""])
    assert -21.15 <= _level_of(parts[1]) + gains[1] <= -19.85               # a whisper: at most 1 dB under the median, as every calm line
    parts = [_hum(db) for db in (-20, -8, -20)]; gains = SV.speaker_gains(parts, ["ANN"] * 3, ["", "shout", ""])
    assert -20.15 <= _level_of(parts[1]) + gains[1] <= -16.85               # a shout: at most 3 dB over it
    parts = [_hum(-10), _hum(-16), _hum(-26)]; gains = SV.speaker_gains(parts, ["BOB", "BOB", "ANN"], [""] * 3)
    assert _level_of(parts[0]) + gains[0] == pytest.approx(-12.0, abs=0.15) and _level_of(parts[1]) + gains[1] == pytest.approx(-14.0, abs=0.15)


def test_the_joined_voice_holds_each_speaker_to_one_level(tmp_path, monkeypatch):
    from whatifs import setfilm as SF
    levels = [("ANN", -20), ("ANN", -26), ("BOB", -10), ("ANN", -14), ("ANN", -20), ("BOB", -16)]
    lines = [{"say": "one two three", "who": who, "tone": ""} for who, _dbv in levels]
    def fake_speak(st, ep, wd):
        os.makedirs(wd, exist_ok=True); x = np.zeros(int((len(levels) * 1.4) * SYN), np.float32); units = []
        for k, ((who, dbv), beat) in enumerate(zip(levels, st["beats"])):
            a = k * 1.4; t = np.arange(int(1.0 * SYN)) / SYN; amp = 10 ** (dbv / 20) * np.sqrt(2)
            x[int(a * SYN):int((a + 1.0) * SYN)] = (amp * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
            units.append({"start": a, "end": a + 1.0, "words": [{"w": w, "s": a + 0.05 + j * 0.3, "e": a + 0.05 + j * 0.3 + 0.25} for j, w in enumerate(beat["lines"][0]["say"].split())]})
        p = os.path.join(wd, "voice.wav"); sf.write(p, x, SYN)
        return {"wav": p, "seconds": len(levels) * 1.4, "timeline": {"units": units}}
    for mod, name in ((CF, "_voices_hold"), (CF, "_sent"), (CF, "_back_in"), (SF, "_clock"), (SF, "_store")):
        monkeypatch.setattr(mod, name, lambda *a, **k: None)
    monkeypatch.setattr(SV, "speak", fake_speak)
    got = CF.speak({"id": "SCT", "step": "speaking", "flags": {}}, lines, str(tmp_path))
    x, rate = sf.read(os.path.join(str(tmp_path), "voice.wav"), dtype="float64"); x = x.mean(1) if x.ndim > 1 else x
    by = {}
    for (who, _dbv), u in zip(levels, got["units"]): by.setdefault(who, []).append(_level_of(x[int(u["start"] * rate):int(u["end"] * rate)]))
    for who, vals in by.items():                                            # before: ANN sprawled over 12 dB
        med = float(np.median(vals)); assert all(abs(v - med) <= 1.65 for v in vals), (who, vals)


# ------------------------------------------------------------------ 5. the slap without weight
def _band_db(x):
    seg = np.asarray(x)[:int(0.08 * SR)]; pw = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; f = np.fft.rfftfreq(len(seg), 1 / SR)
    return 10 * np.log10(pw[(f >= 120) & (f <= 300)].sum() + 1e-18)


def _band_ring(x):
    """Seconds the 120..300 Hz envelope stays over -20 dB of its first 80 ms (raised-cosine band edges, 10 ms RMS steps)."""
    n = len(x); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); H = np.zeros_like(f)
    for i, v in enumerate(f):
        if 130 <= v <= 280: H[i] = 1.0
        elif 90 < v < 130: H[i] = 0.5 - 0.5 * np.cos(np.pi * (v - 90) / 40)
        elif 280 < v < 340: H[i] = 0.5 + 0.5 * np.cos(np.pi * (v - 280) / 60)
    y = np.fft.irfft(X * H, n); w = int(0.01 * SR); r = np.sqrt(np.mean(y[:len(y) // w * w].reshape(-1, w) ** 2, axis=1))
    idx = np.flatnonzero(r > r[:8].max() * 0.1); return (idx[-1] + 1) * 0.01 if len(idx) else 0.0


def test_the_opening_slap_carries_a_low_thud_and_keeps_its_first_sample_and_peak(tmp_path):
    clock = {"words": [{"w": "one", "t0": 0.5, "t1": 0.9}], "lines": [{"first": 0, "last": 0, "who": ""}]}
    path = str(tmp_path / "bed.wav"); laid = SO.bed({"rows": [], "moments": [{"line": 99, "word": 0, "hit_sound": "slap"}], "plan": {}}, clock, 2.0, "SCSLAP", path, SR, music=lambda n: np.zeros(n))      # counted on 23 films, 27 Dec 2026: only a hand-typed film (moments on the script itself) whose first moment names "slap" keeps the first-frame slap, with its body
    assert laid[0] == [0.0, SO.OPENING] and sf.info(path).duration == 2.0
    x, _r = sf.read(path, dtype="float64"); x = x.mean(1) if x.ndim > 1 else x
    slap = np.zeros(len(x)); s = SS._rec(SO.OPENING) * SS.HIT_PEAK; slap[:min(len(s), len(x))] = s[:min(len(s), len(x))]
    assert abs(x[0] - slap[0]) <= 1 / 32768                                 # its first sample stays at 0.000 s (one PCM16 step)
    assert abs(float(np.max(np.abs(x))) - float(np.max(np.abs(slap)))) <= 0.02
    assert _band_db(x) - _band_db(slap) == pytest.approx(3.0, abs=0.6)       # about 3 dB more body at 120..300 Hz
    assert _band_ring(x) >= _band_ring(slap) + 0.07                         # and it rings at least 70 ms longer
