"""Bitten: the check of a repair or a build on a private repository: the walks of a whole film, the money stops, the tests the change bites and the look ahead's list, on one machine. See docs/CURRENT/SYSTEM.md."""
# M11. A test is bitten by a change when it is the changed file or names a changed file (a module by its import or path, any other file by its name). What
# Look Ahead calls BITTEN (lookahead.yml, the tests a date has bitten) is read from that file, not copied. The minutes are counted here, on the machine itself:
# the walks, the money stops and the changed tests always run; the rest runs in batches until MINUTES are used, and what did not fit is named.
import glob, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WALKS = ("tests/test_realwalk_28dec.py", "tests/test_long_road.py")
PAPERS = "tests/test_docs_current.py"          # the map of the program stays true
MONEY = tuple(f"tests/test_{n}.py" for n in ("moneygates_28dec", "money_27dec", "v12_money", "tools_partb_money", "monthmoney_27dec", "patch1_money", "pr10_machine_time", "repair_money_24dec",
                                             "hunt_money_24dec", "longmoney_26dec", "m6_picture_stop", "s1d_money", "duet20_f14_budget_words", "duet20_f2_outage_cap", "duet20_f9_stall_money", "c2_long_stop"))
MINUTES = 32          # of the job's 60: the installs, Plan Guard and the rehearsal come first, and the last batch may run over
BATCH = 4

def look_ahead_list(root=ROOT):
    import yaml
    with open(os.path.join(root, ".github", "workflows", "lookahead.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f)["jobs"]["ahead"]["env"]["BITTEN"].split()

def _names(path):
    """The pattern by which a test names this file."""
    m = re.fullmatch(r"(whatifs|tools)/(?:.+/)?([^/]+)\.py", path)
    if not m: return re.compile(rf"(?<![\w-]){re.escape(os.path.basename(path))}(?![\w-])")
    top, stem = m.groups()
    return re.compile(rf"\b{top}(?:\.\w+)*\.{stem}\b|{top}/(?:\w+/)*{stem}\.py|\bfrom {top}(?:\.\w+)* import [^\n#]*\b{stem}\b")

def choose(changed_files, root=ROOT):
    """(must, more): what always runs, and what runs while the minutes last - the tests that name the rarest changed file first, then the rest of the look ahead's list."""
    tests = {}
    for f in sorted(glob.glob(os.path.join(root, "tests", "test_*.py"))):
        with open(f, encoding="utf-8") as fh: tests["tests/" + os.path.basename(f)] = fh.read()
    must = [f for f in dict.fromkeys([*WALKS, *MONEY, PAPERS, *(p for p in changed_files if p in tests)]) if f in tests]
    weight = {}
    for p in changed_files:
        if p in tests or p.startswith("docs/"): continue          # the papers have their own test, on the look ahead's list
        rx = _names(p); hit = [t for t, text in tests.items() if rx.search(text)]
        for t in hit: weight[t] = weight.get(t, 0.0) + 1.0 / len(hit)
    named = [t for t in sorted(weight, key=lambda t: (-weight[t], t)) if t not in must]
    whole = set(must) | set(named)
    return must, named + [t for t in look_ahead_list(root) if t.split("::")[0] not in whole]

def changed(base, root=ROOT):
    """The files that differ from `base`, or None when that cannot be read. `base` is a second checkout of what the change is compared with (a folder), or a commit the
    checkout already holds ("HEAD^"). Nothing is fetched: the job keeps no token on disk."""
    def git(where, *args):
        out = subprocess.run(["git", "-C", where, *args], capture_output=True, text=True, timeout=300)
        if out.returncode: raise OSError(out.stderr)
        return out.stdout.splitlines()
    try:
        other = os.path.join(root, base)
        if os.path.isdir(other):
            if not os.path.isdir(os.path.join(other, ".git")): return None          # else git would answer for the folder above it: "nothing changed"
            was, now = (set(git(d, "ls-files", "-s")) for d in (other, root))
            return sorted({line.split("\t", 1)[1] for line in was ^ now})
        return git(root, "diff", "--name-only", "--no-renames", base, "HEAD")
    except (OSError, subprocess.SubprocessError): return None

def listed(path):
    """The changed files as the step "What this change touches" wrote them, or None."""
    try:
        with open(path, encoding="utf-8") as f: return f.read().splitlines()
    except OSError: return None

def _pytest(files):
    return subprocess.run([sys.executable, "-m", "pytest", *files, "-q"], cwd=ROOT).returncode

def main(argv=None, run=None, clock=time.monotonic, listed=listed):
    """`--changed <base>` prints the files a change touches; `<that list>` runs the tests they bite."""
    argv = sys.argv[1:] if argv is None else argv; run = run or _pytest; start = clock()
    if argv[:1] == ["--changed"]:
        files = changed(argv[1], ROOT)
        print("\n".join(files or [])); return 1 if files is None else 0
    files = listed(argv[0])
    if files is None:
        print("::error title=Bitten tests::what the change touches could not be read, so no test can be chosen: nothing is taken for green"); return 1
    must, more = choose(files)
    print(f"bitten: {len(files)} changed file(s); {len(must)} test files always, {len(more)} while the minutes last", flush=True)
    rc = 1 if run(must) else 0
    for i in range(0, len(more), BATCH):
        if clock() - start >= MINUTES * 60:
            print(f"::warning title=Bitten tests left out::{len(more) - i} test files did not fit {MINUTES} minutes: " + " ".join(more[i:])[:3000], flush=True); break
        if run(more[i:i + BATCH]): rc = 1
    return rc

if __name__ == "__main__":
    sys.exit(main())
