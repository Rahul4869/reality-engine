"""THE STAGE'S DRAWING JOB: the scenes of one film of the stage are drawn at once, by four machines of GitHub's or by Modal's ordinary processors. See docs/CURRENT/SYSTEM.md."""
# Such a film has about 15,000 frames, too many for one machine's job (.github/workflows/stage.yml). Each scene is kept in Drive as soon as it is made; the film's own job (comicfilm) asks for them, waits and joins.
# TWO ROADS, one cell (STAGE_ROAD): GitHub's four machines while the code is public (they cost nothing then); once it is private their minutes are counted, and Modal's processors draw inside the month's free credit (cloud below,
# cloud_stage.py over there). What Modal does not bring home GitHub draws at once, smaller while its minutes are counted.
from __future__ import annotations
import base64, copy, datetime as dt, json, os, re, shutil, tempfile, time
from concurrent.futures import ThreadPoolExecutor

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, quiet, scrub, set_setting, store
from whatifs import cloud_stage as CD, comicstage as CG, setfilm as SF, setplan as SPL

MACHINES = 4                    # stage.yml's machines
WAIT_H, STARTS, LAST_H = 1.0, 3, 2.75         # a run that brought no end for so long is asked again (one more waits behind it, and draws only what is missing); so many starts for one round of a film
LAST_START = "stage: the last start left scenes missing"      # Run_Log, K45: the film is held for it now - the Repair Bot reads it (tools/repair.py)
JOB_USD = {"modal": 0.15, "machines": 0.60}      # GitHub's own minutes of a road once the code is private (an estimate: one machine that waits; four that draw at 1280 x 720)
SMALL = (1280, 720)
WHAT = "scene{:03d}"


def _keep(p):
    from whatifs import comicfilm as CF
    CF._keep(p)

def _names(rows, clock, script=None):
    """The file of each scene, by its number: what it is called when it is drawn from these rows by this drawer. A painted film's segments (paintfilm.files) in place of the stage's scenes."""
    from whatifs import paintfilm as PF
    if script is not None and PF.is_painted(script):
        from whatifs import comicshots as CS
        return PF.files(script, {"clock": clock, "seconds": CS.end(clock)})
    return CG.files(rows, clock)

def _missing(p, rows, clock, script=None):
    kept = {k: json.loads(r.get("json") or "{}").get("file") for k, r in SF._rows(p).items()}
    from whatifs import paintfilm as PF
    if script is not None and PF.is_painted(script):
        return [k for k, n in enumerate(_names(rows, clock, script)) if kept.get(f"pscene{k:03d}") != n]
    return [k for k, n in enumerate(_names(rows, clock)) if kept.get(WHAT.format(k)) != n]

def where(public):
    """THE ONE ANSWER to where a film's scenes are drawn as a rule ("machines" or "modal"): the cell STAGE_ROAD; auto = Modal's once the code is private. The money asks here too (allin.cells, machine_time._stage_free)."""
    cell = str(S("STAGE_ROAD") or "").strip().lower()
    return cell if cell in JOB_USD else "modal" if public is False else "machines"

def road(p):
    """Who draws next: "machines" (GitHub's) or "modal". The last start of a round, and a round Modal could not serve, are GitHub's."""
    from whatifs import machine_time as MT
    if int(p.get("draws") or 0) >= STARTS - 1 or p.get("no_modal") == int(p.get("rounds") or 0): return "machines"
    return where(MT.repo_public())

def _kept_rate(script):
    """The rate a film's script already keeps (script["out_fps"]), as a whole 25, 30, 50 or 60; None = no rate kept."""
    v = script.get("out_fps") if isinstance(script, dict) else None
    if isinstance(v, bool) or not isinstance(v, (int, str)): return None
    try: n = int(str(v).strip())
    except ValueError: return None
    return n if n in CG.OUT_OK else None

def _film_usd_at(rows, clock, rate):
    """What one film of this shape costs on Modal's processors at a given out rate (cloud_stage's own sum)."""
    return CD.film_usd([{"frames": q["out_frames"], "paper": q} for q in (CG.paper(rows, clock, k, out=rate) for k in range(len(CG.scenes(rows))))])

