"""THE COLOURS A VIEWER SEES ARE THE PAINTED ONES: every piece is coded by the numbers of high definition and says so. See docs/CURRENT/SYSTEM.md."""
# The colours a viewer sees are the painted ones (1 Jan 2027). A picture was coded by the numbers of old television (BT.601) with no word about it, and every player reads a film of this size by those of high definition (BT.709): a red of
# 200, 40, 30 was seen as 213, 54, 27, a green as 30, 143, 58, while a filmed clip beside it kept its own colours. Every piece is now coded by BT.709 and says so. Some OpenCV read every film by the old numbers whatever it says, some read what a film says: shifted() measures the one that is here, seen() sets it right.
import functools, re, subprocess

TAGS = ("-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709")      # an encoder's own words
WAS = ("-colorspace", "smpte170m")      # a piece on its way whose pictures are coded by the old numbers: it says so, and lead() turns it into BT.709 where the film is cut
SAYS = "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"      # a film that is coded already: its numbers stay, and say what they are
CODED = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p," + SAYS      # pictures, whatever they come as


NO_COLOURS = "without its words about the colours: this machine's ffmpeg does not know them"
def cannot(said):
    """Does ffmpeg say that it does not know a word of ours (and not that the disk is full)? Then the piece is made without that step and the log says so: no film stops for it."""
    return bool(re.search(r"No such filter|Unable to parse|Error applying option|Option '?[\w-]+'? not found|Unrecognized option|Undefined constant|Error (?:initializing|parsing|reinitializing) |Filter not found|does not exist in any|not found in|Invalid option", str(said or "")))


def plain(words):
    """An encoder's words without ours about the colours: the last try of a machine whose ffmpeg cannot do them."""
    out, c, i = [], list(words), 0
    while i < len(c):
        if c[i] in TAGS[::2] and i + 1 < len(c): i += 2; continue
        out.append(str(c[i]).replace(CODED, "format=yuv420p").replace(SAYS, "null")); i += 1
    return out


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
