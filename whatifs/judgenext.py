"""The next model of each judge sits the small proof while the old one still answers, so the door never shuts when Google ends a model. See docs/CURRENT/SYSTEM.md."""
# JOB 66 part 2 (24 Dec 2026). Once a month, and once a week from 60 days before a known end, the newest finished model on Google's list for gem_pro / gem_flash that is not the
# one in use sits smallproof's OWN exam (smallproof._one, under the candidate's model for a moment). Its row stands on the ledger under ITS model and version, so the day the old
# model ends and drift moves the role to it, smallproof.counts reads that row at once: no second proof is paid and nothing shuts. The judge in use never changes by it.
import datetime as dt, json
from whatifs.core import S, env, iso, log, now_utc, parse_iso, scrub, set_setting, store

MONTH_D, WEEK_D, NEAR_D, LAST_D, START_GAP_H = 30, 7, 60, 14, 24      # a look a month; a week from 60 days before the end; a card under 14 days with none proven; one start a day
MOST_MONTH_INR = 120.0                                                   # both roles together, a calendar month (each model at most smallproof.MOST_INR)
FEATURE = "successor_proof"                                              # one ledger row a try, under the candidate's model (the small proof's own row is written beside it)


def _cell():
    try: v = json.loads(S("JUDGE_NEXT_AT") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}


def _stamp(**kw):
    v = _cell(); v.update(kw); set_setting("JUDGE_NEXT_AT", json.dumps(v, sort_keys=True))


def _end_row(role, cur):
    """The Expiry_Calendar row drift._expiry wrote for the judge's model in use (part 1), or None."""
    item = f"Text model {role} ({cur or '?'}) is retired by its maker"
    return next((r for r in store().rows("Expiry_Calendar") if r.get("item") == item), None)


def _end_day(role, cur):
    r = _end_row(role, cur)
    try: return dt.date.fromisoformat(str((r or {}).get("expires") or "")[:10])
    except ValueError: return None


def _near(role, cur, now):
    end = _end_day(role, cur); return bool(end and (end - now.date()).days <= NEAR_D)


def _owed(role, cur, last, now):
    """Is a look owed: a week from 60 days before a known end, else a month. A role never looked at starts its month now (stamped): the first monthly
    look comes a month after this code first runs, at once only when an end is near."""
    end = _end_day(role, cur)
    if end and (end - now.date()).days <= NEAR_D: return not last or now - last >= dt.timedelta(days=WEEK_D)
    if not last: _stamp(**{role: iso(now)}); return False
    return now - last >= dt.timedelta(days=MONTH_D)


def _roles():
    from whatifs import smallproof as SMP
    return list(SMP.PLAIN)


def due(now=None):
    """The tick asks (judgejob.start), offline: True when a role's look is owed and the judge's job was not started for it in the last day."""
    from whatifs import manage as MG, smallproof as SMP
    now = now or now_utc(); c = _cell(); start = parse_iso(c.get("start") or "")
    if MG.paused() or not env("GEMINI_KEY"): return False                    # no key = Google's list cannot be read: no job is started for nothing
    for role in _roles():
        cur, last = SMP._mod(role)._model(), parse_iso(c.get(role) or "")
        gap = dt.timedelta(days=WEEK_D if _near(role, cur, now) else MONTH_D)   # a job that did not look is started again only after the look's own gap
        if cur and _owed(role, cur, last, now) and (not start or now - start >= max(gap, dt.timedelta(hours=START_GAP_H))): return True
    return False


def started(now=None): _stamp(start=iso(now or now_utc()))


def version_on(role, mid):
    """The judge's version as it would be under `mid` (its model for a moment, always given back)."""
    from whatifs import smallproof as SMP
    mod = SMP._mod(role); was = mod._model; mod._model = lambda: str(mid)
    try: return mod.version()
    finally: mod._model = was


def _tries_on(role, mid):
    """The small proofs of this judge made under `mid`, at the version it would have there, oldest first."""
    from whatifs import publicdoor as DOOR, smallproof as SMP
    v = version_on(role, mid)
    return [r for r in DOOR._rows(f"JUDGE-small-{role}", SMP.FEATURE) if DOOR._ev(r).get("model") == mid and str(DOOR._ev(r).get("version") or "") == v]


def _state_of(role, mid):
    ts = [r for r in _tries_on(role, mid) if r["status"] in ("pass", "fail")]
    return ts[-1]["status"] if ts else ""


