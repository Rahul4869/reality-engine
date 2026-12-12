"""Every paid part earns its place (PART O O5n, his items 645, 646): the trace, the monthly ledger and the rule that quiets a traced part that reached no video. See docs/CURRENT/SYSTEM.md."""
import json, datetime as dt
from whatifs.core import S, store, now_utc, parse_iso, log, scrub, set_setting

DRY_MONTHS, QUIET_MONTHS = 2, 3          # two measured months in a row with no video reached -> quiet; three quiet months -> one month's try

# What it does: which paid part of the organisation reaches a published video and by what route (PARTS, the trace); per part per calendar month, by
# code alone, the rupees it spent and the published videos that took its output (ledger); a TRACED part that spent money and reached no published
# video for two measured calendar months in a row goes quiet - its own switch off, reversibly, ONE line to him with Turn back on - and is tried
# again for one month after three quiet months (month_round). A part whose route the code cannot see stays on and is never quieted; nothing is
# ever added or enlarged: the money freed stays unspent room.
# T1 - THE TRACE: every paid part with a monthly cap or a line of the cost model - what it writes, where a video takes it, and the money it spends
# ("org", dept) = Org_Audit's rows of its own thinking runs (registry.spent: the runner's sum of the same paid calls Cost_Log holds; Cost_Log names
# no department); ("role", names) = Cost_Log rows of those model roles. state: "traced" = every route it has to a video is on record per video,
# so the rule may judge it; "untraced" = a route the code cannot see: it stays on, never quieted (tests/test_roles_o.py pins the list, which may
# only shrink); "never" = a holding check, the writers room, the learner's reading of results, the strategy/ladder's own moves, or what his
# fixed words name: never quieted.
PARTS = (
    {"key": "L", "name": "The Librarian", "switch": "LIBRARIAN_ON", "money": ("org", "L"), "state": "traced",
     "writes": "Palace items as actor 'librarian' (its digests of left-out limits, its folds of copies), on Palace_Versions",
     "taken": "the playbook doorway (org/runner.py, Sessions.playbook_id): a session of the video was served a playbook of a department whose items it wrote or folded before the session",
     "why": "its every write is a Palace change stamped with its name; it works by code alone, so it spends Rs 0 today and the rule finds nothing to judge"},
    {"key": "takeaways", "name": "The takeaways", "switch": "", "money": ("org", "takeaways"), "state": "traced",
     "writes": "Takeaways rows, each with the Palace item it proposed (Takeaways.palace_item)",
     "taken": "the playbook doorway: a session of the video was served that item (Palace_Playbooks.item_ids)",
     "why": "no model writes one yet (Rs 0) and it has no switch of its own: nothing to quiet"},
    {"key": "D2", "name": "Research (R&D)", "switch": "RESEARCH_ON", "money": ("org", "D2"), "state": "untraced",
     "writes": "research memos to the Review Board, Research_Agenda rows, the observatory's hits, the feature watch's classes, the trends job, the hand-started brief",
     "taken": "through the Board and the Council's tickets, the premise bench and Settings - none of it stamped per video",
     "why": "tracing needs: research that was used stamped where it is used (R's 'use' column on Research_Agenda), the Council's tickets stamped with the memo they came from, bench premises stamped with the research that found them"},
    {"key": "observatory", "name": "The observatory", "switch": "", "money": ("role", ()), "state": "untraced",
     "writes": "outlier hits inside R&D's own cap (its money is on R&D's row)", "taken": "as R&D's research", "why": "as R&D: its hits are not stamped where a video uses them"},
    {"key": "features", "name": "The feature watch", "switch": "FEATURE_WATCH_ON", "money": ("role", ()), "state": "untraced",
     "writes": "Features rows (a platform change and its class), inside R&D's own cap (its money is on R&D's row)", "taken": "a class B change reaches him or a Setting",
     "why": "tracing needs the Setting or ticket a Features row led to stamped with that row"},
    {"key": "auditor", "name": "The auditor", "switch": "AUDITOR_ON", "money": ("role", ("auditor",)), "state": "untraced",
     "writes": "at most five findings a month to the Council", "taken": "only through the Council's answer to it",
     "why": "by design it changes nothing itself; tracing needs the Council's answer stamped with the finding it answers"},
    {"key": "premortem", "name": "The pre-mortem", "switch": "PREMORTEM_ON", "money": ("role", ("premortem",)), "state": "untraced",
     "writes": "Risks rows (the risk register)", "taken": "a watched warning that moves a plan",
     "why": "tracing needs a mitigation stamped with the risk that asked for it"},
    {"key": "D3", "name": "The Review Board", "switch": "", "money": ("org", "D3"), "state": "never",
     "writes": "assessments of every memo; the screen of a knowledge item before it is served", "taken": "it holds",
     "why": "a holding check: its screen keeps an unscreened item out of every playbook"},
    {"key": "C", "name": "The Council", "switch": "COUNCIL_ON", "money": ("org", "C"), "state": "never",
     "writes": "tickets, decision memos, Palace items", "taken": "a session's inbound memos, the playbook doorway, a ticket's standing change",
     "why": "his item 557 (no feature bites him): with its switch off every memo it would decide climbs to him (memos._council_can)"},
    {"key": "D1", "name": "Strategy", "switch": "STRATEGY_ON", "money": ("role", ()), "state": "never",
     "writes": "the plan, the ladder's moves", "taken": "every video's place in the plan", "why": "the strategy's and the ladder's own moves"},
    {"key": "desk", "name": "The weigher of his inputs", "switch": "", "money": ("role", ("owner_desk",)), "state": "never",
     "writes": "Owner_Desk rows", "taken": "his notes and topics (Owner_Desk.use)", "why": "his fixed words: what he sends is handled sensibly (items 613, 641)"},
    {"key": "optimizer", "name": "The optimizer", "switch": "OPTIMIZER_ON", "money": ("role", ("optimizer",)), "state": "never",
     "writes": "a craft card's text after its blind duel", "taken": "the writers' prompts", "why": "the writers room"},
    {"key": "card_replay", "name": "The craft cards' replay", "switch": "CARD_CALIB_ON", "money": ("role", ()), "state": "never",
     "writes": "the blind jury's calibration", "taken": "the jury's judgement of every script", "why": "a holding check (the jury is calibrated by it)"},
    {"key": "monthly_brief", "name": "The monthly brief", "switch": "", "money": ("role", ()), "state": "never",
     "writes": "recommendations to him once a month (manage.monthly_brief)", "taken": "only through his own hand",
     "why": "a message to him: what he reads is his (item 570)"},
    {"key": "learner", "name": "The learner", "switch": "", "money": ("role", ()), "state": "never",
     "writes": "readings of results, verdicts, lessons", "taken": "every choice after it", "why": "the learner's reading of results"},
)

