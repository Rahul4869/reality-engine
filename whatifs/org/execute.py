"""Execution Engine: turns a ticket into a typed change, writes it down before and after, verifies it with evidence another component wrote later, and rolls it back when that fails. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, hashlib, json, re
from whatifs import core
from whatifs.core import S, log, store, iso, now_utc, parse_iso, scrub, set_setting
from whatifs.org import DEPARTMENTS, palace as PAL, memos as MEM, registry as REG, schemas as SC, levers as LV, runner as RUN
from whatifs.org.palace import PalaceError
from whatifs.org.schemas import MemoError

TAB, LOG, AUDIT = "Tickets", "Lever_Changes", "Org_Audit"
WAITING = ("queued", "awaiting_owner")                                   # nothing has been changed yet
FLYING = ("intent", "applied", "dispatched", "pr_open", "merged")        # a change is under way or waits for its proof
DONE = ("verified", "rolled_back", "refused", "failed", "dry")      # v12 B10 K8b-5 reader 1: "dry" = a class E ticket written down and not started (organisation builds off): closed, changed nothing
STATES = WAITING + FLYING + DONE
CLASSES = {"A": "knowledge", "B": "setting", "C": "experiment", "D": "prompt rule", "E": "code"}
RULE_KINDS = ("style_rule", "policy_rule")                               # what lever class D may carry (the department's rulebook)
OP_WORDS = ("key", "as", "revalidate", "supersedes", "note")      # v12 B6b: the words of a knowledge ticket's value that tell the engine HOW; never part of the item
MAKING = ("PLANNING", "VOICING", "VISUALS")                              # Episodes statuses of a video that is being made right now
GRACE_H = 2.0                                                            # how late the tick pass may be before a check calls the engine dead
INTENT_MIN = 5                                                           # an apply still marked 'intent' after this many minutes was interrupted

class Refused(ValueError):
    """The ticket cannot be executed as written; the text is the reason the sender reads."""

# ------------------------------------------------------------------ small tools
def on():
    """Is the Execution Engine switched on? (It needs the organisation and the Palace.)"""
    return RUN.on() and S("EXEC_ON", bool)

def _js(v, d):
    if isinstance(v, (list, dict)): return v
    try: x = json.loads(v) if str(v or "").strip() else None
    except (TypeError, ValueError): x = None
    return d if x is None else x

def _int(key, lo, hi):
    try: return int(min(hi, max(lo, float(S(key) or 0))))
    except (TypeError, ValueError): return int(float(core.DEFAULTS[key][0]))

TABS_COLS = tuple(c for c in core.TABS[TAB] if c not in ("undo", "attempts", "core_rows"))

def _rows(st):
    try: raw = st.rows(TAB)
    except Exception:
        st.ensure_tabs(); raw = st.rows(TAB)
    out = []
    for r in raw:
        if not str(r.get("id") or "").strip(): continue
        r = dict(r)
        for c in TABS_COLS: r[c] = str(r.get(c) or "").strip()
        r["undo"] = _js(r.get("undo"), [])
        r["core_rows"] = _js(r.get("core_rows"), [])      # V4c step 7 item 4: the pinned rows the decision touches
        try: r["attempts"] = int(float(r.get("attempts") or 0))
        except (TypeError, ValueError): r["attempts"] = 0
        out.append(r)
    return out

def _get(tid, st): return next((r for r in _rows(st) if r["id"] == tid), None)

def state_of(tid, st=None):
    """v12 V4: the engine's row of a ticket as (state, note), or None - a read-only reader for Strategy's settle."""
    r = _get(tid, st or store()); return (r["state"], str(r.get("note") or "")) if r else None

def _save(st, row, now, **ch):
    ch["updated"] = iso(now); row.update(ch)
    st.update(TAB, "id", row["id"], ch); return row

def _log(st, row, action, now, by="engine", proof="", note="", old=None, new=None):
    """One appended ledger row per event of a change. A row is never edited afterwards."""
    st.append(LOG, [{"ts": iso(now), "change_id": row["change_id"], "ticket_id": row["id"], "lever_class": row["lever_class"], "dept": row["dept"], "target": row["target"],
                     "action": action, "old": row["old"] if old is None else old, "new": row["new"] if new is None else new, "by": by, "proof": str(proof)[:500], "note": str(note)[:400]}])

def _same_failure(st, row, note):
    """MEND2 ruling h1 (his item 638: nothing piles up, the ledger included): the newest ledger row of this change is a "merge_failed" with these
    very words - the tick's pass then writes none again; a new reason (or any other row between) is written as before."""
    mine = [r for r in st.rows(LOG) if r.get("ticket_id") == row["id"] and r.get("change_id") == row["change_id"]]
    return bool(mine) and mine[-1].get("action") == "merge_failed" and str(mine[-1].get("note") or "") == str(note)[:400]

def _audit(st, row, outcome, note, now):
    try: st.append(AUDIT, [{"ts": iso(now), "kind": "lever", "run_id": row["change_id"] or row["id"], "dept": row["dept"], "trigger": f"lever {row['lever_class']}", "outcome": outcome, "note": f"{row['target']}: {note}"[:400]}])
    except Exception as e: log(f"org audit row not written: {scrub(e)[:100]}", "WARN")

def _cid(tid, attempt): return "LC-" + hashlib.sha1(f"{tid}|{attempt}".encode("utf-8")).hexdigest()[:10].upper()

def _days(row):
    d = _int("EXEC_VERIFY_DAYS", 2, 60)
    return min(120, d * (_int("EXEC_ARM_OUTPUTS", 1, 6) if row["lever_class"] == "C" else 1))

def _memo_move(fn, *a, **k):
    """A memo move that must not stop the engine (the ticket may be held by the Council or the owner by now, or closed by a person)."""
    try: return fn(*a, **k)
    except MemoError as e: log(f"execution engine: memo not moved: {e}", "WARN"); return None

def _born(t0, st, sessions=None):
    """Episode ids whose FIRST department run started at or after t0 - videos made wholly after a change - oldest first. (A setting or an experiment is
    never applied inside an episode run, so a run that starts in the very second of the change started after it.)"""
    first = {}
    for s in (st.rows(RUN.STAB) if sessions is None else sessions):
        ep = str(s.get("episode_id") or ""); t = parse_iso(s.get("started"))
        if ep and t and (ep not in first or t < first[ep]): first[ep] = t
    return [ep for ep, t in sorted(first.items(), key=lambda x: x[1]) if t >= t0]

def idle(st, now):
    """Is no video being made right now? A setting or an experiment changes only between videos: never under a script that is already written."""
    lim = min(48.0, max(1.0, S("ORG_RUN_STALE_H", float) or 6.0)) * 3600
    try: eps = st.rows("Episodes")
    except Exception: return True
    for e in eps:
        t = parse_iso(e.get("updated"))
        if str(e.get("status") or "") in MAKING and t and 0 <= (now - t).total_seconds() < lim: return False
    return True

# ------------------------------------------------------------------ V4c step 11: the size of a change, its case, its promise (item 158 (1)-(4))
CASE_FIELDS = ("number", "by", "evidence", "cost_inr", "test", "kill", "read_on")      # what a medium change's case holds (schemas.CASE)

def _money(v):
    try: return max(0.0, float(v))
    except (TypeError, ValueError): return 0.0

def _day(v):
    d = parse_iso(str(v or "").strip())
    if d is None:
        try: d = dt.datetime.fromisoformat(str(v).strip()[:10]).replace(tzinfo=dt.timezone.utc)
        except (TypeError, ValueError): return None
    return d

def _case(t, st=None):
    """The ticket memo's `case` object ({} when it has none)."""
    c = ((MEM.get(t["id"], st or store()) or {}).get("body") or {}).get("case")
    return c if isinstance(c, dict) else {}

def _case_missing(case):
    """The fields of a medium change's case that are absent or empty (a number that is neither a key of strategy.METRICS nor a check of the core is also missing)."""
    from whatifs import enforce as ENF
    from whatifs.org import strategy as STR
    case = case or {}; out = []
    for f in CASE_FIELDS:
        v = case.get(f)
        if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, (list, tuple)) and not [x for x in v if str(x).strip()]): out.append(f)
    if "number" not in out and str(case["number"]).strip() not in STR.METRICS and str(case["number"]).strip() not in ENF.core_checks(): out[0:0] = ["number (a key of strategy.METRICS or a contract check)"]
    if "read_on" not in out and _day(case["read_on"]) is None: out.append("read_on (a date)")
    return out

ALARM_FROM = ("D8", "D9", "D12")      # RUL-V4c2K R6: an alarm (urgency P0) is PROTECTED only from quality, the platform or reliability (registry.py D8, D9, D12) - never the sender's own word for its size

def _protected(t, m, st, target, old, new):
    """PROTECTED = a repair of a quality or policy failure and every alarm: never gated, its cost only logged."""
    if str(m.get("urgency") or "") == "P0" and str(t.get("from_dept") or m.get("from_dept") or "") in ALARM_FROM: return True                                                       # an alarm
    pm = (m.get("links") or {}).get("problem_memo")
    if pm and (MEM.get(pm, st) or {}).get("type") == "problem_memo": return True                              # it resolves a problem memo (of D8)
    ref = str(t.get("decision_ref") or "").strip()
    if ref and any(r.get("id") == ref and r.get("rule") == "WATCH" for r in st.rows("Decisions")): return True      # the watch (D9's platform flag among its rows)
    if target == "CONTRACT_OFF":                                                                              # a core check being RESTORED leaves the list of checks switched off
        from whatifs import enforce as ENF
        gone = {c.strip() for c in str(old or _cell(target)).split(",") if c.strip()} - {c.strip() for c in str(new or "").split(",") if c.strip()}
        if gone & ENF.core_checks(): return True
    return False

def _engine_own(t, st):
    """RUL-V4c2J R1: the ticket Strategy's engine wrote for its OWN Decisions row (strategy.decide / the trial writer: from D1, decision_ref = the row, the row's `ticket` = this ticket).
    Its case is that row (numbers, prediction, the owner's Undo); it is no department's request, so the sender's lever test does not size it."""
    ref = str(t.get("decision_ref") or "").strip()
    return bool(ref) and t.get("from_dept") == "D1" and any(r.get("id") == ref and r.get("ticket") == t["id"] and r.get("rule") not in ("WATCH", "PROMISE", "HAND", "RISK") for r in st.rows("Decisions"))

def size_of(t, st=None, m=None):
    """V4c step 11 (item 158 (2)): the size of a change, decided by code - the ticket's own word for its size is never read. `t` = the engine row of `_rows(st)`.
    PROTECTED (never gated) > LARGE (the registry already sends it to him) > SMALL (a lever of the sender's own, one step, no cost) > MEDIUM (everything else).
    `m` = the ticket memo when it is not stored yet (a dry run)."""
    from whatifs.org import strategy as STR
    st = st or store(); m = m if m is not None else (MEM.get(t["id"], st) or {}); body = m.get("body") or {}; cls = t["lever_class"]; target = str(t.get("target") or body.get("target") or "")
    case = body.get("case") if isinstance(body.get("case"), dict) else {}; cost = _money(case.get("cost_inr")); old = t.get("old") or ""; new = t.get("new") or body.get("value")
    if _protected(t, m, st, target, old, new): return "PROTECTED"
    sp = LV.LEVERS.get(target) if cls == "B" else None; cap = (REG.DEPTS.get(t["dept"]) or {}).get("cap_inr")
    if sp is not None and new not in (None, ""):
        nv, bad = LV._norm(sp, new)
        if not bad and LV._owner_reason(sp, target, old or _cell(target), nv): return "LARGE"
    if target in STR.OWNER_ONLY or (cap is not None and cost > cap): return "LARGE"
    if cls in ("B", "C") and not cost and _engine_own(t, st): return "SMALL"      # RUL-V4c2J R1: the engine's own decision - its case is its Decisions row; the class's plan still checks the lever at apply
    mine = False
    if cls == "B" and new not in (None, ""):
        try: mine = REG.may_change(t["from_dept"], target) and not LV.check(t["from_dept"], target, new)["why"]
        except Exception: mine = False
    if cls == "B" and mine and not cost: return "SMALL"
    return "MEDIUM"

def _over_cap(row, case):
    """RUL-V4c2K R2: the case states a cost above the executing department's cap_inr - the LARGE change no class plan sends to him by itself."""
    cap = (REG.DEPTS.get(row["dept"]) or {}).get("cap_inr")
    return cap is not None and _money((case or {}).get("cost_inr")) > cap

CASE_REFUSALS = ("a medium change needs its case", "a change above its department's cap needs its whole case")      # v12 B10 (RULING_B10D A4): the words of the INVEST gate's two refusals - the Council's kept branch asks this tuple, never its own copy

