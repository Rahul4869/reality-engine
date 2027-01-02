"""Owner builds and repairs through Claude Code in GitHub Actions (claude-build workflow) and the Merge / Reject / auto-merge rules. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, json, re, uuid
from whatifs.core import S, log, env, iso, store, scrub, FAKE, set_setting, now_utc, count_in
from whatifs import machine_time as MT          # PR10 R5 (M3): outside the room check's try (machine_time imports builds only inside each_tick: no circle)

API = "https://api.github.com"

_EXPIRED = [False]      # JOB K22: GitHub refused his GH_MERGE_TOKEN as no key at all (_his_key): the run's own key serves

def _h(tok="", own=False):
    tok = tok or (not own and not _EXPIRED[0] and env("GH_MERGE_TOKEN")) or env("GH_ACTIONS_TOKEN") or env("GH_TOKEN")      # v11.1: the tick's own token (actions: write only)
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}

def busy(r):
    """2 Jan 2027: did GitHub refuse for no other reason than that too much was asked this hour (403 or 429, its rate limit)? No key is wrong then: it passes by itself, the next run asks again."""
    return r.status_code in (403, 429) and (str((getattr(r, "headers", None) or {}).get("x-ratelimit-remaining")) == "0" or "rate limit" in str(getattr(r, "text", "") or "").lower())

def either(call):
    """30 Dec 2026: one request of GitHub, call(headers). The merge key refused (401 / 403: it ran out, or lacks the right) = the same request once more with the job's own working token, before anything stops."""
    r = call(_h()); own = env("GH_ACTIONS_TOKEN") or env("GH_TOKEN")
    if r.status_code in (401, 403, 429) and env("GH_MERGE_TOKEN") and own and own != env("GH_MERGE_TOKEN"):
        log(f"GitHub refused the merge key ({r.status_code}): asked again with this job's own token", "WARN"); r = call(_h(own=True))
    return r

def dispatch(workflow, inputs, ref="main"):
    """Start a workflow (workflow_dispatch). Returns True when GitHub accepted it. Item 630 (TOOLS I2, AMENDMENT 1): a build (BUILD_WF) passes the
    build money door first (_priced): held, it waits for the 1st (wait) and nothing starts; started, it carries its model and its hard cap, and its
    Cost_Log row is written (_book). Every other workflow is started as before."""
    est = None
    if workflow == "checks.yml" and MT.suite_full(): inputs = dict(inputs, road="full")      # M11: private and the month has the money to spare - else Checks runs the bitten tests there
    if workflow == BUILD_WF:
        LAST["held"] = False
        if not _machine_room(inputs): return False
        go = _priced(inputs)
        if go is None: return False
        inputs, est = go
    if not FAKE: _his_key()
    if FAKE: log(f"FAKE dispatch {workflow} {json.dumps(inputs)[:120]}"); ok = True
    else:
        import requests
        try: r = either(lambda h: requests.post(f"{API}/repos/{env('GH_REPO')}/actions/workflows/{workflow}/dispatches", headers=h, json={"ref": ref, "inputs": inputs}, timeout=30))
        except requests.RequestException as e: log(f"dispatch {workflow}: no answer ({type(e).__name__})", "WARN"); _unanswered(workflow); return False
        ok = r.status_code < 300
        if not ok: log(f"dispatch {workflow} failed {r.status_code}: {r.text[:160]}", "WARN"); _unanswered(workflow) if busy(r) else _refused(workflow, r.status_code)      # too many questions this hour is no fault of a key: told as an answer that did not come, from the second in a row
    if ok: _accepted(workflow)
    if ok and est is not None: _book(inputs, est)
    return ok

HIS_KEY = "expiry|hiskey"      # not under REFUSED_KEY: its headline would say a job was not started. 1 Jan 2027: a card by one road, never in the quiet hours: nothing is lost by the morning
def his_key_expired():
    """True = GitHub refuses GH_MERGE_TOKEN as no key at all (asked now)."""
    if not FAKE: _his_key()
    return _EXPIRED[0]

def _his_key():
    """His key expires (a year at most) and every start of a film went with it. Asked before a start: refused (401) = the run's own key starts the jobs and ONE line says which to renew; it leaves when his key works. Never raises."""
    his, own = env("GH_MERGE_TOKEN"), env("GH_ACTIONS_TOKEN") or env("GH_TOKEN")
    if not (his and own) or own == his: return      # as either(): there is a second key to start with
    try:
        import requests
        from whatifs import notify as NT
        code = requests.get(f"{API}/repos/{env('GH_REPO')}", headers=_h(his), timeout=15).status_code
        if code not in (200, 401): return
        _EXPIRED[0] = code == 401
        if _EXPIRED[0]:
            NT.send("expiry", "Your GitHub key no longer works. Until you make a new one, no new long film is begun and your Merge button does not work. Shorts and finished films go on. "      # true as long as special.yml may only read: its own key cannot start the drawing machines (setfilm.start asks before a film is paid for)
                    "Make a new key on GitHub (Settings, Developer settings), without an end date, and save it as the secret GH_MERGE_TOKEN.", tier="now", default="Shorts go on; no new long film is begun until the new key is there", dedupe_key=HIS_KEY)
        elif any(x.get("dedupe_key") == HIS_KEY for x in NT.open_rows()): NT.close_key(HIS_KEY, "your GitHub key works again")
    except Exception as x: log(f"the GitHub key was not asked about: {scrub(x)[:120]}", "WARN")

def _machine_room(inputs):
    """M11: every build meets the machine's door here too (one that waited for the 1st, one a card starts): refused, it stays where it waits and he is told."""
    what = "repair" if str(inputs.get("kind")) == "repair" else "build"
    try: ok, why = MT.room(what)
    except Exception: return True          # a room check that fails never holds anything
    if not ok: LAST["held"] = True; MT.held(what, why)
    return ok

# ------------------------------------------------------------------ TO2 (REVIEW1 area 3 #7, Duet job 15 F11 / job 16 M1): GitHub's refusals are never silent
REFUSED_WHAT = {"special.yml": "the job that makes the films and the Shorts", "claude-build.yml": "a build of a change or a repair",
                "fix.yml": "your fix request", "sheets.yml": "the character pictures job", "preview.yml": "the preview job", "preprod.yml": "pre-production (the writing of the next long video ahead of its slot)", "checks.yml": "the checks of a merged change",
                "lookahead.yml": "the monthly look at a day still to come"}
REFUSED_KEY = "pipeline_stop|github|"      # one alarm a workflow GitHub refuses to start; it closes by itself at the first start GitHub accepts

def _starts(workflow, n):
    """Cell STARTS_UNANSWERED: how many starts of this job in a row got no answer (n = None: one more; 0: it was answered)."""
    try: d = json.loads(S("STARTS_UNANSWERED") or "{}")
    except ValueError: d = {}
    d = d if isinstance(d, dict) else {}; was = count_in(d.get(workflow)); d[workflow] = was + 1 if n is None else n
    if d[workflow] != was: set_setting("STARTS_UNANSWERED", json.dumps({k: v for k, v in d.items() if v}))
    return d[workflow]

def _unanswered(workflow):
    """24 Dec 2026 (51 Shorts in a row were not started, a WARN line each): one dropped line is no fault, the second in a row is told like a refusal."""
    if _starts(workflow, None) >= 2: _refused(workflow, None)

def _refused(workflow, code):
    """A start GitHub refused (an answer of 300 or more; None: it did not answer): ONE alarm a workflow says what does not run and why, in plain words - never only a WARN line.
    The tick tries again at its next run; the alarm stays one row (its key) and leaves by itself when a start is accepted (_accepted). Never raises."""
    try:
        from whatifs import notify as NT
        what = REFUSED_WHAT.get(workflow, f"the job {workflow}")
        NT.send("pipeline_stop", (f"GitHub did not answer when it was asked to start {what}, more than once in a row. Until it answers, that job does not run; the pipeline asks again at every run. "
                "This is nearly always a fault at GitHub that passes. This message leaves by itself once a start is taken." if code is None else
                f"GitHub refused to start {what} (it answered {int(code)}). Until GitHub accepts, it does not run; the pipeline asks again at every run. "
                "The usual cause is the pipeline's GitHub key: expired, or missing a right. This message leaves by itself once GitHub accepts."),
                tier="now", urgent=True, dedupe_key=REFUSED_KEY + workflow)
    except Exception as x: log(f"the refused start of {workflow} was not told: {scrub(x)[:120]}", "WARN")

