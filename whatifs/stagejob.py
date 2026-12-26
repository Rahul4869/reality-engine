"""THE STAGE'S DRAWING JOB: four free machines draw the scenes of one film of the stage at once. See docs/CURRENT/SYSTEM.md."""
# Such a film has about 15,000 frames, too many for one machine's job (.github/workflows/stage.yml). Each scene is kept in Drive as soon as it is made; the film's own job (comicfilm) asks for them, waits and joins. Nothing here is paid.
from __future__ import annotations
import datetime as dt, json, os, re

from whatifs.core import WORK, iso, log, now_utc, parse_iso, scrub
from whatifs import comicstage as CG, setfilm as SF, setplan as SPL

MACHINES = 4                    # stage.yml's machines
WAIT_H, STARTS = 3.0, 3         # a run that kept nothing new for so long is dead; so many starts for one round of a film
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

def scenes(p, script, v, wd, now=None):
    """The film without sound, joined from its scenes, or Waits while the machines draw them. The machines are asked once; asked again when WAIT_H brought no end; after STARTS the film is held."""
    from whatifs import builds as BLD
    now = now or now_utc(); rows, clock = script["rows"], v["clock"]; left = _missing(p, rows, clock); r = int(p.get("rounds") or 0)
    if not left:
        SF._back(p, wd); p.update(drawing=None); notes = []; out = CG.film(rows, {}, clock, os.path.join(wd, "silent.mp4"), notes=notes)
        for n in notes: log(f"comic film {p['id']}: {n}", "INFO", p["id"])
        return out
    if p.get("draw_round") != r: p.update(draw_round=r, draws=0, drawing=None)
    out = parse_iso(p.get("drawing"))
    if out and now - out < dt.timedelta(hours=WAIT_H): raise SF.Waits(f"its pictures are being drawn: {len(left)} scenes are still to come")
    if int(p.get("draws") or 0) >= STARTS: raise SF.Held(f"the drawing machines were started three times and {len(left)} of its scenes are still missing")
    if not BLD.dispatch("stage.yml", {"film": p["id"]}): raise SF.Waits("the drawing machines did not start: the next job asks again")
    p.update(drawing=iso(now), draws=int(p.get("draws") or 0) + 1); _keep(p); raise SF.Waits(f"its pictures are being drawn: {len(left)} scenes by {MACHINES} machines")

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
    return got[0]["rows"], got[1]["clock"]

def part(film, k, now=None):
    """Machine k's share: its scenes that are not kept yet, one after another, each kept at once. A scene that fails is named and the next one is drawn: the film's own job asks again."""
    now = now or now_utc(); p, why = _film(film, now)
    if not p: log(f"stage: nothing is drawn: {why}"); return {"ok": False, "why": why}
    wd = os.path.join(WORK, f"{p['id']}_{k}"); rows, clock = _load(p, wd); names = _names(rows, clock); left = set(_missing(p, rows, clock)); bad = []; made = 0; d = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(d, exist_ok=True)
    for n in sorted(CG.shares(rows, clock, MACHINES)[k]):
        if n not in left: continue
        try: CG.draw(rows, clock, n, os.path.join(d, names[n]))
        except CG.NotDrawn as x: bad.append(n); log(f"stage: {p['id']} scene {n}: {scrub(x)[:300]}", "WARN", p["id"]); continue
        SF._store(p, WHAT.format(n), wd, [os.path.join("silent.mp4.scenes", names[n]), os.path.join("silent.mp4.scenes", names[n][:-4] + ".json")], {"file": names[n]}); made += 1
    log(f"stage: {p['id']} machine {k}: {made} scenes drawn, {len(bad)} failed", "INFO", p["id"]); return {"ok": not bad, "made": made, "failed": bad}

def done(film, now=None):
    """After the last machine: when every scene is there the film's own job is started at once, else the clock starts it (scenes asks again)."""
    from whatifs import builds as BLD
    now = now or now_utc(); p, why = _film(film, now)
    if not p: log(f"stage: {why}"); return False
    rows, clock = _load(p, os.path.join(WORK, f"{p['id']}_done")); left = _missing(p, rows, clock)
    if left: log(f"stage: {p['id']}: {len(left)} scenes are missing", "WARN", p["id"]); return False
    return bool(BLD.dispatch("special.yml", {"kind": "set", **({"rehearse": "true"} if p.get("hand") else {})}))