def _invest_screen(row, case, st, m=None):
    """v12 B10 K8b-1: the case half of V4c step 11 (item 158) as ONE function, asked by `_start` and by `dry_run` alike: (size, the refusal or '')."""
    size = size_of(row, st, m=m); missing = _case_missing(case); over = size == "LARGE" and _over_cap(row, case)
    if over and missing: return size, CASE_REFUSALS[1] + ": " + ", ".join(missing)
    if size == "MEDIUM" and missing: return size, CASE_REFUSALS[0] + ": " + ", ".join(missing)
    return size, ""

def _decision_of(tid, st):
    """The newest decision memo of C that cites the ticket (in memos_cited or tickets), or None."""
    ms = [m for m in MEM.find(st, live=False, type="decision_memo") if m.get("from_dept") == "C"
          and tid in [str(x) for x in ((m.get("body") or {}).get("memos_cited") or []) + ((m.get("body") or {}).get("tickets") or [])]]
    return max(ms, key=lambda m: str(m.get("created") or "")) if ms else None

def _month_price(row, t, case):
    """D11 PRICES BY CODE where code can: a class B lever that moves the month's estimate (a count governor.month_fit takes) states at least the month's difference."""
    from whatifs import governor as G
    key = row["target"]
    if row["lever_class"] != "B" or key not in ("STANDARD_MAX_LONG_PER_MONTH", "SHORTS_PER_MONTH"): return ""
    try:
        nl, ns, new = int(S("STANDARD_MAX_LONG_PER_MONTH", float)), int(S("SHORTS_PER_MONTH", float)), int(float(t["body"].get("value")))
        a = G.month_fit(nl, ns)["need_inr"]; b = G.month_fit(new if key == "STANDARD_MAX_LONG_PER_MONTH" else nl, new if key == "SHORTS_PER_MONTH" else ns)["need_inr"]
    except Exception as e: return f"{key}: D11 could not price the month with and without it ({type(e).__name__}: {scrub(e)[:120]}): a change that moves the month's estimate starts only when it is priced"      # CODEREVIEW_V4c2b_1 CR3: never priced = never a silent pass
    cost = _money(case.get("cost_inr"))
    if b - a > cost + 1e-9: return f"{key}: the month needs Rs {a:,.0f} now and Rs {b:,.0f} with it (a difference of Rs {b - a:,.0f}), and the case states a cost of Rs {cost:,.0f}: state at least the difference"
    return ""

def _promise_start(row, st, now):
    """At the start of a change: a protected repair's cost is logged; a medium change with its case writes down the number as it stands (Decisions, rule PROMISE, state open)."""
    try:
        size = size_of(row, st); case = _case(row, st)
        if size == "PROTECTED": _log(st, row, "protected", now, by=row["dept"], note=f"a protected repair, never gated; its cost Rs {_money(case.get('cost_inr')):,.0f} is logged, not judged")
        elif (size == "MEDIUM" or (size == "LARGE" and _over_cap(row, case))) and case and not _case_missing(case) and not any(r.get("id") == "PRM-" + row["id"] for r in st.rows("Decisions")):
            from whatifs.org import strategy as STR
            r = {c: "" for c in core.TABS["Decisions"]}
            r.update({"id": "PRM-" + row["id"], "ts": iso(now), "rule": "PROMISE", "key": str(case["number"]).strip(), "new": str(case["by"])[:200], "why": str(case["kill"])[:400], "ticket": row["id"],
                      "numbers": json.dumps({"dept": row["dept"], "ticket": row["id"], "read_on": str(case["read_on"]).strip()}), "state": "open", "told": iso(now), "briefed": iso(now),
                      "effect_before": json.dumps(STR.STR_METRIC(str(case["number"]).strip(), now))})
            st.append("Decisions", [r])
    except Exception as e:
        log(f"execution engine: promise of {row['id']} not written: {type(e).__name__}: {scrub(e)[:120]}", "WARN")
        try: _save(st, row, now, note=f"its promise was NOT written ({type(e).__name__}): its number will not be read on its date and no kill rule can undo it - send the case again"[:400])      # CODEREVIEW_V4c2b_1 CR4
        except Exception as e2: log(f"execution engine: ticket {row['id']}: the note of its missing promise was not written either: {type(e2).__name__}", "WARN")

def _read_promise(row, t, st, now):
    """On its reading date the engine reads the change's number again against the one it wrote down at the start. The kill rule is met when the number did not move up:
    the change is undone (`_rollback`) and the promise is marked missed; else kept. Returns the ticket's new state when it was undone, else ''."""
    if not S("INVEST_CASE_ON", bool): return ""
    pr = next((r for r in st.rows("Decisions") if r.get("id") == "PRM-" + row["id"] and r.get("state") == "open"), None)
    if pr is None: return ""
    info = _js(pr.get("numbers"), {}); due = _day(info.get("read_on")); before = _js(pr.get("effect_before"), None)
    if due is None or due > now or before is None: return ""
    from whatifs.org import strategy as STR
    seen = STR.STR_METRIC(str(pr.get("key") or ""), now)
    if seen is None: return ""                                       # not readable now: the promise stays open and is tried again on the next pass
    missed = float(seen) <= float(before)
    st.update("Decisions", "id", pr["id"], {"state": "missed" if missed else "kept", "effect_after": json.dumps(seen), "scored": iso(now)})
    if not missed: return ""
    return _rollback(row, t, f"the promise was missed: {pr['key']} was {before} and reads {seen} on {info.get('read_on')} (the kill rule: {str(pr.get('why') or '')[:200]})", st, now)

def _read_verified(st, now, rep):
    """A promise is read on its date even when the change was already verified (the engine's tick pass skips settled rows)."""
    if not S("INVEST_CASE_ON", bool): return
    ms = {m["id"]: m for m in MEM.rows(st)}
    for r in [r for r in _rows(st) if r["state"] == "verified"]:
        try: out = _read_promise(r, ms.get(r["id"]), st, now) if r["id"] in ms else ""
        except Exception as e: out = ""; log(f"execution engine: promise of {r['id']} not read: {type(e).__name__}: {scrub(e)[:120]}", "WARN")
        if out: rep["moved"][r["id"]] = f"verified -> {out}"

# ------------------------------------------------------------------ lever class A (knowledge) and D (prompt rule): a Palace item
def _old_item(old, st):
    """The item as it stands, in the form palace.add takes it back (so a changed text can be restored by rollback)."""
    try: body = str(PAL.body(old["id"], st).get("body") or old["summary"])
    except Exception: body = old["summary"]
    return {"id": old["id"], "kind": old["kind"], "title": old["title"], "summary": old["summary"], "body": body, "departments": old["departments"], "stages": old["stages"],
            "topic_tags": old["topic_tags"], "evidence": old["evidence"], "applied_in": old["applied_in"], "derived_from": old["derived_from"], "priority": old["priority"],
            "cost_note": old.get("cost_note", "")}

def _plan_knowledge(t, row, st, now):
    cls, dept, body = row["lever_class"], row["dept"], t["body"]
    m = re.match(r"^palace:(.+)$", str(body.get("target") or "").strip())
    if not m: raise Refused("the target of a knowledge or rule lever is 'palace:<item key or id>'")
    if t["from_dept"] != "C": raise Refused(f"knowledge is accepted by the Council (or the owner), not by {t['from_dept']}: send the Council a memo with the evidence")
    key = m.group(1).strip(); val = dict(body.get("value")) if isinstance(body.get("value"), dict) else {}
    start = "testing" if val.pop("as", "") == "test" else "accepted"
    content = {k: v for k, v in val.items() if k not in OP_WORDS}
    rs = PAL.rows(st); old = PAL.get(key, rs=rs) or PAL.get(PAL.item_id(key), rs=rs); iid = old["id"] if old else PAL.item_id(key); item = None
    if content:
        refs = list(dict.fromkeys([str(x) for x in (content.get("derived_from") or [])] + [t["id"]] + ([str(body["decision_ref"])] if body.get("decision_ref") else [])))
        item = dict(content, id=iid, derived_from=refs); item.setdefault("departments", [dept])
        clean, p = PAL.check(item, now)
        if p: raise Refused("the Palace refuses the item: " + "; ".join(p[:3]))
    elif old is None: raise Refused(f"there is no Palace item '{key}' to accept and the ticket carries none")
    else: clean = old
    if old is not None and PAL.aired(old) and item is not None and clean["content_hash"] != old["content_hash"]: raise Refused("a case that aired is the show's history: it is never changed by lever")
    if clean["owner_input"] or clean["kind"] == "owner_preference" or (old and old["owner_input"]): raise Refused("the owner's own words enter and change only through the Owner Office, never by lever")
    if val.get("revalidate"):                                          # v12 B6b step 9: a fact research confirmed - only its review date moves
        if old is None: raise Refused(f"there is no Palace item '{key}' to re-validate")
        if old["status"] not in PAL.SERVABLE + ("expired",): raise Refused(f"{iid} is {old['status']}: it cannot be re-validated")
        undo = [{"op": "review_by", "value": old["review_by"]}]          # review change 1: a rollback gives the old date back, never retires a fact confirmed true
        return {"target": f"palace:{iid}", "old": f"{old['status']} v{old['version']} review due {str(old['review_by'])[:10] or 'never'}", "new": old["content_hash"], "undo": undo, "item": None, "start": "", "revalidate": str(val.get("note") or f"re-validated by ticket {t['id']}")[:300], "need": "served"}
    sup = str(val.get("supersedes") or "").strip()
    if sup:                                                            # v12 B6b step 9: a fact research found changed - a new item replaces it
        so = PAL.get(sup, rs=rs)
        if so is None or so["status"] not in PAL.SERVABLE + ("expired",): raise Refused(f"'{sup}' is not an item a new one can replace")
        if so["owner_input"]: raise Refused("the owner's own words are replaced only through the Owner Office, never by lever")
        if old is not None: raise Refused("the replacement must be a new item (its key is already in the Palace)")
        if item is None: raise Refused("a replacement carries the new item")
    if cls == "D" and clean["kind"] not in RULE_KINDS: raise Refused(f"a prompt-rule lever carries a rule ({' / '.join(RULE_KINDS)}), not a {clean['kind']}: use lever class A")
    if cls == "A" and clean["kind"] in RULE_KINDS: raise Refused(f"a {clean['kind']} is a rule: use lever class D (a department's rulebook is bounded)")
    if "all" not in clean["departments"] and dept not in clean["departments"]: raise Refused(f"the item is not addressed to {dept}: no run of {dept} could ever prove it was used")
    if cls == "D":
        cap = _int("EXEC_RULES_PER_DEPT", 1, 40); live = [r for r in _rows(st) if r["lever_class"] == "D" and r["dept"] == dept and r["state"] in ("applied", "verified") and r["id"] != row["id"]]
        if len(live) >= cap: raise Refused(f"the rulebook of {dept} is full ({cap} rules made by ticket): retire or merge one first")
    undo = []
    if old is None: undo.append({"op": "retire", "id": iid})
    else:
        if item is not None and clean["content_hash"] != old["content_hash"]: undo.append({"op": "restore", "item": _old_item(old, st)})
        if old["status"] not in PAL.SERVABLE: undo.append({"op": "retire", "id": iid})
    return {"target": f"palace:{iid}", "old": f"{old['status']} v{old['version']}" if old else "", "new": clean["content_hash"], "undo": undo, "item": item,
            "need": "cited" if REG.prompted(dept) else "served", "start": start, "supersedes": so["id"] if sup else ""}          # v12 B6a: a department whose creative calls carry the playbook must cite the item

def _do_knowledge(row, op, st, now):
    iid = row["target"].split(":", 1)[1]
    if op.get("revalidate"): PAL.revalidate(iid, "council", op["revalidate"], st=st, now=now); return
    if op.get("supersedes"): PAL.supersede(op["supersedes"], op["item"], "council", f"replaced by ticket {row['id']}", st=st, now=now); return
    if op["item"] is not None: PAL.add(op["item"], "council", op.get("start") or "accepted", st=st, now=now)
    cur = PAL.get(iid, st)
    if cur["status"] == "retired": cur = PAL.transition(iid, "proposed", "council", f"brought back by ticket {row['id']}", st=st, now=now)
    if cur["status"] not in PAL.SERVABLE: PAL.transition(iid, "accepted", "council", f"accepted by ticket {row['id']}", st=st, now=now)

