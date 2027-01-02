import os, pytest
from tests.test_v12_motion import *
def test_diag(ladder, monkeypatch, tmp_path):
    for small in (True, False):
        monkeypatch.setattr(RN, "SMALL", small)
        seg = RN.clip_segment(MD.fake_clip(str(tmp_path / f"c{small}.mp4"), 640, 360, "c", 2), str(tmp_path / f"h{small}.mp4"), 6 * RN.fps())
        fr, d = MOT._read(seg, MOT.REGION)
        print("DIAG", small, core.S("MOVING_CHANGE_MIN", float), d, [(c, round(x, 2)) for c, x, l in MOT._tiles(fr, 0.0, 6.0, MOT.GAP_LONG)])
