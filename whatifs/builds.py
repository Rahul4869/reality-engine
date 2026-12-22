"""Owner builds and repairs through Claude Code in GitHub Actions (claude-build workflow) and the Merge / Reject / auto-merge rules. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, json, re
from whatifs.core import S, log, env, iso, store, scrub, FAKE, set_setting, now_utc
from whatifs import machine_time as MT          # PR10 R5 (M3): outside the room check's try (machine_time imports builds only inside each_tick: no circle)

API = "https://api.github.com"

def _h(tok=None):
    tok = tok or env("GH_MERGE_TOKEN") or env("GH_ACTIONS_TOKEN") or env("GH_TOKEN")      # v11.1: the tick's own token (actions: write only)
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}

def dispatch(workflow, inputs, ref="main"):
    """Start a workflow (workflow_dispatch). Returns True when GitHub accepted it. Item 630 (TOOLS I2, AMENDMENT 1): a build (BUILD_WF) passes the
    build money door first (_priced): held, it waits for the 1st (wait) and nothing starts; started, it carries its model and its hard cap, and its
    Cost_Log row is written (_book). Every other workflow is started as before."""
    est = None
    if workflow == BUILD_WF:
        LAST["held"] = False
        go = _priced(inputs)
        if go is None: return False
        inputs, est = go
    if FAKE: log(f"FAKE dispatch {workflow} {json.dumps(inputs)[:120]}"); ok = True
    else:
        import requests
        def ask(tok=None): return requests.post(f"{API}/repos/{env('GH_REPO')}/actions/workflows/{workflow}/dispatches", headers=_h(tok), json={"ref": ref, "inputs": inputs}, timeout=30)
        r = ask(); ok = r.status_code < 300; mine, own = env("GH_MERGE_TOKEN"), env("GH_ACTIONS_TOKEN") or env("GH_TOKEN")
        if ok and mine: _key_works()
        elif not ok and r.status_code in (401, 403) and mine and own and own != mine and S("GH_SECOND_KEY_ON", bool):      # FOREVER 4: the pipeline's own key was refused - the job's own token asks once
            code, spent = r.status_code, str((getattr(r, "headers", None) or {}).get("x-ratelimit-remaining") or "") == "0"
            log(f"dispatch {workflow}: GitHub refused the pipeline's key ({code}) - this job's own token asks", "WARN")
            r = ask(own); ok = r.status_code < 300
            if ok and not spent: _key_ended(code)
        if not ok: log(f"dispatch {workflow} failed {r.status_code}: {r.text[:160]}", "WARN"); _refused(workflow, r.status_code)
    if ok: _accepted(workflow)
    if ok and est is not None: _book(inputs, est)
    return ok

# ------------------------------------------------------------------ TO2 (REVIEW1 area 3 #7, Duet job 15 F11 / job 16 M1): GitHub's refusals are never silent
REFUSED_WHAT = {"special.yml": "the job that makes the Shorts and the specials", "claude-build.yml": "a build of a change or a repair",
                "fix.yml": "your fix request", "sheets.yml": "the character pictures job", "preview.yml": "the preview job", "checks.yml": "the checks of a merged change", "calibrate.yml": "the check of the film judge on its new model", "newest.yml": "the free trial of the newest image, Python and packages"}
REFUSED_KEY = "pipeline_stop|github|"      # one alarm a workflow GitHub refuses to start; it closes by itself at the first start GitHub accepts

def _refused(workflow, code):
    """A start GitHub refused (an answer of 300 or more): ONE alarm a workflow says what does not run and why, in plain words - never only a WARN line.
    The tick tries again at its next run; the alarm stays one row (its key) and leaves by itself when a start is accepted (_accepted). Never raises."""
    try:
        from whatifs import notify as NT
        what = REFUSED_WHAT.get(workflow, f"the job {workflow}")
        NT.send("pipeline_stop", f"GitHub refused to start {what} (it answered {int(code)}). Until GitHub accepts, it does not run; the pipeline asks again at every run. "
                "The usual cause is the pipeline's GitHub key: expired, or missing a right. This message leaves by itself once GitHub accepts.",
                tier="now", urgent=True, dedupe_key=REFUSED_KEY + workflow)
    except Exception as x: log(f"the refused start of {workflow} was not told: {scrub(x)[:120]}", "WARN")

KEY_ITEM = "GitHub merge key (GH_MERGE_TOKEN)"      # its row of the Expiry_Calendar (caretaker.EXPIRY_SEED): his Done on the card is heard there

def _key_ended(code):
    """FOREVER 4: GitHub refused the pipeline's own key and took this job's own token: ONE card, once (cell GH_KEY_ENDED_AT) until the key works again."""
    if str(S("GH_KEY_ENDED_AT") or "").strip(): return
    try:
        from whatifs import caretaker as CTK, notify as NT
        how = next((r for n, _d, r in CTK.EXPIRY_SEED if n == KEY_ITEM), "make it again on GitHub and paste it as the secret GH_MERGE_TOKEN")
        NT.send("expiry", f"The pipeline's GitHub key has {'ended' if int(code) == 401 else 'ended or lost a right'} (GitHub answered {int(code)}). How to make it new: {how}. Choose the longest time GitHub offers. "
                f"Your Shorts go on: jobs now start with GitHub's own short-lived key. What waits for a new key: putting repairs into use by itself.", [("Done", "RENEWED")], tier="now",
                default="your Shorts go on; repairs wait for a new key", expires_h=24 * 30, dedupe_key=f"expiry|{KEY_ITEM}|ended")
        set_setting("GH_KEY_ENDED_AT", iso())
    except Exception as x: log(f"the ended GitHub key was not told: {scrub(x)[:120]}", "WARN")

def _key_works():
    """GitHub took the pipeline's own key: the card of an ended key leaves, and a later end is told again."""
    if not str(S("GH_KEY_ENDED_AT") or "").strip(): return
    try:
        from whatifs import notify as NT
        NT.close_key(f"expiry|{KEY_ITEM}|ended", "GitHub accepts the key again"); set_setting("GH_KEY_ENDED_AT", "")
    except Exception as x: log(f"the card of the ended GitHub key was not closed: {scrub(x)[:120]}", "WARN")

