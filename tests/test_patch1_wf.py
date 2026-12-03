"""PATCH1 lane L-WF (rows MED6, R2-L4 and FR1b = E6 (i)): the workflow files, read as GitHub reads them. Each rule is a small function
`_..._issues(text) -> [problem, ...]` that is asserted EMPTY on every real file of .github/workflows AND NON-EMPTY on a bad text written here
(the planted fault lives in this file, never in a real one), so a rule that can no longer see its fault fails too. A workflow cannot run in a
test; its parsed text is what GitHub runs (yaml.safe_load, as tests/test_af_L7d.py does)."""
import glob, os, re
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF_DIR = os.path.join(ROOT, ".github", "workflows")
SIGNIN = os.path.join(WF_DIR, "google_signin.yml")


def _yaml():
    return pytest.importorskip("yaml")


def _real_files():
    """[(file name, text)] of every workflow file; never empty (an empty list would pass every rule)."""
    fs = sorted(glob.glob(os.path.join(WF_DIR, "*.yml")))
    assert fs, "no workflow file under .github/workflows"
    return [(os.path.basename(f), open(f, encoding="utf-8").read()) for f in fs]


def _load(text):
    y = _yaml().safe_load(text)
    return y if isinstance(y, dict) else {}


def _jobs(y):
    return [(n, j) for n, j in (y.get("jobs") or {}).items() if isinstance(j, dict)]


def _steps(job):
    return [s for s in job.get("steps") or [] if isinstance(s, dict)]


def _runs(job):
    return [str(s["run"]) for s in _steps(job) if s.get("run") is not None]


def _all_clean(rule):
    """{file: problems} of the real files that break `rule`; {} = every real file keeps it."""
    out = {}
    for f, t in _real_files():
        bad = rule(t)
        if bad: out[f] = bad
    return out


def _wf(run, job_env=None, step_env=None):
    """A one-job, one-step workflow text around the shell text `run` (a block scalar, so any shell text fits); env values are written as given."""
    t = "name: t\non: workflow_dispatch\njobs:\n  j:\n    runs-on: ubuntu-latest\n"
    if job_env: t += "    env:\n" + "".join("      %s: %s\n" % kv for kv in job_env.items())
    t += "    steps:\n      - name: s\n"
    if step_env: t += "        env:\n" + "".join("          %s: %s\n" % kv for kv in step_env.items())
    return t + "        run: |\n" + "".join("          %s\n" % ln for ln in run.splitlines())


# ---------------------------------------------------------------- 1. no typed or event text inside a script
DIRECT = re.compile(r"\$\{\{\s*(?:inputs|github\.event)\.")


def _direct_text_issues(text):
    """A `run` that holds `${{ inputs.` or `${{ github.event.` pastes text a person typed (or an event carried) into the script itself: a quote
    in it ends the string and the rest runs as shell. Such text reaches a script only through env, or from the event file."""
    return [f"job {n}: {r.strip()[:120]}" for n, j in _jobs(_load(text)) for r in _runs(j) if DIRECT.search(r)]


def test_no_run_line_takes_an_input_or_event_text_directly():
    assert _all_clean(_direct_text_issues) == {}
    assert _direct_text_issues(_wf('python tools/google_signin.py "$ADDR"', step_env={"ADDR": "${{ inputs.pasted_address }}"})) == []      # through env: allowed
    for bad in ('python tools/google_signin.py "${{ inputs.pasted_address }}"', 'echo "${{ github.event.inputs.kind }}"',
                'gh issue view "${{github.event.issue.number}}"'):
        assert _direct_text_issues(_wf(bad)), bad


# ---------------------------------------------------------------- 2. a command picked by an input is refused unless it is listed
CASE, CALL = 'case "$CMD" in', 'whatifs.cli "$CMD"'
GOOD_CASE = ('set -eu\ncase "$CMD" in\n  firstrun|salvo) python -m whatifs.cli "$CMD" ;;\n'
             '  *) echo "::error::refused: unknown command"; exit 2 ;;\nesac')


