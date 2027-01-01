"""Job 122: what a viewer meets in the finished files of a painted long film and its Shorts, each fault a test of its own. Offline, no key, no money."""
import os, subprocess

import numpy as np


def _clip(path, colour, secs, sound=False):
    """A small clip of one colour at 30 frames a second (with a quiet sound when asked)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=30:d={secs}"]
    if sound: cmd += ["-f", "lavfi", "-i", f"sine=f=220:r=24000:d={secs}", "-c:a", "aac", "-shortest"]
    subprocess.run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-frames:v", str(round(secs * 30)), str(path)], check=True, timeout=120)
    return str(path)


def _last_frames(path, n=3):
    """The last n frames of a file, as RGB arrays."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=32:18", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 18, 32, 3)[-n:]


# 1. The long film: a bad second's cover that reaches the film's end covers its last frames too (the walk saw the old painting come back in the last 0.07 s)
def test_a_cover_over_the_last_shot_holds_to_the_last_frame(tmp_path):
    from whatifs import badsecond as BS
    base = _clip(tmp_path / "film.mp4", "red", 2.0, sound=True)      # 60 frames: the film runs two frames past its last shot (89.767 s of shots, 89.833 s of file)
    cover = _clip(tmp_path / "cover.mp4", "blue", 1.9)
    out = tmp_path / "out.mp4"; import shutil; shutil.copyfile(base, out)
    BS.compose(base, str(out), [{"a": 0.0, "b": 58 / 30, "clip": cover}])
    last = _last_frames(out).astype(int)
    assert (last[..., 2] > last[..., 0] + 60).all(), "the old picture comes back in the last frames"
