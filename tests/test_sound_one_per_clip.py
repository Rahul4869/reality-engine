"""SOUND S3 (13 Dec 2026; the reviewer's R10, second bullet; the desk's ruling): ONE paid sound a clip - a later view of a clip scene (src "same",
UPDATE 1 U17) is a new file but never a new request: it lays its clip's own sound from its own place in the scene; the cost lines count exactly
what is bought (one request a clip, its seconds inside the estimate's line)."""
import copy
import math

import numpy as np
import soundfile as sf

from tests.test_sound_stems import made, shipped
from whatifs import clipsound as CS, core, costguard as CG


def test_one_paid_sound_a_clip_and_every_later_view_lays_it_from_its_own_place(tmp_path, setting):
    shipped(setting); setting("CLIP_SOUND_ON", "TRUE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    sc, v, pl, m, wd = made(tmp_path, setting, "A", "SHS3A"); shots, clips = pl["shots"], m["parts"]["clips"]
    paid = [i for i, s in enumerate(shots) if s.get("src") != "loop" and s.get("type") != "still"]
    first = [i for i in paid if shots[i].get("src") != "same"]; views = [i for i in paid if shots[i].get("src") == "same"]
    assert first and views, (first, views)                                                             # the shipped cells cut each clip scene into views
    core.flush_costs(); rows = [r for r in core.store().rows("Cost_Log") if r.get("item") == "clip_sound"]
    asked = sum(len(CS.parts(CS._probe(clips[i]))) for i in first); bought_s = sum(int(float(r["units"])) for r in rows)
    assert len(rows) == asked and bought_s == sum(math.ceil(n - 1e-6) for i in first for _a, n in CS.parts(CS._probe(clips[i]))), (len(rows), asked, bought_s)
    est = [ln for ln in CG.lines("short", fmt="A", shots=shots, seconds=pl.get("seconds")) if ln["key"] == "clip_sound"]
    assert est and bought_s <= est[0]["n"], (bought_s, est)                                             # what is bought sits inside its line
    assert m["clip_sounds"] == len(paid), (m["clip_sounds"], len(paid))                                 # every view lays a sound
    pieces = CS.short_pieces(shots, clips, copy.deepcopy(pl), v["timeline"]["units"], wd, "SHS3A")      # found again, nothing bought
    core.flush_costs(); assert len([r for r in core.store().rows("Cost_Log") if r.get("item") == "clip_sound"]) == len(rows) and len(pieces) == len(paid)
    at = dict(zip(paid, pieces))
    for i in views:
        k0 = int(shots[i]["of"]); whole, _r = sf.read(at[k0][0], dtype="float32"); mine, r = sf.read(at[i][0], dtype="float32")
        off = int(round((float(shots[i]["start"]) - float(shots[k0]["start"])) * r))
        assert len(mine) > 0 and np.allclose(mine, whole[off:off + len(mine)], atol=1e-6), (i, k0, off, len(mine))      # its clip's sound, from its own place
