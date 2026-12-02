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


# ------------------------------------------------------------------ step 5b: the three lists end empty of what nobody will ever wire
def test_the_three_lists_hold_only_what_another_batch_owns():
    v9 = "a buyer's v9 Sheet (test_v91_matrix 91-92)"
    theirs = {"CACHE_ALIGN_EFFORT", "whatifs/models.py:aligned_effort", "whatifs/show.py:bible_issues"}                  # another batch's name stays with its reason
    kept = {"RUNTIME_HARD_MAX_SEC", "PKG_VARIANT_C_IMAGE", "PREMISE_BENCH_MAIL_MONTH", "Repairs"}                       # a v9 Sheet still names them (test_v91_matrix 91-92)
    listed = {**TRU.UNREAD_SETTINGS, **TRU.UNUSED_TABS, **TRU.UNWIRED_FUNCTIONS}
    assert set(listed) <= theirs | kept, sorted(set(listed) - theirs - kept)
    src = inspect.getsource(TRU).splitlines()                                                                          # the reason stands beside the name on its list (not in the text SYSTEM.md prints)
    assert set(TRU.UNREAD_SETTINGS) | set(TRU.UNUSED_TABS) >= kept and all(any(f'"{k}":' in l and v9 in l for l in src) for k in kept), kept
    assert len(TRU.UNREAD_SETTINGS) <= TRU.UNREAD_SETTINGS_MAX <= 4 and len(TRU.UNUSED_TABS) <= TRU.UNUSED_TABS_MAX <= 1 and len(TRU.UNWIRED_FUNCTIONS) <= TRU.UNWIRED_FUNCTIONS_MAX <= 1
    TRU.reset(); assert TRU.settings_issues() == [] and TRU.wiring_issues() == []
    assert not {"VIEWER_NAME_ON_SCREEN", "ROOM_VALUE_ON", "ROOM_VALUE_EVERY", "ROOM_MIN_WINRATE"} & set(core.DEFAULTS) and "Room_Value" not in core.TABS


# ------------------------------------------------------------------ step 6: a Short's master leaves the Drive when its work is done
def _short6(st, sid, now, *, made=200, posted=100, states=None, recorded=True, kind="short"):
    """One Short: its two files in the fake Drive, its row on Specials, its ladder row (public `posted` days ago, or never) and its records on the release sheet."""
    import datetime as dt
    from whatifs import publish as PUB, release as REL
    for name in (f"{sid}.mp4", f"{sid}_cover.jpg"): open(os.path.join(PUB._fake_drive(), name), "wb").write(b"x")
    st.append("Specials", [{"id": sid, "kind": kind, "yt_id": f"yt{sid}", "made": core.iso(now - dt.timedelta(days=made)),
                            "file": f"drive:{sid}.mp4" if recorded else "", "cover": f"drive:{sid}_cover.jpg" if recorded else ""}])
    st.append("Ladder", [{"id": sid, "yt_id": f"yt{sid}", "state": "POSTED", "posted": core.iso(now - dt.timedelta(days=posted)) if posted is not None else ""}])
    for plat, state in (states or {"youtube": REL.DONE, "instagram": REL.DONE}).items():
        st.append("Release_Sheet", [{"id": sid, "platform": plat, "kind": "short", "state": state}])

def _six(st, now):
    from whatifs import release as REL
    _short6(st, "SA", now, posted=None)                                          # DONE everywhere, made 200 days ago, never went public: kept
    _short6(st, "SB", now, posted=10)                                            # made 200 days ago, public for 10: kept
    _short6(st, "SC", now, posted=100)                                           # public 100 days ago, DONE on every record: the one that goes
    _short6(st, "SD", now, posted=100, recorded=False)                           # old, but no file is recorded on its row: the pipeline did not make it, never touched
    _short6(st, "SE", now, posted=100, states={"youtube": REL.DONE, "instagram": REL.OPEN})      # one record still open: kept
    _short6(st, "SF", now, posted=100, states={"instagram": REL.DONE})           # no YouTube record: kept
    _short6(st, "SG", now, posted=100, kind="special")                           # not a Short: kept

