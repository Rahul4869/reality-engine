"""Tree seen: answers whether a successful Checks run already tested this commit's exact tree, so a commit on main is not tested twice. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, os, sys, urllib.request

API = "https://api.github.com"
DAYS = 7          # a run older than this is not looked at


def _t(s):
    try: return dt.datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError: return None


def seen(repo, sha, own_run, get, now):
    """(True, run id) when a successful Checks run of the last DAYS days tested this commit's own tree (the same tree id: the tests and checks.yml are
    part of it): a push or a start by hand tested its head commit's tree; a pull request run into main (its pull_requests name base main; once the pull
    request is closed GitHub empties that list, and then it counts only when merged_into_main finds it merged into main as this very commit) tested the
    merge with main, which is the branch's own tree when the branch held all of this commit's parent (behind_by 0), or when merged_after finds the pull request merged
    into main as this commit on a parent committed before the run. Anything else: (False, "")."""
    c = get(f"/repos/{repo}/git/commits/{sha}"); tree = c["tree"]["sha"]; parent = ((c.get("parents") or [{}])[0] or {}).get("sha", "")
    for run in get(f"/repos/{repo}/actions/workflows/checks.yml/runs?status=success&per_page=100")["workflow_runs"]:
        if str(run.get("id")) == str(own_run) or (run.get("head_commit") or {}).get("tree_id") != tree: continue
        t = _t(run.get("created_at"))
        if not t or now - t > dt.timedelta(days=DAYS): continue
        if run.get("event") in ("push", "workflow_dispatch"): return True, str(run["id"])
        prs = run.get("pull_requests") or []
        into_main = any(((p or {}).get("base") or {}).get("ref") == "main" for p in prs)      # R4 (M2): a pull request into another branch tested that branch's commits too
        if run.get("event") == "pull_request" and parent and not prs: into_main = merged_into_main(repo, sha, run, get)      # PR12: the list a closed pull request leaves empty
        if run.get("event") == "pull_request" and parent and into_main and get(f"/repos/{repo}/compare/{parent}...{run['head_sha']}").get("behind_by") == 0: return True, str(run["id"])
        if run.get("event") == "pull_request" and parent and into_main and merged_after(repo, sha, parent, run, t, get): return True, str(run["id"])
    return False, ""


def merged_after(repo, sha, parent, run, created, get):
    """JOB 23 Part 5: a branch that was behind main when its pull request run started. The run tested the merge of its head with main as it stood then;
    that merge is this commit's own tree (the loop matched the tree) when the pull request is merged into main AS this commit and this commit's first
    parent was committed before the run was created (the run's merge was made on that same parent). Any doubt - a lookup that fails, a date that is
    missing or unreadable, a parent committed at or after the run - answers False."""
    try:
        if not merged_into_main(repo, sha, run, get): return False
        when = _t(((get(f"/repos/{repo}/git/commits/{parent}") or {}).get("committer") or {}).get("date"))
    except Exception: return False
    return bool(when and created and when < created)


def merged_into_main(repo, sha, run, get):
    """A pull request run whose pull_requests list is empty: its pull requests found by the run's head commit (GET /repos/{repo}/commits/{head_sha}/pulls;
    the workflow token needs "Pull requests" read). True only when one of them has base main, is merged and its merge_commit_sha is `sha`; any error
    or other reply answers False."""
    try: prs = get(f"/repos/{repo}/commits/{run['head_sha']}/pulls")
    except Exception: return False
    return isinstance(prs, list) and any(isinstance(p, dict) and ((p.get("base") or {}).get("ref") == "main") and bool(p.get("merged_at")) and p.get("merge_commit_sha") == sha
                                         for p in prs)


def _get(path):
    req = urllib.request.Request(API + path, headers={"Authorization": "Bearer " + os.environ.get("GH_TOKEN", ""), "Accept": "application/vnd.github+json",
                                                      "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read().decode("utf-8"))


def main():
    """Checks' first job: prints one line naming the run that tested the tree (or why the suite runs) and appends seen=yes or seen=no to GITHUB_OUTPUT.
    Any error answers no. Always exits 0: a failed look never stops the suite."""
    try:
        ok, rid = seen(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_SHA"], os.environ.get("GITHUB_RUN_ID", ""), _get, dt.datetime.now(dt.timezone.utc))
        print(f"this tree was tested by run {rid}: the suite is not run again" if ok else "no successful run tested this tree: the suite runs")
    except Exception as e:
        ok = False; print(f"the look failed ({type(e).__name__}): the suite runs")
    out = os.environ.get("GITHUB_OUTPUT", "")
    if out:
        with open(out, "a", encoding="utf-8") as f: f.write(f"seen={'yes' if ok else 'no'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