def _present_knowledge(row, st, now):
    """Read-back: the item is in the Palace as written, servable, and inside the playbook its department would be given right now."""
    iid = row["target"].split(":", 1)[1]; rs = PAL.rows(st); cur = PAL.get(iid, rs=rs)
    if cur is None: return False, f"{iid} is not in the Palace"
    if cur["content_hash"] != row["new"]: return False, f"{iid} does not hold the text of the ticket"
    if cur["status"] not in PAL.SERVABLE: return False, f"{iid} is {cur['status']}"
    if "review due" in row["old"] and PAL.overdue(cur, now): return False, f"{iid} is still past its review date"
    pb = PAL.playbook(row["dept"], rs=rs, record=False, now=now, st=st)
    if iid not in pb["items"]: return False, f"the playbook of {row['dept']} has no room for it ({pb['tokens']} of {pb['cap']} tokens used, {pb['left_out']} items left out)"
    return True, f"{iid} is {cur['status']} v{cur['version']} and inside the playbook of {row['dept']}"

def _books(st):
    """{playbook id: the 'item@version' references it served} - what every recorded playbook really contained."""
    return {str(r.get("playbook_id")): {str(x) for x in _js(r.get("item_ids"), [])} for r in st.rows(PAL.PTAB)}

def _verify_knowledge(row, st, now):
    iid = row["target"].split(":", 1)[1]; t0 = parse_iso(row["applied_at"]) or now; cur = PAL.get(iid, st)
    if cur is None or cur["status"] not in PAL.SERVABLE or cur["content_hash"] != row["new"]:
        return "gone", f"{iid} is {cur['status'] if cur else 'gone'}" + (" with another text" if cur and cur["content_hash"] != row["new"] else "") + ": it was withdrawn or replaced after the change"
    books = _books(st); n = 0; cite = row["need"] == "cited"; ref = f"{iid}@{cur['version']}"          # the version the ticket wrote, not an older text of the same item
    for s in st.rows(RUN.STAB):          # a later complete run: it began at or after the second of the change and is not the run that made the change
        if s.get("dept") != row["dept"] or s.get("status") != "ok" or s.get("id") == row["session"] or (parse_iso(s.get("started")) or t0) < t0 or RUN.verify(s): continue
        if cite and s.get("inject") != "prompt" and not _js(s.get("applied_items"), []): continue      # a run that cannot cite (no model prompt, no code citation) neither proves nor uses up the window
        served = ref in books.get(str(s.get("playbook_id")), ()); cited = iid in _js(s.get("applied_items"), [])
        if served and (cited or not cite):
            return "verified", (f"Sessions:{s['id']} ({row['dept']} {s.get('trigger')}) ran after the change with {ref} in its playbook {s.get('playbook_id')}"
                                + (" and cited it" if cited else " (handed over with the work order: this department's work puts no playbook into a model prompt yet)"))
        n += 1
    lim = _int("EXEC_VERIFY_RUNS", 1, 10)
    if n >= lim: return "rollback", f"{n} complete runs of {row['dept']} after the change and none was {'served and cited' if cite else 'served'} {ref}"
    return None

def _undo_knowledge(row, st, now):
    iid = row["target"].split(":", 1)[1]; did = []
    for u in row["undo"]:
        cur = PAL.get(iid, st)
        if cur is None: return "skipped", f"{iid} is gone"
        if u.get("op") == "restore":
            if cur["content_hash"] != row["new"]: return "skipped", f"{iid} was changed again after the ticket: left as it is"
            PAL.add(u["item"], "council", st=st, now=now); did.append("the earlier text is back")
        elif u.get("op") == "retire" and cur["status"] in PAL.SERVABLE:
            PAL.transition(iid, "retired", "council", f"rolled back: ticket {row['id']} was not verified", st=st, now=now); did.append("retired")
        elif u.get("op") == "review_by":
            PAL.unvalidate(iid, "council", u.get("value") or "", f"rolled back: ticket {row['id']} was not verified", st=st, now=now); did.append("its review date is back")
    return "done", f"{iid}: " + (", ".join(did) or "nothing had been changed")

# ------------------------------------------------------------------ lever class B (setting): a registered cell, between videos
def _plan_setting(t, row, st, now):
    key = str(t["body"].get("target") or "").strip(); c = LV.check(row["dept"], key, t["body"].get("value"))
    if c["why"]: raise Refused(c["why"])
    op = {"target": key, "old": c["old"], "new": c["new"], "undo": [{"op": "set", "key": key, "value": c["old"]}], "owner": c["owner"],
          "need": ",".join(LV.LEVERS[key]["checks"]) or "run"}
    if c["owner"] and LV.LEVERS[key]["owner"] == "always": op["ask"] = "always"      # FX-A (TESTGAP_MG_A F1): an "always" lever asks with its OWN why sentence (levers._owner_reason), which is no key of levers.ASK - its class is the list's "always" (locked_words); every other reason of a lever IS a key
    return op

def _cell(key): return str(core.settings(refresh=True).get(key, "")).strip()

def _do_setting(row, op, st, now): set_setting(row["target"], row["new"])

def _present_setting(row, st, now):
    cur = _cell(row["target"])
    return (True, f"{row['target']} reads {cur}") if LV.same(row["target"], cur, row["new"]) else (False, f"{row['target']} reads '{cur}', not '{row['new']}'")

def _verify_setting(row, st, now):
    key = row["target"]; t0 = parse_iso(row["applied_at"]) or now; cur = _cell(key)
    if not LV.same(key, cur, row["new"]): return "gone", f"{key} now holds '{cur}': it was changed by hand after the engine set '{row['new']}' (the owner's hand wins)"
    ses = st.rows(RUN.STAB); eps = _born(t0, st, ses); own = LV.LEVERS[key]["checks"]
    from whatifs import enforce as ENF      # v12 V4c step 7 (item 147): a video made after the change must pass the core checks its department owns too
    extra = tuple(sorted(ENF.core_checks(row["dept"]) - set(own))) if S("CORE_SCREEN_ON", bool) else ()
    checks = own + extra
    if checks:
        led = {}
        for r in st.rows("Feature_Ledger"):
            if r.get("episode_id") in eps and r.get("feature") in checks: led.setdefault(r["episode_id"], {})[r["feature"]] = r          # the latest row of a check wins
        for ep in eps:
            got = led.get(ep, {}); bad = next((f for f in checks if got.get(f, {}).get("status") in ("FAIL", "WAIVED")), None)
            if bad: return "rollback", f"{ep}, made after the change, failed {bad}: {str(got[bad].get('evidence'))[:160]}"
            if all(got.get(f, {}).get("status") == "PASS" for f in checks): return "verified", f"{ep} was made after the change and passed {', '.join(checks)} with {key} = {cur}"
        return None
    runs = [s for s in ses if s.get("dept") == row["dept"] and s.get("id") != row["session"] and (parse_iso(s.get("started")) or t0) >= t0 and (not s.get("episode_id") or s.get("episode_id") in eps)]
    bad = next((s for s in runs if s.get("status") in ("failed", "breach")), None)
    if bad: return "rollback", f"{row['dept']} {bad.get('trigger')} ({bad['id']}) ended {bad.get('status')} after the change: {str(bad.get('error'))[:140]}"
    ok = next((s for s in runs if s.get("status") == "ok" and not RUN.verify(s)), None)
    if ok: return "verified", f"Sessions:{ok['id']} ({row['dept']} {ok.get('trigger')}) finished a complete run after the change with {key} = {cur}"
    return None

def _undo_setting(row, st, now):
    """Compare and swap: the old value comes back only if the cell still holds what the engine wrote."""
    key = row["target"]; cur = _cell(key)
    if not LV.same(key, cur, row["new"]): return "skipped", f"{key} holds '{cur}', not the engine's '{row['new']}': left as it is"
    set_setting(key, row["old"]); back = _cell(key)
    return ("done", f"{key} is back at '{row['old']}'") if LV.same(key, back, row["old"]) else ("failed", f"{key} could not be set back to '{row['old']}': it reads '{back}'")

# ------------------------------------------------------------------ lever class C (experiment): a trial in the research rulebook (coin flip per video)
SLOTS_FULL = "trial slots are in use"      # RUL-GJ2 J11-1: the words of a refusal for room only - strategy files the candidate again
def _plan_arm(t, row, st, now):
    if str(t["body"].get("target") or "").strip() == "MODEL_ROUTES": return _plan_route(t, row, st, now)      # RULING_R5: a ladder change is an arm with a holdout
    from whatifs import playbook as PB
    from whatifs.org import learning as LRN
    m = re.match(r"^playbook:(\w+)$", str(t["body"].get("target") or "").strip())
    if not m or m.group(1) not in PB.DEPTS: raise Refused("the target of an experiment lever is 'playbook:<" + " | ".join(PB.DEPTS) + ">'")
    if not S("PLAYBOOK_ON", bool): raise Refused("the rulebook trials are switched off (PLAYBOOK_ON): an arm could never be assigned to a video")
    v = t["body"].get("value") if isinstance(t["body"].get("value"), dict) else {}; short = v.get("for") == "short"; have = [r for r in PB.rows() if PB.is_short(r) == short]
    if short and not (PB.short_on() and m.group(1) in PB.SHORT_DEPTS): raise Refused("the Shorts carry no trial of this rule: they are switched off (SHORT_TRIAL_ON), or it is no sentence for a Short's writer")      # LEARN D
    ok, bad = PB.vet([{"rule": v.get("rule"), "department": m.group(1), "metric": v.get("metric"), "source_url": v.get("source_url"), "evidence": v.get("evidence"), "why": v.get("why") or t["subject"]}], have, iso(now), own=tuple(LRN.NOTE_RULES.values()), counted=LRN.counted_sources(v, st))
    if not ok: raise Refused(f"the rulebook refuses the arm: {bad[0][1] if bad else 'it is not a rule'}")
    trials = [r for r in have if r.get("status") == "trial"]
    if PB.slots_full(short, have): raise Refused(f"all {1 if short else PB.MAX_TRIALS} {SLOTS_FULL} ({', '.join(str(r.get('rule_id')) for r in trials)}): an arm that cannot start cannot be verified")
    arm = dict(ok[0], status="trial", note=f"ticket {t['id']}: {ok[0].get('note', '')}"[:200], since=iso(now)); arm = PB.for_short(arm) if short else arm
    return {"target": f"playbook:{m.group(1)}", "old": "", "new": arm["rule_id"], "undo": [{"op": "retire_rule", "rule_id": arm["rule_id"]}], "arm": arm, "need": str(_int("EXEC_ARM_OUTPUTS", 1, 6))}

def _arm(rid):
    from whatifs import playbook as PB
    return next((r for r in PB.rows() if r.get("rule_id") == rid), None)

def _do_arm(row, op, st, now):
    if row.get("target") == "MODEL_ROUTES": return _do_route(row, op, st, now)
    from whatifs import playbook as PB
    if _arm(row["new"]) is None: st.append(PB.TAB, [op["arm"]])
    from whatifs.org import learning as LRN
    if LRN.on():
        try: LRN.file_arms(st, now)
        except Exception as e: log(f"exec: the trial {row['new']} was not filed on the docket: {scrub(e)[:160]}", "WARN")

def _present_arm(row, st, now):
    if row["target"] == "MODEL_ROUTES": return _present_route(row, st, now)
    r = _arm(row["new"])
    return (True, f"rulebook trial {row['new']} is {r.get('status')}") if r is not None and r.get("status") in ("trial", "active", "retired") else (False, f"rulebook trial {row['new']} is not in the rulebook")

def _verify_arm(row, st, now):
    if row["target"] == "MODEL_ROUTES": return _verify_route(row, st, now)
    rid = row["new"]; t0 = parse_iso(row["applied_at"]) or now; r = _arm(rid)
    if r is None: return "gone", f"trial {rid} was removed from the rulebook"
    if r.get("status") in ("active", "retired"): return "verified", f"trial {rid} was judged on its data: {r.get('status')} ({str(r.get('note'))[:120]})"
    need = max(1, int(float(row["need"] or 1)))
    if str(r.get("for") or "") == "short":                    # LEARN D: a rule for the Shorts is carried by the Shorts' own records
        from whatifs import playbook as PB
        have = [f"{s['id']}: {arm}" for s, arm in PB._carried(r, st) if (parse_iso(s.get("ts")) or t0) >= t0]
        return ("verified", f"{len(have)} Short(s) started after the change carry arm {rid} on their rows ({', '.join(have[:4])})") if len(have) >= need else None
    born = set(_born(t0, st)); have = []
    for f in st.rows("Video_Features"):
        arm = _js(f.get("arm"), {}); side = (arm.get("playbook") or {}).get(rid) if isinstance(arm, dict) and isinstance(arm.get("playbook"), dict) else None
        if f.get("format") == "long" and f.get("video_key") in born and side in ("on", "off"): have.append(f"{f.get('video_key')}: {side}")
    if len(have) >= need: return "verified", f"{len(have)} long video(s) made after the change carry arm {rid} in their features ({', '.join(have[:4])})"
    return None

