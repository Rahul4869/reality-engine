"""SOUND S1 (13 Dec 2026, the desk's ruling): check short_scenes and its floor CUT_MIN stay as they are; the FAKE picture maker never gives a Short
two neighbouring scenes that look alike to it (the practice run at EP202612131522 drew two stills 0.069 apart in the band, its cut read 0.059998
against the floor 0.06 and the C Short was held) - each offline Short picture lies at least FAKE_APART from the one before it, by construction.
A long video's offline picture, and a Short's that is already apart, are byte for byte as before."""
import os

import numpy as np

from whatifs import media as MD


def _draw(folder, ep, ks, w=260, h=468, fine=False):
    os.makedirs(folder, exist_ok=True); out = []
    for k in ks:
        p = os.path.join(folder, f"f{k}.png"); MD.fake_image(p, w, h, f"{ep}|{k}", "x", fine=fine); MD._fake_apart(p, w, h, f"{ep}|{k}", "x", fine); out.append(p)
    return out


def _apart(a, b): return float(np.mean(np.abs(MD._band(a) - MD._band(b))))


def test_the_practice_runs_lookalike_pair_is_drawn_apart_and_the_first_stays(tmp_path):
    raw = str(tmp_path / "raw"); os.makedirs(raw)
    for k in (2, 5): MD.fake_image(os.path.join(raw, f"f{k}.png"), 1040, 1872, f"EP202612131522|{k}", "x")
    assert _apart(os.path.join(raw, "f2.png"), os.path.join(raw, "f5.png")) < 0.1                  # as the practice run drew them
    a, b = _draw(str(tmp_path / "new"), "EP202612131522", (2, 5), 1040, 1872)
    assert open(a, "rb").read() == open(os.path.join(raw, "f2.png"), "rb").read()                  # the first picture is as before
    assert _apart(a, b) >= MD.FAKE_APART, _apart(a, b)


def test_every_neighbouring_offline_picture_of_a_short_lies_apart_over_many_ids(tmp_path):
    redrawn = 0
    for n in range(20):
        ep = f"SH2026121{n:03d}"; ks = list(range(0, 18, 3))
        before = {}
        for k in ks:
            q = str(tmp_path / f"b{n}_{k}.png"); MD.fake_image(q, 260, 468, f"{ep}|{k}", "x", fine=n % 2 == 0); before[k] = open(q, "rb").read()
        ps = _draw(str(tmp_path / ep), ep, ks, fine=n % 2 == 0)
        for p, q in zip(ps, ps[1:]): assert _apart(p, q) >= MD.FAKE_APART, (ep, p, q, _apart(p, q))
        redrawn += sum(open(p, "rb").read() != before[k] for p, k in zip(ps, ks))
    assert redrawn >= 1                                                                                 # the construction was needed somewhere


def test_a_long_videos_offline_picture_and_a_lone_short_picture_are_byte_for_byte_as_before(tmp_path):
    for name, seed in (("img003.jpg", "EPX3"), ("f4.png", "EPX|4"), ("f0.png", "EPX|0")):
        p = str(tmp_path / name); MD.fake_image(p, 260, 468, seed, "x"); old = open(p, "rb").read()
        assert MD._fake_apart(p, 260, 468, seed, "x", False) == p and open(p, "rb").read() == old