def _films_left(now=None):
    """Long films still to be drawn this month: the month's plan (governor.max_long_videos) less what is already drawn; at least this film."""
    from whatifs import governor as G
    try: return max(1, G.max_long_videos() - G.long_videos_this_month(now))
    except Exception: return 1

def choose_rate(rows, clock, script=None, now=None):
    """THE FILM'S RATE, chosen once before its first scene is drawn: a rate the script keeps stands. While the machines cost nothing (the public road) the cell stands. On Modal's road: the free month's credit left against what the films still planned this month need at the cell (plus a tenth for the Shorts) -- enough, the cell; not enough, 30 while this film fits at 30; even that does not fit, 25. Never lower, never a wait."""
    if (kept := _kept_rate(script)) is not None: return kept
    cell = CG.out_fps()
    if cell <= 25: return cell
    from whatifs import freemotion as FM, machine_time as MT
    if where(MT.repo_public()) != "modal": return cell
    left = FM.credit_left()
    others = _films_left(now) - 1      # the cell for THIS film while what is left carries it and every other one at 30: free time does not lapse
    if left >= 1.1 * (_film_usd_at(rows, clock, cell) + (others * _film_usd_at(rows, clock, 30) if others else 0.0)): return cell
    if cell >= 30 and left >= _film_usd_at(rows, clock, 30) * 1.1: return 30
    return 25

def _note_frame_s(sent, papers, made, fid):      # no name of a function here: the ffmpeg reach test reads names
    """After a closed order: the measured seconds a picture (the report's own "s" over the pictures that came home) joins the cell's last five figures."""
    try:
        got = CD.order_frame_s(sent, {k: papers[k].get("out_frames", papers[k]["frames"]) for k in made if k in papers})
        if got is None: return
        set_setting("STAGE_FRAME_S", ",".join(f"{x:g}" for x in (CD.measured_values() + [got])[-5:]))
        log(f"stage: {fid}: measured {got:g} seconds a picture on Modal's processors", "INFO", fid)
    except Exception as e: log(f"stage: {fid}: the measured seconds a picture were not kept ({scrub(e)[:100]})", "WARN", fid)

def _rate(p, script, wd, rows, clock):
    """The film's rate before its first scene is drawn, kept in its script ("out_fps") so every machine and later start draws alike. No rate kept and scenes already kept = the cell, as before. At less than the cell, one plain line stands in the film's record and in the weekly mail."""
    if (kept := _kept_rate(script)) is not None: return kept
    cell = CG.out_fps(); rate = cell
    try: begun = any(str(k).startswith("scene") for k in SF._rows(p))
    except Exception: begun = False
    if not begun:
        try: rate = choose_rate(rows, clock, script)
        except Exception as e: log(f"stage: {p.get('id') if isinstance(p, dict) else ''}: its rate was not chosen ({scrub(e)[:100]}); the cell stands", "WARN", p.get("id") if isinstance(p, dict) else None)
    if not isinstance(script, dict): return rate
    script["out_fps"] = rate
    fid = str(p.get("id") or "") if isinstance(p, dict) else ""
    if rate < cell:
        line = f"drawn at {rate} pictures a second, not the cell's {cell}: the free month cannot carry the films still planned at {cell}"
        script["out_fps_note"] = line
        if isinstance(p, dict) and fid:
            p["out_note"] = line
            try: _keep(p)
            except Exception: pass
            try:
                from whatifs import notify as NT
                NT.send("machine_time", f"A film is drawn at {rate} pictures a second, not the cell's {cell}, so the free month carries this month's films. Nothing to do.", tier="week", episode=fid, dedupe_key=f"machine_time|rate|{fid}")
            except Exception as e: log(f"stage: {fid}: the lesser rate was not mailed ({scrub(e)[:100]})", "WARN", fid)
        log(f"stage: {fid}: {line}", "WARN", fid or None)
    if wd:
        try:
            os.makedirs(wd, exist_ok=True)
            with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
            SF._store(p, "script", wd, ["script.json"])
        except Exception as e: log(f"stage: {fid}: its rate was not kept in its script ({scrub(e)[:100]})", "WARN", fid or None)
    return rate