def test_a_shorts_master_is_deleted_only_when_recorded_public_and_old(monkeypatch, setting):
    import datetime as dt
    from whatifs import ladder as LAD, publish as PUB
    now = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc); st = core.store(); _six(st, now)
    gone = []; monkeypatch.setattr(PUB, "drive_delete", lambda fid: gone.append(fid))
    assert core.DEFAULTS["SHORT_MASTER_KEEP_DAYS"][0] == "0"
    assert LAD.drop_masters(now, st) == [] and gone == []                       # as shipped nothing leaves his Drive
    before = [dict(r) for r in st.rows("Specials")]
    setting("SHORT_MASTER_KEEP_DAYS", "90")
    assert LAD.drop_masters(now, st) == ["SC"] and gone == ["SC.mp4", "SC_cover.jpg"], gone
    row = next(r for r in st.rows("Specials") if r["id"] == "SC"); assert row["file"] == "deleted:2026-12-01" and row["cover"] == "", row
    assert [r for r in st.rows("Specials") if r["id"] != "SC"] == [r for r in before if r["id"] != "SC"]       # no other row changed
    assert LAD.drop_masters(now, st) == [] and gone == ["SC.mp4", "SC_cover.jpg"]                              # a second call deletes nothing twice
    setting("SHORT_MASTER_KEEP_DAYS", "0"); st.update("Specials", "id", "SD", {"file": "drive:SD.mp4"})
    assert LAD.drop_masters(now, st) == [] and len(gone) == 2                  # back to "0": the Short that would go is kept

def test_a_swept_master_is_refused_in_plain_words(monkeypatch):
    from whatifs import publish as PUB, release as REL
    def never(*a, **k): raise AssertionError("a swept master was fetched")
    monkeypatch.setattr(PUB, "drive_download", never)
    with pytest.raises(RuntimeError) as e: REL.master({"id": "SX", "file": "deleted:2026-11-27", "sha": "abc"})
    assert "left Drive on 2026-11-27" in str(e.value) and "SX" in str(e.value)

def test_a_dropped_master_leaves_an_audit_row(setting):
    import datetime as dt
    from whatifs import ladder as LAD, publish as PUB
    now = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc); st = core.store(); _six(st, now); setting("SHORT_MASTER_KEEP_DAYS", "90")
    assert LAD.drop_masters(now, st) == ["SC"]
    rows = [r for r in st.rows("Org_Audit") if r.get("kind") == "housekeeping"]
    assert len(rows) == 1 and rows[0]["episode_id"] == "SC" and rows[0]["outcome"] == "deleted" and rows[0]["dept"] == "D12", rows        # the kept ones have none
    d = PUB._fake_drive(); assert not os.path.exists(os.path.join(d, "SC.mp4")) and not os.path.exists(os.path.join(d, "SC_cover.jpg"))
    assert all(os.path.exists(os.path.join(d, f"{s}.mp4")) for s in ("SA", "SB", "SD", "SE", "SF", "SG"))                              # the files of the kept ones are still there

def test_a_drive_fault_does_not_stop_the_ladder_reading(monkeypatch, setting):
    import datetime as dt
    from whatifs import ladder as LAD, publish as PUB
    now = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc); st = core.store(); _short6(st, "SC", now, posted=100); setting("SHORT_MASTER_KEEP_DAYS", "90")
    def boom(fid): raise RuntimeError("drive")
    monkeypatch.setattr(PUB, "drive_delete", boom)
    assert LAD.read(now) == 1                                                  # the row left its window as before; the failed sweep did not stop the reading
    assert next(r for r in st.rows("Specials") if r["id"] == "SC")["file"] == "drive:SC.mp4"       # and nothing was recorded as deleted