def on(): return S("PARTS_EARN_ON", bool)

def part(key): return next((p for p in PARTS if p["key"] == key), None)

def _state():
    try: d = json.loads(S("PARTS_EARN_STATE") or "{}")      # the rule's own record: the first run's month, the last month judged, the ledger, each part's state
    except ValueError: d = {}
    return d if isinstance(d, dict) else {}

def _save(d): set_setting("PARTS_EARN_STATE", json.dumps(d, sort_keys=True, separators=(",", ":")))

def held(dept):
    """The money of a part the rule made quiet stays held (governor: never production money) - nothing is enlarged by the rule."""
    return on() and bool(((_state().get("parts") or {}).get(dept) or {}).get("quiet"))

def _back(mk, n):
    y, m = int(mk[:4]), int(mk[5:7]) - n
    while m < 1: y, m = y - 1, m + 12
    return f"{y:04d}-{m:02d}"

def _gap(a, b): return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])

def _word(mk): return dt.date(int(mk[:4]), int(mk[5:7]), 1).strftime("%B %Y")

# ------------------------------------------------------------------ T2: the ledger, by code alone
def _published(st, month):
    """The published videos of a calendar month, {id: when}: a Short with its YouTube id on Specials (when it was made), a long video with its
    yt_id on Episodes (when it went public)."""
    out = {}
    for r in st.rows("Specials"):
        t = parse_iso(r.get("made") or r.get("ts")) if str(r.get("yt_id") or "").strip() else None
        if t and t.strftime("%Y-%m") == month: out[str(r.get("id"))] = t
    for r in st.rows("Episodes"):
        t = parse_iso(r.get("public_at") or r.get("uploaded_at") or r.get("updated")) if str(r.get("yt_id") or "").strip() else None
        if t and t.strftime("%Y-%m") == month: out[str(r.get("episode_id"))] = t
    return out