def _drop_lost(p, script, wd):
    """Before a NEW start is asked: drop from the film's "used" every painted or head picture the kept store no longer holds, and keep
    the script, so the next start draws those scenes plain instead of failing on a lost picture for ever. A film never stops for one."""
    if not isinstance(script, dict) or not wd: return
    rec = script.get("skins"); used = rec.get("used") if isinstance(rec, dict) else None
    if not used: return
    from whatifs import skins as SK
    lost = [n for n in used if not SK.in_store(n)]
    if not lost: return
    rec["used"] = [n for n in used if n not in lost]
    os.makedirs(wd, exist_ok=True)
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
    SF._store(p, "script", wd, ["script.json"])
    log(f"stage: {p['id']}: {len(lost)} painted picture(s) are no longer kept and leave its list: {', '.join(str(x) for x in lost)}", "WARN", p["id"])


def _ask(p, left, now, script=None, wd=None):
    """The machines are asked for what is missing, when GitHub's month has the room; it always ends in Waits."""
    from whatifs import builds as BLD, machine_time as MT
    way = road(p); r = MT.reading(now)
    if MT.repo_public() is False and r["fresh"] and r["used"] <= r["limit"] + 0.5 and r["left"] - JOB_USD[way] < r["reserve"]:      # as machine_time.room asks it
        why = f"USD {r['left']:.2f} of machine time is left this month and the clock needs USD {r['reserve']:.2f}"; MT.held("produce", why); raise SF.Waits(f"no machine time for its pictures: {why}")
    _drop_lost(p, script, wd)
    if not BLD.dispatch("stage.yml", {"film": p["id"], "road": way}): raise SF.Waits("the drawing machines did not start: the next job asks again")
    p.update(drawing=iso(now), draws=int(p.get("draws") or 0) + 1); _keep(p); raise SF.Waits(f"its pictures are being drawn: {len(left)} scenes on the road {way}")

def scenes(p, script, v, wd, now=None):
    """The film's scenes with its written own scenes (script["own"]) laid in the stage folder, so every name and every drawing here matches the machines'; taken away after. A painted film's segments are joined by paintfilm (no stage folder, no rate chosen here: its script keeps its rate)."""
    from whatifs import paintfilm as PF
    if PF.is_painted(script):
        from whatifs import paintalive as PA
        PA.step(p, script, v, wd)      # RULES 81: its paintings come alive before the first of them is drawn
        PF.near_marks(p, script, wd)      # 1 Jan 2027: where the faces are in its clips, for the near cuts (paintfilm.as_cut); before the first name of a part is asked
        return _scenes(p, script, v, wd, now)
    _rate(p, script, wd, script["rows"], v["clock"])
    with CG.laid_own(script):
        return _scenes(p, script, v, wd, now)


def _scenes(p, script, v, wd, now=None):
    """The film without sound, joined from its scenes, or Waits while the machines draw them. The machines are asked once; asked again when WAIT_H brought no end; after STARTS the film is held."""
    now = now or now_utc(); rows, clock = script["rows"], v["clock"]; left = _missing(p, rows, clock, script); r, a = int(p.get("rounds") or 0), int(p.get("again") or 0)
    if not left:
        kept = SF._back(p, wd); p.update(drawing=None)
        from whatifs import paintfilm as PF
        if PF.is_painted(script):
            return PF.film(p, script, v, wd, kept=kept)
        notes = []; out = CG.film(rows, {}, clock, os.path.join(wd, "silent.mp4"), notes=notes)
        for n in notes: log(f"comic film {p['id']}: {n}", "INFO", p["id"])
        return out
    if p.get("draw_round") != r or int(p.get("draw_again") or 0) != a: p.update(draw_round=r, draw_again=a, draws=0, drawing=None, no_modal=None)      # a no of the check or the door (again) is a round of its own too
    out = parse_iso(p.get("drawing"))
    if out and now - out < dt.timedelta(hours=WAIT_H): raise SF.Waits(f"its pictures are being drawn: {len(left)} scenes are still to come")
    if out and int(p.get("draws") or 0) >= STARTS and now - out < dt.timedelta(hours=LAST_H): raise SF.Waits("its pictures: the last start may still be drawing")
    if int(p.get("draws") or 0) >= STARTS: raise SF.Held(f"the drawing machines were started three times and {len(left)} of its scenes are still missing")
    _ask(p, left, now, script, wd)