def _undo_arm(row, st, now):
    if row["target"] == "MODEL_ROUTES": return _undo_route(row, st, now)
    from whatifs import playbook as PB
    r = _arm(row["new"])
    if r is None or r.get("status") not in ("trial", "queued"): return "skipped", f"trial {row['new']} is {r.get('status') if r else 'gone'}: left as it is"
    st.update(PB.TAB, "rule_id", row["new"], {"status": "retired", "note": f"rolled back by the Execution Engine (ticket {row['id']})"[:200]})
    return "done", f"trial {row['new']} was taken out of the rulebook"

# ------------------------------------------------------------------ lever class C on MODEL_ROUTES (RULING_R5): a judge one step down the Claude ladder, judged on a holdout
ROUTE_HOLDOUT_PAIRS = 10      # live code-planted pairs the case's exam never saw that a ladder arm is judged on before it is verified

def route_case(from_dept, value, st=None, now=None):
    """The case of a ladder change (an arm with a holdout): ONE judge role, ONE step down the Claude ladder, proposed by Finance (D11) or the Council, whose
    chain exam of this cadence scored within EXAM_SWAP_MARGIN of the present chain. QUALITY NEVER PAYS FOR A SAVING (K2). -> the case; else Refused."""
    from whatifs.org import finance as FIN, exam as EX
    from whatifs import models as M
    st = st or store(); now = now or now_utc()
    if from_dept not in ("D11", "C"): raise Refused(f"a ladder change is proposed by Finance (D11) or the Council, not by {from_dept}")
    if not isinstance(value, dict) or len(value) != 1: raise Refused("a ladder change carries ONE {role: chain}")
    role, cand = next(iter(value.items())); role, cand = str(role).strip(), str(cand).strip().lower()
    if role not in FIN.JUDGE_ROLES: raise Refused(f"QUALITY NEVER PAYS FOR A SAVING (K2): only a judge role ({', '.join(FIN.JUDGE_ROLES)}) moves down the ladder, not {role}")
    present = M.route(role)[0]
    if present not in FIN.CLAUDE_LADDER or cand not in FIN.CLAUDE_LADDER or FIN.CLAUDE_LADDER.index(cand) != FIN.CLAUDE_LADDER.index(present) + 1:
        raise Refused(f"{role} moves one step down the Claude ladder from {present}, not to {cand}")
    card = next((c for c, d in EX.CARDS.items() if d["judge"] == role), None)
    if card is None: raise Refused(f"{role} has no exam card: no holdout could judge it")
    since = iso(now - dt.timedelta(days=max(1, S("EXAM_EVERY_D", int))))
    base = next((r for r in reversed(EX._exams(card, st)) if not r.get("chain") and str(r.get("judge") or "").startswith(f"{role}:{present}:")), None)      # CR-R5 F4: the present chain's own exam
    res = next((r for r in reversed(EX._exams(card, st)) if r.get("chain") == cand and str(r.get("ts") or "") >= since), None)
    if base is None or res is None: raise Refused(f"no exam of {cand} against {present} on the {card} pairs in the last {S('EXAM_EVERY_D', int)} days: the arm has no case (the savings hunt runs it)")
    try: inside = float(res.get("score_code_pct")) >= float(base.get("score_code_pct")) - S("EXAM_SWAP_MARGIN", float)
    except (TypeError, ValueError): inside = False
    if not inside: raise Refused(f"{cand} scored {res.get('score_code_pct')} against {base.get('score_code_pct')} on {present}: outside EXAM_SWAP_MARGIN")
    return {"role": role, "chain": cand, "present": present, "card": card, "base_pct": float(base.get("score_code_pct")), "exam": str(res.get("id") or "")}

def _plan_route(t, row, st, now):
    """A ladder change is an arm with a holdout: the role's MODEL_ROUTES entry moves one step down; the holdout = the card's live pairs the case's exam never saw."""
    from whatifs import models as M
    c = route_case(t["from_dept"], t["body"].get("value"), st, now)
    return {"target": "MODEL_ROUTES", "old": json.dumps(M._json_setting("MODEL_ROUTES"), sort_keys=True), "new": json.dumps(c, sort_keys=True),
            "undo": [{"op": "route_back", "role": c["role"]}], "need": str(ROUTE_HOLDOUT_PAIRS)}

def _route_holdout(c, st, now):
    """RULING CR-R5 R1: the holdout of a ladder arm is planted BY CODE when the arm is applied - ROUTE_HOLDOUT_PAIRS new live pairs of the card from its source
    texts not yet used, outside GOLD_PAIRS_PER_CARD and the card's full gate (the daily seeding stops at both, so it would never plant one). Only the code
    planters run: no call, nothing spent; a text is used once, as in exam.seed. -> the ids of the live pairs planted."""
    from whatifs.org import exam as EX
    return EX.plant_holdout(c["card"], ROUTE_HOLDOUT_PAIRS, st, now)     # RUL-M3G: only exam.py names the Gold tab ([R1-c3])

def _do_route(row, op, st, now):
    from whatifs import models as M
    c = json.loads(row["new"]); cur = M._json_setting("MODEL_ROUTES")
    if str(cur.get(c["role"]) or "").strip().lower() == c["chain"]: return
    got = _route_holdout(c, st, now)                       # RULING CR-R5 R1: the holdout is planted by code before the route moves
    if len(got) < ROUTE_HOLDOUT_PAIRS: raise Refused(f"the {c['card']} card's source gave {len(got)} of {ROUTE_HOLDOUT_PAIRS} new code-planted holdout pairs: no holdout could judge {c['chain']}")
    set_setting("MODEL_ROUTES", json.dumps(dict(cur, **{c["role"]: c["chain"]}), sort_keys=True))

def _present_route(row, st, now):
    from whatifs import models as M
    c = json.loads(row["new"]); on = M.route(c["role"])[0]
    return (True, f"{c['role']} runs on {on}") if on == c["chain"] else (False, f"{c['role']} runs on {on}, not {c['chain']}")

def _route_saving(row, c, st, now):
    """The SAVING row of a verified ladder arm (finance.savings reads it as cheaper_model), measured from Cost_Log: the role's calls from the change to now priced at
    the role's own mean per call of the 28 days before it, less what they cost; the exam's own calls are not counted. Written once (id SAV-<ticket>).
    RULING CR-R5 R2: a number nobody measured is never written - no call before or after the change, or a cell that is no number -> the row is "unmeasured"
    with no saved_inr (finance.savings counts only "verified"); a measured rise is returned negative and no row is written (the arm is rolled back). -> (saved | None, why)."""
    from whatifs.org import finance as FIN
    sid = "SAV-" + row["id"]; old = next((r for r in st.rows("Decisions") if r.get("id") == sid), None)
    if old: n = _js(old.get("numbers"), {}); return (float(n["saved_inr"]) if old.get("state") == "verified" and "saved_inr" in n else None), "as written in " + sid
    t0 = parse_iso(row["applied_at"]) or now; a, b = iso(t0 - dt.timedelta(days=28)), iso(t0); ex = f"{FIN.WIDE_PREFIX}-exam-"
    mine = [r for r in st.rows("Cost_Log") if r.get("role") == c["role"] and r.get("basis") != "summary" and not str(r.get("episode_id") or "").startswith(ex)]
    before = [r for r in mine if a <= str(r.get("ts") or "") < b]; after = [r for r in mine if str(r.get("ts") or "") >= b]
    try: bi, ai = [float(r.get("inr")) for r in before], [float(r.get("inr")) for r in after]
    except (TypeError, ValueError): bi = ai = None
    why = ("no call of the role in the 28 days before the change" if not before else "no call of the role since the change" if not after
           else "a Cost_Log inr cell of the role is no number" if bi is None else "")
    per = sum(bi) / len(bi) if not why else 0.0; saved = round(per * len(ai) - sum(ai), 2) if not why else None
    if saved is not None and saved < 0: return saved, f"its {len(ai)} call(s) since the change cost Rs {-saved:,.2f} more than at the old mean per call"
    num = {"source": "finance", "calls_before": len(before), "calls_after": len(after), "from": b, "to": iso(now)}
    if saved is not None: num.update(saved_inr=saved, inr_per_call_before=round(per, 2), inr_after=round(sum(ai), 2))
    sav = {k: "" for k in core.TABS["Decisions"]}
    sav.update({"id": sid, "ts": iso(now), "rule": "SAVING", "key": c["role"], "old": c["present"], "new": c["chain"], "ticket": row["id"],
                "state": "verified" if saved is not None else "unmeasured",
                "why": (f"{c['role']} moved from {c['present']} to {c['chain']} inside EXAM_SWAP_MARGIN on its holdout pairs; measured over {len(after)} call(s) from {b} to {iso(now)}"
                        if saved is not None else f"{c['role']} moved from {c['present']} to {c['chain']} inside EXAM_SWAP_MARGIN; saving NOT measured: {why}")[:400],
                "numbers": json.dumps(num)})
    st.append("Decisions", [sav]); return saved, why or "measured"

def _verify_route(row, st, now):
    from whatifs.org import exam as EX
    from whatifs import models as M
    c = json.loads(row["new"]); t0 = str(row["applied_at"] or "")
    if M.route(c["role"])[0] != c["chain"]: return "gone", f"{c['role']} no longer runs on {c['chain']}: MODEL_ROUTES was changed by hand (the owner's hand wins)"
    seen = set(EX._j(next((r.get("by_pair") for r in EX._exams(c["card"], st) if r.get("id") == c["exam"]), "{}")))
    post = next((r for r in reversed(EX._exams(c["card"], st)) if not r.get("chain") and str(r.get("ts") or "") >= t0 and str(r.get("judge") or "").startswith(f"{c['role']}:{c['chain']}:")), None)
    if post is None: return ("rollback", f"no exam of the {c['card']} card under {c['chain']} ran by {str(row['verify_by'])[:10]}: the holdout was never read") if (parse_iso(row["verify_by"]) or now) < now else None
    got = EX._j(post.get("by_pair")); hold = [p["id"] for p in EX._live(c["card"], st) if p["id"] in got and p["id"] not in seen and p.get("planted_by") == "code"]
    if len(hold) < max(1, int(float(row["need"] or 1))): return None
    pct = round(100.0 * sum(1 for k in hold if got[k] == "both") / len(hold), 1)
    if pct < c["base_pct"] - S("EXAM_SWAP_MARGIN", float): return "rollback", f"{c['role']} on {c['chain']} scored {pct:g} on {len(hold)} holdout pairs against {c['base_pct']:g} on {c['present']}: outside the margin"
    saved, why = _route_saving(row, c, st, now)
    if saved is not None and saved < 0: return "rollback", f"{c['role']} on {c['chain']} held its holdout ({pct:g}) but {why}: a cheaper chain that costs more is no saving"
    return "verified", f"{c['role']} on {c['chain']} scored {pct:g} on {len(hold)} holdout pairs (base {c['base_pct']:g} on {c['present']}); " + (f"measured saving Rs {saved:,.0f}" if saved is not None else f"saving not measured: {why}")

def _undo_route(row, st, now):
    from whatifs import models as M
    c = json.loads(row["new"]); cur = M._json_setting("MODEL_ROUTES")
    if str(cur.get(c["role"]) or "").strip().lower() != c["chain"]: return "skipped", f"MODEL_ROUTES holds {cur.get(c['role']) or 'nothing'} for {c['role']}, not the engine's {c['chain']}: left as it is"
    back = {k: v for k, v in cur.items() if k != c["role"]}; prev = (json.loads(row["old"] or "{}") or {}).get(c["role"])
    if prev: back[c["role"]] = prev
    set_setting("MODEL_ROUTES", json.dumps(back, sort_keys=True))
    return ("done", f"{c['role']} is back on {M.route(c['role'])[0]}") if M.route(c["role"])[0] == c["present"] else ("failed", f"{c['role']} could not be set back to {c['present']}")

# ------------------------------------------------------------------ lever class E (code): a build request, the build workflow, checks, merge, checks again
def _spec_text(req, t):
    b = req["body"]
    return "\n".join([f"ORGANISATION BUILD REQUEST {req['id']} (ticket {t['id']}" + (f", decision {t['body'].get('decision_ref')}" if t["body"].get("decision_ref") else "") + ")",
                      "WHAT TO BUILD:", str(b["spec"]), "FILES IT MAY TOUCH: " + ", ".join(b["files"]), "TESTS TO ADD (each must fail without the change):"]
                     + [f"- {x}" for x in b["tests_to_add"]] + ["ACCEPTANCE: " + str(b["acceptance"]),
                      "Put new tests in NEW files named tests/test_*.py. Do not edit or delete an existing test: a change that needs that is read by the owner first."])

