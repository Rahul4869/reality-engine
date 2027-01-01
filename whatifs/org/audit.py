"""The independent auditor, department A (V4c step 13): once a month a model that is not the CEO's reads facts only and points at most five things out; it changes nothing. See docs/CURRENT/SYSTEM.md."""
# v12 V4c step 13 (owner's item 151 (5); item 158 (2)): the auditor reads FACTS only (numbers from closed tabs - never a `why`, a memo's body or a brief). It owns no lever,
# sends no ticket and imports neither the Execution Engine nor a settings writer. Each kept finding is a `Decisions` row (rule AUDIT, state watch) that the CEO must fix or
# reject in writing within 7 days (step 10); only a P0 reaches the owner (1 Jan 2027: at once, one message), the others stand on his dashboard (`found`) and, when they name code, go to the Repair Bot (`to_repair`). Switch: AUDITOR_ON, or its day AUDITOR_FROM.
from __future__ import annotations
import datetime as dt, hashlib, json, re
from whatifs import core
from whatifs.core import S, log, store, iso, now_utc, parse_iso, scrub

# THE FACTS, CLOSED: tab -> the columns the auditor may read from it. A column outside this table and DECISION_COLS never reaches the prompt.
FACT_TABS = {
    "Analytics": ("episode_id", "views", "avg_view_pct", "avg_view_sec", "ret30", "ctr", "likes", "shares", "subs", "score"),
    "Cost_Log": ("ts", "item", "inr"),
    "Tickets": ("target", "lever_class", "state"),
    "Feature_Ledger": ("feature", "status"),
    "Release_Sheet": ("id", "platform", "kind", "state", "receipts", "tries"),
    "Features": ("week", "class", "source_date", "action"),      # CR-2C (R13.4): the feature watch's newest dated notes
    "Plan_Facts": ("day", "pair", "plan", "fact", "done"),       # 26 Dec 2026: what the daily check of plan and facts did
    "Specials": ("id", "kind", "state", "sec", "views", "watched_pct", "subs", "inr"),      # 1 Jan 2027: the films the channel really makes now (the story road); before, the auditor read only the older long videos' tab
}
DECISION_COLS = ("key", "old", "new", "state", "effect_before", "effect_after", "observed", "scored")      # K1
MAX_FINDINGS = 5
CELL = 80                                                                    # no cell of a fact is longer than this: a fact is a number or a short name

def _cell(v): return str(v if v is not None else "")[:CELL]
def _pick(r, cols): return {c: _cell(r.get(c)) for c in cols}
def _month(now): return iso(now)[:7]
def _family(role):
    from whatifs import models as M
    return M._family(role)

FILMS_READ, FILM_KINDS = 16, ("short", "setfilm")

def _films(st, now):
    """The newest films of the story road, numbers and closed words alone: what became of each, its length, its views, how much of it was watched, its new subscribers, and every rupee booked to it. Never a title, never a story."""
    from whatifs import lifetime as LIFE
    cost = {}
    for r in st.rows("Cost_Log"):
        if str(r.get("basis") or "") == "summary" or not r.get("episode_id"): continue
        try: cost[str(r["episode_id"])] = cost.get(str(r["episode_id"]), 0.0) + float(r.get("inr") or 0)
        except (TypeError, ValueError): pass
    out = []
    for r in [r for r in st.rows("Specials") if r.get("kind") in FILM_KINDS][-FILMS_READ:]:
        fid = str(r.get("id") or ""); days = (LIFE.life(fid) or {}).get("days") or []; n = sum(LIFE._n(d["views"]) for d in days)
        out.append({"id": _cell(fid), "kind": r["kind"], "state": (re.match(r"[A-Z_]+", str(r.get("status") or "").strip()) or [""])[0], "sec": _cell(r.get("sec")), "views": _cell(int(n) if days else r.get("views_7d")),
                    "watched_pct": _cell(round(sum(LIFE._n(d["views"]) * d["watched_pct"] for d in days) / n)) if n else "", "subs": _cell(int(sum(LIFE._n(d["subs"]) for d in days))) if days else "", "inr": _cell(round(cost.get(fid, 0.0)))})
    return out

