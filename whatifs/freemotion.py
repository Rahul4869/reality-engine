"""FREE MOTION: a form-D Short's clips from an open model on Modal's monthly free credit; today's maker makes every shot it does not bring home. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, datetime as dt, io, json, os, re, shutil, signal, subprocess, sys, tempfile, time, zlib
from whatifs.core import FAKE, S, WORK, iso, log, now_utc, set_setting, store
from whatifs import cloud_motion as CM, cloud_pictures as CP

TAB = "Free_Motion"
CLIENT = "1.7.1"                    # Modal's client, in a folder of its own (special.yml, free_motion.yml): nothing of it touches the pipeline's packages
KEYS = ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
SIFT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "takepick.py")
CREDIT_USD = 30.0                   # Modal's credit a month (modal.com/pricing, 22 Dec 2026): no cell can lift the stop above it
LIMIT_MIN = 20                      # the longest a Short ever waits for its free clips
BUSY_S = 300                        # no machine by then: today's maker
PROOF_USD, PROOF_MIN = 1.50, 40     # the proof's own stop, and its own time (the weights may have to be brought first)
PROOF_FELT_USD = 0.95               # the stop of the felt film's proof: two scenes, one edit, one clip and one that goes on from it
PROOF_STILLS = (("data/stills_bases/own3_plain.jpg", "He walks slowly forward out of the underpass toward the camera, his coat moves in the wind. The camera stands still."),
                ("data/stills_bases/own4_run.jpg", "He runs fast toward the camera while the tornado behind him turns and comes closer, dust and leaves fly past. The camera moves back with him."),
                ("data/stills_bases/own5_car.jpg", "The tornado turns behind the car, dust streams across the road, the car's door shakes in the wind. The camera moves slowly closer."))


def month(): return now_utc().strftime("%Y-%m")            # Modal's billing month is the calendar month in UTC
def on(): return S("FREE_MOTION_ON", bool) and " pass " in str(S("FREE_MOTION_PROOF") or "")
def stop_usd(): return max(0.0, min(CREDIT_USD, S("FREE_MOTION_USD_MONTH", float)))

# ------------------------------------------------------------------ the count, in the Sheet
def _n(v, bad):
    try: return max(0.0, float(v))
    except (TypeError, ValueError): return bad

def _rows():
    """The runs on record. A Sheet older than this tab gets it here; one that cannot be read raises, and then nothing is started."""
    try: return store().rows(TAB)
    except Exception: store().ensure_tabs(); return store().rows(TAB)

def used_usd(rows=None): return sum(_n(r.get("usd"), CM.USD_RUN_MOST) for r in (_rows() if rows is None else rows) if str(r.get("month")) == month())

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

def _py():
    """The client's own Python ('' = none here, and offline always none: a rehearsal never reaches the real machine)."""
    p = os.path.join(os.path.expanduser("~"), "modal-client", "bin", "python"); return p if not FAKE and os.path.isfile(p) else ""

def _env(): return {k: os.environ[k] for k in ("PATH", "HOME", "LANG") + KEYS if os.environ.get(k)}      # the two keys and no other: whatever the client does, it holds nothing else of his

def _child(d, limit, allow, script="cloud_motion.py"):
    """The client in a process of its own: alone in its folder, with the two keys only, and all it prints goes nowhere (its lines hold the name of his
    workspace, and this repository's logs are public). True = it ended by itself in its time; else it was interrupted, then ended."""
    for f in (CM.__file__, CP.__file__, SIFT):                                      # the sift (part P) runs inside the clip machine; not in this tree = nothing is thrown out there
        if os.path.isfile(f): shutil.copy(f, os.path.join(d, os.path.basename(f)))
    no = subprocess.DEVNULL; p = subprocess.Popen([_py(), script, d], cwd=d, env=dict(_env(), FREE_MOTION_ALLOW=f"{allow:.4f}"), stdin=no, stdout=no, stderr=no, start_new_session=True)
    try: p.wait(limit); return True
    except subprocess.TimeoutExpired: return False
    finally:
        if p.poll() is None:
            p.send_signal(signal.SIGINT)
            try: p.wait(5)
            except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL); p.wait()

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
        whole = _child(d, limit, most); r = {"closed": True, "usd": 0.0, "why": "crash"}      # no report at all: the client never came to asking for a machine
        try:
            with open(os.path.join(d, "report.json")) as f: r = json.load(f)
        except (OSError, ValueError): pass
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