# ------------------------------------------------------------------ step 7: the in-run count is whole, the cost table is generated
def test_the_in_run_guard_counts_every_attempt(setting):
    from tests.test_v12_rnd import _gaps_everywhere
    from whatifs.org import rnd as RND
    assert ORG.run_cost() == 0.0                                                # outside a run nothing is counted
    _gaps_everywhere(); setting("RESEARCH_PER_WEEK", "1"); st = core.store()
    st.append("Org_Audit", [{"ts": core.iso(), "kind": "run", "dept": "D2", "budget": "org", "cost_inr": 270}])      # cap 300: 270 + one question (15) fits, 270 + 30 + 15 does not
    seen = []
    def fn(brief):
        for _ in range(3): ORG._cost_tap(10.0, "anthropic", "text:rnd")           # one question answered on its third attempt: three billed calls
        seen.append(ORG.run_cost()); return RND.deep(brief)
    r = ORG.run("D2", "weekly", fn, budget="org", urgency="P1")
    waits = [x for x in st.rows(RND.TAB) if "waits: R&D budget left Rs 0 < Rs 15" in str(x.get("note"))]
    assert r.ok and seen == [30.0] and len(waits) == 1 and ORG.run_cost() == 0.0, (seen, [x.get("note") for x in st.rows(RND.TAB)])

def _shipped_month():
    """The month the generated table must show, computed again here from the SHIPPED cells (the guard of render, typed a second time on purpose)."""
    from whatifs import costguard as CG, governor as G
    D = core.DEFAULTS; val = lambda k: str(D[k][0]); old = core._settings_cache; core._settings_cache = {k: v[0] for k, v in D.items()}
    try:
        long10 = max(CG.total(CG.lines("long")), CG.total(CG.lines("ladder"))); shorts10 = round(int(val("SHORTS_PER_WEEK")) * 52 / 12)
        month10 = round(int(val("VIDEOS_PER_MONTH_EST")) * long10 + shorts10 * G.short_inr() + float(val("WA_MONTHLY_CAP_INR")) + float(val("COMMENT_AGENT_EST_INR")), 2)
        return [l["what"] for l in CG.lines("long")], shorts10, month10
    finally: core._settings_cache = old

def test_the_cost_table_names_every_line_and_the_shipped_month_fits():
    from tools import gen_docs as GEN
    doc = GEN.render(); sec = doc[doc.index("## 14. What a video and a month cost"):]; whats, shorts10, month10 = _shipped_month(); D = core.DEFAULTS
    assert whats and all(GEN._cell(w) in sec for w in whats), [w for w in whats if GEN._cell(w) not in sec]       # (a) every line of one long video
    assert "WhatsApp" in sec and f"| | | {D['WA_MONTHLY_CAP_INR'][0]} |" in sec                                      # (b) WhatsApp's line
    assert f"| one month | | | {month10} |" in sec and re.search(rf"\| Shorts [^|]*\| {shorts10} \|", sec), (month10, shorts10)      # (c) the sum, and the Shorts' row with its count
    assert month10 <= float(D["BUDGET_CEILING_INR"][0]) and f"| the ceiling (`BUDGET_CEILING_INR`) | | | {D['BUDGET_CEILING_INR'][0]} |" in sec, month10

def test_the_cost_table_does_not_move_with_the_sheet():
    from tools import gen_docs as GEN
    t0 = GEN.render(); core.set_setting("USD_INR", "999")
    assert GEN.render() == t0 and core.S("USD_INR") == "999"                  # the table reads the shipped cells; the guard put the live cells back


# ------------------------------------------------------------------ step 12, part a: the package, the two scans, the cell CHANNEL_NAME, the truth lists, the .js scan
import zipfile
from tools import package as PK