def facts(now=None, st=None):
    """NUMBERS ONLY: the closed tabs' columns, by month and by stage; V4b's credit lines; the scorecard's counts; one release end to end; the last audit's findings with
    the CEO's answers. Step 14 added the savings ledger here (money by source against full price); step 15 adds the hunt. Never a `why`, a memo's body or a brief."""
    from whatifs.org import strategy as STR, finance as FIN
    st = st or store(); now = now or now_utc(); mk = _month(now); out = {"month": mk}
    out["Analytics"] = [_pick(r, FACT_TABS["Analytics"]) for r in st.rows("Analytics")[-12:]]
    try: out["Specials"] = _films(st, now)
    except Exception as e: log(f"audit: the films were not read ({scrub(e)[:100]})", "WARN"); out["Specials"] = []
    spend, seen = {}, set()
    for r in st.rows("Cost_Log"):
        if str(r.get("basis") or "") == "summary": continue
        cid = str(r.get("cid") or "").strip()
        if cid:
            if cid in seen: continue
            seen.add(cid)
        try: k = (str(r.get("item") or ""), str(r.get("ts") or "")[:7]); spend[k] = spend.get(k, 0.0) + float(r.get("inr") or 0)
        except (TypeError, ValueError): pass
    try: out["hunt"] = FIN.hunt_scan(now, st)                                    # v12 V4c step 15: the savings hunt's numbers (role, item, rupees, direct calls, cache share), read only
    except Exception as e: log(f"audit: the hunt was not read ({scrub(e)[:100]})", "WARN"); out["hunt"] = []
    try: out["savings"] = FIN.savings(now)
    except Exception as e: log(f"audit: the savings were not read ({scrub(e)[:100]})", "WARN"); out["savings"] = {}                                          # v12 V4c step 14: rupees by source, a number per key (gate_stopped is absent while it is not measured)
    out["Cost_Log"] = [{"item": _cell(i), "month": m, "inr": round(v, 2)} for (i, m), v in sorted(spend.items(), key=lambda x: (x[0][1], -x[1]))[-30:]]
    out["Decisions"] = [_pick(r, DECISION_COLS) for r in st.rows("Decisions")[-40:]]
    tk = {}
    for r in st.rows("Tickets"):
        k = tuple(_cell(r.get(c)) for c in FACT_TABS["Tickets"]); tk[k] = tk.get(k, 0) + 1
    out["Tickets"] = [dict(zip(FACT_TABS["Tickets"], k), n=n) for k, n in sorted(tk.items())[:40]]
    fl = {}
    for r in st.rows("Feature_Ledger"):
        k = (_cell(r.get("feature")), _cell(r.get("status"))); fl[k] = fl.get(k, 0) + 1
    out["Feature_Ledger"] = [{"feature": f, "status": s, "n": n} for (f, s), n in sorted(fl.items())[:60]]
    try: out["credit_lines"] = [{k: l.get(k) for k in ("state", "amount_inr", "spent_inr", "left_inr", "behind_inr", "will_lapse_inr")} for l in FIN.line_state(now)]
    except Exception as e: log(f"audit: the credit lines were not read ({scrub(e)[:100]})", "WARN"); out["credit_lines"] = []
    try: sc = STR.scorecard(now, st); out["scorecard"] = {k: sc.get(k) for k in ("month", "findings", "acted", "explained", "late", "changes_kept", "changes_undone")}
    except Exception as e: log(f"audit: the scorecard was not read ({scrub(e)[:100]})", "WARN"); out["scorecard"] = {}
    rel = st.rows("Release_Sheet"); one = str(rel[-1].get("id") or "") if rel else ""      # ONE release end to end: the newest row's id, every platform and its receipts
    out["Release_Sheet"] = [_pick(r, FACT_TABS["Release_Sheet"]) for r in rel if one and str(r.get("id") or "") == one][:8]
    out["Features"] = [_pick(r, FACT_TABS["Features"]) for r in st.rows("Features") if r.get("source_date")][-5:]
    out["Plan_Facts"] = [_pick(r, FACT_TABS["Plan_Facts"]) for r in st.rows("Plan_Facts")[-30:]]
    out.update(_story_films(now, st))
    out["last_audit"] = [_pick(r, DECISION_COLS) for r in st.rows("Decisions") if r.get("rule") == "AUDIT"][-10:]      # the findings with C's answers (observed)
    return out

