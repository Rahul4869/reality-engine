"""FREE MOTION: a form-D Short's clips from an open model on Modal's monthly free credit; today's maker makes every shot it does not bring home. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import atexit, base64, datetime as dt, hashlib, io, json, math, os, re, shutil, signal, subprocess, sys, tempfile, time, types, zlib
from whatifs.core import FAKE, S, WORK, cost, iso, log, now_utc, parse_iso, set_setting, store
from whatifs import cloud_motion as CM, cloud_pictures as CP

TAB = "Free_Motion"
CLIENT = "1.7.1"                    # Modal's client, in a folder of its own (special.yml, free_motion.yml): nothing of it touches the pipeline's packages
KEYS = ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
SIFT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "takepick.py")
SMOOTH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud_smooth.py")      # the pictures between, made on the clip machine (SMOOTH_CLIPS_ON)
LIMIT_MARGIN_USD = 1.5             # so far under Modal's own limit the program stops: what runs is counted a little later than it is used
CREDIT_USD = 30.0                   # Modal's credit a month (modal.com/pricing, 22 Dec 2026): no cell can lift the stop above it
LIMIT_MIN = 20                      # the longest a Short ever waits for its free clips
BUSY_S = 300                        # no machine by then: today's maker
PROOF_USD, PROOF_MIN = 1.50, 40     # the proof's own stop, and its own time (the weights may have to be brought first)
PROOF_FELT_USD = 0.95               # the stop of the felt film's proof: two scenes, one edit, one clip and one that goes on from it
PROOF_STILLS = (("data/story/style/flow_until_2jan_0930.jpg", "The woman with the long braid leans back and pulls the rope hard, the man in the long dark coat throws his head round. The camera stands still."),      # the machine gets the upright middle of it: these are the people who stand there
                ("data/story/style/flow_until_2jan_0930.jpg", "Wind blows along the quay, the man's red scarf and the woman's braid stir in it, the water behind them rises and falls. The camera moves slowly closer."),
                ("data/story/style/flow_until_2jan_0930.jpg", "The man in the long dark coat takes one step closer and looks aside; the woman holds the rope and raises her eyes to him. The camera moves slowly closer."))


def month(): return now_utc().strftime("%Y-%m")            # Modal's billing month is the calendar month in UTC
def on(): return S("FREE_MOTION_ON", bool) and " pass " in str(S("FREE_MOTION_PROOF") or "")
def free_usd(): return max(0.0, min(CREDIT_USD, S("FREE_MOTION_USD_MONTH", float)))
def stop_usd():
    """The month's stop. FREE_MOTION_PAID_ON (off as it ships; it needs a spend limit above 0 at Modal, which only the owner sets): past the free credit the machines are paid for, as far as this month's budget goes."""
    if not S("FREE_MOTION_PAID_ON", bool): return free_usd()
    from whatifs import governor as G
    return min(most_usd(), max(free_usd(), booked_usd()) + max(0.0, G.production_room_inr()) / S("USD_INR", float))      # open rows are a reservation: they count in used_usd, never here

def most_usd():
    """The most dollars of the machine's use in a month, free and paid together: what Modal lets the account use (limit_usd), never under the free credit."""
    return max(free_usd(), limit_usd())

def limit_usd():
    """What Modal itself lets this account use in a month, its free credit in it (cell FREE_MOTION_LIMIT_USD), less a margin: past it every machine is refused, so no film may count with it."""
    try: return max(0.0, S("FREE_MOTION_LIMIT_USD", float) - LIMIT_MARGIN_USD)
    except (TypeError, ValueError): return free_usd()

# ------------------------------------------------------------------ the count, in the Sheet
def _n(v, bad):
    try: return max(0.0, float(v))
    except (TypeError, ValueError): return bad

def _rows():
    """The runs on record. A Sheet older than this tab gets it here; one that cannot be read raises, and then nothing is started."""
    CM.set_mem(mem_gib())      # every sum about the machine begins here
    try: return store().rows(TAB)
    except Exception: store().ensure_tabs(); return store().rows(TAB)

MEM_STARTS, MEM_CLIPS = 3, 6      # so many starts with so many clips each must have said what they held before less is asked for
def _mem():
    """{"most": the most GiB a start ever held, "n": how many said it, "full": the month in which a machine with less memory broke}, from the cell FREE_MOTION_MEM."""
    try: d = json.loads(str(S("FREE_MOTION_MEM") or "{}")); return d if isinstance(d, dict) else {}
    except Exception: return {}

def mem_gib():
    """The memory the film machine is asked for: the most its starts really held and 15 in a hundred more, up to the next 8 GiB. All of it (CM.MEM_FULL) until MEM_STARTS starts have said it, and for the rest of a month in which one broke with less.
    The real bill falls by about 7 in 100 at most; no film is counted on it before those starts (cloud_motion.rate_of)."""
    d = _mem()
    try: most, n = float(d.get("most") or 0), int(d.get("n") or 0)
    except (TypeError, ValueError): return CM.MEM_FULL
    return CM.MEM_FULL if n < MEM_STARTS or not most > 0 or d.get("full") == month() else min(CM.MEM_FULL, 8 * math.ceil(most * 1.15 / 8 - 1e-9))

def _mem_seen(r, asked, first=True):
    """A start's report: what it held is remembered; one that broke or was started twice with less than all the memory (asked) gives all of it back to this month, whatever broke it: a machine killed for its memory cannot say so."""
    try:
        d = _mem(); was = dict(d); held = (r.get("mem") or {}).get("ram")
        if isinstance(held, (int, float)) and held > 0 and len(r.get("takes") or []) >= MEM_CLIPS: d.update(most=max(float(d.get("most") or 0), float(held)), n=int(d.get("n") or 0) + bool(first))      # a start that serves several orders is one start
        if asked < CM.MEM_FULL and int(r.get("starts") or 0) and r.get("why") in ("crash", "restart"): d["full"] = month(); log(f"the film machine broke with {asked} GiB of memory: it gets {CM.MEM_FULL} again until the month ends", "WARN")
        if d != was: set_setting("FREE_MOTION_MEM", json.dumps(d))
    except Exception as e: log(f"what the film machine held was not kept ({type(e).__name__})", "WARN")

def used_usd(rows=None): return sum(_n(r.get("usd"), CM.USD_RUN_MOST) for r in (_rows() if rows is None else rows) if str(r.get("month")) == month())

def booked_usd(but=""):
    """The month's dollars that are in the books: an open row is only a reservation, its paid part is booked when it is shut."""
    return used_usd([r for r in _rows() if r.get("state") != "open" and str(r.get("run")) != but])

DEAD_H, KILLED = 7, "its job was killed"      # longer than any job lives (GitHub ends one after six hours): a row still open then is nobody's any more
def settle_dead():
    """The rows of killed jobs, which nobody else ever closes: each stood at its order's most for good, and a film lost its machine money to it. It is closed at what the account's own meter has beyond the
    closed rows: never less than the run can have cost, never more than its most. Its paid part goes into the books. A meter nobody can read leaves them open. The meter knows the running month alone:
    a row of a month before (a job killed on its last day) is closed at its most, and booked beside its own month's dollars."""
    try:
        gone = [r for r in _rows() if r.get("state") == "open" and (t := parse_iso(r.get("ts"))) and (now_utc() - t).total_seconds() >= DEAD_H * 3600]
        m = _meter() if any(str(r.get("month")) == month() for r in gone) else None
        for r in gone:
            mine = str(r.get("month")) == month(); was = booked_usd() if mine else sum(_n(x.get("usd"), CM.USD_RUN_MOST) for x in _rows() if str(x.get("month")) == str(r.get("month")) and x.get("state") != "open"); usd = _n(r.get("usd"), CM.TAKES_USD_MOST)
            if mine and m is None: continue
            if mine: usd = min(usd, max(0.0, m - was))
            usd = round(usd, 4)
            if store().update(TAB, "run", r["run"], {"state": "closed", "usd": usd, "why": KILLED, "closed": iso()}): _money(was, usd, r.get("ep"))
    except Exception as e: log(f"the rows of killed machine jobs were not closed ({type(e).__name__}): they stay at their most", "WARN")