def _order(what, jobs, ep):
    """The jobs as the machine gets them and the pictures they name, each once: ([job], {name: base64}, [key]) - a job whose picture, size, words or parent is not in order is left out and said. A clip
    that goes on from another comes after it (all first clips, then all second ones: the sift of a parent is done by then)."""
    ok, files, names = {}, {}, {}
    def pic(path, w=0, h=0):
        k = (os.path.abspath(path), w, h)
        if k not in names:
            b = io.BytesIO()
            if w: _png(path, w, h).save(b, "PNG")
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
                x.update(n=CM.grid(j["secs"]), kind=dict(j.get("kind") or {}), after=a, first=pic(j["first"], w, h) if a is None else None, last=pic(j["last"], w, h) if j.get("last") else None)
            else: x["refs"] = [pic(p) for p in j.get("refs") or []]
            if what == "edit" and not x["refs"]: raise ValueError("an edit without a picture")
            ok[key] = x
        except Exception as e: log(f"free takes: {what} {key} is not asked - {str(e)[:90] if isinstance(e, ValueError) else type(e).__name__}", "WARN", ep)
    deep = {}
    def depth(k, seen=()):
        if k not in ok or k in seen: return None                                       # its parent is not asked, or the chain bites its own tail
        if k not in deep: a = ok[k].get("after"); d = 0 if a is None else depth(a, (*seen, k)); deep[k] = None if d is None else d + (a is not None)
        return deep[k]
    keys = sorted((k for k in ok if depth(k) is not None), key=lambda k: deep[k])
    for k in ok:
        if k not in keys: log(f"free takes: clip {k} is not asked - the clip it goes on from is not", "WARN", ep)
    at = {k: n for n, k in enumerate(keys)}; out = [dict(ok[k], i=at[k]) for k in keys]
    for x in out: x.pop("key"); x.update({"after": at[x["after"]] if x["after"] is not None else None} if what == "clip" else {})
    return out, files, keys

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