def _org_build_held(t, now):
    """v12 V4 (RR-36): an organisation build request refused while ORG_BUILDS_ON is FALSE - logged and told to the owner once (nothing lost: the spec stays on the ticket)."""
    log(f"execution engine: the build of ticket {t['id']} is refused - organisation builds are off until you switch them on (ORG_BUILDS_ON); their caps exist now", "WARN")
    try:
        from whatifs import notify as NT
        NT.send("org_build_held", f"The organisation asked for a code change: {str(t.get('subject') or '')[:160]}. Builds the organisation asks for stay off "
                f"until you switch them on (ORG_BUILDS_ON); their caps exist now: nothing was built and nothing was spent. The request is kept on ticket {t['id']}.",
                (), tier="week", default="nothing is built", expires_h=72, dedupe_key=f"org_build|{t['id']}")
    except Exception as e: log(f"execution engine: the refused build was not told: {scrub(e)[:120]}", "WARN")

def _week_of(ts):
    c = ts.isocalendar(); return (c[0], c[1])

def _builds_started(kind, week, skip, st):
    """v12 V4c step 17 (K2): the builds of this kind that were started in this ISO week, counted from the tickets and their requests (the ticket `skip` is the one being planned)."""
    n = 0
    for r in _rows(st):
        if r["lever_class"] != "E" or not r["request_id"] or r["id"] == skip: continue
        at = parse_iso(r["applied_at"])
        if at is None or _week_of(at) != week: continue
        q = MEM.get(r["request_id"], st)
        if q is not None and str((q.get("body") or {}).get("kind") or "") == kind: n += 1
    return n

def _plan_build(t, row, st, now):
    if row["dept"] != "D12": raise Refused("a code change is built by Operations: address a lever class E ticket to D12")
    if not S("BUILDS_ON", bool): raise Refused("builds are switched off (BUILDS_ON)")
    v = t["body"].get("value") if isinstance(t["body"].get("value"), dict) else {}
    req = {"type": "build_request", "from_dept": "D12", "to_depts": ["D12"], "subject": t["subject"], "links": {"ticket": t["id"]}, "dedupe_key": f"build|{t['id']}",
           "body": {"spec": v.get("spec"), "files": v.get("files"), "tests_to_add": v.get("tests_to_add"), "acceptance": v.get("acceptance") or t["body"].get("acceptance_test")},
           "done_when": "the pull request is merged and every check on the merge commit is green"}
    for k in ("kind", "max_turns", "max_minutes"):      # v12 V4c step 17: a build's own limits - in turns and minutes, never in rupees
        if v.get(k) is not None: req["body"][k] = v[k]
    c, p = SC.check_memo(req, now)
    if p: raise Refused("not a valid build request: " + "; ".join(p[:3]))
    if not S("ORG_BUILDS_ON", bool):
        _org_build_held(t, now); raise Refused("code changes the organisation asks for are off until you switch them on (ORG_BUILDS_ON); their caps exist now")
    if S("BUILD_CAPS_ON", bool):
        lim = req["body"]; caps = _js(S("BUILD_CAPS"), {}); kind = str(lim.get("kind") or "")
        miss = [k for k in ("kind", "max_turns", "max_minutes") if not lim.get(k)]
        if miss: raise Refused("a build the organisation asks for needs its " + ", ".join(miss) + " (BUILD_CAPS_ON)")
        if kind not in caps: raise Refused(f"a {kind} build has no row in BUILD_CAPS")
        over = [k for k in ("max_turns", "max_minutes") if int(lim[k]) > int(caps[kind][k])]
        if over: raise Refused(f"a {kind} build may not ask for more than its cap: " + ", ".join(f"{k} {lim[k]} is above {caps[kind][k]}" for k in over))
        started = _builds_started(kind, _week_of(now), t["id"], st)
        if started >= int(caps[kind]["a_week"]): raise Refused(f"the organisation has already started {started} {kind} build(s) this week")
    return {"target": str(t["body"].get("target") or "code")[:200], "old": "", "new": "", "undo": [{"op": "revert_build"}], "request": req, "need": "merge"}

def _dispatch(row, req, t, why, st, now):
    from whatifs import builds as BLD
    text = _spec_text(req, t) + (f"\n\nTHE PREVIOUS ATTEMPT FAILED: {why}" if why else "")
    lim = {k: req["body"][k] for k in ("max_turns", "max_minutes") if req["body"].get(k)}      # v12 V4c step 17: the limits reach the runner; sent only when set
    if why and S("BUILD_CAPS_ON", bool):      # v12 V4c step 17: a retry is sent inside its kind's cap as it is NOW (a tightening since the first run binds the retry too)
        cap = _js(S("BUILD_CAPS"), {}).get(str(req["body"].get("kind") or "")) or {}; lim = {k: min(int(v), int(cap.get(k) or v)) for k, v in lim.items()}
    if not BLD.request_build(text, "repair" if why else "feature", request=req["id"], **lim): raise RuntimeError("the build workflow could not be started")

def _do_build(row, op, st, now):
    req = MEM.write(op["request"], st, now); row["request_id"] = req["id"]
    st.update(TAB, "id", row["id"], {"request_id": req["id"]})
    _dispatch(row, req, MEM.get(row["id"], st), "", st, now)

def _present_build(row, st, now): return bool(row["request_id"]), f"build request {row['request_id'] or '(none)'} was sent to the build workflow"

def _log_used(st, row, minutes, stopped, now):
    """v12 V4c step 17: one ledger row "build_used" {kind, minutes, stopped} on the ticket - never a Cost_Log row."""
    q = MEM.get(row["request_id"], st); kind = str(((q or {}).get("body") or {}).get("kind") or "")
    stop = str(stopped).strip().lower() in ("1", "true", "yes")
    _log(st, row, "build_used", now, by="build", proof=json.dumps({"kind": kind, "minutes": float(minutes), "stopped": stop}, sort_keys=True),
         note=f"the run used {float(minutes):g} minute(s)" + ("; a limit stopped it" if stop else ""))

def build_used(request, minutes, stopped="", st=None, now=None):
    """v12 V4c step 17: called by the build workflow when a run ended WITHOUT a pull request (a limit stopped it, or it failed): what it used is kept all the same; no state moves (the wait for its pull request decides the retry)."""
    st = st or store(); now = now or now_utc()
    row = next((r for r in _rows(st) if r["request_id"] == str(request or "").strip() and r["state"] == "dispatched"), None)
    if row is None or not on() or not str(minutes).strip(): return False
    _log_used(st, row, minutes, stopped, now); return True

def build_opened(request, pr, branch="", st=None, now=None, minutes=None, stopped=None):
    """Called by the build workflow once the pull request of an organisation build exists. True = the engine owns this pull request from here."""
    st = st or store(); now = now or now_utc()
    row = next((r for r in _rows(st) if r["request_id"] == str(request or "").strip() and r["state"] == "dispatched"), None)
    if row is None or not on(): return False
    _save(st, row, now, state="pr_open", pr=str(pr)); _log(st, row, "pr_open", now, by="build", note=f"pull request #{pr} {branch}".strip())
    if minutes is not None: _log_used(st, row, minutes, stopped, now)      # v12 V4c step 17: what the run used is kept on the ticket's own ledger, in minutes - NO Cost_Log row (no rupee was paid for it)
    return True

def _retry_build(row, m, why, st, now):
    from whatifs import builds as BLD
    if row["attempts"] > _int("EXEC_BUILD_RETRIES", 0, 4): return "fail", f"{why}; {row['attempts']} builds were tried"
    if row["pr"]: BLD.close_pr(row["pr"])
    req = MEM.get(row["request_id"], st)
    if req is None or req["status"] in SC.TERMINAL: return "fail", f"{why}; its build request is closed"
    _dispatch(row, req, m, why, st, now)
    _save(st, row, now, state="dispatched", pr="", owner_action="", attempts=row["attempts"] + 1, applied_at=iso(now)); _log(st, row, "retry", now, note=why)
    return None

def _tighten_caps(row, kind, st, now):
    """v12 V4c step 17: one class B ticket from D11 that lowers `kind`'s turns and minutes by a quarter; the ledger row that follows restarts the count of that kind."""
    caps = _js(S("BUILD_CAPS"), {})
    if kind not in caps: return
    if any(m["type"] == "ticket" and (m.get("body") or {}).get("target") == "BUILD_CAPS" and m.get("status") != "resolved" for m in MEM.rows(st)):      # v12 V4c step 17: one BUILD_CAPS ticket at a time - the next is written from the cell once the earlier one is done (an older snapshot would move another kind back up)
        log(f"execution engine: the caps of {kind} builds wait for the open BUILD_CAPS ticket", "WARN"); return
    n = sum(1 for r in st.rows(LOG) if r.get("action") == "build_tightened" and (_js(r.get("proof"), {}) or {}).get("kind") == kind)
    new = json.loads(json.dumps(caps)); new[kind]["max_turns"] = max(1, int(int(caps[kind]["max_turns"]) * 3 / 4)); new[kind]["max_minutes"] = max(1, int(int(caps[kind]["max_minutes"]) * 3 / 4))
    memo = {"type": "ticket", "from_dept": "D11", "to_depts": ["D11"], "subject": f"Finance: lower the caps of {kind} builds by a quarter: two were stopped by a limit"[:200],
            "body": {"lever_class": "B", "target": "BUILD_CAPS", "value": json.dumps(new, sort_keys=True), "acceptance_test": f"the {kind} row of BUILD_CAPS holds a quarter less turns and minutes",
                     "rollback": "BUILD_CAPS back to its earlier value"}, "dedupe_key": f"build_caps|{kind}|{n}", "done_when": "the engine verified BUILD_CAPS or took it back"}
    try: tk = MEM.write(memo, st, now)
    except (MemoError, ValueError) as e: log(f"execution engine: the caps of {kind} builds were not tightened: {scrub(e)[:160]}", "WARN"); return
    _log(st, row, "build_tightened", now, by="D11", proof=json.dumps({"kind": kind, "ticket": tk["id"]}, sort_keys=True), note=f"two {kind} builds were stopped by a limit: ticket {tk['id']} lowers their turns and minutes by a quarter")

def _verify_build(row, st, now, m=None):
    from whatifs import builds as BLD
    t0 = parse_iso(row["applied_at"]) or now; wait = _int("EXEC_BUILD_WAIT_H", 1, 48) * 3600
    if S("BUILD_CAPS_ON", bool) and row["state"] in ("dispatched", "pr_open"):      # v12 V4c step 17 (K3): two builds of a kind stopped by a limit -> one ticket of D11 lowers that kind's turns and minutes by a quarter
        try:
            q = MEM.get(row["request_id"], st); kind = str(((q or {}).get("body") or {}).get("kind") or ""); stopped = []
            for r in st.rows(LOG):
                pf = _js(r.get("proof"), {}) if r.get("action") in ("build_used", "build_tightened") else {}
                if not isinstance(pf, dict) or pf.get("kind") != kind: continue
                if r["action"] == "build_tightened": stopped = []
                elif pf.get("stopped"): stopped.append(r)
            if len(stopped) >= 2:
                _tighten_caps(row, kind, st, now)
        except Exception as e: log(f"execution engine: the over-runs of build ticket {row['id']} were not counted: {type(e).__name__}: {scrub(e)[:120]}", "WARN")      # v12 V4c step 17: a side count never stops the build's own follow-up
    if row["state"] == "dispatched":
        return _retry_build(row, m, f"no pull request was opened within {wait // 3600} hours", st, now) if (now - t0).total_seconds() > wait else None
    try: ps = BLD.pr_state(row["pr"]) if row["state"] == "pr_open" else {}      # merged: the merge commit's checks decide below (no read of the pull request)
    except Exception as e:                                                      # JOINB J8 (TO-b): an unread pull request is no evidence - the ticket waits, and on its
        log(f"execution engine: pull request #{row['pr']} of ticket {row['id']} could not be read ({scrub(e)[:120]}); without an answer the ticket ends on {str(row.get('verify_by') or '')[:10]}", "WARN")
        return None                                                             # verify_by day _judge ends it ("no evidence within N days") - never open for ever
    if row["state"] == "pr_open":
        if ps.get("merged"):
            _save(st, row, now, state="merged", new=str(ps.get("merge_sha") or ps.get("head") or "")); _log(st, row, "merged", now, by="owner" if row["owner_action"] else "engine", note=f"pull request #{row['pr']}")
            BLD.dispatch("checks.yml", {}, ref="main"); return None
        if ps.get("state") == "closed": return "fail", f"pull request #{row['pr']} was closed without a merge"
        if ps.get("checks") == "red": return _retry_build(row, m, f"the checks of pull request #{row['pr']} are red", st, now)
        if ps.get("checks") != "green" or row["owner_action"]: return None
        inside, why = LV.merge_scope(BLD.pr_files(row["pr"]), core_green=ps.get("checks") == "green")      # v12 V4c step 7: the state of the pull request head's Checks run (the one read above; unreadable = not green)
        if inside:
            ok, msg = BLD.merge_pr(row["pr"], f"organisation build inside the automatic scope (ticket {row['id']})")
            if ok or not _same_failure(st, row, msg): _log(st, row, "auto_merge" if ok else "merge_failed", now, note=msg)      # MEND2 ruling h1 (item 638): a refused merge is a new row only when its reason changes
            return None
        aid = BLD.build_ready(row["pr"], "feature", note="It needs your Merge because " + "; ".join(why[:2]) + ".")
        _save(st, row, now, owner_action=str(aid)); _log(st, row, "owner_asked", now, note="; ".join(why)[:400])
        _memo_move(MEM.note_owner_told, row["id"], aid, st, now)
        return None
    try: cs = BLD.commit_state(row["new"])                                  # merged: the checks on the merge commit decide
    except Exception as e: log(f"execution engine: the checks of merge commit {str(row['new'])[:10]} could not be read ({scrub(e)[:120]})", "WARN"); return None      # JOINB J8 (TO-b): as above
    if cs == "green": return "verified", f"pull request #{row['pr']} is merged and every check on the merge commit {row['new'][:10]} is green"
    if cs == "red": return "rollback", f"the checks on the merge commit {row['new'][:10]} of pull request #{row['pr']} are red"
    return None

