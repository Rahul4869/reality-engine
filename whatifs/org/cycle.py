"""v12 B10 step 8: the organisation's whole cycle (owner memo to playbook version + 1) as fourteen named links of data and ONE reader, walk, that only reads and names the first missing link. See docs/CURRENT/SYSTEM.md."""
# Every link stands on the row of the link before it BY ID where the rows carry one, BY TIME ("of this run": not before `since`, not before the earlier row) where they do not;
# a link met by some other row of the store is NOT ok.
from __future__ import annotations
from whatifs.core import store, parse_iso
from whatifs.org import memos as MEM, cite as CITE

CLASSES = ("A", "B", "C", "D", "E")            # the five lever classes: a decision of the Council is carried out only when every class has its executed ticket
EXECUTED = ("verified",)                       # the state of a Tickets row that was carried out and proven
DRY = "dry"                                    # the state of a class E row: planned, written down, nothing changed (execute.dry_record)
PALACE = "palace:"                           # a knowledge ticket's target (execute._do_knowledge)


def _not_before(ts, *floors):
    """True when the time cell `ts` is not before any of the floors (a floor that is empty is no floor; a cell that is not a time is never ok)."""
    t = parse_iso(ts)
    if t is None: return False
    for f in floors:
        if not str(f or "").strip(): continue
        ft = parse_iso(f)
        if ft is None or t < ft: return False
    return True


def _memos(ctx, typ): return [m for m in ctx["_memos"] if m["type"] == typ]
def _res(m): return m.get("resolution") or {}
def _gap(m): g = (m.get("body") or {}).get("gap"); return g if isinstance(g, dict) else {}
def _first(rows, key): return min(rows, key=lambda r: str(r.get(key) or "")) if rows else None


def _owner_memo(st, since, ctx):
    c = [m for m in _memos(ctx, "owner_memo") if _not_before(m["created"], since)]
    if not c: return False, "no owner memo of this run"
    asked = {_gap(r).get("ref") for r in _memos(ctx, "research_memo") if _gap(r).get("source") == "owner"}
    c.sort(key=lambda m: m["created"]); m = next((x for x in c if x["id"] in asked), c[0])       # the owner memo a research memo of his names, else the first of the run
    ctx["owner_memo"] = m; return True, m["id"]


def _research_memo(st, since, ctx):
    c = [m for m in _memos(ctx, "research_memo") if _not_before(m["created"], since, ctx["owner_memo"]["created"]) and (m.get("links") or {}).get("verified") == "rnd.verify"
         and _gap(m).get("source") == "owner" and _gap(m).get("ref") == ctx["owner_memo"]["id"]]
    m = _first(c, "created")
    if m is None: return False, "no verified research memo names this owner memo as its gap"
    ctx["research_memo"] = m; return True, m["id"]


def _assessment(st, since, ctx):
    rm = ctx["research_memo"]; r = _res(rm)
    if rm["status"] != "resolved" or r.get("kind") != "assessment_memo": return False, f"research memo {rm['id']} was not closed by an assessment"
    a = next((x for x in _memos(ctx, "assessment_memo") if x["id"] == r.get("ref") and (x.get("body") or {}).get("memo_ref") == rm["id"]), None)
    if a is None: return False, f"the assessment research memo {rm['id']} points at is not a row, or does not name it"
    ctx["assessment"] = a; return True, a["id"]


def _creative_memo(st, since, ctx):
    c = [m for m in _memos(ctx, "creative_memo") if m["to_depts"] == ["C"] and _not_before(m["created"], since, ctx["assessment"]["created"])]
    m = _first(c, "created")
    if m is None: return False, "no creative memo after the assessment"
    ctx["creative_memo"] = m; return True, m["id"]


def _council(st, since, ctx):
    sat = {str(r.get("session_id")) for r in ctx["_log"] if r.get("kind") == "decision"}
    c = [s for s in ctx["_sessions"] if s.get("id") in sat and _not_before(s.get("started"), since, ctx["creative_memo"]["created"])]
    s = _first(c, "started")
    if s is None: return False, "no Council session with a decision row after the creative memo"
    ctx["council"] = s; return True, s["id"]


