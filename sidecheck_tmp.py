import os, cv2, numpy as np
from whatifs import paintlive as PL
os.makedirs("out", exist_ok=True)
w, h = 1920, 1080
def pic(name, sky, base):
    im = np.zeros((h, w, 3), np.uint8); im[:] = sky
    for i, x in enumerate(range(80, w - 200, 300)):
        t = 380 + (i * 97) % 300
        cv2.rectangle(im, (x, h - t), (x + 230, h), base, -1)
    cv2.imwrite("out/" + name, im); return name
a = pic("a.png", (120, 110, 105), (80, 80, 80)); b = pic("b.png", (40, 190, 240), (40, 120, 190))
L = PL.Change({"change": {"from": "a.png", "to": "b.png", "way": "left", "at": 0.0, "secs": 1.0}}, "out")
sheet = []
for way in ("left", "up"):
    L.way = way
    for t in (0.3, 0.6):
        p, mask, dist = L.front(h, w, t)
        A = cv2.imread("out/a.png").astype(np.float32); B = cv2.imread("out/b.png").astype(np.float32)
        comp = A * (1 - mask[..., None]) + B * mask[..., None]
        band = np.exp(-(dist / 0.014) ** 2).astype(np.float32) * (0.55 + 0.45 * L.dust(h, w))
        col = np.clip(B.reshape(-1, 3).mean(axis=0) * 0.92 + 18.0, 0, 255).astype(np.float32)
        comp = comp + (band * (0.25 + 0.75 * np.sin(np.pi * p) ** .5))[..., None] * col * 0.75
        ahead = PL.smooth((L.dust(h, w) - 0.78) / 0.08) * np.exp(-((dist + 0.035) / 0.018) ** 2)
        comp = comp + (ahead.astype(np.float32) * np.sin(np.pi * p) ** .5)[..., None] * np.clip(col + 70.0, 0, 255)
        sheet.append(cv2.resize(np.clip(comp, 0, 255).astype(np.uint8), (960, 540)))
cv2.imwrite("out/side.jpg", np.vstack([np.hstack(sheet[:2]), np.hstack(sheet[2:])]))
os.remove("out/a.png"); os.remove("out/b.png")
print("side sheet written")
