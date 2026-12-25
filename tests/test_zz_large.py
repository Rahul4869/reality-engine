"""Throwaway: how long and how much memory the enlarger takes, and what it does to one of the kept cast's own pictures."""
import glob, os, resource, subprocess, sys, time
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'onnxruntime>=1.20,<=1.32.0'], check=True)
import cv2, numpy as np
from whatifs import storylarge as LARGE, storyshort as ST

def test_large(tmp_path):
    os.makedirs("look", exist_ok=True); rows = []
    for f in sorted(glob.glob(os.path.join(ST.DATA, "cast", "*.jpg")))[:4]:
        g = cv2.imread(f); print(os.path.basename(f), g.shape); h, w = g.shape[:2]; im = np.zeros((768, 1376, 3), np.uint8); s = min(1.0, 768 / h); 
        c = g[:768, :1376]; im[: c.shape[0], : c.shape[1]] = c; p = str(tmp_path / "p.png"); cv2.imwrite(p, im); t = time.time(); LARGE.larger(p, str(tmp_path / "b.png")); print("RUN enlarged in", round(time.time() - t, 1), "s; most memory MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
        b = cv2.imread(str(tmp_path / "b.png")); x, y = max(0, c.shape[1] // 2 - 312), 60; a = cv2.resize(im[y:y + 352, x:x + 625], (1920, 1080), interpolation=cv2.INTER_CUBIC); k = b.shape[1] / 1376; q = cv2.resize(b[round(y * k):round((y + 352) * k), round(x * k):round((x + 625) * k)], (1920, 1080), interpolation=cv2.INTER_AREA)
        rows.append(np.hstack([a[100:740, 480:1440], q[100:740, 480:1440]]))
    cv2.imwrite("look/large.jpg", np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92])