def again(p, k):
    """The check found scene k broken: what is kept of it no longer counts, so the machines draw it anew (the archive itself stays in Drive)."""
    SPL._row(SF.MADE, f"{p['id']}|{WHAT.format(k)}", json="{}")

def _practice(p): return bool(p.get("hand")) and not p.get("no_practice")      # a film made by hand in a pause: comicfilm._film says when that is over

def _film(film, now):
    """The film in the making when it is this one and may be worked on, else the reason why not."""
    from whatifs import comicfilm as CF, manage as MG
    p = None
    if re.fullmatch(r"[A-Z0-9]{3,30}", str(film or "")):
        p = CF.current()
        if not p or p["id"] != film: p = next((x for x in CF.open_films() if x["id"] == film), None)
    if not p: return None, "this film is not in the making"
    if MG.paused() and not _practice(p): return None, "the engine is paused"
    return p, ""

def _load(p, wd):
    os.makedirs(wd, exist_ok=True); got = []
    for what, n in (("script", "script.json"), ("voice", "voice.json")):
        SF._back(p, wd, what)
        with open(os.path.join(wd, n), encoding="utf-8") as f: got.append(json.load(f))
    quiet(got[0]); return got[0]["rows"], got[1]["clock"], got[0]      # the job's log is public and the film is not out; the script itself carries the written own scenes to lay

def _shape(path):
    """(width, height, frames) of a film; zeros when it cannot be read."""
    import cv2
    c = cv2.VideoCapture(path); got = tuple(int(c.get(x)) for x in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT, cv2.CAP_PROP_FRAME_COUNT)); c.release(); return got

def cloud(film, now=None):
    """The missing scenes drawn on Modal's processors, each kept as it comes. Every reason not to ask is found before a row is written (tab Free_Motion, one count with the clips); the row stands at the order's MOST before a machine is
    asked for and gets the count only after the run was closed."""
    from whatifs import freemotion as FM
    now = now or now_utc(); p, why = _film(film, now)
    if not p: log(f"stage: nothing is drawn: {why}"); return {"ok": False, "why": why}
    wd = os.path.join(WORK, f"{film}_cloud"); rows, clock, script = _load(p, wd)
    from whatifs import comicshots as CS, paintfilm as PF
    if PF.is_painted(script):      # a painted film's segments on Modal's processors, under the same stop and count as the stage's scenes (paintfilm.part is the way back)
        return _cloud_paint(film, now, p, wd, rows, clock, script)
    _rate(p, script, wd, rows, clock)
    with CG.laid_own(script):      # taken away however this ends, also on an error while the papers are made
        return _cloud(film, now, p, wd, rows, clock)