def _accepted(workflow):
    """A start GitHub accepted closes the alarm of an earlier refusal of the same workflow (FACE2 F5: the point that saw the cause gone closes it)."""
    try:
        from whatifs import notify as NT
        _starts(workflow, 0)
        if any(r.get("dedupe_key") == REFUSED_KEY + workflow for r in NT.open_rows()): NT.close_key(REFUSED_KEY + workflow, "GitHub accepted the start")
    except Exception as x: log(f"the refusal alarm of {workflow} was not closed: {scrub(x)[:120]}", "WARN")

# ------------------------------------------------------------------ item 630 (TOOLS I2, AMENDMENT 1): the build's money - a maintenance job on the pay-per-use key
BUILD_WF = "claude-build.yml"
LAST = {"held": False, "month": False}          # month: the last build priced is paid from the month's own room (_month_room). held: the last build asked was held by the money door (it waits for the 1st): the callers' words say so
_MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-\[\]]{0,79}$")      # a model id reaches the workflow's command line: nothing else passes

def est_inr():
    """One build's estimate in rupees, read from the one cost model (costguard.lines('build'))."""
    from whatifs import costguard as CG
    return CG.total(CG.lines("build"))

def _model_class():
    """BUILD_MODEL's class (sonnet, opus, haiku, fable), any other word = sonnet. The builder is handed this short name, never an id: Claude Code knows its own short names and takes the newest model it can
    speak to, while an id of our live list can be newer than the Claude Code the action installs (2 Jan 2027: 2.1.345 was handed Sonnet 5.6, and the repair ended after 357 ms)."""
    from whatifs import models as M
    role = str(S("BUILD_MODEL") or "").strip().lower(); return role if role in M.CLAUDE_FAMILIES else "sonnet"

def _model_id():
    """The live id of that class (tab Models), for the cost row alone; '' = none found."""
    try:
        from whatifs import models as M
        mid = str(M.model(_model_class()) or "")
    except Exception as x: log(f"the build's model was not read ({scrub(x)[:120]}): its cost row names the class", "WARN"); mid = ""
    return mid if _MODEL_ID.match(mid) else ""

REPAIR_SPEC = "REPAIR."      # tools/repair.py's spec of a failed run starts so (its traceback follows)
STOPS_FILMS = REPAIR_SPEC + " It stops the films."      # ... and so when the job that failed makes or posts them (tools/repair.py FILM_JOBS): such a repair does not wait for the 1st (_month_room)
MONTH_REPAIRS = 2            # ... at most so many a month

def _month_repairs():
    """How many repairs of this month were paid from the month's own room (cell REPAIRS_FROM_MONTH: "2027-01|1")."""
    m, _, n = str(S("REPAIRS_FROM_MONTH") or "").partition("|"); return count_in(n) if m == now_utc().strftime("%Y-%m") else 0

def _month_room(inputs):
    """24 Dec 2026: what a repair of a fault that stops the films may take when the small build money does not hold it: what the month still has for films, with the maintenance part - all of it inside the cap
    (governor.production_room_inr keeps the other pockets out). 0.0 for every other build, and after MONTH_REPAIRS of them this month."""
    from whatifs import governor as G
    if str(inputs.get("kind")) != "repair" or not str(inputs.get("spec") or "").startswith(STOPS_FILMS) or _month_repairs() >= MONTH_REPAIRS or G.monthly_cap_reached(maintenance=True): return 0.0
    return max(0.0, G.production_room_inr() + G.maint_inr() - G.build_reserve_used_inr())

def _credit_room(inputs):
    """2 Jan 2027: what a repair may take of an OPEN free Claude credit: its rest above CREDIT_FLOOR_INR, inside what the credit may cover this month (past that its rupees are the month's own again). 0.0 for every other build,
    with no open line, or with the month's money at its end: then every rule is as it was, to the rupee."""
    from whatifs import governor as G
    from whatifs.org import finance as FIN
    if str(inputs.get("kind")) != "repair" or not (c := FIN.lane()) or G.monthly_cap_reached(maintenance=True): return 0.0
    return max(0.0, min(c["left_inr"] - S("CREDIT_FLOOR_INR", float), S("CREDIT_COVER_MONTH_MAX_INR", float) - FIN.cover()))

def _is_drill(inputs):
    """The practice fault, started by hand only."""
    from tools.repair import DRILL
    return f"File most likely at fault: {DRILL}." in str(inputs.get("spec") or "")

def never_began(bill):
    """Did the build of this bill end without one word of its builder (its settled row says 0)? Then nothing was tried (2 Jan 2027: such a start held the same true fault back for seven days)."""
    from whatifs.core import row_usd
    r = next((r for r in store().rows("Cost_Log") if str(r.get("cid") or "") == bill and r.get("item") == "build_claude"), None) if bill else None
    return bool(r) and r.get("basis") == PAID and row_usd(r) == 0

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
    or None when the month's build money does not hold the estimate (nor, for a repair of what stops the films, the month's own room: _month_room): then it waits for the 1st (wait). A door that cannot read holds too."""
    try:
        from whatifs import governor as G
        est = est_inr(); room = G.build_room_inr(repair=str(inputs.get("kind")) == "repair"); LAST["month"] = False
        if est > room and est <= (more := _credit_room(inputs)): room = more      # the free credit first: it lapses on its last day
        if est > room and est <= (more := _month_room(inputs)): room = more; LAST["month"] = True
    except Exception as x:
        log(f"the build money door could not read the month ({scrub(x)[:160]}): the build waits for the 1st", "WARN"); est, room = None, 0.0
    if est is None or est > room:
        LAST["held"] = True; wait(inputs, est, room=room); return None
    out = dict(inputs, model=_model_class(), bill=uuid.uuid4().hex[:16])      # bill: the id of this start's own cost row (_book); the run's end settles that row (build_paid)
    cap = min(S("BUILD_MAX_USD", float), room / max(1e-9, S("USD_INR", float)))      # the hard cap never above what the month's build money has left
    out["max_usd"] = f"{max(0.01, int(cap * 100) / 100.0):.2f}"
    return out, est

def _book(inputs, est):
    """The started build's Cost_Log row: item and role build_claude, provider anthropic (the key's balance falls with it), basis estimate (until the run's
    end tells what it cost: build_paid), flushed at once so the next door reads it. A build that was waiting leaves the waiting list."""
    from whatifs.core import cost, flush_costs
    from whatifs import governor as G
    try:
        cost(G.BUILD_ITEM, "anthropic", 1, est / max(1e-9, S("USD_INR", float)), "build", role=G.BUILD_ITEM, model=_model_id() or str(inputs.get("model") or "sonnet"), basis="estimate", cid=inputs.get("bill"))
        flush_costs()
    except Exception as x: log(f"the build's cost row was not written ({scrub(x)[:160]})", "WARN")
    _drop(_key(inputs))
    LAST["bill"] = str(inputs.get("bill") or "")
    if LAST.get("month"): _month_told(est) if not _is_drill(inputs) else LAST.update(month=False)      # a drill takes no place of the month's two

PAID = "measured"       # basis of a build's row once it stands at what Claude Code said it cost
def build_paid(bill, usd, attempt="1"):
    """claude-build.yml's job report: the row a build was held on (_book) takes what the builder really cost (total_cost_usd of its last result), by the door every paid job settles through (core.cost_restate): a build that cost 0 gives
    all of it back. `units` counts the attempts already settled: the same attempt told twice changes nothing, a run started again by hand is added. No number that can be read = the estimate stays."""
    from whatifs import core, models as _told      # models: the copy of the costs kept outside the Sheet hears of it (core.ON_SETTLED)
    try: usd, n = float(str(usd).strip()), int(attempt or 1)
    except ValueError: return "the build's cost was not told: its estimate stays"
    if not re.fullmatch(r"[0-9a-f]{16}", str(bill or "")) or not 0 <= usd < 1000: return "the build's cost was not told: its estimate stays"      # also refuses nan and inf
    row = next((r for r in store().rows("Cost_Log") if str(r.get("cid") or "") == bill and r.get("item") == "build_claude"), None)
    if row is None: return "the build's cost row was not found: nothing is changed"
    done = count_in(row.get("units")) if row.get("basis") == PAID else 0
    if done >= n: return "the build's cost stands already"
    if n > 1: usd += core.row_usd(row)      # what an earlier attempt cost, or its estimate where that was never told
    if not core.cost_restate(bill, usd, basis=PAID, units=n): return "the build's cost could not be written: its estimate stays"
    return f"the build is settled at USD {usd:.2f} (it was held at Rs {float(core.rupees(core.plain_money(row.get('inr'))) or 0):,.2f})"

def _month_told(est):
    """The repair that was paid from the month's own room is counted, and he reads one line."""
    from whatifs import notify as NT
    LAST["month"] = False; m = now_utc().strftime("%Y-%m"); n = _month_repairs() + 1; set_setting("REPAIRS_FROM_MONTH", f"{m}|{n}")
    try: NT.send("repair_back", f"A fault stopped the films, so its repair started at once instead of waiting for the 1st. It takes about Rs {est:,.0f} of this month's money, inside your limit (number {n} of at most {MONTH_REPAIRS} this month).",
                 tier="week", dedupe_key=f"repair_month|{m}|{n}")
    except Exception as x: log(f"he was not told of the repair paid from the month ({scrub(x)[:120]})", "WARN")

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
        maint = G.maint_inr() - G.build_reserve_used_inr() + min(0.0, prod)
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
        q = [x for x in waiting() if x.get("key") != k] + [{"key": k, "month": m, "inputs": {a: b for a, b in inputs.items() if a not in ("model", "max_usd", "bill")}, **({"again": m} if again else {})}]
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

