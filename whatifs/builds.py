"""Owner builds and repairs through Claude Code in GitHub Actions (claude-build workflow) and the Merge / Reject / auto-merge rules. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, json, re
from whatifs.core import S, log, env, iso, store, scrub, FAKE, set_setting, now_utc
from whatifs import machine_time as MT          # PR10 R5 (M3): outside the room check's try (machine_time imports builds only inside each_tick: no circle)

API = "https://api.github.com"

def _h():
    tok = env("GH_MERGE_TOKEN") or env("GH_ACTIONS_TOKEN") or env("GH_TOKEN")      # v11.1: the tick's own token (actions: write only)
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
        r = requests.post(f"{API}/repos/{env('GH_REPO')}/actions/workflows/{workflow}/dispatches", headers=_h(), json={"ref": ref, "inputs": inputs}, timeout=30)
        ok = r.status_code < 300
        if not ok: log(f"dispatch {workflow} failed {r.status_code}: {r.text[:160]}", "WARN")
    if ok and est is not None: _book(inputs, est)
    return ok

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

def _key(inputs):
    import hashlib
    return hashlib.sha1(json.dumps({k: str(inputs.get(k) or "") for k in ("spec", "kind", "request")}, sort_keys=True).encode()).hexdigest()[:12]

def _priced(inputs):
    """The build money door (governor.build_room_inr), BEFORE anything is dispatched. (inputs with its model and its hard cap, the estimate in rupees),
    or None when the month's build money does not hold the estimate: then it waits for the 1st (wait). A door that cannot read holds too."""
    try:
        from whatifs import governor as G
        est = est_inr(); room = G.build_room_inr(repair=str(inputs.get("kind")) == "repair")
    except Exception as x:
        log(f"the build money door could not read the month ({scrub(x)[:160]}): the build waits for the 1st", "WARN"); est, room = None, 0.0
    if est is None or est > room:
        LAST["held"] = True; wait(inputs, est); return None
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

