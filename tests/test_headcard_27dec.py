"""The painted faces: which one a head wears, from which side it may be worn, and where it stands. See docs/CURRENT/SYSTEM.md."""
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


def test_every_face_of_ours_has_its_painting():
    got = js("""import { FACES, faceOf } from './face.js'; import { which } from './headplan.js';
      const o = {}; for (const n in FACES) o[n] = which(faceOf(n)); o.own_grin = which(faceOf({ base: 'grin', apL: 1.0, biL: 0.022, biR: 0.026 })); o.lids = which(faceOf('happy'), 1); o.named = which({ ...faceOf('calm'), card: 'strain' }); o.unknown = which({ ...faceOf('calm'), card: 'nonsense' });
      console.log(JSON.stringify(o));""")
    want = dict(calm="tender", deadpan="tender", happy="joy", grin="joy", own_grin="joy", sly="sly", angry="angry", scared="shocked", surprised="shocked", wide="shocked", sad="worried", stunned="worried", tired="tired", lids="closed", named="strain", unknown="tender")
    assert {k: got[k] for k in want} == want


def test_the_card_is_worn_from_the_front_only_and_does_not_flicker_at_the_border():
    got = js("""import { side, FRONT, THREE_Q } from './headplan.js'; const F = ['front'], B = ['front', 'three'];
      console.log(JSON.stringify([side(0, '', F), side(1.4, '', F), side(FRONT + 0.14, '', F), side(FRONT + 0.14, 'front', F), side(FRONT + 0.05, 'front', B), side(FRONT + 0.05, '', B), side(-0.9, '', B), side(THREE_Q + 0.2, 'three', B), side(3.1, '', B), side(0, '', [])]));""")
    assert got == ["front", "", "", "front", "front", "three", "three", "", "", ""]


def test_the_painted_eyes_stand_on_the_heads_eyes():
    w = js("""import { place } from './headplan.js'; console.log(JSON.stringify(place({ w: 960, h: 960, eyes: [0.26, 0.38, 0.74, 0.58] }, 0.188)));""")
    assert abs(w["up"] + (0.5 - 0.48) * w["h"] - 0.188) < 1e-9 and 0.5 < w["h"] < 0.8 and w["w"] == pytest.approx(w["h"])


def test_without_paintings_nothing_is_changed():
    t = (STAGE / "paper.js").read_text(encoding="utf-8")
    assert "Object.keys(HEADS).length ? HEAD.dresser(HEADS, sc) : null" in t and "wearHeads?.(F" in t


def test_the_shovelling_hands_reach_plate_and_mouth_in_every_lap():
    t = (STAGE / "own_frozen.js").read_text(encoding="utf-8")
    line = next(x for x in t.splitlines() if x.startswith("export const shovel = ")).replace("export ", "")
    v = js(line + " console.log(JSON.stringify([0, 0.2, 0.45, 0.7, 0.95].map(k => shovel(k))));")
    assert v[0] == 1 and v[1] == 0 and v[2] == 1 and v[3] == pytest.approx(0) and v[4] == 1


def test_the_skin_round_the_mouth_is_never_taken_from_a_coloured_lens():
    got = js("""import { skinOf } from './headplan.js'; const n = 200, d = new Uint8ClampedArray(n * n * 4), b = { mouth: [0.36, 0.58, 0.64, 0.75] };
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) d.set(y < 0.60 * n && x < 0.45 * n ? [246, 200, 70, 255] : [226, 130, 70, 255], (y * n + x) * 4);
      console.log(JSON.stringify(skinOf(d, n, b)));""")
    assert got == [226, 130, 70]


def test_the_patch_over_a_painted_mouth_hides_all_of_it_and_leaves_the_nose():
    mouths = [[0.435, 0.668, 0.571, 0.794], [0.367, 0.61, 0.648, 0.741], [0.425, 0.664, 0.581, 0.686]]
    got = js("import { cover } from './headplan.js'; console.log(JSON.stringify(%s.map(mouth => cover({ mouth }))));" % json.dumps(mouths))
    for m, c in zip(mouths, got):
        assert c[0] < m[0] and c[1] < m[1] and c[2] > m[2] and c[3] > m[3] and c[1] >= 0.605, (m, c)
