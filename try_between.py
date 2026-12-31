"""In-between pictures for pairs of pictures on a plain processor: how good, how slow."""
import cv2, glob, os, sys, time, numpy as np, torch
sys.path.insert(0, os.getcwd())
from whatifs import cloud_smooth as C
torch.set_num_threads(os.cpu_count()); os.makedirs("w", exist_ok=True); C.fetch("w"); net = C.load("w", "cpu")
pairs = sorted({os.path.basename(p)[:-6] for p in glob.glob("private/*_a.jpg")})
for name in pairs:
    A, B = cv2.imread(f"private/{name}_a.jpg"), cv2.imread(f"private/{name}_b.jpg"); t0 = time.time(); P = C.Pairs(net, [A[..., ::-1], B[..., ::-1]], [A[..., ::-1], B[..., ::-1]]); T = [A]; O = []
    for t in (1/6, 2/6, 3/6, 4/6, 5/6):
        x, off = P.between([(0, t)]); O.append(round(off[0], 3)); T.append(C._u8(x)[0][..., ::-1])
    T.append(B); print(name, A.shape, "seconds a picture %.2f" % ((time.time() - t0) / 5), "disagree", O, flush=True)
    w = 640; h = w * A.shape[0] // A.shape[1]; cv2.imwrite(f"out/{name}.jpg", np.hstack([cv2.resize(x, (w, h), interpolation=3) for x in T]), [1, 88])
    if P: cv2.imwrite(f"out/{name}_mid.jpg", T[3], [1, 92])
