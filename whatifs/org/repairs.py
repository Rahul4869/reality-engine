"""The repair loop (D8 with every department): a failed promise gets its one written repair where the broken thing is made, the gate's own ledger row is the proof a repair memo carries, and a class out of tries is parked with its reason for the Council and for him. See docs/CURRENT/SYSTEM.md."""
import os, re, shutil, hashlib, contextlib, datetime as dt
from whatifs.core import S, store, iso, now_utc, parse_iso, log, scrub
from whatifs.org import memos as MEM, registry as REG

def on(): return S("REPAIR_LOOP_ON", bool) and S("ORG_ON", bool) and S("PALACE_ON", bool)

DEFERRED = "a repair run reads no memo: the next gate run is its proof"

BOOK = {"opening_footage": {"act": "refetch", "tries": 1, "paid": False, "fix": "the Short's archive was fetched once more where the job runs"}}

REWRITE = ("viewer_promise", "viewer_breath", "viewer_numbers", "viewer_plain", "viewer_probe", "viewer_inside")      # v12 B7 step 4: the viewer's seat - what his Rewrite tap does, once a slot (canon_in_brief NEVER: a rewrite cannot change tab Characters)
BOOK.update({f: {"act": "rewrite", "tries": 1, "paid": True, "fix": "the slot was written once more: a fresh episode takes it at the next tick"} for f in REWRITE})
BOOK["film_ear"] = dict(BOOK[REWRITE[0]])      # the join (K14b): the stranger's ear missed the long video's opening - the same one rewrite, before any picture is paid
BOOK["self_review"] = dict(BOOK[REWRITE[0]])      # LONG L1 (B1): the room's critic asked for a revision - the script gate's one rewrite acts on it before any picture is paid (episode._script_reasons)

def row(fid): return BOOK.get(str(fid)) or {}

def tries(fid): return min(int(row(fid).get("tries") or 0), S("REPAIR_MAX", int)) if on() else 0

def _mine(ep, fid, st=None): return [m for m in MEM.find(st, live=False, type="repair_memo", episode_id=ep) if (m["links"] or {}).get("check") == fid]

def tried(ep, fid, st=None): return len(_mine(ep, fid, st))

def run_key(ep, name, st=None): return f"{name}|{tried(ep, name, st) + 1}"      # RULINGS_U1g 5: a try is its own step - the runner's key carries the number `_out` writes into the memo (links.try)

def _plain(x):
    from whatifs.org.runner import Out
    return x.output if isinstance(x, Out) else x

def m_repair(res): return {"repairs": 1, "fixed": int(bool((res or {}).get("fixed"))), "rewrites": len((res or {}).get("rewritten") or [])}

def problem(ep, stage, fid, why, st=None, now=None):
    """The class's problem memo is the GATE'S OWN (written here only when the gate has not run yet; a later failing gate then makes it attempt 2)."""
    from whatifs.org import wraps as WR
    old = MEM.find(st, type="problem_memo", from_dept="D8", episode_id=ep, stage=stage, check=fid)
    return old[0]["id"] if old else MEM.write(WR.gate_memo(ep, stage, fid, why), st, now)["id"]

def _out(brief, ep, stage, items, output, slot=""):
    """The Out of a repair run: one repair memo to D8 for each repaired (check, why) in `items`, its problem memo the gate's own."""
    from whatifs.org.runner import Out
    st = store(); now = now_utc()
    acts = {m["id"]: ("deferred", DEFERRED) for m in getattr(brief, "memos", None) or []}
    memos = []
    for fid, why in items:
        n = tried(ep, fid, st) + 1; pm = problem(ep, stage, fid, str(why), st, now)
        PROOF = f"the {stage} gate's next row Feature_Ledger:{ep}:{stage}:{fid}"[:400]
        memo = {"type": "repair_memo", "to_depts": ["D8"], "subject": f"repair {n} of {fid} for {ep}"[:140],
                "urgency": "P2" if slot else "P1", "body": {"problem_ref": pm, "fix": str(row(fid).get("fix"))[:800], "proof": PROOF}, "episode_id": ep,
                "links": {"problem": pm, "check": fid, "stage": stage, "try": n, "act": row(fid).get("act"), "slot": slot},
                "evidence": [{"source": f"Memos:{pm}", "date": iso(now)[:10], "type": "own data", "finding": str(why)[:300]}], "dedupe_key": f"repair|{ep}|{stage}|{fid}|{n}"}
        memos.append(memo)
    return Out(output=output, memos=memos, memo_actions=acts, measures=m_repair(output))

