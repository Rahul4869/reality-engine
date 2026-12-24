"""THE STORY ROAD, a bought clip cut by its deed: which second of the clip is seen on which second of the shot, the camera over it and what crosses it. See docs/CURRENT/SYSTEM.md."""
# A bought clip takes five seconds for a deed that wants one. Played faster as a whole (storypics._fit) its faces run too; here the deed runs and the faces and the pauses keep their own speed. A look has to know the
# clip first, so the cut belongs to that one clip and not to the story: data/story/cuts/<story>.json, {"<shot>": {...}}:
#   "clip": ["45b8d7ade1a33212", ...]      the first 16 letters of the sha256 of the file (or of each copy of it) that was looked at; any other clip is shown as every clip is (_fit), and the log says so
#   "play": [[0, 1.25], [0.6, 2.75], ...]  second in the shot : second in the clip, even between two pairs; a second pair further back = the clip runs backwards there
#   "view", "pieces"                       the camera over it and what crosses it, as in a shot's field "layers" (storylayer), the clip being the ground
# The same file holds the moves of the shots that are laid together by code (a shot's field "layers" says {"moves": "shoes/13"}): it is the whole director's cut of one film.
# The seconds of the shot are the planned ones and stretch with its real length, as its sounds do. Nothing is bought and nothing is drawn here.
from __future__ import annotations
import hashlib, json, os

from whatifs.core import log, scrub

FPS, PAIRS = 30, 24

def print_of(path):
    with open(path, "rb") as f: return hashlib.sha256(f.read()).hexdigest()[:16]

def read(raw, at):
    """One shot's cut, every number asked for. Raises storyshort.Unread with the first thing that is wrong."""
    from whatifs import storylayer as LAY, storyshort as ST
    raw = ST._dict(raw, at); play = []
    for x in ST._list(raw.get("play"), f"{at}: play", 2, PAIRS):
        a, b = ST._list(x, f"{at}: a pair", 2, 2); play.append((ST._f(a, 0.0, 12.0, f"{at}: a second of the shot"), ST._f(b, 0.0, 12.0, f"{at}: a second of the clip")))
        if len(play) > 1 and play[-1][0] <= play[-2][0]: raise ST.Unread(f"{at}: a pair does not come after the one in front of it")
    if play[0][0]: raise ST.Unread(f"{at}: the first pair does not begin the shot")
    lay = LAY.read({"view": raw.get("view") or [{"t": 0, "at": [0.5, 0.5]}], "pieces": raw.get("pieces") or []}, at)
    if lay is None: raise ST.Unread(f"{at}: a piece that crosses it is not there")
    return {"clip": [str(x) for x in ST._list(raw.get("clip"), f"{at}: clip", 1, 4)], "play": play, **lay}

def of(st, k, clip):
    """The cut of shot k when this clip is the one that was looked at; None = it has none, or it is another clip."""
    from whatifs import storylayer as LAY
    p = LAY.cuts(str(st.get("id") or "none"))
    if not os.path.isfile(p): return None
    with open(p, encoding="utf-8") as f: raw = json.load(f).get(str(k))
    if not raw or "clip" not in raw: return None
    cut = read(raw, f"the cut of shot {k}")
    if print_of(clip) in cut["clip"]: return cut
    log(f"shot {k}: its cut was made for another clip, this one is shown whole", "WARN"); return None

def second(play, t):
    """The second of the clip that is seen on second t of the shot's plan."""
    for (a, x), (b, y) in zip(play, play[1:]):
        if t <= b: return x + (y - x) * max(0.0, t - a) / (b - a)
    return play[-1][1]

def film(cut, clip, secs, planned, out, fps=FPS):
    """The shot as a file of `secs` seconds; its seconds were written for `planned`. The clip is read once, from its first frame to its last that is needed; only what is needed later is kept."""
    import cv2
    from whatifs import storylayer as LAY
    cap = cv2.VideoCapture(clip); n, rate = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS) or 24.0
    if n < 2: cap.release(); raise RuntimeError("the clip has no pictures")
    at = [i / fps * planned / max(0.1, secs) for i in range(max(2, round(secs * fps)))]; want = [min(n - 1, max(0, int(second(cut["play"], t) * rate + 0.5))) for t in at]; last = {w: i for i, w in enumerate(want)}; had, kept = -1, {}
    p = LAY.pipe(out, fps)
    try:
        for i, (t, w) in enumerate(zip(at, want)):
            while had < w:
                ok, im = cap.read()
                if not ok: raise RuntimeError(f"the clip ends at its picture {had + 1} of {n}")
                had += 1
                if last.get(had, -1) >= i: kept[had] = _full(im)
            p.stdin.write(LAY.frame(cut, kept[w], t).tobytes())
            if last[w] == i: del kept[w]
    finally: cap.release(); p.stdin.close(); bad = p.wait()
    if bad: raise RuntimeError("the cut shot could not be written")
    return out

def _full(im):
    """The clip's picture in the film's shape, from its middle, in its own fineness."""
    from whatifs import storylayer as LAY
    h, w = im.shape[:2]; ow = min(w, h * LAY.W / LAY.H); oh = ow * LAY.H / LAY.W; x, y = int((w - ow) // 2), int((h - oh) // 2); return im[y:y + round(oh), x:x + round(ow)]

def shown(st, k, clip, secs, planned, out, need=None, most=None):
    """Shot k of the film from its bought clip: cut by its deed when somebody looked at this very clip, else as every clip is shown (storypics._fit). `need`: the seconds of the clip the film shows,
    more than the shot's own when a later shot goes on with it: then it is shown whole too. Never a reason to stop a film."""
    from whatifs import storypics as SP
    try:
        if (need or secs) <= secs and (cut := of(st, k, clip)): return film(cut, clip, secs + 0.1, planned * (secs + 0.1) / secs, out)
    except Exception as e: log(f"shot {k} is not cut by its deed, it is shown whole ({type(e).__name__}: {scrub(e)[:120]})", "WARN")
    with SP.shot_words(_words(st, k)): return SP._fit(clip, out, need or secs, most or SP.QUICK)      # JOB 62 part 5: the shot's own words, for the one look at its deed

def _words(st, k):
    """JOB 62 part 5: what shot k shows in its own words, for the one look at where its deed lies in the clip."""
    try: x = __import__("whatifs.storyshort", fromlist=["x"]).shots(st)[k - 1]; return " ".join(t for t in (x.get("act"), x.get("start"), x.get("end")) if t)
    except Exception: return ""