def fault_sig(err):
    """The sign by which the Repair Bot knows a fault again (tools/repair.py makes the same one: it must also run when this package cannot be read; tests/test_day_25dec.py holds the two together)."""
    import hashlib
    return "sig" + hashlib.md5(re.sub(r"\d+", "", err[-600:]).encode()).hexdigest()[:10]

BACK_MOST, BACK_DAYS = 3, 90          # L66 (25 Dec 2026): so often the same fault may be repaired within so many days (tools/repair.py holds the same two)

def had_repair(err):
    """Did this very fault have all its repairs? The bot starts no more of them."""
    import datetime as dt
    since = iso(now_utc() - dt.timedelta(days=BACK_DAYS)); return sum(str(r.get("message") or "").startswith(f"repair attempt {fault_sig(err)}") and str(r.get("ts") or "") > since for r in store().rows("Run_Log")) >= BACK_MOST

def repair_shut(films=False):
    """Why a repair of a fault of the code would not start now: (why, what he can do, does it wait for the 1st and start by itself), ("", "", False) = it starts. The doors of tools/repair.py and of _priced, asked before they are met.
    films: the fault stops the films, so the month's own room may pay for it (_month_room)."""
    import datetime as dt
    from whatifs import governor as G, manage, unwatched as UNW
    most = int(S("MAX_REPAIRS_PER_WEEK", float)); since = iso(now_utc() - dt.timedelta(days=7))
    if most < 1: return "repairs are switched off", "Open your Sheet, tab Settings, and set MAX_REPAIRS_PER_WEEK to 1 or more", False
    if sum(str(r.get("message") or "").startswith("repair attempt ") and str(r.get("ts") or "") > since for r in store().rows("Run_Log")) >= most: return f"the week's {most} repairs are used", "Give this card to a coding assistant, or wait: it is asked for again when the week has a place", True
    if manage.paused(): return "the pipeline is paused", "Tap Resume, and the repair starts at the next stop", False
    if UNW.claude_empty(): return "Claude's credit is used up", "Recharge Claude on the page its card names; until then it waits and is tried again by itself", True
    ok, why = MT.room("repair")
    if not ok: return f"the month's machine time at GitHub does not carry it ({why})", "Raise the limit in GitHub's settings, or wait for the day named", False
    if str(S("REPAIR_ENGINE")).strip().lower() == "claude_code" and S("BUILDS_ON", bool):
        est = est_inr()
        what = {"kind": "repair", "spec": STOPS_FILMS if films else REPAIR_SPEC}
        if est > G.build_room_inr(repair=True) and est > _credit_room(what) and est > _month_room(what): return "this month's money for repairs is used up", "Its own card lets you start it sooner", True
    return "", "", False

SUITE_SHARDS = 32
SUITE_JOB = "guard_and_rehearsal"          # PR10: Checks begins with a one-minute job (already_green); a commit is green only once the suite's own check run exists (a skipped one counts: the tree rule skipped it)
BITTEN_JOB = "bitten"          # M11: the private repository's road - the suite's job then shows "skipped", only after this one has ended (it needs it)

def commit_state(sha):
    """'green' | 'red' | 'pending' for the check runs of one commit (FAKE: green)."""
    if FAKE: return "green"
    import requests
    runs = _read(either(lambda h: requests.get(f"{API}/repos/{env('GH_REPO')}/commits/{sha}/check-runs", headers=h, params={"per_page": 100}, timeout=30)), "check-runs", need="check_runs")["check_runs"] if sha else []
    if not runs or not all(r.get("status") == "completed" for r in runs): return "pending"
    suite = {str(r.get("name") or ""): r for r in runs if str(r.get("name") or "").startswith(SUITE_JOB)}
    if not suite: return "pending"
    if any(r.get("conclusion") not in ("success", "skipped", "neutral") for r in runs): return "red"
    expected = {f"{SUITE_JOB} ({i})" for i in range(1, SUITE_SHARDS + 1)}
    if expected <= suite.keys():
        return "green" if all(suite[name].get("conclusion") == "success" for name in expected) else "pending"
    bitten = [r.get("conclusion") for r in runs if str(r.get("name") or "") == BITTEN_JOB]
    if set(suite) == {SUITE_JOB} and suite[SUITE_JOB].get("conclusion") == "skipped" and all(c in ("success", "skipped") for c in bitten): return "green"      # both skipped: the tree rule
    return "pending"

def pr_files(n):
    """The real diff of pull request n: [{'filename', 'status', 'additions', 'deletions', 'patch'}] (FAKE: nothing, so nothing merges by itself)."""
    if FAKE: return []
    import requests
    r = either(lambda h: requests.get(f"{API}/repos/{env('GH_REPO')}/pulls/{n}/files?per_page=100", headers=h, timeout=30))
    if r.status_code >= 300: log(f"diff of #{n} not read: {r.status_code}", "WARN"); return []
    fs = r.json() if isinstance(r.json(), list) else []
    return [] if len(fs) >= 100 else [{k: f.get(k) for k in ("filename", "status", "additions", "deletions", "patch")} for f in fs]

def pr_state(n):
    """{'mergeable', 'checks': 'green|red|pending', 'merged', 'head', 'cross'} for pull request n (FAKE: green). `cross` (AF-L7a, audit M2): the head
    branch lives in another repository (a fork, or a head repository GitHub no longer names) - such a change is never merged from here."""
    if FAKE: return {"mergeable": True, "checks": "green", "merged": False, "head": "fake", "state": "open", "merge_sha": "", "cross": False}
    import requests
    repo = env("GH_REPO"); pr = _read(either(lambda h: requests.get(f"{API}/repos/{repo}/pulls/{n}", headers=h, timeout=30)), f"pull request #{n}", need="head")
    sha = (pr.get("head") or {}).get("sha", "")
    cross = str(((pr.get("head") or {}).get("repo") or {}).get("full_name") or "").lower() != repo.lower()
    return {"mergeable": pr.get("mergeable"), "checks": commit_state(sha), "merged": bool(pr.get("merged")), "head": sha, "state": str(pr.get("state") or ""),
            "merge_sha": str(pr.get("merge_commit_sha") or "") if pr.get("merged") else "", "cross": cross, "files": pr.get("changed_files")}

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
    pin = _PIN.pop(str(n), "")
    try: st = pr_state(n)
    except Exception as e: return False, f"#{n} not merged: {scrub(e)[:160]}"      # TO2: a read GitHub refused (_read) is said, never a fork or pending
    if st.get("merged"): return True, f"#{n} was already merged"
    if st.get("cross"): return False, f"#{n} not merged: its branch lives in another repository (a fork); open it and read it yourself"      # AF-L7a (audit M2)
    if st.get("checks") != "green": return False, f"#{n} not merged: checks are {st.get('checks')}"
    if pin and str(st.get("head") or "") != pin: return False, f"#{n} not merged: its code changed after its checks went green"      # Job 63
    if FAKE: log(f"FAKE merge #{n} ({why})"); return True, f"merged #{n} (fake)"
    import requests
    r = requests.put(f"{API}/repos/{env('GH_REPO')}/pulls/{n}/merge", headers=_h(), json=dict({"merge_method": "squash"}, **({"sha": pin} if pin else {})), timeout=30)      # GitHub refuses it when the head moved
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
    return _read(either(lambda h: requests.get(f"{API}/repos/{env('GH_REPO')}/pulls/{n}", headers=h, timeout=30)), f"pull request #{n}", need="state")