def _accepted(workflow):
    """A start GitHub accepted closes the alarm of an earlier refusal of the same workflow (FACE2 F5: the point that saw the cause gone closes it)."""
    try:
        from whatifs import notify as NT
        if any(r.get("dedupe_key") == REFUSED_KEY + workflow for r in NT.open_rows()): NT.close_key(REFUSED_KEY + workflow, "GitHub accepted the start")
    except Exception as x: log(f"the refusal alarm of {workflow} was not closed: {scrub(x)[:120]}", "WARN")

# ------------------------------------------------------------------ item 630 (TOOLS I2, AMENDMENT 1): the build's money - a maintenance job on the pay-per-use key
BUILD_WF = "claude-build.yml"
LAST = {"held": False}          # the last build asked was held by the money door (it waits for the 1st): the callers' words say so
_MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-\[\]]{0,79}$")      # a model id reaches the workflow's command line: nothing else passes

def est_inr():
    """One build's estimate in rupees, read from the one cost model (costguard.lines('build'))."""
    from whatifs import costguard as CG
    return CG.total(CG.lines("build"))

def _model_id():
    """BUILD_MODEL names a class (sonnet, opus, haiku, fable); its id is read from the models list (tab Models, found live as every model is).
    '' = none found: the workflow's stand-by, Claude Code's alias sonnet."""
    role = str(S("BUILD_MODEL") or "sonnet").strip().lower()
    try:
        from whatifs import models as M
        mid = str(M.model(role) or "") if role in M.CLAUDE_FAMILIES else ""
    except Exception as x: log(f"the build's model was not read ({scrub(x)[:120]}): the workflow's stand-by is used", "WARN"); mid = ""
    return mid if _MODEL_ID.match(mid) else ""

REPAIR_SPEC = "REPAIR."      # tools/repair.py's spec of a failed run starts so (its traceback follows)

def _key(inputs):
    """A build's one key (its waiting entry, its card, the machine-time hold). JOINB J7 (TO-a): every repair of a FAILED RUN has one key - while one
    waits, a later failure (another traceback, other numbers in it) takes its place with the newest traceback: never a second entry, a second card
    or a second repair started for it. A repair asked by its own words (a revert, execute.py) keeps its own key."""
    import hashlib
    b = {k: str(inputs.get(k) or "") for k in ("spec", "kind", "request")}
    if b["kind"] == "repair" and b["spec"].startswith(REPAIR_SPEC): b["spec"] = REPAIR_SPEC
    return hashlib.sha1(json.dumps(b, sort_keys=True).encode()).hexdigest()[:12]

def _priced(inputs):
    """The build money door (governor.build_room_inr), BEFORE anything is dispatched. (inputs with its model and its hard cap, the estimate in rupees),
    or None when the month's build money does not hold the estimate: then it waits for the 1st (wait). A door that cannot read holds too."""
    try:
        from whatifs import governor as G
        est = est_inr(); room = G.build_room_inr(repair=str(inputs.get("kind")) == "repair")
    except Exception as x:
        log(f"the build money door could not read the month ({scrub(x)[:160]}): the build waits for the 1st", "WARN"); est, room = None, 0.0
    if est is None or est > room:
        LAST["held"] = True; wait(inputs, est, room=room); return None
    out = dict(inputs); mid = _model_id()
    if mid: out["model"] = mid
    cap = min(S("BUILD_MAX_USD", float), room / max(1e-9, S("USD_INR", float)))      # the hard cap never above what the month's build money has left
    out["max_usd"] = f"{max(0.01, int(cap * 100) / 100.0):.2f}"
    return out, est

def _book(inputs, est):
    """The started build's Cost_Log row: item and role build_claude, provider anthropic (the key's balance falls with it), basis estimate (the action
    reports no cost to the pipeline), flushed at once so the next door reads it. A build that was waiting leaves the waiting list."""
    from whatifs.core import cost, flush_costs
    from whatifs import governor as G
    try:
        cost(G.BUILD_ITEM, "anthropic", 1, est / max(1e-9, S("USD_INR", float)), "build", role=G.BUILD_ITEM, model=str(inputs.get("model") or "sonnet"), basis="estimate")
        flush_costs()
    except Exception as x: log(f"the build's cost row was not written ({scrub(x)[:160]})", "WARN")
    _drop(_key(inputs))

def waiting():
    """The builds that wait for the 1st: [{key, month, inputs}] (BUILD_WAITING)."""
    try: q = json.loads(S("BUILD_WAITING") or "[]")
    except ValueError: q = []
    return [x for x in q if isinstance(x, dict) and x.get("key")] if isinstance(q, list) else []

def _drop(k):
    q = waiting(); kept = [x for x in q if x.get("key") != k]
    if len(kept) != len(q): set_setting("BUILD_WAITING", json.dumps(kept))
    return len(kept) != len(q)

def _first_of_next_month(now):
    import datetime as dt
    return (now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(days=32)).replace(day=1)

AGAIN_CARD_H = 72           # TO1 (b): the card of a build the 1st could not start either lives this long; his silence then drops it (no build waits for ever)