def _case_issues(text):
    """A command picked by an input (`whatifs.cli "$CMD"`) runs only inside `case "$CMD" in ... esac`; every branch names plain command words
    (`[a-z_|]` only, no wildcard) and the `*)` branch refuses: it holds `exit 2` and no `python`."""
    out = []
    for n, j in _jobs(_load(text)):
        for r in _runs(j):
            if CALL not in r: continue
            if CASE not in r or "esac" not in r.split(CASE, 1)[1]:
                out.append(f"job {n}: {CALL} runs with no {CASE} ... esac around it"); continue
            body = r.split(CASE, 1)[1].split("esac", 1)[0]
            if body.count(CALL) != r.count(CALL): out.append(f"job {n}: a {CALL} stands outside the case")
            branches = {}
            for chunk in (c.strip() for c in body.split(";;")):
                if not chunk: continue
                pat, shut, rest = chunk.partition(")")
                if not shut:
                    out.append(f"job {n}: a case branch with no pattern: {chunk[:60]!r}"); continue
                branches[pat.strip()] = rest
            for pat in branches:
                if pat != "*" and not re.fullmatch(r"[a-z_|]+", pat): out.append(f"job {n}: branch {pat!r} is not a list of plain command words")
            star = branches.get("*")
            if star is None: out.append(f"job {n}: no *) branch - an unknown command is not refused")
            else:
                if not re.search(r"\bexit 2\b", star): out.append(f"job {n}: the *) branch does not end the job with exit 2")
                if "python" in star: out.append(f"job {n}: the *) branch runs python")
    return out


def test_a_command_picked_by_input_is_refused_unless_listed():
    assert _all_clean(_case_issues) == {}
    real = [f for f, t in _real_files() if CALL in t]
    assert "floorkit.yml" in real, real                                                       # the rule reads the one real place it guards (FR-1b)
    env = {"CMD": "${{ inputs.task }}"}
    assert _case_issues(_wf(GOOD_CASE, step_env=env)) == []
    for find, repl in (('"; exit 2 ;;', '" ;;'),                                               # the *) branch without its exit (the design's planted fault)
                       ("*) echo", '*) python -m whatifs.cli "$CMD"; echo'),                    # the *) branch runs the command anyway
                       ("firstrun|salvo)", "firstrun|sal*)"),                                   # a wildcard lets an unlisted word through
                       ('  *) echo "::error::refused: unknown command"; exit 2 ;;\n', "")):     # no *) branch at all
        assert GOOD_CASE.count(find) == 1, find
        assert _case_issues(_wf(GOOD_CASE.replace(find, repl), step_env=env)), repl
    assert _case_issues(_wf('python -m whatifs.cli "$CMD"', step_env=env))                      # no case at all


# ---------------------------------------------------------------- 3. no run line prints a key its job holds
def _secret_names(y, job):
    """The env names whose value holds `secrets.`: the workflow's, the job's and every step's of this job."""
    envs = [y.get("env"), job.get("env")] + [s.get("env") for s in _steps(job)]
    return sorted({str(k) for e in envs if isinstance(e, dict) for k, v in e.items() if "secrets." in str(v)})


def _echo_issues(text):
    """No `run` line of a job prints a key the job holds: `echo` / `printf` with `$NAME` or `${NAME` on the same line."""
    y = _load(text); out = []
    for n, j in _jobs(y):
        names = _secret_names(y, j)
        for r in _runs(j):
            for ln in r.splitlines():
                out += [f"job {n}: prints {k}: {ln.strip()[:120]}" for k in names if re.search(r"(echo|printf)[^\n]*\$\{?" + re.escape(k) + r"\b", ln)]
    return out


def test_no_run_line_echoes_a_secret():
    assert _all_clean(_echo_issues) == {}
    assert sum(len(_secret_names(_load(t), j)) for _, t in _real_files() for _, j in _jobs(_load(t))) > 0       # the rule sees the real keys
    job_env = {"WA_TOKEN": "${{ secrets.WA_TOKEN }}", "GH_REPO": "${{ github.repository }}"}
    step_env = {"G_REFRESH": "${{ secrets.G_REFRESH }}"}
    good = 'echo "sending for $GH_REPO"\npython -m whatifs.cli tick'
    assert _echo_issues(_wf(good, job_env, step_env)) == []
    for bad in ('echo "$WA_TOKEN"', "printf '%s' \"${G_REFRESH}\" | base64", 'echo "key $WA_TOKEN" >> "$GITHUB_STEP_SUMMARY"'):
        assert _echo_issues(_wf(good + "\n" + bad, job_env, step_env)), bad