def _items(v):
    try: x = json.loads(v) if isinstance(v, str) else v
    except ValueError: x = str(v).split(",")
    return {str(i).split("@")[0].strip() for i in (x or []) if str(i).strip()}

def _took(st, vids):
    """{part key: set of video ids that took its output} for the TRACED parts - read from the record the videos already leave: each video's
    Sessions (the department, when, its playbook), Palace_Playbooks (the items served), Palace_Versions (who wrote or folded what, when),
    Palace_Items (an item's departments) and Takeaways (the item a takeaway proposed). It may count a video that did not use the part (a fold
    shapes a playbook without an item to show for it); it never misses one, so it can never quiet a part on a wrong reading."""
    out = {p["key"]: set() for p in PARTS if p["state"] == "traced"}
    if not vids: return out
    sess = [s for s in st.rows("Sessions") if str(s.get("episode_id") or "") in vids]
    if not sess: return out
    pbs = {str(r.get("playbook_id")): _items(r.get("item_ids")) for r in st.rows("Palace_Playbooks")}
    deps = {str(r.get("id")): _items(r.get("departments")) for r in st.rows("Palace_Items")}
    lib = [(parse_iso(r.get("ts")), deps.get(str(r.get("item_id")), set())) for r in st.rows("Palace_Versions") if r.get("actor") == "librarian"]
    tk = {str(r.get("palace_item")) for r in st.rows("Takeaways") if str(r.get("palace_item") or "").strip()}
    for s in sess:
        ep, d, t = str(s.get("episode_id")), str(s.get("dept") or ""), parse_iso(s.get("started"))
        if any(w and t and w <= t and (d in ds or "all" in ds) for w, ds in lib): out["L"].add(ep)
        if pbs.get(str(s.get("playbook_id")), set()) & tk: out["takeaways"].add(ep)
    return out

def _spent(p, st, month):
    kind, what = p["money"]
    if kind == "org":
        from whatifs.org import registry as REG
        return REG.spent(what, st, now=dt.datetime(int(month[:4]), int(month[5:7]), 15, tzinfo=dt.timezone.utc))
    tot = 0.0
    for r in st.rows("Cost_Log"):
        if r.get("basis") != "summary" and str(r.get("ts") or "").startswith(month) and str(r.get("role") or "") in what:
            try: tot += float(r.get("inr") or 0)
            except (TypeError, ValueError): pass
    return round(tot, 2)

def ledger(month, st=None, since=None):
    """T2: {part: {"inr": rupees spent that month, "videos": published videos that took its output (None for a part that is not traced),
    "measured": the month counts}} - a month counts once it is a whole month after the rule's first run and a video was published in it
    (a month with no history is 'not measured', never a dry month). No model is asked."""
    st = st or store(); vids = _published(st, month); took = _took(st, set(vids))
    measured = bool(vids) and bool(since) and month > since
    return {p["key"]: {"inr": _spent(p, st, month), "videos": (len(took[p["key"]]) if p["state"] == "traced" else None), "measured": measured} for p in PARTS}

def _dry(row): return bool(row and row["measured"] and row["inr"] > 0 and row["videos"] == 0)