def holds_at(est, room, repair=False):
    """TO1 (b, g): the month's budget (his figure: governor.cap_inr less the carried breakout fund, the one eleven's budget card sets) that would hold a build
    of `est` rupees now: the present budget plus what the door is short, rounded UP to Rs 50. The door's two parts are read as governor.build_room_inr
    reads them (the maintenance part left, the money free after the month's videos; a repair also the reserve of the days left) WITHOUT its floor at 0,
    so a month whose videos already need more than the budget is asked enough (one rupee of budget is at least one rupee of room: the answer is on the
    safe side). None: no larger budget inside governor.cells_most_inr() holds it (Rs 6,375 + GitHub's machines = his Rs 6,500; JOINB: the cell
    ELEVEN_BUDGET_OFFER_INR it read is gone with the money list, h8), the upper stop (BUILDS_MONTH_INR) does not, or the month cannot be read."""
    import math
    if est is None: return None
    try:
        from whatifs import governor as G
        if not repair and est > S("BUILDS_MONTH_INR", float) - G.builds_spent_inr(): return None      # TO1 (g): the upper stop is never a repair's
        prod = G.production_room_inr()
        maint = max(0.0, S("BUDGET_MAINT_RESERVE_INR", float)) - G.build_reserve_used_inr() + min(0.0, prod)
        free = G.build_free_inr(repair)      # THIRD PR T9 follow-up: as build_room_inr reads it, by the same function (a bridge's saving is never a build's); JOINB: M, never the reserve's part that bridges the month)
        now_b = G.cap_inr() - G.breakout_fund_inr(); most = G.cells_most_inr()
    except Exception as x: log(f"the budget that would hold a build was not read ({scrub(x)[:120]})", "WARN"); return None
    y = int(math.ceil((now_b + max(0.0, est - (maint + free))) / 50.0 - 1e-9) * 50)
    if now_b < most < y and now_b + max(0.0, est - (maint + free)) <= most: y = int(most)      # his most, when it holds it (never above it)
    return y if now_b < y <= most else None

