"""v12 B10, section 1: the tree and the workflows are clean - a crash leaves its record outside the repository and never hides the first error
(issues 110, 266); every workflow installs ffmpeg through the one bounded step (issue 94). See docs/CURRENT/SYSTEM.md."""
import inspect, json, os, re, shutil, subprocess, sys, tempfile
import pytest
import yaml
from whatifs import core, truth as TRU
from whatifs.org import DEPARTMENTS, registry as REG, runner as ORG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows")

# ------------------------------------------------------------------ step 1: the crash record leaves the tree
def _crash(monkeypatch, first, second):
    from whatifs import cli, manage
    secret = "Zq7Wx2Lp9Rt4"                                                                       # 12 characters: scrub hides a key of 8 or more
    monkeypatch.setenv("ANTHROPIC_KEY", secret); monkeypatch.delenv("WI_CRASH_FILE", raising=False)
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(second)); monkeypatch.chdir(first)
    def boom(): raise RuntimeError(f"boom {secret}")
    monkeypatch.setattr(manage, "monthly_brief", boom); monkeypatch.setattr(sys, "argv", ["cli", "brief"])
    return cli, secret

def test_a_crash_writes_its_record_outside_the_tree_and_never_hides_the_error(monkeypatch, tmp_path):
    first, second = tmp_path / "cwd", tmp_path / "tmp"; first.mkdir(); second.mkdir()
    cli, secret = _crash(monkeypatch, first, second)
    with pytest.raises(RuntimeError, match="boom"): cli.main()
    assert not (first / "last_error.txt").exists(), "the crash record was written into the current folder - on a laptop that is the repository"
    rec = core.crash_file()
    assert rec == os.path.join(str(second), "reality-engine", "last_error.txt") and os.path.exists(rec), rec
    t = open(rec, encoding="utf-8").read()
    assert "boom" in t and "***" in t and secret not in t, "the record is not scrubbed"
    monkeypatch.setenv("WI_CRASH_FILE", str(second / "job.txt")); assert core.crash_file() == str(second / "job.txt")   # the uploading jobs name the place
    monkeypatch.delenv("WI_CRASH_FILE")
    for err in (OSError("disk full"), ValueError("x")):                                           # writing the record can fail itself (REV1 1: a lone surrogate is a ValueError)
        def bad(e=err): raise e
        monkeypatch.setattr(core, "crash_file", bad)
        with pytest.raises(RuntimeError, match="boom"): cli.main()                                 # the first error is still the one raised

