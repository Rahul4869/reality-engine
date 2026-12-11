"""Owner builds and repairs through Claude Code in GitHub Actions (claude-build workflow) and the Merge / Reject / auto-merge rules. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, json
from whatifs.core import S, log, env, iso, store, scrub, FAKE, now_utc
from whatifs import machine_time as MT          # PR10 R5 (M3): outside the room check's try (machine_time imports builds only inside each_tick: no circle)

API = "https://api.github.com"

def _h():
    tok = env("GH_MERGE_TOKEN") or env("GH_ACTIONS_TOKEN") or env("GH_TOKEN")      # v11.1: the tick's own token (actions: write only)
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}

def dispatch(workflow, inputs, ref="main"):
    """Start a workflow (workflow_dispatch). Returns True when GitHub accepted it."""
    if FAKE: log(f"FAKE dispatch {workflow} {json.dumps(inputs)[:120]}"); return True
    import requests
    r = requests.post(f"{API}/repos/{env('GH_REPO')}/actions/workflows/{workflow}/dispatches", headers=_h(), json={"ref": ref, "inputs": inputs}, timeout=30)
    if r.status_code >= 300: log(f"dispatch {workflow} failed {r.status_code}: {r.text[:160]}", "WARN"); return False
    return True

def request_build(spec, kind="tweak", request="", max_turns=0, max_minutes=0):
    """An owner-ordered change (kind tweak|feature), a repair, or a build the organisation asked for by ticket (request = its build request id).
    Returns True when the build workflow was started."""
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
    if str(st.get("state") or "").lower() == "closed": return False, f"#{n} was already closed on GitHub, nothing merged"      # JOB 19 (12, job 16 M3): never a merge of a closed change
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
    that number stays open with GitHub's reason. Returns (ok, message). JOB 19 (12, job 16 M3, M3b, M4): a change already merged or closed on GitHub
    answers so, in plain words, and closes what is still open of its cards - nothing is merged or closed again, no card "stays open"."""
    try: s = pr_state(n)
    except Exception: s = None
    if s and (s.get("merged") or str(s.get("state") or "").lower() == "closed"):
        done = "merged" if s.get("merged") else "closed"
        for r in _cards(n): _close(r, f"{done} on GitHub")
        return False, f"Change #{n} was already {done} on GitHub" + (", so nothing was merged." if done == "closed" else ", so nothing was closed.")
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
                    [("Merge", f"MERGE #{n}"), ("Reject", f"REJECT #{n}")], tier="now", urgent=False, default="waits while the change is open", expires_h=24 * 7, dedupe_key=f"build|{n}|held")      # JOB 19 (12, M8): it never closes by itself while the change is open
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
                   default="auto-merge after 24 h green" if tweak else "waits while the change is open", expires_h=24 if tweak else 24 * 7, dedupe_key=f"build|{pr}")

NT_REGISTERED = False
def ensure_registered():
    global NT_REGISTERED
    if not NT_REGISTERED:
        from whatifs import notify as NT
        NT.register("build_ready", on_answer=_on_answer, on_default=_on_default); NT_REGISTERED = True