def spent_usd(ep, rows=None): return sum(_n(r.get("usd"), CM.TAKES_USD_MOST) for r in (_rows() if rows is None else rows) if str(r.get("ep")) == str(ep))      # of every month

def _meter():
    """What the account's own meter says this month has cost, in US dollars: it knows the runs made by hand too. The client is asked, no machine. None = it cannot be read."""
    if not (all(os.environ.get(k) for k in KEYS) and _py()): return None
    d = tempfile.mkdtemp(prefix="fc_")
    try:
        with open(os.path.join(d, "in.json"), "w") as f: json.dump({"what": "meter"}, f)
        _child(d, 60, 0.0)
        with open(os.path.join(d, "report.json")) as f: return float(json.load(f)["usd"])
    except (OSError, ValueError, KeyError, TypeError): return None
    finally: shutil.rmtree(d, ignore_errors=True)

def credit_left():
    """What the month's stop still has, in US dollars: by the tab's count, or by the account's own meter where that leaves less."""
    return stop_usd() - max(used_usd(), _meter() or 0.0)

def freed_inr():
    """The rupees this month's free clips did not cost (each at today's maker's price). governor.production_room_inr takes them out of what production
    may plan with: the clips' share would else turn them into more clips by itself. 0 while the switch is off."""
    if not on(): return 0.0
    try: return sum(_n(r.get("freed_inr"), 0.0) for r in store().rows(TAB) if str(r.get("month")) == month())
    except Exception: return 0.0

def month_usd(shorts, secs, sharp_s=0.0):
    """What a month of `shorts` Shorts with `secs` seconds of clips each costs, `sharp_s` of them at 720 x 1280 (measured figures, one start a Short)."""
    a, b = CM.GEN[(480, 832)], CM.GEN[(720, 1280)]
    return CM.RATE * shorts * (CM.BOOT + CM.LOAD_S + (secs - sharp_s) * a + sharp_s * b)

# ------------------------------------------------------------------ one run
def _size(j): return (720, 1280) if float(j["start"]) < S("FREE_MOTION_SHARP_S", float) else (480, 832)
def _need_s(jobs): return CM.need_s(jobs)
def _most_usd(jobs, room): return min(room, CM.USD_RUN_MOST, _need_s(jobs) * 1.6 * CM.RATE)      # room for every clip to be made twice

def _limit_s():
    """Seconds the free clips may take: LIMIT_MIN, and never what today's maker, the checks and the hand-over still need of the job's own clock."""
    from whatifs import shorts2 as SH
    left = SH.time_left_min(); return 60.0 * (LIMIT_MIN if left is None else min(LIMIT_MIN, left - SH.MAKE_MIN))

FILM_MIN = 42                        # minutes: every view of a painted film moves (about 330 clips are half an hour of the machine)
def _film_limit_s():
    """Seconds a painted film's clips may take: nothing dear comes after them in their job but the start of the drawing machines."""
    from whatifs import shorts2 as SH
    left = SH.time_left_min(); return 60.0 * (FILM_MIN if left is None else min(FILM_MIN, left - 6))

def _py():
    """The client's own Python ('' = none here, and offline always none: a rehearsal never reaches the real machine)."""
    p = os.path.join(os.path.expanduser("~"), "modal-client", "bin", "python"); return p if not FAKE and os.path.isfile(p) else ""

def _env(): return {k: os.environ[k] for k in ("PATH", "HOME", "LANG") + KEYS if os.environ.get(k)}      # the two keys and no other: whatever the client does, it holds nothing else of his

def _interrupt(p): p.terminate() if os.name == "nt" else p.send_signal(signal.SIGINT)      # Windows knows no such signal: there it is ended

def _lay(d):
    for f in (CM.__file__, CP.__file__, SIFT, SMOOTH):                                      # the sift (part P) runs inside the clip machine; not in this tree = nothing is thrown out there
        if os.path.isfile(f): shutil.copy(f, os.path.join(d, os.path.basename(f)))

ENDS_S = 30      # so long a client that was told to end may take to let go of its machine
def _child(d, limit, allow, script="cloud_motion.py", tick=None):
    """The client in a process of its own: alone in its folder, with the two keys only, and all it prints goes nowhere (its lines hold the name of his
    workspace, and this repository's logs are public). True = it ended by itself in its time; else it was interrupted, then ended. tick = called while it works; where it answers True the client is told to end now, and has its time to close the machine and count it."""
    _lay(d); no = subprocess.DEVNULL; p = subprocess.Popen([_py(), script, d], cwd=d, env=dict(_env(), FREE_MOTION_ALLOW=f"{allow:.4f}", FREE_MOTION_MEM=str(CM.MEM)), stdin=no, stdout=no, stderr=no, start_new_session=True)
    try:
        end = time.time() + limit
        while tick and p.poll() is None and time.time() < end:
            if tick(): _interrupt(p); p.wait(ENDS_S); return False
            time.sleep(0.1)
        p.wait(max(0.0, end - time.time())); return True
    except subprocess.TimeoutExpired: return False
    finally:
        if p.poll() is None:
            _interrupt(p)
            try: p.wait(5)
            except subprocess.TimeoutExpired: p.kill() if os.name == "nt" else os.killpg(p.pid, signal.SIGKILL); p.wait()

def _png(path, w, h):
    """The picture as the machine gets it: cut to the clip's shape around its middle, never stretched."""
    from PIL import Image, ImageOps
    return ImageOps.fit(Image.open(path).convert("RGB"), (w, h), Image.LANCZOS)

def read(path):
    """(its frames, width, height, how many) of a clip; no frame at all when it cannot be read."""
    import cv2
    cap = cv2.VideoCapture(path); v = []
    while True:
        ok, f = cap.read()
        if not ok: break
        v.append(f[:, :, ::-1])
    cap.release(); return (v, v[0].shape[1], v[0].shape[0], len(v)) if v else ([], 0, 0, 0)

