"""27 Dec 2026: EVERY WORD IS HEARD IN THE FINISHED FILM. The owner watched a clip with full street noise under the narrator and understood nothing; the check before had listened to the voice ALONE. While anybody speaks everything else together must stand at least VOICE_OVER_DB under the voice (300-4000 Hz, 0.4 s windows, reached before the word, let go after it, no pumping inside a line, a hit on a word lowered), and the finished file itself is listened to against the script (names and numbers forgiven): under 92 of 100 words or a lost line, the bed under those lines goes 4 dB lower and the mix is made once more; still lost, the film waits. No reader on the machine: the measured distance is the check. Synthetic street noise under a real sample voice and under tone bursts, a faked reader where a reader is needed; no network, no key (WI_FAKE=1 from conftest)."""
import json, math, os, subprocess
import numpy as np, pytest, soundfile as sf
from whatifs import comicfilm as CF, core, render as RN, shortab as AB, specials as SP, voiceheard as VH

SR = 16000


def _band_noise(n, sr=SR, seed=7, rms=0.2):
    """White noise kept only in the voice band, at a known RMS."""
    rng = np.random.default_rng(seed); x = rng.standard_normal(n); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / sr)
    X[(f < 300) | (f > 4000)] = 0; y = np.fft.irfft(X, n)
    return (y * (rms / max(1e-9, float(np.sqrt(np.mean(y ** 2)))))).astype(np.float64)


def _voice(total, spans, sr=SR, rms=0.2, seed=11):
    """Tone-burst stand-in voice: band noise at a steady level inside each span, silence outside."""
    x = np.zeros(int(round(total * sr)))
    for a, b in spans:
        i, j = int(round(a * sr)), int(round(b * sr)); x[i:j] = _band_noise(j - i, sr, seed + i, rms)
    return x


def _rms(x, a, b, sr=SR):
    y = np.asarray(x)[int(a * sr):int(b * sr)]
    return float(np.sqrt(np.mean(np.square(y)))) if len(y) else 0.0


def _db(r): return 20 * math.log10(max(1e-12, r))


def _units(spans_text):
    out = []
    for k, (a, b, text) in enumerate(spans_text):
        ws = text.split(); n = len(ws)
        out.append({"line": k, "who": "", "start": a, "end": b, "text": text,
                    "words": [{"w": w, "s": round(a + (b - a) * j / n, 3), "e": round(a + (b - a) * (j + 1) / n, 3)} for j, w in enumerate(ws)]})
    return out


# ------------------------------------------------------------------ 1. the measured distance, before and after
def test_street_noise_three_db_under_is_red_and_the_guard_puts_everything_under_14():
    spans = [(1.0, 3.0), (5.0, 7.0)]
    v = _voice(8.0, spans); other = _band_noise(8 * SR, rms=0.2 * 10 ** (-3 / 20))          # street at 3 dB under, as the old bed duck left it
    sp = VH.spans_of(_units([(1.0, 3.0, "one two three four"), (5.0, 7.0, "five six seven eight")]))
    before = VH.measure(v, other, SR, sp)
    assert before["db"] < 6.0, before                                                        # red at 3 dB (was: the check listened to the voice alone)
    ducked, after = VH.duck(v, other, SR, sp)
    assert after["db"] >= 14.0, after                                                       # green: at least 14 dB under in every 0.4 s window
    ratio = lambda a, b: _db(_rms(ducked, a, b) / max(1e-12, _rms(other, a, b)))
    assert ratio(0.95, 1.0) <= -10.0, ratio(0.95, 1.0)                                      # reached before the word begins (0.08 s ahead)
    assert ratio(1.5, 1.9) <= -10.5 and ratio(2.1, 2.5) <= -10.5                            # held through the line (at least the 11 dB the 3 dB needed)
    assert ratio(4.0, 4.4) >= -1.5, ratio(4.0, 4.4)                                         # back at its level between two lines 2 s apart
    assert ratio(3.35, 3.6) >= -1.5, ratio(3.35, 3.6)                                       # let go within 0.3 s after the line ends