def test_the_crash_file_is_ignored_and_not_tracked():
    assert "last_error.txt" in open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read().splitlines()
    try: r = subprocess.run(["git", "ls-files", "last_error.txt"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    except FileNotFoundError: r = None
    if r is not None and r.returncode == 0: assert r.stdout.strip() == "", "last_error.txt is still tracked: git rm --cached last_error.txt"
    else: assert not os.path.exists(os.path.join(ROOT, "last_error.txt"))                          # not a git checkout (a buyer's unpacked package): the record is not in it

def _uploading_jobs():
    for f in sorted(x for x in os.listdir(WF) if x.endswith((".yml", ".yaml"))):
        y = yaml.safe_load(open(os.path.join(WF, f), encoding="utf-8")) or {}
        for name, job in (y.get("jobs") or {}).items():
            if any("last_error.txt" in str((st.get("with") or {}).get("path", "")).split() for st in job.get("steps") or []): yield f, name, job

def test_every_job_that_uploads_the_crash_record_names_where_it_is():
    jobs = list(_uploading_jobs())
    assert {("fix.yml", "fix"), ("pipeline.yml", "produce"), ("pipeline.yml", "release"), ("preprod.yml", "preprod"), ("preview.yml", "preview")} <= {(f, n) for f, n, _ in jobs}
    bad = [f"{f} job {n}" for f, n, j in jobs if (j.get("env") or {}).get("WI_CRASH_FILE") != "last_error.txt"]
    assert not bad, f"these jobs upload last_error.txt but do not set WI_CRASH_FILE: last_error.txt in their env: {bad}"

# ------------------------------------------------------------------ step 2: ffmpeg through the one bounded step
USE = ("      - name: Install ffmpeg (bounded; when GitHub's regional Ubuntu mirror does not answer, the main archive is used)\n"
       "        timeout-minutes: 30\n        uses: ./.github/actions/ffmpeg\n")
TRENDS_NEW = USE + "        with:\n          extra: espeak-ng fonts-dejavu-core\n      - name: Tools\n        run: |\n"
TRENDS_OLD = "      - name: Tools\n        run: |\n          sudo apt-get update -y -qq && sudo apt-get install -y -qq ffmpeg espeak-ng fonts-dejavu-core > /dev/null\n"
LOUD = ('        for p in $EXTRA; do dpkg -s "$p" > /dev/null 2>&1 || { echo "::error title=$p could not be installed::no Ubuntu package mirror answered '
        '(not a fault of the code): run the workflow again later"; exit 2; }; done\n')
BREAKS = [                                                                                         # (file under .github, find, replace, issues expected, words of one of them)
    ("workflows/trends.yml", TRENDS_NEW, TRENDS_OLD, 2, ".github/workflows/trends.yml: installs a package on its own"),
    ("actions/ffmpeg/action.yml", "sudo timeout 600 apt-get", "sudo apt-get", 1, "lost 'timeout 600'"),
    ("actions/ffmpeg/action.yml", 'run the workflow again later"\n          exit 1\n', 'run the workflow again later"\n', 1, "a failed install no longer stops the job"),
    ("workflows/checks.yml", "        uses: ./.github/actions/ffmpeg\n", "        run: ffmpeg -version\n", 1, ".github/workflows/checks.yml: names ffmpeg but does not use"),
    ("actions/ffmpeg/action.yml", LOUD, "", 1, "lost '::error title=$p could not be installed'"),
]

def test_every_workflow_installs_ffmpeg_through_the_one_bounded_step(tmp_path):
    assert TRU.workflow_issues() == [], TRU.workflow_issues()
    a = yaml.safe_load(open(os.path.join(ROOT, ".github", "actions", "ffmpeg", "action.yml"), encoding="utf-8"))
    assert a["runs"]["using"] == "composite" and a["inputs"]["extra"]["default"] == ""
    assert not [f for f in os.listdir(WF) if "setup-node@v4" in open(os.path.join(WF, f), encoding="utf-8").read()], "issue 37: setup-node@v4 runs on the deprecated Node.js 20"
    for i, (rel, find, repl, n, words) in enumerate(BREAKS):
        root = tmp_path / f"b{i}"; shutil.copytree(os.path.join(ROOT, ".github"), root / ".github")
        p = root / ".github" / rel; t = open(p, encoding="utf-8").read(); assert t.count(find) == 1, (rel, find)
        with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(t.replace(find, repl))
        got = TRU.workflow_issues(str(root))
        assert len(got) == n and any(words in g for g in got), (rel, got)


# ------------------------------------------------------------------ step 3: the registry ends whole - the last doors run under the runner
def _sessions(dept, trig): return [r for r in core.store().rows("Sessions") if r.get("dept") == dept and r.get("trigger") == trig]

def test_no_department_is_pending_and_the_research_job_runs_under_the_runner(monkeypatch, capsys):
    from whatifs import cli
    assert REG.entry_issues() == [] and set(REG.ENTRY) | set(REG.PENDING) == set(DEPARTMENTS) and not set(REG.ENTRY) & set(REG.PENDING)
    # B10 3.1 needs C, L and D0 in ENTRY (B6b, B8, B9 - not on S0): the APPLIER adds here  assert REG.PENDING == {} and set(DEPARTMENTS) <= set(REG.ENTRY)  (N/TYPED_B10.md)
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "research"]); cli.main()
    n = int(re.search(r"signals=(\d+)", capsys.readouterr().out).group(1))
    rows = _sessions("D2", "brief"); assert len(rows) == 1 and rows[0]["status"] == "ok", rows             # one R&D run with a trigger of its own
    tks = [t for t in core.store().rows("Takeaways") if t.get("session_id") == rows[0]["id"]]; assert tks, "the hand-started brief wrote no takeaway"
    m = tks[0]["measures"]; m = json.loads(m) if isinstance(m, str) else m
    assert n > 0 and int(m["signals"]) == n, (n, m)                                                      # the takeaway carries the brief's own count