def wait(inputs, est, now=None, room=None):
    """A build the month's build money does not hold waits for the 1st: kept in BUILD_WAITING (newest 5; one entry a build), taken off the machine-time
    hold (it is never started twice), and ONE card a month tells him what it is, about how many rupees, and that it will be built on the 1st:
    Build on the 1st (also what silence does) / Drop it. There is no 'build it anyway'.
    TO1 (g): a REPAIR's card gives him the choice at once - the budget that would hold it (holds_at, inside Rs 6,350) / Wait for the 1st (silence).
    TO1 (b): a build that already waited a month and that the 1st could not start either is never a second silent month: ONE card says the month's budget
    does not hold it, with the budget that would (when one inside Rs 6,350 does) and Drop it; his silence drops it after AGAIN_CARD_H hours."""
    from whatifs import notify as NT, governor as G
    now = now or now_utc(); m = now.strftime("%Y-%m"); k = _key(inputs)
    had = _card_this_month(k, m)                                                     # DUET 20 (4): ONE card a month per waiting build, in ANY state
    drop = had is not None and _dropped(had)
    again = any(x.get("key") == k and str(x.get("month") or "") < m for x in waiting())
    if not drop:                                                                     # his Drop of this month stands: asked again, it is not queued again
        q = [x for x in waiting() if x.get("key") != k] + [{"key": k, "month": m, "inputs": {a: b for a, b in inputs.items() if a not in ("model", "max_usd")}, **({"again": m} if again else {})}]
        set_setting("BUILD_WAITING", json.dumps(q[-5:]))
    try:
        held = json.loads(S("MACHINE_HELD_BUILDS") or "[]")
        if isinstance(held, list) and [x for x in held if isinstance(x, dict) and _key(x) == k]:
            set_setting("MACHINE_HELD_BUILDS", json.dumps([x for x in held if not (isinstance(x, dict) and _key(x) == k)]))
    except ValueError: pass
    if had is not None:
        log("a build asked again this month: " + ("he dropped it, so it is not built" if drop else "it waits for the 1st; his card of this month stands (no second card)")); return
    NT.register("build_wait", on_answer=_on_wait_answer, on_default=_on_wait_default)
    repair = inputs.get("kind") == "repair"
    what = "A repair of a failed run" if repair else f"Your change \"{scrub(str(inputs.get('spec') or ''))[:160].strip()}\""
    rs = f"about Rs {est:,.0f}" if est is not None else "a few hundred rupees at most"
    hours = max(1, int((_first_of_next_month(now) - now).total_seconds() // 3600))
    y = holds_at(est, room, repair) if (again or repair) and room is not None else None
    try:
        if again:
            NT.send("build_wait", f"{what} could not be built on the 1st either: this month's budget does not hold it ({rs}). "
                    + (f"A budget of Rs {y:,} would; Set makes it your budget for this month and every month after, until you change it. " if y else f"No budget up to Rs {G.cells_most_inr():,.0f} holds it this month. ") + "If you do nothing, it is dropped.",
                    ([(f"Set {y:,}", f"BUDGETSET {y} {k}")] if y else []) + [("Drop it", f"DROP {k}")], tier="now", urgent=False,
                    default="dropped: it is not built", expires_h=AGAIN_CARD_H, dedupe_key=f"build_wait|{k}|{m}")
        elif repair and y:
            NT.send("build_wait", f"{what} waits: this month's budget does not hold it ({rs}). A budget of Rs {y:,} would, and it starts at once; "
                    "Set makes it your budget for this month and every month after, until you change it. If you do nothing, it is built on the 1st.",      # DUET 20 (14)
                    [(f"Set {y:,}", f"BUDGETSET {y} {k}"), ("Wait for the 1st", f"WAIT1ST {k}")], tier="now", urgent=False, default="built on the 1st", expires_h=hours,
                    dedupe_key=f"build_wait|{k}|{m}")
        else:
            NT.send("build_wait", f"{what} waits for the 1st. It costs {rs}, and a build never takes money a video still needs this month. It will be built on the 1st.",
                    [("Build on the 1st", f"WAIT1ST {k}"), ("Drop it", f"DROP {k}")], tier="now", urgent=False, default="built on the 1st", expires_h=hours,
                    dedupe_key=f"build_wait|{k}|{m}")
    except Exception as x: log(f"the card of a waiting build was not sent ({scrub(x)[:160]})", "WARN")
    log(f"a build waits for the 1st ({rs}): the month's build money does not hold it" + (" - the second month: his card asks" if again else ""))

def _card_this_month(k, m):
    """DUET 20 (4): this month's card of the waiting build k (its key build_wait|k|m) in any state (open, answered, lapsed, cleared), else None.
    A read that fails is None: the card is asked of notify, whose own key still keeps an open card single."""
    key = f"build_wait|{k}|{m}"
    try: return next((r for r in store().rows("Owner_Actions") if r.get("kind") == "build_wait" and str(r.get("dedupe_key") or "") == key), None)
    except Exception as e: log(f"this month's card of a waiting build was not read ({scrub(e)[:120]})", "WARN"); return None

def _dropped(row):
    """DUET 20 (4): did this card end in a drop - his tap "Drop it" (DROP <key>), or the second month's card's silence (its default drops it)?"""
    return str(row.get("answer") or "").upper().startswith("DROP") or (row.get("status") == "DEFAULTED" and str(row.get("default_action") or "").startswith("dropped"))

def _on_wait_answer(row, choice):
    c = str(choice).upper().split()
    if c and c[0] == "DROP" and len(c) > 1:
        from whatifs import notify as NT
        return "dropped: it will not be built" if _drop(str(choice).split()[1]) else NT.UNDONE + "it was no longer waiting"      # UPDATE2 D10 (20D finding 9)
    if c and c[0] == "BUDGETSET" and len(c) > 2:                                   # TO1 (b, g): his budget, as eleven's budget card sets it; then the build is asked at once
        from whatifs import eleven as EL
        said_ = EL._budget_answer(row, f"BUDGETSET {c[1]}")
        x = next((x for x in waiting() if x.get("key") == str(choice).split()[2]), None)
        if not said_.startswith("the month's budget is") or not x: return said_ if not x else said_ + "; the build still waits"
        return said_ + ("; the build started" if dispatch(BUILD_WF, dict(x.get("inputs") or {})) else "; the build still waits")
    return "it will be built on the 1st"

def _on_wait_default(row):
    """TO1 (b): his silence on the second month's card drops the build (it is told on the card: "If you do nothing, it is dropped"). Every other
    build_wait card's silence is "built on the 1st": nothing to do here."""
    from whatifs import notify as NT
    if not str(row.get("default_action") or "").startswith("dropped"): return
    k = str(row.get("dedupe_key") or "").split("|")[1] if str(row.get("dedupe_key") or "").count("|") >= 2 else ""
    NT.outcome(row, "dropped: it is not built" if k and _drop(k) else "it was no longer waiting")

def start_waiting(now=None):
    """The first tick of a later month starts what waited for the 1st, each through the door again (one still held waits for the next 1st, with
    its one card of that month). In his pause, or when the pause cannot be read, all of them stay as they are: every build of this list is paid.
    Returns the keys started."""
    if not S("BUILDS_ON", bool): return []
    now = now or now_utc(); m = now.strftime("%Y-%m"); out = []
    due = [x for x in waiting() if str(x.get("month") or "") < m]
    try:
        from whatifs import core, manage as MG
        if due and core.settings(refresh=True) and MG.paused(): return []      # the read of 22 Dec: the paused tick comes here too (machine_time.each_tick)
    except Exception as x: log(f"his pause was not read, so no waiting build is started ({scrub(x)[:120]})", "WARN"); return []
    for x in due:
        if dispatch(BUILD_WF, dict(x.get("inputs") or {})): out.append(x["key"])
    return out

def said(ok):
    """The words for a build asked: started, waiting for the 1st (the money door), or not started."""
    return "build started" if ok else ("it waits for the 1st: a build never takes money a video still needs this month" if LAST.get("held") else "build could not start")

def request_build(spec, kind="tweak", request="", max_turns=0, max_minutes=0):
    """An owner-ordered change (kind tweak|feature), a repair, or a build the organisation asked for by ticket (request = its build request id).
    Returns True when the build workflow was started."""
    LAST["held"] = False
    if not S("BUILDS_ON", bool): log("builds are switched off (BUILDS_ON)"); return False
    spec = str(spec).replace("<<<SPEC", "").replace("SPEC>>>", "")      # AF-L7a (audit M1 a): a spec never closes or reopens the prompt's markers
    inputs = {"spec": spec[:6000], "kind": kind if kind in ("tweak", "feature", "repair") else "tweak"}
    if request: inputs["request"] = str(request)[:40]
    if max_turns: inputs["max_turns"] = str(int(max_turns))      # v12 V4c step 17: sent only when set - a build started by his own hand runs as today
    if max_minutes: inputs["max_minutes"] = str(int(max_minutes))
    what = "repair" if kind == "repair" else "build"
    try: ok, why = MT.room(what)                            # PR10: a change and its tests start only when the month's machine time carries them
    except Exception: ok, why = True, ""                    # a room check that fails never holds anything
    if not ok: MT.held(what, why, None if (kind == "repair" or request) else inputs); return False      # a repair is asked again by the next failure, a ticket build by its ticket; an order of his is kept and started by the tick
    return dispatch("claude-build.yml", inputs)

SUITE_JOB = "guard_and_rehearsal"          # PR10: Checks begins with a one-minute job (already_green); a commit is green only once the suite's own check run exists (a skipped one counts: the tree rule skipped it)

def commit_state(sha):
    """'green' | 'red' | 'pending' for the check runs of one commit (FAKE: green)."""
    if FAKE: return "green"
    import requests
    runs = _read(requests.get(f"{API}/repos/{env('GH_REPO')}/commits/{sha}/check-runs", headers=_h(), params={"per_page": 100}, timeout=30), "check-runs", need="check_runs")["check_runs"] if sha else []
    if not runs or not all(r.get("status") == "completed" for r in runs): return "pending"
    if not any(str(r.get("name") or "").startswith(SUITE_JOB) for r in runs): return "pending"
    return "green" if all(r.get("conclusion") in ("success", "skipped", "neutral") for r in runs) else "red"

def pr_files(n):
    """The real diff of pull request n: [{'filename', 'status', 'additions', 'deletions', 'patch'}] (FAKE: nothing, so nothing merges by itself)."""
    if FAKE: return []
    import requests
    r = requests.get(f"{API}/repos/{env('GH_REPO')}/pulls/{n}/files?per_page=100", headers=_h(), timeout=30)
    if r.status_code >= 300: log(f"diff of #{n} not read: {r.status_code}", "WARN"); return []
    fs = r.json() if isinstance(r.json(), list) else []
    return [] if len(fs) >= 100 else [{k: f.get(k) for k in ("filename", "status", "additions", "deletions", "patch")} for f in fs]

def pr_state(n):
    """{'mergeable', 'checks': 'green|red|pending', 'merged', 'head', 'cross'} for pull request n (FAKE: green). `cross` (AF-L7a, audit M2): the head
    branch lives in another repository (a fork, or a head repository GitHub no longer names) - such a change is never merged from here."""
    if FAKE: return {"mergeable": True, "checks": "green", "merged": False, "head": "fake", "state": "open", "merge_sha": "", "cross": False}
    import requests
    repo = env("GH_REPO"); pr = _read(requests.get(f"{API}/repos/{repo}/pulls/{n}", headers=_h(), timeout=30), f"pull request #{n}", need="head")
    sha = (pr.get("head") or {}).get("sha", "")
    cross = str(((pr.get("head") or {}).get("repo") or {}).get("full_name") or "").lower() != repo.lower()
    return {"mergeable": pr.get("mergeable"), "checks": commit_state(sha), "merged": bool(pr.get("merged")), "head": sha, "state": str(pr.get("state") or ""),
            "merge_sha": str(pr.get("merge_commit_sha") or "") if pr.get("merged") else "", "cross": cross}

def _read(r, what, need=""):
    """TO2 (REVIEW1 area 3 #7, Duet job 16 M1): GitHub's answer to a read, as a dict - an answer of 300 or more (a token that may not read: 401, 403,
    404) RAISES ("GitHub said <code> ..."), so it is never taken for an open pull request, pending checks or a fork: the sweep keeps the card
    (could not look), a Merge tap says GitHub refused it."""
    if r.status_code >= 300: raise RuntimeError(f"could not read {what}: GitHub said {r.status_code}: {str(getattr(r, 'text', ''))[:80]}")
    try: b = r.json()
    except ValueError: b = None
    if not isinstance(b, dict) or (need and need not in b):       # the desk's TO2 ruling: an EMPTY answer is not an answer either - never "no pull request" or "green"
        raise RuntimeError(f"could not read {what}: GitHub's answer has no {need or 'body'}")
    return b

def merge_pr(n, why="owner"):
    """Squash-merge pull request n when every check is green. Returns (ok, message)."""
    try: st = pr_state(n)
    except Exception as e: return False, f"#{n} not merged: {scrub(e)[:160]}"      # TO2: a read GitHub refused (_read) is said, never a fork or pending
    if st.get("merged"): return True, f"#{n} was already merged"
    if st.get("cross"): return False, f"#{n} not merged: its branch lives in another repository (a fork); open it and read it yourself"      # AF-L7a (audit M2)
    if st.get("checks") != "green": return False, f"#{n} not merged: checks are {st.get('checks')}"
    if FAKE: log(f"FAKE merge #{n} ({why})"); return True, f"merged #{n} (fake)"
    import requests
    r = requests.put(f"{API}/repos/{env('GH_REPO')}/pulls/{n}/merge", headers=_h(), json={"merge_method": "squash"}, timeout=30)
    if r.status_code >= 300: return False, f"#{n} not merged: GitHub said {r.status_code} {r.text[:120]}"
    log(f"merged #{n} ({why}); the next Pipeline run uses the new code"); return True, f"merged #{n}"

def close_pr(n):
    if FAKE: return True
    import requests
    r = requests.patch(f"{API}/repos/{env('GH_REPO')}/pulls/{n}", headers=_h(), json={"state": "closed"}, timeout=30)
    return r.status_code < 300

# ------------------------------------------------------------------ K12 (MEND list; his item 625): a Merge card lives exactly as long as its pull request is open
def _plain(msg):
    """GitHub's reason for a refused merge, in plain words."""
    m = str(msg or "")
    if "checks are pending" in m: return "its checks are still running"
    if "checks are red" in m: return "a check failed"
    if "another repository" in m: return "its branch lives in another repository (a fork)"
    if "GitHub said" in m: return "GitHub refused it (" + m.split("GitHub said", 1)[1].strip()[:80] + ")"
    return m[:100] or "GitHub did not say why"

def _cards(n):
    """The open Merge cards of pull request n - the WHOLE number (#1 never matches #10 to #19)."""
    from whatifs import notify as NT
    return [r for r in NT.open_rows() if r.get("kind") == "build_ready" and (str(r.get("text_ref") or "").strip() or _pr_of(r)) == str(n)]

def _keep_open(row, why=None, hours="keep", default=None):
    """The card stays (or is open again), with GitHub's reason on it when `why` is given. `hours`: "keep" = its clock as it was; a number = its default
    is tried again then; 0 = no clock (it waits while its pull request is open; the tick's sweep closes it when GitHub merged or closed it).
    `default` (TO2): the card's default from now on (a held tweak: it waits; it no longer merges by itself)."""
    import re, datetime as dt
    upd = {"status": "OPEN", "answered_at": "", "answer": ""}
    if why: upd["text"] = re.sub(r" Not merged yet: .*$", "", str(row.get("text") or ""), flags=re.S) + f" Not merged yet: {why}."      # TO2: the reason is always last (a file name's dot never keeps an old one)
    if default: upd["default_action"] = default
    if hours != "keep": upd["expires_at"] = (now_utc() + dt.timedelta(hours=float(hours))).strftime("%Y-%m-%dT%H:%M:%SZ") if hours else ""
    store().update("Owner_Actions", "id", row["id"], upd)

def _close(row, said, channel="self"):
    store().update("Owner_Actions", "id", row["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": str(said)[:120], "channel": channel})

def tap(n, head, channel="dash"):
    """His Merge / Reject on pull request n from any screen: the card closes ONLY when GitHub really merged (or closed) it; refused = every card of
    that number stays open with GitHub's reason. Returns (ok, message)."""
    if str(head).upper() == "MERGE": ok, msg = merge_pr(n, f"{channel} tap")
    else: ok = bool(close_pr(n)); msg = f"closed #{n}" if ok else f"#{n} could not be closed"
    for r in _cards(n):
        if ok: _close(r, str(head).upper(), channel)
        else: _keep_open(r, _plain(msg))
    return bool(ok), msg if ok else f"#{n} is not merged: {_plain(msg)} - the card stays open"

FAKE_GH = {"pulls": {}, "main": []}      # JOB 23: what the offline GitHub answers - pulls: n -> {"state", "merged"} or "refused"; main: the newest commit messages on main

def _pull(n):
    """Pull request n's own record (merged, state) - never its check runs, which a token may not read (403) while it reads the pull request."""
    if FAKE:
        p = FAKE_GH["pulls"].get(str(n))
        if p == "refused": raise RuntimeError(f"could not read pull request #{n}: GitHub said 403")
        return p or {"state": "open", "merged": False}
    import requests
    return _read(requests.get(f"{API}/repos/{env('GH_REPO')}/pulls/{n}", headers=_h(), timeout=30), f"pull request #{n}", need="state")

def _main_messages():
    """The messages of main's newest 100 commits."""
    if FAKE:
        if FAKE_GH["main"] == "refused": raise RuntimeError("could not read main: GitHub said 403")
        return list(FAKE_GH["main"])
    import requests
    r = requests.get(f"{API}/repos/{env('GH_REPO')}/commits", headers=_h(), params={"sha": "main", "per_page": 100}, timeout=30)
    if r.status_code >= 300: raise RuntimeError(f"could not read main: GitHub said {r.status_code}")
    b = r.json()
    if not isinstance(b, list): raise RuntimeError("could not read main: GitHub's answer has no commits")
    return [str((c.get("commit") or {}).get("message") or "") for c in b if isinstance(c, dict)]

def pr_settled(n):
    """JOB 23: is pull request n settled by any route? Its own record first ("merged on GitHub", "closed on GitHub"); when even that is refused,
    whether main already holds it (a commit named "(#n)" or "Merge pull request #n"): "its change is already in main". "" = open, or could not look."""
    n = str(n).lstrip("#")
    try:
        p = _pull(n)
        if p.get("merged"): return "merged on GitHub"
        return "closed on GitHub" if str(p.get("state") or "").lower() == "closed" else ""
    except Exception as e: log(f"#{n}: the pull request was not read ({scrub(e)[:100]}) - main is read instead", "WARN")
    try: msgs = _main_messages()
    except Exception as e: log(f"#{n}: main was not read either ({scrub(e)[:100]}) - its card stays", "WARN"); return ""
    rx = re.compile(rf"(\(#{n}\)|Merge pull request #{n}\b)")
    return "its change is already in main" if any(rx.search(m.split("\n", 1)[0]) for m in msgs) else ""

def sweep():
    """K12: at every tick each open Merge card asks GitHub once: a pull request merged or closed on GitHub by any route closes its card with one plain
    line; an open one keeps it. JOB 23: when the full read fails (a token that may not read check runs: 403) it reads the pull request's own record
    (`pr_settled`), and main when even that is refused; GitHub unread = the card stays (could not look). Free: one or two GitHub reads per open pull request. Returns cards closed."""
    seen, n_ = {}, 0
    for r in _cards_all():
        n = str(r.get("text_ref") or "").strip() or _pr_of(r)
        if not n: continue
        if n not in seen:
            try:
                s = pr_state(n)
                seen[n] = "merged on GitHub" if s.get("merged") else "closed on GitHub" if str(s.get("state") or "").lower() == "closed" else ""
                if not seen[n] and s.get("checks") == "red" and "Not merged yet:" not in str(r.get("text") or ""): _keep_open(r, _plain("checks are red"))      # desk I1: a change whose tests failed says so on its card, before he taps
            except Exception as e:                                       # JOB 23: check runs refused (403) must not keep a merged change's card for ever
                log(f"#{n}: GitHub's full read failed ({scrub(e)[:100]}) - the pull request's own record is read", "WARN"); seen[n] = pr_settled(n)
        if seen[n]: _close(r, seen[n]); n_ += 1
    return n_

def _cards_all():
    from whatifs import notify as NT
    return [r for r in NT.open_rows() if r.get("kind") == "build_ready"]

def _on_answer(row, choice):
    n = str(row.get("text_ref") or "").strip() or _pr_of(row)
    c = str(choice).upper()
    if c.startswith(("MERGE", "REJECT")):                            # K12: closed only when it really happened; refused = open again with GitHub's reason (the pattern of contract._ran)
        ok, msg = tap(n, "MERGE" if c.startswith("MERGE") else "REJECT", str(row.get("channel") or "self"))
        if not ok: _keep_open(next((r for r in store().rows("Owner_Actions") if r.get("id") == row.get("id")), row), msg.split(" is not merged: ", 1)[-1].rsplit(" - the card", 1)[0])
        return msg
    return "recorded"

def _pr_of(row):
    import re
    m = re.search(r"#(\d+)", str(row.get("text") or "")); return m.group(1) if m else ""

def _guarded(files):
    """AF-L7a (audit M1 b): the changed files that never merge by themselves - anything under .github/ or tools/, and every file on tools/repair.py's PROTECTED list."""
    from tools.repair import PROTECTED
    names = [str((f or {}).get("filename") or "").replace("\\", "/") for f in files or []]
    return [p for p in names if p.startswith((".github/", "tools/")) or p in PROTECTED]

MERGE_CARD_DAYS = 7          # TO2 (REVIEW1 area 3 #4, Duet job 16 M8): a change he has not answered lives this long - then it is closed on GitHub and its card with it

def _left_h(row):
    """Hours a Merge card (and its change) still has of its MERGE_CARD_DAYS, counted from the card's own `created`; a card without one: the whole span."""
    from whatifs.core import parse_iso
    t = parse_iso(row.get("created"))
    return max(0.0, MERGE_CARD_DAYS * 24 - ((now_utc() - t).total_seconds() / 3600 if t else 0.0))

def _expire(row, n):
    """TO2: the card's MERGE_CARD_DAYS are over and he never answered - "expires after 7 days" is what happens: the pull request is closed on GitHub (its
    branch kept) and the card closes with one plain line. A change GitHub shows merged or closed meanwhile is said as it is; a close GitHub refused keeps
    the card open with the reason, tried again in 24 h (never "ran by default" for a close that did not happen)."""
    from whatifs import notify as NT
    try: s = pr_state(n)
    except Exception: s = None
    if s and s.get("merged"): NT.outcome(row, "merged on GitHub"); return
    if s and str(s.get("state") or "").lower() == "closed": NT.outcome(row, "closed on GitHub"); return
    if close_pr(n):
        log(f"#{n} closed: no answer in {MERGE_CARD_DAYS} days"); NT.outcome(row, f"closed after {MERGE_CARD_DAYS} days with no answer: change #{n} is not merged"); return
    _keep_open(row, "GitHub did not close it yet", hours=24)

def _on_default(row):
    """Decision 11: a TWEAK the owner ordered merges by itself 24 h after every check is green; features and repairs only wait - each at most
    MERGE_CARD_DAYS from its card, then the change is closed and the card with it (TO2: "expires after 7 days" is true).
    AF-L7a (audit M1 b): a tweak whose real diff touches a guarded file (_guarded) never merges by itself - its ONE card stays open for his tap with
    the reason (TO2, Duet job 16 M5: never a second card beside a row that reads "ran by default: auto-merge")."""
    n = _pr_of(row)
    if _left_h(row) <= 0: return _expire(row, n)
    if str(row.get("default_action") or "").startswith("auto-merge"):
        files = pr_files(n)
        held = _guarded(files) or ([] if FAKE or files else ["its whole diff (GitHub did not give it: unreadable or 100+ files)"])      # real mode: an unread diff never merges by itself
        if held:
            log(f"#{n} is not merged by itself: it changes {', '.join(held[:3])}", "WARN")
            _keep_open(row, f"it changes {', '.join(held[:3])} (workflows, tools or a guarded file), so it never merges by itself - tap Merge when you want it live",
                       hours=_left_h(row), default="waits; expires after 7 days")
            return
        ok, msg = merge_pr(n, "auto-merge after 24 h green (decision 11)"); log(msg)
        from whatifs import notify as NT
        if ok: NT.outcome(row, f"merged #{n} by itself after 24 h green"); return
        _keep_open(row, _plain(msg), hours=min(24.0, _left_h(row))); return      # K12: a merge GitHub refused never reads "ran by default" - the card is open again with the reason, tried again in 24 h
    from whatifs import notify as NT
    try: s = pr_state(n)                                              # K12: a card never expires while its pull request is open - inside its MERGE_CARD_DAYS
    except Exception: s = None
    if s and s.get("merged"): NT.outcome(row, "merged on GitHub")
    elif s and str(s.get("state") or "").lower() == "closed": NT.outcome(row, "closed on GitHub")
    else: _keep_open(row, hours=_left_h(row))                        # open (or GitHub unread): it waits for his tap or the sweep until its MERGE_CARD_DAYS end

def build_ready(pr, kind, branch="", request="", note="", minutes="", stopped=""):
    """Called by claude-build.yml once the pull request exists: one owner message with Merge / Reject (notify, 'now' tier). A build the organisation
    asked for by ticket (request) is handed to the Execution Engine instead: it follows the checks, merges inside its narrow scope by itself and asks
    the owner only for what is outside it (then with `note` = why)."""
    from whatifs import notify as NT
    if request:
        from whatifs.org import execute as EXE
        if EXE.build_opened(request, pr, branch, **({"minutes": minutes, "stopped": stopped} if str(minutes).strip() else {})): return f"pull request #{pr} belongs to build request {request}: the Execution Engine follows it"
    NT.register("build_ready", on_answer=_on_answer, on_default=_on_default)
    tweak = kind == "tweak" and S("AUTO_MERGE_TWEAKS_ON", bool) and not note
    text = f"Change #{pr} ({kind}) is built and its checks are running. " + ("It merges by itself 24 h after every check is green unless you stop it." if tweak else "Tap Merge when you want it live.") + (f" {note}" if note else "")
    return NT.send("build_ready", text, [("Merge", f"MERGE #{pr}"), ("Reject", f"REJECT #{pr}")], tier="now", urgent=False,
                   default="auto-merge after 24 h green" if tweak else "waits; expires after 7 days", expires_h=24 if tweak else 24 * 7, dedupe_key=f"build|{pr}")

# ------------------------------------------------------------------ SAFECHANGE 5 (desk, 22 Dec 2026): a merged change that turned out bad - one card, one tap "Go back"
NOT_CODE = r"""Sheets busy after retries|credit is empty|images failed|quota|(sign-in failed \(|sheets |fal submit |claude |gemini |youtube (start|chunk) |reschedule failed |http |status[ :=]+)(401|403|429|500|502|503|504|529)\b|overloaded|rate limit|Google sign-in failed|timed out|policy risk|not public yet|uploadLimitExceeded|forbidden|monthly budget|budget cap|scout failed|all models failed|fact check|character voice|No space left|pre-flight|slot .* already has"""          # repair.yml's own list (a test holds the two together): a provider that is down is no fault of the code

def _merges():
    """main's newest 100 commits, newest first: [{n (its pull request, "" = none), sha, before, at, title, back (the numbers it takes back)}]."""
    from tools import newest as NW
    out = []
    for c in NW._api("GET", "commits?sha=main&per_page=100"):
        m = str(c["commit"]["message"]); top = m.split("\n", 1)[0]; back = re.search(r"(?m)^Go back: changes? ((?:#\d+(?:, )?)+)", m)
        n = re.findall(r"\(#(\d+)\)", top)[-1:] or re.findall(r"^Merge pull request #(\d+)\b", top)
        out.append({"n": (n or [""])[0], "sha": c["sha"], "before": (c.get("parents") or [{}])[0].get("sha", ""), "at": str(c["commit"]["committer"]["date"]), "title": re.sub(r"\s*\(#\d+\)$", "", top)[:80], "back": re.findall(r"\d+", back.group(1)) if back else []})
    return out

def _way_back(n, log_=None):
    """(the changes that go out together, oldest first; the files as they were before change n). A later change that touched one of these files goes out with it: nothing is mixed by a guess."""
    from tools import newest as NW
    log_ = log_ or _merges(); i = next(k for k, c in enumerate(log_) if c["n"] == str(n)); held = {}
    def files(sha):
        if sha not in held:
            t = NW._api("GET", f"git/trees/{sha}?recursive=1")
            if t.get("truncated"): raise RuntimeError("GitHub did not list every file")
            held[sha] = {e["path"]: (e["mode"], e["sha"]) for e in t["tree"] if e["type"] == "blob"}
        return held[sha]
    def touched(c): a, b = files(c["before"]), files(c["sha"]); return {p for p in {*a, *b} if a.get(p) != b.get(p)}
    out, paths, grew = [log_[i]], touched(log_[i]), True
    while grew:
        grew = False
        for c in reversed(log_[:i]):
            if c not in out and touched(c) & paths: out.append(c); paths |= touched(c); grew = True
    was, now_ = files(log_[i]["before"]), files(log_[0]["sha"])
    return sorted(out, key=lambda c: -log_.index(c)), [{"path": p, "mode": (was.get(p) or now_[p])[0], "type": "blob", "sha": was[p][1] if p in was else None} for p in sorted(paths) if was.get(p) != now_.get(p)]

def went_bad(what, good, bad):
    """The newest change merged between two moments (it worked at `good`, it was bad at `bad`) = ONE card for ever with ONE tap. "" = no change came in between, or it could not be looked at."""
    from whatifs import notify as NT
    if not S("GO_BACK_ON", bool): return ""
    try:
        log_ = _merges(); gone = {x for c in log_ for x in c["back"]}
        c = next((c for c in log_ if c["n"] and not c["back"] and c["n"] not in gone and good < c["at"] <= bad), None)
        if not c or any(str(r.get("dedupe_key") or "") == f"goback|{c['n']}" for r in store().rows("Owner_Actions")): return ""
        more = [f"#{x['n']}" if x["n"] else x["title"] for x in _way_back(c["n"], log_)[0][1:]]
    except Exception as e: log(f"the change before this fault was not looked up ({scrub(e)[:140]})", "WARN"); return ""
    ensure_registered()
    return NT.send("go_back", f"{what} Before that, change #{c['n']} ({c['title']}) came into the pipeline, and it may be the cause. \"Go back\" makes the change that takes it out again, for Rs 0; it goes in after its checks and your Merge."
                   + (f" {', '.join(more)} changed the same files later and would go out with it." if more else ""), [("Go back", f"GOBACK {c['n']}")], tier="now", urgent=False,
                   default="it stays as it is", expires_h=24 * 14, dedupe_key=f"goback|{c['n']}")

def short_lost(ep, err, now):
    """A new Short was lost to an error of the code (shorts2.run): the first one after a merge, and the Short before it was made = the card above."""
    prev = max((r for r in store().rows("Specials") if r.get("kind") == "short" and r.get("id") != ep), key=lambda r: str(r.get("ts") or ""), default=None)
    if not prev or not prev.get("made") or re.search(NOT_CODE, str(err), re.I): return ""
    return went_bad(f"The first new Short after a change of the pipeline was lost to an error ({scrub(err)[:90]}).", str(prev["ts"]), iso(now))

def go_back(n):
    """Change #n taken out of main as ONE pull request, its checks started, and its Merge card. Returns the pull request's number, or the words why there is none to make."""
    from tools import newest as NW
    old = next((p["number"] for p in NW._api("GET", "pulls?state=open&per_page=100") if str((p.get("head") or {}).get("ref") or "").startswith(f"claude/back-{n}-")), None)
    if old: return f"the way back is change #{old}: it waits for your Merge"
    out, files = _way_back(n); names = ", ".join(f"#{c['n']}" for c in out if c["n"]); title = f"Go back: change{'s' if names.count('#') > 1 else ''} {names}"; br = f"claude/back-{n}-{now_utc():%Y%m%d%H%M}"
    if not files: return f"change #{n} is out already"
    pr = NW.propose(br, title, f"Takes {names} out again: every file it touched is as it was before.\n\n" + "\n".join(f"- {c['sha'][:12]} {c['title']}" for c in out) + "\n\nCost: Rs 0. To undo: revert this pull request.", files)
    build_ready(pr, f"the way back from {names}", br); return f"change #{pr} takes {names} out; its checks are running, then it waits for your Merge"

def _on_back(row, choice):
    from whatifs import notify as NT
    try: return go_back(re.sub(r"\D", "", str(choice)))
    except Exception as e:                                           # as a Merge GitHub refused (K12): said, and the card is open again
        _keep_open(next((r for r in store().rows("Owner_Actions") if r.get("id") == row.get("id")), row)); return NT.UNDONE + f"the way back could not be made ({scrub(e)[:120]})"

NT_REGISTERED = False
def ensure_registered():
    global NT_REGISTERED
    if not NT_REGISTERED:
        from whatifs import notify as NT
        NT.register("build_ready", on_answer=_on_answer, on_default=_on_default); NT.register("build_wait", on_answer=_on_wait_answer, on_default=_on_wait_default); NT.register("go_back", on_answer=_on_back); NT_REGISTERED = True
