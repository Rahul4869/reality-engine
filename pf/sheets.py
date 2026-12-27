"""PRACTICE: one small picture a shot (more of a moment typed by hand), with the shot's number, on sheets."""
import json, os, sys
sys.path.insert(0, os.getcwd()); os.environ.setdefault("WI_FAKE", "1")
import cv2, numpy as np
from whatifs import comicshots as CS, comicfilm as CF
R = json.load(open("out/comic.json")); rows, clock = R["rows"], R["clock"]; sp = CS.spans(rows, clock, 25); cap = cv2.VideoCapture("out/film.mp4"); fps = cap.get(5); os.makedirs("out/sheets", exist_ok=True); T = []
for i, r in enumerate(rows):
    a, b = [float(x) / 25 for x in sp[i][:2]]; n = max(1, int((b - a) / 1.0)) if r.get("own") else 1
    T += [(i, r, a + (b - a) * ((k + 0.6) / n if n > 1 else 0.6)) for k in range(n)]
T = [x for x in T if x[2] >= float(os.environ.get('FROM', 248))]
print(len(T), "pictures", sp[:2], sp[-1]); W, H = 480, 270; page = []
def out(p, k): 
    while len(p) % 5: p.append(np.zeros((H, W, 3), np.uint8))
    cv2.imwrite(f"out/sheets/s{k:02d}.jpg", np.vstack([np.hstack(p[j:j + 5]) for j in range(0, len(p), 5)]), [1, 82])
k = 0
for i, r, t in T:
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, f = cap.read(); f = cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA) if ok else np.zeros((H, W, 3), np.uint8)
    cv2.rectangle(f, (0, 0), (118, 20), (0, 0, 0), -1); cv2.putText(f, f"{i} L{r['line']} {t:.0f}s", (3, 15), 0, 0.45, (255, 255, 255), 1); page.append(f)
    if len(page) == 30: out(page, k); page = []; k += 1
if page: out(page, k)
