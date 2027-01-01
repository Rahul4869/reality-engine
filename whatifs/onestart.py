"""ONE START FOR A FILM AND ITS SHORTS (cell ONE_START_ON, FALSE as it ships): the film's clips, then those of its Shorts that are sure to be made, then the film's refused scenes, all on one machine that stays up between them. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027: every start of the film machine pays its load again, and a film with two Shorts paid it three times. Once the film's first scenes have passed the look, its Shorts are chosen and painted upright while the
# machine still makes the film; their orders go out the moment the film's is over. Each Short's clips lie in the store until its own day. Whatever is late or fails here leaves the Short its own start, as before.
from __future__ import annotations
import hashlib, json, os, shutil, threading

from whatifs.core import S, iso, log, now_utc, scrub, store

WAIT_S = 56      # so long the machine waits for the next order: what the quickest start ever measured costs (39 s of loading and 17 s for the slower first clip), so that waiting is never dearer than a new start
ROW_MOST = 30000 # letters the film's row of scenes may have before one more Short is written on it (setplan._row refuses 48,000)
NOW = {}         # {a film at its machine: its _One}; and while a Short's orders are only written down: {its name: a _Gather}
LIE = {}         # {a Short's name: {a clip's key: its files}}: made with its film and not asked for yet


def on():
    try: return S("ONE_START_ON", bool)
    except Exception: return False


class Gathered(BaseException):      # no except Exception on the way may take it for a fault
    def __init__(self, jobs): super().__init__("its orders are written down"); self.jobs = jobs


class _Gather:
    def takes(self, what, jobs, ep, film=None): raise Gathered([dict(j) for j in jobs])


# ------------------------------------------------------------------ what paintalive asks
def door(ep):
    """Who makes these clips: the free machine as ever; for a film under held() its one machine; for a Short whose clips were made with its film, what lies here first."""
    from whatifs import freemotion as FM
    if str(ep) in NOW: return NOW[str(ep)].takes
    if not LIE.get(str(ep)): return FM.takes
    def take(what, jobs, ep_, film=None, watch=None):
        lie = LIE.get(str(ep)) or {}; got = {str(j["key"]): lie.pop(str(j["key"])) for j in jobs if j.get("seed") is None and str(j["key"]) in lie}; rest = [j for j in jobs if str(j["key"]) not in got]
        return {**got, **(FM.takes(what, rest, ep_, film=film, **({"watch": watch} if watch else {})) if rest else {})}
    return take


def held(p, script, v, wd, go, take=None):
    """One order of a film's clips (go) with its machine kept up for its Shorts. Switched off, or with a machine handed in, it is go() and nothing else."""
    if take is not None or not on(): return go()
    fid = str(p["id"]); one = NOW[fid] = _One(p, script, v, wd)
    try: got = go()
    except BaseException as e:
        NOW.pop(fid, None)
        if not isinstance(e, Exception): one.let_go(); raise      # the job itself is ended: nothing is waited for; what is open stands at its most until the meter tells
        one.end(); raise
    NOW.pop(fid, None); one.end(); return got


def gathers(ep): return isinstance(NOW.get(str(ep)), _Gather)


def passed(fid):
    """The film's first scenes have passed the look: from here on its Shorts may be painted."""
    if isinstance(NOW.get(str(fid)), _One): NOW[str(fid)].passed = True


def short_left_inr(p):
    """What the film's stop must still keep for its Short's paintings: nothing once they are painted."""
    from whatifs import flowplan as FP
    return 0.0 if p.get("one_up") else FP.short_inr()


# ------------------------------------------------------------------ what a Short's own day asks
def waiting(p):
    """Do clips of this Short lie in the store, made with its film?"""
    return bool(isinstance(p.get("early"), dict) and p["early"].get("clips"))


