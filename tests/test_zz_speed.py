"""A measurement, never committed: how long four seconds of a stage take on two processors."""
import os, time
import cv2, numpy as np
from whatifs import storystage as G, storycam as CAM
def cut(path, w, h, col):
    im = np.zeros((h, w, 4), np.uint8); cv2.ellipse(im, (w // 2, h // 2), (w // 2 - 6, h // 2 - 6), 0, 0, 360, (*col, 255), -1); cv2.imwrite(path, im); return path
def test_speed(tmp_path):
    out = []; ground = str(tmp_path / "g.png"); cv2.imwrite(ground, (np.random.default_rng(1).random((1920, 1080, 3)) * 255).astype(np.uint8)); f = {n: cut(str(tmp_path / f"{n}.png"), w, h, c) for n, w, h, c in (("YOU", 700, 1300, (90, 120, 200)), ("BOSS", 700, 1300, (60, 60, 200)), ("COIN", 300, 300, (40, 190, 240)), ("BAG", 400, 420, (60, 90, 120)))}
    P = lambda i, x, y, t, who="", on="air": {"id": i, "who": who, "what": i.lower(), "on": on, "x": x, "y": y, "tall": t}
    four = {"pieces": [P("YOU", .3, .9, .6, "YOU", "floor"), P("BOSS", .7, .9, .6, "BOSS", "floor"), P("COIN", .5, .3, .1), P("BAG", .5, .9, .2, "", "floor")], "twins": [], "do": [{"who": "COIN", "do": "drops", "at": .5}, {"who": "YOU", "do": "leans", "at": 1.0, "to": "right"}, {"who": "BAG", "do": "comes", "at": 1.5}, {"who": "BOSS", "do": "shakes", "at": 2.5}]}
    coins = {"pieces": [P("COIN", .5, .3, .1), P("YOU", .5, .9, .6, "YOU", "floor")], "twins": [], "do": [{"who": "COIN", "do": "drains", "to": "YOU", "n": 150, "at": .3, "secs": 3.0}]}
    all_ = sorted(os.sched_getaffinity(0))
    for cpus in (all_, all_[:2]):
        os.sched_setaffinity(0, set(cpus)); cv2.setNumThreads(len(cpus))
        for name, raw in (("4 pieces", four), ("150 coins", coins)):
            s, _n = G.read(raw); t = time.time(); p = G.lay(s, f, {}, ground, 4.0, 4.0, str(tmp_path / "o.mp4")); a = time.time() - t; t = time.time(); CAM._write(p, [{"t": 0.0, "at": [.5, .5], "zoom": 1.0}, {"t": 4.0, "at": [.5, .5], "zoom": 1.13}], [], 1.0, str(tmp_path / "c.mp4")); out.append(f"{len(cpus)} cpu {name}: laid {a:.1f} s, camera {time.time() - t:.1f} s")
    os.sched_setaffinity(0, set(all_)); raise AssertionError("MEASURED " + " | ".join(out))
