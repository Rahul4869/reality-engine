"""The small proof of a judge whose model was retired: the new one answers and catches two planted faults, by itself, before films go on. See docs/CURRENT/SYSTEM.md."""
# Row 25 (24 Dec 2026). The paid exams (calibrate.yml) are hashed with the model they were made on, so the day Google stops serving it the door shuts on every new Short, and
# after 10 January nobody is there to start an exam. This proof is weaker than those and never takes their place: it counts only while the newest paid exam passed and nothing
# of the judge but its model has moved since (`_only_the_model`); a paid exam of the new model outranks it. At most Rs 60 a version, one try a day, two misses end it.
import datetime as dt, os, shutil, tempfile
from whatifs.core import COST_TAPS, S, cost_mark, iso, log, now_utc, parse_iso, scrub, store

FEATURE, KEY, MOST_INR, CATCH, MISSES, GAP_H = "small_proof", "judge_small", 60.0, 2, 2, 24
PLAIN = {"gem_pro": "checks your finished films", "gem_flash": "checks the pictures of your Shorts"}      # the two roles a paid exam stands on (drift.PROOFS)


class _Void(RuntimeError):
    """No answer about the judge: a look was not read, or the money door said no. Never a miss."""


def _mod(role):
    from whatifs import filmjudge as FJ, stillsproof as SPF
    return FJ if role == "gem_pro" else SPF


def _only_the_model(mod, row):
    """Is the exam of this row the judge's own but for the model behind it: its version, worked out again under the row's own model, is the row's version."""
    from whatifs import publicdoor as DOOR
    ev = DOOR._ev(row); was = mod._model
    if not ev.get("model") or ev["model"] == was(): return False
    mod._model = lambda: ev["model"]
    try: return mod.version() == str(ev.get("version") or "")
    finally: mod._model = was


def _exams(role):
    """The newest paid exam of this judge, where it passed (the film judge: of each form)."""
    from whatifs import filmjudge as FJ, publicdoor as DOOR
    last, name = {}, DOOR.CALIBRATED if role == "gem_pro" else DOOR.STILLS_PROOF
    for r in store().rows("Feature_Ledger"):
        if r.get("stage") == DOOR.STAGE and r.get("feature") == name: last[str(r.get("episode_id") or "")] = r
    return [r for r in last.values() if str(r.get("status") or "").strip().lower() == "pass" or role == "gem_pro" and FJ.door_minus_design(DOOR._ev(r))]


def tries(role):
    """The small proofs made of this judge at its present version, oldest first."""
    from whatifs import publicdoor as DOOR
    v = _mod(role).version()
    return [r for r in DOOR._rows(f"JUDGE-small-{role}", FEATURE) if str(DOOR._ev(r).get("version") or "") == v]


def counts(role, exam):
    """Does a small proof stand in for this passed paid exam (the door asks: publicdoor.judge_ready, stills_proven)?"""
    ts = tries(role)
    return bool(ts) and ts[-1]["status"] == "pass" and _only_the_model(_mod(role), exam)


def owed():
    """The judges whose model moved off their paid exam, with no small proof yet and a try left."""
    from whatifs import publicdoor as DOOR
    out = []
    for role in PLAIN:
        mod, ts, exams = _mod(role), tries(role), _exams(role)
        if not mod._model() or ts and ts[-1]["status"] == "pass" or sum(r["status"] == "fail" for r in ts) >= MISSES: continue
        if any(DOOR._ev(r).get("version") == mod.version() for r in exams): continue
        if any(_only_the_model(mod, r) for r in exams): out.append(role)
    return out


def due(now=None):
    """The tick asks (judgejob.start): the stamp of a small proof to be made now, or "" - one start a day, and at once when the model moved again."""
    now = now or now_utc(); roles = owed()
    if not roles: return ""
    stamp = " ".join(f"{r}={_mod(r)._model()}" for r in roles); at, _, last = str(S("SMALL_PROOF_AT") or "").partition(" ")
    return "" if last == stamp and parse_iso(at) and now - parse_iso(at) < dt.timedelta(hours=GAP_H) else f"{iso(now)} {stamp}"


def _films(work, buy):
    """The film judge: a clean clip of ours it calls clean, then the same clip with one fault planted, until two faults are caught."""
    from whatifs import filmjudge as FJ, stranger as ST
    got = 0
    for name, path in FJ.bases():
        small = os.path.join(work, f"{name}.mp4"); ST.small_copy(path, small); worst = FJ._worst_inr(FJ._duration(small)); a = buy(lambda: FJ.look(small), worst)
        for kind, field in (("text", "captions_ok"), ("slate", "ends_clean")):
            if a.get(field) is not True: continue                          # not clean before the fault: a no after it proves nothing
            bad = FJ.plant(small, kind, os.path.join(work, f"{name}_{kind}.mp4"))
            if not FJ.planted_flag(kind, {}, buy(lambda: FJ.look(bad), worst)): return "fail", f"it did not see a planted {kind}"
            got += 1
            if got == CATCH: return "pass", f"{got} planted faults caught"
    return "fail", "it called our clean clips faulty"


def _pictures(work, buy):
    """The look at a Short's pictures: our own clean set never flagged, our two sets with a fault flagged."""
    from whatifs import stillsproof as SPF
    for name, (role, paths) in SPF.own_sets().items():
        f = SPF.flagged(buy(lambda: SPF.look_of(paths), SPF.worst_inr(paths)), len(paths), figure=name in SPF.OWN_FIGURE_ONLY)
        if f is None: raise _Void("a look was not read")
        if f != (role == "pos"): return "fail", "it did not see a planted fault" if role == "pos" else "it called our clean pictures faulty"
    return "pass", f"{CATCH} planted faults caught"


