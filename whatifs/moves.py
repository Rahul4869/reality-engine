"""THE MOVE LAW's measure (27 Dec 2026): the share of the picture that moves by itself in a finished silent film, the camera taken out - oc/motion_beside.py as a function, per row and for the film. See docs/CURRENT/SYSTEM.md."""
# A still picture the camera travels over reads still here: the camera's own move is warped away and only what it cannot explain is counted.
import collections, re, subprocess

import cv2, numpy as np

from whatifs import stagerows as SR
from whatifs.core import S

W, H, FPS = 320, 180, 8


def on():
    """The switch MOVE_LAW_ON (ships TRUE): the rows' mend, this measure and its redraws, and a Short cut only from rows that move."""
    return S("MOVE_LAW_ON", bool)


def min_share():
    """MOVE_MIN: the median own-motion share at least this per cent."""
    return float(S("MOVE_MIN", float))


def moments_min():
    """MOVE_MOMENTS: own motion over 1 per cent in at least this many of 100 moments."""
    return float(S("MOVE_MOMENTS", float))


# ------------------------------------------------------------------ the measure itself
def _gray(a):
    return cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), (5, 5), 0)


def _pair(a, b):
    """Own-motion share between two neighbouring grey frames (None where a cut or too little
    background leaves nothing to judge by): what the homography of the background cannot explain."""
    hh, ww = a.shape
    try:
        if np.abs(a.astype(int) - b).mean() > 38: return None          # a cut
        p = cv2.goodFeaturesToTrack(a, 300, .01, 6)
        if p is None or len(p) < 12: return None
        q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None); ok = ok.ravel() == 1
        if ok.sum() < 12: return None
        M, _ = cv2.findHomography(p[ok], q[ok], cv2.RANSAC, 2.0)
        if M is None: return None
        w = cv2.warpPerspective(a, M, (ww, hh), borderValue=0)
        m = cv2.warpPerspective(np.full_like(a, 255), M, (ww, hh)) > 250
        m = cv2.erode(m.astype(np.uint8), np.ones((9, 9))) > 0
        d = np.abs(w.astype(int) - b) > 22
        d = cv2.morphologyEx((d & m).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
        return 100 * d.sum() / max(m.sum(), 1)
    except Exception:
        return None



def _both(vals):
    o = np.array([v for v in vals if v is not None], dtype=float)
    if not len(o): return 0.0, 0.0
    return round(float(np.median(o)), 2), round(float((o > 1).mean() * 100))


def _frozen_set(frozen, n):
    if frozen is None: return set()
    if isinstance(frozen, (set, frozenset)): return {i for i in frozen if isinstance(i, int)}
    if isinstance(frozen, (list, tuple)):
        if frozen and all(isinstance(x, bool) for x in frozen): return {i for i, x in enumerate(frozen) if x}
        return {x for x in frozen if isinstance(x, int)}
    return set()


def _tally(pairs, spans, frozen, fps):
    """The two film numbers and one share a row from (pair index, share-or-None) pairs: rows marked
    frozen are left out of the film's numbers and read None in "rows"."""
    spans = [(float(a), float(b)) for a, b in spans]
    fz = _frozen_set(frozen, len(spans))
    per, film = [[] for _ in spans], []
    for i, v in pairs:
        if v is None: continue
        t = (i + 0.5) / fps
        k = next((j for j, (a, b) in enumerate(spans) if a <= t < b or j == len(spans) - 1 and a <= t <= b), None)
        if k is None or k in fz: continue
        per[k].append(v); film.append(v)
    rows = [None if k in fz or not per[k] else round(float(np.median(per[k])), 2) for k in range(len(spans))]
    share, moments = _both(film)
    return {"share": share, "moments": moments, "rows": rows, "pairs": len(film)}



def _stream_pairs(path, fps):
    """(pair index, share) streamed from ffmpeg a frame at a time: a whole film is never held in memory."""
    proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(path), '-vf', f'fps={fps},scale={W}:{H}',
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    size, prev, i, buf = H * W * 3, None, 0, b""
    try:
        while True:
            chunk = proc.stdout.read(1 << 16)
            if not chunk: break
            buf += chunk
            while len(buf) >= size:
                g = _gray(np.frombuffer(buf[:size], np.uint8).reshape(H, W, 3)); buf = buf[size:]
                if prev is not None:
                    yield i, _pair(prev, g); i += 1
                prev = g
    finally:
        proc.stdout.close(); proc.wait(timeout=60)
    if i == 0: raise OSError(f"no frames could be read from {path}")


def measure(path, spans=None, frozen=(), fps=FPS):
    """The move measure of a finished silent film file (_tally over its streamed frames)."""
    if spans is None: spans = [(0.0, float("inf"))]
    return _tally(_stream_pairs(path, fps), spans, frozen, fps)


def under(got):
    """Is this film under MOVE_MIN or MOVE_MOMENTS?"""
    return got["share"] < min_share() - 1e-9 or got["moments"] < moments_min() - 1e-9


def weak_rows(got, spans, frozen=()):
    """The weakest rows first: measured, each under half of MOVE_MIN and longer than 0.8 s, frozen left out."""
    fz = _frozen_set(frozen, len(spans)); out = []
    for i, (a, b) in enumerate(spans):
        v = (got.get("rows") or [None] * len(spans))[i] if i < len(got.get("rows") or []) else None
        if v is None or i in fz or b - a <= 0.8 or v >= min_share() / 2 - 1e-9: continue
        out.append(i)
    return sorted(out, key=lambda i: (got["rows"][i], -(spans[i][1] - spans[i][0]), i))


def frozen_rows(rows):
    """[True where the row is marked frozen: a protected hold of the row or a beat, or a cutout freeze]."""
    out = []
    for r in rows or []:
        out.append(bool(isinstance(r, dict) and (SR.holds(r) or r.get("move") == "freeze")))
    return out


def _canon(v):
    v = str(v or "").strip().lower()
    return SR.ACTION_ALIASES.get(v, v)


def row_moves(row):
    """Does this row move the world by itself - a deed beyond standing, sitting or talking, or life
    behind it? The camera moving alone is not moving. (For a Short cut only from rows that move.)"""
    if not isinstance(row, dict): return False
    if row.get("own"): return True
    acts = [_canon(p.get("action") or p.get("pose")) for p in row.get("who") or [] if isinstance(p, dict)]
    acts += [_canon(b.get("action")) for b in row.get("beats") or [] if isinstance(b, dict)]
    if any(a and a not in SR.MOVE_QUIET for a in acts): return True
    for x in row.get("crowd") or []:
        if isinstance(x, dict) and _canon(x.get("deed")) not in ("", "stand", "sit", "freeze", "queue"): return True
    for x in row.get("animals") or []:
        if isinstance(x, dict) and _canon(x.get("action")) not in ("", "stand", "sit", "freeze", "sleep"): return True
    return False


def deed_of(row):
    """The row's main deed in words: the camera subject's (else the first person's, else a beat's), or 'none'."""
    if not isinstance(row, dict): return "none"
    who = [p for p in row.get("who") or [] if isinstance(p, dict)]
    cam = row.get("camera") if isinstance(row.get("camera"), dict) else {}
    for p in who:
        if str(p.get("person") or "") == str(cam.get("on") or "") and _canon(p.get("action")): return _canon(p["action"])
    for p in who:
        if _canon(p.get("action")): return _canon(p["action"])
    for b in row.get("beats") or []:
        if isinstance(b, dict) and _canon(b.get("action")): return _canon(b["action"])
    return "none"


def still_texts(rows, got, spans):
    """What is still weak, one line a row: 'still: row 4, deed talk, place kitchen'."""
    out = []
    for i in weak_rows(got, spans):
        r = rows[i] if isinstance(rows, (list, tuple)) and i < len(rows) and isinstance(rows[i], dict) else {}
        out.append(f"still: row {i + 1}, deed {deed_of(r)}, place {r.get('place') or r.get('set') or 'nowhere'}")
    return out


# ------------------------------------------------------------------ the lesson book: the three commonest stills
def _stills_of(obs):
    out = []
    for o in obs or []:
        for s in (o.get("stills") or []) if isinstance(o, dict) else []:
            if isinstance(s, dict): out.append((str(s.get("deed") or "none"), str(s.get("place") or "nowhere")))
            elif isinstance(s, str) and "still:" in s: out.append(("none", "nowhere"))
    return out


def record_stills(film_id, rows, got=None, spans=None, st=None):
    """Write what still tells nothing of one film into the lesson book (whatifs/lessons.py, one
    observation of the moves kind) and return its lines: 'rows' may be the plain texts, or dicts
    {row, deed, place, text} (the viewer's tells). Never raises: the film's record carries them too."""
    if isinstance(rows, (list, tuple)) and rows and all(isinstance(x, dict) for x in rows):
        texts = [str(x.get("text") or "") for x in rows]
        made = [{"row": str(x.get("row") or ""), "deed": str(x.get("deed") or "none"),
                 "place": str(x.get("place") or "nowhere")} for x in rows]
    else:
        texts = still_texts(rows, got, spans) if got is not None and spans is not None else \
            [str(x) for x in rows] if isinstance(rows, (list, tuple)) else []
        made = []
        for t in texts:
            row = re.search(r"\brow (\d+)", t); deed = re.search(r"\bdeed (\S+)", t); place = re.search(r"\bplace (.+)$", t)
            made.append({"row": row.group(1) if row else "", "deed": deed.group(1).rstrip(",") if deed else "none",
                         "place": place.group(1).strip() if place else "nowhere"})
    try:
        from whatifs import lessons as LS
        from whatifs.core import iso, now_utc
        LS._save_obs(f"moves:{film_id}", {"from": "moves", "ref": str(film_id), "ts": iso(now_utc()), "stills": made}, st=st)
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"move law: the still rows could not be written in the lesson book ({scrub(e)[:100]})", "WARN")
    return texts


def commonest(n=3, st=None):
    """The three commonest stills on record, as lines for the next film's row writer ('still: deed X, place Y (n)')."""
    try:
        from whatifs import lessons as LS
        obs = LS._load_obs("moves", st=st)
    except Exception:
        return []
    counts = collections.Counter(_stills_of(obs))
    return [f"still: deed {d}, place {p} ({c})" for (d, p), c in
            sorted(counts.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))[:max(0, int(n))]]


def writer_lines(st=None):
    """The commonest stills told to the next film's row writer (in stagewrite.shots_system, switch on)."""
    return commonest(3, st) if on() else []