# ---------------------------------------------------------------- 4. every cli command a workflow names exists (MED6)
def _cli_commands():
    """The commands whatifs/cli.py dispatches: `if cmd == "x"` / `elif cmd == "x"` and `if cmd in ("x", ...)` at the start of a line (main's chain)."""
    src = open(os.path.join(ROOT, "whatifs", "cli.py"), encoding="utf-8").read()
    got = set(re.findall(r'^\s*(?:el)?if cmd == "(\w+)"', src, re.M))
    for m in re.finditer(r"^\s*(?:el)?if cmd in \(([^)]*)\)", src, re.M): got |= set(re.findall(r'"(\w+)"', m.group(1)))
    return got


def _cli_issues(text, cmds=None):
    """Every command word after `whatifs.cli ` in a `run` is one cli.py dispatches. A quoted shell variable ("$CMD", "$RELEASE_ACTION") is
    skipped: the case rule above, or the job that sets it, picks its word. An unquoted variable is read as a word and refused."""
    cmds = _cli_commands() if cmds is None else cmds; out = []
    for n, j in _jobs(_load(text)):
        for r in _runs(j):
            for m in re.finditer(r"whatifs\.cli\s+(\S+)", r):
                tok = m.group(1).rstrip(";)")
                if re.fullmatch(r'"\$\{?\w+\}?"', tok): continue
                w = re.match(r"[a-z_0-9]+", tok)
                if not w or w.group(0) not in cmds: out.append(f"job {n}: `whatifs.cli {tok}` names no command of whatifs/cli.py")
    return out


def test_every_cli_command_a_workflow_names_exists():
    cmds = _cli_commands()
    assert {"tick", "produce", "special", "floorkit"} <= cmds, sorted(cmds)                    # the reader reads main's chain
    assert _all_clean(_cli_issues) == {}
    ok = 'python -m whatifs.cli special --kind special --if-due\npython -m whatifs.cli "$CMD" "$EP"\nx=$(python -m whatifs.cli preprod --check | tail -n 1)'
    assert _cli_issues(_wf(ok)) == []
    old = _cli_issues(_wf("python -m whatifs.cli pilot --if-due"))     # MED6: the step special.yml ran on every scheduled day; cli.py has no `pilot` branch (it raised)
    assert len(old) == 1 and "pilot" in old[0], old
    assert _cli_issues(_wf("python -m whatifs.cli $CMD"))                                       # an unquoted variable is refused


# ---------------------------------------------------------------- 5. the one-time sign-in job (R2-L4)
OLD_SIGNIN = """name: Google Sign-in (one time)
on:
  workflow_dispatch:
    inputs:
      pasted_address:
        description: "Leave EMPTY the first time."
        required: false
jobs:
  signin:
    runs-on: ubuntu-latest
    env:
      G_CLIENT_ID: ${{ secrets.G_CLIENT_ID }}
      G_CLIENT_KEY: ${{ secrets.G_CLIENT_KEY }}
      OWNER_EMAIL: ${{ secrets.OWNER_EMAIL }}
      G_REFRESH: ${{ secrets.G_REFRESH }}
      PASTED: ${{ github.event.inputs.pasted_address }}
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
      - run: pip install -q "requests>=2.31,<3"
      - run: python tools/google_signin.py "$PASTED"
"""