def _main_messages():
    """The messages of main's newest 100 commits."""
    if FAKE:
        if FAKE_GH["main"] == "refused": raise RuntimeError("could not read main: GitHub said 403")
        return list(FAKE_GH["main"])
    import requests
    r = either(lambda h: requests.get(f"{API}/repos/{env('GH_REPO')}/commits", headers=h, params={"sha": "main", "per_page": 100}, timeout=30))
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
    """The repairs his yes lets in go first (repairs_in). K12: at every tick each open Merge card asks GitHub once: a pull request merged or closed on GitHub by any route closes its card with one plain
    line; an open one keeps it. JOB 23: when the full read fails (a token that may not read check runs: 403) it reads the pull request's own record
    (`pr_settled`), and main when even that is refused; GitHub unread = the card stays (could not look). Free: one or two GitHub reads per open pull request. Returns cards closed."""
    repairs_in(); seen, n_ = {}, 0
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

def _norm_path(raw):
    import posixpath
    s = str(raw or "").replace("\\", "/")
    if not s: return ""
    n = posixpath.normpath(s)
    return "" if n.startswith(("/", "..")) or n == "." else n

def _guarded(files):
    """AF-L7a (audit M1 b): the changed files that never merge by themselves - anything under .github/ or tools/, and every file on tools/repair.py's PROTECTED list."""
    from tools.repair import PROTECTED, guards
    names = [_norm_path((f or {}).get("filename")) for f in files or []]
    return [p for p in names if p and (p.startswith((".github/", "tools/")) or p in PROTECTED or guards(p))]      # Job 63: and a file whose own source pays, listed or not

# ------------------------------------------------------------------ HIS YES ON REPAIRS (24 Dec 2026): cell AUTO_MERGE_REPAIRS TRUE. A repair of the Repair Bot waits here for its checks, not on a card of his
_PIN = {}          # Job 63: pull request -> the commit whose checks were green and whose diff was read; merge_pr merges that commit or nothing
REPAIR_WAIT_H, REPAIR_AGAIN_H = 24, 24      # checks not done, or a GitHub that does not answer, after so many hours: it becomes a Merge card; one fault has one try in so many hours

def _live():
    """Cell REPAIRS_LIVE: {"waits": {pull request: since when}, "went": {the fault's tag: [when it was tried, pull request]}, "back": {repair he took back: since when}}."""
    try: d = json.loads(S("REPAIRS_LIVE") or "{}")
    except ValueError: d = {}
    return {k: dict((d.get(k) if isinstance(d, dict) else None) or {}) for k in ("waits", "went", "back", "film", "broke")}      # Job 99: film = {pull request: {"at", "no", "went"}}, broke = {merge: {"n", "taken"}}

def _live_put(d):
    d = dict(d, went=dict(list(d["went"].items())[-20:]))
    for k in ("film", "broke"):      # Job 99: kept only while there is something: with REPAIR_FILM_FILES_H at 0 the cell reads as today
        if d.get(k): d[k] = dict(list(d[k].items())[-20:])
        else: d.pop(k, None)
    set_setting("REPAIRS_LIVE", json.dumps(d, separators=(",", ":")))

def _fault_of(n):
    """The tag of the fault that pull request n mends, "" = it is no repair of the bot: made on a repair's own branch (claude-build.yml), and its tag stands in the bot's own row of tab Run_Log (tools/repair.py ATTEMPT).
    A change he ordered, a new feature and a build started by hand have no such row."""
    from tools.repair import ATTEMPT
    p = _pull(n)
    if not str((p.get("head") or {}).get("ref") or "").startswith("claude/repair-"): return ""
    asked = {m[len(ATTEMPT):].split(" ")[0] for m in (str(r.get("message") or "") for r in store().rows("Run_Log")) if m.startswith(ATTEMPT)}
    return next((s for s in re.findall(r"\bsig[0-9a-f]{10}\b", str(p.get("body") or "")) if s in asked), "")

def _bots(n):
    """Is it a repair of the bot, as far as can be read now? One he ordered gets its card at once; GitHub silent = it is asked again before it goes in (_repair_look)."""
    try: return bool(_fault_of(n))
    except Exception as e: log(f"repair #{n} was not read yet: {scrub(e)[:120]}", "WARN"); return True

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Job 63 (24 Dec 2026): for years nobody looks - what a green check does not prove waits for his tap
TEST_TRICK = re.compile(r"\bskip\w*|\bxfail\b|importorskip|deselect|\bautouse\b|collect_ignore|pytestmark|\bpytest_\w+|sys\.modules|\bbuiltins\b|os\.environ|__\w+__\s*=(?!=)")
TOP_MUTATE = re.compile(r"\bsetattr\(|\bdelattr\(|__dict__|\w\.\w+\s*[-+*]?=(?!=)|\.(?:update|pop|clear|append|extend|insert|setdefault)\(|\bexec\(|\beval\(")
THRESHOLD = re.compile(r"^\s*[A-Z][A-Z0-9_]*(?:\s*,\s*[A-Z][A-Z0-9_]*)*\s*=(?!=)|(?:<=|>=|<|>|==|!=)\s*[-+]?\.?\d|\d\s*(?:<=|>=|<|>)|\bS\(\s*['\"]|\b_setting\(|\bDEFAULTS\b|\bset_setting\(|\benv\(")
CELL_WRITE = re.compile(r"\bset_setting\(|\bDEFAULTS\b")
TOP_NAME = re.compile(r"^(?:async\s+def|def|class)\s+(\w+)|^([A-Za-z_]\w*)\s*(?::[^=]*)?=(?!=)")
TEST_FILE = re.compile(r"tests/(?:[\w-]+/)*test_\w+\.py")

def _disk(p):
    """A file of the code that runs now (main), None = not there or unreadable."""
    try: return open(os.path.join(_ROOT, p), encoding="utf-8").read()
    except (OSError, ValueError): return None

def _mod_path(mod):
    base = mod.replace(".", "/")
    return next((x for x in (base + ".py", base + "/__init__.py") if _disk(x) is not None), base + ".py")

def _parse_stmts(src):
    """Parse Python source or diff fragments into AST nodes, tolerating indented or partial snippets."""
    import ast, textwrap
    nodes = []
    text = src or ""
    for candidate in (text, textwrap.dedent(text)):
        try: return list(ast.walk(ast.parse(candidate)))
        except SyntaxError: pass
    for raw in text.split("\n"):
        s = raw.strip()
        if not s or s.startswith("#"): continue
        for cand in (s, f"if True:\n    {s}"):
            try: nodes.extend(ast.walk(ast.parse(cand))); break
            except SyntaxError: pass
        else:
            if ":" in s:
                tail = s.split(":", 1)[1].strip()
                if tail:
                    try: nodes.extend(ast.walk(ast.parse(tail)))
                    except SyntaxError: pass
    return nodes

