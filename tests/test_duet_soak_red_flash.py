"""DUET job 7 (the soak): the red-flash guard on a still red picture.
Rehearsal EP202612111531 on ec6203f: the long video was held at the final check, "red_flash: large-area red flashing near 12.5s". Its
master shows ONE still red picture under a slow pulse: the red-dominant share drifts 0.24 - 0.30 around the 25 % line (luminance 45 - 50,
no flash), and every small crossing of the line was counted as a flash. A flash is a real change: the luminance guard asks 10 % of full
scale for each change; the red guard now asks the red share to move 10 % of the frame across its 25 % line."""
import numpy as np
import cv2
from whatifs import showfx as SFX


def _video(tmp_path, cols, name):
    """A 64x36 film at 30 fps whose frame k has its first cols[k] columns saturated red (the share of the frame = cols / 64), the rest dark."""
    p = str(tmp_path / name); w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"mp4v"), 30, (64, 36))
    for c in cols:
        f = np.full((36, 64, 3), 20, np.uint8); f[:, :c] = (0, 0, 230); w.write(f)
    w.release(); return p


def test_a_still_red_picture_whose_share_drifts_round_the_line_is_not_a_red_flash(tmp_path):
    drift = [15, 16, 17, 18, 19, 18, 17, 16]                                    # 0.23 - 0.30 of the frame red, as the rehearsal's master
    cols = (drift * 12)[:90]
    assert [c for c, _, _ in SFX.photosensitivity(_video(tmp_path, cols, "drift.mp4"))] == []


def test_a_large_red_area_that_really_alternates_is_still_a_red_flash(tmp_path):
    cols = [58 if (k // 3) % 2 else 14 for k in range(90)]                     # 0.91 against 0.22 of the frame, every 3 frames
    assert "red_flash" in [c for c, _, _ in SFX.photosensitivity(_video(tmp_path, cols, "flash.mp4"))]
    cols = [26 if (k // 3) % 2 else 0 for k in range(90)]                      # 0.41 against nothing: a flash just over the line
    assert "red_flash" in [c for c, _, _ in SFX.photosensitivity(_video(tmp_path, cols, "small.mp4"))]