def test_the_last_doors_run_under_the_runner(monkeypatch, capsys):
    from whatifs import cli, manage, spinoff
    monkeypatch.setattr(spinoff, "run", lambda force=False: {"ok": 1})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "casefiles"]); cli.main()
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": 1}                    # (a) the printed line is the product's, unchanged
    rows = _sessions("D14", "casefiles"); assert len(rows) == 1 and rows[0]["status"] == "ok", rows
    ORG.work("D5", "rescue", "", lambda b: []); assert len(_sessions("D5", "rescue")) == 1 and REG.entry_issues() == []      # (b)
    src = inspect.getsource(manage.learn); assert 'ORG10.work("D5", "rescue", "", lambda b: pkg_rescue(), measure=' in src and "try: pkg_rescue()" not in src     # (c) the daily job's one caller, with its measure
    from whatifs import specials                                                                     # the special and the trends job: each run writes its takeaway (status ok)
    monkeypatch.setattr(specials, "run", lambda kind="special", force=False, publish=True: {"ok": False, "why": "not due"})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "special"]); cli.main()
    assert "not due" in capsys.readouterr().out and [r["status"] for r in _sessions("D14", "special")] == ["ok"]
    monkeypatch.setattr(manage, "trend_scout", lambda: {"exploding": [{"title": "t"}]})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "trends"]); cli.main(); assert [r["status"] for r in _sessions("D2", "trends")] == ["ok"]
    # (d) REG.PENDING == {} is the APPLIER's line of 3.1 (it needs B6b, B8, B9 - N/TYPED_B10.md HAND-OVER)

# ------------------------------------------------------------------ step 4: the registry's scan sees every runner call
UNREADABLE = {
    "zz_a.py": ("from whatifs.org.runner import work\n", 'imports the runner\'s work by name - call it as RUN.work("<dept>", "<trigger>", ...)'),
    "zz_b1.py": ('from whatifs.org import runner as RUN\ndef f(d): return RUN.work(d, "x", "", None)\n', "a runner call whose department or trigger is not written out"),
    "zz_b2.py": ('import whatifs.org.runner as X\ndef f(t): return X.work("D5", t, "", None)\n', "a runner call whose department or trigger is not written out"),
    "zz_c.py": ("from whatifs.org import runner as RUN\nf = RUN.work\n", "the runner's work is given another name"),
    "zz_bare.py": ("import whatifs.org.runner\n", "imports the runner without a name - write: from whatifs.org import runner as RUN"),
    "zz_rel1.py": ("from .runner import work\n", "imports the runner by a relative path - write: from whatifs.org import runner as RUN"),
    "zz_rel2.py": ("from . import runner\n", "imports the runner by a relative path - write: from whatifs.org import runner as RUN"),
    "zz_lit.py": ('from whatifs.org import runner as RUN\ndef f(ep): return RUN.work("D5", "x", ep, None)\n', "runner call for D5 'x' is not in the registry"),
    "zz_sub.py": ("import subprocess\ndef f(x, y): return subprocess.run(x, y)\n", None),
}

def test_the_scan_refuses_a_runner_call_it_cannot_read(tmp_path):
    shutil.copytree(os.path.join(ROOT, "whatifs"), tmp_path / "whatifs", ignore=shutil.ignore_patterns("__pycache__"))
    assert REG.entry_issues(str(tmp_path)) == []                                                         # the real tree: 28+ calls, all written out
    for name, (src, _w) in UNREADABLE.items(): (tmp_path / "whatifs" / "org" / name).write_text(src, encoding="utf-8")
    want = sorted(f"whatifs/org/{name}: {w}" for name, (_s, w) in UNREADABLE.items() if w)
    assert sorted(REG.entry_issues(str(tmp_path))) == want                                               # each file exactly its issue; the literal call only the old one; subprocess.run none