def _undo_build(row, st, now):
    """Merged code cannot be taken back by the engine alone: a revert is built and the owner merges it."""
    from whatifs import builds as BLD
    if row["state"] != "merged":
        if row["pr"]: BLD.close_pr(row["pr"])
        return "done", f"pull request #{row['pr'] or '-'} was closed unmerged"
    ok = BLD.request_build(f"Revert the merge commit {row['new']} of pull request #{row['pr']} with git revert and nothing else: its checks are red on main.", "repair")
    return "failed", ("a revert was sent to the build workflow and waits for your Merge" if ok else "the revert could NOT be sent to the build workflow") + f" (pull request #{row['pr']} is still in main)"

_CLASS = {"A": (_plan_knowledge, _do_knowledge, _present_knowledge, _verify_knowledge, _undo_knowledge),
          "D": (_plan_knowledge, _do_knowledge, _present_knowledge, _verify_knowledge, _undo_knowledge),
          "B": (_plan_setting, _do_setting, _present_setting, _verify_setting, _undo_setting),
          "C": (_plan_arm, _do_arm, _present_arm, _verify_arm, _undo_arm),
          "E": (_plan_build, _do_build, _present_build, _verify_build, _undo_build)}

# ------------------------------------------------------------------ the life of a ticket inside the engine
def _row_of(ticket, now, brief=None):
    """The engine's row of a new ticket (ONE builder: `apply` stores it, `dry_run` only plans on it)."""
    b = ticket["body"]
    return {"id": ticket["id"], "created": iso(now), "updated": iso(now), "from_dept": ticket["from_dept"], "dept": (ticket["to_depts"] or [""])[0], "lever_class": str(b.get("lever_class") or ""),
               "target": str(b.get("target") or "")[:200], "state": "queued", "change_id": "", "old": "", "new": "", "undo": [], "applied_at": "", "verify_by": "", "need": "", "proof": "",
               "attempts": 0, "approved": "", "owner_action": "", "decision_ref": str(b.get("decision_ref") or ""), "request_id": "", "pr": "", "note": "",
               "session": str(getattr(brief, "session_id", "") or "")}          # the run that hands the ticket over: it began before the change and can never be its proof

def apply(ticket, brief=None, st=None, now=None):
    """The EXECUTE step of a department run hands every open ticket of that department to this function. A new ticket gets its row and is started;
    a ticket that is waiting for a free moment is tried again; a ticket whose change is under way belongs to the tick pass. Returns the state."""
    st = st or store(); now = now or now_utc(); row = _get(ticket["id"], st)
    if row is None:
        if str((ticket.get("body") or {}).get("lever_class") or "") == "E" and not S("ORG_BUILDS_ON", bool):      # v12 B10 K8-R2: organisation builds are off - the build is planned and written down, never started
            return dry_record(ticket, st, now)
        row = _row_of(ticket, now, brief)
        if not row["decision_ref"] and row["dept"]:      # RULINGS_U3ae R1 (V4c step 9 item 5): a ticket of the department the line's live memo asks is a change the line asked for
            from whatifs.org import risk as RISK
            row["decision_ref"] = RISK.dept_line_ref_for(row["dept"], str(ticket.get("created") or ""), st)
        st.append(TAB, [row])
    elif row["state"] != "queued": return row["state"]
    return _start(row, ticket, st, now, episode=str(getattr(brief, "episode", "") or ""))

def dry_run(ticket, st=None, now=None):
    """v12 B6b: would the engine start this ticket? ('', the plan) when its planner accepts it, (the refusal in words, None) when not. Nothing is
    written and nothing is changed. The Council asks this of every option BEFORE anyone judges it: a decision is only ever made of changes the
    engine can make. The ticket handed in needs only id, from_dept, to_depts, subject and body."""
    st = st or store(); now = now or now_utc()
    row = _row_of(ticket, now); cls = row["lever_class"]
    if cls not in _CLASS: return f"unknown lever class '{cls}'", None
    if cls == "E": return "a code change is not the Council's to order: organisation builds have their own switch and caps (ORG_BUILDS_ON)", None
    if S("CORE_SCREEN_ON", bool):
        msg = _core_screen(row, ticket)[1]
        if msg: return msg, None                       # v12 B10 K8-R2: the Council is refused what the engine would refuse
    if S("INVEST_CASE_ON", bool):                      # v12 B10 K8b-1: the Council is refused what the INVEST gate would refuse (the ticket is not stored yet: its body is read)
        b = ticket.get("body") or {}; case = b.get("case") if isinstance(b.get("case"), dict) else {}
        msg = _invest_screen(row, case, st, m=ticket)[1]
        if msg: return msg, None
    try: return "", _CLASS[cls][0](ticket, row, st, now)
    except (Refused, PalaceError, MemoError) as e: return str(e), None

def dry_record(ticket, st=None, now=None):
    """v12 B10 K8-R2: the DRY RUN of a code change as ONE row of Tickets (state 'dry': closed, changed nothing). Class E only. It does not call `dry_run` (that refuses E in the
    Council's words); the ticket's memo is closed with the dry words, and the owner is told once that the build was asked for and kept (`_org_build_held`). Nothing else is written."""
    st = st or store(); now = now or now_utc(); row = _row_of(ticket, now)
    if row["lever_class"] != "E": raise ValueError(f"dry_record takes a lever class E ticket, not '{row['lever_class']}'")
    if _get(row["id"], st) is not None: return _get(row["id"], st)["state"]
    row.update(state="dry", note=("a code change, written down and not started: organisation builds are off (ORG_BUILDS_ON) - " + str(ticket.get("subject") or "")[:200])[:400]); st.append(TAB, [row])
    _memo_move(MEM.reject, row["id"], "D12", "a dry run: written down, nothing changed - organisation builds are off (ORG_BUILDS_ON)", st, now)
    _org_build_held(ticket, now)
    return "dry"

def _refuse(row, t, why, st, now, by=None):
    _save(st, row, now, state="refused", note=str(why)[:400]); _log(st, row, "refused", now, by=by or row["dept"], note=why); _audit(st, row, "refused", why, now)
    _memo_move(MEM.reject, row["id"], by or row["dept"], f"refused by the Execution Engine: {why}"[:300], st, now)
    return "refused"

def _wait(row, t, why, st, now):
    """Not yet: the reason is written once (not once per tick) and the ticket is marked as taken up, so only its resolve clock keeps running."""
    if row["note"] != why: _save(st, row, now, state="queued", note=why[:400]); _log(st, row, "queued", now, note=why)
    if t and t["status"] in ("open", "acknowledged") and t["level"] == 0: _memo_move(MEM.start, row["id"], row["dept"], f"with the Execution Engine: {why}"[:200], st, now)
    return "queued"

def _core_checks_of(row, t):
    """v12 V4c step 7 (item 147): the contract checks the ticket's target touches - a setting: its lever's own checks; any other class: the checks of the CORE rows with `measures` that its department is served."""
    from whatifs import enforce as ENF
    key = str(t["body"].get("target") or "").strip()
    if row["lever_class"] == "B" and key in LV.LEVERS: return tuple(LV.LEVERS[key]["checks"])
    return tuple(sorted({c for r in ENF.CORE if row["dept"] in r["depts"] and r["measures"] for c in r["checks"]}))

def _core_screen(row, t):
    """v12 B10 K8-R2: the core screen of V4c step 7 item 4 as ONE function, asked by `_start` and by `dry_run` alike: (core_rows, the refusal or '')."""
    from whatifs import enforce as ENF
    own = _core_checks_of(row, t); core_rows = sorted({r["id"] for r in ENF.CORE if set(r["checks"]) & set(own)})      # RULINGS_V4c2 R8: EVERY row
    pm = (t.get("links") or {}).get("problem_memo"); resolves = bool(pm) and (MEM.get(pm) or {}).get("type") == "problem_memo"      # RULINGS_U3m C6
    if not (core_rows and row["lever_class"] in ("A", "B", "D") and not resolves): return core_rows, ""      # until step 11's size_of is typed: a ticket that names a REAL problem memo is the protected one
    msg = f"it touches a pinned measure ({core_rows[0]}): send it as an experiment with a holdout (lever class C)"
    if row["lever_class"] == "A": msg += " - a knowledge item cannot be an experiment: it starts when it resolves a problem memo"      # RULINGS_U3m C7
    return core_rows, msg

_FIN_REF = re.compile(r"^(?:HUNT-(?P<card>.+)-(?P<hm>\d{6})|VALUE-(?P<cell>.+)-(?P<vm>\d{6}))$")


def _finance_ref(row, ref, st):
    """RUL-MU2r1 G5: True only when `ref` is a record Finance itself wrote and can read back - the stored D11 ticket memo of this row, whose decision_ref is `ref`
    and whose dedupe_key is the one finance.hunt (HUNT-<card>-<yyyymm>) or finance.halve (VALUE-<cell>-<yyyymm>) builds from that ref. Never a bare prefix pass."""
    m = _FIN_REF.match(ref)
    if not m or str(row.get("from_dept") or "") != "D11": return False
    key = f"hunt|judge|{m['card']}|{m['hm'][:4]}-{m['hm'][4:]}" if m["card"] else f"value|{m['cell']}|{m['vm']}"
    t = MEM.get(str(row.get("id") or ""), st)
    if t is None or str(t.get("type") or "") != "ticket" or str(t.get("from_dept") or "") != "D11": return False
    k = str(t.get("dedupe_key") or "")
    return str((t.get("body") or {}).get("decision_ref") or "") == ref and (k == key or k.startswith(key + "#"))


def _council_gate(row, st):
    """v12 B6b: a ticket of a Council decision above the Council's own limit waits for the owner (its decision memo says so: owner_approval); a trial
    Strategy starts from a candidate filed above that limit waits the same way (the arm book's row says so: RULINGS_U2d 2)."""
    from whatifs.org import strategy as STR
    ref = str(row.get("decision_ref") or ""); d = MEM.get(ref, st) if ref else None
    if ref and (d is None or str(d.get("type") or "") != "decision_memo") and not any(str(r.get("id") or "") == ref for r in st.rows(STR.TAB)) and not _finance_ref(row, ref, st): return f"the decision {ref[:40]} of this ticket cannot be read: the change waits for his OK"          # RULINGS_U3d 1 + RULINGS_U3j 5a: only a stored DECISION memo or a Strategy decision, else fail closed
    if d is not None and d["type"] == "decision_memo" and d["from_dept"] == "C" and d["body"].get("owner_approval") is True:
        return str((d["links"] or {}).get("owner_why") or "the Council's decision is above its own limit")
    c = next((r for r in st.rows(STR.CAND) if str(r.get("ticket") or "") == row["id"]), None)
    if c is None: return ""
    how = _js(c.get("how"), None)
    if not isinstance(how, dict): return "the arm book's record of this trial cannot be read"
    return str(how.get("owner") or "")[:400]


