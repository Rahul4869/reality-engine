"""The clip eye: each bought clip of a form-D Short is checked and looked at before it is laid into the film; a no is one more take, then its picture moves. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, time
from whatifs.core import S, iso, log, now_utc, scrub, store

# THE FREE CHECKS (P1_RULING, D). `changed` = the share of the picture that is another picture after so many seconds (a point counts from CHANGE_GREY grey steps on). MEASURED
# 22 Dec 2026 on three of our own real clips (data/judge_bases): 16.6, 21.0 and 28.6% by 1.5 s, 2.7, 6.6 and 8.9% by 0.5 s; a still file with or without grain: 0 and 0.
CHANGE_GREY, WIDE = 12, 180
FROZEN_S, FROZEN_PCT = 1.5, 3.0      # the ruling's own line: under 3% changed by second 1.5 = frozen
LATE_S, LATE_PCT = 0.5, 1.0          # the ruling: scene 0 moves by half a second - under a third of the slowest real clip's 2.7%
# THE SECOND TAKE (P1_MOTION, D). The share of clips right at once a Short is priced with: our own of the last RATE_DAYS days once RATE_CLIPS are measured (rate), FIRST_RATE before. The
# second takes that leaves, at least one, are what the estimate holds AND the most a Short may buy (again_most; costguard.lines, clip_retake): a bad day of the maker never pays
# more than was asked of the month, and good clips give the money back to moving pictures.
FIRST_RATE, RATE_LOW, RATE_CLIPS, RATE_DAYS = 0.70, 0.5, 10, 30
FINISH_MIN = 12.0                    # minutes of the job kept for the sound, the join, the file's own checks and the hand-over: no look and no second take is begun past them
LOOK_S = 60                          # the most seconds one look may take; slower, no more looks at this Short's clips (as shorts2.PICTURE_LOOK_S)
MARK = "short_clip_look"             # the looks' own mark on Cost_Log (core.cost_mark)
MOMENTS = 6
SAYS = {"broken": "a file that cannot be read", "shape": "another shape than its picture", "frozen": "it does not move", "late": "it stands still for its first half second", "dark": "its first frame is darker than its picture"}
MORE = {"frozen": "The movement is strong, clear and steady from the very first frame to the last. ", "late": "The movement is already under way in the very first frame. "}      # in FRONT of the words of a second take
CALM = "The figure keeps exactly the body, face and clothes of the picture and moves calmly and little; wind, dust and light do the moving. "      # ... after a look's no
EYE = ('You check one short moving clip of a vertical video before it is used. Picture 1 is the still it was made from. Picture 2 shows six moments of the clip in order, left to right, top row first. '
       'The scene is meant to show: "{scene}". What is meant to happen is never a fault, however impossible; nor are the drawing style, wind, dust, water, smoke, blur from fast movement, or a part that is hidden or '
       'outside the frame. Answer three questions about picture 2, true or false: 1. whole - every person or animal keeps the one body of picture 1 in all six moments: one head, its own arms, hands and legs, the same '
       'clothes (true when there is no person or animal). 2. grown - something grows on a body or a thing that was not there: another arm, hand, leg, head or a second copy of the person. 3. melted - a face, hand, body '
       'or solid thing melts, smears or bends as no real one can. Say true to 2 or 3 only when you can point at it. '
       'Return ONLY JSON: {{"whole": true, "grown": false, "melted": false, "why": "where and in which moment, at most 12 words"}}')


def on(): return S("SHORT_CLIP_LOOK_ON", bool)

def rate(now=None):
    """The share of bought clips that were right at once (shorts2._note_clips, on the Shorts' rows), RATE_LOW at least; FIRST_RATE while too few are measured or the rows cannot be read."""
    import datetime as dt, json
    since = iso((now or now_utc()) - dt.timedelta(days=RATE_DAYS)); n = right = 0
    try:
        for r in store().rows("Specials"):
            if r.get("kind") != "short" or str(r.get("ts") or "") < since or '"clips"' not in str(r.get("steps") or ""): continue
            c = json.loads(r["steps"]).get("clips"); n, right = (n + int(c["n"]), right + int(c["first"])) if isinstance(c, dict) else (n, right)
    except Exception as e: log(f"the clips' first-try rate was not read ({type(e).__name__}): {FIRST_RATE:g} is taken", "WARN"); return FIRST_RATE
    return max(RATE_LOW, right / n) if n >= RATE_CLIPS else FIRST_RATE

def again_most(n, now=None):
    """The second takes a Short of `n` bought clips is priced with and may buy: rate() of them are right at once, and one is always there."""
    return max(1, round(n * (1.0 / rate(now) - 1.0))) if n > 0 else 0

# ------------------------------------------------------------------ code, Rs 0
def _frames(clip, upto=None):
    """([its frames in colour], frames a second) of a clip, at most `upto` seconds of it; ([], 0) when it cannot be read."""
    import cv2
    cap = cv2.VideoCapture(str(clip)); fps = float(cap.get(cv2.CAP_PROP_FPS) or 0) or 24.0; out = []
    while upto is None or len(out) <= upto * fps:
        ok, f = cap.read()
        if not ok: break
        out.append(cv2.resize(f, (360, max(2, round(f.shape[0] * 360 / f.shape[1]))), interpolation=cv2.INTER_AREA))
    cap.release(); return out, fps if out else 0.0

def _grey(f):
    import cv2
    return cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (WIDE, max(2, round(f.shape[0] * WIDE / f.shape[1]))), interpolation=cv2.INTER_AREA).astype("int16")

