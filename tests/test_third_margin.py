"""THIRD PR (the desk's ruling (b), 12 Dec 2026): frame 1's PICTURE is made once more in clear light under SHORT_FIRST_LUMA_MIN + SEAT.FIRST_MARGIN,
not only under the floor. The finished file's frame 1 comes out up to 1.4 grey darker than its picture (456 Shorts rendered offline, measured), and a
picture at 70.4 gave a file at 69.6 that the short_first gate held AFTER its clips were paid (rehearsal EP202612121523)."""
import os

import cv2
import numpy as np

from tests.test_pr14_short_pictures import film, on
from whatifs import media as MD
from whatifs import shorts2 as SH
from whatifs.org import shortseat as SEAT


def _striped(h, w, luma):
    """A picture whose mean grey is `luma` and whose spread (30) is over SHORT_FIRST_CONTRAST_MIN: its left half luma-30, its right half luma+30
    (two broad fields, so the scaling and the encoder keep the spread)."""
    row = np.where(np.arange(w) < w // 2, luma - 30, luma + 30).astype(np.uint8)
    return cv2.cvtColor(np.repeat(row[None, :], h, axis=0), cv2.COLOR_GRAY2BGR)

def _make(tmp_path, monkeypatch, ep, luma):
    made = []; real = MD.still
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        made.append(seed); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if seed == f"{ep}|0": cv2.imwrite(path, _striped(h, w, luma))      # the first picture comes out at `luma`
        return path, None
    monkeypatch.setattr(MD, "still", still)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    return made, pl, SH.make(sc, v, pl, ep, wd)

def test_a_first_picture_over_the_floor_but_inside_the_margin_is_made_once_more_before_its_clip_is_bought(tmp_path, monkeypatch, setting):
    on(setting); floor = 70
    assert SEAT.light(cv2.cvtColor(_striped(640, 360, floor + 1), cv2.COLOR_BGR2GRAY))["ok"]       # the floor alone would let it through
    made, pl, m = _make(tmp_path, monkeypatch, "SHMGN1", floor + 1)
    new = len([s for s in pl["shots"] if s["src"] != "loop"])
    assert made[:2] == ["SHMGN1|0", "SHMGN1|0|light"] and m["first"]["remade"] and m["first"]["ok"] and m["pictures"] == new + 1, (made[:3], m["first"], m["pictures"], new)

def test_a_first_picture_at_the_margin_is_kept_and_its_finished_frame_one_passes_the_gate(tmp_path, monkeypatch, setting):
    on(setting); floor = 70; at = int(SH.first_floor({"luma_min": floor}))      # STAGE 1B J3: the margin sits on the film judge's own floor (75), not on 70
    made, pl, m = _make(tmp_path, monkeypatch, "SHMGN2", at)
    new = len([s for s in pl["shots"] if s["src"] != "loop"])
    assert "SHMGN2|0|light" not in made and not m["first"].get("remade") and m["first"]["luma"] == at and m["pictures"] == new, (made[:3], m["first"])
    f1 = SEAT.light_of(m["path"]); assert f1["ok"] and f1["luma"] >= floor, (m["first"], f1)       # the drift to the file stays inside the margin
