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
