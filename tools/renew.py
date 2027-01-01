"""CONSTRAINTS.TXT RENEWS ITSELF ONCE A MONTH (lookahead.yml, job renew): made anew, proven, offered as one pull request, never merged. See docs/CURRENT/SYSTEM.md."""
# python -m tools.renew make OUT   a new list by tools/lock.py (torch as today) laid over constraints.txt; "changed=1" to the job when it differs
# python -m tools.renew offer      Checks runs the whole suite on a branch of its own; only a green list reaches the branch of the one pull request
# python -m tools.renew red        one line in the record: which proof was red, with which libraries
# Nothing here sends a message or writes last_error.txt. make and red use the standard library only: they run when the new list does not install.
import os, re, shutil, subprocess, sys

from tools import lock as L

BRANCH = "lock/renew"      # the one branch of the pull request; only this job writes it
WAIT_MIN = 240             # Checks' 18 parts, waited for inside the job's 350 minutes
TITLE = "The exact versions of this month (constraints.txt)"
CULPRIT = (r"No matching distribution found for (\S+)", r"Could not find a version that satisfies the requirement (\S+)", r"Failed building wheel for (\S+)",
           r"Cannot install (.+?) because", r"(the client wants other versions: .+)")


def record(line):
    line = " ".join(str(line).split())
    print("::warning::" + line, flush=True)
    if at := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(at, "a", encoding="utf-8") as f: f.write(line + "\n")


def _read(path):
    with open(path, encoding="utf-8") as f: return f.read()


def today():
    """The list main has: as committed, whatever has been laid over the file since."""
    return L.kept(subprocess.run(["git", "show", "HEAD:" + L.FILE], cwd=L.ROOT, capture_output=True, text=True, check=True).stdout)


def moved(old, new):
    return ", ".join(f"{n} {old.get(n, 'new')} -> {new.get(n, 'gone')}" for n in sorted({*old, *new}) if old.get(n) != new.get(n))


def culprit(text):
    for p in CULPRIT:
        if m := re.search(p, text): return m[1]
    return next((l for l in reversed(text.splitlines()) if l.strip()), "no word from pip")[:200]


def make(out):
    r = subprocess.run([sys.executable, os.path.join(L.ROOT, "tools", "lock.py"), "make", out, "--keep-torch"], cwd=L.ROOT, capture_output=True, text=True)
    print(r.stdout + r.stderr, flush=True)
    if r.returncode: record(f"{L.FILE} stays: a new list could not be made: {culprit(r.stdout + r.stderr)}"); return 1
    got = os.path.join(out, L.FILE)
    if L.kept(_read(got)) == L.kept(): print("the new list is today's list: nothing to do"); return 0
    shutil.copyfile(got, os.path.join(L.ROOT, L.FILE))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f: f.write("changed=1\n")
    return 0


def red():
    what = [n for n in ("install", "sound", "picture") if os.environ.get(n.upper()) == "failure"] or ["a step"]
    record(f"{L.FILE} stays: red at {', '.join(what)} with: {moved(today(), L.kept())}")


def _run(*a, check=True): return subprocess.run(list(a), cwd=L.ROOT, check=check, capture_output=True, text=True)


def offer():
    from tools import repair as REP      # its one road to Checks on a branch (it installs nothing and holds no key)
    changes = moved(today(), L.kept()); trial = "lock-try-" + os.environ.get("GITHUB_RUN_ID", "0")
    _run("git", "checkout", "-b", trial)
    _run("git", "-c", "user.name=lock-bot", "-c", "user.email=bot@users.noreply.github.com", "commit", "-m", TITLE, "--", L.FILE)
    _run("git", "push", "origin", trial)
    try:
        if not REP._suite_green(trial, WAIT_MIN): record(f"{L.FILE} stays: the test suite (Checks) was not green with: {changes}"); return 1
        _run("git", "push", "--force", "origin", f"HEAD:refs/heads/{BRANCH}")
        body = f"Made by lookahead.yml (job renew). The install, the sound proof, the free rehearsal and Checks' whole suite were green. Nothing merges it by itself.\n\nChanged: {changes}"
        found = _run("gh", "pr", "list", "--head", BRANCH, "--state", "open", "--json", "number", "--jq", ".[0].number // empty", check=False)
        if found.returncode: record(f"{L.FILE}: the green list is on branch {BRANCH}; GitHub did not say whether its pull request is open"); return 1
        n = found.stdout.strip()
        pr = _run("gh", "pr", "edit", n, "--body", body, check=False) if n else _run("gh", "pr", "create", "--base", "main", "--head", BRANCH, "--title", TITLE, "--body", body, check=False)
        if pr.returncode:      # an open one already holds the new commit; only its words, or a new one, are missing
            record(f"{L.FILE}: the green list is on branch {BRANCH}; its pull request was not {'reworded' if n else 'opened'}: {pr.stderr[:200]}"); return 1
        return 0
    finally:
        _run("git", "push", "origin", "--delete", trial, check=False)


if __name__ == "__main__":
    do, at = (sys.argv[1:] + ["", ""])[:2]
    if do == "make": sys.exit(make(at))
    elif do == "offer": sys.exit(offer())
    elif do == "red": red()
    else: sys.exit("make OUT | offer | red")
