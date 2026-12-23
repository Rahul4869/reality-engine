"""NO FILM OF OURS FLASHES (the last rows, order 4 a, 23 Dec 2026). The old check averaged the WHOLE picture and read long videos only: lightning over a quarter of a dark picture passed, and a
Short was never measured. Now the AREA is measured (showfx.photosensitivity), a Short that flashes is joined again once from its paid clips with the flashes damped (Rs 0), and one that still
flashes is held. A storm with one or two strokes, a moving picture and ordinary cuts are left alone. Offline."""
import inspect
import os
import subprocess

import cv2
import numpy as np
import pytest

from whatifs import qc as QC, showfx as SFX, shorts2 as SH, specials as SP

W, H, FPS = 270, 480, 30


def film(path, frames, sound=False):
    raw = str(path) + ".raw.mp4"; w = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    for f in frames: w.write(f)
    w.release(); snd = ["-f", "lavfi", "-i", f"sine=frequency=220:duration={len(frames) / FPS}"] if sound else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, *snd, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-shortest", str(path)], check=True); return str(path)


def storm(strokes, share=0.28, secs=3.0, light=125):
    """A dark sky; at each stroke (seconds) the top `share` of the picture is lit for three frames."""
    rng = np.random.default_rng(1); base = np.full((H, W, 3), 45, np.uint8); base[H // 2:] = 28; out = []
    for i in range(int(secs * FPS)):
        f = base.copy(); on = any(0 <= i - int(s * FPS) < 3 for s in strokes)
        if on: f[:int(H * share)] = light
        for x, y in rng.integers(0, (W - 2, H - 12), (150, 2)): f[y:y + 12, x] = 120           # rain
        out.append(f)
    return out


def codes(p): return [c for c, _d, _t in SFX.photosensitivity(p)]


def test_lightning_over_a_quarter_of_a_dark_picture_is_a_flash(tmp_path):
    p = film(tmp_path / "s.mp4", storm([1.0, 1.25, 1.5, 1.75])); assert codes(p) == ["photosensitive_flash"]
    code, said, at = SFX.photosensitivity(p)[0]; assert "of the picture" in said and 0.9 <= at <= 1.9


@pytest.mark.parametrize("name,frames", [
    ("one stroke", lambda: storm([1.0])), ("a stroke a second", lambda: storm([0.4, 1.4, 2.4])), ("a small window", lambda: storm([1.0, 1.25, 1.5, 1.75], share=0.10)),
    ("a pan over stripes", lambda: [np.roll(np.repeat(np.tile(np.repeat([20, 230], 30), 9)[None, :W, None], H, 0).repeat(3, 2).astype(np.uint8), i * 12, 1) for i in range(75)]),
    ("cuts every second", lambda: [np.full((H, W, 3), 200 if (i // FPS) % 2 else 30, np.uint8) for i in range(90)])])
def test_an_ordinary_film_is_no_false_alarm(tmp_path, name, frames):
    assert codes(film(tmp_path / "ok.mp4", frames())) == [], name


def made_of(tmp_path, frames, monkeypatch):
    monkeypatch.setattr(SP, "_vsize", lambda: (W, H)); clip = film(tmp_path / "clip.mp4", frames); snd = str(tmp_path / "s.wav"); total = len(frames) / FPS
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=220:duration={total}", snd], check=True)
    ass = tmp_path / "c.ass"; ass.write_text("[Script Info]\nPlayResX: 270\nPlayResY: 480\n\n[V4+ Styles]\n\n[Events]\n"); pl = {"shots": [{"sec": total, "seconds": total, "buy": total}]}
    monkeypatch.setattr(SH, "_frames", lambda s: len(frames)); monkeypatch.setattr(SH, "slow_of", lambda s: 1.0)
    parts = {"clips": [clip], "snd": snd, "ass": str(ass), "fd": str(tmp_path), "total": total}; out = str(tmp_path / "short.mp4")
    SH._assemble(pl["shots"], [clip], snd, str(ass), str(tmp_path), out, total); return {"path": out, "parts": parts}, pl


def test_a_short_that_flashes_is_joined_again_once_without_them(tmp_path, monkeypatch):
    made, pl = made_of(tmp_path, storm([1.0, 1.25, 1.5, 1.75]), monkeypatch); assert codes(made["path"]); before = SFX.cv2.VideoCapture(made["path"]).get(7)
    assert SH._calm(made, pl, "SHLR4") == [] and codes(made["path"]) == [] and SFX.cv2.VideoCapture(made["path"]).get(7) == before
    got = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", made["path"]], capture_output=True, text=True).stdout; assert "audio" in got
    SH.regrade(made, pl["shots"]); assert codes(made["path"]) == []                    # the look bar's free grade joins it again: still without them


def test_a_calm_short_is_not_touched_and_one_that_still_flashes_is_held(tmp_path, monkeypatch):
    made, pl = made_of(tmp_path, storm([1.0]), monkeypatch); at = os.stat(made["path"]).st_mtime_ns; assert SH._calm(made, pl, "SHLR5") == [] and os.stat(made["path"]).st_mtime_ns == at
    monkeypatch.setattr(SFX, "photosensitivity", lambda p, **k: [("photosensitive_flash", "more than 3 flashes in one second near 1.0s", 1.0)])
    bad = SH._calm(made, pl, "SHLR5"); assert [f for f, _e in bad] == ["short_flash"] and "near 1.0s" in bad[0][1]


def test_the_switch_and_the_live_callers(setting, tmp_path, monkeypatch):
    setting("PHOTOSENSITIVITY_QC_ON", "FALSE"); monkeypatch.setattr(SFX, "photosensitivity", lambda *a, **k: 1 / 0); assert SH._calm({"path": "x.mp4"}, {}, "SHLR6") == []
    assert "_calm(made, pl, ep)" in inspect.getsource(SH.run) and "photosensitivity(c[" in inspect.getsource(QC.full_check) and "short_flash" in inspect.getsource(SP)