def _takes(pair, st=None):
    """CR-B7 4: would memos.resolve take this pair from D8? Another episode's repair memo can be escalated past D8 or closed meanwhile - one refused
    pair stops the runner's settle loop (ONE try) and makes THIS video's gate an EMIT breach."""
    try:
        rs = MEM.rows(st); m = MEM.get(pair[0], rs=rs)
        return bool(m) and m["status"] in MEM.LIVE and "D8" in MEM.holders(m) and pair[1] in MEM.TYPES[m["type"]]["resolved_by"] and not MEM._proof_problem(m, pair[1], pair[2], "D8", rs, st)
    except Exception as e: log(f"repair loop: memo {pair[0]} could not be read for the settle list ({type(e).__name__}) - left out this pass", "WARN"); return False      # RUL-MU2fix 25

def proofs(ep, stage, rows, out, st=None):
    """The settle list of a gate run with the repairs' proof: a repair memo of this stage is verified by the gate's PASS row of THIS run (and its problem
    is then closed BY the repair memo), refused by any other row. WAIVED and N/A refuse the repair: the check did not pass."""
    if not on(): return out
    out = list(out); now = now_utc()
    for m in MEM.find(st, type="repair_memo", episode_id=ep):
        l = m["links"] or {}; fid = l.get("check"); s = rows.get(fid)
        if l.get("stage") != stage or s is None: continue
        ref = f"Feature_Ledger:{ep}:{stage}:{fid}:{s}"
        if s == "PASS": out = [(i, "repair_memo", m["id"]) if i == l.get("problem") else (i, k, r) for i, k, r in out] + [(m["id"], "repair_verified", ref)]
        else: out.append((m["id"], "repair_refused", ref))
    if stage == "script":                                       # v12 B7 step 4: a slot written once more is proven (or refused) by the FRESH episode's script gate; a slot that passed refuses its waiting rewrite
        slot = _slot(ep, st or store())
        k0 = len(out)
        for m in MEM.find(st, type="repair_memo"):
            l = m["links"] or {}
            if l.get("act") != "rewrite" or m["episode_id"] == ep: continue
            s = rows.get(l.get("check"))
            if l.get("slot") == slot and s is not None: out.append((m["id"], "repair_verified" if s == "PASS" else "repair_refused", f"Feature_Ledger:{ep}:script:{l.get('check')}:{s}"))
            elif l.get("slot") != slot and (parse_iso(str(l.get("slot") or "")) or now) < now: out.append((m["id"], "repair_refused", f"Episodes:{m['episode_id']}:DROPPED"))
        out = out[:k0] + [p for p in out[k0:] if _takes(p, st)]      # CR-B7 4: another episode's memo only where memos.resolve takes it from D8
    return out

def issues(ep, st=None, now=None):
    """The loop's record OF THIS VIDEO (check problem_loop_closed, its final gate): a problem closed by a repair the gate's PASS row never proved, a class
    repaired more often than its row of the book allows, a repair run that left no repair memo. Faults of the loop's code only - never a repair that did not work."""
    st = st or store(); rs = MEM.rows(st)
    rs = [m for m in rs if m["episode_id"] == ep]
    by = {m["id"]: m for m in rs}; p = []
    for m in rs:
        r = m.get("resolution") or {}
        if m["type"] != "problem_memo" or r.get("kind") != "repair_memo": continue
        t = by.get(str(r.get("ref"))); tr = (t or {}).get("resolution") or {}
        if t is None or tr.get("kind") != "repair_verified" or not str(tr.get("ref") or "").endswith(":PASS"): p.append(f"problem {m['id']} was closed by a repair the gate never proved")
    n = {}
    for m in rs:
        if m["type"] == "repair_memo": k = (m["episode_id"], (m["links"] or {}).get("check")); n[k] = n.get(k, 0) + 1
    p += [f"{c} of {e} was repaired {v} times (the book allows {int(row(c).get('tries') or 0)})" for (e, c), v in sorted(n.items()) if v > int(row(c).get("tries") or 0)]
    ids = {m.get("session_id") for m in rs if m["type"] == "repair_memo"}
    for r in st.rows("Sessions"):
        if r.get("episode_id") != ep: continue
        if r.get("trigger") == "repair" and r.get("status") == "ok" and r.get("id") not in ids: p.append(f"repair run {r.get('id')} left no repair memo")
    return p