def _decision(st, since, ctx):
    sid, ref = ctx["council"]["id"], "memo:" + ctx["assessment"]["id"]
    did = {str(r.get("decision")) for r in ctx["_log"] if r.get("kind") == "decision" and r.get("session_id") == sid and str(r.get("item_ref")) == ref}
    d = next((m for m in _memos(ctx, "decision_memo") if m["from_dept"] == "C" and m["id"] in did), None)
    if d is None: return False, f"the Council session {sid} logged no decision memo of its own on {ref}"
    ctx["decision"] = d; return True, d["id"]


def _council_door(x, ctx, since):
    """A / D: the ticket's id stands in `body["tickets"]` of a decision memo of C that a `Council_Log` decision row of a Council session (dept C) of this run names."""
    sat = {str(r.get("decision")) for r in ctx["_log"] if r.get("kind") == "decision" and any(s.get("id") == r.get("session_id") and s.get("dept") == "C" and _not_before(s.get("started"), since) for s in ctx["_sessions"])}
    return any(m["from_dept"] == "C" and m["id"] in sat and x["id"] in [str(i) for i in ((m.get("body") or {}).get("tickets") or [])] for m in _memos(ctx, "decision_memo"))


def _strategy_door(x, ctx):
    """B / C: Strategy's own row (execute._engine_own): from D1, and a Decisions row it names carries this ticket."""
    return x.get("from_dept") == "D1" and any(r.get("id") == x.get("decision_ref") and r.get("ticket") == x["id"] for r in ctx["_decisions"])


def _tickets(st, since, ctx):
    """(i) every ticket THIS decision names is carried out; (ii) A-D not named by it: a carried-out ticket of the same run, by its own door; (iii) E: the one 'dry' row of the run."""
    d = ctx["decision"]; rows = {x.get("id"): x for x in ctx["_tickets"]}; own = [str(i) for i in (d["body"].get("tickets") or [])]
    if not own: return False, f"decision {d['id']} names no ticket"
    bad = [f"{i} ({(rows.get(i) or {}).get('state') or 'no row'})" for i in own if (rows.get(i) or {}).get("state") not in EXECUTED]
    if bad: return False, "a ticket of this decision was not carried out: " + ", ".join(bad)
    got = {}
    for i in own:
        if rows[i].get("lever_class") != "E": got.setdefault(rows[i].get("lever_class"), rows[i])          # E is met only by (iii)
    for cls in ("A", "B", "C", "D"):
        if cls in got: continue
        c = sorted((x for x in ctx["_tickets"] if x.get("lever_class") == cls and x.get("state") in EXECUTED and _not_before(x.get("created"), since)), key=lambda x: str(x.get("created") or ""))
        x = next((x for x in c if (_council_door(x, ctx, since) if cls in ("A", "D") else _strategy_door(x, ctx))), None)
        if x is not None: got[cls] = x
    e = next((x for x in sorted(ctx["_tickets"], key=lambda x: str(x.get("created") or "")) if x.get("lever_class") == "E" and x.get("state") == DRY and _not_before(x.get("created"), since)), None)
    if e is not None: got.setdefault("E", e)
    lost = [c for c in CLASSES if c not in got]
    if lost: return False, "no carried-out ticket of this run for class " + ", ".join(lost)
    ctx["tickets"] = [rows[i] for i in own]; return True, ", ".join(got[c]["id"] for c in CLASSES)


def _next_episode_cites(st, since, ctx):
    seen = False
    for t in ctx["tickets"]:
        tgt = str(t.get("target") or "")
        if not tgt.startswith(PALACE): continue
        seen = True; iid = tgt.split(":", 1)[1]
        for s in ctx["_sessions"]:
            if not _not_before(s.get("started"), since, t.get("applied_at") or "not applied"): continue      # a floor that is not a time is never ok
            act = CITE._receipt(s, "ACT"); bad = set(act.get("unverified") or [])
            cites = [c for c in (act.get("citations") or []) if isinstance(c, dict) and c.get("id") not in bad]
            if any(c.get("id") == iid for c in cites): ctx["next_episode_cites"] = s; return True, s["id"]
    return False, ("no later session cites the item a ticket of this decision changed" if seen else "the ticket changes no palace item")


def _qa_problem(st, since, ctx):
    c = [m for m in _memos(ctx, "problem_memo") if m["from_dept"] == "D8" and _not_before(m["created"], since, ctx["next_episode_cites"].get("started"))]      # RULING_B10D (1): Quality's problem of a gate; a stranger's problem memo is not this link
    m = _first(c, "created")
    if m is None: return False, "no QA problem memo after the next episode"
    ctx["qa_problem"] = m; return True, m["id"]


