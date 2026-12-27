import json, os, pathlib, shutil, sys
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "tests")]
from whatifs import comicstage as CG
from tests.test_effects_27dec import _clock, _draw_paper
from tests.test_hitmend_27dec import _row
os.makedirs("out", exist_ok=True); tmp = pathlib.Path("out/tmp").resolve(); tmp.mkdir(exist_ok=True)
for name, args in (("star_waist", ("livingroom", "talk_l", "talk_r", "waist")), ("far_whole", ("kitchen", "left", "right", "whole")), ("heads_face", ("livingroom", "talk_l", "talk_r", "face"))):
    o = _draw_paper(CG.paper([_row(*args)], _clock(), 0), tmp, name, [9], w=640, h=360)
    shutil.copy(o / "f00009.jpg", f"out/{name}.jpg"); print(name, (o / "notes.json").read_text())
shutil.rmtree(tmp)