def home(p, wd):
    """They come down, with what was seen in its paintings. Nothing came = the Short asks the machine as ever."""
    from whatifs import lookfirst as LF, setfilm as SF
    ep = str(p["ep"])
    if not waiting(p) or ep in LIE: return
    at = os.path.join(wd, LF.FILE)
    try:
        q = {"id": p["early"]["id"]}; had = LF._known(wd); note = json.loads((SF._rows(q).get("early") or {}).get("json") or "{}"); SF._back(q, wd, "early")
        if had:
            os.makedirs(os.path.dirname(at), exist_ok=True); both = {**LF._known(wd), **had}
            with open(at, "w", encoding="utf-8", newline="\n") as f: json.dump(both, f)
        LIE[ep] = {k: x for k, z in (note.get("takes") or {}).items() if (x := [os.path.join(wd, y) for y in z if os.path.isfile(os.path.join(wd, y))])}
    except Exception as e: log(f"the clips made with its film did not come down for {ep} ({type(e).__name__}: {scrub(e)[:80]}): it asks the machine itself", "WARN", ep)


def lies(p):
    """What a machine would be asked for in dollars for the clips that lie here; 0 = none do."""
    return float(p["early"].get("usd") or 0) if LIE.get(str(p.get("ep"))) else 0.0


def _at(voice, c):
    from whatifs import scenecut as SC
    t = SC.times(voice); return hashlib.sha256(json.dumps([t.get(k) for k in range(c["i"], c["j"] + 1)]).encode()).hexdigest()[:12]


def _sign(script, c):
    """What the Short's paintings were ordered from."""
    from whatifs import paintcut as PC
    shots = (script.get("painted") or {}).get("shots") or []; a, b = PC.slice_for_window(shots, c["t0"], c["t1"])
    return hashlib.sha256(json.dumps([[s.get("n"), f.get("first"), f.get("place"), f.get("view"), [x.get("name") for x in f.get("who") or []]] for s in shots[a:b] if isinstance(s, dict) for f in [s.get("flow") or {}]], sort_keys=True).encode()).hexdigest()[:12]


def still(script, voice, plan):
    """The scenes that were chosen with the film, as far as the finished film is still the one they were chosen from."""
    if not any(c.get("early") for c in plan): return plan
    from whatifs import viewer as VW
    out = []
    for c in plan:
        if c.get("early"):
            if c["early"].get("at") != _at(voice, c) or VW.on() and VW.begins_in(c["t0"], script.get("lame") or []): continue      # another voice, or a stretch that viewers leave
            if c["early"].get("sign") != _sign(script, c): c = {k: x for k, x in c.items() if k not in ("early", "flow_up")}      # the film's scenes were told anew: painted anew too
        out.append(c)
    return out


def _back(p):
    """What the film itself still needs under its stop: its last looks and its mend go before its Shorts."""
    from whatifs import eyemend as EYE, paintalive as PA
    return PA._last_looks_inr(p.get("seconds")) + EYE.aside_inr(p)


def _most(p, now):
    """How many of this film's Shorts go with it: its first, and the second only where it is sure to be made: one answer for everybody (scenecut.carried: it takes no dollar and no rupee from a long film still owed),
    the last Shorts are shown (monday.second_ok) and the film's own stop holds both after its own last looks. Where carried() is not there or cannot be read: the first alone."""
    import inspect
    from whatifs import comicfilm as CF, flowplan as FP, scenecut as SC
    if not SC.on(): return 0
    fid = str(p["id"]); room = lambda *a: SC.room(now, *a) if "lid" in inspect.signature(SC.room).parameters else SC.room(now)
    if SC.limit() < 2 or not getattr(SC, "carried", lambda *a: False)(fid, now): return min(1, room())
    try:
        from whatifs import monday as MON
        if not MON.second_ok(): return min(1, room())
    except ImportError: pass
    return min(2 if CF._fits(p, 2 * FP.short_inr() + _back(p), "pictures") else 1, room(fid))