def _story_films(now, st):
    """1 Jan 2027: the long story films and our judges, which the tabs above do not hold: numbers and short names, no title, no word of a story. Of each of the last twelve films: what viewers did (tab Lifetime and the day 7 curve),
    what was made by a worse way, and our one viewer's yes or no; of each judge: its last answers, how many found something, and the films it gave no answer about."""
    from whatifs import badrule as BR, comicfilm as CF, longlearn as LL
    from whatifs.org import risk as RISK
    out = {"Long_films": [], "Judges": []}
    try:
        mine, papers = LL.films(), {str(d.get("id")): d for _r, d in CF.papers()}
        for d in RISK.long_films(now, st)[-12:]:
            c = LL.curve_of(mine[d["id"]]); p = papers.get(d["id"]) or {}; said = (p.get("viewer_said") or {}).get("said") or {}
            out["Long_films"].append({**{k: _cell(v) for k, v in d.items()}, "left_most_at_s": _cell(c.get("s15", c.get("s"))), "left_there_of_100": _cell(c.get("drop15", c.get("lost"))), "there_at_30s": _cell(c.get("ret30")),
                                      "worse_kinds": ", ".join(sorted(p.get("worse_notes") or {}))[:CELL], "our_viewer_said_yes": _cell(said.get("viral")), "our_viewer_left_at_s": _cell(said.get("gone"))})
        b = BR._book(); silent = b.get("silent") or {}
        out["Judges"] = [{"judge": _cell(q), "answers": len(b.get("judges", {}).get(q) or []), "found_something": sum(bool(x[0]) for x in b.get("judges", {}).get(q) or []), "films_without_answer": len(silent.get(q) or [])} for q in sorted({*(b.get("judges") or {}), *silent})]
    except Exception as e: log(f"audit: the long films were not read ({scrub(e)[:100]})", "WARN")
    return out

QUESTION = ("You are the independent auditor of an automated YouTube channel. You are NOT the CEO and you see FACTS only: numbers from closed tables, never a reason. "
            "The films it makes now are in Specials (kind setfilm = a long film, short = a Short); Analytics holds older long videos. "
            "Point out at most five things that cost money or hold the channel back from a breakout. For each: title (one plain sentence for the owner, who is no programmer: no name of a tab, a cell or a file), evidence (a list of references such as "
            "tab:Cost_Log, setting:KEY or a file path), impact (money or breakout), size, severity (P0, P1 or P2; P0 only for a loss that cannot wait), suggested. "
            "You change nothing. Reply JSON {\"findings\": [{\"title\", \"evidence\": [], \"impact\", \"size\", \"severity\", \"suggested\"}]}. A finding with no evidence is dropped.")
SYSTEM = "You audit from facts alone. You never act. You answer in JSON only."

def _state(now):
    """(calls spent this month, a valid audit already written) read from the cell AUDIT_MONTH 'YYYY-MM:n' or 'YYYY-MM:done'."""
    mo, _, n = str(S("AUDIT_MONTH") or "").partition(":")
    if mo != _month(now): return 0, False
    if n == "early": return 1, False      # written while hardly a film had viewers: one more look is free once EARLY_FILMS have (_early)
    return (0, True) if n == "done" else (int(n) if n.isdigit() else 0, False)

def _too_soon(now):
    """True while fewer than AUDIT_EVERY_M calendar months have passed since the month the last audit was written ('YYYY-MM:done')."""
    mo, _, n = str(S("AUDIT_MONTH") or "").partition(":")
    if n not in ("done", "early") or not re.match(r"^\d{4}-\d{2}$", mo) or _alone(now): return False
    gap = (now.year - int(mo[:4])) * 12 + now.month - int(mo[5:7])
    return 0 < gap < max(1, S("AUDIT_EVERY_M", int))

EARLY_FILMS = 3      # an audit made before so many films had viewers is looked at once more in the same month, within AUDIT_TRIES_MONTH

def _alone(now):
    """Has the day of AUDITOR_FROM come? From then on nobody reads the pipeline by hand: the audit is monthly, whatever Finance made of its cadence before."""
    day = str(S("AUDITOR_FROM") or "").strip(); return bool(day) and iso(now)[:10] >= day