CURRENT_PAPERS = ("SYSTEM.md", "CONCEPT.md", "OWNER_REQUIREMENTS_LEDGER.md", "ENFORCEMENT_MATRIX.md", "PLATFORM_FACTS.md")
FORBIDDEN = ("handoff_v12/", "voice_samples/", "docs/ARCHIVE/", "archive/", "last_error.txt", ".keepalive")
PLANT_PATH = "see " + "C:" + "\\" + "Users" + "\\" + "x" + "\\" + "notes.txt"
PLANT_KEY = "token = '" + "sk-ant-" + "A1b2C3d4E5f6G7h8I9j0K1" + "'"
PLANT_SEED = [{"key": "k1", "kind": "x", "title": "T1", "summary": "S1", "applied_in": ["handoff_v12/BUILD_STATE.md", "whatifs/truth.py:scan"], "evidence": [
    {"source": "owner, chat", "date": "2026-11-09", "type": "owner decision", "finding": "HIS OWN WORDS"},
    {"source": "web", "date": "2026-11-10", "type": "measurement", "finding": "F2"}]}, {"key": "k2", "title": "T2", "evidence": [
    {"source": "owner, chat", "date": "2026-11-09", "type": "owner decision", "finding": "MORE OF HIS WORDS"}]}]

def _git(root, *a):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)

def _repo(tmp_path, extra=None, name="repo"):
    files = {f"docs/CURRENT/{f}": f"# {f}\n" for f in CURRENT_PAPERS}
    files.update({"whatifs/__init__.py": "X = 1\n", "tools/t.py": "Y = 2\n", "tests/test_t.py": "def test_t(): pass\n", ".github/workflows/w.yml": "name: w\n",
                  "mission_control/m.js": "// a Worker\n", "requirements.txt": "pytest\n", "README.md": "# r\n", "PRIVACY.md": "# p\n", "CLAUDE.md": "# c\n",
                  ".gitignore": "work/\n", "whatifs/org/seed/owner.json": json.dumps({"defaults": {}, "items": PLANT_SEED}),
                  "handoff_v12/BUILD_STATE.md": "history\n", "voice_samples/a.txt": "v\n", "docs/ARCHIVE/old.md": "old\n", "archive/a.md": "a\n",
                  "last_error.txt": "boom\n", ".keepalive": "k\n", "docs/other.md": "not current\n", ".github/other.yml": "name: o\n"})
    files["docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md"] = "# ledger\nthe owner's own price and his own words\n"
    files.update(extra or {})
    root = tmp_path / name; root.mkdir()
    for rel, txt in files.items():
        p = root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(txt.encode("utf-8"))
    _git(root, "init", "-q"); _git(root, "config", "core.autocrlf", "false"); _git(root, "add", "-A"); _git(root, "commit", "-q", "-m", "base")
    return str(root)

def _zip_names(res):
    with zipfile.ZipFile(res["zip"]) as z: return sorted(z.namelist())

def _zip_text(res, name):
    with zipfile.ZipFile(res["zip"]) as z: return z.read(name).decode("utf-8")

