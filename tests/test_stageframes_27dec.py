"""THREE STANDARD FRAMES (tools/stage_frames.py): a change that alters every picture of the stage is red by itself, and says which frame changed. Where the stage cannot draw it is NOT CHECKED (a skip, which GitHub's Checks count as a failure), never green."""
import importlib.util, os
import pytest
from whatifs import comicstage as CG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("stage_frames", os.path.join(ROOT, "tools", "stage_frames.py")); SF = importlib.util.module_from_spec(spec); spec.loader.exec_module(SF)


@pytest.mark.parametrize("name", list(SF.FRAMES))
def test_the_standard_frame_is_as_it_was(name):
    try: CG.ready()
    except CG.NotDrawn as x: pytest.skip(f"NOT CHECKED: {x}")
    got = SF.compare(name, SF.draw(name), *SF.kept(name)); assert not got, got[0]


def test_what_changes_every_picture_is_named():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", SF.SIZE, "#5080c0"); d = ImageDraw.Draw(im)
    for x in range(100, 900, 100): d.rectangle([x, 60, x + 6, 480], fill="#0a0a14")
    kept, k = SF.small(im), SF.ink(im); assert SF.compare("a", im, kept, k) == []
    other = Image.new("RGB", SF.SIZE, "#ffffff"); assert "THE STANDARD FRAME a CHANGED" in SF.compare("a", other, kept, k)[0]
    thin = Image.new("RGB", SF.SIZE, "#5080c0"); t = ImageDraw.Draw(thin)
    for x in range(100, 900, 100): t.rectangle([x, 60, x + 3, 480], fill="#0a0a14")
    assert "its ink" in SF.compare("a", thin, kept, k)[0], "thinner lines alone are seen"


def test_the_kept_frames_are_written_by_the_one_command_only():
    src = open(os.path.join(ROOT, "tools", "stage_frames.py"), encoding="utf-8").read()
    assert src.count(".save(os.path.join(KEPT") == 1 and 'if what == "renew": os.makedirs(KEPT' in src and sorted(os.listdir(SF.KEPT)) == sorted([*(f"{n}.png" for n in SF.FRAMES), "ink.json"])