def _run(run, ep, jobs, wd, room, limit):
    """(the clips that came home whole {shot: file}, the row as it was closed). The row is written at the run's MOST before a machine is asked for
    (a row that is not there = nothing is started) and set to the count only after the run was closed: a job that dies in between leaves it high."""
    most = round(_most_usd(jobs, room), 4); drop = float(_margin()); d = tempfile.mkdtemp(prefix="fm_"); stills = {}
    try:
        send = []
        for j in jobs:
            b = io.BytesIO(); stills[j["i"]] = im = _png(j["img"], j["w"], j["h"]); im.save(b, "PNG"); send.append(dict({k: j[k] for k in ("i", "text", "w", "h", "secs", "seed")}, png=base64.b64encode(b.getvalue()).decode()))
        with open(os.path.join(d, "in.json"), "w") as f: json.dump({"jobs": send, "allow": most, "limit": max(limit / 2, limit - 20), "busy": BUSY_S, "ahead": max(0.0, _need_s(jobs) - CM.BOOT), "drop": drop, "stop": stop_usd()}, f)
        store().append(TAB, [{"run": run, "month": month(), "ts": iso(), "ep": ep, "state": "open", "asked": len(jobs), "used": 0, "usd_most": most, "usd": most, "freed_inr": 0}])
        if not any(str(r.get("run")) == run for r in _rows()): raise RuntimeError("the run's row is not in the Sheet")
        log(f"free motion: {len(jobs)} clips asked of one machine, at most USD {most:.2f} (this month's stop: USD {stop_usd():g})", "INFO", ep)
        mem = CM.MEM; whole = _child(d, limit, most); r = {"closed": True, "usd": 0.0, "why": "crash"}      # no report at all: the client never came to asking for a machine
        try:
            with open(os.path.join(d, "report.json")) as f: r = json.load(f)
        except (OSError, ValueError): pass
        _mem_seen(r, mem)
        said = {int(k): v for k, v in (r.get("clips") or {}).items()}; got, bad = {}, {}
        for j in jobs:
            src = os.path.join(d, f"c{j['i']}.mp4"); bad[j["i"]] = str((said.get(j["i"]) or {}).get("fault") or "")
            if bad[j["i"]] or j["i"] not in said or not os.path.isfile(src): continue
            v, w, h, n = read(src); bad[j["i"]] = "shape" if n and (w, h) != (j["w"], j["h"]) else CM.fault(v, stills[j["i"]], CM.least_of(j["secs"]), drop)      # looked at again at home
            if not bad[j["i"]]: got[j["i"]] = os.path.join(wd, f"free{j['i']}.mp4"); shutil.move(src, got[j["i"]])
        why = str(r.get("why") or ("" if whole else "time")) or " ".join(f"{i}:{b}" for i, b in bad.items() if b)
        row = {"state": "closed", "used": len(got), "usd": round(float(r["usd"]), 4) if r.get("closed") else most, "freed_inr": round(len(got) * _clip_inr(), 2), "why": why, "closed": iso()}
        try: done = store().update(TAB, "run", run, row)
        except Exception: done = False
        if not done: log("free motion: the run's row was not closed; it stays at its most", "WARN", ep)
        log(f"free motion: {len(got)} of {len(jobs)} clips came home, USD {row['usd']:.2f} counted" + (f" ({why}{', ' + str(r.get('err')) if r.get('err') else ''})" if why else "")
            + ("" if len(got) == len(jobs) else "; the others are bought from today's maker"), "INFO", ep)
        return got, row
    finally: shutil.rmtree(d, ignore_errors=True)

def _margin():
    from whatifs.org import shortseat as SEAT
    return SEAT.FIRST_MARGIN          # grey steps a first frame may lose: what frame 1's picture is kept above the phone's floor by

def _clip_inr():
    from whatifs import looks as LK
    return LK.clip_usd() * S("USD_INR", float)

def _ask(run, ep, jobs, wd, room, limit):
    """(clips, why nothing was started or came of it, the row) - every reason not to start is found before a row is written."""
    if not (all(os.environ.get(k) for k in KEYS) and _py()): return {}, "key", {}
    jobs = [dict(j, w=_size(j)[0], h=_size(j)[1]) for j in jobs]; need = _need_s(jobs)
    if limit < need: return {}, "late", {}
    if min(room, CM.USD_RUN_MOST) < need * CM.RATE * 1.1: return {}, "credit", {}
    got, row = _run(run, ep, jobs, wd, room, limit); return got, row["why"], row

def clips(ep, jobs, wd=None):
    """{shot index: the file of its clip} of one form-D Short, all from ONE start of one machine (shorts2.make, before it buys the first clip). jobs =
    [{i, img, text, start, secs, seed}]. A shot that is not in the answer is bought from today's maker. It never raises, never takes longer than
    _limit_s(), and starts at most once for a Short: a Short made again, or a second try of its job, is made by today's maker.
    clips(jobs, episode) = a felt film's order of takes (FELTM_BRIEF, the interfaces): `takes` below."""
    if wd is None: return takes("clip", ep, jobs)
    if not jobs or not on(): return {}
    try:
        rows = _rows()
        if any(str(r.get("ep")) == str(ep) for r in rows): log("free motion: this Short had its one start: today's maker", "INFO", ep); return {}
        got, why, row = _ask(str(ep), ep, jobs, wd, stop_usd() - used_usd(rows), _limit_s())
        if not row: log(f"free motion: not started ({why}): today's maker", "INFO", ep)
        _tell("" if got else why or "crash"); return got
    except Exception as e: log(f"free motion: {type(e).__name__}: today's maker", "WARN", ep); _tell("crash"); return {}

# ------------------------------------------------------------------ a felt film's takes (FELTM, 23 Dec 2026): several of every picture and every clip, one start of one machine an order
FILM_USD = 3.60                     # one film's stop in US dollars, all its starts together (FELT_MACHINE 1); the cell FELT_FILM_USD (part K) moves it
WHAT = {"scene": "scenes", "edit": "edits", "clip": "clips"}
MOST_TRIES = {"scene": 12, "edit": 4, "clip": 4}      # tries of one job; more is a mistake in the order
def _film_usd():
    try: return float(S("FELT_FILM_USD") or FILM_USD)
    except (TypeError, ValueError): return FILM_USD

def _safe(x): return re.sub(r"[^A-Za-z0-9_-]+", "-", str(x))[:60] or "x"

def _words(j, what):
    """The words of an order as they go out, or why they do not: plain and not too long, and nothing the pipeline's own word check calls harm (packaging.ad_risk). The video model's own checker is off
    (cloud_motion._load says why), so this and the look at the stills stand before a clip."""
    from whatifs import packaging as PKG
    t = " ".join(str(j.get("words") or "").split())
    if not t or not t.isascii() or len(t) > 4000: return "", "its words are empty, not plain or too long"
    bad = PKG.ad_risk(t); return ("", f"its words are refused: {str(bad)[:60]}") if bad else (t, "")

SEEN = {}                           # the pictures a look has passed, by their own bytes: one look a picture

def _looked(p, say, told, ep, wd):
    """One look at one picture: why no clip is made from it, '' = it may be, None = there was no answer. A film with a work folder (`wd`) asks the film-making agent's own look (filmtools.seen: Claude, its answer
    kept beside the film by the picture's bytes, so what the tool has asked already is not paid twice); every other road, and a tree without that part, asks the pipeline's picture eye."""
    if wd:
        try: from whatifs import filmtools as FT
        except ImportError: FT = None
        if FT: return str(FT.seen(types.SimpleNamespace(wd=wd, ep=ep, topic=ep), {"api_usd": 0.0}, p) or "")
    from whatifs import shorts2 as SH
    from whatifs.core import cost_mark
    with cost_mark(SH.PICTURE_MEND): r = SH._picture_eye(p, say, say, ep)
    if not isinstance(r, dict): return None
    return "" if r.get("clean") is True and (r.get("shows") is True or not told) else f"the look at its picture says no: {str(r.get('why') or '')[:90]}"

def _unseen(j, ep, wd=None):
    """Why a clip's pictures did not pass the stills look ('' = they did): the pipeline's own look at ONE picture before its clip (shorts2._picture_eye), asked here of the very files that go out - its first
    picture and its last one (a clip that goes on starts inside a clip whose picture was looked at). "clean" must be yes; "shows" too when the job says what its picture was asked to show (`shows`). A look
    that gives no answer is a no: the video model's own checker is off, so nothing here switches this off (FILM_AGENT_BUILD)."""
    told = " ".join(str(j.get("shows") or "").split()); say = told or str(j["words"])
    for p in (j.get("first") if j.get("after") is None else None, j.get("last")):
        if not p: continue
        with open(p, "rb") as f: k = (hashlib.sha256(f.read()).hexdigest(), told)
        if k not in SEEN:
            why = _looked(p, say, told, ep, wd)
            if why is None: return "the look at its picture gave no answer: no clip without it"
            if why: return why                                                   # only a yes is remembered: a no, or a look that failed, is asked again
            SEEN[k] = ""
    return ""