def test_the_package_holds_current_truth_only_and_nothing_personal(tmp_path):
    root = _repo(tmp_path); res = PK.build(str(tmp_path / "out"), root=root); names = _zip_names(res)
    assert not [n for n in names if n.startswith(FORBIDDEN)], [n for n in names if n.startswith(FORBIDDEN)]       # the forbidden folders and files are absent
    assert not [n for n in names if n.startswith("docs/") and not n.startswith("docs/CURRENT/")], names           # a tracked file of docs/ outside CURRENT is not packed
    assert not [n for n in names if n.startswith(".github/") and not n.startswith(".github/workflows/")], names
    assert all(f"docs/CURRENT/{f}" in names for f in CURRENT_PAPERS) and "requirements.txt" in names and "CLAUDE.md" in names
    assert res["hits"] == [] and not res["dirty"] and re.search(r"reality-engine-[0-9a-f]{7,}\.zip$", res["zip"])      # both scans are empty; a clean tree is not -dirty
    # the ledger is his own paper: the zip holds the stub byte for byte, and the stub itself holds none of his words (asserted on the constant)
    assert _zip_text(res, PK.LEDGER) == PK.LEDGER_STUB and PK.LEDGER_STUB.splitlines()[0] == "your own requirements ledger starts here" and len(PK.LEDGER_STUB.splitlines()) == 5
    assert not [w for w in ("crore", "item 70", "20k") if w in PK.LEDGER_STUB], PK.LEDGER_STUB
    # the seed keeps its rows and loses his sentences: case (4) a planted row; cases (1), (3) here; (2) and (1) on the real files in the next test
    seed = json.loads(_zip_text(res, "whatifs/org/seed/owner.json")); rows = seed["items"]
    assert len(rows) == len(PLANT_SEED) and [r["key"] for r in rows] == ["k1", "k2"] and "HIS OWN WORDS" not in json.dumps(seed) and "MORE OF HIS WORDS" not in json.dumps(seed)
    assert rows[0]["evidence"][0]["finding"] == "S1" and rows[1]["evidence"][0]["finding"] == "T2"                  # the row's summary, else its title
    assert all(e["source"] == PK.SEED_SOURCE for r in rows for e in r["evidence"] if e["type"] == "owner decision")
    assert rows[0]["evidence"][1] == PLANT_SEED[0]["evidence"][1] and len(rows[0]["evidence"]) == 2                  # nothing else of a row changes
    assert rows[0]["applied_in"] == ["whatifs/truth.py:scan"]                                                        # a reference into a left-out folder goes: the palace would call the row invalid
    # a planted path of a personal machine, a planted key-shaped string and a planted file under docs/ARCHIVE are each named
    bad = _repo(tmp_path, {"whatifs/p.py": PLANT_PATH + "\n", "tools/k.py": PLANT_KEY + "\n", "docs/ARCHIVE/x.md": "planted\n"}, "bad")
    r2 = PK.build(str(tmp_path / "out2"), root=bad)
    assert any(h.startswith("whatifs/p.py:1: path") for h in r2["hits"]), r2["hits"]
    assert any(h.startswith("tools/k.py:1: key") for h in r2["hits"]), r2["hits"]
    assert not [n for n in _zip_names(r2) if n.startswith("docs/ARCHIVE")], _zip_names(r2)                          # the archive is named by the folder rule, never packed
    # an uncommitted change in a packed path is -dirty; a tracked top-level entry in neither list stops the build and is named
    with open(os.path.join(root, "tools", "t.py"), "a", encoding="utf-8", newline="\n") as f: f.write("Z = 3\n")
    r3 = PK.build(str(tmp_path / "out3"), root=root); assert r3["dirty"] and r3["zip"].endswith("-dirty.zip"), r3["zip"]
    with pytest.raises(PK.PackageError, match="stray"): PK.build(str(tmp_path / "out4"), root=_repo(tmp_path, {"stray/x.txt": "s\n"}, "stray"))
    with pytest.raises(PK.PackageError, match="not a git checkout"): PK.build(str(tmp_path / "out5"), root=str(tmp_path / "out3"))

def test_the_real_seed_keeps_its_rules_and_loses_his_sentences():
    files = PK.packed_files(strict=False)
    for p, raw in files.items():
        if not (p.startswith(PK.SEED_DIR) and p.endswith(".json")): continue
        txt = json.dumps(json.loads(raw.decode("utf-8")))
        for e in re.findall(r'\{[^{}]*"type": "owner decision"[^{}]*\}', txt): assert PK.SEED_SOURCE in e, (p, e[:100])        # (1) every owner decision names the constant
    packed = json.loads(files["whatifs/org/seed/owner.json"].decode("utf-8")); kept = json.load(open(os.path.join(ROOT, "whatifs", "org", "seed", "owner.json"), encoding="utf-8"))
    raw = files["whatifs/org/seed/owner.json"].decode("utf-8")
    assert "build chat" not in raw and "handoff 02" not in raw                                                    # (2) the file named by the break
    left = [a for p, r in files.items() if p.startswith(PK.SEED_DIR) and p.endswith(".json") for a in re.findall(r'"([^"]+)"', r.decode("utf-8")) if a.startswith(PK.NEVER) or a + "/" in PK.NEVER]
    assert not left, ("a packed seed file still names a left-out folder", left[:3])
    assert len(packed["items"]) == len(kept["items"]) and [r["key"] for r in packed["items"]] == [r["key"] for r in kept["items"]]      # (3) as many rows
    assert sum(len(r.get("evidence", [])) for r in packed["items"]) == sum(len(r.get("evidence", [])) for r in kept["items"])