def summary(ep, st=None):
    """One sentence of this video's repairs, from its repair memos' resolutions."""
    rs = [m for m in MEM.rows(st) if m["episode_id"] == ep]
    k = [(m.get("resolution") or {}).get("kind") for m in rs if m["type"] == "repair_memo"]
    n, v, r = len(k), k.count("repair_verified"), k.count("repair_refused")
    return f"{n} repairs on record: {v} proven by the gate, {r} refused, {n - v - r} waiting for their gate"

def repaired(ep, st=None):
    """How many repair memos this video has (code review 1 of B7 finding 9, RULINGS_U3d 4): none = the check has nothing to prove."""
    return sum(1 for m in MEM.rows(st) if m["episode_id"] == ep and m["type"] == "repair_memo")

def refetch(ep, d, out, man):
    """The archive's ONE repair, where it is fetched: an archive that could not be read is downloaded once more (free). Returns the manifest to use."""
    if not isinstance(man, dict) or man.get("none") != "broken" or tried(ep, "opening_footage") >= tries("opening_footage"): return man
    from whatifs import opening as OPEN
    from whatifs.org import runner as RUN
    def act(brief):
        shutil.rmtree(os.path.join(out, OPEN.DIR), ignore_errors=True); new = OPEN.fetch(d, out)
        return _out(brief, ep, "script", [("opening_footage", str(man.get("why") or "the archive could not be read"))], {"fixed": not new.get("none"), "man": new})
    try:
        res = _plain(RUN.work("D6", "repair", ep, act, measure=m_repair, key=run_key(ep, "opening_footage")))
        if not isinstance(res, dict):                                                   # the runner's "duplicate": this try already ended "ok" (and left no memo)
            log("repair loop: this try of the re-fetch is already on record as done - the first fetch stands", "WARN", ep)
            return man
        return res["man"]
    except Exception as e: log(f"repair loop: the re-fetch run stopped ({type(e).__name__}: {e}) - the first fetch stands", "WARN", ep); return man

def rewrites(slot=None, st=None, now=None):
    """How many episodes the repair loop dropped for a rewrite: of this slot, or (no slot) this month."""
    rs = [e for e in (st or store()).rows("Episodes") if e.get("status") == "DROPPED" and "(repair loop" in str(e.get("notes") or "")]
    if slot: return len([e for e in rs if e.get("slot_et") == slot])
    return len([e for e in rs if str(e.get("updated") or "").startswith(iso(now or now_utc())[:7])])

def _slot(ep, st): return next((str(e.get("slot_et") or "") for e in st.rows("Episodes") if e.get("episode_id") == ep), "")

def rewrite(ep, slot, failed, est=0.0):
    """The viewer's seat held the script: what his Rewrite tap does, ONCE a slot, before any card - the episode is dropped (no picture was paid) and the
    next tick writes the slot afresh; the fresh episode's script gate proves or refuses it. `est` = the dropped episode's own measured Cost_Log sum.
    True = dropped for a rewrite (the caller holds nothing); False = the hold of today."""
    fids = [f for f, _ in failed]
    if not on() or not fids or any(row(f).get("act") != "rewrite" for f in fids): return False
    if rewrites(slot) >= 1 or rewrites() >= S("REPAIR_REWRITES_MONTH", int): return False
    from whatifs import governor as G, contract as CON
    from whatifs.org import runner as RUN
    if not G.extras_allowed(float(est or 0))[0]: return False
    def act(brief):
        o = _out(brief, ep, "script", failed, {"fixed": False, "rewritten": fids}, slot)
        try: CON._drop_for_rewrite(ep, "repair loop: " + ", ".join(fids))
        except Exception as e:                                  # CR-B7 11: a drop that raised after its update landed still hands back its repair memo
            if not any(r.get("episode_id") == ep and r.get("status") == "DROPPED" for r in store().rows("Episodes")): raise
            log(f"repair loop: the drop stopped after the episode was dropped ({type(e).__name__}) - its repair memo stands", "WARN", ep)
        return o
    try: RUN.work("D13", "repair", ep, act, measure=m_repair, key="rewrite")
    except Exception as e:
        log(f"repair loop: the rewrite run stopped ({type(e).__name__}: {e})", "WARN", ep); return any(r.get("episode_id") == ep and r.get("status") == "DROPPED" for r in store().rows("Episodes"))
    return True