def _changed(v, fps, t):
    import numpy as np
    return 100.0 * float(np.mean(np.abs(_grey(v[min(len(v) - 1, int(t * fps))]) - _grey(v[0])) > CHANGE_GREY))

def changed(clip):
    """{second: % of the picture that changed by then} of a clip file, at the two moments the checks read."""
    v, fps = _frames(clip, FROZEN_S + 0.2); return {t: round(_changed(v, fps, t), 1) for t in (LATE_S, FROZEN_S)} if v else {}

def code_fault(clip, img, first, sec=None):
    """What code finds wrong with a bought clip beside the picture it starts on: 'broken', 'shape', 'frozen', 'late' (only of the Short's first scene), 'dark'
    (its first frame more than shortseat.FIRST_MARGIN grey steps under its picture: the loss frame 1's own floor allows for) - or ''."""
    import cv2
    from whatifs import clips as CL
    from whatifs.org import shortseat as SEAT
    v, fps = _frames(clip, FROZEN_S + 0.2); pic = cv2.imread(str(img))
    if len(v) < 2: return "broken"
    if not CL.shape_ok(clip, img)[0]: return "shape"
    if _changed(v, fps, FROZEN_S) < FROZEN_PCT: return "frozen"
    if first and _changed(v, fps, LATE_S) < LATE_PCT: return "late"
    return "dark" if pic is not None and float(cv2.cvtColor(pic, cv2.COLOR_BGR2GRAY).mean()) - float(cv2.cvtColor(v[0], cv2.COLOR_BGR2GRAY).mean()) > SEAT.FIRST_MARGIN else ""

# ------------------------------------------------------------------ one cheap look
def judged(r):
    """CODE's verdict on one answer: '' = nothing found, else the fault in the look's words; None = an answer that cannot be read."""
    if not isinstance(r, dict) or not all(isinstance(r.get(k), bool) for k in ("whole", "grown", "melted")): return None
    no = [w for w, bad in (("not whole", not r["whole"]), ("something grew", r["grown"]), ("something melted", r["melted"])) if bad]
    return " and ".join(no) + f" ({' '.join(str(r.get('why') or 'no reason given').split())[:100]})" if no else ""