def _start(row, t, st, now, episode=""):
    cls = row["lever_class"]
    if cls not in _CLASS: return _refuse(row, t, f"unknown lever class '{cls}'", st, now)
    if S("CORE_SCREEN_ON", bool):                      # V4c step 7 item 4: a decision lists the pinned rows it touches; a change on a pinned measure must be an experiment
        core_rows, msg = _core_screen(row, t); _save(st, row, now, core_rows=core_rows)
        if msg: return _refuse(row, t, msg, st, now)
    if row.get("decision_ref"):                        # V4c step 9 (item 139): a change the department line asked for - ONE unverified change a department
        from whatifs.org import risk as RISK
        if RISK.is_dept_line_ref(row["decision_ref"], st):
            busy = next((r for r in _rows(st) if r["dept"] == row["dept"] and r["state"] in FLYING and r["id"] != row["id"] and RISK.is_dept_line_ref(r.get("decision_ref"), st)), None)
            if busy: return _wait(row, t, f"waits until change {busy['change_id']} ({busy['target']}) of {row['dept']} is verified: the department line allows one unverified change a department", st, now)
    if S("INVEST_CASE_ON", bool):                      # V4c step 11 (item 158 (1)-(4)): the size is code's; a medium change carries its case and starts on C's word (RUL-U3af 1: one parser, STR.verdict)
        from whatifs.org import strategy as STR
        case = _case(row, st); size, msg = _invest_screen(row, case, st); over = size == "LARGE" and _over_cap(row, case)      # RUL-V4c2K R2: a cost above the department's cap passes the whole medium gate, then goes to him
        if msg: return _refuse(row, t, msg, st, now)
        if size == "MEDIUM" or over:
            dm = _decision_of(row["id"], st); verdict = STR.verdict((dm or {}).get("body")); acc = STR.promise(row["dept"], now, st)
            if dm is None: return _wait(row, t, "a medium change starts only when a decision of C that says DO or TEST FIRST cites it: none does yet", st, now)      # RUL-V4c2J R4: undecided waits - before the promise gate, so C can still say TEST FIRST
            if acc is not None and acc < S("PROMISE_MIN_PCT", float) and verdict != "TEST FIRST":
                return _refuse(row, t, f"{row['dept']} kept {acc:g}% of its newest read promises, under {S('PROMISE_MIN_PCT', float):g}%: its medium changes may start only as TEST FIRST", st, now)
            if verdict not in ("DO", "TEST FIRST"):
                return _refuse(row, t, f"a medium change starts only on a decision of C that says DO or TEST FIRST (the decision says {verdict or 'neither'})", st, now)
            if verdict == "TEST FIRST" and cls != "C": return _refuse(row, t, "TEST FIRST is a test: send it as an experiment with a holdout (lever class C)", st, now)
            priced = _month_price(row, t, case)
            if priced: return _refuse(row, t, priced, st, now)
    if row["attempts"] > _int("EXEC_BUILD_RETRIES", 0, 4): return _fail(row, t, f"an interrupted apply was tried {row['attempts']} times", st, now)
    plan, do, present, _v, undo = _CLASS[cls]
    try: op = plan(t, row, st, now)
    except (Refused, PalaceError, MemoError) as e: return _refuse(row, t, str(e), st, now)
    if not op.get("owner"):
        op["owner"] = _council_gate(row, st)
        if "own limit" in op["owner"]: op["ask"] = LV.COST      # FX-A + FX-A2 (CR_MG_A F1, RVD_A 1): only the Council's cost sentence is a cost ask (council._owner_gate "... above the Council's own limit"; the fallback of _council_gate "... above its own limit"); a record that cannot be read and any other sentence stay untagged = still asked, still a loud closed-list WARN
    if op.get("owner") and not row["approved"]: return _ask_owner(row, t, op, st, now)
    if not row["approved"] and S("INVEST_CASE_ON", bool) and _over_cap(row, _case(row, st)) and size_of(row, st) == "LARGE":      # RUL-V4c2K R2: LARGE = what the registry sends to him
        cap = (REG.DEPTS.get(row["dept"]) or {}).get("cap_inr"); return _ask_owner(row, t, dict(op, ask=LV.COST, owner=f"its case states a cost of Rs {_money(_case(row, st).get('cost_inr')):,.0f}, above the cap of Rs {cap:,.0f} of {row['dept']}"), st, now)
    if cls in ("B", "C"):
        if episode or not idle(st, now): return _wait(row, t, "a setting or an experiment changes between videos, never while one is being made", st, now)
        busy = next((r for r in _rows(st) if r["dept"] == row["dept"] and r["lever_class"] in ("B", "C") and r["state"] in ("intent", "applied") and r["id"] != row["id"]), None)
        if busy: return _wait(row, t, f"waits until change {busy['change_id']} ({busy['target']}) of {row['dept']} is verified: one unverified change per department", st, now)
    n = row["attempts"] + 1
    _save(st, row, now, state="intent", change_id=_cid(row["id"], n), target=op["target"], old=op["old"], new=op["new"], undo=op["undo"], need=op["need"], attempts=n, note="")
    _log(st, row, "intent", now, by=row["dept"], note=f"asked by {t['from_dept']}: {t['subject']}")
    try:
        do(row, op, st, now); ok, seen = present(row, st, now)
    except (Refused, PalaceError, MemoError) as e: ok, seen = False, str(e)
    except Exception as e:                                         # a store or network error in the middle: the row stays 'intent' and the tick pass settles it
        log(f"execution engine: apply of {row['id']} interrupted: {type(e).__name__}: {scrub(e)[:160]}", "WARN"); return "intent"
    if not ok:
        try: res, note = undo(row, st, now)
        except Exception as e: res, note = "failed", f"{type(e).__name__}: {scrub(e)[:160]}"
        if res == "failed": return _fail(row, t, f"the change did not read back ({seen}) and could not be undone: {note}", st, now)
        return _refuse(row, t, f"the change did not take: {seen}", st, now)
    return _applied(row, t, seen, st, now)

def _applied(row, t, seen, st, now):
    until = now + dt.timedelta(days=_days(row)); state = "dispatched" if row["lever_class"] == "E" else "applied"
    _save(st, row, now, state=state, applied_at=iso(now), verify_by=iso(until), proof="")
    _log(st, row, state, now, by=row["dept"], proof=f"read back: {seen}"); _audit(st, row, state, f"{row['old'] or '-'} -> {row['new'] or '-'}", now)
    _memo_move(MEM.await_proof, row["id"], until, row["change_id"], st, now)
    if S("INVEST_CASE_ON", bool): _promise_start(row, st, now)
    return state

def _ask_owner(row, t, op, st, now):
    """One pre-filled message: what changes, why, and why it needs him. The ticket waits; nothing is changed before his tap."""
    from whatifs import notify as NT
    p0 = t["urgency"] == "P0"
    text = f"{DEPARTMENTS[row['dept']][0]} wants to change {op['target']} from {op['old'] or 'empty'} to {op['new'] or 'empty'}. Why: {t['subject']}. It needs your OK because {op['owner']}."
    rule = S("ASK_RULE_ON", bool)                                      # v12 V4b step 11 (memo 3.0): FALSE = V4's ask, no deadline and no closed-list reading
    if rule and op.get("ask", op["owner"]) not in LV.ASK: log(f"execution engine: ask {row['id']} names a reason outside the closed list (levers.ASK): {str(op['owner'])[:80]}", "WARN")      # THE CLOSED LIST: the ask still goes (asking him is the safe side), the fault is loud
    if rule: aid = NT.send("org_lever", text, [("Approve", f"APPROVE {row['id']}"), ("Reject", f"REJECT {row['id']}")], tier="now" if p0 else "week", urgent=p0,
                  default="it stays as it is", expires_h=S("ORG_ASK_EXPIRES_H", float), dedupe_key=f"org_lever|{row['id']}")      # v12 V4b step 11: EVERY ask has a deadline and a default
    else: aid = NT.send("org_lever", text, [("Approve", f"APPROVE {row['id']}"), ("Reject", f"REJECT {row['id']}")], tier="now" if p0 else "week", urgent=p0,
                  default="nothing changes until you answer", dedupe_key=f"org_lever|{row['id']}")      # ASK_RULE_ON FALSE: V4's ask, word for word (a hold: his tap alone closes it)
    if row["state"] != "awaiting_owner":
        _save(st, row, now, state="awaiting_owner", owner_action=str(aid), target=op["target"], old=op["old"], new=op["new"], note=op["owner"][:400])
        _log(st, row, "owner_asked", now, by=row["dept"], note=op["owner"])
        _memo_move(MEM.start, row["id"], row["dept"], "waits for the owner's approval", st, now); _memo_move(MEM.note_owner_told, row["id"], aid, st, now)
    return "awaiting_owner"

def _on_answer(arow, choice):
    """The owner's tap on an approval message: APPROVE lets the engine make the change (at the next free moment); REJECT closes the ticket as his decision."""
    verb, _, tid = str(choice or "").strip().partition(" "); st = store(); now = now_utc(); row = _get(tid.strip(), st); m = MEM.get(tid.strip(), st)
    if row is None or m is None or row["state"] != "awaiting_owner": return "already settled"
    if verb.upper() == "REJECT":
        _save(st, row, now, state="refused", note="the owner said no"); _log(st, row, "owner_rejected", now, by="owner")
        _memo_move(MEM.reject, tid.strip(), "owner", "the owner said no on the approval message", st, now); return "rejected: nothing was changed"
    _save(st, row, now, state="queued", approved=iso(now), note="approved by the owner"); _log(st, row, "owner_approved", now, by="owner")
    out = _start(row, m, st, now)
    return {"applied": "approved and changed; it is now being verified", "queued": "approved; it changes between videos, at the next free moment"}.get(out, f"approved ({out})")

def _on_default(arow):
    """v12 V4b step 11 (memo 3.11; R15 TO CORRECT 14): the ask ran out of time. `arow` is the Owner_Actions ROW (notify.py): the ticket's id is in its dedupe_key
    ("org_lever|<id>"). The ticket closes with its OWN words - refused, "no answer in <hours> hours", ledger "owner_silent", the memo rejected with "no answer in <hours>
    hours: it stays as it is" - never "the owner said no". A ticket already settled (his tap came first) is left alone."""
    tid = str((arow or {}).get("dedupe_key") or "").partition("|")[2].strip(); st = store(); now = now_utc(); row = _get(tid, st) if tid else None
    if row is None or row["state"] != "awaiting_owner": return "already settled"
    said = f"no answer in {S('ORG_ASK_EXPIRES_H', float):g} hours"
    _save(st, row, now, state="refused", note=said); _log(st, row, "owner_silent", now, by="clock", note=said)
    m = MEM.get(tid, st); by_ = (MEM.holders(m) or ["owner"])[0] if m else "owner"      # RULINGS_U3h 2: the memo's holder closes it (MOVES "rejected" = holder / owner; "clock" is refused) - never "owner" while a department holds it
    _memo_move(MEM.reject, tid, by_, f"{said}: it stays as it is", st, now)      # the WORDS say nobody answered
    return "no answer: it stays as it is"

def register():
    from whatifs import notify as NT
    NT.register("org_lever", on_answer=_on_answer, on_default=_on_default)

def _close(row, kind, note, st, now):
    """The ticket (and the build request of a code lever) is closed with the ledger row as its proof - the only way memos.resolve accepts."""
    _memo_move(MEM.resolve, row["id"], "engine", kind, row["change_id"], note, st, now)
    if not row["request_id"]: return
    if kind == "lever_verified": _memo_move(MEM.resolve, row["request_id"], "engine", "merged_verified", row["change_id"], note, st, now)
    else: _memo_move(MEM.reject, row["request_id"], "D12", f"the build was not verified: {note}"[:300], st, now)

def _fail(row, t, why, st, now):
    """The change could neither be verified nor cleanly undone, or a build ran out of attempts: the ticket goes up the ladder at once."""
    _save(st, row, now, state="failed", note=str(why)[:400]); _log(st, row, "failed", now, note=why); _audit(st, row, "failed", why, now)
    if row["request_id"]: _memo_move(MEM.reject, row["request_id"], "D12", f"the build failed: {why}"[:300], st, now)
    _memo_move(MEM.escalate, row["id"], f"the Execution Engine could not finish the change: {why}"[:200], "clock", st, now)
    return "failed"

def _rollback(row, t, why, st, now, gone=False):
    if gone: res, note = "skipped", "nothing to take back"
    else:
        try: res, note = _CLASS[row["lever_class"]][4](row, st, now)
        except Exception as e: res, note = "failed", f"{type(e).__name__}: {scrub(e)[:160]}"
    if res == "failed": return _fail(row, t, f"{why}; rollback failed: {note}", st, now)
    _save(st, row, now, state="rolled_back", proof=note[:500], note=str(why)[:400])
    _log(st, row, "rolled_back" if res == "done" else "rollback_skipped", now, proof=note, note=why); _audit(st, row, "rolled_back", f"{why}; {note}", now)
    _close(row, "rolled_back", f"{why}; {note}"[:300], st, now)
    try: from whatifs.org import repairs as RP; (None if gone or res != "done" else RP.rollback_memo(row, why, note, st, now))      # v12 B7b step 3: a rollback is a problem on the record; CR-B7b 2 (RULINGS_U3e 2): only a change really taken back
    except Exception as e: log(f"repair loop: the rollback of {row['id']} left no memo ({type(e).__name__}: {scrub(e)[:120]})", "WARN")
    return "rolled_back"