def card(ep, failed, man):
    gone = on() and "opening_footage" in [f for f, _ in failed] and isinstance(man, dict) and man.get("none") in ("missing", "broken")
    if not gone: return "No picture money was spent.", True
    return ("No picture money was spent. Its Short's footage could not be fetched" + (" (fetched once more automatically)" if tried(ep, "opening_footage") else "") + ". Approve anyway = it opens on its own pictures.", False)


# ------------------------------------------------------------------ v12 B7 step 5: out of tries - the Council hears the CLASS, he gets the VIDEO; the Shorts' stop
def classes(st=None, now=None):
    """{(check, stage): {"n", "episodes", "memos", "words"}}: the problem memos of tab Memos (live or closed) of the last FAILURE_LESSON_DAYS days,
    one class a check at a gate, dated by each memo's creation. n counts the videos the check failed (each once); a memo of no episode counts its recurrences (its attempt)."""
    st = st or store(); now = now or now_utc(); out = {}; seen = {}
    since = iso(now - dt.timedelta(days=S("FAILURE_LESSON_DAYS", int)))
    for m in MEM.rows(st):
        b = m.get("body") if isinstance(m.get("body"), dict) else {}
        if m.get("type") != "problem_memo" or not b.get("check") or str(m.get("created") or m.get("updated") or "") < since: continue      # CR-B7 8: the failure's own date, never a late ack
        k = (b["check"], str(b.get("stage") or "")); c = out.setdefault(k, {"n": 0, "episodes": [], "memos": [], "words": ""})
        if m["episode_id"]: c["n"] += int(m["episode_id"] not in seen.setdefault(k, set())); seen[k].add(m["episode_id"])      # CR-B7 8: one video held twice is one video
        else: c["n"] += int(m.get("attempt") or 1)
        c["episodes"].append(m["episode_id"]); c["memos"].append(m["id"]); c["words"] = str(b.get("what_failed") or "")
    return out

def source(st, now):
    """The Council's source "repair": a check that keeps failing videos (FAILURE_LESSON_MIN of them inside FAILURE_LESSON_DAYS) is ONE idea item for
    its jury, once a month while it lasts. A held video's own problem never waits at the Council (problem_memo is not in schemas.COUNCIL_HEARS)."""
    if not on(): return []                                         # RULINGS_U2k 6: step 5's switch is REPAIR_LOOP_ON (DESIGN_B7 501)
    from whatifs.org import council as CL, board as BRD
    out = []
    for (fid, stage), c in sorted(classes(st, now).items()):
        if c["n"] < S("FAILURE_LESSON_MIN", int): continue
        out.append(CL._idea(f"repair:{iso(now)[2:7]}:{hashlib.sha1(f'{fid}|{stage}'.encode()).hexdigest()[:8]}:{fid}"[:40], "repair",
                            f"Check {fid} failed on {c['n']} videos in {S('FAILURE_LESSON_DAYS', int)} days"[:120], BRD._clean(c["words"])[:600],
                            [REG.check_owner(fid)], "P1", None, "", [{"source": f"Memos:{c['memos'][-1]}", "date": iso(now)[:10], "type": "own data"}],
                            None, "", 0, []))
    for k, c in sorted(stops(st, now).items()) if on() else []:     # v12 B7b step 1: a run that keeps stopping is one item too, at the same number
        if int(c["n"]) < S("FAILURE_LESSON_MIN", int): continue
        out.append(CL._idea("stop:" + iso(now)[:7] + ":" + hashlib.sha1("|".join(k).encode("utf-8")).hexdigest()[:10], "repair",
                            f"{k[0]} {k[1]}: {k[2]} {c['n']} times, the last inside {S('FAILURE_LESSON_DAYS', int)} days"[:120], BRD._clean(c["words"])[:600],
                            [k[0]], "P1", None, "", [{"source": f"Memos:{c['memos'][-1]}", "date": iso(now)[:10], "type": "own data"}],
                            None, "", 0, []))
    return out

