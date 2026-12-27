"""THE STAGE'S DRAWING JOB: the scenes of one film of the stage are drawn at once, by four machines of GitHub's or by Modal's ordinary processors. See docs/CURRENT/SYSTEM.md."""
# Such a film has about 15,000 frames, too many for one machine's job (.github/workflows/stage.yml). Each scene is kept in Drive as soon as it is made; the film's own job (comicfilm) asks for them, waits and joins.
# TWO ROADS, one cell (STAGE_ROAD): GitHub's four machines while the code is public (they cost nothing then); once it is private their minutes are counted, and Modal's processors draw inside the month's free credit (cloud below,
# cloud_stage.py over there). What Modal does not bring home GitHub draws at once, smaller while its minutes are counted.
from __future__ import annotations
import datetime as dt, json, os, re, shutil, tempfile, time
from concurrent.futures import ThreadPoolExecutor

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, quiet, scrub, store
from whatifs import cloud_stage as CD, comicstage as CG, setfilm as SF, setplan as SPL

MACHINES = 4                    # stage.yml's machines
WAIT_H, STARTS, LAST_H = 1.0, 3, 2.75         # a run that brought no end for so long is asked again (one more waits behind it, and draws only what is missing); so many starts for one round of a film
JOB_USD = {"modal": 0.15, "machines": 0.60}      # GitHub's own minutes of a road once the code is private (an estimate: one machine that waits; four that draw at 1280 x 720)
SMALL = (1280, 720)
WHAT = "scene{:03d}"


def _keep(p):
    from whatifs import comicfilm as CF
    CF._keep(p)

def _names(rows, clock):
    """The file of each scene, by its number: what it is called when it is drawn from these rows by this drawer."""
    return CG.files(rows, clock)

def _missing(p, rows, clock):
    kept = {k: json.loads(r.get("json") or "{}").get("file") for k, r in SF._rows(p).items()}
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
    """The film's scenes with its written own scenes (script["own"]) laid in the stage folder, so every name and every drawing here matches the machines'; taken away after."""
    with CG.laid_own(script):
        return _scenes(p, script, v, wd, now)


def _scenes(p, script, v, wd, now=None):
    """The film without sound, joined from its scenes, or Waits while the machines draw them. The machines are asked once; asked again when WAIT_H brought no end; after STARTS the film is held."""
    now = now or now_utc(); rows, clock = script["rows"], v["clock"]; left = _missing(p, rows, clock); r, a = int(p.get("rounds") or 0), int(p.get("again") or 0)
    if not left:
        SF._back(p, wd); p.update(drawing=None); notes = []; out = CG.film(rows, {}, clock, os.path.join(wd, "silent.mp4"), notes=notes)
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

def _film(film, now):
    """The film in the making when it is this one and may be worked on, else the reason why not."""
    from whatifs import comicfilm as CF, manage as MG
    p = CF.current() if re.fullmatch(r"[A-Z0-9]{3,30}", str(film or "")) else None
    if not p or p["id"] != film: return None, "this film is not in the making"
    if MG.paused() and not p.get("hand"): return None, "the engine is paused"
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
    with CG.laid_own(script):      # taken away however this ends, also on an error while the papers are made
        return _cloud(film, now, p, wd, rows, clock)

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
    most = round(min(room, 2 * need), 4); d = tempfile.mkdtemp(prefix="stage_"); run = f"{film}-draw-{iso(now)}"; parts = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(parts, exist_ok=True); made, r = [], {"closed": True, "usd": 0.0, "why": "crash"}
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
        log(f"stage: {film}: {len(made)} of {len(all_left)} scenes came home, USD {row['usd']:.2f} counted" + (f" ({row['why']})" if row["why"] else ""), "INFO", film)
        if not made: return no(why or "nothing came home")
        return {"ok": not bad, "made": len(made), "failed": bad}
    finally: shutil.rmtree(d, ignore_errors=True)

def part(film, k, now=None):
    """Machine k's share: its scenes that are not kept yet, one after another, each kept at once. A scene that fails is named and the next one is drawn: the film's own job asks again."""
    now = now or now_utc(); p, why = _film(film, now)
    if not p: log(f"stage: nothing is drawn: {why}"); return {"ok": False, "why": why}
    wd = os.path.join(WORK, f"{p['id']}_{k}"); rows, clock, script = _load(p, wd)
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

def done(film, now=None):
    """After the last machine: when every scene is there the film's own job is started at once; what is missing is asked for again at once, as long as the round has a start left."""
    from whatifs import builds as BLD
    now = now or now_utc(); p, why = _film(film, now)
    if not p: log(f"stage: {why}"); return False
    wd = os.path.join(WORK, f"{p['id']}_done"); rows, clock, script = _load(p, wd)
    with CG.laid_own(script):
        left = _missing(p, rows, clock)
        if left:
            log(f"stage: {p['id']}: {len(left)} scenes are missing", "WARN", p["id"])
            if int(p.get("draws") or 0) < STARTS:
                try: _ask(p, left, now, script, wd)
                except SF.Waits as x: log(f"stage: {p['id']}: {x}", "INFO", p["id"])
            return False
        return bool(BLD.dispatch("special.yml", {"kind": "set", **({"rehearse": "true"} if p.get("hand") else {})}))
