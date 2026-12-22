"""SAFECHANGE points 4 and 7 (22 Dec 2026): what we count on from the packages - sizes, colours and sounds come back as asked. The monthly trial of the newest
versions (newest.yml) runs this file before the rehearsal; a new version that changes the picture size turns the trial red and is never offered."""
import os
import numpy as np
import pytest


def pictures(d):
    """[what is wrong] with the picture and sound packages installed here."""
    import cv2, soundfile as sf
    from PIL import Image
    bad = []; a = np.zeros((1920, 1080, 3), np.uint8); a[:960] = (200, 60, 20); a[960:] = (20, 60, 200)
    im = Image.fromarray(a)
    for name, pic, want in (("resize", im.resize((720, 1280), Image.LANCZOS), (720, 1280)), ("crop", im.crop((0, 0, 540, 960)), (540, 960)), ("rotate", im.rotate(90, expand=True), (1920, 1080))):
        if pic.size != want: bad.append(f"Pillow {name}: {pic.size}, asked {want}")
    for ext in ("png", "jpg"):
        p = os.path.join(d, "a." + ext); im.save(p); b = np.asarray(Image.open(p).convert("RGB")).astype(int)
        if b.shape != a.shape or abs(b - a).mean() > 3: bad.append(f"Pillow {ext}: the picture comes back another one ({b.shape})")
        c = cv2.imread(p)
        if c is None or c.shape != a.shape or abs(c[:, :, ::-1].astype(int) - a).mean() > 3: bad.append(f"OpenCV {ext}: the picture comes back another one")
    r = cv2.resize(a, (360, 640), interpolation=cv2.INTER_AREA)
    if r.shape != (640, 360, 3) or abs(r[10, 10].astype(int) - a[10, 10]).max() > 2: bad.append(f"OpenCV resize: {r.shape}")
    w = os.path.join(d, "a.wav"); tone = (0.3 * np.sin(np.arange(24000) * 0.05)).astype(np.float32); sf.write(w, tone, 24000); t, sr = sf.read(w)
    if sr != 24000 or len(t) != 24000 or abs(t - tone).max() > 1e-3: bad.append(f"soundfile: {len(t)} samples at {sr}")
    return bad


def film(d):
    """[what is wrong] with the size and pace of a film cut by our own encoder's words and read back by our own reader."""
    import subprocess
    from whatifs import publish as PUB
    p = os.path.join(d, "f.mp4"); fr = np.zeros((1280, 720, 3), np.uint8); fr[:, :, 1] = 120
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "720x1280", "-r", "30", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", p], input=fr.tobytes() * 30, check=True)
    import cv2
    c = cv2.VideoCapture(p); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); ok, f = c.read()
    return [x for x in ((PUB._dims(p) != (720, 1280)) and f"the film is {PUB._dims(p)}", n != 30 and f"{n} frames of 30", (not ok or f.shape != (1280, 720, 3)) and "its first frame has another size") if x]


def test_the_packages_give_back_what_we_ask(tmp_path): assert pictures(str(tmp_path)) == [] and film(str(tmp_path)) == []


@pytest.mark.parametrize("who", ["pillow", "opencv"])
def test_a_new_version_that_changes_the_picture_size_is_red(tmp_path, monkeypatch, who):
    import cv2
    from PIL import Image
    if who == "pillow":
        real = Image.Image.resize; monkeypatch.setattr(Image.Image, "resize", lambda self, size, *a, **k: real(self, (size[0] + 1, size[1]), *a, **k))
    else:
        real2 = cv2.resize; monkeypatch.setattr(cv2, "resize", lambda a, size, **k: real2(a, (size[0], size[1] - 2), **k))
    bad = pictures(str(tmp_path)); assert bad and all(("Pillow resize" if who == "pillow" else "OpenCV resize") in b for b in bad), bad
