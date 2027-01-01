"""1 Jan 2027 (AG4): no hole of silence, Short cover uses strongest spoken line, SOUND_NEW_ON note updated.
Offline, made-up sounds and invented lines only."""
import inspect
import numpy as np
import pytest
import soundfile as sf
from PIL import Image, ImageChops, ImageDraw

from whatifs import clickrules as CK, comiccheck as CC, comicfilm as CF, core, scenecut as SC, stagesound as SO, storysound as SS

R = 48000


def _tone(secs, db=-14.0, f=220.0, sr=R):
    t = np.arange(int(round(secs * sr)), dtype=np.float64) / sr
    amp = 10.0 ** (db / 20.0) * np.sqrt(2.0)
    return amp * np.sin(2.0 * np.pi * f * t)


def _place_noise(secs, seed=7, sr=R):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(int(round(secs * sr))).astype(np.float64)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12) * 0.1


def _rms_db(x):
    return 20.0 * np.log10(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-12)


# ------------------------------------------------------------------ Piece 1: holes & filling
def test_holes_finds_long_quiet_stretches_and_ignores_short_pause():
    # Loudness -14 dB: threshold is -34 dB.
    # 0.0-2.0s loud (-14), 2.0-4.6s hole (-41, 2.6s), 4.6-6.6s loud (-14),
    # 6.6-7.7s short pause (-41, 1.1s), 7.7-9.7s loud (-14), 9.7-11.4s hole (-40, 1.7s), 11.4-13.0s loud (-14).
    x = np.concatenate([
        _tone(2.0, -14.0), _tone(2.6, -41.0), _tone(2.0, -14.0),
        _tone(1.1, -41.0), _tone(2.0, -14.0), _tone(1.7, -40.0), _tone(1.6, -14.0),
    ])
    found = CC.holes(x, R, -14.0)
    assert len(found) == 2, found
    assert abs(found[0][0] - 2.0) <= 0.15 and abs(found[0][1] - 2.6) <= 0.15
    assert abs(found[1][0] - 9.7) <= 0.15 and abs(found[1][1] - 1.7) <= 0.15


def test_fill_holes_fills_2_6s_hole_and_leaves_every_other_sample_untouched(tmp_path, monkeypatch):
    monkeypatch.setattr(SS, "room", lambda words, n, rng: _place_noise(n / SS._SR, seed=3)[:n])
    monkeypatch.setattr(SO, "_recorded", lambda word, room_set="": ("forest", 0.0, False))
    monkeypatch.setattr(SO, "_room", lambda r: "forest")
    x = np.concatenate([_tone(2.0, -14.0), _tone(2.6, -41.0), _tone(2.0, -14.0)])
    p = str(tmp_path / "mix.wav")
    sf.write(p, x, R, subtype="DOUBLE")
    rows = [{"kind": "scene", "place": "forest", "set": ""}]
    spans = [(0, int(6.6 * 25))]
    filled = CC.fill_holes(p, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, loud=-14.0, seed="t1")
    y, _ = sf.read(p, dtype="float64")
    assert len(filled) == 1 and abs(filled[0][1] - 2.6) <= 0.15
    # Samples outside the hole are bit-for-bit identical.
    assert np.array_equal(y[:int(1.9 * R)], x[:int(1.9 * R)])
    assert np.array_equal(y[int(4.7 * R):], x[int(4.7 * R):])
    # Middle of the hole is filled near -27 dB (13 dB under -14 dB).
    mid_db = _rms_db(y[int(2.4 * R):int(4.2 * R)])
    assert -30.5 <= mid_db <= -23.5, mid_db
    # Joins fade smoothly from original level at edges.
    assert abs(y[int(2.0 * R)] - x[int(2.0 * R)]) < 0.02
    assert not CC.holes(y, R, -14.0)


