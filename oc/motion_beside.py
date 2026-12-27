"""motion_beside.py OURS.mp4 [HIT.mp4] [OUT.jpg]: is it a film or a slideshow? (item 1519)
Eight frames a second of both, one row a second, laid under one another, and one number each: the share of the picture that moves BY ITSELF
(what is left after the camera's own move is taken out). Run it and LOOK before a clip is shown to anybody; single stills never show a slideshow."""
import subprocess, sys
import cv2, numpy as np
from PIL import Image
W, H, FPS = 320, 180, 8
def frames(f, t0=0, sec=36):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(sec), '-i', f, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, H, W, 3)
def own(F):
    out = []
    G = [cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), (5, 5), 0) for a in F]
    for a, b in zip(G, G[1:]):
        if np.abs(a.astype(int) - b).mean() > 38: continue                      # a cut
        p = cv2.goodFeaturesToTrack(a, 300, .01, 6)
        if p is None or len(p) < 12: continue
        q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None); ok = ok.ravel() == 1
        if ok.sum() < 12: continue
        M, _ = cv2.findHomography(p[ok], q[ok], cv2.RANSAC, 2.0)
        if M is None: continue
        w = cv2.warpPerspective(a, M, (W, H), borderValue=0); m = cv2.warpPerspective(np.full_like(a, 255), M, (W, H)) > 250
        m = cv2.erode(m.astype(np.uint8), np.ones((9, 9))) > 0
        d = np.abs(w.astype(int) - b) > 22
        d = cv2.morphologyEx((d & m).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
        out.append(100 * d.sum() / max(m.sum(), 1))
    o = np.array(out) if out else np.zeros(1)
    return round(float(np.median(o)), 2), round(float((o > 1).mean() * 100))
if __name__ == '__main__':
    A = sys.argv[1]; B = sys.argv[2] if len(sys.argv) > 2 else None; O = sys.argv[3] if len(sys.argv) > 3 else 'beside.jpg'; rows = []
    for f in (B, A):
        if not f: continue
        F = frames(f); m, s = own(F); print(f'{f[-60:]}: moves by itself {m} per cent of the picture (median), in {s} per cent of the moments', len(F))
        k = max(1, len(F) // FPS // 6); rows += [F[i * FPS:(i + 1) * FPS] for i in range(0, len(F) // FPS, k)][:6]
    s = Image.new('RGB', (FPS * 240, len(rows) * 137), 'white')
    for i, r in enumerate(rows):
        for j, a in enumerate(r): s.paste(Image.fromarray(a).resize((238, 134)), (j * 240, i * 137))
    s.save(O, quality=88)
