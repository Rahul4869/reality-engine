"""THE COLOURS A VIEWER SEES ARE THE PAINTED ONES: every piece is coded by the numbers of high definition and says so. See docs/CURRENT/SYSTEM.md."""
# The colours a viewer sees are the painted ones (1 Jan 2027). A picture was coded by the numbers of old television (BT.601) with no word about it, and every player reads a film of this size by those of high definition (BT.709): a red of
# 200, 40, 30 was seen as 213, 54, 27, a green as 30, 143, 58, while a filmed clip beside it kept its own colours. Every piece is now coded by BT.709 and says so. Some OpenCV read every film by the old numbers whatever it says, some read what a film says: shifted() measures the one that is here, seen() sets it right.
import functools, subprocess

TAGS = ("-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709")      # an encoder's own words
SAYS = "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"      # a film that is coded already: its numbers stay, and say what they are
CODED = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p," + SAYS      # pictures, whatever they come as


@functools.lru_cache(512)
def _space(path, _stamp):
    try: return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt,color_space", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception: return ""


def old(path):
    """Does this film say that its numbers are BT.601 (made of JPEG pictures, mostly), or is it a plain picture? One that says nothing is read as every player reads it."""
    import os
    try: stamp = os.path.getmtime(path)
    except OSError: stamp = 0
    return any(w in _space(str(path), stamp) for w in ("smpte170m", "bt470bg", "smpte240m", "rgb", "bgr", "gbr", "pal8"))


def lead(path):
    """The first filter of a film or picture that is coded once more: what it is stays, what is not BT.709 yet becomes it."""
    return CODED if old(path) else SAYS


@functools.lru_cache(1)
def _reads_old():
    """Does the OpenCV of this machine read a film that says it is BT.709 by the old numbers? Measured once on a small red film (1 Jan 2027: this PC's does, the pipeline's machines' does not)."""
    import os, tempfile
    import cv2, numpy as np
    red = np.full((64, 64, 3), (30, 40, 200), np.uint8)
    try:
        with tempfile.TemporaryDirectory(prefix="tc_") as d:
            f = os.path.join(d, "r.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "64x64", "-r", "10", "-i", "-", "-vf", CODED, "-c:v", "libx264", "-crf", "4", *TAGS, f], input=red.tobytes() * 3, check=True, timeout=60)
            cap = cv2.VideoCapture(f); ok, got = cap.read(); cap.release()
        off = lambda x: float(np.abs(x[32, 32].astype(float) - red[0, 0]).max()); return off(seen(got)) < off(got) if ok else False
    except Exception: return False


def shifted(path):
    """Does a picture OpenCV takes out of this film need seen()? Only one that says it is BT.709 can. A clip that says nothing was made of pictures by the old numbers (our own moving-picture machine's until 1 Jan 2027, some sellers'), and every OpenCV reads it so."""
    import os
    try: stamp = os.path.getmtime(path)
    except OSError: stamp = 0
    return "bt709" in _space(str(path), stamp) and _reads_old()


def seen(bgr):
    """A picture OpenCV took out of a BT.709 film, in the colours a viewer sees (only where shifted() says so)."""
    import cv2, numpy as np
    if seen.M is None:
        def rgb(kr, kb): kg = 1 - kr - kb; return np.array([[1, 0, 2 * (1 - kr)], [1, -2 * kb * (1 - kb) / kg, -2 * kr * (1 - kr) / kg], [1, 2 * (1 - kb), 0]])
        m = rgb(.2126, .0722) @ np.linalg.inv(rgb(.299, .114)); seen.M = m[::-1, ::-1].astype(np.float32)
    return cv2.transform(bgr, seen.M)
seen.M = None


ENCODERS = ("libx264", "libx265", "libvpx", "libvpx-vp9", "libaom-av1", "libsvtav1", "mpeg4", "h264_nvenc")      # job 117 lesson 7: the words by which an ffmpeg call encodes a picture
SEAM_DARK, SEAM_SAME = 0.03, 0.4      # a piece's last or first picture this dark (mean light, 0..1) is black; two pictures this close (mean difference, of 255) across a join are one picture twice


def encoder_calls(paths):
    """Job 117 lesson 7: THE ONE LIST of the ffmpeg calls that encode, read from the code itself: [(file, line, says BT.709)]. An encoder's words count from the list that names the encoder up to the call
    that holds it; they say BT.709 when TAGS (or the words bt709) stand in them."""
    import ast
    out = []
    for p in paths:
        src = open(p, encoding="utf-8").read()
        if not any(f'"{e}"' in src for e in ENCODERS): continue
        tree, lines = ast.parse(src), src.split("\n"); spans = [(n.lineno, n.end_lineno) for n in ast.walk(tree) if isinstance(n, ast.Call)]
        for n in ast.walk(tree):
            if isinstance(n, (ast.List, ast.Tuple)) and any(isinstance(e, ast.Constant) and e.value in ENCODERS for e in n.elts) and any(isinstance(e, ast.Constant) and e.value in ("-c:v", "-vcodec", "-codec:v") for e in n.elts):
                a, b = min(((x, y) for x, y in spans if x <= n.lineno and y >= n.end_lineno), key=lambda s: s[1] - s[0], default=(n.lineno, n.end_lineno))
                text = "\n".join(lines[min(a, n.lineno) - 1:max(b, n.end_lineno)])
                out.append((str(p), n.lineno, "TAGS" in text or "bt709" in text))
    return sorted(set(out))


def seams(paths):
    """Job 117 lesson 7: the joins of a film's pieces as a viewer sees them: [(k, what)] where the last picture of piece k or the first of piece k + 1 is black, or the two are one picture twice. Reads, never mends."""
    import cv2, numpy as np
    def end(p, last):
        cap = cv2.VideoCapture(str(p)); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if last: cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, n - 1))
        ok, f = cap.read(); cap.release(); return f if ok else None
    out = []
    for k, (a, b) in enumerate(zip(paths, paths[1:])):
        x, y = end(a, True), end(b, False)
        if x is None or y is None: out.append((k, "a picture at the join could not be read")); continue
        if float(x.mean()) / 255 < SEAM_DARK: out.append((k, "the last picture of a piece is black"))
        if float(y.mean()) / 255 < SEAM_DARK: out.append((k, "the first picture of the next piece is black"))
        if x.shape == y.shape and float(np.abs(x.astype(np.float32) - y.astype(np.float32)).mean()) < SEAM_SAME: out.append((k, "one picture twice across the join"))
    return out