def test_no_pumping_between_the_words_of_one_sentence():
    v = _voice(5.0, [(1.0, 1.9), (2.05, 3.0)])                                              # a 0.15 s hole inside one line
    other = _band_noise(5 * SR, rms=0.2)
    sp = VH.spans_of(_units([(1.0, 3.0, "one two three four five")]))
    ducked, _r = VH.duck(v, other, SR, sp)
    mid = _db(_rms(ducked, 1.92, 2.03) / max(1e-12, _rms(other, 1.92, 2.03)))
    held = _db(_rms(ducked, 1.5, 1.8) / max(1e-12, _rms(other, 1.5, 1.8)))
    assert abs(mid - held) <= 1.5, (mid, held)                                              # the hole does not pump the bed back up


def test_a_loud_hit_on_a_word_is_lowered_and_a_hit_in_the_gap_stays_loud():
    v = _voice(8.0, [(1.0, 4.0), (6.0, 7.5)])
    other = _band_noise(8 * SR, seed=3, rms=0.2 * 10 ** (-20 / 20))
    i0, i1 = int(2.0 * SR), int(2.12 * SR); other[i0:i1] += _band_noise(i1 - i0, seed=4, rms=0.4)      # a hit on the word
    j0, j1 = int(4.6 * SR), int(4.72 * SR); other[j0:j1] += _band_noise(j1 - j0, seed=5, rms=0.4)      # the same hit in the gap
    sp = VH.spans_of(_units([(1.0, 4.0, "one two three four"), (6.0, 7.5, "five six seven")]))
    ducked, _r = VH.duck(v, other, SR, sp)
    assert _rms(ducked, 1.9, 2.1) <= _rms(v, 1.9, 2.1) * 10 ** (-12 / 20), _rms(ducked, 1.9, 2.1)       # lowered under the word
    assert _db(_rms(ducked, 4.6, 4.72) / max(1e-12, _rms(other, 4.6, 4.72))) >= -2.0                    # loud where nobody speaks


# ------------------------------------------------------------------ a real voice from voice_samples under street noise
def test_the_real_sample_voice_under_street_noise_goes_from_red_to_green(tmp_path):
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "voice_samples", "voice_A.mp3")
    tl = json.load(open(os.path.join(os.path.dirname(src), "voice_A_timeline.json")))
    wav = str(tmp_path / "voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-t", "12", "-i", src, "-ac", "1", "-ar", str(SR), wav], check=True, timeout=120)
    v, sr = sf.read(wav, dtype="float64"); v = v.mean(1) if v.ndim > 1 else v
    units = [u for u in tl["units"] if float(u["end"]) <= 12.0][:3]
    assert units and all(u.get("words") for u in units)
    sp = VH.spans_of(units)
    vrms = float(np.sqrt(np.mean(np.concatenate([v[int(u["start"] * sr):int(u["end"] * sr)] for u in units]) ** 2)))
    street = _band_noise(len(v), sr, seed=21, rms=vrms * 10 ** (-3 / 20))
    before = VH.measure(v, street, sr, sp)
    assert before["db"] < 8.0, before
    _ducked, after = VH.duck(v, street, sr, sp)
    assert after["db"] >= 14.0, after


# ------------------------------------------------------------------ 2. the finished file listened to
def test_the_reader_scores_words_line_by_line_and_forgives_names_and_numbers():
    sp = VH.spans_of(_units([(0.0, 2.0, "Mary had 12 cats"), (3.0, 5.0, "the dog sat down")]))
    heard = [(0.1, 0.5, "Maria"), (0.6, 0.9, "had"), (1.2, 1.5, "many"), (1.6, 1.9, "cats"),
             (3.2, 3.5, "the"), (3.6, 3.9, "dog"), (4.2, 4.6, "down")]
    got = VH.score_words(sp, heard)
    assert got["written"] == 6 and got["heard"] == 5, got                                  # Mary and 12 forgiven; 'sat' missing
    assert got["lost"] == [], got
    nothing = VH.score_words(sp, [(4.2, 4.6, "down")])
    assert nothing["lost"] == [0], nothing                                                  # one whole line lost
    assert 100.0 * nothing["heard"] / nothing["written"] < 92.0