def _signin_issues(text):
    """The one-time sign-in job: its token reads only, its checkout leaves no token on disk, and the pasted one-time code sits in no env block
    (GitHub prints a job's env in its public log) - the last step reads it from the event file."""
    y = _load(text); out = []
    if y.get("permissions") != {"contents": "read"}: out.append("the workflow's token is %r, not contents: read" % (y.get("permissions"),))
    job = (y.get("jobs") or {}).get("signin")
    if not isinstance(job, dict): return out + ["no job signin"]
    if job.get("permissions") not in (None, {"contents": "read"}): out.append("the job widens its token: %r" % (job.get("permissions"),))
    envs = [y.get("env") or {}, job.get("env") or {}] + [s.get("env") or {} for s in _steps(job)]
    if any("PASTED" in e or "pasted_address" in str(e) for e in envs): out.append("the pasted one-time code sits in an env block (printed in the public log)")
    runs = _runs(job)
    if not runs or "GITHUB_EVENT_PATH" not in runs[-1]: out.append("the last run does not read the pasted address from the event file")
    co = [s for s in _steps(job) if str(s.get("uses", "")).startswith("actions/checkout")]
    if any((s.get("with") or {}).get("persist-credentials") is not False for s in co): out.append("a checkout leaves the workflow token on disk")
    return out


def test_the_signin_job_is_read_only_and_holds_no_pasted_code():
    t = open(SIGNIN, encoding="utf-8").read()
    assert _signin_issues(t) == [], _signin_issues(t)
    y = _load(t); job = y["jobs"]["signin"]
    assert y["permissions"] == {"contents": "read"} and "PASTED" not in job["env"] and "GITHUB_EVENT_PATH" in _runs(job)[-1]
    assert "jq -r '.inputs.pasted_address" in _runs(job)[-1]                                    # the field the form fills, read from the event file
    old = _signin_issues(OLD_SIGNIN)       # the file before this row: no permissions, PASTED in the env, the code on the command line, the token left on disk
    assert len(old) == 4, old


# ---------------------------------------------------------------- 6. the words PATCH1 corrected stay corrected (PATCH2 S5)
FIXED_WORDS = (      # (file under the repo root, the words PATCH1 wrote, the words it removed): each pin fails when the old words come back or the new ones go
    (".github/workflows/dash.yml", "The payload is ciphertext (AES-GCM); GitHub prints it, still encrypted, in this job's public log -",
     "The payload is never printed (K32)."),
    (".github/workflows/dash.yml", "# whoever later holds WA_RELAY_KEY could read old taps, so that key is changed if it ever leaks (K32).",
     "The payload is never printed"),
    (".github/workflows/whatsapp.yml", "The payload is ciphertext (AES-GCM); GitHub prints it, still encrypted, in this job's public log -",
     "Nothing of the conversation is printed here (K32)."),
    (".github/workflows/whatsapp.yml", "# whoever later holds WA_RELAY_KEY could read old messages, so that key is changed if it ever leaks (K32).",
     "Nothing of the conversation is printed"),
    ("docs/CURRENT/DAILY_ROUTINE.md", "on GitHub open Actions, choose the workflow of .github/workflows/floorkit.yml (use the name on its line 1), "
     "Run workflow with task `firstrun`, and read its first red line", "ask the session to run `cli firstrun`"),
    ("docs/CURRENT/ENFORCEMENT_MATRIX.md", "a classed change opens a research question to R&D (rnd.gaps); this watch adopts nothing by itself - an adoption, "
     "when R&D and the Council take it up, is an experiment arm with a holdout", "every adoption is an experiment arm with a holdout"),
)


def test_the_words_patch1_corrected_are_pinned():
    """Rules 1-3 above guard text PATCH1 did not change (they pass on the tree before it too); these are PATCH1's word fixes that no rule reads:
    the two owner workflows no longer say their payload is never printed (GitHub prints it, encrypted), the daily routine's first IF RED names the
    Actions road, and the platform-change row of the matrix says the watch adopts nothing by itself. Each is read as text (comments are no YAML data),
    so line ends do not matter; the routine's pin is held to its own line 1."""
    for rel, new, old in FIXED_WORDS:
        t = open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8").read()
        assert new in t and old not in t, (rel, "missing: " + new if new not in t else "back: " + old)
    routine = open(os.path.join(ROOT, "docs", "CURRENT", "DAILY_ROUTINE.md"), encoding="utf-8").read().splitlines()
    first = [ln for ln in routine if ln.startswith("1. YOUR HAND |")]
    assert len(first) == 1 and FIXED_WORDS[4][1] in first[0].split("| IF RED:", 1)[1], first
