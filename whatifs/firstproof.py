"""The proof of the look at a Short's first picture (beat.look): ten pictures of our own, five calm and five with the event under way, through the live look itself, once. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, hashlib, json, os, sys
from whatifs.core import S, cost_mark, log, now_utc, parse_iso, scrub

# 22 Dec 2026 (the first picture, point 3). Labels: a person's eye, said before any machine looked (data/firstpics/README.txt). Started by hand the first time (calibrate.yml, mode
# first); once it has passed, a changed version is proven again by the pipeline (again). Until a pass stands for the version in use the look only has a picture made again (as ever);
# with one, a no after the tries holds the Short before a clip is bought (shorts2.make).
EP, PROOF, ROLE = "JUDGE-first", "first_look_proof", "first_look"      # its row on Feature_Ledger, and its name on tab Model_Changes
ROLES = ("gem_flash",)                # the look's model, asked alone: here, and by the live look once this proof stands - never one that was not proven
NEED = 4                              # of the five of each kind, read right
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "firstpics")
_CLOUD, _SPACE, _TALL, _LIFT, _CORN = ("What if you parachuted into a thundercloud?", "What if you started to drown in space?", "What if you were ten times taller?", "What if your elevator stopped between floors?",
                                       "What if you sank into a corn silo?")
SET = (("1a", "calm", _CLOUD), ("3a", "calm", _TALL), ("4a", "calm", _LIFT), ("5a", "calm", _CORN), ("../stills_bases/own3_plain", "calm", "What if a tornado reached you in sixty seconds?"),
       ("1b", "event", _CLOUD), ("2", "event", _SPACE), ("3b", "event", _TALL), ("4b", "event", _LIFT), ("5b", "event", _CORN))      # (picture, what a person sees, its Short's premise)


def pictures():
    """[(name, 'calm' | 'event', premise, path)] in the order asked, each the very file its line in SHA256SUMS names; ValueError when one is missing or changed (the run stops at Rs 0)."""
    try: want = dict(reversed(x.split()) for x in open(os.path.join(DIR, "SHA256SUMS"), encoding="utf-8").read().splitlines() if x.strip())
    except (OSError, ValueError): want = {}
    out = []
    for name, kind, premise in SET:
        p = os.path.normpath(os.path.join(DIR, name + ".jpg"))
        try: same = hashlib.sha256(open(p, "rb").read()).hexdigest() == want.get(name + ".jpg")
        except OSError: same = False
        if not same: raise ValueError(f"our own picture {name} is missing or is not the banked one")
        out.append((name.rsplit("/", 1)[-1], kind, premise, p))
    return out


def _model():
    from whatifs import models as M
    try: return str(M.model(ROLES[0]) or "")
    except Exception: return ""


def version():
    """12 hex digits of everything that makes the look THIS look and its proof THIS proof: its words, its choices, what code calls a yes, the model behind it, the set, the pass
    mark and the pictures. A change of any is unproven."""
    from whatifs import beat as BEAT
    try: raw = open(os.path.join(DIR, "SHA256SUMS"), "rb").read()
    except OSError: raw = b""
    return hashlib.sha256(json.dumps([BEAT.LOOK_SYSTEM, BEAT.FIRST_LOOK, BEAT.FIRST_MOMENTS, BEAT.FIRST_SIZES, BEAT.TABLE["first_picture"], _model(), ROLES, SET, NEED], sort_keys=True).encode() + raw).hexdigest()[:12]


def _judged(ver=None):
    """The rows of the runs that looked at every picture (of one version), oldest first. A run that stopped before its end says nothing about the look."""
    from whatifs import publicdoor as PD
    return [r for r in PD._rows(EP, PROOF) if PD._ev(r).get("read") and (ver is None or PD._ev(r).get("version") == ver)]


def proven():
    """(ok, why) - the newest whole run passed, and for the look as it is now (version). Never raises: a ledger that cannot be read is no proof (a Short is made while it is asked)."""
    from whatifs import publicdoor as PD
    try: rows = _judged()
    except Exception as e: return False, f"the first look's proof could not be read ({scrub(str(e))[:80]})"
    if not rows: return False, "the first look is not proven yet"
    if rows[-1].get("status") != "pass": return False, "the first look's newest proof did not pass"
    if PD._ev(rows[-1]).get("version") != version(): return False, "the first look changed since its proof"
    return True, "the first look is proven"


# ---- THE RUN -----------------------------------------------------------------------------------------------------------------------------------------
def need_inr():
    """Rs the whole run is sized at: every look at its estimate (costguard's own, for the live look), and the dearest one more kept to spare."""
    from whatifs import costguard as CG, stillsproof as SPF
    return len(SET) * CG.hook_call_inr("look") + SPF.worst_inr(["one picture"])


def money():
    """(ok, why), free: the bound holds the whole run, the month's growth room holds the bound, and the money door says yes. Asked by the run before its first look, and before a start."""
    from whatifs import filmjudge as FJ, governor as G
    most = S("FIRST_PROOF_MOST_INR", float)
    if need_inr() > most: return False, f"the run is priced Rs {need_inr():.0f} with the dearest one more look, over its bound of Rs {most:.0f}"
    if FJ.run_bound() < most: return False, "the room is under the run's bound"
    return G.extras_allowed(most, kind="extra")


def _row(status, rupees, looks, **ev):
    from whatifs import publicdoor as PD
    PD._put(EP, PROOF, status, dict({"version": version(), "model": _model(), "rupees": round(rupees, 2), "looks": looks, "run": os.environ.get("GITHUB_RUN_ID", "")}, **ev))
    log(f"first look proof: {status} - {ev}, Rs {rupees:.2f}", "INFO" if status == "pass" else "WARN", public=f"first look proof: {status} (its row is in the ledger)"); return PD._rows(EP, PROOF)[-1]


def calibrate(look=None):
    """THE RUN (calibrate.yml, mode first). Every stop before the first look is free and is a row with its why: a picture missing or changed, the money (money). Then each picture is
    looked at ONCE, by the live look (beat.look) asked of the proven model alone; before every look the money so far + the dearest one more is held to the bound
    (FIRST_PROOF_MOST_INR). Pass = at least NEED of the five of each kind read right; a look that gave no answer is not right. ONE row; he is told nothing: it stops nothing."""
    from whatifs import beat as BEAT, filmjudge as FJ, stillsproof as SPF
    look = look or (lambda path, premise: BEAT.look(path, premise, EP, ROLES)); spent, dearest, said = 0.0, 0.0, {}
    try:
        pics = pictures(); ok, why = money()
        if not ok: return _row("fail", 0.0, 0, why=f"money: {why}"[:160])
        most, worst = S("FIRST_PROOF_MOST_INR", float), SPF.worst_inr(["one picture"])
        with cost_mark(FJ.COST_MARK):
            for name, _kind, premise, path in pics:
                if spent + max(worst, dearest) > most: return _row("fail", spent, len(said), why=f"money: one more look could pass Rs {most:.0f}")
                r, c = SPF._billed(lambda src, _ep: look(src, premise), path); spent += c; dearest = max(dearest, c); said[name] = "void" if r is None else "event" if r["ok"] else "calm"
    except Exception as e: return _row("fail", spent, len(said), why=f"the run broke: {scrub(str(e))[:120]}")
    right = {k: sum(said[n] == k for n, x, _q, _p in pics if x == k) for k in ("calm", "event")}; of = {k: sum(x == k for _n, x, _q, _p in pics) for k in right}
    return _row("pass" if all(right[k] >= NEED for k in right) else "fail", spent, len(said), read={k: f"{right[k]}/{of[k]}" for k in right}, said=said)


# ---- DUE AGAIN ---------------------------------------------------------------------------------------------------------------------------------------
def again(now=None):
    """From manage.tick, after reproof.tick and by its road (its switch PROOF_SELF_ON, its record on tab Model_Changes, its one run at a time): the look was proven once and its words, its
    pictures or its model changed since - ONE run for that version. A version that was judged is not asked again; one that stopped at Rs 0 is after ASK_AGAIN_H, one whose run was
    lost after AGAIN_DAYS. Meanwhile nothing is held. Returns "started" or ""."""
    from whatifs import manage as MG, publicdoor as PD, reproof as RP
    now = now or now_utc()
    if not RP.on() or MG.paused() or not S("SHORT_BEAT_ON", bool): return ""
    ver = version(); rows = _judged()
    if not any(r.get("status") == "pass" for r in rows) or _judged(ver): return ""
    st = [s["ts"] for s in RP._starts(ROLE) if s["why"].endswith(ver) and s["ts"]]
    if st:
        back = any((parse_iso(r.get("ts") or "") or st[-1]) > st[-1] for r in PD._rows(EP, PROOF))
        if now - st[-1] < (dt.timedelta(hours=RP.ASK_AGAIN_H) if back else dt.timedelta(days=RP.AGAIN_DAYS)): return ""
    ok, why = money()
    if not ok: log(f"the proof of the first look waits for its money: {why}", "WARN", public="the proof of the first look waits for its money (the reason is in the run log)"); return ""
    if not RP.send("first", "", now): return ""
    from whatifs import drift as DR
    DR.log_change(ROLE, "", _model(), "proof_start", f"the proof of the look at a Short's first picture was started by the pipeline (at most Rs {S('FIRST_PROOF_MOST_INR', float):.0f})", f"version {ver}"); return "started"


if __name__ == "__main__":      # python -m whatifs.firstproof calibrate
    import signal
    from whatifs.cli import _on_stop
    from whatifs.core import flush_costs, flush_log
    signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop); code = 2
    try:
        if len(sys.argv) >= 2 and sys.argv[1] == "calibrate": code = 0 if calibrate()["status"] == "pass" else 1
        else: print("usage: python -m whatifs.firstproof calibrate")
    finally: flush_costs(); flush_log()
    sys.exit(code)
