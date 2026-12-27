"""One black and white picture at a hit, asked for by a scene made by hand. See docs/CURRENT/SYSTEM.md."""
import json
import pathlib
import shutil
import subprocess

import pytest

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"


def js(code):
    if not shutil.which("node"):
        pytest.skip("no node here")
    r = subprocess.run(["node", "--input-type=module", "-e", code], cwd=STAGE, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


def test_the_flash_stands_on_the_hit_and_is_over_in_three_pictures_of_sixty():
    got = js("import { flash } from './own.js'; const f = (fps, hit) => { const L = []; for (let n = 0; n < 3 * fps; n++) if (flash(n / fps, hit)) L.push(n); return L; }; console.log(JSON.stringify([f(60, 0.92), f(25, 0.92), f(30, 1.3)]));")
    for frames, fps, hit in zip(got, (60, 25, 30), (0.92, 0.92, 1.3)):
        assert 1 <= len(frames) <= 3 and 0 <= frames[0] / fps - hit < 0.034, frames


def test_a_scene_asks_with_one_word_and_a_wrong_word_is_named():
    got = js("import { read } from './own.js'; let e = ''; try { read({ flash: 'yes' }); } catch (x) { e = x.message; } console.log(JSON.stringify([read({ flash: 1 }).flash, read({}).flash || 0, e]));")
    assert got[:2] == [1, 0] and "flash" in got[2]


def test_the_page_hands_it_to_the_step_that_keeps_the_picture():
    assert "globalThis.__flash = by?.flash" in (STAGE / "paper.js").read_text(encoding="utf-8")
    film = (STAGE / "film.js").read_text(encoding="utf-8")
    assert "globalThis.__flash" in film and "grayscale(1)" in film