def _bindings(src, path):
    """{name: (module path, function or "")} for every whatifs module or function the code imports."""
    import ast
    pkg = path.rsplit("/", 1)[0].replace("/", ".") if "/" in path else ""
    out = {}
    for node in _parse_stmts(src):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "whatifs" or a.name.startswith("whatifs."):
                    out[a.asname or a.name] = (_mod_path(a.name), "")
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = pkg.split(".") if pkg else []
                up = parts[:max(0, len(parts) - (node.level - 1))]
                base = ".".join(up + ([base] if base else []))
            if not (base == "whatifs" or base.startswith("whatifs.")): continue
            for a in node.names:
                if a.name == "*": out["*:" + base] = (_mod_path(base), ""); continue
                sub = _mod_path(base + "." + a.name)
                out[a.asname or a.name] = (sub, "") if _disk(sub) is not None else (_mod_path(base), a.name)
    return out

_EXTRA_REACH = re.compile(r"\b__builtins__\b|\bbuiltins\b|\b__globals__\b|\b__subclasses__\b|\bvars\(|\bos\.popen\b|\bfrom\s+sys\s+import\b[^#\n]*\bmodules\b|\bfrom\s+os\s+import\b[^#\n]*\b(?:environ|getenv|system|popen|remove|unlink|rmdir|rename|replace|chmod|link|symlink)\b|\bfrom\s+shutil\s+import\b[^#\n]*\b(?:rmtree|move|copy)\b")

def _norm_code(text):
    """Normalize NFKC identifiers, join backslash line continuations, and collapse spaces around dots and before call parens."""
    import unicodedata
    s = unicodedata.normalize("NFKC", text or "")
    s = re.sub(r"\\[ \t]*\r?\n", " ", s)
    s = re.sub(r"\s*\.\s*", ".", s)
    s = re.sub(r"(\w)\s+\(", r"\1(", s)
    return s

def _nums_chunk(text):
    import ast, collections, io, keyword, tokenize
    out = collections.Counter()
    prev_minus = False
    prev_type, prev_str = None, ""
    for t in tokenize.generate_tokens(io.StringIO(text or "").readline):
        if t.type == tokenize.OP and t.string == "-":
            unary = (prev_type not in (tokenize.NAME, tokenize.NUMBER, tokenize.STRING) and prev_str not in (")", "]", "}")) or (prev_type == tokenize.NAME and keyword.iskeyword(prev_str))
            prev_minus = unary
            prev_type, prev_str = t.type, t.string
            continue
        if t.type == tokenize.NUMBER:
            try: v = ast.literal_eval(t.string)
            except (ValueError, SyntaxError): v = t.string
            if isinstance(v, (int, float)) and prev_minus: v = -v
            if v not in (0, 1): out[v] += 1
        if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.COMMENT):
            prev_minus = False
            prev_type, prev_str = t.type, t.string
    return out

def _nums(text):
    """Counter of numeric literals other than 0 and 1 in code (comments and strings ignored; falls back line-by-line on unclosed docstring boundaries)."""
    import collections, tokenize
    try: return _nums_chunk(text)
    except (tokenize.TokenError, IndentationError):
        out = collections.Counter()
        for line in (text or "").split("\n"):
            try: out.update(_nums_chunk(line))
            except (tokenize.TokenError, IndentationError): pass
        return out

def _fn_pays(path, fn, depth=3):
    """What calling `fn` of module `path` can do ([] = nothing of PAYS): its own body, and the whatifs functions that body calls, `depth` deep."""
    import ast
    from tools.repair import pays, guards
    src = _disk(path)
    if src is None: return ["cannot be read"]
    if not fn: return pays(src)
    try: node = next((x for x in ast.parse(src).body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and x.name == fn), None)
    except SyntaxError: node = None
    if node is None: return pays(src) if guards(path, src) else []
    body = ast.get_source_segment(src, node) or ""
    kinds = pays(body)
    if kinds or depth <= 0: return kinds
    return _calls_that_pay(body, _bindings(src, path), depth - 1)

def _calls_that_pay(text, binds, depth=3):
    from tools.repair import guards
    norm = _norm_code(text)
    for name, (path, fn) in binds.items():
        if fn and re.search(rf"\b{re.escape(name)}\(", norm): got = _fn_pays(path, fn, depth)
        elif not fn and re.search(rf"\bgetattr\(\s*{re.escape(name)}\b", norm): got = ["is reached by a name made at run time"]
        elif not fn:
            got = [k for f in dict.fromkeys(re.findall(rf"\b{re.escape(name)}\.(\w+)\(", norm)) for k in _fn_pays(path, f, depth)]
            if not got and path.endswith("/__init__.py"):
                pkg_prefix = path[:-len("/__init__.py")].replace("/", ".")
                for chain in dict.fromkeys(re.findall(rf"\b{re.escape(name)}\.((?:\w+\.)+\w+)\(", norm)):
                    mod_parts, attr = chain.rsplit(".", 1)
                    sub = _mod_path(pkg_prefix + "." + mod_parts)
                    if guards(sub): return [f"{sub}: guarded module"]
                    sub_got = _fn_pays(sub, attr, depth)
                    if sub_got: return [f"{sub}: {sub_got[0]}"]
        else: got = []
        if got: return [f"{path}: {got[0]}"]
    return []


_AST_CACHE = {}

def _ast_file(rel):
    """Cached (mtime_ns, size) -> (defs_dict, binds_dict, stars_set) for a repo .py file."""
    import ast
    full = os.path.join(_ROOT, rel)
    try: st = os.stat(full)
    except OSError: return {}, {}, set()
    key = (rel, st.st_mtime_ns, st.st_size)
    if key in _AST_CACHE: return _AST_CACHE[key]
    try: tree = ast.parse(open(full, encoding="utf-8").read())
    except (OSError, SyntaxError, ValueError): return {}, {}, set()
    defs = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs[n.name] = n
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Name): defs[sub.id] = n
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            defs[n.target.id] = n
    pkg = rel.rsplit("/", 1)[0].replace("/", ".") if "/" in rel else ""
    binds, stars = {}, set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "whatifs" or a.name.startswith("whatifs."):
                    mp = _mod_path(a.name)
                    if _disk(mp) is not None: binds[a.asname or a.name] = (mp, None)
        elif isinstance(n, ast.ImportFrom):
            base = n.module or ""
            if n.level:
                parts = pkg.split(".") if pkg else []
                up = parts[:max(0, len(parts) - (n.level - 1))]
                base = ".".join(up + ([base] if base else []))
            if not (base == "whatifs" or base.startswith("whatifs.")): continue
            for a in n.names:
                if a.name == "*":
                    mp = _mod_path(base)
                    if _disk(mp) is not None: stars.add(mp)
                    continue
                sub = _mod_path(base + "." + a.name)
                if _disk(sub) is not None: binds[a.asname or a.name] = (sub, None)
                else:
                    mp = _mod_path(base)
                    if _disk(mp) is not None: binds[a.asname or a.name] = (mp, a.name)
    res = (defs, binds, stars)
    _AST_CACHE[key] = res
    return res

def _dotted(node):
    import ast
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr); node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id); return ".".join(reversed(parts))
    return None

def _node_uses(node, binds, stars, own_rel=None, own_defs=None):
    import ast
    used = {(mp, "*") for mp in stars}
    for local, (mp, attr) in binds.items():
        if attr is not None: used.add((mp, attr))
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute):
            dn = _dotted(n)
            if dn:
                for local, (mp, attr) in binds.items():
                    if attr is None and dn.startswith(local + "."):
                        used.add((mp, dn[len(local) + 1:].split(".")[0]))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "getattr" and n.args:
            dn = _dotted(n.args[0])
            if dn in binds and binds[dn][1] is None: used.add((binds[dn][0], "*"))
        elif own_rel and own_defs and isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in own_defs:
            used.add((own_rel, n.id))
    return used

_USES_CACHE = {}