def _repair(st, since, ctx):
    p = ctx["qa_problem"]; r = _res(p)
    if p["status"] != "resolved": return False, f"problem {p['id']} is not closed"
    if r.get("kind") == "repair_memo":
        rep = next((m for m in _memos(ctx, "repair_memo") if m["id"] == r.get("ref") and (m.get("body") or {}).get("problem_ref") == p["id"]), None)
        if rep is None: return False, f"the repair memo that closed {p['id']} does not name it"
        ctx["repair"] = rep; return True, rep["id"]
    if r.get("kind") == "repair_verified":
        s = next((x for x in ctx["_sessions"] if x.get("id") == r.get("ref") and _not_before(x.get("started"), p["created"])), None)
        if s is None: return False, f"the run that verified the repair of {p['id']} is not a session after it"
        ctx["repair"] = s; return True, s["id"]
    return False, f"problem {p['id']} was closed by '{r.get('kind')}', not by a repair"


def _performance_memo(st, since, ctx):
    c = [m for m in _memos(ctx, "performance_memo") if m["from_dept"] == "D10" and _not_before(m["created"], since, ctx["qa_problem"]["created"], _res(ctx["qa_problem"]).get("ts"))]
    m = _first(c, "created")
    if m is None: return False, "no performance memo after the repair"
    ctx["performance_memo"] = m; return True, m["id"]


def _takeaways(st, since, ctx):
    ses = {s.get("id") for s in ctx["_sessions"] if _not_before(s.get("started"), since)}
    c = [t for t in ctx["_takeaways"] if t.get("session_id") in ses and _not_before(t.get("ts"), since, ctx["performance_memo"]["created"])]
    c.sort(key=lambda t: (not str(t.get("palace_item") or "").strip(), str(t.get("ts") or "")))        # the row that reached the librarian first
    if not c: return False, "no takeaway of a session of this run after the performance memo"
    ctx["takeaways"] = c[0]; return True, c[0]["id"]


def _librarian(st, since, ctx):
    t = ctx["takeaways"]; item = str(t.get("palace_item") or "").strip()
    if not item: return False, f"takeaway {t['id']} reached no Palace item"
    ctx["librarian"] = t; return True, item


def _playbook_bumped(st, since, ctx):
    item = str(ctx["librarian"].get("palace_item") or "").strip()
    v = next((r for r in ctx["_versions"] if str(r.get("item_id")) == item and _not_before(r.get("ts"), since, ctx["librarian"].get("ts"))), None)      # of this run, not before the takeaway (RULING_B10D (3))
    if v is None: return False, f"the Palace's versions hold no change of {item}"
    ctx["playbook_bumped"] = v; return True, str(v.get("version"))


CHAIN = (("owner_memo", _owner_memo), ("research_memo", _research_memo), ("assessment", _assessment), ("creative_memo", _creative_memo), ("council", _council),
         ("decision", _decision), ("tickets", _tickets), ("next_episode_cites", _next_episode_cites), ("qa_problem", _qa_problem), ("repair", _repair),
         ("performance_memo", _performance_memo), ("takeaways", _takeaways), ("librarian", _librarian), ("playbook_bumped", _playbook_bumped))


def walk(st=None, since=""):
    """[(name, ok, evidence)] - always fourteen, in CHAIN's order. Only reads. `since` is the time the run began (never ""); a link whose earlier link is red is red."""
    if not str(since or "").strip(): return [(n, False, "no since given") for n, _f in CHAIN]
    st = st or store(); res = []; ctx = {}
    try: ctx.update(_memos=MEM.rows(st), _sessions=st.rows("Sessions"), _log=st.rows("Council_Log"), _tickets=st.rows("Tickets"), _takeaways=st.rows("Takeaways"), _decisions=st.rows("Decisions"), _versions=st.rows("Palace_Versions"))
    except Exception as e: return [(n, False, f"the store could not be read: {type(e).__name__}") for n, _f in CHAIN]
    for name, fn in CHAIN:
        if res and not res[-1][1]: res.append((name, False, f"stands on {res[-1][0]}, which is missing")); continue
        try: ok, ev = fn(st, since, ctx)
        except Exception as e: ok, ev = False, f"unreadable: {type(e).__name__} {str(e)[:80]}"
        res.append((name, bool(ok), str(ev)))
    return res
