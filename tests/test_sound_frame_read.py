"""SOUND S4 (13 Dec 2026, the desk's ruling): a frame of a made file read short (a busy machine: test_onepr_g's name-mark test once read the badge
at 0% under load) or with a failed ffmpeg exit is read again; still bad, the check that asked fails with the plain words "the frame at X s could not
be read" - never None, never 0% words, whether the reading wants words or wants none."""
import subprocess

import numpy as np
import pytest

from whatifs import contract as CON, shortab as AB

REAL = subprocess.run
W, H = 160, 90


def _clip(tmp_path):
    p = str(tmp_path / "c.mkv")
    REAL(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:d=2:r=10", "-c:v", "ffv1", p], check=True, timeout=120)
    return p


def _bad_reads(monkeypatch, path, n, rc=0, full=False):
    seen = []
    def run(cmd, *a, **k):
        if isinstance(cmd, list) and path in cmd and "-frames:v" in cmd and len(seen) < n:
            seen.append(cmd); return subprocess.CompletedProcess(cmd, rc, b"\0" * (W * H * 3 if full else 100), b"")
        return REAL(cmd, *a, **k)
    monkeypatch.setattr(AB.subprocess, "run", run); monkeypatch.setattr(AB, "FRAME_WAIT_S", 0.0, raising=False)
    return seen


@pytest.mark.parametrize("rc,full", [(0, False), (1, True)])
def test_one_bad_read_then_a_good_one_gives_the_normal_reading(tmp_path, monkeypatch, rc, full):
    p = _clip(tmp_path); good = AB._frame(p, 1.0, W, H)
    seen = _bad_reads(monkeypatch, p, 1, rc, full)
    assert np.array_equal(AB._frame(p, 1.0, W, H), good) and len(seen) == 1


def test_three_short_reads_fail_the_check_that_wants_words_with_the_plain_line(tmp_path, monkeypatch):
    p = _clip(tmp_path); f = {"path": p, "plan": {"top_s": 2.0}, "units": []}
    monkeypatch.setattr(CON, "_caption_font", lambda ctx: None); monkeypatch.setattr(CON, "_ab_file", lambda ctx: (f, None))
    seen = _bad_reads(monkeypatch, p, 99)
    st, ev = CON.p_short_type({})
    assert st == CON.FAIL and ev.startswith("could not measure: the frame at 1 s could not be read") and "%" not in ev, ev
    assert len(seen) == AB.FRAME_TRIES == 3


def test_three_short_reads_never_read_as_no_words_for_a_reading_that_wants_none(tmp_path, monkeypatch):
    p = _clip(tmp_path)
    assert AB.text_height(None, 0, H) == 0                                         # what a failed read used to give: "no words there"
    seen = _bad_reads(monkeypatch, p, 99)
    with pytest.raises(RuntimeError, match=r"the frame at 1\.5 s could not be read"): AB.text_height(AB._frame(p, 1.5, W, H), 0, H)
    assert len(seen) == AB.FRAME_TRIES