def _takes_run(what, jobs, files, keys, ep, run, room, limit):
    """One start: its row at its MOST before a machine is asked for, the client's process, the takes that came home whole, the row at the count. ({key: [files]}, why, the row)."""
    M = CP if what != "clip" else CM; rate = CP.MODELS[what]["usd_s"] if what != "clip" else CM.RATE; secs = (lambda t: CP.pictures_s(what, jobs, t)) if what != "clip" else (lambda t: CM.takes_s(jobs, t))
    most = round(min(room, CP.MODELS[what]["most"] if what != "clip" else CM.TAKES_USD_MOST, secs(True) * 1.2 * rate), 4)
    if limit < secs(False): return {}, "late", {}
    if most < secs(False) * rate * 1.1: return {}, "credit", {}                       # not even one try of each
    d = tempfile.mkdtemp(prefix="ft_"); to = os.path.join(WORK, "free_takes", _safe(ep)); os.makedirs(to, exist_ok=True)
    try:
        with open(os.path.join(d, "in.json"), "w") as f:
            json.dump({"what": what, "make": what, "jobs": jobs, "files": files, "remakes": CM.REMAKES, "allow": most, "limit": max(limit / 2, limit - 20), "busy": BUSY_S, "ahead": max(0.0, secs(False) - CM.BOOT), "drop": float(_margin()), "stop": stop_usd()}, f)
        store().append(TAB, [{"run": run, "month": month(), "ts": iso(), "ep": ep, "state": "open", "asked": len(jobs), "used": 0, "usd_most": most, "usd": most, "freed_inr": 0}])
        if not any(str(r.get("run")) == run for r in _rows()): raise RuntimeError("the run's row is not in the Sheet")
        log(f"free takes: {len(jobs)} {WHAT[what]}, {sum(j['tries'] for j in jobs)} tries, asked of one machine, at most USD {most:.2f} (this month's stop: USD {stop_usd():g})", "INFO", ep)
        t0 = time.time(); whole = _child(d, limit, most, os.path.basename(M.__file__)); r = {"closed": True, "usd": 0.0, "why": "crash"}
        try:
            with open(os.path.join(d, "report.json")) as f: r = json.load(f)
        except (OSError, ValueError): pass
        got, bad, came = {}, [], sorted(r.get("takes") or [], key=lambda x: (x["i"], x["take"])); ext = "mp4" if what == "clip" else "jpg"
        for x in came:
            j, key = jobs[x["i"]], keys[x["i"]]; src = os.path.join(d, f"t{x['i']}_{x['take']}.{ext}"); fault = x["fault"]
            if os.path.isfile(src):
                w, h, n = _shape(src, what); fault = fault or ("" if (w, h) == (j["w"], j["h"]) and (what != "clip" or n >= j["n"] - 4) else "shape")
                at = os.path.join(to, f"{_safe(run)}__{_safe(key)}_s{x['take'] + 1}" + (f"_from{x['from'] + 1}" if x.get("from") is not None else "") + (f"_{fault}" if fault else "") + f".{ext}"); shutil.move(src, at)      # a faulty take is kept beside the others and not handed on
                if not fault: got.setdefault(key, []).append(at)
            if fault: bad.append(f"{key}:{fault}")
        why = str(r.get("why") or ("" if whole else "time")) or " ".join(bad)[:120]; usd = round(float(r["usd"]), 4) if r.get("closed") else most
        row = {"state": "closed", "used": len(got), "usd": usd, "freed_inr": round(len(got) * _clip_inr(), 2) if what == "clip" else 0, "why": why, "closed": iso()}
        try: done = store().update(TAB, "run", run, row)
        except Exception: done = False
        if not done: log("free takes: the run's row was not closed; it stays at its most", "WARN", ep)
        n = sum(len(v) for v in got.values()); log(f"free takes: {n} {WHAT[what]} for {len(got)} of {len(jobs)} orders came home in {time.time() - t0:.0f} s, USD {usd:.2f} counted, the model in after {r.get('load_s', 0):.0f} s, "
            f"{sum(x['s'] for x in came) / max(1, len(came)):.1f} s a take" + (f" ({why}{', ' + str(r.get('err')) if r.get('err') else ''})" if why else ""), "INFO", ep)
        return got, why, row
    finally: shutil.rmtree(d, ignore_errors=True)

def takes(what, jobs, ep, proof=False):
    """{key: [files, lowest seed first]} of one order of `what` (scene, edit, clip) from one start of one machine; {} = the free road is shut and the caller buys as before. It never raises, waits for no
    machine longer than BUSY_S, and asks first: the switch and the proof, the month's stop, the film's, then (in the client's process) the account's own meter."""
    if not jobs or not (on() or proof): return {}
    try:
        rows = _rows(); mine = [r for r in rows if str(r.get("ep")) == str(ep)]
        room = min(stop_usd() - used_usd(rows), _film_usd() - sum(_n(r.get("usd"), CM.TAKES_USD_MOST) for r in mine), *([PROOF_FELT_USD - sum(_n(r.get("usd"), 1.0) for r in mine)] if proof else []))
        if not (all(os.environ.get(k) for k in KEYS) and _py()): got, why, row = {}, "key", {}
        else:
            send, files, keys = _order(what, jobs, ep)
            if not send: return {}
            got, why, row = _takes_run(what, send, files, keys, ep, f"{ep} {what} {len(mine) + 1}", room, PROOF_MIN * 60.0 if proof else _limit_s())
        if not row: log(f"free takes: no machine is asked for {len(jobs)} {WHAT[what]} ({why}): bought as before", "INFO", ep)
        if not proof: _tell("" if got else why or "crash")
        return got
    except Exception as e:
        log(f"free takes: {type(e).__name__}: bought as before", "WARN", ep)
        if not proof: _tell("crash")
        return {}

def pictures(jobs, episode):
    """{key: [files]} of a felt film's pictures (FELTM_BRIEF, the interfaces): job = {key, make: scene | edit, words, refs: [files], seeds, w, h}. All scenes in one start (Ming-Image), all edits in one
    (Qwen-Image-Edit). A key that is not in the answer is bought as before."""
    got = {}
    for make in ("scene", "edit"): got.update(takes(make, [j for j in jobs or [] if j.get("make") == make], episode))
    return got