def _order(what, jobs, ep, no=None, wd=None):
    """The jobs as the machine gets them and the pictures they name, each once: ([job], {name: base64}, [key]) - a job whose picture, size, words or parent is not in order is left out and said. A clip
    that goes on from another comes after it (all first clips, then all second ones: the sift of a parent is done by then). no = a list: what is not in order is written into it, and not into the log."""
    def out(key, why, code):
        if no is None: log(f"free takes: {what} {key} is not asked - {code[:90]}", "WARN", ep)
        else: no.append(f"{key}: {why}")
    ok, files, names = {}, {}, {}
    def pic(path, w=0, h=0, whole=False):
        k = (os.path.abspath(path), w, h, whole)
        if k not in names:
            b = io.BytesIO()
            if w and whole:      # a clip that is sharpened to the film's own shape: nothing is cut off, the few per cent it is squeezed by come back with the sharpener
                from PIL import Image
                with Image.open(path) as im: im.convert("RGB").resize((w, h), Image.LANCZOS).save(b, "PNG")
            elif w: _png(path, w, h).save(b, "PNG")
            else:
                from PIL import Image
                with Image.open(path) as im: im.convert("RGB").save(b, "PNG")
            names[k] = f"p{len(names)}"; files[names[k]] = base64.b64encode(b.getvalue()).decode()
        return names[k]
    for j in jobs:
        key = str(j["key"])
        try:
            w, h = int(j["w"]), int(j["h"]); words, why = _words(j, what); why = why or ("its key is asked twice" if key in ok else "")
            if what == "clip" and (w, h) not in CM.GEN: why = why or f"no clip is made at {w} x {h}"
            if why: raise ValueError(why)
            tries = max(1, min(MOST_TRIES[what], int(j.get("tries" if what == "clip" else "seeds") or 1))); seed = int(j.get("seed") if j.get("seed") is not None else zlib.crc32(f"{ep}|{key}|{what}".encode())) % 2 ** 31
            x = {"key": key, "words": words, "tries": tries, "w": w, "h": h, "seed": seed}
            if what == "clip":
                a = str(j["after"]) if j.get("after") is not None else None
                if a is None and not j.get("first"): raise ValueError("it has no first picture and no clip to go on from")
                x.update(n=CM.grid(j["secs"]), kind=dict(j.get("kind") or {}), after=a, first=pic(j["first"], w, h, bool(j.get("sharp"))) if a is None else None, last=pic(j["last"], w, h, bool(j.get("sharp"))) if j.get("last") else None, **({"sharp": True, "smooth": S("SMOOTH_CLIPS_ON", bool)} if j.get("sharp") else {}))
            else: x.update(refs=[pic(p) for p in j.get("refs") or []], no=str(j.get("no") or ""))      # no = this order's own words for what must not be seen (a story's)
            if what == "edit" and not x["refs"]: raise ValueError("an edit without a picture")
            ok[key] = x
        except Exception as e: w_ = str(e)[:150] if isinstance(e, ValueError) else f"it could not be read ({type(e).__name__})"; out(key, w_, w_)
    if what == "clip" and not no:      # the words of every clip stand: now the look at its pictures, before any machine is asked
        for j in jobs:
            why = _unseen(j, ep, wd) if str(j["key"]) in ok and not j.get("looked") else ""      # looked = a painting that passed its own look when it was bought (paintbuy), its clip is looked at itself before it is shown
            if why: del ok[str(j["key"])]; out(str(j["key"]), why, why.split(":")[0])
    deep = {}
    def depth(k, seen=()):
        if k not in ok or k in seen: return None                                       # its parent is not asked, or the chain bites its own tail
        if k not in deep: a = ok[k].get("after"); d = 0 if a is None else depth(a, (*seen, k)); deep[k] = None if d is None else d + (a is not None)
        return deep[k]
    keys = sorted((k for k in ok if depth(k) is not None), key=lambda k: deep[k])
    for k in ok:
        if k not in keys: out(k, "the clip it goes on from is not in the order", "the clip it goes on from is not")
    at = {k: n for n, k in enumerate(keys)}; send = [dict(ok[k], i=at[k]) for k in keys]
    for x in send: x.pop("key"); x.update({"after": at[x["after"]] if x["after"] is not None else None} if what == "clip" else {})
    return send, files, keys

def _shape(path, what):
    """(width, height, frames) of a take as it lies here; (0, 0, 0) = it cannot be read."""
    if what != "clip":
        from PIL import Image
        try:
            with Image.open(path) as im: im.load(); return (*im.size, 1)
        except Exception: return 0, 0, 0
    import cv2
    cap = cv2.VideoCapture(path); w, h, n = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)), 0
    while cap.grab(): n += 1
    cap.release(); return (w, h, n) if n else (0, 0, 0)

def _bring(what, jobs, keys, came, d, to, name, home=None):
    """The takes that lie in `d` as the machine sent them, looked at and moved to `to` as <name>__<key>_s<take>: ({key: [whole files, the lowest seed first, those the sift said no to last]}, ["key:fault"]). A faulty one is kept beside the
    others under its fault's name and not handed on. home = {(shot, take): (its file in `to` or "", fault)} of those already brought: each is brought once."""
    home = {} if home is None else home; got, bad, ext = {}, [], "mp4" if what == "clip" else "jpg"
    for x in sorted(came, key=lambda x: (x["i"], x.get("ok") is False, x["take"])):
        j, key, m = jobs[x["i"]], keys[x["i"]], (x["i"], x["take"])
        if m not in home:
            src = os.path.join(d, f"t{x['i']}_{x['take']}.{ext}"); fault, at = x["fault"], ""
            if os.path.isfile(src):
                w, h, n = _shape(src, what); fault = fault or ("" if (w, h) in ((j["w"], j["h"]), *([(CM.SHARP_W, CM.SHARP_H) if j["w"] > j["h"] else (CM.SHARP_H, CM.SHARP_W)] if j.get("sharp") else [])) and (what != "clip" or n >= j["n"] - 4) else "shape")
                at = os.path.join(to, f"{name}__{_safe(key)}_s{x['take'] + 1}" + (f"_from{x['from'] + 1}" if x.get("from") is not None else "") + (f"_{fault}" if fault else "") + f".{ext}"); shutil.move(src, at)
            home[m] = (at, fault)
        at, fault = home[m]
        if at and not fault: got.setdefault(key, []).append(at)
        if fault: bad.append(f"{key}:{fault}")
    return got, bad

def _early(what, jobs, keys, report, d, to, name, home, order=None):
    """K30 E2: one look into the client's report while the machine works. A take it lists lies whole in `d` and is moved to its place now: a job that dies later loses nothing of it. order = a warm machine's
    order number (the report of the order before is not this one's). What cannot be moved now is brought at the end."""
    try:
        with open(report) as f: r = json.load(f)
        if r.get("n") == order: _bring(what, jobs, keys, r.get("takes") or [], d, to, name, home)
    except Exception: pass

