"""The kit's own shelf (library.js): hands really meet what they hold, and words and glass are really drawn."""
import json, re, shutil, subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
STAGE = ROOT / "whatifs" / "stage3d"
NODE = shutil.which("node")


def test_every_uniform_a_shader_of_the_pieces_names_is_handed_to_it():
    """A matrix left out is all zeros: words on signs and clear glass were drawn nowhere."""
    src = (STAGE / "data_parts.js").read_text(encoding="utf-8")
    blocks = src.split("new THREE.ShaderMaterial(")[1:]
    assert blocks
    for block in blocks:
        head = block.split("});")[0]
        named = set()
        for decl in re.findall(r"uniform (?:sampler2D|mat4|float|vec[234]) ([\w, ]+);", block.split("const m = new THREE.Mesh")[0]):
            named |= {n.strip() for n in decl.split(",")}
        handed = set(re.findall(r"'(\w+)'", head.split("pick(")[1].split(")")[0])) | set(re.findall(r"\b([tu][A-Z]\w*): \{ value", head))
        assert named <= handed, "not handed to the shader: %s" % sorted(named - handed)


@pytest.fixture(scope="module")
def got():
    if not NODE or not (ROOT / "whatifs" / "stage" / "node_modules").exists():
        pytest.skip("no node or no node_modules here")
    run = subprocess.run([NODE, "--import", (STAGE / "nodeload.mjs").as_uri(), str(ROOT / "tests" / "kit3d_hands.mjs"), str(STAGE)],
                         capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, run.stderr[-2000:]
    return json.loads(run.stdout)


def test_no_shelf_deed_breaks(got):
    assert got["bad"] == [] and got["notes"] == []


def test_the_blade_stops_a_hair_from_the_neck_and_stays(got):
    b = got["blade"]
    assert b["at_stop"] < 0.1 and b["held"] < 0.1 and b["before"] > 0.6


def test_the_bare_hand_is_on_the_blade(got):
    c = got["caught"]
    assert c["hand_to_blade"] < 0.05 and 0.25 < c["along"] < 0.9


def test_the_hand_is_on_what_it_takes_and_leaves(got):
    for name, r in got["take"].items():
        assert r["on_grip"] < 0.08 and r["from_rest"] < 0.01, name
        assert r.get("left_grip", 0) < 0.05, name


def test_the_hourglass_ends_upright_after_being_over(got):
    g = got["glass"]
    assert g["up_start"] > 0.95 and g["up_mid"] < -0.95 and g["up_end"] > 0.95 and g["also"] == [[2.2, "run"]]


def test_the_mouth_is_at_the_ear(got):
    assert got["whisper"]["near"] < 0.14


def test_a_seat_deed_fits_chair_and_stool_and_getting_up_ends_standing(got):
    s = got["seat"]
    assert abs((s["stool_hand"] - s["stool_hip"]) - (s["chair_hand"] - s["chair_hip"])) < 0.03
    assert s["end"]["as"] == "stand" and s["end"]["at"][0] > 0.3 and abs(s["end_hip"][1] - 0.95) < 0.02


def test_stepping_between_and_freezing(got):
    assert got["between"]["end"][1] > 0.5 and got["between"]["wide"] > 1.3
    assert got["freeze"]["low"] < 0.1 < got["freeze"]["high"]