def proven(role, skip=()):
    """The model that passed the small proof for this judge while another was in use (newest pass first), not the one in use, not one in `skip`,
    and at the judge's present questions; "" = none. drift asks it when the model in use ends (discover, revive)."""
    from whatifs import drift as DR, publicdoor as DOOR, smallproof as SMP
    cur = SMP._mod(role)._model(); bad = set(skip) | {cur} | set((DR._tstate().get(role) or {}).get("not_found") or ())
    for r in reversed(DOOR._rows(f"JUDGE-small-{role}", SMP.FEATURE)):
        mid = str(DOOR._ev(r).get("model") or "")
        if mid and mid not in bad and _state_of(role, mid) == "pass": return mid
    return ""


def first(role, ids):
    """drift.revive's order after a 'not found': the proven successor before every newer one that has not passed."""
    p = proven(role); ids = list(ids or [])
    return ([p] + [i for i in ids if i != p]) if p and p in ids else ids


def month_inr(now=None):
    """What the successor proofs of both roles cost this calendar month (their own ledger rows)."""
    from whatifs import publicdoor as DOOR
    m = (now or now_utc()).strftime("%Y-%m")
    return sum(float(DOOR._ev(r).get("rupees") or 0) for r in store().rows("Feature_Ledger")
               if r.get("feature") == FEATURE and r.get("stage") == DOOR.STAGE and str(r.get("ts") or "").startswith(m))


def candidates(role, get=None):
    """The finished models of the judge's role on Google's list (drift.tiers "ranked": its tier and the families that serve it, newest first), no preview, not the one in use."""
    from whatifs import core as C, drift as DR, smallproof as SMP
    if C.FAKE and get is None: return []                                     # fake mode never reads Google's list
    cur = SMP._mod(role)._model(); ranked = DR.tiers(DR.list_gemini(get or DR._get), DR._current()).get("ranked", {}).get(role) or []
    gone = set((DR._tstate().get(role) or {}).get("not_found") or ())
    return [m for m in ranked if m != cur and DR.preview_ok(m) and m not in gone]


def sit(role, mid, room):
    """smallproof's own exam under `mid`: the judge's model for the moment of it, the calls forced to `mid` - both given back in a finally, a crash too.
    One row of this module (status, model, rupees) beside the small proof's own."""
    from whatifs import drift as DR, publicdoor as DOOR, smallproof as SMP
    mod = SMP._mod(role); was = mod._model; n = len(_tries_on(role, mid)); spent = 0.0
    mod._model = lambda: str(mid)
    try:
        with DR.forced(role, mid): SMP._one(role, room=room)
    finally: mod._model = was
    ts = _tries_on(role, mid)
    if len(ts) > n: spent = float(DOOR._ev(ts[-1]).get("rupees") or 0); st = ts[-1]["status"]
    else: st = "void"
    DOOR._put(f"JUDGE-next-{role}", FEATURE, st, {"model": mid, "version": version_on(role, mid), "rupees": round(spent, 2)})
    return st


def stands_on(role, mid):
    """K36: would the proof of this judge still stand the day its role moves to `mid`: a paid exam made on `mid`, or the small proof `mid` has passed at
    its present questions (smallproof.counts then reads that row)."""
    from whatifs import publicdoor as DOOR, smallproof as SMP
    if _state_of(role, mid) == "pass": return True
    v = version_on(role, mid)
    return any(str(DOOR._ev(r).get("version") or "") == v for r in SMP._exams(role))


def prove_first(role, mid, now=None, may=None):
    """K36, from drift.advance: BEFORE a proven role moves to `mid`, while the old model still answers: "pass" (a proof stands on it), "fail" (it
    missed a planted fault: never taken) or "" (not yet: asked again at a later run). One exam a day at most, inside the Rs 60 of the exam, the month's
    cap of these proofs and the month's cap for tests; `may` is asked before a rupee is spent. Never a card."""
    from whatifs import core as C, drift as DR, governor as G, publicdoor as DOOR, smallproof as SMP
    if stands_on(role, mid): return "pass"
    if _state_of(role, mid) == "fail": return "fail"
    if C.FAKE and SMP._one is SMP._REAL_ONE: return ""      # fake mode sits no exam without a stand-in
    now = now or now_utc()
    for r in DOOR._rows(f"JUDGE-next-{role}", FEATURE):      # an exam that gave no answer (void) is asked again a day later, not at every run
        at = parse_iso(r.get("ts")) if DOOR._ev(r).get("model") == mid else None
        if at and now - at < dt.timedelta(hours=START_GAP_H): return ""
    if may and not may(): return ""
    room = min(MOST_MONTH_INR - month_inr(now), S("TEXT_CANARY_MONTH_INR", float) - G.month_spend_of(list(DR.CANARY_ITEMS)))
    ok, why = G.extras_allowed(SMP.MOST_INR, kind="precondition")
    if room < SMP.MOST_INR or not ok:
        log(f"the small proof of {mid} waits for money ({'Rs %.0f of the month is left' % max(0.0, room) if room < SMP.MOST_INR else scrub(why)[:100]})", "INFO"); return ""
    st = sit(role, mid, SMP.MOST_INR)
    return st if st in ("pass", "fail") else ""


