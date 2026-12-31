"""An army in formation: blocks with empty ground between them, before each block a commander a head higher, dust where the order passes (whatifs/skyfx4.py)."""
import cv2, numpy as np
from whatifs import skyfx  # noqa: F401  (first: the pieces take their brushes from it)
from whatifs.skyfx4 import places, ranks

HW = 9 / 16; Q = {"horizon": .3, "rows": 130, "deep": 40, "blocks": 1}


def test_lanes_of_empty_ground_run_between_the_blocks():
    r = [q for q in places(Q, HW) if not q.get("lead")][-1]; x = np.sort(r["x"]); d = np.diff(x) / r["s"]; assert d.max() > 2.0 and np.median(d) < 1.0
    r = [q for q in places(Q, HW) if not q.get("lead") and q["z"] > 6][-1]; assert (np.diff(np.sort(r["x"])) / r["s"] > 2.0).sum() >= 3


def test_empty_ground_lies_across_too():
    z = np.array([q["z"] for q in places(Q, HW) if not q.get("lead")]); k = np.abs(np.diff(np.log(z))); assert (k > 2.2 * np.median(k)).sum() >= 4


def test_each_block_has_a_commander_before_it_a_head_higher():
    P = places(Q, HW); lead = [q for q in P if q.get("lead")]; assert len(lead) >= 4 and all(len(q["x"]) >= 1 for q in lead)
    for q in lead: near = min((p for p in P if not p.get("lead")), key=lambda p: abs(p["z"] - q["z"])); assert 1.15 < q["s"] / near["s"] < 1.6


def test_still_ten_thousand(): assert sum(len(q["x"]) for q in places({"horizon": .3, "blocks": 1}, HW)) >= 10000


def test_dust_rises_where_the_order_passes(tmp_path):
    im = np.zeros((200, 80, 3), np.uint8); im[:] = (0, 255, 0); im[8:196, 22:58] = (40, 90, 170); p = str(tmp_path / "a.png"); cv2.imwrite(p, im); g = np.full((360, 640, 3), 70, np.float32); q = {**Q, "pics": [p], "rows": 40, "deep": 14, "t0": .3, "speed": 1, "blue": 0}; f = lambda t, **k: ranks(g, {**q, **k}, t); m = lambda t: (np.abs(f(t) - f(t, dust=0)).max(2) > 12).sum(); assert m(.2) == 0 and m(.6) > 300 and m(3.0) < 60