def _seen(st):
    """How many films of this channel have viewers."""
    from whatifs import face as FACE
    return sum(1 for r in st.rows("Specials") if r.get("kind") in FILM_KINDS and r.get("status") == "POSTED" and FACE.ours(r.get("made") or r.get("ts")) and _viewed(r))

def _viewed(r):
    from whatifs import lifetime as LIFE
    try: return float(r.get("views_7d") or 0) > 0 or sum(LIFE._n(d["views"]) for d in (LIFE.life(str(r.get("id") or "")) or {}).get("days") or []) > 0
    except (TypeError, ValueError): return False

def _early(st, now):
    """Is this month's audit one that saw hardly a film, and are there still too few for the second look?"""
    return str(S("AUDIT_MONTH") or "") == f"{_month(now)}:early" and _seen(st) < EARLY_FILMS

def _stamp(now, tries, done=False, early=False):
    core.set_setting("AUDIT_MONTH", f"{_month(now)}:{'early' if early else 'done' if done else tries}")      # the one cell the auditor keeps (bookkeeping, never a lever)

def _said(st, now, text):
    """One Decisions row a month for the brief while the audit did not run (rule WATCH, key audit); judged when the audit runs later."""
    from whatifs.org import risk as RK, strategy as STR
    mk = _month(now)
    if any(r["key"] == "audit" and r["state"] == "watch" and r.get("new") == mk and r.get("why") == text[:500] for r in RK._rows(st)): return
    row = RK._row({"id": "audit"}, {"point": mk, "kind": "audit", "numbers": {}}, "watch", text, now)
    row["id"] = STR._did("WATCH", "audit", mk, text[:40], now); st.append("Decisions", [row])

def _cleared(st):
    from whatifs.org import risk as RK
    for r in RK._rows(st):
        if r["key"] == "audit" and r["state"] == "watch": st.update("Decisions", "id", r["id"], {"state": "judged", "why": f"{r['why']} - cleared: it ran later"[:500]})

def close(now=None, st=None):
    """A finding C answered turns 'judged': FIXED (a ticket or decision that cites it; observed 'FIXED:<ref>') or REJECTED (a reason of REASON_MIN characters). Returns how many."""
    from whatifs.org import strategy as STR
    st = st or store(); now = now or now_utc(); n = 0
    for r in st.rows("Decisions"):
        if r.get("rule") != "AUDIT" or r.get("state") != "watch" or not r.get("id"): continue
        action, reason = STR._closure(str(r["id"]), st)
        obs = f"FIXED:{action}" if action else ("REJECTED" if len(str(reason or "").strip()) >= STR.REASON_MIN else "")
        if obs: st.update("Decisions", "id", r["id"], {"state": "judged", "observed": obs, "scored": iso(now)}); n += 1
    return n

def _void(st, now, why):
    line = f"the audit was void: {why}; nothing was written, it is tried again on a later day of the month"
    _said(st, now, line); return {"ran": False, "void": True, "kept": 0, "line": line}

def on(now=None):
    """Is the auditor on: its switch, or its day has come (cell AUDITOR_FROM: from then on nobody reads the pipeline by hand any more). Rs 25 a call, inside the month's money."""
    return S("AUDITOR_ON", bool) or _alone(now or now_utc())

