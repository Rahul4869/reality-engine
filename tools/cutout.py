"""A cut-out for the story road: takes the plain ground away round a thing that was drawn alone on it. See docs/CURRENT/SYSTEM.md."""
# python tools/cutout.py <picture on a plain ground> <out.png>. The ground's color is read from the picture's own edge; what has that color goes, the holes inside too; the rim takes the color of the
# thing beside it, so that it keeps no shine of the ground. Prints how much of the picture the thing fills and in how many parts it came out: more than one part, or under a twentieth, is looked at by eye.
import sys
import cv2, numpy as np

NEAR, FAR = 9.0, 26.0           # how far a color lies from the ground's (Lab): under the first it is ground, over the second it is the thing
RIM = 4                         # so many dots deep the ground may shine into the thing's edge
OWN = 40.0                      # a dot of the rim whose color is no mix of ground and thing (a lace, a hair) keeps its own

def cut(im):
    """(the thing as BGRA, its share of the picture, its parts)."""
    im = im[:, :, :3]; h, w = im.shape[:2]; e = max(4, w // 60); rim = np.concatenate([im[:e].reshape(-1, 3), im[-e:].reshape(-1, 3), im[:, :e].reshape(-1, 3), im[:, -e:].reshape(-1, 3)]); g = np.median(rim, axis=0)
    lab = lambda x: cv2.cvtColor(np.uint8(x), cv2.COLOR_BGR2LAB).astype(np.float32); far = np.linalg.norm((lab(im) - lab(g.reshape(1, 1, 3)))[:, :, :] * np.float32([0.5, 1, 1]), axis=2)      # light counts half: a soft shadow on the ground is ground
    a = np.clip((far - NEAR) / (FAR - NEAR), 0, 1); solid = np.uint8(a > 0.5); n, lab_, st, _c = cv2.connectedComponentsWithStats(solid); keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.004 * h * w]
    if not keep: raise SystemExit("nothing stands on this ground")
    body = np.uint8(np.isin(lab_, keep)); a = a * cv2.dilate(body, np.ones((5, 5), np.uint8)); core = cv2.erode(body, np.ones((2 * RIM + 1, 2 * RIM + 1), np.uint8)); f = im.astype(np.float32)
    if core.any():      # the rim: how much of the thing beside it is in each dot, and that thing's color
        _d, near = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); of = np.zeros((near.max() + 1, 3), np.float32); of[near[core > 0]] = f[core > 0]; c = of[near]; d = c - np.float32(g)
        m = np.clip(((f - g) * d).sum(axis=2) / np.maximum((d * d).sum(axis=2), 1.0), 0, 1); mix = np.linalg.norm(f - g - m[:, :, None] * d, axis=2) < OWN; rim = (a > 0) & (core == 0) & mix; a = np.where(rim, m, a); f = np.where(rim[:, :, None], c, f)
    ys, xs = np.where(a > 0.02)
    out = np.dstack([f, a * 255]).round().astype(np.uint8)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return out, float((a > 0.5).mean()), len(keep)

if __name__ == "__main__":
    pic = cv2.imread(sys.argv[1])
    if pic is None: raise SystemExit("the picture could not be read")
    got, share, parts = cut(pic); cv2.imwrite(sys.argv[2], got); print(f"{sys.argv[2]}: {got.shape[1]} x {got.shape[0]}, {100 * share:.0f} per cent of the picture, {parts} part{'s' if parts > 1 else ''}")
