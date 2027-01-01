"""Where would you leave: one look at a finished story film after the judge's pass - the second a bored stranger swipes away, and why; a note, never a hold. See docs/CURRENT/SYSTEM.md."""
# JOB 62 part 1 (24 Dec 2026): from 31 December the pipeline runs for years with nobody watching; the films themselves say where they lose people. ONE look a film (models.ask_video, the cheap
# Flash road, the small copy of its master sent inline, no title, no script), asked by the public door right after the judge's pass (publicdoor._leave). Its answer is a note on the Short's
# record (Specials column stranger, moment "leave"), a line of the Sunday reading (digests.own_lines) and ONE line for the next story's writer (storyshort.ask_words): the last LAST_N answers.
# Its price is the line LINE of the film's own bill (storyrun.lines; paid once the film exists: governor.TRIAL_AFTER). It never holds, never raises, never looks twice at one film.
from __future__ import annotations
import datetime as dt, json, os, tempfile
from whatifs.core import FAKE, S, iso, log, now_utc, parse_iso, scrub, store
from whatifs import hitshape as HS

LINE = "leave_look"              # the cost line's key
MOMENT = "leave"                 # its place on the Short's record (column stranger)
LAST_N = 5                       # the answers the next story's writer reads
IN_TOK, OUT_TOK, THINK = 600, 400, 600      # an ESTIMATE: the question in, the answer and the thinking out (the film's seconds are priced on top: STRANGER_VIDEO_TOK_S)
SYSTEM = ("You are a stranger scrolling short videos on a phone, thumb on the screen. You are given ONE video and nothing else: no title, no description, no script. "
          "Watch it with its sound, as it is. Answer ONLY from what you saw and heard. Return JSON only, exactly this form: "
          '{"leave_s": <the ONE second at which you would swipe away; null when you would watch it to the end>, "why": "<why there, one short sentence>", ' + HS.FORM + "}")      # JOB 62 part 2: the four answers a hit gets
ASK = "The video is attached: at which second do you swipe away, and why?"
FAKE_ANSWER = {"leave_s": None, "why": "Offline: nobody looked."}


def on(): return S("LEAVE_LOOK_ON", bool) and S("REPEAT_JUDGES_ON", bool)      # V1: a note that repeats where the film judge and the viewer would leave

def inr(seconds=None):
    """The planned rupees of one look: the film's seconds at the stranger's tokens a second, the question in, the answer and the thinking out, at Flash's cells of the day."""
    from whatifs import models as M, storyrun as RUN
    i, o = M._flash_cells(); sec = float(seconds or RUN.MEAN["seconds"])
    return round(((sec * S("STRANGER_VIDEO_TOK_S", float) + IN_TOK) * i + (OUT_TOK + THINK) * o) / 1e6 * S("USD_INR", float), 2)

def _row(sid): return next((r for r in store().rows("Specials") if str(r.get("id") or "") == str(sid) and r.get("kind") == "short"), None)

def _rec(row):
    try: d = json.loads((row or {}).get("stranger") or "{}")
    except ValueError: d = {}
    return d if isinstance(d, dict) else {}

def _master(row, path):
    from whatifs import release as REL
    return REL.master(row, path)[0]

def _small(p, wd):
    from whatifs import stranger as STRG
    return STRG.small_copy(p, os.path.join(wd, "leave.mp4"))

def _seconds(p):
    from whatifs import filmjudge as FJ          # read, never changed
    return float(FJ._duration(p))

def read(ans, secs=None):
    """The answer in code's words: {"status": "read", "answer": {"leave_s": seconds or None, "why"}} or {"status": "unread", ...}."""
    if not isinstance(ans, dict) or "leave_s" not in ans: return {"status": "unread", "why": "no answer could be read", "answer": None}
    v = ans.get("leave_s")
    if v is None: at = None
    else:
        try: at = round(max(0.0, float(v)), 1)
        except (TypeError, ValueError): return {"status": "unread", "why": "its second could not be read", "answer": None}
        if secs and at > float(secs) + 1: return {"status": "unread", "why": "its second lies past the film's end", "answer": None}
    out = {"leave_s": at, "why": " ".join(str(ans.get("why") or "").split())[:160]}
    if secs and (shape := HS.read(ans, secs)): out["shape"] = shape      # JOB 62 part 2: our film beside the week's hits
    return {"status": "read", "why": "", "answer": out}

def after_pass(sid, path=None, now=None):
    """ONE look at a story film the judge passed: the answer on its record, or None when it was not asked (no story, off, asked before, no money). Never raises, holds nothing."""
    try:
        row = _row(sid)
        from whatifs import storyshort as ST
        if not row or not ST.told(row) or not on() or MOMENT in _rec(row): return None
        from whatifs import governor as G, models as M
        if G.production_room_inr() < inr(): log(f"{sid}: where a stranger would leave was not asked - the month's production money does not hold its look", "WARN", sid); return None
        wd = tempfile.mkdtemp(prefix="leave_"); res = {"status": "unread", "why": "the film could not be looked at", "answer": None}
        try:
            p = _master(row, path); secs = _seconds(p)
            res = read(M.ask_video(SYSTEM, ASK, _small(p, wd), episode=sid, role="gem_flash", fake=FAKE_ANSWER if FAKE else None, max_tokens=OUT_TOK + THINK, think=THINK), secs)
        except Exception as e: res["why"] = f"the film could not be looked at: {scrub(e)[:100]}"
        d = _rec(_row(sid)); d[MOMENT] = dict(res, at=iso(now or now_utc()))
        store().update("Specials", "id", sid, {"stranger": json.dumps(d, separators=(",", ":"), ensure_ascii=True)})
        log(f"{sid}: where a stranger would leave - {res['status']}; a note, it holds nothing", "INFO", sid, public=f"{sid}: where a stranger would leave - {res['status']}")
        return res
    except Exception as e: log(f"{sid}: where a stranger would leave was not asked ({scrub(e)[:120]})", "WARN", sid); return None