def test_the_private_words_are_scanned_and_never_printed(tmp_path, capsys):
    secret_word = "zebra" + "quartz"
    root = _repo(tmp_path, {"whatifs/w.py": "# written by " + secret_word + "\n"})
    priv = tmp_path / "private.txt"; priv.write_bytes(("# one word a line\n" + secret_word + "\n").encode("utf-8"))
    res = PK.build(str(tmp_path / "o1"), private=str(priv), root=root)
    assert res["private"] == 1 and any(h.startswith("whatifs/w.py:1: private word #1") for h in res["hits"]), res["hits"]
    assert not [h for h in res["hits"] if secret_word in h]                                                      # a hit names the place, never the word
    assert PK.main([str(tmp_path / "o2"), "--private", str(priv)], root=root) == 1                                   # a hit: the command ends red
    last = capsys.readouterr().out.strip().splitlines()[-1]; assert last == "private words scanned: 1", last
    assert PK.main([str(tmp_path / "o3")], root=root) == 0 and capsys.readouterr().out.strip().splitlines()[-1] == "private words NOT scanned"

def test_the_scans_find_each_shape_and_the_baseline_only_shrinks():
    T = {"a.py": "x = 1\n", "b.md": "mail " + "me" + "@" + "evil.test" + " or call +91" + "98765" + "43210\n" + "ok " + "me" + "@" + "example.com" + "\n"}
    got = PK.personal_hits(T); assert [h.split(":")[0:2] for h in got] == [["b.md", "1"], ["b.md", "1"]] and {h.split(": ")[1].split(" ")[0] for h in got} == {"email", "phone"}, got
    assert PK.secret_hits({"c.py": "k = '" + "AIza" + "x" * 30 + "'\nSHEET_ID = '" + "1" * 30 + "'\nSHEET_ID: ${{ secrets.SHEET_ID }}\n",
                           "d.md": "https://docs.google.com/spreadsheets/d/" + "a" * 30 + "/edit\n" + "UC" + "a" * 22 + "\n"}).__len__() == 4
    name = TRU.PERSONAL[0]                                            # the baseline is a ceiling per file: more hits than named are returned, fewer are stale
    f = "docs/x.md"; base = dict(TRU.PERSONAL_BASELINE)
    def slack(T): return [s for s in PK.baseline_slack(T) if s.startswith(f + ":")]                              # the other entries are stale in a one-file text: only this file's
    try:
        TRU.PERSONAL_BASELINE[f] = 2
        assert PK.personal_hits({f: name + "\n" + name.upper() + "\n"}) == [] and slack({f: name + "\n" + name + "\n"}) == []
        assert len(PK.personal_hits({f: (name + "\n") * 3})) == 1                                                  # a third hit is beyond the baseline
        assert len(slack({f: name + "\n"})) == 1                                                                   # one hit only: the entry is stale
        assert len(PK.personal_hits({"other.md": name + "\n"})) == 1                                               # a file outside the baseline: every hit
    finally: TRU.PERSONAL_BASELINE.clear(); TRU.PERSONAL_BASELINE.update(base)
    assert len(TRU.PERSONAL) == 2 and all(isinstance(w, str) and w for w in TRU.PERSONAL)                        # ONLY the channel's name and handle
    assert sum(TRU.PERSONAL_BASELINE.values()) == TRU.PERSONAL_BASELINE_MAX <= 37                                  # the ceiling: lower it with every place moved, never raise it
    assert all(isinstance(v, tuple) and v[0] > 0 and v[1] for v in TRU.SCAN_BASELINE.values())                   # each named line carries its reason