def _see(tmp_path, monkeypatch, miss_second):
    """A comic film sound with a faked reader: firm bed under a tone voice, two lines."""
    SR_ = 48000; t = np.arange(8 * SR_) / SR_
    voice = np.where(((t >= 1) & (t < 3)) | ((t >= 4) & (t < 6)), 0.3 * np.sin(2 * np.pi * 1000 * t), 0.0)
    def music(mood, n, name):
        y = 0.6 * np.sin(2 * np.pi * 220 * t[:n]) + 0.4 * np.sin(2 * np.pi * 331 * t[:n])
        return y * (AB.BED_RMS / float(np.sqrt(np.mean(y ** 2))))
    monkeypatch.setattr(CF, "music", music)
    wd = str(tmp_path); sf.write(os.path.join(wd, "voice.wav"), voice.astype(np.float32), SR_)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=30", "-t", "8",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(wd, "silent.mp4")], check=True, timeout=120)
    units = _units([(1.0, 3.0, "alpha bravo charlie"), (4.0, 6.0, "delta echo foxtrot")])
    calls = [0]
    def reader(_path):
        calls[0] += 1
        words = [(1.2, 1.5, "alpha"), (1.7, 2.0, "bravo"), (2.4, 2.8, "charlie")]
        if not (miss_second and calls[0] == 1) and not miss_second:
            words += [(4.2, 4.5, "delta"), (4.8, 5.1, "echo"), (5.4, 5.8, "foxtrot")]
        if miss_second and calls[0] > 1:
            words += [(4.2, 4.5, "delta")]                                                   # still lost: only one word of line 2
        return words
    made = CF.sound({"id": "SCVH"}, {"rows": [], "plan": {"palette": ""}}, {"seconds": 8.0, "clock": CF.clock_of(units), "units": units}, wd, reader=reader)
    return made, calls[0]


def test_a_readers_miss_makes_the_mix_once_more_and_then_the_line_is_named_and_held(tmp_path, monkeypatch, setting):
    setting("SHORT_BED_UNDER_DB", "14")
    made, calls = _see(tmp_path, monkeypatch, miss_second=True)
    assert calls == 2, calls                                                                # heard again after one new mix
    assert made["missed"] == [1], made                                                      # still lost: the line is named, the film waits for its check
    assert "heard 4 of 6 words" in made["heard"] and "line 1" in made["heard"], made["heard"]


def test_a_reader_that_hears_everything_on_the_new_mix_lets_the_film_go(tmp_path, monkeypatch, setting):
    setting("SHORT_BED_UNDER_DB", "14")
    made, calls = _see(tmp_path, monkeypatch, miss_second=False)
    assert calls == 1 and made["missed"] == [] and "heard 6 of 6 words" in made["heard"], (calls, made)


def test_no_reader_available_the_measured_distance_is_the_check(tmp_path, setting):
    v = _voice(6.0, [(1.0, 3.0)]); sp = VH.spans_of(_units([(1.0, 3.0, "one two three")]))
    other = _band_noise(6 * SR, rms=0.2 * 10 ** (-3 / 20))
    wd = str(tmp_path); sf.write(os.path.join(wd, "v.wav"), v.astype(np.float32), SR); sf.write(os.path.join(wd, "m.wav"), (v + other).astype(np.float32), SR)
    bad = VH.check_file(os.path.join(wd, "m.wav"), os.path.join(wd, "v.wav"), sp, reader=lambda _p: None)
    assert bad and bad["fail"] and "no reader" in bad["line"] and bad["db"] < 14.0, bad
    VH.duck_file(os.path.join(wd, "m.wav"), os.path.join(wd, "v.wav"), sp)
    good = VH.check_file(os.path.join(wd, "m.wav"), os.path.join(wd, "v.wav"), sp, reader=lambda _p: None)
    assert good and not good["fail"] and good["db"] >= 14.0, good


def test_the_cells_switch_the_guard_and_the_listening(tmp_path, setting):
    assert core.DEFAULTS["VOICE_OVER_DB"][0] == "14" and core.DEFAULTS["MIX_LISTEN_ON"][0] == "TRUE"
    v = _voice(6.0, [(1.0, 3.0)]); sp = VH.spans_of(_units([(1.0, 3.0, "one two three")]))
    other = _band_noise(6 * SR, rms=0.2 * 10 ** (-3 / 20))
    setting("VOICE_OVER_DB", "20")
    _d, r20 = VH.duck(v, other, SR, sp); assert r20["db"] >= 20.0, r20
    setting("VOICE_OVER_DB", "0")
    same, r0 = VH.duck(v, other, SR, sp); assert np.array_equal(same, other) and r0["db"] < 6.0, r0
    setting("VOICE_OVER_DB", "14"); setting("MIX_LISTEN_ON", "FALSE")
    wd = str(tmp_path); sf.write(os.path.join(wd, "v.wav"), v.astype(np.float32), SR); sf.write(os.path.join(wd, "m.wav"), (v + other).astype(np.float32), SR)
    off = VH.check_file(os.path.join(wd, "m.wav"), os.path.join(wd, "v.wav"), sp, reader=lambda _p: [])
    assert off and not off["fail"] and "switched off" in off["line"], off