# ------------------------------------------------------------------ his one line
SAID = {"credit": "this month's free hours are used up", "key": "its key is missing on GitHub", "refused": "its key is no longer accepted", "busy": "no free machine was to be had",
        "late": "there was no time left for them", "time": "they took too long", "net": "the line to the machine broke", "bad": "what came back was faulty"}

def _tell(why):
    """Its trouble on record in FREE_MOTION_NOTE ('<day> <reason>', '<day> over'): the first of a month stays the month's one line; a Short whose free
    clips came home ends it. A record that cannot be written stops nothing."""
    try:
        day, _s, was = str(S("FREE_MOTION_NOTE") or "").partition(" "); this = day[:7] == month()
        if why and not this: set_setting("FREE_MOTION_NOTE", f"{now_utc():%Y-%m-%d} " + ("bad" if ":" in why or why == "flat" else why))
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

FELT_MOVE = "From the very first frame the storm hits him violently: his head jerks aside, his eyes squeeze shut and tear open again, his cheeks shake, his mouth gasps, his hair whips. The camera shakes. One continuous shot, no cut, realistic physics."
def proof_felt():
    """The felt film's machines once each, through the same road (`takes`), at most PROOF_FELT_USD inside the month's stop: two scenes, one edit of the first with our own man in it, a clip of that, and
    one that goes on from it. Pass = all five came home; it writes FREE_MOTION_PROOF and switches nothing on. The files are left in out/free_motion/."""
    here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join("out", "free_motion"); os.makedirs(out, exist_ok=True); ep = f"proof {iso()}"; own = os.path.join(here, "data", "stills_bases", "own3_plain.jpg")
    scene = lambda key, words: {"key": key, "make": "scene", "words": words + " A photograph, one man only, no lettering.", "refs": [], "seeds": 1, "w": 1152, "h": 2048}
    a = takes("scene", [scene("face", "Extreme close-up of a man's face, tilted, filling the frame, his eyes wide, his brows high, his jaw open, the cords of his neck tight, white frost on his brows, his hair flung one way by a snowstorm."),
                        scene("lake", "A tiny man stands alone on a vast frozen lake seen from high above, dark clear ice under him, a storm front of snow comes at him.")], ep, proof=True)
    b = takes("edit", [{"key": "man", "words": "Picture 1 is the scene, picture 2 is the man. Put the man of picture 2 into picture 1 in the place of the man there: his face, his hair, his build. Keep the pose, the framing, the light and the frost exactly as they are in picture 1.",
                        "refs": [a["face"][0], own], "seeds": 1, "w": 928, "h": 1664}], ep, proof=True) if a.get("face") else {}
    job = {"words": FELT_MOVE, "kind": {"id": "proof", "view": "extreme-close"}, "tries": 1, "w": 720, "h": 1280, "last": None}
    c = takes("clip", [dict(job, key="hit", first=b["man"][0], after=None, secs=97 / 24, seed=1), dict(job, key="on", first=None, after="hit", secs=57 / 24, seed=2)], ep, proof=True) if b.get("man") else {}
    for f in [f for g in (a, b, c) for v in g.values() for f in v]: shutil.copy(f, os.path.join(out, os.path.basename(f).split("__", 1)[1]))
    rows = [r for r in _rows() if str(r.get("ep")) == ep]; usd = sum(_n(r.get("usd"), 0.0) for r in rows); why = " ".join(str(r.get("why") or "") for r in rows).strip(); ok = (len(a), len(b), len(c)) == (2, 1, 2)
    set_setting("FREE_MOTION_PROOF", f"{iso()} {'pass' if ok else 'fail'} USD {usd:.2f} felt" + ("" if ok else f" {why or 'crash'}"[:80]))
    log(f"free takes: the proof {'passed' if ok else 'FAILED (' + (why or 'crash') + ')'}: {len(a)} of 2 scenes, {len(b)} of 1 edit, {len(c)} of 2 clips, USD {usd:.2f} counted", "INFO" if ok else "WARN"); return ok

def main(argv):
    if list(argv) not in (["proof"], ["proof", "felt"]): raise SystemExit("python -m whatifs.freemotion proof [felt]")
    ok = proof_felt() if len(argv) > 1 else proof()
    from whatifs.core import flush_log
    flush_log(); raise SystemExit(0 if ok else 1)

if __name__ == "__main__": main(sys.argv[1:])