def undo_for(tid, why, st=None, now=None):
    """v12 V4c step 8 (the drift watch): the ONE public door to `_rollback` for a change the engine verified - never a road of the watch's own. '' = nothing was undone."""
    st = st or store(); now = now or now_utc(); row = _get(tid, st)
    if row is None or row["state"] != "verified": return ""
    return _rollback(row, MEM.get(tid, st), why, st, now)

def _judge(row, t, st, now):
    out = _read_promise(row, t, st, now)                              # V4c step 11: on its date a promised number is read again; a missed one is undone
    if out: return out
    verify = _CLASS[row["lever_class"]][3]
    v = verify(row, st, now, t) if row["lever_class"] == "E" else verify(row, st, now)
    late = (parse_iso(row["verify_by"]) or now) < now
    if v is None and late: v = ("fail" if row["lever_class"] == "E" else "rollback", f"no evidence within {_days(row)} days" + (": the checks on the merge commit never reported" if row["state"] == "merged" else ""))
    if v is None: return row["state"]
    kind, text = v
    if kind == "verified":
        _save(st, row, now, state="verified", proof=text[:500]); _log(st, row, "verified", now, proof=text); _audit(st, row, "verified", text, now)
        try: from whatifs.org import repairs as RP; RP.rollback_clear(row, st, now)      # v12 B7b step 3: a verified change closes the target's rollback memo
        except Exception as e: log(f"repair loop: the memo of an older rollback of {row['target']} stays open ({type(e).__name__}: {scrub(e)[:120]})", "WARN")
        _close(row, "lever_verified", text[:300], st, now); return "verified"
    if kind == "fail":                                                 # a build that ran out of attempts or time: an unmerged pull request is closed; merged code is never reverted on a guess
        try:
            if row["state"] != "merged": _undo_build(row, st, now)
        except Exception as e: log(f"execution engine: pull request of {row['id']} not closed: {scrub(e)[:120]}", "WARN")
        return _fail(row, t, text, st, now)
    return _rollback(row, t, text, st, now, gone=(kind == "gone"))

def _recover(row, t, st, now):
    """An apply that a killed job left half done: look at what is really there. Present = carry on as applied; absent = start again."""
    if (now - (parse_iso(row["updated"]) or now)).total_seconds() < INTENT_MIN * 60: return "intent"
    try: ok, seen = _CLASS[row["lever_class"]][2](row, st, now)
    except Exception as e: ok, seen = False, f"{type(e).__name__}: {scrub(e)[:120]}"
    if ok and not (row["lever_class"] == "E"): return _applied(row, t, f"{seen} (found by the tick pass after an interrupted apply)", st, now)
    _save(st, row, now, state="queued", note="an apply was interrupted before it took effect; it starts again"); _log(st, row, "interrupted", now, note=seen)
    return _start(row, t, st, now)

def reconcile(st=None, now=None):
    """The tick pass. It reads state, not events, so a missed tick or a killed job loses nothing: every ticket the engine holds is moved as far as the
    evidence allows - a waiting one is started when its moment is free, an interrupted one is settled, an applied one is verified or rolled back,
    a build is followed to its merge - and a change whose ticket a person closed in the meantime is taken back."""
    st = st or store(); now = now or now_utc(); rep = {"open": 0, "moved": {}}
    if not on(): return rep
    rows = [r for r in _rows(st) if r["state"] not in DONE]
    if not rows: _read_verified(st, now, rep); return rep
    ms = {m["id"]: m for m in MEM.rows(st)}
    for r in sorted(rows, key=lambda r: (r["created"], r["id"])):
        was = r["state"]
        try:
            m = ms.get(r["id"])
            if m is None or m["status"] in SC.TERMINAL:
                why = f"the ticket was closed by {((m or {}).get('resolution') or {}).get('by') or 'somebody'} while the engine held it" if m else "the ticket is gone"
                if was in WAITING: _save(st, r, now, state="refused", note=why); _log(st, r, "refused", now, note=why); out = "refused"
                else: out = _rollback(r, m, why, st, now)
            elif was == "queued": out = _start(r, m, st, now)
            elif was == "awaiting_owner": out = was
            elif was == "intent": out = _recover(r, m, st, now)
            else: out = _judge(r, m, st, now)
        except Exception as e:
            out = was; log(f"execution engine: ticket {r['id']} skipped this pass: {type(e).__name__}: {scrub(e)[:160]}", "WARN")
        if out != was: rep["moved"][r["id"]] = f"{was} -> {out}"
        if out not in DONE: rep["open"] += 1
    _read_verified(st, now, rep)
    return rep

def overview(st=None):
    """Counts of the engine's tickets by state (the measures of an Operations run and the evidence line of the two checks)."""
    rows = _rows(st or store()); out = {"tickets": len(rows)}
    for s in ("verified", "rolled_back", "refused", "failed", "dry"): out[s] = sum(1 for r in rows if r["state"] == s)
    out["waiting"] = sum(1 for r in rows if r["state"] in WAITING); out["in_verification"] = sum(1 for r in rows if r["state"] in FLYING)
    return out

def tick_age_h(now=None):
    """Hours since the engine's tick pass last finished (None = it has never run on this Sheet)."""
    t = parse_iso(S("EXEC_TICK_AT"))
    return None if not t else round(((now or now_utc()) - t).total_seconds() / 3600, 2)

def engine_tick(st=None, now=None):
    """Every tick, next to the SLA watchdog. (1) The reconcile pass. (2) Every new ticket of a wired department is taken up at once - a department
    that only runs inside a video would otherwise see its ticket a week late: knowledge is applied now, a setting at the next gap between videos.
    (3) Only when Operations itself holds a new ticket, one D12 run: its EXECUTE step starts it. An idle engine costs two reads."""
    st = st or store(); now = now or now_utc()
    if not on(): return {"on": False}
    rep = reconcile(st, now); known = {r["id"] for r in _rows(st)}; own = []
    for m in MEM.rows(st):
        if m["type"] != "ticket" or m["status"] not in SC.LIVE or m["level"] != 0 or m["id"] in known or len(m["to_depts"]) != 1: continue
        if m["to_depts"][0] == "D12": own.append(m["id"]); continue
        if not REG.runnable(m["to_depts"][0]): continue
        try: rep["moved"][m["id"]] = f"new -> {apply(m, None, st, now)}"
        except Exception as e: log(f"execution engine: new ticket {m['id']} not taken up this pass: {type(e).__name__}: {scrub(e)[:160]}", "WARN")
    if own:
        RUN.work("D12", "operate", "", lambda b: overview(st), measure=dict, st=st, now=now); rep["operated"] = own
    try: set_setting("EXEC_TICK_AT", iso(now))
    except Exception as e: log(f"engine tick time not recorded: {scrub(e)[:100]}", "WARN")
    return dict(rep, on=True)

# ------------------------------------------------------------------ what the two contract checks judge
def decision_issues(st=None, now=None):
    """(problems, stats) for check decisions_executed: nothing decided may stay text. A decision that changes something has tickets; each ticket it
    names exists; a ticket is closed only with the engine's proof; a ticket past its deadline has been escalated to somebody who was told."""
    st = st or store(); now = now or now_utc(); ms = MEM.rows(st); by = {m["id"]: m for m in ms}; tk = {r["id"]: r for r in _rows(st)}; p = []
    decs = [m for m in ms if m["type"] == "decision_memo"]; tickets = [m for m in ms if m["type"] == "ticket"]; grace = dt.timedelta(hours=GRACE_H)
    for d in decs:
        ids = [str(x) for x in (d["body"].get("tickets") or [])]
        if d["body"].get("lever_class") not in (None, "", "none") and not ids and (parse_iso(d["created"]) or now) + grace < now:
            p.append(f"decision {d['id']} ('{d['subject'][:60]}') changes something (lever class {d['body'].get('lever_class')}) and has no ticket: it is text only")
        p += [f"decision {d['id']} names ticket {i}, which does not exist" for i in ids if i not in by or by[i]["type"] != "ticket"]
        for i in ids:      # v12 B10 K8-R2 (M5): 01 line 127 - a ticket the engine refused is a decision's change that never happened; somebody above must have been told
            r, t = tk.get(i), by.get(i)
            if r and r["state"] == "refused" and t and t["type"] == "ticket" and (t["level"] < 2 or not t["owner_notified"]): p.append(f"decision {d['id']} names ticket {i}, which the engine refused ('{str(r['note'])[:80]}') and nobody above was told")
    for t in tickets:
        state = (tk.get(t["id"]) or {}).get("state", ""); kind = (t["resolution"] or {}).get("kind")
        if t["status"] == "resolved" and kind in ("lever_verified", "rolled_back") and state != {"lever_verified": "verified", "rolled_back": "rolled_back"}[kind]:
            p.append(f"ticket {t['id']} is closed as {kind} but the engine holds it as '{state or 'unknown'}'")
        owner_has_it = state == "awaiting_owner" and bool(t["owner_notified"])     # his card is out (_ask_owner): the ticket is with him at any level (code review 1 of B6b, finding 4)
        if t["status"] in SC.LIVE and (parse_iso(t["sla_due"]) or now) + grace < now and (t["level"] < 2 or not t["owner_notified"]) and not owner_has_it and state != "dry":      # K8b-5 reader 5: a dry ticket is closed and changed nothing - not "nobody was told"
            p.append(f"ticket {t['id']} ('{t['subject'][:60]}') is past its deadline and nobody above was told (level {t['level']})")
    told = " ".join(str(a.get("text") or "") for a in st.rows("Owner_Actions") if a.get("kind") == "org_build_held")      # v12 B10 (RULING_B10D A5): `dry` is closed and counts as finished, so only his card tells him the build was asked for and kept
    p += [f"ticket {i}: a code change held while organisation builds are off, and the owner was never told" for i, r in tk.items() if r["state"] == "dry" and i not in told]
    live = sum(1 for t in tickets if t["status"] in SC.LIVE)
    return p, {"decisions": len(decs), "tickets": len(tickets), "live": live, "with_owner": sum(1 for t in tickets if t["status"] in SC.LIVE and t["level"] >= 2)}

def lever_issues(st=None, now=None):
    """(problems, stats) for check lever_verified: every change the engine made has its ledger rows in order (intent before applied, a verdict with
    its proof after), nothing sits past its verification window, nothing failed without being taken back, and the lever table is honest."""
    st = st or store(); now = now or now_utc(); p = LV.issues()[:5]; rows = _rows(st); grace = dt.timedelta(hours=GRACE_H); acts = {}
    for r in st.rows(LOG): acts.setdefault(str(r.get("ticket_id")), []).append(r)
    waiting = [r for r in rows if r["state"] not in DONE and (parse_iso(r["created"]) or now) + dt.timedelta(hours=24) < now]; age = tick_age_h(now)
    if waiting and (age is None or age > 24):
        p.append(f"the Execution Engine's tick pass has {'never run' if age is None else f'not run for {age:.0f} h'} while {len(waiting)} ticket(s) wait: nothing is being verified or rolled back")
    for r in rows:
        a = [str(x.get("action")) for x in acts.get(r["id"], [])]; tag = f"change {r['change_id'] or r['id']} ({r['target']})"
        if r["state"] in FLYING and r["state"] != "intent" and (parse_iso(r["verify_by"]) or now) + grace < now: p.append(f"{tag} is past its verification window with no verdict (the tick pass is not doing its work)")
        if r["state"] == "intent" and (parse_iso(r["updated"]) or now) + grace < now: p.append(f"{tag}: an interrupted apply was never settled")
        if r["state"] == "failed": p.append(f"{tag} failed and was not taken back: {r['note'][:120]}")
        if r["state"] in ("applied", "verified", "rolled_back", "dispatched", "pr_open", "merged") and "intent" not in a: p.append(f"{tag} was changed without an intent row in the ledger")
        if r["state"] == "verified" and not any(x.get("action") == "verified" and len(str(x.get("proof") or "")) >= 20 for x in acts.get(r["id"], [])): p.append(f"{tag} is marked verified without a proof in the ledger")
        if r["state"] == "rolled_back" and not ({"rolled_back", "rollback_skipped"} & set(a)): p.append(f"{tag} is marked rolled back without a ledger row")
    return p, overview(st)
