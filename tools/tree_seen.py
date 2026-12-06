"""Tree seen: answers whether a successful Checks run already tested this commit's exact tree, so a commit on main is not tested twice. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, os, sys, urllib.request

API = "https://api.github.com"
DAYS = 7          # a run older than this is not looked at


def _t(s):
    try: return dt.datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError: return None


def seen(repo, sha, own_run, get, now):
    """(True, run id) when a successful Checks run of the last DAYS days tested this commit's own tree (the same tree id: the tests and checks.yml are
    part of it): a push or a start by hand tested its head commit's tree; a pull request run into main (its pull_requests name base main; an empty list
    answers no) tested the merge with main, which is the branch's own tree only when the branch held all of this commit's parent (behind_by 0).
    Anything else: (False, "")."""
    c = get(f"/repos/{repo}/git/commits/{sha}"); tree = c["tree"]["sha"]; parent = ((c.get("parents") or [{}])[0] or {}).get("sha", "")
    for run in get(f"/repos/{repo}/actions/workflows/checks.yml/runs?status=success&per_page=100")["workflow_runs"]:
        if str(run.get("id")) == str(own_run) or (run.get("head_commit") or {}).get("tree_id") != tree: continue
        t = _t(run.get("created_at"))
        if not t or now - t > dt.timedelta(days=DAYS): continue
        if run.get("event") in ("push", "workflow_dispatch"): return True, str(run["id"])
        into_main = any(((p or {}).get("base") or {}).get("ref") == "main" for p in run.get("pull_requests") or [])      # R4 (M2): a pull request into another branch tested that branch's commits too
        if run.get("event") == "pull_request" and parent and into_main and get(f"/repos/{repo}/compare/{parent}...{run['head_sha']}").get("behind_by") == 0: return True, str(run["id"])
    return False, ""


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