def run(now=None, st=None):
    """The monthly audit: once a calendar month and once more after a failed or void one (AUDIT_TRIES_MONTH calls at most), only while step 12's monthly room holds.
    ONE call, role 'auditor'. Returns None (off, done or spent) or {ran, void, kept, line}."""
    from whatifs import models as M, governor as G, costguard as CG
    from whatifs.org import palace as PAL, risk as RK
    if not on(now): return None
    st = st or store(); now = now or now_utc(); tries, done = _state(now)
    if done or tries >= S("AUDIT_TRIES_MONTH", int): return None
    if M.learn_paused("the month's audit"): return None                       # before a try is counted
    if _early(st, now): return None
    if _too_soon(now): return None                                            # v12 V4c step 14: AUDIT_EVERY_M (Finance's cadence lever)
    close(now, st)
    if not G.opus_allowed():                                                  # NO VOID IS BOUGHT KNOWINGLY: no call, none counted
        line = "the audit waits: only the CEO's own model family may be used now"; _said(st, now, line); return {"ran": False, "void": False, "kept": 0, "line": line}
    if not RK.monthly_room(S("AUDIT_EST_INR", float), now):
        line = (f"the audit did not run: the organisation's own money for this month is kept for the daily brief "
                f"(Rs {CG.uncapped_month(now):,.0f} of Rs {G.maint_inr():,.0f} used)"); _said(st, now, line); return {"ran": False, "void": False, "kept": 0, "line": line}
    prompt = QUESTION + "\nFACTS:\n" + json.dumps(facts(now, st), default=str)
    try: rep = M.ask("auditor", SYSTEM, prompt, want_json=True, max_tokens=3000, temperature=0.2, fake_key="auditor")
    except M.EnvelopeFull:
        line = "the audit did not run: the door kept the organisation's money for the daily brief"; _said(st, now, line); return {"ran": False, "void": False, "kept": 0, "line": line}
    except Exception as e:
        _stamp(now, tries + 1); log(f"audit: the call failed ({scrub(e)[:120]})", "WARN")
        line = f"the audit did not run: the call failed ({type(e).__name__}); it is tried again on a later day"; _said(st, now, line); return {"ran": False, "void": False, "kept": 0, "line": line, "failed": True}
    _stamp(now, tries + 1)                                                    # the call is paid, void or not: it counts
    used = M.last_call().get("role"); ceo = M.CHAINS[M.route("strategy")[0]][0][1]
    if _family(used) == _family(ceo): return _void(st, now, "the audit was answered by the CEO's own model family")      # K2
    raw = rep.get("findings") if isinstance(rep, dict) else None
    if not isinstance(raw, list):
        line = "the audit's reply could not be read: nothing was written; it is tried again on a later day"; _said(st, now, line); return {"ran": False, "void": False, "kept": 0, "line": line}
    found = [dict(f, evidence=[str(x) for x in f["evidence"]] if isinstance(f.get("evidence"), list) else []) for f in raw if isinstance(f, dict) and str(f.get("title") or "").strip()]
    kept = [f for f in found[:5] if f.get("evidence") and all(PAL.ref_ok(x) for x in f["evidence"])]      # K3
    from whatifs.org import risk as _RK, strategy as STR
    have = {r.get("id") for r in st.rows("Decisions")}; wrote = []
    for f in kept:
        sev = str(f.get("severity") or "P2").strip().upper(); sev = sev if sev in ("P0", "P1", "P2") else "P2"
        imp = str(f.get("impact") or "").strip().lower(); imp = imp if imp in ("money", "breakout") else "money"
        title = str(f["title"]).strip(); fid = "AUD-" + hashlib.sha1(f"{_month(now)}|{title}".encode("utf-8")).hexdigest()[:8]
        if fid in have: continue
        row = _RK._row({"id": "audit"}, {"point": title, "kind": "audit", "numbers": {"evidence": f["evidence"], "impact": imp, "size": _cell(f.get("size")), "severity": sev, "month": _month(now)}},
                       "watch", str(f.get("suggested") or "")[:500], now)
        row.update(id=fid, rule="AUDIT", key="audit", old=sev); st.append("Decisions", [row]); wrote.append((fid, sev, title)); have.add(fid)
    _stamp(now, tries + 1, done=True, early=_alone(now) and tries == 0 and S("AUDIT_TRIES_MONTH", int) > 1 and _seen(st) < EARLY_FILMS); _cleared(st)
    for fid, sev, title in wrote:
        if sev == "P0": _p0(fid, title)
    return {"ran": True, "void": False, "kept": len(wrote), "line": f"the audit named {len(wrote)} finding(s)" + (f"; {len(found[:5]) - len(kept)} dropped (evidence did not resolve)" if len(found[:5]) > len(kept) else "")}

def _p0(fid, title):
    """Only a P0 reaches him: a 'Needs you' row with a default and a 72-hour expiry (B-OWNER's card rule)."""
    try:
        from whatifs import notify as NT
        NT.send("audit_p0", f"The pipeline checked its own numbers and found a serious problem: {title[:200].rstrip(' .')}. It goes on working meanwhile; your dashboard holds the finding.",
                buttons=[("Seen", "OK")], tier="now", default="the pipeline goes on as it is", expires_h=72, dedupe_key=f"audit_p0|{fid}")
    except Exception as e: log(f"audit: the P0 card was not sent ({scrub(e)[:120]})", "WARN")

