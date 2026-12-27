"""The opening slap of a film typed by hand is heard once: its first moment and the film's opening are the same blow."""
import numpy as np
from whatifs import stagesound as SG, storysound as SS


def bed(tmp_path, monkeypatch, start, moments):
    words = [{"w": "One", "t0": start, "t1": start + 0.4}, {"w": "two", "t0": 3.0, "t1": 3.4}]; clock = {"words": words, "lines": [{"first": 0, "last": 0, "who": None}, {"first": 1, "last": 1, "who": None}]}
    rows = [{"kind": "scene", "line": 0, "word": 0, "place": "street", "light": "day", "who": [], "things": [], "camera": {}, "sound": "slap"}, {"kind": "scene", "line": 1, "word": 0, "place": "street", "light": "day", "who": [], "things": [], "camera": {}, "sound": ""}]
    slap, pitched, put, real = SS._rec("slap"), SS._shift(SS._rec("slap"), -2), [], SS._put      # the later slap is the deep one: pitched down (27 Dec stillsound)
    def seen(out, t, x, *a, **k):
        if (len(x) == len(slap) and np.allclose(x, slap)) or (len(x) == len(pitched) and np.allclose(x, pitched)): put.append(round(float(t), 2))
        return real(out, t, x, *a, **k)
    monkeypatch.setattr(SS, "_put", seen)
    laid = SG.bed({"rows": rows, "moments": moments, "lines": [{}, {}]}, clock, 5.0, "T1", str(tmp_path / "b.wav"), 48000, lambda n: np.zeros(n)); return put, [x for x in laid if x[1] == "slap"]


def test_opening_slap_is_laid_once(tmp_path, monkeypatch):
    for start in (0.0, 0.2):      # the first word of a real voice begins a little after the first frame: then two blows were heard
        put, laid = bed(tmp_path, monkeypatch, start, [{"line": 0, "word": "One", "at": 0.0, "hit_sound": "slap"}]); assert put == [0.0] and laid == [[0.0, "slap"]]


def test_a_later_slap_stays(tmp_path, monkeypatch):
    put, laid = bed(tmp_path, monkeypatch, 0.0, [{"line": 0, "word": "One", "at": 0.0, "hit_sound": "slap"}, {"line": 1, "word": "two", "at": 0.0, "hit_sound": "slap"}]); assert put == [0.0, 3.0] and len(laid) == 2