def _cloud_paint(film, now, p, wd, rows, clock, script):
    """A painted film's missing segments on Modal's ordinary processors, each kept as it comes: the same free-credit stop (freemotion's tab Free_Motion, one count with the stage's scenes and the clips), the same row at its most before a machine is asked, and on any no the way back to GitHub's machines (road() then asks them). The price before the start is painted pictures at cloud_paint.frame_s (cell PAINT_FRAME_S)."""
    from whatifs import cloud_paint as CP, comicshots as CS, finish as FIN, freemotion as FM, paintfilm as PF, paintshot as PS
    v = {"clock": clock, "seconds": CS.end(clock)}; names = _names(rows, clock, script); left = _missing(p, rows, clock, script)
    if not left: return {"ok": True, "made": 0, "failed": []}
    all_left = list(left); PF.fetch_fields(script, wd, p)
    segs = PF.segments(script, v); voice = PF._voice_data(wd, v); jobs, shapes, bare = [], {}, {}
    for k in left:
        seg = segs[k]; plan = PF._unkey(copy.deepcopy(seg["plan"])); plan["fps"] = int(seg.get("fps") or plan.get("fps") or 30)
        plan["contact"] = bool(S("PAINT_CONTACT_ON", bool))      # their machine has no core.py: the cell travels in the plan (paintseat.prepare)
        try: PS.check(plan)
        except Exception: bare[k] = "its plan would not stand"; continue
        if plan.get("letters") or any(isinstance(x, dict) and "force" in x for x in plan.get("layers") or []): bare[k] = "its letters or its force are drawn on our own machines"; continue
        pics, bad = {}, None
        for rel in PF._pics_of(plan):
            fp = os.path.join(wd, rel)
            if not os.path.isfile(fp): bad = rel; break
            with open(fp, "rb") as f: pics[rel] = base64.b64encode(f.read()).decode()
        if bad: bare[k] = bad; continue
        fps = int(seg["fps"]); factors = [PF.mouth_at(voice, (int(seg.get("from", 0)) + n) / fps, seg.get("calls")) for n in range(int(seg["frames"]))]
        jobs.append({"i": k, "plan": plan, "seg": {kk: seg.get(kk) for kk in ("from", "shot_from", "fps", "frames")}, "frames": int(seg["frames"]), "fps": fps,
                     "code": CG.code_words(fps), "pics": pics, "mouth": factors, **({"finish": FIN.WORK_S} if FIN.on() else {})})
        shapes[k] = (int(plan.get("w") or 1920), int(plan.get("h") or 1080), int(seg["frames"]))
    jobs.sort(key=lambda j: -j["frames"])      # longest first, as on the machines
    for k, rel in bare.items(): log(f"stage: {film}: segment {k} is left to the machines: {rel}", "WARN", film)
    if any(x.startswith("its letters") for x in bare.values()): p.update(no_modal=int(p.get("rounds") or 0)); _keep(p)      # the next start is GitHub's: asked again, Modal would spend a start on saying no
    def no(why): p.update(no_modal=int(p.get("rounds") or 0)); _keep(p); log(f"stage: {film}: Modal draws nothing ({why}); GitHub's machines are asked", "WARN", film); return {"ok": False, "why": why, "made": 0, "failed": all_left}
    if not jobs: return no("its segments are drawn on our own machines" if any(v.startswith("its letters") for v in bare.values()) else "a painted picture is missing")
    if not (all(os.environ.get(k) for k in FM.KEYS) and FM._py()): return no("key")
    room = min(FM.credit_left(), CP.USD_MOST); need = CP.film_usd(jobs)
    if room < need * 1.1: return no("credit")
    most = round(min(room, 2 * need), 4); d = tempfile.mkdtemp(prefix="paint_"); run = f"{film}-paint-{iso(now)}"; parts = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(parts, exist_ok=True); made, r = [], {"closed": True, "usd": 0.0, "why": "crash"}
    def home():
        for j in jobs:
            k = j["i"]; src, name = os.path.join(d, f"c{k}.mp4"), names[k]
            if k in made or not os.path.isfile(src): continue
            with open(os.path.join(d, "report.json")) as f: said = (json.load(f).get("segments") or {}).get(str(k))
            if said is None or said["fault"] or _shape(src) != shapes[k]: continue      # not yet noted, or not what was asked: looked at again on the next turn, and missing at the end
            shutil.move(src, os.path.join(parts, name))
            SF._store(p, f"pscene{k:03d}", wd, [os.path.join("silent.mp4.scenes", name)], {"file": name, "shot": segs[k]["shot"]}); made.append(k); _fell_out(film, k, said)
    try:
        shutil.copy(CP.__file__, d); pkg = os.path.join(d, "whatifs"); os.makedirs(pkg)
        here = os.path.dirname(os.path.abspath(CP.__file__))
        for mn in CP.PAINT_MODULES: shutil.copy(os.path.join(here, mn + ".py"), pkg)
        shutil.copy(os.path.join(here, "__init__.py"), pkg)
        with open(os.path.join(d, "in.json"), "w") as f: json.dump({"jobs": jobs, "allow": most, "limit": CP.LIMIT_S, "busy": CP.LIMIT_S, "ahead": 0, "stop": FM.stop_usd()}, f)
        store().append(FM.TAB, [{"run": run, "month": FM.month(), "ts": iso(), "ep": film, "state": "open", "asked": len(jobs), "used": 0, "usd_most": most, "usd": most, "freed_inr": 0}])
        if not any(str(x.get("run")) == run for x in FM._rows()): raise RuntimeError("the run's row is not in the Sheet")
        log(f"stage: {film}: {len(jobs)} painted segments asked of {CP.machines(jobs)} of Modal's processors, at most USD {most:.2f} of its free month", "INFO", film)
        with ThreadPoolExecutor(1) as hand:
            child = hand.submit(FM._child, d, CP.LIMIT_S + 60, most, os.path.basename(CP.__file__))
            while not child.done(): home(); time.sleep(0.5)
            child.result()
        home()
        try:
            with open(os.path.join(d, "report.json")) as f: r = json.load(f)
        except (OSError, ValueError): pass
        why = str(r.get("why") or ""); badsegs = [k for k in all_left if k not in made]; faults = {k: str((r.get("segments") or {}).get(str(k), {}).get("fault") or "") for k in badsegs}
        row = {"state": "closed", "used": len(made), "usd": round(float(r["usd"]), 4) if r.get("closed") else most, "why": why or " ".join(f"{k}:{x[:40]}" for k, x in faults.items() if x), "closed": iso()}
        if not store().update(FM.TAB, "run", run, row): log("stage: the run's row was not closed; it stays at its most", "WARN", film)
        log(f"stage: {film}: {len(made)} of {len(all_left)} painted segments came home, USD {row['usd']:.2f} counted" + (f" ({row['why']})" if row["why"] else ""), "INFO", film)
        if not made: return no(why or "nothing came home")
        return {"ok": not badsegs, "made": len(made), "failed": badsegs}
    finally: shutil.rmtree(d, ignore_errors=True)