def _takes_run(what, jobs, files, keys, ep, run, room, limit, top=None, watch=None):
    """One start: its row at its MOST before a machine is asked for, the client's process, the takes that came home whole, the row at the count. ({key: [files]}, why, the row).
    watch = asked with {key: [its whole files]} of every scene that was made so far, each time one more is home, while the machine goes on; its True ends the order there (paintalive: THE BRAKE)."""
    M = CP if what != "clip" else CM; rate = CP.MODELS[what]["usd_s"] if what != "clip" else CM.RATE; secs = (lambda t: CP.pictures_s(what, jobs, t)) if what != "clip" else (lambda t: CM.takes_s(jobs, t))
    most = round(min(room, CP.MODELS[what]["most"] if what != "clip" else top or CM.TAKES_USD_MOST, secs(True) * 1.2 * rate), 4)
    if limit < secs(False): return {}, "late", {}
    if most < secs(False) * rate * 1.1: return {}, "credit", {}                       # not even one try of each
    mem = CM.MEM; d = tempfile.mkdtemp(prefix="ft_"); to = os.path.join(WORK, "free_takes", _safe(ep)); os.makedirs(to, exist_ok=True)
    try:
        with open(os.path.join(d, "in.json"), "w") as f:
            json.dump({"what": what, "make": what, "jobs": jobs, "files": files, "remakes": CM.REMAKES, "allow": most, "limit": max(limit / 2, limit - 20), "busy": BUSY_S, "ahead": max(0.0, secs(False) - CM.BOOT), "drop": float(_margin()), "stop": stop_usd()}, f)
        store().append(TAB, [{"run": run, "month": month(), "ts": iso(), "ep": ep, "state": "open", "asked": len(jobs), "used": 0, "usd_most": most, "usd": most, "freed_inr": 0}])
        if not any(str(r.get("run")) == run for r in _rows()): raise RuntimeError("the run's row is not in the Sheet")
        log(f"free takes: {len(jobs)} {WHAT[what]}, {sum(j['tries'] for j in jobs)} tries, asked of one machine, at most USD {most:.2f} (this month's stop: USD {stop_usd():g})", "INFO", ep)
        t0, home, seen, cut = time.time(), {}, [0], []
        def look():
            _early(what, jobs, keys, os.path.join(d, "report.json"), d, to, _safe(run), home)
            if not watch or len(home) == seen[0]: return False
            seen[0] = len(home); made = {}
            for (i, _take), (at, fault) in sorted(home.items()): made.setdefault(keys[i], []).extend([at] if at and not fault else [])
            if watch(made): cut.append(1)
            return bool(cut)
        whole = _child(d, limit, most, os.path.basename(M.__file__), look); r = {"closed": True, "usd": 0.0, "why": "crash"}
        try:
            with open(os.path.join(d, "report.json")) as f: r = json.load(f)
        except (OSError, ValueError): pass
        if what == "clip": _mem_seen(r, mem)
        came = r.get("takes") or []; got, bad = _bring(what, jobs, keys, came, d, to, _safe(run), home)
        why = str(r.get("why") or ("" if whole else "look" if cut else "time")) or " ".join(bad)[:120]; usd = round(float(r["usd"]), 4) if r.get("closed") else most
        row = {"state": "closed", "used": len(got), "usd": usd, "freed_inr": round(len(got) * _clip_inr(), 2) if what == "clip" else 0, "why": why, "closed": iso()}
        if cut and not r.get("closed"): row = {"state": "open", "used": len(got), "usd": usd}      # ended at the look, and its client did not say in time what it cost: it stands at its most until the meter tells (settle_dead)
        try: done = store().update(TAB, "run", run, row)
        except Exception: done = False
        if not done: log("free takes: the run's row was not closed; it stays at its most", "WARN", ep)
        n = sum(len(v) for v in got.values()); log(f"free takes: {n} {WHAT[what]} for {len(got)} of {len(jobs)} orders came home in {time.time() - t0:.0f} s, USD {usd:.2f} counted, the model in after {r.get('load_s', 0):.0f} s, "
            f"{sum(x['s'] for x in came) / max(1, len(came)):.1f} s a take" + "".join(f", at most {v} GiB of its {w}" for k, w in (("ram", "memory"), ("card", "card")) if (v := (r.get("mem") or {}).get(k)) is not None) + (f" ({why}{', ' + str(r.get('err')) if r.get('err') else ''})" if why else ""), "INFO", ep)
        rough = [str(x["err"]) for x in came if "smooth" in str(x.get("err"))]
        if rough: log(f"free takes: {len(rough)} of {len(came)} clips have no pictures between and go on at 24 a second: {rough[0]}", "WARN", ep)
        return got, why, row
    finally: shutil.rmtree(d, ignore_errors=True)

def takes(what, jobs, ep, proof=False, film=None, watch=None):
    """{key: [files, lowest seed first]} of one order of `what` (scene, edit, clip) from one start of one machine; {} = the free road is shut and the caller buys as before. It never raises, waits for no
    machine longer than BUSY_S, and asks first: the switch and the proof, the month's stop, the film's, then (in the client's process) the account's own meter."""
    # film = the dollars its caller gives this film: a painted film's own switch and share (paintalive, RULES 81), under the same month's stop; watch = who looks at the first scenes while the machine makes the next ones (_takes_run)
    if not jobs or not (on() or proof or film): return {}
    try:
        rows = _rows(); mine = [r for r in rows if str(r.get("ep")) == str(ep)]
        room = min(stop_usd() - used_usd(rows), (_film_usd() if film is None else float(film)) - spent_usd(ep, mine), *([PROOF_FELT_USD - sum(_n(r.get("usd"), 1.0) for r in mine)] if proof else []))
        if not (all(os.environ.get(k) for k in KEYS) and _py()): got, why, row = {}, "key", {}
        else:
            send, files, keys = _order(what, jobs, ep)
            if not send: return {}
            got, why, row = _takes_run(what, send, files, keys, ep, f"{ep} {what} {len(mine) + 1}", room, PROOF_MIN * 60.0 if proof else _limit_s() if film is None else _film_limit_s(), None if film is None else CM.WHOLE_USD_MOST, **({"watch": watch} if watch else {}))
        if row and row.get("state") != "open": _money(used_usd(rows), float(row.get("usd") or 0), ep)      # an open one is booked when it is settled
        if not row: log(f"free takes: no machine is asked for {len(jobs)} {WHAT[what]} ({why}): bought as before", "INFO", ep)
        if not proof and film is None: _tell("" if got else why or "crash")
        return got
    except Exception as e:
        log(f"free takes: {type(e).__name__}: bought as before", "WARN", ep)
        if not proof and film is None: _tell("crash")
        return {}

def pictures(jobs, episode):
    """{key: [files]} of a felt film's pictures (FELTM_BRIEF, the interfaces): job = {key, make: scene | edit, words, refs: [files], seeds, w, h}. All scenes in one start (Ming-Image), all edits in one
    (Qwen-Image-Edit). A key that is not in the answer is bought as before."""
    got = {}
    for make in ("scene", "edit"): got.update(takes(make, [j for j in jobs or [] if j.get("make") == make], episode))
    return got

# ------------------------------------------------------------------ a film that asks several times (FILM_AGENT_BUILD, 23 Dec 2026): the film-making agent's machines
WAIT_S = {"scene": 50, "edit": 50, "clip": 100}      # how long a machine stays up for the next ask. THE SUM: a second of waiting costs what a second of loading costs (the same card), and a new start costs
#   the load and the slower first take: 46 + 1 s, 30 + 17 s, 80 + 17 s (MEASURED 23 Dec 2026). Past that a new start is the cheaper one EVEN WHEN the next ask comes. The cell FREE_MOTION_WAIT_MIN (minutes, one for all) moves it
WAIT_MOST = 600                      # no cell keeps a machine up longer
ASK_S, SLACK = 2400, 15              # the longest one ask may take; seconds beyond the wait in which an idle machine is surely gone (its own clock: 5, Modal's: 10)
NOTE = 300                           # THE SEAM: the most characters of a note
WHY = {"credit": "the month's credit has no room for it", "meter": "the account's meter could not be read, and here is no other count of the month", "stop": "the money it was given was used up", "time": "it took too long",
       "busy": "no machine was free within five minutes", "crash": "the machine broke", "restart": "the machine was started twice", "flat": "the first shot came out as one even grey", "refused": "the account refused it",
       "net": "the line to the machine broke", "left": "the job let go of it"}