def wait(inputs, est, now=None):
    """A build the month's build money does not hold waits for the 1st: kept in BUILD_WAITING (newest 5; one entry a build), taken off the machine-time
    hold (it is never started twice), and ONE card a month tells him what it is, about how many rupees, and that it will be built on the 1st:
    Build on the 1st (also what silence does) / Drop it. There is no 'build it anyway'."""
    from whatifs import notify as NT
    now = now or now_utc(); m = now.strftime("%Y-%m"); k = _key(inputs)
    q = [x for x in waiting() if x.get("key") != k] + [{"key": k, "month": m, "inputs": {a: b for a, b in inputs.items() if a not in ("model", "max_usd")}}]
    set_setting("BUILD_WAITING", json.dumps(q[-5:]))
    try:
        held = json.loads(S("MACHINE_HELD_BUILDS") or "[]")
        if isinstance(held, list) and [x for x in held if isinstance(x, dict) and _key(x) == k]:
            set_setting("MACHINE_HELD_BUILDS", json.dumps([x for x in held if not (isinstance(x, dict) and _key(x) == k)]))
    except ValueError: pass
    NT.register("build_wait", on_answer=_on_wait_answer)
    what = "A repair of a failed run" if inputs.get("kind") == "repair" else f"Your change \"{scrub(str(inputs.get('spec') or ''))[:160].strip()}\""
    rs = f"about Rs {est:,.0f}" if est is not None else "a few hundred rupees at most"
    hours = max(1, int((_first_of_next_month(now) - now).total_seconds() // 3600))
    try:
        NT.send("build_wait", f"{what} waits for the 1st. It costs {rs}, and a build never takes money a video still needs this month. It will be built on the 1st.",
                [("Build on the 1st", f"WAIT1ST {k}"), ("Drop it", f"DROP {k}")], tier="now", urgent=False, default="built on the 1st", expires_h=hours,
                dedupe_key=f"build_wait|{k}|{m}")
    except Exception as x: log(f"the card of a waiting build was not sent ({scrub(x)[:160]})", "WARN")
    log(f"a build waits for the 1st ({rs}): the month's build money does not hold it")

def _on_wait_answer(row, choice):
    c = str(choice).upper().split()
    if c and c[0] == "DROP" and len(c) > 1:
        return "dropped: it will not be built" if _drop(str(choice).split()[1]) else "it was no longer waiting"
    return "it will be built on the 1st"

def start_waiting(now=None):
    """The first tick of a later month starts what waited for the 1st, each through the door again (one still held waits for the next 1st, with
    its one card of that month). Returns the keys started."""
    if not S("BUILDS_ON", bool): return []
    now = now or now_utc(); m = now.strftime("%Y-%m"); out = []
    for x in [x for x in waiting() if str(x.get("month") or "") < m]:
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
    runs = requests.get(f"{API}/repos/{env('GH_REPO')}/commits/{sha}/check-runs", headers=_h(), params={"per_page": 100}, timeout=30).json().get("check_runs", []) if sha else []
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
    repo = env("GH_REPO"); pr = requests.get(f"{API}/repos/{repo}/pulls/{n}", headers=_h(), timeout=30).json()
    sha = (pr.get("head") or {}).get("sha", "")
    cross = str(((pr.get("head") or {}).get("repo") or {}).get("full_name") or "").lower() != repo.lower()
    return {"mergeable": pr.get("mergeable"), "checks": commit_state(sha), "merged": bool(pr.get("merged")), "head": sha, "state": str(pr.get("state") or ""),
            "merge_sha": str(pr.get("merge_commit_sha") or "") if pr.get("merged") else "", "cross": cross}

def merge_pr(n, why="owner"):
    """Squash-merge pull request n when every check is green. Returns (ok, message)."""
    st = pr_state(n)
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

def _keep_open(row, why=None, hours="keep"):
    """The card stays (or is open again), with GitHub's reason on it when `why` is given. `hours`: "keep" = its clock as it was; a number = its default
    is tried again then; 0 = no clock (it waits while its pull request is open; the tick's sweep closes it when GitHub merged or closed it)."""
    import re, datetime as dt
    upd = {"status": "OPEN", "answered_at": "", "answer": ""}
    if why: upd["text"] = re.sub(r" Not merged yet: [^.]*\.$", "", str(row.get("text") or "")) + f" Not merged yet: {why}."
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

def sweep():
    """K12: at every tick each open Merge card asks GitHub once (pr_state): a pull request merged or closed on GitHub closes its card with one plain
    line; an open one keeps it; GitHub unread = the card stays (could not look). Free: one GitHub read per open pull request. Returns cards closed."""
    seen, n_ = {}, 0
    for r in _cards_all():
        n = str(r.get("text_ref") or "").strip() or _pr_of(r)
        if not n: continue
        if n not in seen:
            try: seen[n] = pr_state(n)
            except Exception as e: log(f"#{n}: GitHub not read ({scrub(e)[:100]}) - its card stays", "WARN"); seen[n] = None
        s = seen[n] or {}
        if s.get("merged"): _close(r, "merged on GitHub"); n_ += 1
        elif str(s.get("state") or "").lower() == "closed": _close(r, "closed on GitHub"); n_ += 1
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

def _on_default(row):
    """Decision 11: a TWEAK the owner ordered merges by itself 24 h after every check is green; features and repairs only wait.
    AF-L7a (audit M1 b): a tweak whose real diff touches a guarded file (_guarded) never merges by itself - a new card waits for his tap."""
    if str(row.get("default_action") or "").startswith("auto-merge"):
        n = _pr_of(row); files = pr_files(n)
        held = _guarded(files) or ([] if FAKE or files else ["its whole diff (GitHub did not give it: unreadable or 100+ files)"])      # real mode: an unread diff never merges by itself
        if held:
            from whatifs import notify as NT
            log(f"#{n} is not merged by itself: it changes {', '.join(held[:3])}", "WARN")
            NT.send("build_ready", f"Change #{n} changes {', '.join(held[:3])} (workflows, tools or a guarded file), so it never merges by itself. Tap Merge when you want it live.",
                    [("Merge", f"MERGE #{n}"), ("Reject", f"REJECT #{n}")], tier="now", urgent=False, default="waits; expires after 7 days", expires_h=24 * 7, dedupe_key=f"build|{n}|held")
            return
        ok, msg = merge_pr(n, "auto-merge after 24 h green (decision 11)"); log(msg)
        from whatifs import notify as NT
        if ok: NT.outcome(row, f"merged #{n} by itself after 24 h green"); return
        _keep_open(row, _plain(msg), hours=24); return               # K12: a merge GitHub refused never reads "ran by default" - the card is open again with the reason, tried again in 24 h
    from whatifs import notify as NT
    try: s = pr_state(_pr_of(row))                                    # K12: a card never expires while its pull request is open
    except Exception: s = None
    if s and s.get("merged"): NT.outcome(row, "merged on GitHub")
    elif s and str(s.get("state") or "").lower() == "closed": NT.outcome(row, "closed on GitHub")
    else: _keep_open(row, hours=0)                                   # open (or GitHub unread): it waits, with no clock, for his tap or the sweep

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

NT_REGISTERED = False
def ensure_registered():
    global NT_REGISTERED
    if not NT_REGISTERED:
        from whatifs import notify as NT
        NT.register("build_ready", on_answer=_on_answer, on_default=_on_default); NT.register("build_wait", on_answer=_on_wait_answer); NT_REGISTERED = True