def _own(role, cur):
    """The old model's end is this module's to tell (one card, under 14 days, only if no successor passed): caretaker's reminders of that day are tagged
    renewed, so they never come as a second card or ask him for a tap."""
    r = _end_row(role, cur)
    if not r: return
    tag = f"renewed:{str(r.get('expires') or '').strip()}"; done = [x for x in str(r.get("reminded") or "").split(",") if x]
    if tag not in done: store().update("Expiry_Calendar", "item", r["item"], {"reminded": ",".join(done + [tag])})


def _calm(role, cur, mid):
    """The successor stands: an open reminder of the old model's end is closed."""
    from whatifs import notify as NT
    r = _end_row(role, cur)
    if r: NT.close_key(f"expiry|{r['item']}|", f"{mid} passed the small proof and takes over on that day", prefix=True)


def _card(role, cur, end):
    """None passed with under 14 days left: ONE card, with the day."""
    from whatifs import notify as NT, smallproof as SMP
    NT.send("model_dead", f"Google ends the model that {SMP.PLAIN[role]} on {end:%d %b %Y}, and no newer model has passed our check yet. From that day no Short goes out "
            "until a new model passes it; the pipeline tries each new one by itself, at most Rs 60 a model. Nothing to do now.",
            default="each new model is tried by itself", dedupe_key=f"judge_next|{role}|{cur}")


def look(role, now=None, get=None):
    """One look for one role: walk the list newest first - a passed one ends it, a missed one is never asked again, the first untried one sits the proof.
    Then: a passed successor quiets the old model's reminders; none passed with under 14 days left = one card. Returns what happened."""
    from whatifs import governor as G, smallproof as SMP
    now = now or now_utc(); cur = SMP._mod(role)._model(); end = _end_day(role, cur)
    _own(role, cur)
    try: ids = candidates(role, get)
    except Exception as e:
        log(f"judge's next model: Google's list was not read ({scrub(e)[:120]}); looked again next time", "WARN"); return "list not read"
    _stamp(**{role: iso(now)}); out = "no candidate"
    for mid in ids:
        st = _state_of(role, mid)
        if st == "pass": out = f"{mid} passed"; break
        if st == "fail": continue
        room = MOST_MONTH_INR - month_inr(now)                              # a proof starts only where a whole one fits the month: it never stops half paid
        ok, why = G.extras_allowed(SMP.MOST_INR, kind="precondition")
        if room < SMP.MOST_INR or not ok:
            log(f"judge's next model: {mid} waits for money ({'Rs %.0f of the month is left' % max(0.0, room) if room < SMP.MOST_INR else scrub(why)[:100]})", "INFO"); return "waits for money"
        room = min(SMP.MOST_INR, room)
        st = sit(role, mid, room); out = f"{mid} {st}"
        break
    p = proven(role)
    if p: _calm(role, cur, p)
    elif end and (end - now.date()).days < LAST_D: _card(role, cur, end)
    log(f"judge's next model ({role} on {cur}): {out}", "INFO")
    return out


def run(now=None, get=None):
    """The judge's own job (cli: special --kind judge), after smallproof.run and before any film is judged: the looks that are owed. Never raises, nothing in a pause."""
    from whatifs import manage as MG, smallproof as SMP
    now = now or now_utc(); c = _cell(); out = {}
    try:
        if MG.paused(): return out
        for role in _roles():
            cur, last = SMP._mod(role)._model(), parse_iso(c.get(role) or "")
            if cur and _owed(role, cur, last, now): out[role] = look(role, now, get)
    except Exception as x: log(f"judge's next model: not looked at: {scrub(x)[:160]}", "WARN")
    return out