def _wait_s(what):
    try: v = str(S("FREE_MOTION_WAIT_MIN") or "").strip(); return min(WAIT_MOST, max(1, int(float(v) * 60))) if v else WAIT_S[what]
    except (TypeError, ValueError, KeyError): return WAIT_S[what]

class _Up:
    """One machine of a film, seen from the job: the client's process (it holds the machine only as long as we hold the other end of its standard input), its folder and what it costs."""
    def __init__(self, what, wait):
        self.what, self.wait, self.rate = what, wait, CP.MODELS[what]["usd_s"] if what != "clip" else CM.RATE; self.d = tempfile.mkdtemp(prefix="ff_"); self.n, self.count, self.free, self.told, self.p, self.over = 0, 0.0, 0.0, 0.0, None, False
        self.mem = CM.MEM; self.early = None      # early(report, folder of the takes, order number): called while an order is worked on

    def _seen(self, r, first=True): self.what == "clip" and _mem_seen(r, self.mem, first)
    def up(self): return self.p is not None and self.p.poll() is None
    def usd(self):
        """What it has cost up to now, the wait with it (never lower than the bill). One whose client is gone without a word is counted to the end of its wait."""
        if self.up(): return self.count + (time.time() - self.free) * self.rate
        if self.p and not self.over: self.over = True; r = self._r("report.json"); self.count = max(self.count, float(r["usd"])) if r.get("closed") else self.count + (self.wait + SLACK) * self.rate
        return self.count
    def most(self): return self.count + (self.wait + SLACK) * self.rate if self.up() else self.usd()      # what it can come to if nobody asks it again
    def _r(self, name):
        try:
            with open(os.path.join(self.d, name)) as f: return json.load(f)
        except (OSError, ValueError): return {}

    def ask(self, order, allow, limit):
        """One order, on the machine that is up or on a new one: (its report, was it warm, where its takes lie). (None, ...) = the machine left just before the order came."""
        warm = self.up()
        if warm:
            p = os.path.join(self.d, f"order_{self.n}.json")
            with open(p + ".new", "w") as f: json.dump(order, f)
            os.replace(p + ".new", p)
            while self.up() and not os.path.isfile(p + ".taken"): time.sleep(0.02)
            if not os.path.isfile(p + ".taken"): return None, True, ""
        else:
            with open(os.path.join(self.d, "in.json"), "w") as f: json.dump(order, f)
            self.mem = CM.MEM; self.rate = CM.RATE if self.what == "clip" else self.rate; _lay(self.d); no = subprocess.DEVNULL; script = os.path.basename((CP if self.what != "clip" else CM).__file__)
            self.p = subprocess.Popen([_py(), script, self.d], cwd=self.d, env=dict(_env(), FREE_MOTION_ALLOW=f"{allow:.4f}", FREE_MOTION_MEM=str(CM.MEM), FREE_MOTION_WAIT=str(self.wait)), stdin=subprocess.PIPE, stdout=no, stderr=no, start_new_session=True)
        done, at, t = os.path.join(self.d, f"done_{self.n}.json"), os.path.join(self.d, str(self.n)), time.time()
        while self.up() and not os.path.isfile(done) and time.time() < t + limit + 30:
            if self.early: self.early(os.path.join(self.d, "report.json"), at, self.n)
            time.sleep(0.05)
        if os.path.isfile(done): r = self._r(os.path.basename(done)); self._seen(r, not self.n); self.count, self.free = float(r["usd"]), time.time(); self.n += 1; return r, warm, at
        self.close(); self.over = True; r = self._r("report.json"); self.count = float(r.get("usd", 0.0)) if r.get("closed") else max(allow, float(r.get("usd", 0.0))); self._seen(dict(r, why=r.get("why") or "crash")); return dict(r, why=r.get("why") or "crash"), warm, at      # it did not end in order: what cannot be counted is counted at its most

    def close(self):
        """It lets go of the machine and waits for its end: 20 seconds, then it is interrupted, then killed (the machine's own clock ends it all the same)."""
        if self.p is None: return
        try: self.p.stdin.close()
        except OSError: pass
        try: self.p.wait(20)
        except subprocess.TimeoutExpired:
            _interrupt(self.p)
            try: self.p.wait(5)
            except subprocess.TimeoutExpired: self.p.kill(); self.p.wait()