def to_repair(now=None, st=None):
    """A finding that names a file of the code goes to the Repair Bot by its own road and its own doors (builds.request_build: the switch, the machine time, the checks, the merge): at most one an audit, the gravest first. It is
    called by the daily learning job AFTER the audit - the auditor itself changes nothing. The finding's row says that it was asked. Returns its id or ""."""
    from whatifs import builds as BLD
    st = st or store(); now = now or now_utc(); rows = []
    for r in st.rows("Decisions"):
        if r.get("rule") != "AUDIT" or r.get("state") != "watch" or r.get("old") not in ("P0", "P1") or str(r.get("ts") or "")[:7] != _month(now): continue
        try: ev = [str(x) for x in (json.loads(r.get("numbers") or "{}").get("evidence") or [])]
        except (ValueError, AttributeError): ev = []
        if any(re.match(r"^(whatifs|tools)/[\w/]+\.py(:|$)", x) for x in ev): rows.append((r["old"], r, ev))
    if not rows or any(str(r.get("observed") or "").startswith("REPAIR:") and str(r.get("ts") or "")[:7] == _month(now) for r in st.rows("Decisions")): return ""
    sev, r, ev = min(rows, key=lambda x: x[0])
    spec = f"The monthly audit of the numbers found: {r.get('new')}. Evidence: {', '.join(ev)}. Suggested: {r.get('why')}. Find the fault in the files it names; write its test first, then the smallest mend. No money limit, no switch and no law of the code is changed."
    if not BLD.request_build(spec, kind="repair"): return ""
    st.update("Decisions", "id", r["id"], {"state": "judged", "observed": "REPAIR:asked", "scored": iso(now)}); return str(r["id"])

def found(now=None, st=None, days=62):
    """What the last audit found, in its own plain sentences, the gravest first, each with what became of it: for the dashboard. [] = none yet."""
    st = st or store(); now = now or now_utc(); rows = [r for r in st.rows("Decisions") if r.get("rule") == "AUDIT" and (t := parse_iso(r.get("ts"))) and now - t < dt.timedelta(days=days)]
    last = max((str(r["ts"])[:7] for r in rows), default=""); rows = sorted((r for r in rows if str(r["ts"])[:7] == last), key=lambda r: str(r.get("old")))
    became = lambda o: " Its mend was asked of the Repair Bot." if o.startswith("REPAIR:") else " It was mended." if o.startswith("FIXED:") else ""
    return [str(r.get("new") or "").strip().rstrip(".") + "." + became(str(r.get("observed") or "")) for r in rows]

def grade(now=None, st=None):
    """Of the auditor's FIXED findings whose promise was read (step 11: a PROMISE row of the ticket, kept or missed), the share kept in percent; None when none was read."""
    st = st or store(); fixed = {str(r.get("observed") or "")[6:] for r in st.rows("Decisions") if r.get("rule") == "AUDIT" and str(r.get("observed") or "").startswith("FIXED:")}
    read = [r["state"] for r in st.rows("Decisions") if r.get("rule") == "PROMISE" and r.get("state") in ("kept", "missed") and str(r.get("ticket") or "") in fixed]
    return round(100.0 * sum(1 for s in read if s == "kept") / len(read), 1) if read else None

def line(now=None, st=None):
    """The scorecard's auditor line: findings of the month, answered, and the grade."""
    st = st or store(); now = now or now_utc(); mk = _month(now)
    rows = [r for r in st.rows("Decisions") if r.get("rule") == "AUDIT" and str(r.get("ts") or "")[:7] == mk]
    g = grade(now, st)
    return f"{len(rows)} finding(s), {sum(1 for r in rows if r['state'] == 'judged')} answered; kept {'not yet read' if g is None else f'{g:g}%'}"

def work(brief):
    """A's run `audit` (manage.py, the daily learning job): the monthly audit under the department runner. The auditor takes no playbook and no memo."""
    from whatifs.org.runner import Out
    brief.take(); res = run(); acts = {m["id"]: ("deferred", "the auditor reads facts, not memos") for m in getattr(brief, "memos", None) or []}
    return Out(output=res or {"ran": False, "kept": 0, "line": "not due"}, memo_actions=acts, measures={"audit_kept": int((res or {}).get("kept") or 0)})
