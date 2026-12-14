"""UPDATE2 G4 (words only, formats.py): every scene's spoken line carries one concrete number or named thing, so the caption shows it - never a vague
"a lot" or "huge". The number limit (SHORT_NUMBERS_MAX) stands: a named thing, or a number inside the limit. No render change."""
import pytest
from whatifs import formats as FMT


@pytest.mark.parametrize("fmt", ["A", "B", "C", "S1", "S2", "S3"])
def test_every_scene_line_carries_one_concrete_thing(fmt):
    br = FMT.short_brief(fmt)
    assert "every scene's spoken line carries ONE concrete thing the caption can show" in br, fmt
    assert "never a vague 'a lot', 'huge'" in br and "inside that limit, a number" in br and "spoken number in the whole Short" in br, fmt