class Film:
    """The machines of ONE film for a maker that asks as it goes: `with Film(ep, wd, left) as f: f.pictures(jobs); f.edit(jobs); f.clips(jobs)`, the jobs as in FELTM_BRIEF's interfaces. Each ask returns
    {"ok", "usd", "files", "note"} and never raises: usd = what this ask cost, its machine's load and the wait before it included; a bad order is ok False with the reason, no machine asked and nothing paid.
    close() returns the same shape with what is still owed (the last waits): with it the asks' dollars are the film's whole count.
    left = the dollars the film's stop still has, asked anew at every ask (a function or a number that the maker lowers by what we told). THE STOP: all machines that are up, each counted to the end of its
    wait, and the new order at its most never come to more than that; each machine ends itself at its share.
    THE MONTH: where the tab Free_Motion can be read and has rows (the Sheet, or the rows a job was given), its count stands and every ask is booked there, at its most BEFORE its machine is asked and at
    its count after; where it cannot, only the account's own meter is the stop, and a meter that cannot be read starts nothing. It logs codes and numbers only."""
    def __init__(self, ep, wd, left):
        self.ep, self.wd, self.left, self.m, self.owed, self.told, self.n = str(ep), str(wd), left, {}, 0.0, 0.0, 0; self.run = f"{_safe(ep)[:40]}-{now_utc():%m%d-%H%M%S}"; atexit.register(self.close)
    def __enter__(self): return self
    def __exit__(self, *_e): self.close()

    def pictures(self, jobs):      # an order whose jobs all say make "edit" is an edit's: the interface of `pictures` holds here too
        return self._safe("edit" if isinstance(jobs, (list, tuple)) and jobs and all(isinstance(j, dict) and j.get("make") == "edit" for j in jobs) else "scene", jobs)
    def edit(self, jobs): return self._safe("edit", jobs)
    def clips(self, jobs): return self._safe("clip", jobs)

    def usd(self):
        """The film's whole count up to now: what was told and what is not told yet."""
        return self.told + self.owed + sum(u.usd() - u.told for u in self.m.values())

    def close(self):
        """The film is over: every machine is let go of, now. What it returns belongs into the film's money."""
        try:
            for u in self.m.values(): u.close()
            self._gather(); usd, self.owed = self.owed, 0.0; self.told += usd; self._book(usd); return {"ok": True, "usd": round(usd, 4), "files": [], "note": "the machines are closed" + (f"; USD {usd:.3f} for the last waits" if usd else "")}
        except Exception as e: return {"ok": False, "usd": 0.0, "files": [], "note": f"the machines were not closed in order ({type(e).__name__}); each ends itself within its wait"}

    def _gather(self):
        """The machines that ended while nobody asked: their last wait is owed, their folders go."""
        for w in [w for w, u in self.m.items() if not u.up()]: u = self.m.pop(w); self.owed += max(0.0, u.usd() - u.told); shutil.rmtree(u.d, ignore_errors=True)

    def _month(self):
        """What the month's stop still has by the tab's count, or None: no tab here, or an empty one."""
        try: return stop_usd() - used_usd() if _rows() else None
        except Exception: return None

    def _book(self, usd, asked=0, used=0):
        if usd <= 0: return
        try: book(self.ep, usd, asked, used)
        except Exception as e: log(f"film: its dollars are not on the tab ({type(e).__name__}); its answers and the account's meter have them", "WARN")

    def _open(self, run, usd, asked, there):
        """K30 E1: an ask's HIGHEST price as an open row BEFORE its machine is asked, as _takes_run does: a job killed in between leaves it high. there = its row is on the tab already. True = it stands."""
        row = {"state": "open", "asked": asked, "used": 0, "usd_most": round(usd, 4), "usd": round(usd, 4), "closed": ""}
        try:
            if there: return bool(store().update(TAB, "run", run, row))
            store().append(TAB, [dict(row, run=run, month=month(), ts=iso(), ep=self.ep, freed_inr=0, why="")]); return any(str(r.get("run")) == run for r in _rows())
        except Exception: return False

    def _shut(self, run, usd, used):
        """The open row set to what the ask has cost; one that cannot be set stays at its most."""
        try:
            _money(booked_usd(run), usd, self.ep)
            if store().update(TAB, "run", run, {"state": "closed", "used": used, "usd": round(usd, 4), "closed": iso()}): return
        except Exception: pass
        log("film: the ask's row was not closed; it stays at its most", "WARN", self.ep)

    def _left(self):
        m = self._month(); left = float(self.left() if callable(self.left) else self.left) - self.owed; return left if m is None else min(left, m - self.owed)

    def _no(self, why): return {"ok": False, "usd": 0.0, "files": [], "note": str(why)[:NOTE]}
    def _safe(self, what, jobs):
        try: r = self._ask(what, jobs)
        except Exception as e: r = self._no(f"the ask broke ({type(e).__name__})")
        log(f"film: {WHAT[what]}: {len(r['files'])} files, USD {r['usd']:.3f}, {'ok' if r['ok'] else 'no'}", "INFO"); return r

    def _ask(self, what, jobs):
        if not isinstance(jobs, (list, tuple)) or not jobs or not all(isinstance(j, dict) and str(j.get("key") or "").strip() for j in jobs): return self._no("an order is a list of jobs, each with its key")
        if not S("FREE_MOTION_ON", bool): return self._no("the free machines are switched off (FREE_MOTION_ON)")
        if not (all(os.environ.get(k) for k in KEYS) and _py()): return self._no("the free machines cannot be reached from here: no key, or no client")
        no = []; send, files, keys = _order(what, jobs, self.ep, no, self.wd)
        if no: return self._no("nothing was asked - " + "; ".join(no))                     # one bad job stops the order: mended, it goes out whole
        for x, k in zip(send, keys): x["key"] = k
        self._gather(); left = self._left()
        others = sum(u.most() - u.told for w, u in self.m.items() if w != what)
        run, row, alone = f"{self.ep} film {iso()} {os.urandom(2).hex()}", False, self._month() is None      # alone is read before this ask's own row stands on the tab
        to = os.path.join(self.wd, "takes"); os.makedirs(to, exist_ok=True); home = {}
        for _try in (0, 1):
            u = self.m.get(what) or self.m.setdefault(what, _Up(what, _wait_s(what))); room = left - others + u.told                                                                  # what this machine may come to in all, the part that was told before with it
            secs = (lambda t: CP.pictures_s(what, send, t)) if what != "clip" else (lambda t: CM.takes_s(send, t)); load = CP.MODELS[what]["load_s"] + CP.MODELS[what]["first_s"] if what != "clip" else CM.TAKES_LOAD_S + CM.FIRST_S      # what a machine that is up has behind it
            least, spent = (secs(False) - (load + CM.BOOT - CM.SPARE if u.up() else 0)) * u.rate, u.usd(); most = min(secs(True) * 1.2 * u.rate, CP.MODELS[what]["most"] if what != "clip" else CM.TAKES_USD_MOST)
            if spent + least * 1.1 > room: self._gather(); return self._no(f"the film's money: USD {max(0.0, room - spent):.2f} is left for it, one try of each needs {least * 1.1:.2f}")
            allow = min(room, spent + most); limit = min(ASK_S, secs(True) * 1.5 + BUSY_S); self.n += not _try; name = f"{what}{self.n}"
            row = self._open(run, allow - u.told + self.owed + sum(o.most() - o.told for o in self.m.values() if o is not u), len(keys), row) or row      # every wait that is not booked yet, too
            if not row and not alone: return self._no("the ask's row is not in the Sheet: nothing was asked")
            u.early = lambda report, d, order: _early(what, send, keys, report, d, to, name, home, order)
            r, warm, at = u.ask({"what": what, "make": what, "jobs": send, "files": files, "remakes": CM.REMAKES, "allow": allow, "spent": spent, "limit": limit, "busy": BUSY_S, "ahead": max(0.0, secs(False) - CM.BOOT), "load": load,
                             "drop": float(_margin()), "stop": stop_usd(), "alone": alone, "wait": u.wait, "shelf": self.run, "name": name}, allow, limit)
            if r is not None: break
            if row: self._shut(run, 0.0, 0)                                    # nothing was asked of it: its wait is owed and booked with what comes
            self._gather(); left = self._left()      # it had just left: its last wait is owed, a new one is asked once
        got, bad = _bring(what, send, keys, r.get("takes") or [], at, to, name, home)
        own = max(0.0, u.count - u.told); u.told = u.count; self._gather(); usd, owed, self.owed = own + self.owed, self.owed, 0.0; self.told += usd
        if row: self._shut(run, usd, len(got))
        else: self._book(usd, len(keys), len(got))
        fs = [f for k in keys for f in got.get(k, [])]; why = r.get("why") or ""
        lack = [k for k in keys if k not in got]; note = [f"{len(fs)} takes for {len(got)} of {len(keys)} orders", "warm" if warm and not r.get("load_s") else f"loaded in {r.get('load_s') or 0:.0f} s"]
        if why: note.append(WHY.get(why, "it broke"))
        if lack: note.append("nothing for " + ", ".join(lack[:8]))
        if bad: note.append("faulty: " + ", ".join(bad[:8]))
        if owed > 0.0005: note.append(f"USD {owed:.3f} of it for a machine that waited for nothing")
        return {"ok": bool(fs), "usd": round(usd, 4), "files": fs, "note": "; ".join(note)[:NOTE]}

FILMS = {}
def film(job):
    """The one Film of a maker's job (THE SEAM: .wd, .left_usd, .topic): the same one at every ask. FM.film(job).close() when the film ends."""
    k = os.path.abspath(job.wd)
    if k not in FILMS: FILMS[k] = Film(str(getattr(job, "ep", "") or os.path.basename(k)), k, lambda: job.left_usd)
    return FILMS[k]

def fetch(run, to):
    """A film's shelf (Film.run) brought into the folder `to`: the files. [] = there is none, or it cannot be reached. No machine is asked, nothing is paid."""
    os.makedirs(to, exist_ok=True); return sorted(os.path.join(to, f) for f in os.listdir(to)) if _shelf({"run": run, "get": os.path.abspath(to)}) else []

def lay(run, files):
    """Files laid on a film's shelf for another job (the joined film, the ledger): how many. The shelf is private: it is reached with the account's two keys only."""
    return _shelf({"run": run, "put": [os.path.abspath(f) for f in files]})

def _shelf(order):
    if not (all(os.environ.get(k) for k in KEYS) and _py()): return 0
    d = tempfile.mkdtemp(prefix="fs_")
    try:
        with open(os.path.join(d, "in.json"), "w") as f: json.dump(dict(order, what="shelf"), f)
        _child(d, 600, 0.0)
        with open(os.path.join(d, "report.json")) as f: r = json.load(f)
        if r["err"]: log(f"film: the shelf answered {r['err']}", "WARN")
        return 0 if r["err"] else int(r["n"])
    except (OSError, ValueError): return 0
    finally: shutil.rmtree(d, ignore_errors=True)

