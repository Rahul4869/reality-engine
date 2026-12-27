"""The second five pieces of the sky (whatifs/skyfx2.py): a wall of water that stands still, a knee through the clouds, falling swords, golden snow, a face whose mouth tears open."""
import numpy as np, pytest
from whatifs import skyfx as SF

W, H = 320, 180
def pic(t, *do, base=(60, 40, 30)): return SF.draw({"w": W, "h": H, "fps": 60, "secs": 3, "base": list(base), "do": list(do)}, round(t * 60)).astype(int)
def step(a, b): return np.abs(a - b).mean()
ALL = {"wave": {"stop": 1}, "knee": {"t0": .1, "t1": 1}, "swords": {"t0": .1, "n": 200}, "snow": {}, "mouth": {"t0": .3}}


@pytest.mark.parametrize("name", list(ALL))
def test_every_piece_is_known_changes_the_picture_and_is_the_same_each_time(name):
    q = {"piece": name, **ALL[name]}; assert (pic(.8, q) == pic(.8, q)).all() and np.abs(pic(.8, q) - pic(.8)).max() > 60


def test_the_water_rushes_then_stands_and_only_trembles():
    q = {"piece": "wave", "stop": 1}; run, still = step(pic(.5, q), pic(.55, q)), step(pic(2, q), pic(2.05, q)); assert 0 < still < run / 4


def test_the_knee_comes_down_and_stays_where_it_struck():
    q = {"piece": "knee", "t0": .1, "t1": 1, "dust": 0}; low = lambda t: np.where((np.abs(pic(t, q) - pic(t)).max(2) > 40).any(1))[0].max(); assert low(.6) < low(.8) < low(1.1) and abs(low(1.6) - low(2.4)) <= 1


def test_the_swords_fall_and_then_stand_in_the_ground():
    q = {"piece": "swords", "t0": .1, "spread": .5, "n": 200}; assert step(pic(.6, q), pic(.65, q)) > 1 and step(pic(2.8, q), pic(2.85, q)) < .1


def test_the_face_has_no_mouth_until_it_tears_open():
    q = {"piece": "mouth", "t0": .5, "at": [.5, .7]}; box = np.s_[115:140, 140:180]; assert step(pic(.1, q)[box], pic(.45, q)[box]) < 1 and step(pic(1.6, q)[box], pic(.4, q)[box]) > 40


def test_the_snow_is_golden_and_falls():
    a = pic(.5, {"piece": "snow", "n": 300}) - pic(.5); m = np.abs(a).max(2) > 60; assert m.any() and a[m][:, 2].mean() > a[m][:, 0].mean() + 30


@pytest.mark.parametrize("name", ["skyfx", "living"])
def test_the_command_itself_starts_and_knows_the_new_pieces(name, tmp_path):
    import json, subprocess, sys
    d = [{"piece": "snow", "n": 20}]; (tmp_path / "p.json").write_text(json.dumps({"w": 64, "h": 36, "fps": 10, "secs": .1, "do": d, "layers": d})); r = subprocess.run([sys.executable, "-B", "-m", "whatifs." + name, str(tmp_path / "p.json"), str(tmp_path / "o")], capture_output=True, text=True); assert r.returncode == 0 and (tmp_path / "o" / "f00000.jpg").exists(), r.stderr[-300:]