def _fell_out(film, k, said):
    """A step a rented machine could not do is said here: its own log is not ours."""
    if said.get("bare"): log(f"stage: {film}: segment {k} came home {said['bare']}", "WARN", film)


def _cloud(film, now, p, wd, rows, clock):
    from whatifs import freemotion as FM
    names = _names(rows, clock); left = _missing(p, rows, clock)
    if not left: return {"ok": True, "made": 0, "failed": []}
    all_left = list(left)
    lost = {k: v for k, v in ((k, CG.missing_pictures(rows, k)) for k in left) if v}
    if lost:      # a listed picture that could not be brought: Modal is not asked for that scene; GitHub's machines draw it (and the next start drops the lost name)
        for k, v in lost.items(): log(f"stage: {film}: scene {k} is left to the machines: the painted picture {v[0]} is missing", "WARN", film)
        left = [k for k in left if k not in lost]
    def no(why): p.update(no_modal=int(p.get("rounds") or 0)); _keep(p); log(f"stage: {film}: Modal draws nothing ({why}); GitHub's machines are asked", "WARN", film); return {"ok": False, "why": why, "made": 0, "failed": all_left}
    if not left: return no("a painted picture is missing")
    if not (all(os.environ.get(k) for k in FM.KEYS) and FM._py()): return no("key")
    papers = {k: CG.paper(rows, clock, k) for k in left}; jobs = [{"i": k, "paper": q, "frames": q.get("out_frames", q["frames"]), "code": CG.code_words(q.get("out_fps", q["fps"]))} for k, q in sorted(papers.items(), key=lambda x: -x[1].get("out_frames", x[1]["frames"]))]
    room = min(FM.credit_left(), CD.USD_MOST); need = CD.film_usd(jobs)
    if room < need * 1.1: return no("credit")
    most = round(min(room, (1.3 if CD.measured_frame_s() is not None else 2) * need), 4); d = tempfile.mkdtemp(prefix="stage_"); run = f"{film}-draw-{iso(now)}"; parts = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(parts, exist_ok=True); made, r = [], {"closed": True, "usd": 0.0, "why": "crash"}
    def home():
        for k in left:
            src, name = os.path.join(d, f"c{k}.mp4"), names[k]
            if k in made or not os.path.isfile(src): continue
            with open(os.path.join(d, "report.json")) as f: said = (json.load(f).get("scenes") or {}).get(str(k))
            if said is None or said["fault"] or _shape(src) != (1920, 1080, papers[k].get("out_frames", papers[k]["frames"])): continue      # not yet noted, or not what was asked: looked at again on the next turn, and missing at the end
            shutil.move(src, os.path.join(parts, name)); CG.note_file(papers[k], said["notes"], os.path.join(parts, name))
            SF._store(p, WHAT.format(k), wd, [os.path.join("silent.mp4.scenes", x) for x in (name, name[:-4] + ".json")], {"file": name}); made.append(k)
    try:
        shutil.copy(CD.__file__, d); shutil.copytree(CG.STAGE, os.path.join(d, "stage"), ignore=shutil.ignore_patterns("node_modules")); font = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "Anton-Regular.ttf")
        if os.path.isfile(font): shutil.copy(font, os.path.join(d, "stage"))
        with open(os.path.join(d, "in.json"), "w") as f: json.dump({"jobs": jobs, "allow": most, "limit": CD.LIMIT_S, "busy": CD.LIMIT_S, "ahead": 0, "stop": FM.stop_usd()}, f)
        store().append(FM.TAB, [{"run": run, "month": FM.month(), "ts": iso(), "ep": film, "state": "open", "asked": len(jobs), "used": 0, "usd_most": most, "usd": most, "freed_inr": 0}])
        if not any(str(x.get("run")) == run for x in FM._rows()): raise RuntimeError("the run's row is not in the Sheet")
        log(f"stage: {film}: {len(jobs)} scenes asked of {CD.machines(jobs)} of Modal's processors, at most USD {most:.2f} of its free month", "INFO", film)
        with ThreadPoolExecutor(1) as hand:
            child = hand.submit(FM._child, d, CD.LIMIT_S + 60, most, os.path.basename(CD.__file__))
            while not child.done(): home(); time.sleep(0.5)
            child.result()
        home()
        try:
            with open(os.path.join(d, "report.json")) as f: r = json.load(f)
        except (OSError, ValueError): pass
        why = str(r.get("why") or ""); bad = [k for k in all_left if k not in made]; faults = {k: str((r.get("scenes") or {}).get(str(k), {}).get("fault") or "") for k in bad}
        row = {"state": "closed", "used": len(made), "usd": round(float(r["usd"]), 4) if r.get("closed") else most, "why": why or " ".join(f"{k}:{x[:40]}" for k, x in faults.items() if x), "closed": iso()}
        if not store().update(FM.TAB, "run", run, row): log("stage: the run's row was not closed; it stays at its most", "WARN", film)
        _note_frame_s(r.get("scenes") or {}, papers, made, film)
        log(f"stage: {film}: {len(made)} of {len(all_left)} scenes came home, USD {row['usd']:.2f} counted" + (f" ({row['why']})" if row["why"] else ""), "INFO", film)
        if not made: return no(why or "nothing came home")
        return {"ok": not bad, "made": len(made), "failed": bad}
    finally: shutil.rmtree(d, ignore_errors=True)

