"""A scene of our own movement keeps the colours of its painting: red, skin and blue, read as every player reads them."""
import shutil
import subprocess

import numpy as np
import pytest

from whatifs import ownmove as OM, truecolour as TC, wholedraw as WD

PATCHES = {"red": (30, 40, 200), "skin": (150, 180, 225), "blue": (170, 90, 40)}      # blue, green, red


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="no ffmpeg")
def test_a_drawn_red_skin_and_blue_are_read_back_as_they_were_painted(tmp_path):
    w, h = 384, 192; pic = np.zeros((h, w, 3), np.uint8)
    for i, c in enumerate(PATCHES.values()): pic[:, i * 128:(i + 1) * 128] = c
    draw = object.__new__(WD.Drawing); draw.W, draw.H, draw.FP, draw.frame = w, h, 24, lambda *_a: pic
    raw, last = str(tmp_path / "raw.mp4"), str(tmp_path / "last.mp4"); draw.scene([{"at": 0}], 6, raw)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-an", "-c:v", "libx264", "-crf", OM.CRF, "-pix_fmt", "yuv420p", *TC.TAGS, last], check=True)      # the drawing's last coding (ownmove)
    for f in (raw, last):
        says = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_space", "-of", "csv=p=0", f], capture_output=True, text=True, check=True).stdout.strip(); assert says == "bt709", (f, says)
        got = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv:flags=bicubic+accurate_rnd+full_chroma_int", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
        seen = np.frombuffer(got, np.uint8).reshape(h, w, 3).astype(int)
        for i, (name, c) in enumerate(PATCHES.items()): assert np.abs(seen[h // 2, i * 128 + 64] - np.array(c)).max() <= 3, (f, name, seen[h // 2, i * 128 + 64], c)
