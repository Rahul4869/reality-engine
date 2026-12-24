"""25 Dec 2026, THE SHOE FILM (its last squeak stood at -5 dB, true peak +0.8 dB): what shortab.master lifts after the last word never comes out louder than the words
before it, nothing is cut off at full scale while it is measured, and the FINISHED file (after the encoder) keeps SHORT_TRUE_PEAK_DB."""
import os, subprocess

import numpy as np
import soundfile as sf

from whatifs import shortab as AB, shorts2 as SH, specials as SP

R = 48000


def cells(setting):
    for k, v in (("SHORT_LUFS", "-14"), ("SHORT_TRUE_PEAK_DB", "-1"), ("SHORT_END_WITHIN_DB", "13")): setting(k, v)

def rms(x): return 20 * np.log10(float(np.sqrt(np.mean(x ** 2))) + 1e-12)


def test_a_sound_after_the_last_word_is_not_lifted_over_the_words_when_the_film_ends_in_a_hush(tmp_path, setting):
    cells(setting)
    t = np.arange(6 * R) / R; words = 0.3 * np.sin(2 * np.pi * 220 * t) * (t < 4.5)
    squeak = 0.25 * np.sin(2 * np.pi * 900 * t) * ((t > 4.8) & (t < 5.2)); hush = 0.0005 * np.sin(2 * np.pi * 110 * t)
    p = str(tmp_path / "m.wav"); sf.write(p, np.stack([words + squeak + hush] * 2, 1).astype(np.float32), R)
    out = AB.master(p, [{"start": 0.0, "end": 4.5, "text": "x"}]); y = sf.read(p)[0].mean(1)
    said, squeaked = rms(y[int(0.1 * R):int(4.4 * R)]), rms(y[int(4.9 * R):int(5.1 * R)])
    assert squeaked <= said + 0.5, (said, squeaked)
    assert -15.0 <= out["lufs"] <= -13.0 and out["peak"] <= -0.95, out


def test_the_finished_file_keeps_its_true_peak_after_the_encoder(tmp_path, setting, monkeypatch):
    cells(setting); monkeypatch.setattr(SP, "_vsize", lambda *a: (108, 192))
    clip, snd, out = (str(tmp_path / n) for n in ("c.mp4", "s.wav", "o.mp4"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=108x192:r=30:d=3", "-pix_fmt", "yuv420p", clip], check=True)
    t = np.arange(3 * R) / R; hard = np.clip(3.0 * np.sin(2 * np.pi * 2300 * t) * (1 + 0.7 * np.sin(2 * np.pi * 7 * t)) + np.random.default_rng(4).normal(0, 0.8, len(t)), -1, 1) * 0.89
    sf.write(snd, np.stack([hard] * 2, 1).astype(np.float32), R)
    ass = tmp_path / "a.ass"; ass.write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: 108\nPlayResY: 192\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize\nStyle: Default,Arial,12\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    SH._assemble([{"start": 0.0, "end": 3.0}], [clip], snd, "a.ass", ".", out, 3.0)
    peak = AB.loudness(out)[1]; assert peak <= -0.95, peak
    n = lambda kind, what: subprocess.run(["ffprobe", "-v", "error", "-select_streams", kind, "-count_packets", "-show_entries", f"stream={what}", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    assert n("v:0", "nb_read_packets") == "90" and n("a:0", "codec_name") == "aac" and not [f for f in os.listdir(tmp_path) if "peak" in f]


def test_a_file_under_its_peak_is_left_byte_for_byte(tmp_path, setting):
    cells(setting); p = str(tmp_path / "q.m4a"); w = str(tmp_path / "q.wav")
    sf.write(w, (0.1 * np.sin(2 * np.pi * 220 * np.arange(2 * R) / R)).astype(np.float32), R)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", w, "-c:a", "aac", p], check=True); was = open(p, "rb").read()
    AB.under_peak(p, w, 2.0); assert open(p, "rb").read() == was