def test_the_real_package_texts_are_clean_beyond_the_named_baseline():
    T = PK.texts_of(PK.packed_files(strict=False))
    assert PK.personal_hits(T) == [] and PK.secret_hits(T) == [], (PK.personal_hits(T) + PK.secret_hits(T))[:5]
    assert PK.baseline_slack(T) == [], PK.baseline_slack(T)                                                      # the baseline names no hit that is gone

def test_the_unpacked_package_stands_alone(tmp_path):
    res = PK.build(str(tmp_path / "out")); names = _zip_names(res); assert "requirements.txt" in names
    dst = tmp_path / "unpacked"; zipfile.ZipFile(res["zip"]).extractall(dst)
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}; env.update({"WI_FAKE": "1", "WI_SMALL": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    def run(*a, t=200): return subprocess.run([sys.executable, *a], cwd=str(dst), env=env, capture_output=True, text=True, timeout=t)
    r = run("-c", "import whatifs.cli, tools.gen_docs, tools.package"); assert r.returncode == 0, r.stderr[-400:]
    r = run("-c", "from whatifs import truth; print(truth.issues())"); assert r.returncode == 0 and r.stdout.strip() == "[]", (r.stdout + r.stderr)[-600:]
    r = run("-c", "from tools import gen_docs; print(repr(gen_docs.drift()))"); assert r.returncode == 0 and r.stdout.strip() == "''", (r.stdout + r.stderr)[-600:]
    r = run("-m", "pytest", "--collect-only", "-q", "-p", "no:xdist", "-p", "no:cacheprovider"); assert r.returncode == 0, (r.stdout + r.stderr)[-600:]

def test_the_channel_name_is_one_cell_and_the_shown_places_read_it(setting):
    from whatifs import show as SHW, specials as SP
    assert core.channel_name() == core.DEFAULTS["CHANNEL_NAME"][0] and core.channel_text("a " + core.CHANNEL_TOKEN + " b") == "a " + core.channel_name() + " b"
    setting("CHANNEL_NAME", "Other Show"); assert core.channel_name() == "Other Show"
    assert core.channel_text("of '" + core.CHANNEL_TOKEN + "'") == "of 'Other Show'"
    assert "SHOW FORMAT 'OTHER SHOW'" in SHW.prompt_block()
    c = SP.concept("cast_intro"); assert c["title"] == "Meet the court: Other Show" and c["beats"][-1]["card"] == "OTHER SHOW"
    assert core.CHANNEL_TOKEN not in json.dumps(c) and core.CHANNEL_TOKEN in json.dumps(SP.CAST_INTRO)               # the data keeps the token, the use puts the name in
    setting("CHANNEL_NAME", "  "); assert core.channel_name() == core.DEFAULTS["CHANNEL_NAME"][0]                    # an empty cell falls back to its default, never to a blank name

def test_the_docs_scan_reads_the_comments_of_the_worker_file(tmp_path):
    root = str(tmp_path / "r"); os.makedirs(os.path.join(root, "mission_control")); os.makedirs(os.path.join(root, "docs", "CURRENT"))
    with open(os.path.join(root, "mission_control", "w.js"), "w", encoding="utf-8", newline="\n") as f: f.write("/* Fixes (build chat, recorded in CHANGES.md): one */\nconst a = 1;\n")
    TRU.reset(); found = [f for f in TRU.scan(root) if f["file"].startswith("mission_control/")]; TRU.reset()
    assert [(f["file"], f["rule"]) for f in found] == [("mission_control/w.js", "history_pointer")], found
    assert os.path.join(ROOT, "mission_control", "worker.js") in TRU.doc_files(ROOT)                               # the real Worker file is read; it is clean (the test of the tree)
