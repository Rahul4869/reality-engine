"""The real enlarger on something painted: a clean enlargement asks nobody."""
import sys; sys.path.insert(0, ".")
import cv2
from tests.test_beside_1jan import painting, tiles
from whatifs import beside as BS, storylarge as LG
for seed in (1, 2, 3):
    a = painting(seed, (768, 1376)); cv2.imwrite("out/r.png", a); BS.keep("out/r.png", "out/f.png"); LG.larger("out/r.png", "out/f.png"); m = BS._map(*BS._pair("out/f.png", "out/f.src.jpg")); print("CLEAN", seed, round(float(m.max()), 1), BS.spots("out/f.png", "out/f.src.jpg"))