def _boards(pick, script, cands, wd):
    """{"boards": three of the film's paintings a scene, side by side}, where the chooser can look at them (scenecut.look_pick): the film itself is not there yet. {} = it reads the words alone."""
    import inspect
    from whatifs import paintcut as PC
    if "boards" not in inspect.signature(pick).parameters: return {}
    try:
        import cv2, numpy as np
        painted, out = script["painted"], []; shots = painted["shots"]
        for n, c in enumerate(cands):
            a, b = PC.slice_for_window(shots, c["t0"], c["t1"]); row = []
            for share in (.06, .5, .94):
                x = shots[min(b - 1, a + int((b - a) * share))]; im = cv2.imread(os.path.join(wd, painted["fields"][x["layers"][0]["place"]]["pic"])); row.append(cv2.resize(im, (512, 288), interpolation=cv2.INTER_AREA))
            at = os.path.join(wd, f"early_board_{n}.jpg"); cv2.imwrite(at, np.hstack(row), [cv2.IMWRITE_JPEG_QUALITY, 85]); out.append(at)
        return {"boards": out}
    except Exception as e: log(f"one start: the scenes are chosen without their paintings ({type(e).__name__}: {scrub(e)[:80]})", "WARN"); return {}


# ------------------------------------------------------------------ one film at its machine
class _One:
    def __init__(self, p, script, v, wd):
        self.p, self.script, self.v, self.wd = p, script, v, wd; self.passed = self.asked = self.full = False
        self.u = self.thread = self.st = None; self.todo, self.ready, self.sent = None, [], []; self.told = 0.0; self.row = None

    # ---- the film's own orders
    def takes(self, what, jobs, ep, film=None, watch=None):
        from whatifs import cloud_motion as CM, freemotion as FM
        self.join(); first, self.asked = not self.asked, True; o = None
        try:
            if first or self.up():
                o = self.open(jobs, ep, film, CM.WHOLE_USD_MOST, True)
                if o is None: return {}
                self.run(o, watch); got = self.shut(o)
                if first and not o["cut"]: self.send()
                return got
        except Exception as e:      # the row that was opened stands at its most, as after a killed job
            log(f"one start: {type(e).__name__}: {scrub(e)[:100]}: the film goes on without it", "WARN", ep); self.let_go(); self.passed = False
            if first: return {k: [x for x in [o["home"][m][0] for m in sorted(o["home"]) if o["keys"][m[0]] == k and not o["home"][m][1]] if x] for k in o["keys"]} if o else {}      # what is home is paid
        return FM.takes(what, jobs, ep, film=film, **({"watch": watch} if watch else {}))

    def up(self): return self.u is not None and self.u.up()

    def open(self, jobs, ep, film, top, mine):
        """An order written down and its row at its most, before its machine is asked; None = no room, no time or nothing to ask."""
        from whatifs import cloud_motion as CM, freemotion as FM
        if not all(os.environ.get(k) for k in FM.KEYS) or not FM._py(): return None
        send, files, keys = FM._order("clip", jobs, ep)
        if not send: return None
        rows = FM._rows(); warm = self.up(); load = CM.TAKES_LOAD_S + CM.FIRST_S + CM.BOOT - CM.SPARE if warm else 0.0; secs = lambda t: CM.takes_s(send, t) - load
        room = min(FM.stop_usd() - FM.used_usd(rows), float(film) - FM.spent_usd(ep, rows), CM.WHOLE_USD_MOST - (self.u.usd() if self.u else 0.0) - sum(o["most"] for o in self.sent)); most = round(min(room, top, secs(True) * 1.2 * CM.RATE), 4); limit = FM._film_limit_s()
        if limit < secs(False) or most < secs(False) * CM.RATE * 1.1: log(f"one start: no {'time' if limit < secs(False) else 'room'} for {len(send)} clips of {ep}", "INFO", ep); return None
        run = f"{ep} one {iso()} {os.urandom(2).hex()}"; to = os.path.join(FM.WORK, "free_takes", FM._safe(ep)); os.makedirs(to, exist_ok=True)
        store().append(FM.TAB, [{"run": run, "month": FM.month(), "ts": iso(), "ep": ep, "state": "open", "asked": len(send), "used": 0, "usd_most": most, "usd": most, "freed_inr": 0}])
        if not any(str(r.get("run")) == run for r in FM._rows()): raise RuntimeError("the order's row is not in the Sheet")
        return {"ep": ep, "run": run, "jobs": jobs, "send": send, "files": files, "keys": keys, "most": most, "limit": limit, "ahead": max(0.0, secs(False) - (0 if warm else CM.BOOT)), "load": CM.TAKES_LOAD_S + CM.FIRST_S, "stop": FM.stop_usd(), "drop": float(FM._margin()),
                "to": to, "name": FM._safe(run), "home": {}, "cut": False, "r": None, "at": "", "count": None, "mine": mine}

    def run(self, o, watch=None):
        """The order on the machine. Nothing is written into the Sheet here: a Short's orders run beside the film's looks."""
        from whatifs import cloud_motion as CM, freemotion as FM
        if self.u is None: self.u = FM._Up("clip", min(WAIT_S, FM._wait_s("clip")))
        u, seen = self.u, [0]
        def early(report, at, n):
            FM._early("clip", o["send"], o["keys"], report, at, o["to"], o["name"], o["home"], n)
            if len(o["home"]) == seen[0]: return
            seen[0] = len(o["home"]); made = {}
            for (i, _take), (path, fault) in sorted(o["home"].items()): made.setdefault(o["keys"][i], []).extend([path] if path and not fault else [])
            if watch and watch(made): o["cut"] = True; u.close(); return
            if o["mine"]: self.paint()
        u.early = early; before = u.usd(); allow = before + o["most"]
        o["r"], _warm, o["at"] = u.ask({"what": "clip", "make": "clip", "jobs": o["send"], "files": o["files"], "remakes": CM.REMAKES, "allow": allow, "spent": before, "limit": max(o["limit"] / 2, o["limit"] - 20), "busy": FM.BUSY_S, "ahead": o["ahead"], "load": o["load"],
                                        "drop": o["drop"], "stop": o["stop"], "alone": False, "wait": u.wait, "shelf": "", "name": o["name"]}, allow, o["limit"])
        o["count"] = u.count

    def shut(self, o):
        """What came home, and the row at its count: what the machine has cost since the last row, its wait with it."""
        from whatifs import freemotion as FM
        r = o["r"]
        if r is None: FM.store().update(FM.TAB, "run", o["run"], {"state": "closed", "used": 0, "usd": 0.0, "why": "gone", "closed": iso()}); return {}      # the machine had left: nothing was asked of it
        got, _bad = FM._bring("clip", o["send"], o["keys"], r.get("takes") or [], o["at"], o["to"], o["name"], o["home"]); usd = round(max(0.0, o["count"] - self.told), 4); self.told = o["count"]
        why = "look" if o["cut"] else str(r.get("why") or ""); row = {"state": "closed", "used": len(got), "usd": usd, "freed_inr": round(len(got) * FM._clip_inr(), 2), "why": why, "closed": iso()}
        if o["cut"] and not r.get("closed"): row = {"state": "open", "used": len(got), "usd": usd}      # its client did not say in time what it cost (freemotion._takes_run)
        else: FM._money(FM.booked_usd(o["run"]), usd, o["ep"])
        if not store().update(FM.TAB, "run", o["run"], row): log("one start: the row was not closed; it stays at its most", "WARN", o["ep"])
        if o["mine"]: self.row = (o["run"], usd)
        log(f"one start: {len(got)} of {len(o['keys'])} clips came home, USD {usd:.2f} counted, " + (f"the model in after {r['load_s']:.0f} s" if r.get("load_s") else "on the machine that was up") + (f" ({why})" if why else ""), "INFO", o["ep"]); return got

    # ---- the Shorts
    def paint(self):
        """One Short chosen and painted while the machine makes the film; called each time one more clip is home."""
        if not self.passed or self.full: return
        try: self._paint()
        except Exception as e: self.full = True; log(f"one start: no Short goes with the film ({type(e).__name__}: {scrub(e)[:100]})", "WARN", self.p["id"])

    def _marks(self, fid):
        """The film's little stories, where its Shorts are cut by them (scenecut.marks_kept): a Short that goes with its film is the same whole story as one made on its own day."""
        import inspect
        from whatifs import scenecut as SC
        if "marks" not in inspect.signature(SC.pick_scenes).parameters or not hasattr(SC, "marks_kept"): return {}
        return {"marks": SC.marks_kept(self.script, self.v, fid, str(self.p.get("title") or "")) or None}

    def _choose(self):
        from whatifs import paintalive as PA, scenecut as SC
        fid, now = str(self.p["id"]), now_utc(); self.st = SC._state(fid); most = _most(self.p, now)
        if most < 1 or self.st["made"] or self.st["now"] or self.st["plan"] or self.st["no"] or PA.short_usd() < PA.SHORT_USD - 1e-9: return []      # painted by an earlier job: each has its own start
        cands = SC.pick_scenes(self.script, self.v, taken=[], n=3, now=now, **self._marks(fid)) or SC.pick_scenes(self.script, self.v, taken=[], n=3, now=now); got = SC.look_pick(self.script, self.v, cands, fid, limit=most, long_title=str(self.p.get("title") or ""), **_boards(SC.look_pick, self.script, cands[:3], self.wd)) if cands else []
        got = sorted(got or [], key=lambda x: (not x.get("send"), x.get("alone") is False, not x.get("loops")))      # the order in which the Short's own job takes them (scenecut._run)
        for k, c in enumerate(got): c["early"] = {"id": f"{fid}-up{k + 1}", "at": _at(self.v, c), "sign": _sign(self.script, c)}; c["flow_up"] = {"fields": {}, "tried": {}}
        if got: self.st["plan"] = got; SC._keep(fid, self.st, now)
        return list(got)

    def _paint(self):
        from whatifs import comicfilm as CF, flowplan as FP, freemotion as FM, paintalive as PA, paintcut as PC, scenecut as SC, shorts2 as SH
        if self.todo is None: self.todo = self._choose()
        if not self.todo or len(json.dumps(self.st)) > ROW_MOST: self.full = True; return
        p, fid, script, now = self.p, str(self.p["id"]), self.script, now_utc(); c = self.todo.pop(0); sp = {**c, "ep": c["early"]["id"]}; painted = script["painted"]; shots = painted["shots"]
        if PA.short_usd(len(self.ready) + 1) < (len(self.ready) + 1) * PA.SHORT_USD - 1e-9: self.todo = []; return
        keep = lambda: SC._keep(fid, self.st, now); back = _back(p); fits = lambda inr: CF._fits(p, inr + back, "pictures") and SH._budget_ok(inr, now)[0]      # the film's own last looks and its mend go before its Shorts
        ups = SC.painted_cut(script, self.v, sp, self.wd); PC.STOOD.clear(); of = [shots[x["at"]] if isinstance(x, dict) and isinstance(x.get("at"), int) and 0 <= x["at"] < len(shots) else {} for x in ups]
        ups, lost = FP.short(fid, script, sp, ups, self.wd, PC.report(ups, of, painted.get("fields") or {}, folder=self.wd, only_lost=True), keep, fits)
        if lost or not c["flow_up"]["fields"]: return      # its own job paints what is missing
        p["one_up"] = int(p.get("one_up") or 0) + 1; CF._keep(p); ep = sp["ep"]; NOW[ep] = _Gather()
        try: PA.order({"id": ep}, {**script, "painted": {**painted, "plans": [[x] for x in ups], "shots": of}}, self.wd, None, None, max(0.0, min(PA.PHONE_USD, FM.credit_left(), PA.short_usd())), up=True, film=(fid, 0, fits))
        except Gathered as g:
            if len(g.jobs) >= PA.MOVING_LEAST * len(ups): self.ready.append((c, g.jobs))
        finally: NOW.pop(ep, None)

    def send(self):
        """The film's order is over: its Shorts' go out at once, one after the other, while the film is looked at. One that is not painted by now has its own start on its own day: painting takes longer than a start costs."""
        from whatifs import cloud_motion as CM, paintalive as PA
        self.full = True; ready, self.ready = self.ready, []
        for c, jobs in ready:
            if not self.up(): return
            try: o = self.open(jobs, c["early"]["id"], PA.PHONE_USD, CM.TAKES_USD_MOST, False)
            except Exception as e: log(f"one start: a Short's order was not written down ({type(e).__name__})", "WARN", c["early"]["id"]); continue
            if o: self.sent.append(dict(o, c=c))
        def go():
            for o in self.sent:
                try:
                    if not self.up(): return      # never a new machine from here
                    self.run(o)
                except Exception as e: o["broke"] = type(e).__name__; return
        if self.sent: self.thread = threading.Thread(target=go, daemon=True); self.thread.start()

    def join(self):
        if not self.thread: return
        self.thread.join(); self.thread = None; sent, self.sent = self.sent, []
        for o in sent:
            try:
                if o.get("broke"): log(f"one start: a Short's order broke ({o['broke']}): its row stands at its most until the meter tells", "WARN", o["ep"]); continue
                if got := self.shut(o): self.lay(o, got)
            except Exception as e: log(f"one start: the clips of a Short were not kept ({type(e).__name__}: {scrub(e)[:80]}): it has its own start", "WARN", o["ep"])

    def lay(self, o, got):
        """A Short's clips into the store, for its own day."""
        from whatifs import cloud_motion as CM, lookfirst as LF, scenecut as SC, setfilm as SF
        takes, names = {}, [LF.FILE] if os.path.isfile(os.path.join(self.wd, LF.FILE)) else []; os.makedirs(os.path.join(self.wd, "early"), exist_ok=True)
        for k, files in got.items():
            for n, f in enumerate(files): rel = f"early/{o['ep']}_{k}_{n}.mp4"; shutil.copyfile(f, os.path.join(self.wd, rel)); takes.setdefault(k, []).append(rel); names.append(rel)
        SF._store({"id": o["ep"]}, "early", self.wd, names, {"takes": takes}); o["c"]["early"].update(clips=len(takes), usd=round(CM.takes_s(o["send"], False) * CM.RATE * 1.2, 3)); SC._keep(str(self.p["id"]), self.st, now_utc())

    # ---- the end
    def let_go(self):
        if self.u:
            try: self.u.close()
            except Exception as e: log(f"one start: the machine was not closed in order ({type(e).__name__}); it ends itself within its wait", "WARN", self.p["id"])

    def end(self):
        """The machine is let go of; what it cost since the last row (its last wait) is put onto the film's."""
        from whatifs import freemotion as FM
        try:
            self.join(); self.let_go()
            if not self.u: return
            usd = round(max(0.0, self.u.usd() - self.told), 4)
            if usd and self.row: FM._money(FM.booked_usd(), usd, self.p["id"]); store().update(FM.TAB, "run", self.row[0], {"usd": round(self.row[1] + usd, 4)})
            shutil.rmtree(self.u.d, ignore_errors=True)
        except Exception as e: log(f"one start: its end was not in order ({type(e).__name__}: {scrub(e)[:80]})", "WARN", self.p["id"])