def test_ordered_silence_and_pre_hit_silence_stay_untouched(tmp_path, monkeypatch):
    monkeypatch.setattr(SS, "room", lambda words, n, rng: _place_noise(n / SS._SR, seed=4)[:n])
    monkeypatch.setattr(SO, "_recorded", lambda word, room_set="": ("forest", 0.0, False))
    monkeypatch.setattr(SO, "_room", lambda r: "forest")
    x = np.concatenate([_tone(2.0, -14.0), _tone(2.2, -55.0), _tone(2.0, -14.0), _tone(1.8, -55.0), _tone(2.0, -14.0)])
    p = str(tmp_path / "ord.wav")
    sf.write(p, x, R, subtype="DOUBLE")
    rows = [{"kind": "scene", "place": "forest", "set": ""}]
    spans = [(0, int(10.0 * 25))]
    filled = CC.fill_holes(p, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, quiet=[(2.0, 4.2), (6.2, 8.0)], loud=-14.0, seed="t2")
    y, _ = sf.read(p, dtype="float64")
    assert filled == []
    assert np.array_equal(y, x)


def test_missing_place_recording_falls_back_to_last_place_and_words_stay_unboosted(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(SS, "room", lambda words, n, rng: seen.append(words) or _place_noise(n / SS._SR, seed=5)[:n])
    monkeypatch.setattr(SO, "_recorded", lambda word, room_set="": ("", 0.0, False) if word == "empty" else ("harbour", 0.0, False))
    monkeypatch.setattr(SO, "_room", lambda r: r.get("place", ""))
    x = np.concatenate([_tone(1.5, -14.0), _tone(2.4, -45.0), _tone(1.5, -14.0)])
    p = str(tmp_path / "fb.wav")
    sf.write(p, x, R, subtype="DOUBLE")
    rows = [{"kind": "scene", "place": "harbour", "set": ""}, {"kind": "scene", "place": "empty", "set": ""}]
    spans = [(0, int(1.5 * 25)), (int(1.5 * 25), int(5.4 * 25))]
    units = [{"line": 0, "start": 2.2, "end": 2.9, "words": [{"w": "hello", "s": 2.2, "e": 2.9}]}]
    filled = CC.fill_holes(p, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, units=units, loud=-14.0, seed="t3")
    y, _ = sf.read(p, dtype="float64")
    assert len(filled) == 1
    assert seen == ["harbour"]
    # Spoken word slice inside the hole must not get louder than before.
    assert np.array_equal(y[int(2.2 * R):int(2.9 * R)], x[int(2.2 * R):int(2.9 * R)])


def test_fill_holes_is_called_in_comicfilm_and_scenecut_and_check_notes_soft():
    cf_src = inspect.getsource(CF.sound)
    sc_src = inspect.getsource(SC._finish)
    cc_src = inspect.getsource(CC.code_faults)
    assert "fill_holes(" in cf_src
    assert "fill_holes(" in sc_src
    assert "holes(" in cc_src and "quiet hole:" in cc_src and "soft" in cc_src


def test_code_faults_reports_remaining_hole_as_soft_note(tmp_path, monkeypatch):
    from whatifs import qc as QC, setjudge as SJ
    wav = str(tmp_path / "film.wav")
    x = np.concatenate([_tone(2.0, -14.0), _tone(2.2, -41.0), _tone(2.0, -14.0)])
    sf.write(wav, x, R, subtype="PCM_16")
    monkeypatch.setattr(QC, "check_video", lambda path, secs: (True, {
        "duration": (True, 6.2), "has_video": (True, CC.SIZE), "no_long_black": (True, 0),
        "has_audio": (True, True), "loudness": (True, -14.0), "true_peak": (True, -1.5),
    }))
    monkeypatch.setattr(SJ, "bars", lambda path: 0)
    monkeypatch.setattr(CC, "silences", lambda path: [])
    monkeypatch.setattr(CC, "frames", lambda path: {"changes": [1.0, 2.0, 3.0, 4.0], "runs": []})
    rec = {"id": "TST01", "seconds": 6.2, "drawer": "painted", "painted": {}, "rows": [], "clock": {"words": [], "lines": []}, "quiet": []}
    faults, meta = CC.code_faults(wav, rec)
    assert not any("quiet hole" in f[0] for f in faults)
    assert any("quiet hole:" in s for s in meta.get("soft", [])), meta


# ------------------------------------------------------------------ Piece 2: Short cover spoken line
def _unit(line, who, text, start, end):
    return {"line": line, "who": who, "text": text, "start": start, "end": end, "words": [{"w": w, "s": start, "e": end} for w in text.split()]}


def test_spoken_cover_prefers_hero_first_half_command_and_skips_last_line_and_name():
    said = [
        _unit(0, "narrator", "The room went very cold that afternoon.", 0.0, 2.0),
        _unit(1, "other", "Sam", 2.0, 2.4),
        _unit(2, "hero", "Sit.", 2.5, 3.0),
        _unit(3, "other", "Do not move.", 6.0, 7.0),
        _unit(4, "hero", "Stop!", 9.0, 10.0),  # last spoken line: MUST be excluded
    ]
    assert SC.spoken_cover(said, hero=("hero",), names=("Sam",)) == "Sit."


def test_spoken_cover_excludes_last_line_even_when_it_is_the_only_short_line():
    said = [
        _unit(0, "narrator", "Every single person in that hall kept looking at the door.", 0.0, 4.0),
        _unit(1, "hero", "Run!", 4.2, 5.0),
    ]
    assert SC.spoken_cover(said, hero=("hero",)) == ""


def test_spoken_cover_never_uses_a_name_alone():
    said = [
        _unit(0, "hero", "Mina", 0.2, 0.7),
        _unit(1, "other", "The lantern flickered once and then went right out.", 1.0, 4.0),
    ]
    assert SC.spoken_cover(said, hero=("hero",), names=("Mina",)) == ""


def test_cover_without_short_line_is_byte_identical_to_title_cover(tmp_path):
    frame = str(tmp_path / "f.png")
    Image.new("RGB", (1080, 1920), (40, 80, 110)).save(frame)
    long_said = [
        _unit(0, "narrator", "Nobody in that village knew why the clock stopped.", 0.0, 3.0),
        _unit(1, "hero", "No!", 3.2, 3.8),  # last line -> ignored
    ]
    a = str(tmp_path / "old.jpg")
    b = str(tmp_path / "new.jpg")
    SC.cover(frame, "What if a clock stopped?", a)
    SC.cover(frame, "What if a clock stopped?", b, said=long_said, hero=("hero",))
    assert open(a, "rb").read() == open(b, "rb").read()


def test_cover_draws_spoken_line_in_quotes_lowercase_with_yellow_keyword_and_avoids_eyes(tmp_path):
    frame = str(tmp_path / "f.png")
    Image.new("RGB", (1080, 1920), (40, 80, 110)).save(frame)
    said = [
        _unit(0, "hero", "Could you not?", 0.2, 1.4),
        _unit(1, "other", "He stood in the doorway holding the old brass key.", 1.6, 4.5),
    ]
    # Place known eyes low inside the default caption zone so the cover must move away.
    eyes = [(0.5, [300, 1380, 780, 1600])]
    out = str(tmp_path / "spoken.jpg")
    SC.cover(frame, "What if a key fell?", out, said=said, hero=("hero",), eyes=eyes)
    im = Image.open(out).convert("RGB")
    base = Image.new("RGB", (1080, 1920), im.getpixel((5, 5)))
    diff = ImageChops.difference(im, base).point(lambda v: 255 if v > 40 else 0).getbbox()
    assert diff is not None
    assert not CK.upright_faults((1080, 1920), [("the words", diff)])
    # Text box must not cover the eye box.
    eye = eyes[0][1]
    overlaps = min(diff[2], eye[2]) > max(diff[0], eye[0]) and min(diff[3], eye[3]) > max(diff[1], eye[1])
    assert not overlaps, (diff, eye)
    # Must contain both yellow key word pixels and white non-key pixels.
    arr = np.asarray(im)
    yellow = (arr[..., 0] > 220) & (arr[..., 1] > 180) & (arr[..., 2] < 100)
    white = (arr[..., 0] > 230) & (arr[..., 1] > 230) & (arr[..., 2] > 230)
    assert yellow.sum() > 200 and white.sum() > 200


def test_scenecut_finish_passes_said_and_eyes_to_cover():
    src = inspect.getsource(SC._finish)
    assert "said=said" in src and "eyes=" in src


# ------------------------------------------------------------------ Piece 3: SOUND_NEW_ON text
def test_sound_new_on_settled_text_and_value_false():
    val, text = core.DEFAULTS["SOUND_NEW_ON"]
    assert val == "FALSE"
    assert "heard again on 8 January" not in text
    assert "1 January 2027" in text
    assert "two listeners" in text and "two rounds" in text
    assert "rings like metal" in text and "stays FALSE" in text


# ------------------------------------------------------------------ AG5 tests
def test_short_hole_threshold_0_8s_and_long_stays_1_5s(tmp_path, monkeypatch):
    monkeypatch.setattr(SS, "room", lambda words, n, rng: _place_noise(n / SS._SR, seed=11)[:n])
    monkeypatch.setattr(SO, "_recorded", lambda word, room_set="": ("forest", 0.0, False))
    monkeypatch.setattr(SO, "_room", lambda r: "forest")
    x = np.concatenate([_tone(1.5, -14.0), _tone(1.0, -42.0), _tone(1.5, -14.0)])
    assert CC.holes(x, R, -14.0) == []
    found = CC.holes(x, R, -14.0, least_s=0.8)
    assert len(found) == 1 and abs(found[0][1] - 1.0) <= 0.15
    p_long = str(tmp_path / "long.wav"); p_short = str(tmp_path / "short.wav")
    sf.write(p_long, x, R, subtype="DOUBLE"); sf.write(p_short, x, R, subtype="DOUBLE")
    rows = [{"kind": "scene", "place": "forest", "set": ""}]; spans = [(0, int(4.0 * 25))]
    assert CC.fill_holes(p_long, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, loud=-14.0, seed="l") == []
    assert len(CC.fill_holes(p_short, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, loud=-14.0, seed="s", least_s=CC.SHORT_HOLE_S)) == 1
    assert "least_s=CC.SHORT_HOLE_S" in inspect.getsource(SC._finish)


@pytest.mark.parametrize("phrase", [
    "Then there was silence.",
    "The hall went quiet.",
    "No sound came from inside.",
    "Not a sound moved the air.",
    "He walked without a sound.",
])
def test_announced_silence_stays_untouched(tmp_path, monkeypatch, phrase):
    monkeypatch.setattr(SS, "room", lambda words, n, rng: _place_noise(n / SS._SR, seed=13)[:n])
    monkeypatch.setattr(SO, "_recorded", lambda word, room_set="": ("forest", 0.0, False))
    monkeypatch.setattr(SO, "_room", lambda r: "forest")
    x = np.concatenate([_tone(2.0, -14.0), _tone(1.8, -44.0), _tone(1.5, -14.0)])
    p = str(tmp_path / "ann.wav"); sf.write(p, x, R, subtype="DOUBLE")
    rows = [{"kind": "scene", "place": "forest", "set": ""}]; spans = [(0, int(5.3 * 25))]
    units = [_unit(0, "narrator", phrase, 0.2, 1.95)]
    filled = CC.fill_holes(p, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, units=units, loud=-14.0, seed="ann", least_s=0.8)
    y, _ = sf.read(p, dtype="float64")
    assert filled == []
    assert np.array_equal(y, x)


def test_spoken_cover_prefers_line_near_cover_second_else_falls_back():
    said = [
        _unit(0, "hero", "Stop!", 0.2, 0.8),
        _unit(1, "other", "Not here.", 6.0, 6.8),
        _unit(2, "narrator", "And the door closed behind them both without another word.", 8.0, 10.0),
    ]
    assert SC.spoken_cover(said, hero=("hero",), at=6.4) == "Not here."
    assert SC.spoken_cover(said, hero=("hero",), at=9.5) == "Stop!"
    assert "at=mid" in inspect.getsource(SC._finish)


def _phone_db(x, sr=R):
    n = len(x); f = np.fft.rfftfreq(n, 1.0 / sr)
    g = 1.0 / np.sqrt(1.0 + (250.0 / np.maximum(f, 1e-6)) ** 4)
    hp = np.fft.irfft(np.fft.rfft(x) * g, n)
    return _rms_db(hp)


def test_fill_holes_adjusts_phone_band_into_14_to_22_under_loudness_capped_at_6db(tmp_path, monkeypatch):
    # Case A: sub-heavy rumble (90 Hz + tiny 600 Hz air) -> phone band too quiet, raised at most 6 dB
    t = np.arange(int(3.0 * R), dtype=np.float64) / R
    low_heavy = np.sin(2.0 * np.pi * 90.0 * t) + 0.08 * np.sin(2.0 * np.pi * 600.0 * t)
    monkeypatch.setattr(SS, "room", lambda words, n, rng: low_heavy[:n].copy())
    monkeypatch.setattr(SO, "_recorded", lambda word, room_set="": ("cave", 0.0, False))
    monkeypatch.setattr(SO, "_room", lambda r: "cave")
    x = np.concatenate([_tone(1.5, -14.0), _tone(2.0, -55.0), _tone(1.5, -14.0)])
    p_low = str(tmp_path / "low.wav"); sf.write(p_low, x, R, subtype="DOUBLE")
    rows = [{"kind": "scene", "place": "cave", "set": ""}]; spans = [(0, int(5.0 * 25))]
    CC.fill_holes(p_low, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, loud=-14.0, seed="pl")
    y_low, _ = sf.read(p_low, dtype="float64")
    # Unadjusted interior fill at -27 dB with 0.08 ratio has phone band well under -36 dB (-22 below -14).
    # With +6 dB cap, phone band must rise relative to unadjusted low_heavy scaled to -27 dB.
    raw_ref = low_heavy[:int(1.6 * R)]
    raw_ref = raw_ref / (np.sqrt(np.mean(raw_ref ** 2)) + 1e-12) * 10.0 ** (-27.0 / 20.0)
    got_db = _phone_db(y_low[int(1.8 * R):int(3.2 * R)])
    ref_db = _phone_db(raw_ref[:int(1.4 * R)])
    assert got_db > ref_db + 3.0 and got_db <= ref_db + 6.5, (got_db, ref_db)

    # Case B: moderately quiet phone band (150 Hz + 600 Hz) lands squarely inside [-36, -28] dB (22 to 14 under -14)
    mid_mix = np.sin(2.0 * np.pi * 150.0 * t) + 0.35 * np.sin(2.0 * np.pi * 600.0 * t)
    monkeypatch.setattr(SS, "room", lambda words, n, rng: mid_mix[:n].copy())
    p_ok = str(tmp_path / "ok.wav"); sf.write(p_ok, x, R, subtype="DOUBLE")
    CC.fill_holes(p_ok, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, loud=-14.0, seed="po")
    y_ok, _ = sf.read(p_ok, dtype="float64")
    ok_db = _phone_db(y_ok[int(1.8 * R):int(3.2 * R)])
    assert -36.5 <= ok_db <= -27.5, ok_db

    # Case C: bright high tone (> -28 dB phone band at -27 dB fill) gets pulled down into [-36, -28] dB
    bright = np.sin(2.0 * np.pi * 1200.0 * t)
    monkeypatch.setattr(SS, "room", lambda words, n, rng: bright[:n].copy())
    p_hi = str(tmp_path / "hi.wav"); sf.write(p_hi, x, R, subtype="DOUBLE")
    CC.fill_holes(p_hi, {"rows": rows}, {"words": [], "lines": []}, rows=rows, spans=spans, loud=-14.0, seed="ph")
    y_hi, _ = sf.read(p_hi, dtype="float64")
    hi_db = _phone_db(y_hi[int(1.8 * R):int(3.2 * R)])
    assert -36.5 <= hi_db <= -27.5, hi_db


def test_end_fade_and_end_bed_ringing_tone_and_word_at_end(tmp_path, monkeypatch):
    # Deterministic, flat place recording (distinct frequency so we can verify the last 0.1 s holds only it).
    t_pl = np.arange(int(10.0 * SS._SR), dtype=np.float64) / SS._SR
    place_sig = 0.05 * np.sin(2.0 * np.pi * 880.0 * t_pl)
    monkeypatch.setattr(SS, "room", lambda words, n, rng: place_sig[:n].copy())
    monkeypatch.setattr(SO, "_recorded", lambda word, room_set="": ("forest", 0.0, False))
    monkeypatch.setattr(SO, "_room", lambda r: "forest")
    monkeypatch.setattr(SC, "_ordered_hush", lambda script, voice, p: False)

    # Case 1: ringing 220 Hz tone to the last sample, last word ends 1.0 s before end.
    dur = 4.0
    x = _tone(dur, -14.0, f=220.0)
    p1 = str(tmp_path / "ring.wav")
    sf.write(p1, x, R, subtype="DOUBLE")
    said = [_unit(0, "hero", "Wait here.", 0.5, 3.0)]
    script = {"rows": [{"kind": "scene", "place": "forest", "set": ""}]}
    p_meta = {"s": 0}
    assert SC.end_fade(p1, said, script, {"clock": {}}, p_meta) is True
    y_fade, _ = sf.read(p1, dtype="float64")
    # Every sample before the last 0.35 s is bit-for-bit unchanged by the fade.
    cut = len(x) - int(round(0.35 * R))
    assert np.array_equal(y_fade[:cut], x[:cut])
    # Now end_bed lays the place recording on top of the faded tail.
    assert SC.end_bed(p1, said, script, {"clock": {}}, p_meta, seed="ef", faded=True) == ""
    y_final, _ = sf.read(p1, dtype="float64")
    tail = y_final[-int(round(0.1 * R)):]
    tail_mono = tail if tail.ndim == 1 else tail.mean(axis=1)
    # In the last 0.1 s, energy at 220 Hz (ringing tone) is gone and energy at 880 Hz (place recording) stands.
    spec = np.abs(np.fft.rfft(tail_mono))
    freqs = np.fft.rfftfreq(len(tail_mono), 1.0 / R)
    e_220 = float(spec[np.argmin(np.abs(freqs - 220.0))])
    e_880 = float(spec[np.argmin(np.abs(freqs - 880.0))])
    assert e_220 < 1e-4 and e_880 > 0.1, (e_220, e_880)

    # Case 2: a word spoken into the last 0.1 s -> file unchanged.
    p2 = str(tmp_path / "late_word.wav")
    sf.write(p2, x, R, subtype="DOUBLE")
    raw_before = open(p2, "rb").read()
    said_late = [_unit(0, "hero", "Wait here.", 0.5, 3.95)]
    assert SC.end_fade(p2, said_late, script, {"clock": {}}, p_meta) is False
    assert SC.end_bed(p2, said_late, script, {"clock": {}}, p_meta, seed="ef", faded=False) == ""
    assert open(p2, "rb").read() == raw_before

    # Case 3: ordered hush -> file unchanged.
    monkeypatch.setattr(SC, "_ordered_hush", lambda script, voice, p: True)
    p3 = str(tmp_path / "hush.wav")
    sf.write(p3, x, R, subtype="DOUBLE")
    raw_hush = open(p3, "rb").read()
    assert SC.end_fade(p3, said, script, {"clock": {}}, p_meta) is False
    assert open(p3, "rb").read() == raw_hush

    # Wiring check: end_fade is called right before end_bed in scenecut._finish.
    src = inspect.getsource(SC._finish)
    assert "end_fade(" in src and src.index("end_fade(") < src.index("end_bed(")
