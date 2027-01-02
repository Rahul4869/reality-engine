"""Words on signs and clear glass are really drawn."""
import re
from pathlib import Path

STAGE = Path(__file__).resolve().parent.parent / "whatifs" / "stage3d"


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
