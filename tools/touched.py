"""What a change touches first: the tests that speak of its files, in minutes, before the whole suite starts (Checks). See docs/CURRENT/SYSTEM.md."""
# BATTLE A2 (22 Dec 2026): on a change's branch these tests run on one machine; only when they pass does the whole suite start, once, before his Merge
# (.github/workflows/checks.yml). A red change stops here for about USD 0.05 and not for the price of a whole suite. It never replaces the suite: a file no test names, or a
# first look that ran out of time, goes on to it.
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOST, MINUTES = 12, 9          # test files at most, and minutes at most: the first look is short or it is no saving
ALWAYS = "tests/test_docs_current.py"          # every change of the code changes SYSTEM.md (tools/gen_docs.py): the slip a builder makes most

def changed(base="origin/main"):
    """The files that differ from main (the workflow fetches its newest commit)."""
    return [f for f in subprocess.run(["git", "diff", "--name-only", base, "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines() if f.strip()]

def picks(files):
    """The changed tests first, then the tests that speak most of the changed files (their module's or file's name, a share of the test's own length), MOST at most."""
    if not files: return []
    own = [f for f in files if re.fullmatch(r"tests/test_\w+\.py", f) and os.path.exists(os.path.join(ROOT, f))]
    names = {os.path.basename(f) if f.endswith((".yml", ".js", ".mjs", ".html")) else os.path.splitext(os.path.basename(f))[0] for f in files if not f.startswith(("tests/", "docs/", "DUET/"))}
    names -= {"__init__"}; score = {}
    if names:
        rx = re.compile(r"(?<![\w.])(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")\b")
        for t in sorted(os.listdir(os.path.join(ROOT, "tests"))):
            if not re.fullmatch(r"test_\w+\.py", t): continue
            s = open(os.path.join(ROOT, "tests", t), encoding="utf-8").read(); n = len(rx.findall(s))
            if n: score["tests/" + t] = n / (len(s) + 4000)
    out = own + [t for t in sorted(score, key=lambda t: -score[t]) if t not in own]
    return (out[:MOST - 1] + ([] if ALWAYS in out[:MOST - 1] else [ALWAYS]))[:max(MOST, len(own))]

def main():
    files = changed(); tests = picks(files)
    print(f"{len(files)} file(s) differ from main; the first look runs {len(tests)} test file(s): " + " ".join(tests), flush=True)
    if not tests: return 0
    rc = subprocess.call(["timeout", str(MINUTES * 60), sys.executable, "-m", "pytest", *tests, "-q", "-x", "-p", "no:cacheprovider"], cwd=ROOT)
    if rc in (124, 5): print(f"the first look ended without an answer ({'out of time' if rc == 124 else 'no test ran'}): the whole suite answers"); return 0
    return rc

if __name__ == "__main__": sys.exit(main())