# ------------------------------------------------------------------ every mixer of ours runs the guard
def _wav(tmp_path, name, x, sr=SR):
    p = str(tmp_path / name); sf.write(p, np.asarray(x).astype(np.float32), sr); return p


def test_shortab_mix_ducks_a_loud_bed_under_the_voice(tmp_path):
    v = _voice(6.0, [(1.0, 3.0), (4.0, 5.0)]); bed = _band_noise(6 * SR, rms=0.1)
    units = _units([(1.0, 3.0, "one two three"), (4.0, 5.0, "four five")])
    for spans, name in ((None, "plain"), (units, "span")):
        bp = _wav(tmp_path, f"b{name}.wav", bed); vp = _wav(tmp_path, f"v{name}.wav", v)
        out = AB.mix(bp, vp, str(tmp_path / f"m{name}.wav"), under_db=0, spans=spans)
        st = AB.stem_paths(out); bv, _r = sf.read(st["bed"], dtype="float64"); vv, _r = sf.read(st["voice"], dtype="float64")
        got = VH.measure(vv.mean(1) if vv.ndim > 1 else vv, bv.mean(1) if bv.ndim > 1 else bv, _r, VH.spans_of(units))
        assert (got["db"] < 14.0) if spans is None else (got["db"] >= 14.0), (name, got)


def test_specials_mix_ducks_its_bed_when_the_clock_is_given(tmp_path):
    v = _voice(6.0, [(1.0, 3.0)]); bed = _band_noise(6 * SR, rms=0.3)
    bp = _wav(tmp_path, "sb.wav", np.stack([bed, bed], 1)); vp = _wav(tmp_path, "sv.wav", v)
    units = _units([(1.0, 3.0, "one two three")])
    for spans, name in ((None, "plain"), (units, "span")):
        out = SP._mix(bp, [(vp, 0.0)], str(tmp_path / f"sm{name}.wav"), spans=spans)
        x, r = sf.read(out, dtype="float64"); xm = x.mean(1)
        i, j = int(1.0 * r), int(3.0 * r); a = float(np.dot(xm[i:j], v[i:j]) / np.dot(v[i:j], v[i:j]))
        got = VH.measure(a * v, xm - a * v, r, VH.spans_of(units))
        assert (got["db"] < 14.0) if spans is None else (got["db"] >= 14.0), (name, got)


def test_the_long_videos_score_lowers_a_boom_on_a_word(tmp_path):
    sr = RN.SR; v = _voice(6.0, [(0.5, 3.0)], sr=sr, rms=0.18)
    vp = _wav(tmp_path, "lv.wav", v, sr)
    plain = RN.score(6.0, "EPVH", [("pop", 1.0)], vp)
    span = [(0.5, 3.0, "one two three")]
    guarded = RN.score(6.0, "EPVH", [("pop", 1.0)], vp, spans=span)
    other = lambda m: m.mean(1) - v
    assert VH.measure(v, other(guarded), sr, VH.spans_of(span))["db"] >= 14.0
    assert _rms(other(guarded), 1.0, 1.4, sr) < _rms(other(plain), 1.0, 1.4, sr) * 10 ** (-6 / 20)


def test_a_remix_nobody_could_listen_to_says_so(monkeypatch):
    from whatifs import episode as E, voiceheard as VH, render as RN
    said = []
    def boom(*a, **k): raise RuntimeError("no reader")
    monkeypatch.setattr(VH, "check_file", boom); monkeypatch.setattr(E, "log", lambda *a: said.append(a))
    monkeypatch.setattr(RN, "score", lambda *a, **k: None); monkeypatch.setattr(RN, "write_mix", lambda *a, **k: a[1]); monkeypatch.setattr(RN, "mux", lambda *a, **k: a[2])
    cls = next(c for c in vars(E).values() if isinstance(c, type) and "remix" in vars(c))
    job = type("J", (), {"vo": type("V", (), {"duration": 1.0, "wav_path": "v.wav"})(), "ep": "E1", "events": [], "out": "o", "video": "v.mp4"})()
    cls.remix(job, -14.0)
    assert job.heard_line == "not listened to" and said and said[0][0].startswith("the finished sound was not listened to") and said[0][1] == "WARN"
