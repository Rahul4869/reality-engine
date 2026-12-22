"""FREE MOTION: a form-D Short's clips from an open model on Modal's monthly free credit; today's maker makes every shot it does not bring home. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, datetime as dt, io, json, os, shutil, signal, subprocess, sys, tempfile, time
from whatifs.core import FAKE, S, iso, log, now_utc, set_setting, store
from whatifs import cloud_motion as CM

TAB = "Free_Motion"
CLIENT = "1.7.1"                    # Modal's client, in a folder of its own (special.yml, free_motion.yml): nothing of it touches the pipeline's packages
KEYS = ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
CREDIT_USD = 30.0                   # Modal's credit a month (modal.com/pricing, 22 Dec 2026): no cell can lift the stop above it
LIMIT_MIN = 20                      # the longest a Short ever waits for its free clips
BUSY_S = 300                        # no machine by then: today's maker
PROOF_USD, PROOF_MIN = 1.50, 40     # the proof's own stop, and its own time (the weights may have to be brought first)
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

def _child(d, limit, allow):
    """The client in a process of its own: alone in its folder, with the two keys only, and all it prints goes nowhere (its lines hold the name of his
    workspace, and this repository's logs are public). True = it ended by itself in its time; else it was interrupted, then ended."""
    shutil.copy(CM.__file__, os.path.join(d, "cloud_motion.py")); no = subprocess.DEVNULL
    p = subprocess.Popen([_py(), "cloud_motion.py", d], cwd=d, env=dict(_env(), FREE_MOTION_ALLOW=f"{allow:.4f}"), stdin=no, stdout=no, stderr=no, start_new_session=True)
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
        with open(os.path.join(d, "in.json"), "w") as f: json.dump({"jobs": send, "allow": most, "limit": max(limit / 2, limit - 20), "busy": BUSY_S, "ahead": max(0.0, _need_s(jobs) - CM.BOOT), "drop": drop}, f)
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

def clips(ep, jobs, wd):
    """{shot index: the file of its clip} of one form-D Short, all from ONE start of one machine (shorts2.make, before it buys the first clip). jobs =
    [{i, img, text, start, secs, seed}]. A shot that is not in the answer is bought from today's maker. It never raises, never takes longer than
    _limit_s(), and starts at most once for a Short: a Short made again, or a second try of its job, is made by today's maker."""
    if not jobs or not on(): return {}
    try:
        rows = _rows()
        if any(str(r.get("ep")) == str(ep) for r in rows): log("free motion: this Short had its one start: today's maker", "INFO", ep); return {}
        got, why, row = _ask(str(ep), ep, jobs, wd, stop_usd() - used_usd(rows), _limit_s())
        if not row: log(f"free motion: not started ({why}): today's maker", "INFO", ep)
        _tell("" if got else why or "crash"); return got
    except Exception as e: log(f"free motion: {type(e).__name__}: today's maker", "WARN", ep); _tell("crash"); return {}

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

def main(argv):
    if list(argv) != ["proof"]: raise SystemExit("python -m whatifs.freemotion proof")
    ok = proof()
    from whatifs.core import flush_log
    flush_log(); raise SystemExit(0 if ok else 1)

if __name__ == "__main__": main(sys.argv[1:])