def _sheet(v):
    """The six moments as ONE picture: three across, two down."""
    import cv2, numpy as np
    k = [v[round(j * (len(v) - 1) / (MOMENTS - 1))] for j in range(MOMENTS)]; half = MOMENTS // 2
    return cv2.imencode(".jpg", np.vstack([np.hstack(k[:half]), np.hstack(k[half:])]), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()

def look(clip, img, sec, scene, ep, t):
    """ONE look (models.ask_vision) at the part of the clip its scene shows. judged()'s answer; None when nobody could look or the answer cannot be read:
    the clip is then kept - the finished film's judge still sees it. Too slow = no more looks at this Short's clips (t['eye'] False)."""
    import base64, cv2, threading
    from whatifs import models as M
    from whatifs.core import COST_MARK, cost_mark
    got = {}; mk = getattr(COST_MARK, "name", "")
    def ask():
        try:
            still = cv2.imread(str(img)); still = cv2.resize(still, (540, round(still.shape[0] * 540 / still.shape[1])), interpolation=cv2.INTER_AREA)
            pics = [cv2.imencode(".jpg", still, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes(), _sheet(_frames(clip, sec)[0])]
            words = " ".join(str(scene or "").split()).replace('"', "'").encode("ascii", "ignore").decode()[:400]
            with cost_mark(f"{mk}:{MARK}" if mk else MARK): got["r"] = M.ask_vision("You look at one moving clip of a short vertical video. Judge only what you see.", EYE.format(scene=words), [("image/jpeg", base64.b64encode(b).decode()) for b in pics], episode=ep)
        except Exception as e: got["e"] = e
    th = threading.Thread(target=ask, name=f"clip-eye-{ep}", daemon=True); th.start(); th.join(LOOK_S)
    if th.is_alive(): t["eye"] = False
    r = judged(got.get("r"))
    if r is None: log(f"Short {ep}: a clip was not looked at ({'no answer in ' + str(LOOK_S) + ' s' if th.is_alive() else scrub(got['e'])[:100] if 'e' in got else 'no answer that can be read'}) - kept as bought", "WARN", ep)
    return r

# ------------------------------------------------------------------ a clip is settled
def start(shots, kept, unread):
    """The Short's tally, before its first clip is bought: how many clips it will buy, the second takes left, what was found."""
    n = sum(1 for s in shots if s.get("src") not in ("loop", "same") and s.get("type") != "still" and s["i"] not in kept and s["i"] not in unread)
    return {"todo": n, "left": again_most(n), "done": 0, "t0": time.time(), "eye": True, "n": 0, "first": 0, "mended": 0, "still": 0}

def _time(t, more):
    """Is there time in the job for `more` further buys beside the clips still to come - each as long as this Short's own took so far?"""
    from whatifs import shorts2 as SH
    left = SH.time_left_min(); return left is None or left - FINISH_MIN >= (max(0, t["todo"] - t["done"]) + more) * (time.time() - t["t0"]) / 60.0 / max(1, t["done"])

def _money(ep, brk):
    """The money door of a second take: the clip and its look (a push or breakout Short pays from its own part, as its pictures do)."""
    from whatifs import costguard as CG, governor as G, looks as LK, push as PU, shorts2 as SH
    est = LK.clip_usd() * S("USD_INR", float) + CG.hook_call_inr("clip"); return G.extras_allowed(est, kind=PU.kind(ep)) if brk else SH._budget_ok(est)

def _no(clip, s, img, sec, ep, t, tell=True):
    """(what is wrong with a take: '' nothing, None nobody could say; is it code's own finding)."""
    f = code_fault(clip, img, not s["i"], sec)
    if f: return f, True
    return (look(clip, img, sec, s.get("picture") or s.get("said"), ep, t) if t["eye"] and _time(t, 0) else None), False

def settle(t, s, img, clip, sec, ep, brk, buy):
    """The clip just bought for shot `s` (its picture `img`, `sec` seconds of it shown): checked by code, then looked at. A no = ONE more take - buy(path, the words in front,
    the seed's tail) - while the Short's second takes, the month's money and the job's time allow it; still a no, or none allowed = False: the picture moves by code instead.
    Returns (does a clip stand, the clips bought here). Nothing here raises for a bad clip, a refused take or a look that fails: the Short goes on."""
    t["done"] += 1; no, code = _no(clip, s, img, sec, ep, t)
    if no is None: return True, 0                              # nobody could say: kept, and not counted - the rate is of real answers only
    t["n"] += 1
    if not no: t["first"] += 1; return True, 0
    said = SAYS.get(no, no); why, got = "", 0
    if t["left"] <= 0: why = "its second takes are used up"
    elif not _time(t, 1): why = "too little of the job's time is left"
    else:
        ok, w = _money(ep, brk)
        if not ok: why = f"the month's money refused a second take ({w})"
    if not why:
        t["left"] -= 1; d = os.path.join(os.path.dirname(clip), "again"); os.makedirs(d, exist_ok=True); new = os.path.join(d, os.path.basename(clip))
        try:
            buy(new, MORE.get(no, "" if code else CALM), "|again"); got = 1; no2, _c = _no(new, s, img, sec, ep, t)
            if not no2: os.replace(new, clip); t["mended"] += 1; log(f"Short {ep}: the clip of shot {s['i'] + 1} was bought once more ({said}) - the second take is used", "INFO", ep); return True, got
            why = f"the second take: {SAYS.get(no2, no2)}"
        except Exception as e: why = f"no second take came ({type(e).__name__}: {scrub(e)[:100]})"
    t["still"] += 1; log(f"Short {ep}: the clip of shot {s['i'] + 1} is not used ({said}; {why}) - its picture is moved by code instead", "WARN", ep); return False, got