def _one(role, room=None):
    """One try: its row on the ledger (pass, fail = a miss, void = no answer about the judge) with what it cost. room = rupees this try may spend at most
    besides the Rs 60 of the version (judgenext: what the month of the successor proofs has left)."""
    from whatifs import filmjudge as FJ, governor as G, publicdoor as DOOR
    mod = _mod(role); had = sum(float(DOOR._ev(r).get("rupees") or 0) for r in tries(role)); spent = [0.0]; work = tempfile.mkdtemp(prefix="small_proof_")
    def buy(ask, worst):
        if had + spent[0] + worst > MOST_INR: raise _Void(f"money: one more look does not fit Rs {MOST_INR:.0f}")
        if room is not None and spent[0] + worst > room: raise _Void(f"money: one more look does not fit the Rs {room:.0f} left this month")
        tap = lambda inr, *_a: spent.__setitem__(0, spent[0] + inr); COST_TAPS.append(tap)
        try: a = ask()
        finally: COST_TAPS.remove(tap)
        if a is None: raise _Void("a look was not read")
        return a
    try:
        ok, why = G.extras_allowed(max(0.0, MOST_INR - had if room is None else min(MOST_INR - had, room)), kind="precondition")
        if not ok: raise _Void(f"the money door said no: {why}")
        with cost_mark(FJ.COST_MARK): st, why = (_films if role == "gem_pro" else _pictures)(work, buy)
    except Exception as e: st, why = "void", str(e) if isinstance(e, _Void) else f"{type(e).__name__}: {e}"
    finally: shutil.rmtree(work, ignore_errors=True)
    log(f"small proof of {role} on {mod._model()}: {st} - {scrub(why)[:200]}; Rs {spent[0]:.2f}", "INFO" if st == "pass" else "WARN", public=f"small proof: {st} (the reason is in the run log)")
    DOOR._put(f"JUDGE-small-{role}", FEATURE, st, {"version": mod.version(), "model": mod._model(), "why": scrub(why)[:160], "rupees": round(spent[0], 2), "run": os.environ.get("GITHUB_RUN_ID", "")})


_REAL_ONE = _one      # the real exam, so fake mode can tell it from a test's stand-in (judgenext.prove_first)

def _tell(role):
    """One line when the new model passed; one card with one tap after its last miss."""
    from whatifs import drift as DR, notify as NT, publicdoor as DOOR
    ts = tries(role); paid = sum(float(DOOR._ev(r).get("rupees") or 0) for r in ts); key = f"{KEY}|{role}|{_mod(role).version()}"
    if ts[-1]["status"] == "pass":
        NT.close_key(f"{KEY}|{role}", "a new model passed", prefix=True)
        NT.send("text_model_new", f"The model that {PLAIN[role]} was replaced, because the old one is no longer used. The new one caught both faults we planted, so films go on (Rs {paid:.0f}). Nothing to do.",
                default="it checks from now on", dedupe_key=key)
    elif sum(r["status"] == "fail" for r in ts) >= MISSES:
        NT.send("judge_small", f"No Short goes out: the model that {PLAIN[role]} was replaced and the new one missed a planted fault twice. Tap Run the full check (recommended): at most Rs {DR._proof_inr(role):.0f} "
                "of this month's money, and films go on by themselves when it passes. Nothing else is paid for meanwhile. "
                "If you do nothing for 7 days, the full check runs by itself instead (the same sum, asked of the money door before the first call).", [("Run the full check", "JUDGE FULL")], tier="now",
                default="the full check runs by itself; films go on when it passes", expires_h=24 * 7, dedupe_key=key)


def run():
    """The judge's own job (cli: special --kind judge), before it looks at the films that wait: the small proofs that are owed. Never raises, nothing in a pause."""
    from whatifs import manage as MG
    try:
        for role in ([] if MG.paused() else owed()): _one(role); _tell(role)
    except Exception as x: log(f"the small proof was not made: {scrub(x)[:160]}", "WARN")


def _answer(row, choice):
    """His tap on the card: the paid exam's own job."""
    from whatifs import builds as BLD, drift as DR, notify as NT
    if str(choice).upper() != "JUDGE FULL": return ""
    ok = BLD.dispatch("calibrate.yml", {"form": "D", "mode": DR.PROOFS[str(row.get("dedupe_key") or "").split("|")[1]][2]})
    return "the full check runs now; you get its result here." if ok else NT.UNDONE + "GitHub did not start the check; tap again later."


def _full_check(row):
    """His silence on the judge card (27 Dec 2026): run the same full check his tap runs - the named sum inside the month's money, the door asked before the first call - so a month away from every screen does not leave the judge shut for ever. A check that does not pass still shuts the door; nothing is posted by it."""
    from whatifs import builds as BLD, drift as DR, notify as NT
    try: role = str(row.get("dedupe_key") or "").split("|")[1]
    except (IndexError, AttributeError): role = ""
    if role not in DR.PROOFS:
        NT.outcome(row, "the full check could not start: its card names no judge"); return "nothing done"
    ok = BLD.dispatch("calibrate.yml", {"form": "D", "mode": DR.PROOFS[role][2]})
    NT.outcome(row, "the full check runs by itself; films go on when it passes" if ok else "the full check could not start; no film goes out until a check passes")
    return "the full check runs now; you get its result here." if ok else NT.UNDONE + "GitHub did not start the check; tap again later."

def register():
    from whatifs import notify as NT
    NT.register("judge_small", on_answer=_answer, on_default=_full_check)