def part(film, k, now=None):
    """Machine k's share: its scenes that are not kept yet, one after another, each kept at once. A scene that fails is named and the next one is drawn: the film's own job asks again."""
    now = now or now_utc(); p, why = _film(film, now)
    if not p: log(f"stage: nothing is drawn: {why}"); return {"ok": False, "why": why}
    wd = os.path.join(WORK, f"{p['id']}_{k}"); rows, clock, script = _load(p, wd)
    from whatifs import comicshots as CS, paintfilm as PF
    if PF.is_painted(script):      # this machine's painted segments (paintfilm.part: its fields fetched, its share drawn and kept at once)
        got = PF.part(p, script, {"clock": clock, "seconds": CS.end(clock)}, wd, k, left=_missing(p, rows, clock, script))
        log(f"stage: {p['id']} machine {k}: {got['made']} painted segments drawn, {len(got['failed'])} failed", "INFO", p["id"]); return got
    _rate(p, script, wd, rows, clock)
    with CG.laid_own(script):
        names = _names(rows, clock); left = set(_missing(p, rows, clock)); bad = []; made = 0; d = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(d, exist_ok=True)
        from whatifs import machine_time as MT
        small = MT.repo_public() is False
        every = CG.shares(rows, clock, CG.machines(rows, clock)); mine = set().union(*[every[j] for j in range(k, len(every), MACHINES)]) if k < len(every) else set()      # the film's shares grow with its out rate (comicstage.machines); this workflow's four machines take theirs in turn
        for n in sorted(mine):
            if n not in left: continue
            try: CG.draw(rows, clock, n, os.path.join(d, names[n]), **({"size": SMALL} if small else {}))
            except CG.NotDrawn as x: bad.append(n); log(f"stage: {p['id']} scene {n}: {scrub(x)[:300]}", "WARN", p["id"]); continue
            SF._store(p, WHAT.format(n), wd, [os.path.join("silent.mp4.scenes", names[n]), os.path.join("silent.mp4.scenes", names[n][:-4] + ".json")], {"file": names[n]}); made += 1
        log(f"stage: {p['id']} machine {k}: {made} scenes drawn, {len(bad)} failed", "INFO", p["id"]); return {"ok": not bad, "made": made, "failed": bad}