# ------------------------------------------------------------------ T3: the rule, once a calendar month
def month_round(now=None):
    """Once a calendar month (the daily learning job, whatifs/cli.py): the two months before are judged. A TRACED part with its own switch,
    on, that spent money and reached no published video in both (both measured) goes quiet; a part quiet for QUIET_MONTHS months is tried
    again for one month; a part he turned back on (his tap, or its switch set on in the Sheet) is never quieted again. Returns what it did."""
    if not on(): return {}
    now = now or now_utc(); mk = now.strftime("%Y-%m"); d = _state(); ps = d.setdefault("parts", {})
    if not d.get("since"): d.update(since=mk, done=mk); _save(d); return {"since": mk}
    if d.get("done") == mk: return {}
    st = store(); months = [_back(mk, i) for i in range(1, DRY_MONTHS + 1)]; m1 = months[0]
    led = {m: ledger(m, st, d["since"]) for m in months}
    d["ledger"] = {m: {k: [v["inr"], v["videos"], v["measured"]] for k, v in led[m].items()} for m in months}
    did = {"quiet": [], "tried": [], "his": []}
    for p in PARTS:
        if p["state"] != "traced" or not p["switch"]: continue
        k = p["key"]; me = ps.get(k) or {}
        if me.get("his") == "on": continue
        if me.get("quiet"):
            if S(p["switch"], bool): ps[k] = {"his": "on"}; _close(k, "its switch was set on"); did["his"].append(k)
            elif _gap(me["quiet"], mk) >= QUIET_MONTHS:
                set_setting(p["switch"], "TRUE"); ps[k] = {"trial": mk}; _close(k, "tried again for a month"); did["tried"].append(k)
            continue
        if not S(p["switch"], bool): continue                       # off by his hand or another rule: never this rule's to judge
        if me.get("trial"):
            if me["trial"] != m1: continue
            if _dry(led[m1][k]): _quiet(p, ps, [led[m1][k]], mk, did)      # its month's try reached nothing: quiet again
            else: ps.pop(k, None)                                            # it reached a video (or the month did not count): on, as any part
            continue
        if all(_dry(led[m][k]) for m in months): _quiet(p, ps, [led[m][k] for m in months], mk, did)
    d["done"] = mk; _save(d)
    return did

def _quiet(p, ps, rows, mk, did):
    """Its own switch off (reversibly) and ONE line to him: what it is, since when, why, what is no longer spent - one button, Turn back on."""
    inr = sum(r["inr"] for r in rows) / max(1, len(rows))
    set_setting(p["switch"], "FALSE"); ps[p["key"]] = {"quiet": mk, "inr": round(inr, 2)}; did["quiet"].append(p["key"])
    try:
        from whatifs import notify as NT
        NT.send("part_quiet", f"{p['name']}: quiet since {_word(mk)} - it reached no video for two months; Rs {inr:,.0f} a month is no longer spent.",
                [("Turn back on", f"PART ON {p['key']}")], tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key=f"part_quiet|{p['key']}|{mk}")
    except Exception as e: log(f"the line about a quiet part was not sent: {scrub(e)[:120]}", "WARN")

def _close(k, why):
    try:
        from whatifs import notify as NT
        NT.close_key(f"part_quiet|{k}|", why, prefix=True)
    except Exception as e: log(f"the line about a quiet part was not closed: {scrub(e)[:120]}", "WARN")

def turn_on(row, choice):
    """His Turn back on: its switch on again, and remembered - this rule never quiets it again."""
    k = (str(choice).split() + ["", "", ""])[2]; p = part(k)
    if not p or not p["switch"]: return "recorded"
    set_setting(p["switch"], "TRUE"); d = _state(); d.setdefault("parts", {})[k] = {"his": "on"}; _save(d)
    return f"Back on: {p['name']} runs again, and it is never made quiet by this rule again."

def register():
    from whatifs import notify as NT
    NT.register("part_quiet", on_answer=turn_on)