def _money(was, usd, ep):
    """What the free credit does not carry is money of this month's budget: it goes into the books like every other buy. was = the month's dollars before this start."""
    if not S("FREE_MOTION_PAID_ON", bool): return 0.0
    paid = max(0.0, was + usd - max(was, free_usd()))
    if paid: cost("rented_machine", "modal", 1, paid, ep, model="open models")
    return paid

def book(ep, usd, asked=0, used=0):
    """An ask's dollars on the tab, one closed row: so that the month's count and the next film know of them. (A job that comes after the maker's may book what the maker told, when no row of it came home.)"""
    _money(booked_usd(), usd, ep)
    store().append(TAB, [{"run": f"{ep} film {iso()} {os.urandom(2).hex()}", "month": month(), "ts": iso(), "ep": ep, "state": "closed", "asked": asked, "used": used, "usd_most": round(usd, 4), "usd": round(usd, 4), "freed_inr": 0, "why": "", "closed": iso()}])

# ------------------------------------------------------------------ his one line
SAID = {"credit": "this month's free hours are used up", "key": "its key is missing on GitHub", "refused": "its key is no longer accepted", "busy": "no free machine was to be had",
        "late": "there was no time left for them", "time": "they took too long", "net": "the line to the machine broke", "bad": "what came back was faulty"}

def _tell(why):
    """Its trouble on record in FREE_MOTION_NOTE ('<day> <reason>', '<day> over'): the first of a month stays the month's one line, only the ended credit takes its place; a Short whose free
    clips came home ends it. A record that cannot be written stops nothing."""
    try:
        day, _s, was = str(S("FREE_MOTION_NOTE") or "").partition(" "); this = day[:7] == month()
        if why and (not this or (why == "credit" and was != why)): set_setting("FREE_MOTION_NOTE", f"{now_utc():%Y-%m-%d} " + ("bad" if ":" in why or why == "flat" else why))
        elif not why and this and was != "over": set_setting("FREE_MOTION_NOTE", f"{day} over")
    except Exception as e: log(f"free motion: its note was not written ({type(e).__name__})", "WARN")

def line():
    """The one line on the Videos card while the free clips do not come: '' when they do, when the switch is off, and once the month is over."""
    try:
        if not on(): return ""
        day, _s, why = str(S("FREE_MOTION_NOTE") or "").partition(" ")
        if day[:7] != month() or not why or why == "over": return ""
        d = dt.date.fromisoformat(day); say = lambda x: f"{x.day} {x:%B}"
        back = f"They start again on {say((d.replace(day=1) + dt.timedelta(days=32)).replace(day=1))}." if why == "credit" else "They are tried again at every Short."
        return f"The free moving clips stopped on {say(d)}: {SAID.get(why, 'something broke on the way')}. Every Short is made as before, with bought clips. {back}"
    except Exception: return ""

# ------------------------------------------------------------------ the one real proof, started by hand (.github/workflows/free_motion.yml)
def proof():
    """Three of our own pictures through the same road (`_ask`), with its own stop of USD 1.50 inside the month's: writes pass or fail and the USD into
    FREE_MOTION_PROOF. It switches nothing on. The clips are left in out/free_motion/ for the workflow to keep a few days."""
    here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join("out", "free_motion"); os.makedirs(out, exist_ok=True); usd = 0.0
    jobs = [{"i": n, "img": os.path.join(here, *f.split("/")), "text": t, "start": 0.0 if not n else 99.0, "secs": 5.0, "seed": 42} for n, (f, t) in enumerate(PROOF_STILLS)]
    try: got, why, row = _ask(f"proof {iso()}", "proof", jobs, out, min(PROOF_USD, stop_usd() - used_usd()), PROOF_MIN * 60.0); usd = _n(row.get("usd"), 0.0)
    except Exception as e: got, why = {}, type(e).__name__
    ok = len(got) == len(jobs); set_setting("FREE_MOTION_PROOF", f"{iso()} {'pass' if ok else 'fail'} USD {usd:.2f}" + ("" if ok else f" {why or 'crash'}"))
    log(f"free motion: the proof {'passed' if ok else 'FAILED (' + (why or 'crash') + ')'}: {len(got)} of {len(jobs)} clips, USD {usd:.2f} counted", "INFO" if ok else "WARN"); return ok

FELT_MOVE = "From the very first frame the storm hits him violently: his head jerks aside, his eyes squeeze shut and tear open again, his cheeks shake, his mouth gasps, his hair whips. The camera shakes. One continuous shot, no cut, the movement of a painted film."
def proof_felt():
    """The felt film's machines once each, through the same road (`takes`), at most PROOF_FELT_USD inside the month's stop: two scenes, one edit of the first with our own man in it, a clip of that, and
    one that goes on from it. Pass = all five came home; it writes FREE_MOTION_PROOF and switches nothing on. The files are left in out/free_motion/."""
    here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join("out", "free_motion"); os.makedirs(out, exist_ok=True); ep = f"proof {iso()}"; own = os.path.join(here, "data", "story", "style", "flow_until_2jan_0930.jpg")
    scene = lambda key, words: {"key": key, "make": "scene", "words": words + " A painted picture of an animated film, one man only, no lettering.", "refs": [], "seeds": 1, "w": 1152, "h": 2048}
    a = takes("scene", [scene("face", "Extreme close-up of a man's face, tilted, filling the frame, his eyes wide, his brows high, his jaw open, the cords of his neck tight, white frost on his brows, his hair flung one way by a snowstorm."),
                        scene("lake", "A tiny man stands alone on a vast frozen lake seen from high above, dark clear ice under him, a storm front of snow comes at him.")], ep, proof=True)
    b = takes("edit", [{"key": "man", "words": "Picture 1 is the scene, picture 2 shows painted people. Put the man in the long dark coat of picture 2 into picture 1 in the place of the man there: his face, his hair, his build. Keep the pose, the framing, the light and the frost exactly as they are in picture 1.",
                        "refs": [a["face"][0], own], "seeds": 1, "w": 928, "h": 1664}], ep, proof=True) if a.get("face") else {}
    job = {"words": FELT_MOVE, "kind": {"id": "proof", "view": "extreme-close"}, "tries": 1, "w": 720, "h": 1280, "last": None}
    c = takes("clip", [dict(job, key="hit", first=b["man"][0], after=None, secs=97 / 24, seed=1), dict(job, key="on", first=None, after="hit", secs=57 / 24, seed=2)], ep, proof=True) if b.get("man") else {}
    for f in [f for g in (a, b, c) for v in g.values() for f in v]: shutil.copy(f, os.path.join(out, os.path.basename(f).split("__", 1)[1]))
    rows = [r for r in _rows() if str(r.get("ep")) == ep]; usd = sum(_n(r.get("usd"), 0.0) for r in rows); why = " ".join(str(r.get("why") or "") for r in rows).strip(); ok = (len(a), len(b), len(c)) == (2, 1, 2)
    set_setting("FREE_MOTION_PROOF", f"{iso()} {'pass' if ok else 'fail'} USD {usd:.2f} felt" + ("" if ok else f" {why or 'crash'}"[:80]))
    log(f"free takes: the proof {'passed' if ok else 'FAILED (' + (why or 'crash') + ')'}: {len(a)} of 2 scenes, {len(b)} of 1 edit, {len(c)} of 2 clips, USD {usd:.2f} counted", "INFO" if ok else "WARN"); return ok

def main(argv):
    if list(argv) not in (["proof"], ["proof", "felt"], ["proof", "clips"]): raise SystemExit("python -m whatifs.freemotion proof [felt | clips]")
    ok = proof() if argv[-1] == "clips" else proof_felt()      # the story's own machines, unless the three clips are named
    from whatifs.core import flush_log
    flush_log(); raise SystemExit(0 if ok else 1)

if __name__ == "__main__": main(sys.argv[1:])