def _named(p):
    """2 Jan 2027: a film of the desk's made by hand while COMIC_ON is FALSE: the cell LONG_ALONE still names it, so the machines start its own job again the same way; else it would lie until a person starts it."""
    from whatifs import comicfilm as CF
    try: a = CF.asked()
    except ValueError: return False
    return bool(p.get("desk") and a and len(a) == 2 and a[1] is None and a[0] == str(p["desk"]).lower() and not S("COMIC_ON", bool))

def _go_on(p):
    """The pictures are all home: the maker is started again (a film started by hand stays a practice). The one place this is asked, painted film or stage film."""
    from whatifs import builds as BLD
    return bool(BLD.dispatch("special.yml", {"kind": "set", **({"rehearse": "true"} if _practice(p) or _named(p) else {})}))

def done(film, now=None):
    """After the last machine: when every scene is there the film's own job is started at once; what is missing is asked for again at once, as long as the round has a start left."""
    from whatifs import builds as BLD
    now = now or now_utc(); p, why = _film(film, now)
    if not p: log(f"stage: {why}"); return False
    wd = os.path.join(WORK, f"{p['id']}_done"); rows, clock, script = _load(p, wd)
    from whatifs import paintfilm as PF
    if PF.is_painted(script):
        left = _missing(p, rows, clock, script)
        if left:
            log(f"stage: {p['id']}: {len(left)} painted segments are missing", "WARN", p["id"])
            if int(p.get("draws") or 0) < STARTS:
                try: _ask(p, left, now, script, wd)
                except SF.Waits as x: log(f"stage: {p['id']}: {x}", "INFO", p["id"])
            else: log(f"{LAST_START} of {p['id']}: {len(left)} segments", "WARN", p["id"])
            return False
        return _go_on(p)
    _rate(p, script, wd, rows, clock)
    with CG.laid_own(script):
        left = _missing(p, rows, clock)
        if left:
            log(f"stage: {p['id']}: {len(left)} scenes are missing", "WARN", p["id"])
            if int(p.get("draws") or 0) < STARTS:
                try: _ask(p, left, now, script, wd)
                except SF.Waits as x: log(f"stage: {p['id']}: {x}", "INFO", p["id"])
            else: log(f"{LAST_START} of {p['id']}: {len(left)} scenes", "WARN", p["id"])
            return False
        return _go_on(p)
