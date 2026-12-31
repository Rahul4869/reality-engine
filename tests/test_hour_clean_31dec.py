"""31 Dec 2026 (C1-7): the hour film leaves with the same clean flags as every other film. Offline."""
import subprocess
import numpy as np
import soundfile as sf
from whatifs import hourfilm as HF


def test_the_finished_hour_carries_no_tool_mark(tmp_path):
    v, a, out = str(tmp_path / "v.mp4"), str(tmp_path / "a.wav"), str(tmp_path / "hour.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=160x90:r=25:d=2", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", v], check=True, timeout=120)
    sf.write(a, (0.2 * np.sin(np.linspace(0, 2 * np.pi * 440 * 2, HF.RATE * 2)))[:, None].repeat(2, 1).astype("float32"), HF.RATE)
    assert b"x264 - core" in open(v, "rb").read()
    HF.join([{"video": v, "sound": a}], out)
    got = open(out, "rb").read()
    assert b"x264 - core" not in got and b"Lavf" not in got and b"Lavc" not in got