# ------------------------------------------------------------------ RULINGS_U3c 6: each new run measures its own work, never the world's
def test_each_new_run_measures_its_own_work_never_the_worlds(monkeypatch, capsys, setting):
    import datetime as dt
    from whatifs import cli, manage as MG, specials as SP
    assert MG.m_trends({k: [] for k in ("exploding", "rules_for_room", "rising_angles", "platform_changes")}) == {"parts_missing": 0, "parts_read_pct": 100.0}
    assert MG.m_trends({"exploding": [{"title": "t"}] * 9}) == {"parts_missing": 3, "parts_read_pct": 25.0} and MG.m_trends(None) == {"parts_missing": 4, "parts_read_pct": 0.0}
    assert SP.m_reel({"ok": True}) == SP.m_reel({"ok": False, "why": "this month's specials money is used"}) == {"left_unanswered": 0, "answered_pct": 100.0}
    assert SP.m_reel({"ok": False, "why": "boom", "failed": True}) == SP.m_reel(None) == SP.m_reel({}) == {"left_unanswered": 1, "answered_pct": 0.0}
    def boom(*a, **k): raise RuntimeError("boom")
    monkeypatch.setattr(SP, "S", boom)                  # the FIRST call inside specials.run's try: `S("SPECIALS_ON", bool)` (its first line)
    assert SP.run(kind="special", force=True).get("failed") is True
    monkeypatch.setattr(SP, "S", core.S)
    setting("PKG_RESCUE_ON", "TRUE"); setting("PKG_RESCUE_HOURS", "24"); now = core.now_utc(); st = core.store()
    st.append("Episodes", [{"episode_id": "e1", "status": "LIVE", "yt_id": "y1", "slot_et": core.iso(now - dt.timedelta(hours=30)), "pkg_check": ""},
                           {"episode_id": "e2", "status": "LIVE", "yt_id": "y2", "slot_et": core.iso(now - dt.timedelta(hours=2)), "pkg_check": ""}])
    assert MG.m_rescue([]) == {"left_unchecked": 1, "checked_pct": 0.0} and MG.m_rescue([("e0", "kept: on pace")]) == {"left_unchecked": 1, "checked_pct": 50.0}
    st.update("Episodes", "episode_id", "e1", {"pkg_check": {"action": "kept: on pace"}})
    assert MG.m_rescue([]) == {"left_unchecked": 0, "checked_pct": 100.0}                  # y2 is not yet owed
    setting("PKG_RESCUE_ON", "FALSE"); st.update("Episodes", "episode_id", "e1", {"pkg_check": ""})
    assert MG.m_rescue([]) == {"left_unchecked": 0, "checked_pct": 100.0}                  # switched off, nothing is owed
    ceiling = {"ok": False, "why": "the 14-Shorts-a-week ceiling is reached"}            # steady: a gate's correct no is no finding
    seq = iter([{"ok": True}, ceiling, {"ok": True}, ceiling, {"ok": True}])
    monkeypatch.setattr(SP, "run", lambda kind="special", force=False, publish=True: next(seq))
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "special"])
    for _ in range(5): cli.main()
    t = [x for x in core.store().rows(ORG.TTAB) if x.get("dept") == "D14" and x.get("trigger") == "special"]; assert len(t) == 5 and not t[-1].get("novel"), t[-1]


# ------------------------------------------------------------------ step 5: no older door is left; a special is made and HELD
def test_no_older_door_is_left(monkeypatch, setting):
    from whatifs import pilots, herostill, insights, publish as PUB, specials as SP
    assert TRU.OLD_DOORS == {} and TRU.OLD_DOORS_MAX == 0 and TRU.short_doors() == [] and TRU.door_issues() == []
    assert [(m.__name__, f) for m, f in ((pilots, "run"), (herostill, "make_for_episode"), (insights, "post_drop"), (SP, "_publish")) if hasattr(m, f)] == []
    def never(*a, **k): raise AssertionError("an older door posted")
    for f in ("yt_upload", "ig_reel", "fb_reel"): monkeypatch.setattr(PUB, f, never)
    setting("SPECIALS_ON", "TRUE")
    r = SP.run(kind="special", publish=True); assert r.get("status") == "HELD", r
    sid = r["id"]; st = core.store()
    assert not [x for x in st.rows("Release_Sheet") if sid in str(x)], "a special has no row on the release sheet"
    row = next(x for x in st.rows("Specials") if x.get("id") == sid); fid = str(row.get("file") or "")
    assert fid.startswith("drive:") and os.path.exists(os.path.join(PUB._fake_drive(), fid[len("drive:"):])), row          # kept in his Drive (private)
    said = f"Special {sid} is made and kept. Code posts no special: post it by hand, or leave it."
    acts = [x for x in st.rows("Owner_Actions") if sid in str(x)]
    assert [x["kind"] for x in acts] == ["special_held"] and str(acts[0]["text"]).startswith(said), acts      # told on both screens; no card asks to approve a post
    st.append("Specials", [{"id": "SPOLD", "kind": "cast_intro", "yt_id": "yOLD", "status": "POSTED"}])
    for f in ("yt_set_privacy", "drive_download"): monkeypatch.setattr(PUB, f, never)
    got = SP.approve(sid, replace=True); assert got == said and not got.startswith("posted"), got        # a tap on an older card changes nothing
    old = next(x for x in st.rows("Specials") if x.get("id") == "SPOLD"); assert old.get("status") == "POSTED" and old.get("yt_id") == "yOLD", old
    bad = sorted(os.path.relpath(os.path.join(d, f), ROOT) for d, _, fs in os.walk(os.path.join(ROOT, "whatifs")) for f in fs if f.endswith(".py")
                 and any(w in open(os.path.join(d, f), encoding="utf-8").read() for w in ("Tuesday and Saturday", "Comment YES")))
    assert bad == [], bad                                                                                 # no viewer hears the retired schedule