def _guarded_uses():
    """{(rel_path, top_level_name)} in whatifs/ that a guarded file itself uses (read from the source with ast). Not what those use in turn: with that, 653 of 661 functions waited for a person
    and no repair went in by itself (help desk 4, 25 Dec 2026); a repair further out has green tests, the money ceilings and one try a day behind it."""
    import ast, pathlib
    from tools.repair import guards
    root = pathlib.Path(_ROOT)
    whatifs_files = sorted(str(p.relative_to(root)).replace("\\", "/") for p in (root / "whatifs").rglob("*.py"))
    tools_files = sorted(str(p.relative_to(root)).replace("\\", "/") for p in (root / "tools").rglob("*.py")) if (root / "tools").exists() else []
    all_files = whatifs_files + tools_files
    sig = (_ROOT, tuple((rel, os.stat(os.path.join(_ROOT, rel)).st_mtime_ns) for rel in all_files if os.path.exists(os.path.join(_ROOT, rel))))
    if sig in _USES_CACHE: return _USES_CACHE[sig]
    guarded = [p for p in whatifs_files if guards(p)] + tools_files
    used = set()
    for g in guarded:
        try: tree = ast.parse(_disk(g) or "")
        except SyntaxError: continue
        _, binds, stars = _ast_file(g)
        for mp, name in _node_uses(tree, binds, stars): used.update({(mp, d) for d in _ast_file(mp)[0]} if name == "*" else {(mp, name)})
    _USES_CACHE.clear(); _USES_CACHE[sig] = used
    return used

def _changed_defs(disk, patch):
    """Top-level function, class or assigned names in disk whose lines are touched by unified diff patch."""
    import ast
    try: tree = ast.parse(disk or "")
    except SyntaxError: return None
    spans = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = min([n.lineno] + [d.lineno for d in n.decorator_list])
            spans.append((start, n.end_lineno or n.lineno, n.name, True))
        elif isinstance(n, ast.Assign):
            end = n.end_lineno or n.lineno
            for t in n.targets:
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Name): spans.append((n.lineno, end, sub.id, False))
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            spans.append((n.lineno, n.end_lineno or n.lineno, n.target.id, False))
    touched = []
    old_ln = 0
    for row in (patch or "").split("\n"):
        m = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", row)
        if m:
            old_ln = int(m.group(1))
            continue
        if row.startswith("---") or row.startswith("+++") or row.startswith("\\"): continue
        if row.startswith(" "):
            old_ln += 1
        elif row.startswith("-"):
            touched.append((old_ln, False))
            old_ln += 1
        elif row.startswith("+"):
            touched.append((old_ln, len(row) > 1 and row[1].isspace()))
    hit = []
    for ln, indented_add in touched:
        for start, end, name, is_block in spans:
            if start <= ln <= end or (indented_add and is_block and start <= ln - 1 <= end):
                if name not in hit: hit.append(name)
    return hit


_MUT_METHODS = {"clear", "update", "pop", "append", "extend", "insert", "setdefault", "remove", "discard"}

def _new_top_touches(new_src):
    """(redefs, muts) of names assigned, defined, deleted or mutated at module top-level (including inside top-level if/for/try blocks)."""
    import ast, unicodedata
    redefs, muts = set(), set()
    src = unicodedata.normalize("NFKC", new_src or "")
    try: body = ast.parse(src).body
    except SyntaxError:
        body = []
        for raw in src.split("\n"):
            if raw and not raw[0].isspace() and not raw.startswith("#"):
                try: body.extend(ast.parse(raw).body)
                except SyntaxError: pass
    def _walk_stmts(stmts):
        for n in stmts:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                redefs.add(n.name)
            elif isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, (ast.Subscript, ast.Attribute)) and isinstance(t.value, ast.Name): muts.add(t.value.id)
                    else:
                        for sub in ast.walk(t):
                            if isinstance(sub, ast.Name): redefs.add(sub.id)
            elif isinstance(n, (ast.AnnAssign, ast.AugAssign)):
                t = n.target
                if isinstance(t, ast.Name): redefs.add(t.id)
                elif isinstance(t, (ast.Subscript, ast.Attribute)) and isinstance(t.value, ast.Name): muts.add(t.value.id)
            elif isinstance(n, ast.Delete):
                for t in n.targets:
                    if isinstance(t, ast.Name): redefs.add(t.id)
                    elif isinstance(t, (ast.Subscript, ast.Attribute)) and isinstance(t.value, ast.Name): muts.add(t.value.id)
            elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Call):
                fn = n.value.func
                if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.attr in _MUT_METHODS:
                    muts.add(fn.value.id)
            elif isinstance(n, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)):
                _walk_stmts(n.body); _walk_stmts(getattr(n, "orelse", ()))
            elif isinstance(n, ast.Try):
                _walk_stmts(n.body); _walk_stmts(n.orelse); _walk_stmts(n.finalbody)
                for h in n.handlers: _walk_stmts(h.body)
    _walk_stmts(body)
    return redefs, muts

def _bad_test_add(new_src, old_tests, p):
    """Check added lines of a tests/ file for import-time execution, decorator/class mutation, or non-def overwrite of existing tests."""
    import ast, unicodedata
    src = unicodedata.normalize("NFKC", new_src or "")
    try: body = ast.parse(src).body
    except SyntaxError: return f"its new test is not standalone top-level test code ({p}), so green tests prove less"
    for n in body:
        if isinstance(n, (ast.Import, ast.ImportFrom)): continue
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str): continue
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if n.name in old_tests: return f"it replaces the existing test {n.name} in {p}, so green tests prove less"
            for d in n.decorator_list:
                seg = ast.get_source_segment(src, d) or ""
                if TOP_MUTATE.search(_norm_code(seg)): return f"its new test changes other code when it is loaded ({p}), so green tests prove less"
                if isinstance(d, ast.Call):
                    dn = _dotted(d.func) or ""
                    if not (dn.startswith("pytest.mark.") or dn == "pytest.fixture"):
                        return f"its new test changes other code when it is loaded ({p}), so green tests prove less"
            continue
        if isinstance(n, ast.ClassDef):
            if n.name in old_tests: return f"it replaces the existing test {n.name} in {p}, so green tests prove less"
            for item in n.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Pass)): continue
                if isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant) and isinstance(item.value.value, str): continue
                return f"its new test changes other code when it is loaded ({p}), so green tests prove less"
            continue
        if isinstance(n, (ast.Assign, ast.AnnAssign)):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            for t in targets:
                if isinstance(t, (ast.Attribute, ast.Subscript)): return f"its new test changes other code when it is loaded ({p}), so green tests prove less"
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Name) and sub.id in old_tests:
                        return f"it replaces the existing test {sub.id} in {p}, so green tests prove less"
            if any(isinstance(x, ast.Call) for x in ast.walk(n.value)) if n.value else False:
                seg = ast.get_source_segment(src, n) or ""
                if TOP_MUTATE.search(_norm_code(seg)): return f"its new test changes other code when it is loaded ({p}), so green tests prove less"
            continue
        return f"its new test changes other code when it is loaded ({p}), so green tests prove less"
    return ""

