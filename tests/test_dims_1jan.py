"""A shot dims only what is not told (1 Jan 2027: a face went grey-brown, the sun dull, a god was nearly gone, then it jumped back to bright)."""
import random

import numpy as np
import pytest

from whatifs import recipes as R

ALL = list(R.RECIPES)


def _plan(name, tall=False, n=0):
    eye = {"id": "s001", "ok": True, "heads": [{"who": "A", "at": [.3, .35], "r": .07}, {"who": "B", "at": [.72, .4], "r": .06}], "lights": [[.85, .3, .06]], "recipe": name, "second": name, "land": "now", "speaks": []}
    return R.plan({"scene": "s001", "secs": 5.0 + n, "tall": tall, "variant": n, "words": [{"w": "now", "t": 2.5}]}, {"s001": eye} if False else eye)


@pytest.mark.parametrize("tall", [False, True])
def test_no_recipe_darkens_a_face_a_light_or_the_whole_picture(tall):
    dims = 0
    for name in ALL:
        for n in range(3):
            p = _plan(name, tall, n); S = p["shots"]
            for i, s in enumerate(S):
                had = [f for f in s["fx"] if f["k"] == "dark"]; after = [f for f in S[i + 1]["fx"] if f["k"] == "dark"] if i + 1 < len(S) else []
                long = (S[i + 1]["at"] if i + 1 < len(S) else p["secs"]) - s["at"]
                if had and not after: assert had[0]["t1"] <= long + 2e-3, (name, "the light jumps back at the cut")
                if had and after: assert had[0]["a"] == after[0]["a"] and abs(had[0]["t0"] + s["at"] - after[0]["t0"] - S[i + 1]["at"]) < 2e-3, (name, "the light jumps at the cut")
                for f in s["fx"]:
                    assert f["k"] != "shade", (name, "the whole picture darkens")
                    if f["k"] != "dark": continue
                    dims += 1
                    assert f["a"] <= R.DIM_MOST and f["in"] >= .4 and f["out"] >= .3, (name, f)
                    for at in ([.3, .35], [.72, .4], [.85, .3]): assert any(abs(k[0] - at[0]) + abs(k[1] - at[1]) < 1e-3 for k in f["keep"]), (name, at)
    assert dims      # the mood itself is still told


def test_the_program_leaves_the_face_as_it_was_painted(tmp_path):
    import cv2
    from whatifs import wholedraw as WD
    im = np.full((270, 480, 3), 160, np.uint8); cv2.imwrite(str(tmp_path / "a.png"), im)
    d = WD.Drawing(str(tmp_path), "a.png", [(.3, .35, .07)], 384, 216, 24, str(tmp_path))
    dark = {"k": "dark", "a": .3, "t0": 0.0, "t1": 2.0, "in": .45, "out": .35, "keep": [[.3, .35, .105], [.85, .3, .1]]}
    at = lambda t, x, y: int(d.lit(im[:216, :384].copy(), [dark], {"cx": .5, "cy": .5 * 216 / 384, "z": 1.0, "r": 0.0}, t, int(t * 24))[int(y * 216), int(x * 384)].mean())
    assert at(1.0, .3, .35) >= 158 and at(1.0, .85, .3) >= 158 and at(1.0, .58, .9) <= 118
    assert at(0.0, .58, .9) >= 158 and at(2.0, .58, .9) >= 158      # it comes and goes, no jump at either cut