def _lesson_cut(text, n):
    """Text in at most n characters, cut at a word (a failure lesson's summary must fit the Palace's SUMMARY_MAX: DQ-T8 (b))."""
    t = re.sub(r"\s+", " ", str(text or "")).strip().rstrip("."); n = max(0, int(n))
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(" ,;:.")

def lessons(st=None, now=None):
    """Step 7 (03 line 122): a check of the SHOW that held FAILURE_LESSON_MIN videos inside FAILURE_LESSON_DAYS is ONE failure lesson (a limit
    kind: served first) for the check's owner and, for a script-stage check, the writers (D4) - counted from the memos, in the check's own promise
    and the measured words, no model. The Council's act by count, in its session before its findings; a refused one is said with its reason.
    Not under REPAIR_LOOP_ON: step 7's switch is FAILURE_LESSON_MIN (DESIGN_B7 610; RULINGS_U2k 6)."""
    from whatifs import contract as CON
    from whatifs.org import palace as PAL, rnd as RND, board as BRD
    from whatifs.org import DEPARTMENTS
    st = st or store(); now = now or now_utc()
    what = {f[0]: f[3] for f in CON.FEATURES}; days = S("FAILURE_LESSON_DAYS", int); items = []
    for (fid, stage), c in sorted(classes(st, now).items()):
        if c["n"] < S("FAILURE_LESSON_MIN", int) or fid in RND.ORG_CHECKS or fid not in what: continue
        deps = sorted({REG.check_owner(fid)} | ({"D4"} if stage == "script" else set()))
        head = f"Our own videos failed check {fid} {c['n']} times in {days} days at the {stage} gate. The promise: "
        mid, tail = ". What was measured: ", ". Meet the promise before the gate."
        room = PAL.SUMMARY_MAX - len(head) - len(mid) - len(tail)
        promise = _lesson_cut(what[fid], room * 3 // 5); measured = _lesson_cut(BRD._clean(c["words"]), room - len(promise))
        items.append({"key": f"fl:{fid}:{stage}", "kind": "failure_lesson", "title": f"Own data: {fid} held {c['n']} videos in {days} days"[:120],
                      "summary": head + promise + mid + measured + tail, "departments": deps, "topic_tags": [fid, stage, "own-data", "repair-loop"],
                      "stages": sorted({DEPARTMENTS[d][1] for d in deps}), "review_by": "never",
                      "evidence": [{"source": f"Memos:{i}", "date": iso(now)[:10], "type": "own data", "finding": c["words"][:200]} for i in c["memos"][-3:]],
                      "applied_in": ["whatifs/org/repairs.py:lessons", "tab:Memos"], "derived_from": [f"Memos:{i}" for i in c["memos"][-8:]]})
    done = PAL.add_many(items, "council", "accepted", st, now, inline=True, skip_invalid=True) if items else []
    refused = [d for d in done if d.get("result") == "refused"]
    if refused: log("repair loop: the Palace refused " + str(len(refused)) + " failure lesson(s): " + "; ".join(f"{d['id']} ({d.get('why') or '?'})" for d in refused)[:300], "WARN")
    return done

_AHEAD = []
@contextlib.contextmanager
def ahead():
    """Inside it the cadence is asked about a day that has not come (shorts2.next_day): no memo of that day is written."""
    _AHEAD.append(1)
    try: yield
    finally: _AHEAD.pop()

def short_stop(n, now):
    """ONE problem memo of the Shorts (D14 to D14) while Shorts keep being held or crashing in a row: the tick asks often, the same body is unchanged."""
    if _AHEAD: return
    try:
        MEM.write({"type": "problem_memo", "from_dept": "D14", "to_depts": ["D14"], "subject": "Shorts are stopped: several in a row were held or crashed",
                   "body": {"what_failed": f"{n} Shorts in a row were held by the short gate or their job crashed; none was made between", "where": "shorts2.cadence",
                            "attempt": 1, "error_class": "ShortStop"},
                   "done_when": "a Short is made", "evidence": [{"source": "Specials", "date": iso(now)[:10], "type": "own data", "finding": f"{n} in a row"}],
                   "dedupe_key": "short|stop"}, None, now)
    except Exception as e: log(f"repair loop: the Shorts' stop memo was not written: {e}", "WARN")

def short_clear(now):
    """A Short was made after the stop: every live stop memo of the Shorts is resolved by D14 as verified."""
    if _AHEAD: return
    for m in MEM.find(type="problem_memo", from_dept="D14", error_class="ShortStop"):
        try: MEM.resolve(m["id"], "D14", "repair_verified", "Specials:made", "a Short was made after the stop", None, now)
        except Exception as e: log(f"repair loop: the Shorts' stop memo {m['id']} was not closed: {e}", "WARN")
SKIP = ("ContractBreach", "ShortStop")

def _stop(m): b = m["body"] or {}; return m["type"] == "problem_memo" and bool(b.get("error_class")) and not b.get("check") and b["error_class"] not in SKIP and str(m.get("dedupe_key") or "").startswith(("crash|", "rollback|"))

def _last(m):
    """When a stop last HAPPENED (CR-B7b 1, RULINGS_U3e 1; CR-B7 8's rule): its creation, or the day its newest recurrence's evidence names (memos.write
    appends each recurrence's evidence, dated the day it happened) - never `updated`, which an ack, resolve, escalation or reminder also moves."""
    c = str(m.get("created") or ""); d = max([str(e.get("date") or "")[:10] for e in (m.get("evidence") or []) if isinstance(e, dict)] or [""])
    return c if d <= c[:10] else d + "T23:59:59Z"

def stops(st=None, now=None):
    """{(dept, trigger, error_class): {"n", "episodes", "memos", "words", "to"}}: the memos `_stop` takes (a crash, a run never finished, a rollback)
    of tab Memos (live or closed) of the last FAILURE_LESSON_DAYS days, one class a department's run and its error. n counts the videos it stopped;
    a memo of no episode counts its recurrences (its attempt). A stop class is never a writers' lesson: `lessons` reads `classes` only."""
    st = st or store(); now = now or now_utc(); out = {}
    since = iso(now - dt.timedelta(days=S("FAILURE_LESSON_DAYS", int)))
    for m in MEM.rows(st):
        b = m["body"] or {}
        if not _stop(m) or _last(m) < since: continue      # CR-B7b 1 (RULINGS_U3e 1): the stop's last occurrence, never a later resolve or ack
        k = (m["from_dept"], str((m["links"] or {}).get("trigger") or ""), str(b["error_class"]))
        c = out.setdefault(k, {"n": 0, "episodes": [], "memos": [], "words": "", "to": []})
        c["n"] += int(m.get("attempt") or 1) if not m["episode_id"] else 1
        c["episodes"].append(m["episode_id"]); c["memos"].append(m["id"]); c["words"] = str(b.get("what_failed") or "")
        c["to"] = sorted(set(c["to"]) | set(m["to_depts"] or []))
    return out

def alarm(eps, st=None, now=None):
    """ONE road to him for a run that keeps stopping (issue 15): who told him first owns the road. (send, lines, mids) for the last FAILED videos
    `eps`: send False = he already holds the card of every live stop memo of them (the card and its reminders are the road); else the alarm goes,
    its lines the classes in plain words, `mids` the memos `told` takes off the card road once the mail went. The loop off or no memo: today's alarm."""
    if not on(): return True, [], []
    st = st or store(); now = now or now_utc()
    ids = {str(e.get("episode_id") or "") for e in eps} - {""}
    live = [m for m in MEM.find(st, type="problem_memo") if m["episode_id"] in ids and _stop(m)]
    if not live: return True, [], []
    cov = {m["episode_id"] for m in live}
    if ids <= cov and all(int(m.get("reminders") or 0) > 0 for m in live): return False, [], []      # CR-B7b 3 (RULINGS_U3e 3): silent only when he holds the card of EVERY failed video
    rest = [f"{e.get('episode_id') or '?'}: {str(e.get('notes') or '')[:180]}" for e in eps if str(e.get("episode_id") or "") not in cov]      # a failed video with no stop memo, named as today's alarm names it
    return True, sorted({f"{m['from_dept']} {(m['links'] or {}).get('trigger')}: {m['body'].get('what_failed')}"[:200] for m in live}) + rest, [m["id"] for m in live]

def told(mids, st=None, now=None):
    """The alarm went: each of its memos is marked as told and leaves the card road (owner_visible empty); the alarm's own 3-day clock reminds him."""
    st = st or store(); now = now or now_utc()
    for i in mids: MEM.note_owner_told(i, "the pipeline's alarm (3 failed tries)", st, now); st.update(MEM.TAB, "id", i, {"owner_visible": ""})

def rollback_memo(row, why, note, st=None, now=None):
    """Step 3 (issue 31): a rollback is ONE problem memo from the lever's owner to the department that asked, class `Rollback` (a stop class of
    step 1); never a card for him - the change is undone. A second rollback of the same target is the same memo, one attempt more."""
    if not on(): return None
    now = now or now_utc(); t = f"lever {row['lever_class']} {row['target']}"[:80]
    return MEM.write({"type": "problem_memo", "from_dept": row["dept"], "to_depts": [row["from_dept"] or row["dept"]], "subject": f"{row['target']} was taken back by the engine"[:140],
                      "body": {"what_failed": f"the change of {row['target']} to {str(row['new'])[:80]} was taken back: {why}"[:400], "where": f"execute {t} change {row['change_id'] or row['id']}"[:200], "attempt": 1, "error_class": "Rollback"},
                      "done_when": f"a later change of {row['target']} is verified by the engine"[:200], "links": {"trigger": t}, "owner_visible": False,
                      "evidence": [{"source": f"Lever_Changes:{row['change_id'] or row['id']}", "date": iso(now)[:10], "type": "own data", "finding": str(note)[:300]}],
                      "dedupe_key": f"rollback|{row['lever_class']}|{row['target']}"}, st, now)["id"]

def rollback_clear(row, st=None, now=None):
    """A later change of the same target was verified by the engine: its live rollback memo is closed by the department that sent it."""
    if not on(): return
    t = f"lever {row['lever_class']} {row['target']}"[:80]
    for m in MEM.find(st, type="problem_memo", error_class="Rollback"):
        if (m["links"] or {}).get("trigger") == t: MEM.resolve(m["id"], m["from_dept"], "repair_verified", f"Lever_Changes:{row['change_id'] or row['id']}", "a later change of the same target was verified", st, now)

def rolled(st=None, now=None):
    """Step 3: a target the engine took back ROLLBACK_LESSON_MIN times with the last inside FAILURE_LESSON_DAYS is ONE failure lesson for the
    department that asked and the lever's owner, in the ledger's own words (no model). The Council's act by count, in its session."""
    if not on(): return []
    from whatifs.org import palace as PAL, board as BRD
    from whatifs.org import DEPARTMENTS
    st = st or store(); now = now or now_utc(); days = S("FAILURE_LESSON_DAYS", int); items = []
    for k, c in sorted(stops(st, now).items()):
        if k[2] != "Rollback" or c["n"] < S("ROLLBACK_LESSON_MIN", int): continue
        target = k[1].split(" ", 2)[-1]
        items.append({"key": f"fl:lever:{target}"[:60], "kind": "failure_lesson", "title": f"Own data: {target} was taken back {c['n']} times, the last inside {days} days"[:120],
                      "summary": f"The engine changed {target} and took the change back {c['n']} times, the last inside {days} days. The ledger's words: {BRD._clean(c['words'])[:300]}. Do not ask for this change again without new evidence.",
                      "departments": sorted(set(c["to"]) | {k[0]}), "topic_tags": [target[:40], "rollback", "own-data", "repair-loop"],
                      "stages": sorted({DEPARTMENTS[d][1] for d in set(c["to"]) | {k[0]}}), "review_by": "never",
                      "evidence": [{"source": f"Memos:{i}", "date": iso(now)[:10], "type": "own data", "finding": c["words"][:200]} for i in c["memos"][-3:]],
                      "applied_in": ["whatifs/org/repairs.py:rolled", "tab:Lever_Changes"], "derived_from": [f"Memos:{i}" for i in c["memos"][-8:]]})
    done = PAL.add_many(items, "council", "accepted", st, now, inline=True, skip_invalid=True) if items else []
    refused = [d for d in done if d.get("result") == "refused"]
    if refused: log("repair loop: the Palace refused " + str(len(refused)) + " rollback lesson(s): " + "; ".join(f"{d['id']} ({d.get('why') or '?'})" for d in refused)[:300], "WARN")
    return done

# ------------------------------------------------------------------ ROLES B1 (his item 636): what went INTO the video, judged before the voice
PRE_VOICE = ("palace_injected", "canon_in_brief")

def pre_voice_on(): return S("PRE_VOICE_CHECK_ON", bool)

def pre_voice_issues(ep, script, fmt=None):
    """[(check, why)] of the rows about what went INTO this video that already fail once the writer has run: palace_injected for D4's write
    alone (the packager and the director run after the voice; the script gate judges them as before) and canon_in_brief on the writer's script.
    A row named in GATE_RECORD_ROWS is left out (it holds nothing)."""
    from whatifs.org import cite as CITE, canon as CANON
    from whatifs import contract as CON
    rec = CON.record_rows(); out = []
    r = CITE.episode_issues(ep, "injected", only=("D4",))
    if "palace_injected" not in rec and not r["na"] and r["problems"]: out.append(("palace_injected", " | ".join(r["problems"][:3])))
    c = CANON.episode_issues(ep, script, fmt=fmt)
    if "canon_in_brief" not in rec and not c["na"] and c["problems"]: out.append(("canon_in_brief", " | ".join(c["problems"][:3])))
    return out

def before_voice(ep, d, room, took, rewrite):
    """ROLES B1: the rows about what went INTO the video, judged after the writer and BEFORE the voice is paid, repair themselves ONCE: the case
    record is written again (free), then - only for a script of our own room (not his approved draft, not a launch-pair video) and not for a
    character bible only he can mend - the writer runs once more through the same door (`rewrite`, the D4 write as production calls it). What
    still fails goes on to the script gate, which holds it with his card as before (the card's "Approve anyway" resumes from the plan saved
    after the voice: no hold of its own is made here). Returns the room to go on with. Never raises; never repairs twice. PRE_VOICE_CHECK_ON
    FALSE = nothing is judged here (as before)."""
    if not pre_voice_on(): return room
    from whatifs.org import canon as CANON, runner as ORG
    def judge():
        try: return pre_voice_issues(ep, room["script"]["script"], (d or {}).get("format"))
        except Exception as e: log(f"before the voice: the rows could not be judged ({scrub(e)[:120]}) - the script gate judges them", "WARN", ep); return []
    bad = judge()
    if not bad: return room
    log("before the voice: " + "; ".join(f"{f}: {str(w)[:160]}" for f, w in bad) + " - one repair before any voice money", "WARN", ep)
    if ORG.on(): CANON.record(ep, room, ORG.last_session("D4", "write", ep))          # free: the case record of this write, again
    bad = judge()
    if bad and not took and not (d or {}).get("salvo") and not any("the character bible is unsafe" in str(w) for _, w in bad):
        try:
            room = rewrite()
            if ORG.on(): CANON.record(ep, room, ORG.last_session("D4", "write", ep))
            bad = judge()
        except Exception as e: log(f"before the voice: the writer's second run failed ({scrub(e)[:120]}) - the first script goes on to the script gate", "WARN", ep)
    log(("before the voice: repaired - " + ", ".join(PRE_VOICE) + " pass") if not bad else
        ("before the voice: still " + ", ".join(f for f, _ in bad) + " after its one repair - the script gate judges it and holds it with his card as before"), "INFO" if not bad else "WARN", ep)
    return room