def _asked():
    """[(when, title, answer, row)] of every film asked, oldest first."""
    out = []
    for r in store().rows("Specials"):
        x = _rec(r).get(MOMENT)
        if isinstance(x, dict) and x.get("status") == "read" and isinstance(x.get("answer"), dict): out.append((str(x.get("at") or ""), " ".join(str(r.get("title") or r.get("id") or "").split())[:80], x["answer"], r))
    return sorted(out, key=lambda t: t[0])

def answers():
    """[(when, title, answer)] of every film asked, oldest first."""
    return [a[:3] for a in _asked()]

def real(row, lives=None):
    """JOB 65 part 2: the REAL figures of a film, read from its row of tab Lifetime (YouTube's own numbers, lifetime._read): how many of 100 views played on
    past the first moment (lifetime.standin), between which two read seconds the most viewers left (its watching curve), the share of it watched
    (averageViewPercentage, by views). Only what was read is said; "" = no row, or too few views for a share (lifetime.share_ok): then the guess stands."""
    from whatifs import core, lifetime as LIFE
    r = next((x for x in (core.safe_rows(LIFE.TAB) if lives is None else lives) if str(x.get("video_key") or "") == str((row or {}).get("id") or "")), None)
    d = LIFE._js((r or {}).get("days") or "[]") or []; v = sum(LIFE._n(x[1]) for x in d)
    if not r or not v or not LIFE.share_ok(v): return ""
    said = []
    if (s := LIFE.standin(r)): said.append(f"{s['glance']} of 100 views played on past the first moment")
    h = LIFE._js(r.get("held")); end = LIFE._n((row or {}).get("sec"))
    pts = [(float(k), LIFE._n(h[k])) for k in ("1", "3", "5") if h.get(k) is not None]
    if isinstance(h.get("turn"), list) and len(h["turn"]) == 2: pts.append((LIFE._n(h["turn"][0]), LIFE._n(h["turn"][1])))
    if h.get("end") is not None and end > 0: pts.append((end, LIFE._n(h["end"])))
    pts = sorted(set(pts))
    if len(pts) >= 2:
        a, b = max(zip(pts, pts[1:]), key=lambda p: p[0][1] - p[1][1])
        if a[1] > b[1]: said.append(f"most viewers left between second {a[0]:g} and second {b[0]:g} ({a[1]:.0f} of 100 who began it, then {b[1]:.0f})")
    if any(len(x) > 3 for x in d): said.append(f"{100 * sum(LIFE._n(x[3]) for x in d if len(x) > 3) / v:.0f}% of it watched on average")
    return ", ".join(said)

def _said(title, a): return f"'{title}' " + (f"at {a['leave_s']:g} s" if a.get("leave_s") is not None else "watched to the end") + f" ({a.get('why') or 'no reason given'})"

def real_line():
    """1 Jan 2027: what viewers really did with our last LAST_N Shorts that have figures; asked of nobody, paid for nowhere, so it stands also while the guess (on) is switched off. "" = no figures yet."""
    from whatifs import core, lifetime as LIFE
    lives = core.safe_rows(LIFE.TAB); got = []
    for r in reversed([r for r in core.safe_rows("Specials") if r.get("kind") == "short"]):
        if (rl := real(r, lives)): got.append(f"'{' '.join(str(r.get('title') or r.get('id') or '').split())[:80]}' REAL figures: {rl}")
        if len(got) == LAST_N: break
    return ("WHERE OUR LAST FILMS LOST VIEWERS - real figures: " + "; ".join(reversed(got)) + ".") if got else ""

def writer_line():
    """ONE line for the next story's writer: where a stranger left our last LAST_N films. "" = none asked yet: the order is what it was. JOB 65 part 2: a
    film with REAL figures (real) is shown by them and its guess is not; one without is shown by the guess, named as a guess."""
    from whatifs import core, lifetime as LIFE
    if not on(): return real_line()
    got = _asked()[-LAST_N:]; lives = core.safe_rows(LIFE.TAB) if got else []
    def one(t, a, r):
        rl = real(r, lives)
        return f"'{t}' REAL figures: {rl}" if rl else f"'{t}' a guess, no real figures yet: " + _said(t, a)[len(t) + 3:]
    return ("WHERE OUR LAST FILMS LOST VIEWERS - real figures where YouTube has them, else where an AI stranger guessed he would swipe away (a hint, never a rule): " + "; ".join(one(t, a, r) for _w, t, a, r in got) + ".") if got else ""

def week_line(now=None):
    """The Sunday reading: one line of this week's answers, [] for none."""
    now = now or now_utc(); since = now - dt.timedelta(days=7)
    got = [(t, a) for w, t, a in answers() if (p := parse_iso(w)) and since <= p <= now]
    return [("Where a stranger would leave this week's films: " + "; ".join(_said(t, a) for t, a in got) + ".")] if got else []
