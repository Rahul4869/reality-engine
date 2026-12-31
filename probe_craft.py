import os, sys, subprocess, tempfile; os.environ["WI_FAKE"] = "1"; sys.path.insert(0, os.getcwd())
import cv2, numpy as np
from whatifs import finish as F, truecolour as TC, shortread as RD, scenecut as SC
print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], cv2.__version__, sys.version.split()[0])
d = tempfile.mkdtemp(); COLS = [(200, 40, 30), (40, 160, 60), (30, 60, 190), (240, 200, 150)]; im = np.zeros((360, 640, 3), np.uint8)
for i, c in enumerate(COLS): im[:, i * 160:(i + 1) * 160] = c[::-1]
cv2.imwrite(d + "/f00000.jpg", im, [1, 98]); cv2.imwrite(d + "/a.png", im)
print("reads old: says", TC._reads_old(True), "silent", TC._reads_old(False))
N = "scale=in_color_matrix=bt709:in_range=tv:out_color_matrix=%s:out_range=pc,format=yuvj420p,setparams=range=pc:colorspace=%s"
at = lambda x: [tuple(int(v) for v in x[180, 80 + 160 * i][::-1]) for i in range(4)]
for a, b in (("bt470bg", "bt470bg"), ("bt601", "bt470bg"), ("smpte170m", "bt470bg"), ("bt470", "bt470bg")):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", d + "/a.png", "-vf", TC.CODED + "," + N % (a, b), "-q:v", "1", d + "/o.jpg"], capture_output=True, text=True); print(a, b, r.returncode, r.stderr[-300:].replace("\n", " | "), at(cv2.imread(d + "/o.jpg")) if not r.returncode else "")
sys.path.insert(0, "tests")
from tests.test_shortread_1jan import _said, _rows, LINES
p = SC.captions(_said(LINES), d + "/a.ass", hero=("hero", "mo")); print([r[4] for r in _rows(p)])