def _repair_held(files, film=False):
    """Why a repair with this diff waits for his tap although he said yes to repairs, "" = it may go in. Job 63: only plain mends of a file that does not pay,
    and new tests that change nothing of the old ones, go in by themselves; anything a green check does not prove waits. Job 99: film = a file of list B
    (tools/repair.py film_file) is no guarded file here; every other question stands for it as for any file."""
    from tools.repair import _new_risky, pays, REACH, guards, film_file
    held = [p for p in _guarded(files) if not (film and film_file(p))]
    if held: return f"it changes {', '.join(held[:3])} (workflows, tools or a guarded file)"
    for f in files:
        raw_p = str((f or {}).get("filename") or "").replace("\\", "/")
        p = _norm_path(raw_p); patch = (f or {}).get("patch")
        if not p or raw_p != p: return f"it uses a non-canonical path ({raw_p or 'a file'})"
        if not isinstance(patch, str) or not patch.strip(): return f"GitHub did not show what changed in {p or 'a file'}"
        if not re.search(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@", patch, re.M): return f"GitHub did not show where the change sits in {p}"
        rows = patch.split("\n"); was, new = ("\n".join(x[1:] for x in rows if x.startswith(c) and not x.startswith(c * 3 + " ")) for c in "-+")
        was_n, new_n = _norm_code(was), _norm_code(new)
        st = f.get("status"); disk = _disk(p)
        if st not in ("added", "modified") or f.get("previous_filename"): return f"it removes, moves or renames {p}"
        if p.startswith("tests/"):
            if p.endswith("conftest.py") or not TEST_FILE.fullmatch(p): return f"it changes what older tests use ({p}: a helper, a golden file or the test setup), so green tests prove less"
            if st == "modified" and (f.get("deletions") or was.strip()): return f"it changes a line of an existing test ({p}), so green tests prove less"
            if st == "modified" and disk is None: return f"it adds to a test that could not be read ({p})"
            if st == "added" and disk is not None: return f"it writes over the test {p}"
            old_tests = set(re.findall(r"^\s*(?:async\s+)?def\s+(test_\w+)", disk or "", re.M))
            twice = [t for t in re.findall(r"^\s*(?:async\s+)?def\s+(test_\w+)", new_n, re.M) if t in old_tests]
            if twice: return f"it replaces the existing test {twice[0]} in {p}, so green tests prove less"
            if TEST_TRICK.search(new_n): return f"it skips, marks or reshapes other tests ({p}), so green tests prove less"
            if any(TOP_MUTATE.search(x) for x in new_n.split("\n") if x and not x[0].isspace() and not x.startswith(("def ", "class ", "@", "#"))):
                return f"its new test changes other code when it is loaded ({p}), so green tests prove less"
            bad_t = _bad_test_add(new, old_tests, p)
            if bad_t: return bad_t
            continue
        if not p.endswith(".py"): return f"it changes {p}, which is not code (a setting, a golden file or a document), so green tests prove less"
        if st == "added": return f"it adds a new file of code ({p})"
        if not p.startswith("whatifs/"): return f"it changes code outside the pipeline's own folder ({p})"
        if p.endswith("/__init__.py"): return f"it changes package init {p}, which runs whenever any module in it is imported"
        if disk is None: disk = "\n".join(x[1:] for x in rows if x[:1] in (" ", "-", "+"))      # not in the code that runs now: judged by all of the diff GitHub shows
        b = film and film_file(p, disk)      # Job 99: a file that makes the films, buying nothing itself
        if guards(p, disk) and not b: return f"it changes {p}, which buys, holds a price, publishes, deletes, judges or reads a key"
        if _new_risky(was_n, new_n): return f"it adds new network, key or shell code ({p})"
        more = [k for k, rx in __import__("tools.repair", fromlist=["PAYS"]).PAYS.items() if len(re.findall(rx, new_n)) > len(re.findall(rx, was_n))]
        if more: return f"it starts to do something that {more[0]} ({p})"
        if b and re.search(__import__("tools.repair", fromlist=["PAYS"]).PAYS["deletes"], was_n + "\n" + new_n): return f"it changes a line that deletes in {p}"      # Job 105: on the films' road no changed delete goes in by itself
        if len(re.findall(REACH, new_n)) > len(re.findall(REACH, was_n)) or len(re.findall(_EXTRA_REACH, new_n)) > len(re.findall(_EXTRA_REACH, was_n)):
            return f"it reaches into other code or files in a new way ({p})"
        kept = {x.rstrip() for x in new.split("\n")}
        if any(THRESHOLD.search(x) and x.rstrip() not in kept for x in was.split("\n")): return f"it changes a limit, a threshold or a setting's default in {p}"
        if _nums(was) != _nums(new): return f"it changes a number in {p}"
        if CELL_WRITE.search(new_n): return f"it writes a setting in {p}"
        tops = {(m[1] or m[2]) for m in (TOP_NAME.match(x) for x in (disk or "").split("\n")) if m}
        gone = {(m[1] or m[2]) for m in (TOP_NAME.match(x) for x in was.split("\n")) if m}
        twice = [n for n in ((m[1] or m[2]) for m in (TOP_NAME.match(x) for x in new.split("\n")) if m) if n in tops and n not in gone]
        if twice: return f"it defines {twice[0]} a second time in {p}"
        was_binds = set(_bindings(was, p).values())
        for mp, fn in _bindings(new, p).values():
            if (mp, fn) not in was_binds and (guards(mp) or _fn_pays(mp, fn)): return f"it starts to import guarded code ({mp}) in {p}"
        calls = _calls_that_pay(new, _bindings((disk or "") + "\n" + new, p))
        if calls: return f"it starts to call code that pays ({calls[0]}) from {p}"
        used = _guarded_uses()
        redefs, muts = _new_top_touches(new)
        redef_hit = [n for n in redefs if n in tops and n not in gone]
        if redef_hit: return f"it defines {redef_hit[0]} a second time in {p}"
        used_hit = [n for n in (redefs | muts) if (p, n) in used]
        if used_hit and not b: return f"it changes {used_hit[0]} in {p}, which a guarded file uses"
        const_hit = [n for n in (redefs | muts) if n in tops and re.fullmatch(r"[A-Z][A-Z0-9_]+", n)]
        if const_hit: return f"it changes a limit or constant ({const_hit[0]}) in {p}"
        changed = _changed_defs(disk, patch)
        if changed is None and any(mp == p for mp, _ in used): return f"it changes {p}, which a guarded file uses and could not be parsed"
        hit = [n for n in (changed or ()) if (p, n) in used]
        if hit and not b: return f"it changes {hit[0]} in {p}, which a guarded file uses"
    return ""

def _repair_look(n, went, now):
    """(what to do with a repair that waits, why, its fault's tag): "wait", "card" (his tap after all), "gone" (settled on GitHub), "told" (it went in and he was not told yet), "harm" (K1: the second reader
    found harm - it does not go in) or "go"."""
    from whatifs.core import parse_iso
    if not S("AUTO_MERGE_REPAIRS", bool): return "card", "", ""      # he took his yes back
    st = pr_state(n)
    if st.get("merged"): return ("told" if any(str(v[1]) == str(n) for v in went.values()) else "gone"), "", ""
    if str(st.get("state") or "").lower() == "closed": return "gone", "", ""
    if st.get("cross"): return "card", "its branch lives in another repository (a fork)", ""
    if st.get("checks") == "red": return "card", "a check failed", ""
    if st.get("checks") != "green": return "wait", "its checks did not finish", ""
    sig = _fault_of(n)
    if not sig: return "card", "it does not name a fault the Repair Bot was called for", ""
    t = parse_iso(went[sig][0]) if sig in went else None
    if t and (now - t).total_seconds() < REPAIR_AGAIN_H * 3600: return "card", "this fault had its one try of the day", ""
    files = pr_files(n)
    if not files: return "wait", "GitHub did not give its whole diff", ""
    if str(st.get("files") or "").isdigit() and int(st["files"]) != len(files): return "wait", "GitHub did not give its whole diff", ""      # Job 63: a list cut short is no diff
    why = _repair_held(files)
    if why and film_h() > 0 and not _repair_held(files, film=True): return _film_look(n, files, st, sig, now, film_h())      # Job 99: a mend of a file that makes the films
    if why: return "card", why, ""
    again = pr_state(n)                                                                                       # Job 63: a commit pushed while the diff was read
    if again.get("head") != st.get("head") or again.get("checks") != "green": return "wait", "its code changed after its checks went green", ""
    if S("REPAIR_READ_ON", bool):                                                                             # K1 (30 Dec 2026): the last question - a second mind of another maker reads it (whatifs/repairread.py)
        from whatifs import repairread as RR
        v, said = RR.read(n, files, sig, now, head=st.get("head"))
        if v == "harm":                                                                                       # the first harmful repair of a fault is closed and the fault may be repaired once more; the second is his card
            twice = len(RR.harms(sig)) > 1
            return ("card" if twice else "harm"), f"a second reader, a model of another maker than the one that wrote it, found that it does harm: {said}" + (" (an earlier repair of the same fault was found harmful too)" if twice else ""), sig
        if v != "ok": return "wait", said or "its second reader did not answer", ""
    _PIN[str(n)] = str(st.get("head") or ""); return "go", "", sig

FILM_WEEK_MOST = 3      # Job 99: so many repairs of list B go in by themselves in seven days; the next one waits

def film_h():
    """Job 99: cell REPAIR_FILM_FILES_H, the hours a repair of a file that makes the films (tools/repair.py LIST_B) waits on its card before it goes in by itself; 0 = never, as before."""
    try: return max(0.0, float(S("REPAIR_FILM_FILES_H", float) or 0))
    except Exception: return 0.0

def _broke_where(sig):
    """The deepest place of our code in the error a repair answers, in plain words, or ""."""
    try:
        from whatifs import repairread as RR
        got = re.findall(r'File "[^"]*?((?:whatifs|tools)/[\w/]+\.py)", line \d+, in (\w+)', str(RR.fault(sig) or ""))
        return f"{got[-1][0]} ({got[-1][1]})" if got else ""
    except Exception: return ""

def _film_card(n, files, sig, h):
    """His one card: what broke, what the repair touches, that it goes in by itself after h hours, and that he need do nothing; No keeps it out."""
    from whatifs import notify as NT
    where = _broke_where(sig); names = sorted({_norm_path(f.get("filename")) for f in files if f.get("filename")})
    return NT.send("repair_film", f"A job of the pipeline stopped{' in ' + where if where else ''}. Its repair, change #{n}, mends only {', '.join(names)}, which makes the films and buys nothing, and every check is green. "
                   f"It goes in by itself in {h:g} hours. You need do nothing. Tap No only if you want to keep it out until you read it.",
                   [("No", f"REPAIR NO #{n}")], tier="week", default="it goes in by itself", expires_h=h, dedupe_key=f"repair_film|{n}")

def _film_look(n, files, st, sig, now, h):
    """Job 99: a repair that only mends files of list B: its card first; after h hours without his No, with every check green on the same commit, the second reader's ok and a place in the week, it goes in."""
    from whatifs.core import parse_iso
    d = _live(); f = d["film"].get(str(n))
    if f is None:
        d["film"][str(n)] = {"at": iso(now)}; _live_put(d); _film_card(n, files, sig, h); return "film", f"it goes in by itself after {h:g} hours unless you tap No", ""
    if f.get("no"): return "card", "you tapped No on its card", ""
    if (now - (parse_iso(f.get("at")) or now)).total_seconds() < h * 3600: return "film", f"its {h:g} hours are not over", ""
    week = [x for k, x in d["film"].items() if k != str(n) and x.get("went") and (now - (parse_iso(x["went"]) or now)).total_seconds() < 7 * 24 * 3600]
    if len(week) >= FILM_WEEK_MOST: return "film", f"this week's {FILM_WEEK_MOST} repairs of the films' files went in already", ""
    again = pr_state(n)
    if again.get("head") != st.get("head") or again.get("checks") != "green": return "wait", "its code changed after its checks went green", ""
    if not S("REPAIR_READ_ON", bool): return "card", "no second reader is switched on to read it", ""
    from whatifs import repairread as RR
    v, said = RR.read(n, files, sig, now, head=st.get("head"))
    if v == "harm": return "card", f"a second reader found that it does harm: {said}", ""
    if v != "ok":      # Job 105: REPAIR_WAIT_H from the first reading, then his card; the paid reader is asked no more
        t0 = parse_iso(f.setdefault("read", iso(now))) or now; _live_put(d)
        return ("card" if (now - t0).total_seconds() >= REPAIR_WAIT_H * 3600 else "film"), said or "its second reader did not answer", ""
    f["went"] = iso(now); _live_put(d)      # written down before it is tried: it counts for the week whatever happens now
    _PIN[str(n)] = str(st.get("head") or ""); return "go", "", sig

def _on_film_no(row, choice):
    """His No on a film-file repair's card: it does not go in by itself; it becomes his Merge card."""
    m = re.match(r"REPAIR NO #(\d+)$", str(choice).strip().upper())
    if not m: return "recorded"
    d = _live(); d["film"].setdefault(m[1], {"at": iso()})["no"] = True; _live_put(d); return f"the repair #{m[1]} does not go in by itself; it waits for your Merge"

def told_live(n):
    """His one line after a repair went in without his tap, with the way back."""
    from whatifs import notify as NT
    return NT.send("repair_back", f"A job of the pipeline had stopped. Its repair is live by itself as change #{n}, all tests were green. If you do not want it, tap Take it back; otherwise you need do nothing.",
                   [("Take it back", f"TAKEBACK #{n}")], tier="week", default="it stays", expires_h=24 * 7, dedupe_key=f"repair_live|{n}")

def repairs_in(now=None):
    """The tick: each repair that waits for its checks goes in once, when all of _repair_look holds, and he is told after; what it does not hold for becomes the Merge card of every other change. Never in his pause. Never raises."""
    from whatifs.core import parse_iso
    from whatifs.manage import paused
    now = now or now_utc(); d = _live(); done = []
    if not d["waits"] or paused(): return done
    for n, since in list(d["waits"].items()):
        try: do, why, sig = _repair_look(n, d["went"], now)
        except Exception as e: log(f"repair #{n} was not looked at: {scrub(e)[:120]}", "WARN"); do, why, sig = "wait", "GitHub did not answer", ""
        if film_h() > 0: now_d = _live(); d["film"], d["broke"] = now_d["film"], now_d["broke"]      # Job 99: what _film_look wrote meanwhile stays
        if do == "wait" and (now - (parse_iso(since) or now)).total_seconds() >= REPAIR_WAIT_H * 3600: do = "card"
        if do in ("wait", "film"): continue      # Job 99: film = it waits on its own card for REPAIR_FILM_FILES_H
        try:
            if do == "harm":                                                                                  # K1: it does not go in; its sentence stays with the fault (repairread.harms) for the next repair
                log(f"repair #{n} does not go in: {why}", "WARN"); do = "gone" if close_pr(n) else "card"
            if do == "go":
                d["went"].pop(sig, None); d["went"][sig] = [iso(now), n]; _live_put(d)      # written down before it is tried: whatever happens now, this fault has no second try today
                ok, msg = merge_pr(n, "his yes on repairs: every check is green"); do, why = ("told", "") if ok else ("card", _plain(msg))
            if do == "told": told_live(n); done.append(n)
            if do == "card": _merge_card(n, "repair", f"It did not go in by itself: {why}." if why else "")
            d["waits"].pop(n); _live_put(d)
        except Exception as e: log(f"repair #{n} was not finished: {scrub(e)[:120]}", "WARN")
    return done

def _on_take_back(row, choice):
    """His tap Take it back on that line (told_live): the repair's files go back as they were (takeback.ask)."""
    from whatifs import takeback as TB
    m = re.match(r"TAKEBACK #(\d+)$", str(choice).strip().upper()); return TB.ask(m[1]) if m else "recorded"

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
                       hours=_left_h(row), default=f"waits; expires after {MERGE_CARD_DAYS} days")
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
    the owner only for what is outside it (then with `note` = why). A repair, with his yes in cell AUTO_MERGE_REPAIRS, waits for its checks without a card (repairs_in)."""
    if request:
        from whatifs.org import execute as EXE
        if EXE.build_opened(request, pr, branch, **({"minutes": minutes, "stopped": stopped} if str(minutes).strip() else {})): return f"pull request #{pr} belongs to build request {request}: the Execution Engine follows it"
    if kind == "repair" and not note and S("AUTO_MERGE_REPAIRS", bool) and _bots(pr):
        d = _live(); d["waits"][str(pr)] = iso(); _live_put(d); return f"repair #{pr} waits for its checks; the tick puts it in when all of them are green"
    return _merge_card(pr, kind, note)

def _merge_card(pr, kind, note=""):
    from whatifs import notify as NT
    NT.register("build_ready", on_answer=_on_answer, on_default=_on_default)
    tweak = kind == "tweak" and S("AUTO_MERGE_TWEAKS_ON", bool) and not note
    text = f"Change #{pr} ({kind}) is built{'' if kind == 'repair' and note else ' and its checks are running'}. " + ("It merges by itself 24 h after every check is green unless you stop it." if tweak else "Tap Merge when you want it live.") + (f" {note}" if note else "")
    return NT.send("build_ready", text, [("Merge", f"MERGE #{pr}"), ("Reject", f"REJECT #{pr}")], tier="now", urgent=False,
                   default="auto-merge after 24 h green" if tweak else f"waits; expires after {MERGE_CARD_DAYS} days", expires_h=24 if tweak else 24 * MERGE_CARD_DAYS, dedupe_key=f"build|{pr}")

NT_REGISTERED = False
def ensure_registered():
    global NT_REGISTERED
    if not NT_REGISTERED:
        from whatifs import notify as NT
        NT.register("build_ready", on_answer=_on_answer, on_default=_on_default); NT.register("build_wait", on_answer=_on_wait_answer, on_default=_on_wait_default); NT.register("repair_back", on_answer=_on_take_back); NT.register("repair_film", on_answer=_on_film_no); NT_REGISTERED = True
