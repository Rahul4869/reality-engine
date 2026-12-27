"""JOB 87 A: the catalogue of the stage's sets (whatifs/stage/places.json), made by tools/stage_places.mjs from the place_*.js files, so that the writer is told only what can be drawn."""
import json, os, pathlib, shutil, subprocess
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGE = ROOT / "whatifs" / "stage"
CAT = STAGE / "places.json"


def cat(): return json.loads(CAT.read_text(encoding="utf-8"))


def files(): return sorted(f.stem[6:] for f in STAGE.glob("place_*.js"))


SPOTS = {"airport": 8, "runway": 7}      # every set has six spots, except the airport (its second counter adds two) and the runway (its desk adds a seventh)


def test_every_set_has_an_entry_with_its_spots():
    got = cat()
    assert sorted(got) == files() and list(got) == sorted(got)
    for n, e in got.items():
        assert sorted(e) == (["inside", "kind", "lights", "put", "put_xy", "seat", "spots", "things", "walls", "walls_xy", "xy"] if e["kind"] == "inside" else ["kind", "lights", "put", "put_xy", "seat", "spots", "things", "walls", "walls_xy", "xy"]), n
        assert set(e["xy"]) == set(e["spots"]) and all(len(v) == 2 and all(round(x, 2) == x for x in v) for v in e["xy"].values()), n
        if e["kind"] == "inside":
            assert len(e["inside"]) == 6 and e["inside"][0] < e["inside"][1] and e["inside"][2] < e["inside"][3] and e["inside"][4] < e["inside"][5], (n, e["inside"])
        assert len(e["spots"]) == SPOTS.get(n, 6) and all(isinstance(v, str) for v in e["spots"].values()), n
        assert e["kind"] in ("inside", "outside", "vehicle") and {"day", "evening", "night"} <= set(e["lights"]), n
        assert all(e[k] == sorted(e[k]) for k in ("things", "put", "walls")), n


def test_the_catalogue_is_ascii_with_lf():
    raw = CAT.read_bytes(); assert b"\r" not in raw and raw.isascii() and raw.endswith(b"\n")


def test_a_set_changed_without_its_catalogue_is_red(tmp_path):
    if not shutil.which("node"): pytest.skip("node is not installed: the catalogue is NOT compared with the sets")
    if not (STAGE / "node_modules" / "three").is_dir(): pytest.skip("three.js is not installed (npm ci in whatifs/stage): the catalogue is NOT compared with the sets")
    out = tmp_path / "places.json"
    r = subprocess.run(["node", str(ROOT / "tools" / "stage_places.mjs"), f"out={out}"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    assert out.read_bytes() == CAT.read_bytes(), "a place_*.js changed: run node tools/stage_places.mjs"
