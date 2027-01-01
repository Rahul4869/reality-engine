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
    assert REG.PENDING == {} and set(DEPARTMENTS) <= set(REG.ENTRY), "every department has a run of its own (B10)"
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
    setting("SPECIAL_REEL_CAP_INR", "200")          # JOB 34 Z2 (E4: a dollar is Rs 117): a special reel's estimate (Rs 200) is above its shipped cap (Rs 180), so as shipped none is made - tests/test_s1z_fit.py pins that, and no code raises the cap. This test is about the door: its own Sheet gives the reel room, so the door is still walked.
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
    setting("SHORT_MASTER_KEEP_DAYS", "90"); monkeypatch.setattr(PUB, "drive_delete", lambda fid: False)      # RULING_B10D A1: Drive refused - never called gone
    assert LAD.drop_masters(now, st) == [], "a refused Drive delete was called gone"
    assert next(r for r in st.rows("Specials") if r["id"] == "SD")["file"] == "drive:SD.mp4", "the row lost its recorded id although Drive kept the file"
    assert not [r for r in st.rows("Org_Audit") if r.get("trigger") == "drop_masters" and r.get("episode_id") == "SD" and r.get("outcome") == "deleted"]
    monkeypatch.setattr(PUB, "drive_delete", lambda fid: True)
    assert LAD.drop_masters(now, st) == ["SD"]                                  # tried again at the next reading: now it is gone

def test_a_fake_drive_delete_says_gone_for_a_missing_file():
    from whatifs import publish as PUB
    assert PUB.drive_delete("no-such-file-b10d") is True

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

def test_a_failed_master_sweep_is_an_error_row_in_the_run_log_never_a_quiet_warning(monkeypatch):
    """RULING_B10D A3 (A-SF 2): the Drive is not being cleared - the owner's Run_Log must say ERROR with the kind of fault, not a WARN he never reads."""
    import datetime as dt
    from whatifs import ladder as LAD
    now = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc)
    def boom(*a, **k): raise RuntimeError("planted")
    monkeypatch.setattr(LAD, "drop_masters", boom)
    LAD.read(now); core.flush_log()
    rows = [r for r in core.store().rows("Run_Log") if "Short masters not swept" in str(r.get("message")) and "planted" in str(r.get("message"))]      # the log buffer outlives a test: only this test's own fault
    assert len(rows) == 1 and rows[0]["level"] == "ERROR" and "Short masters not swept (RuntimeError)" in rows[0]["message"], rows

def test_a_platform_copy_is_deleted_but_never_the_recorded_master(monkeypatch, tmp_path):
    """Step 6.2: the public copy opened for Instagram and Facebook is deleted when its post is made; in fake mode a copy's id IS its file name, so a copy
    named like the recorded master or cover must not take the master with it (a second send of the same Short must still find it)."""
    import datetime as dt
    from whatifs import publish as PUB, release as REL
    d = PUB._fake_drive(); now = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc)
    for name in ("T62.mp4", "T62_cover.jpg", "other_cover.jpg"): open(os.path.join(tmp_path, name), "wb").write(b"x")
    for name in ("T62.mp4", "T62_cover.jpg"): shutil.copyfile(os.path.join(tmp_path, name), os.path.join(d, name))        # the kept master and cover, as the Short's record names them
    row = {"id": "T62", "kind": "short", "file": "drive:T62.mp4", "cover": "drive:T62_cover.jpg"}
    tx = {"instagram": {"caption": "A caption"}, "facebook": {"description": "A description"}}
    for name in ("ig_reel", "fb_reel"):                                          # the platform asks for the public link of the file, as it does when its own upload fails
        def wrap(*a, _real=getattr(PUB, name), **k): k["url_fn"](); return _real(*a, **k)
        monkeypatch.setattr(PUB, name, wrap)
    path, cov = os.path.join(tmp_path, "T62.mp4"), os.path.join(tmp_path, "T62_cover.jpg")
    seen = {"private": [], "delete": []}                                         # RULING_B10D (5): every file opened for a platform is closed again - the recorded master too
    for fn, key in (("drive_private", "private"), ("drive_delete", "delete")):
        def spy(fid, *a, _real=getattr(PUB, fn), _key=key, **k): seen[_key].append(fid); return _real(fid, *a, **k)
        monkeypatch.setattr(PUB, fn, spy)
    for plat in ("instagram", "facebook"):
        seen["private"].clear(); seen["delete"].clear()
        REL._SEND[plat](row, path, "digest", cov, tx, None, now)                 # the copies are named like the recorded master and cover
        assert os.path.exists(os.path.join(d, "T62.mp4")) and os.path.exists(os.path.join(d, "T62_cover.jpg")), plat
        assert "T62.mp4" in seen["private"] and "T62.mp4" not in seen["delete"], (plat, seen)      # the master's public link is closed again; the master itself is never deleted
    for plat in ("instagram", "facebook"): REL._SEND[plat](row, path, "digest", cov, tx, None, now)                      # a second send of the same Short succeeds
    PUB.drive_download("T62.mp4", os.path.join(tmp_path, "again.mp4")); assert open(os.path.join(tmp_path, "again.mp4"), "rb").read() == b"x"
    REL._SEND["instagram"](row, path, "digest", os.path.join(tmp_path, "other_cover.jpg"), tx, None, now)
    assert not os.path.exists(os.path.join(d, "other_cover.jpg")) and os.path.exists(os.path.join(d, "T62.mp4"))        # a copy under another name is gone, the master is not

def test_a_platform_copy_drive_will_not_delete_is_a_warn_row_never_quiet(monkeypatch, tmp_path):
    """RULING_B10E (7): drive_delete answers True / False (RULING_B10D A1); a False for a platform's copy is a WARN row naming the copy (RULING_B10D D11) - True says nothing."""
    import datetime as dt
    from whatifs import publish as PUB, release as REL
    now = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc)
    for name in ("copy_T64.mp4", "T64_cover.jpg"): open(os.path.join(tmp_path, name), "wb").write(b"x")
    row = {"id": "T64", "kind": "short", "file": "drive:T64.mp4", "cover": "drive:T64_cover.jpg"}          # the copy of the video is NOT named like the master: it may be deleted
    tx = {"instagram": {"caption": "A caption"}, "facebook": {"description": "A description"}}
    for name in ("ig_reel", "fb_reel"):                                          # the platform asks for the public link of the file: a Drive copy is opened
        def wrap(*a, _real=getattr(PUB, name), **k): k["url_fn"](); return _real(*a, **k)
        monkeypatch.setattr(PUB, name, wrap)
    path, cov = os.path.join(tmp_path, "copy_T64.mp4"), os.path.join(tmp_path, "T64_cover.jpg")
    def warns(): core.flush_log(); return [r for r in core.store().rows("Run_Log") if "copy_T64.mp4 was not deleted - it stays on Drive" in str(r.get("message", ""))]
    n0 = len(warns())
    for plat in ("instagram", "facebook"):
        asked = []
        monkeypatch.setattr(PUB, "drive_delete", lambda fid, *a, _asked=asked, **k: _asked.append(fid) or False)      # Drive refuses the delete
        REL._SEND[plat](row, path, "digest", cov, tx, None, now)
        w = warns(); assert "copy_T64.mp4" in asked and len(w) == n0 + 1 and w[-1]["level"] == "WARN", (plat, asked, w)
        n0 = len(w)
    monkeypatch.setattr(PUB, "drive_delete", lambda fid, *a, **k: True)                                   # Drive deleted it: no row
    REL._SEND["instagram"](row, path, "digest", cov, tx, None, now)
    assert len(warns()) == n0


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
        obs10, org10 = CG.total(CG.lines("observatory")), CG.total(CG.lines("org"))     # ruling 3b NR4: what the money really spends in a month
        month10 = round(int(val("VIDEOS_PER_MONTH_EST")) * long10 + shorts10 * G.short_inr() + float(val("WA_MONTHLY_CAP_INR")) + float(val("COMMENT_AGENT_EST_INR")) + obs10 + org10, 2)
        return [l["what"] for l in CG.lines("long")], shorts10, month10, obs10, org10
    finally: core._settings_cache = old

def test_the_cost_table_names_every_line_and_the_shipped_month_fits():
    from tools import gen_docs as GEN
    doc = GEN.render(); sec = doc[doc.index("## 14. What a video and a month cost"):]; D = core.DEFAULTS
    with GEN.paper_day(): whats, shorts10, month10, obs10, org10 = _shipped_month()                               # the paper is worked out for one day (PAPER_CLOCK), so is this
    assert whats and all(GEN._cell(w) in sec for w in whats), [w for w in whats if GEN._cell(w) not in sec]       # (a) every line of one long video
    assert "WhatsApp" in sec and f"| | | {D['WA_MONTHLY_CAP_INR'][0]} |" in sec                                      # (b) WhatsApp's line
    assert f"| one month | | | {month10} |" in sec and re.search(rf"\| Shorts [^|]*\| {shorts10} \|", sec), (month10, shorts10)      # (c) the sum, and the Shorts' row with its count
    from whatifs import allin as AI              # the open rows, row 6 (23 Dec 2026): at a script's true price the shipped month is Rs 6,901 - over the ceiling of before his Rs 20,000 tap (his old most: the clips shrink, governor.yields), inside the one the tap writes
    assert float(D["BUDGET_CEILING_INR"][0]) < month10 <= float(dict(AI.cells(False))["BUDGET_CEILING_INR"]) and f"| the ceiling (`BUDGET_CEILING_INR`) | | | {D['BUDGET_CEILING_INR'][0]} |" in sec, month10
    assert f"(THE OBSERVATORY'S MONTH IS A LINE OF THE ONE TABLE) | | | {obs10} |" in sec and f"never part of a video's estimate) | | | {org10} |" in sec and obs10 > 0 and org10 > 0, (obs10, org10)   # NR4: both are rows of the month
    NOT_A_VIDEO_LINE = {        # NR5 (REV1 9 d): the `_EST_INR` cells no line of costguard.py prices - each with its written reason (the first clause of the cell's own note); an eighth, or one priced later, is red
        "PREMISE_BENCH_EST_INR": "allowance for one bench refill (generation + both judges)",
        "PALACE_PROMPT_EST_INR": "v12 B6a: allowance per long video for the Palace playbook inside the creative prompts and the citations",
        "CORE_PIN_EST_INR": "v12 V4c step 6: allowance per long video for serving the pinned core inside the creative prompts",
        "RESEARCH_EST_INR": "rupees one research question is assumed to cost before any is measured",
        "DOCTOR_EST_INR": "v12 V4c (step 2; step 4's): the allowance for one doctor reading of a long video's script",
        "GOLD_PAIR_EST_INR": "v12 V4c (step 2; step 3's): the allowance for one gold pair (the lane's line of the cost model)",
        "EXAM_CALL_EST_INR": "v12 V4c (step 2; step 3's): the allowance for one exam call (the lane's line of the cost model)",
        "STORY_AHEAD_EST_INR": "Written ahead: the allowance for one story on the credit"}
    from whatifs import costguard as CG
    unpriced = sorted(k for k in D if k.endswith("_EST_INR") and k not in inspect.getsource(CG))
    assert unpriced == sorted(NOT_A_VIDEO_LINE) and all(NOT_A_VIDEO_LINE.values()), (unpriced, sorted(NOT_A_VIDEO_LINE))

def test_the_cost_table_does_not_move_with_the_sheet():
    from tools import gen_docs as GEN
    t0 = GEN.render(); core.set_setting("USD_INR", "999")
    assert GEN.render() == t0 and core.S("USD_INR") == "999"                  # the table reads the shipped cells; the guard put the live cells back


# ------------------------------------------------------------------ step 12, part a: the package, the two scans, the cell CHANNEL_NAME, the truth lists, the .js scan
import zipfile
from tools import package as PK

CURRENT_PAPERS = ("SYSTEM.md", "CONCEPT.md", "OWNER_REQUIREMENTS_LEDGER.md", "ENFORCEMENT_MATRIX.md", "PLATFORM_FACTS.md")
NEW_PAPERS = ("SETUP_GUIDE.md", "FIRST_RUN.md", "DAILY_ROUTINE.md", "MANUAL.md", "BYPRODUCTS.md")           # the buyer's five (step 12, part c); LICENSE.txt stands in the root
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
    files = {f"docs/CURRENT/{f}": f"# {f}\n" for f in CURRENT_PAPERS + NEW_PAPERS}; files["LICENSE.txt"] = "licence\n"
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
    assert all(f"docs/CURRENT/{f}" in names for f in CURRENT_PAPERS + NEW_PAPERS) and "requirements.txt" in names and "CLAUDE.md" in names
    assert "LICENSE.txt" in names, names                                                                              # the five buyer papers and the licence travel in the zip (step 12 part c)
    assert res["hits"] == [] and not res["dirty"] and re.search(r"reality-engine-[0-9a-f]{7,}\.zip$", res["zip"])      # both scans are empty; a clean tree is not -dirty
    # the ledger is his own paper: the zip holds the stub byte for byte, and the stub itself holds none of his words (asserted on the constant)
    assert _zip_text(res, PK.LEDGER) == PK.LEDGER_STUB and PK.LEDGER_STUB.splitlines()[0] == "your own requirements ledger starts here" and len(PK.LEDGER_STUB.splitlines()) == 5
    assert not [w for w in ("cr" + "ore", "item 70", "2" + "0k") if w in PK.LEDGER_STUB], PK.LEDGER_STUB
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
    # U3FM (REV3 25 (i), 25 (ii), 26 (b)). The needle is built from two pieces: a packed test file must not itself carry the figure of the one-month override.
    needle = "5," + "226"
    assert needle not in raw, "the packed owner.json still holds the one-month override figure"                  # (5) the packed file holds none of it
    row = [r for r in packed["items"] if r["key"] == PK.BUDGET_KEY]; assert len(row) == 1 and row[0]["summary"] == PK.BUDGET_SUMMARY, row
    assert [r["key"] for r in packed["items"] if r.get("summary") == PK.BUDGET_SUMMARY] == [PK.BUDGET_KEY]          # ONE summary is replaced, never another row's
    assert all(e["finding"] == PK.BUDGET_SUMMARY for e in row[0]["evidence"] if e["type"] == "owner decision")      # its owner-decision entry says the replaced summary, not the old one
    old = [r["summary"] for r in kept["items"] if r["key"] == PK.BUDGET_KEY][0]                                    # the constant is the tracked summary minus that one sentence - the next cap change cannot leave it stale unseen
    m = re.fullmatch(r"(.*?) \w+ 20\d\d only: .*?\)\. (.*)", old); assert m, ("the tracked summary has no one-month sentence: retire BUDGET_SUMMARY", old)
    assert PK.BUDGET_SUMMARY.startswith(m.group(1)) and PK.BUDGET_SUMMARY.endswith(m.group(2)) and needle not in PK.BUDGET_SUMMARY and "MONTH_CAP_OVERRIDES" in PK.BUDGET_SUMMARY
    named = [(p, e["source"]) for p, r in files.items() if p.startswith(PK.SEED_DIR) and p.endswith(".json") for e in _evidence(json.loads(r.decode("utf-8"))) if re.search(r"OWNER_VERBATIM|handoff 02", e.get("source", ""), re.I)]
    assert not named, ("a packed seed entry still names his private file", named[:3])                              # (6) build.json's three entries that quote him under another type are replaced
    assert files[PK.LEDGER].decode("utf-8") == PK.LEDGER_STUB                                                                      # (7) the real ledger is the stub, byte for byte (the 26 (b) hits of that file)

def _evidence(x):
    """Every evidence entry of a seed file, wherever it sits."""
    if isinstance(x, dict):
        for e in (x.get("evidence") if isinstance(x.get("evidence"), list) else []):
            if isinstance(e, dict): yield e
        for v in x.values(): yield from _evidence(v)
    elif isinstance(x, list):
        for v in x: yield from _evidence(v)

def test_the_seed_rewrite_replaces_the_budget_summary_and_every_entry_naming_his_file():
    needle = "5," + "226"
    plant = {"items": [{"key": PK.BUDGET_KEY, "title": "Money", "summary": "A sum a month. One month only: " + needle + " (planted).", "evidence": [
                           {"source": "owner, chat", "type": "owner decision", "finding": "HIS FIRST WORDS"}]},
                       {"key": "other.row", "title": "T2", "summary": "S2 One month only: " + needle, "evidence": [
                           {"source": "the owner's verdict (02_OWNER_VERBATIM item 16) and the build's measurements", "type": "build record", "finding": "HIS QUOTED WORDS (owner)"},
                           {"source": "the owner's verdict (02_OWNER_VERBATIM item 16)", "type": "opinion", "finding": "HIS OTHER WORDS"},
                           {"source": "a web page", "type": "measured", "finding": "A KEPT FINDING"},
                           {"source": "Handoff 02, item 9", "type": "measured", "finding": "HIS NINTH ITEM"},                 # TG10: the second alternative of HIS_FILE_RE
                           {"source": "owner_verbatim, item 9", "type": "measured", "finding": "HIS LOWER CASE FILE"}]}]}
    out = json.loads(PK.seed_rewrite(json.dumps(plant).encode("utf-8")).decode("utf-8")); a, b = out["items"]
    assert a["summary"] == PK.BUDGET_SUMMARY and a["evidence"][0]["finding"] == PK.BUDGET_SUMMARY and a["evidence"][0]["source"] == PK.SEED_SOURCE, a       # the replaced summary, in the row and in its entry
    assert b["summary"] == "S2 One month only: " + needle, b["summary"]                                           # ONE summary is replaced: another row keeps its own
    assert [e["finding"] for e in b["evidence"]] == ["S2 One month only: " + needle, "S2 One month only: " + needle, "A KEPT FINDING", "S2 One month only: " + needle, "S2 One month only: " + needle], b["evidence"]
    assert [e["source"] for e in b["evidence"]] == [PK.SEED_SOURCE, PK.SEED_SOURCE, "a web page", PK.SEED_SOURCE, PK.SEED_SOURCE] and [e["type"] for e in b["evidence"]] == ["build record", "opinion", "measured", "measured", "measured"]
    flat = json.dumps(out); assert "HIS " not in flat and "OWNER_VERBATIM" not in flat and needle not in json.dumps(a), flat    # none of his words, none of his file's name, in the two rows named
    assert PK.seed_rewrite(b'{"items": []}\n') == b'{"items": []}\n'                                               # a file with nothing to change is returned as it is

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

def test_a_private_option_without_its_file_or_with_a_file_of_no_word_is_red_never_green(tmp_path, capsys):
    root = _repo(tmp_path, {"whatifs/w.py": "X = 1\n"}, "pv")
    assert PK.main([str(tmp_path / "p1"), "--private"], root=root) == 1                                           # the option is the last word: a named refusal, no traceback
    out = capsys.readouterr().out; assert "PACKAGE: RED - --private needs" in out, out
    empty = tmp_path / "empty.txt"; empty.write_bytes(b"\n   \n# only a comment\n")
    assert PK.main([str(tmp_path / "p2"), "--private", str(empty)], root=root) == 1                                # a file of no word looks at nothing: red, never "scanned: 0"
    out = capsys.readouterr().out; assert "PACKAGE: RED" in out and "holds no word" in out and "private words scanned: 0" not in out and not os.path.exists(tmp_path / "p2"), out

def test_a_packed_file_the_scan_cannot_read_is_a_hit_never_zipped_unscanned(tmp_path, capsys):
    root = _repo(tmp_path, {"tools/k.jsonl": PLANT_KEY + "\n", "tools/bin.py": "a\0b\n"}, "ext")                        # a kind outside TEXT_EXT, and a NUL byte
    r = PK.build(str(tmp_path / "o6"), root=root)
    assert any(h.startswith("tools/k.jsonl: not scanned") for h in r["hits"]) and any(h.startswith("tools/bin.py: not scanned") for h in r["hits"]), r["hits"]
    assert PK.main([str(tmp_path / "o7")], root=root) == 1 and "PACKAGE: RED" in capsys.readouterr().out

def test_the_unpacked_folder_walk_leaves_out_what_the_buyers_own_commands_make(tmp_path):
    dst = tmp_path / "gitless"; shutil.copytree(_repo(tmp_path, None, "gl"), dst, ignore=shutil.ignore_patterns(".git"))            # a buyer's unpacked folder: no .git
    for d, f in (("demo", "long_video.mp4"), ("package_out", "x.zip"), (".venv", "pyvenv.cfg"), (".ruff_cache", "c.json")): (dst / d).mkdir(); (dst / d / f).write_bytes(b"x")
    (dst / ".coverage").write_bytes(b"x"); (dst / ".coverage.host.1.2").write_bytes(b"x")                      # RULING_B10E (3): coverage.py's data FILES (a --cov run) are his run's, never packed
    files = PK.packed_files(str(dst), strict=False)                                                              # the demo folder, the package folder, the venv and the ruff cache are not "tracked"
    assert "requirements.txt" in files and not [p for p in files if p.split("/")[0] in ("demo", "package_out", ".venv", ".ruff_cache")], sorted(files)
    assert not [p for p in files if p.split("/")[-1] == ".coverage" or p.split("/")[-1].startswith(".coverage.")], sorted(files)
    (dst / "stray").mkdir(); (dst / "stray" / "a.txt").write_bytes(b"x")
    with pytest.raises(PK.PackageError): PK.packed_files(str(dst), strict=False)                                  # a folder nobody listed still stops the build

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
    assert len(TRU.PERSONAL) == 3 and all(isinstance(w, str) and w for w in TRU.PERSONAL)                        # ONLY the channel's name, the older show's name and its handle
    assert sum(TRU.PERSONAL_BASELINE.values()) == TRU.PERSONAL_BASELINE_MAX <= 25                                  # the ceiling: lower it with every place moved, never raise it
    assert all(isinstance(v, tuple) and v[0] > 0 and v[1] for v in TRU.SCAN_BASELINE.values())                   # each named line carries its reason

def test_the_real_package_texts_are_clean_beyond_the_named_baseline():
    T = PK.texts_of(PK.packed_files(strict=False))
    assert PK.personal_hits(T) == [] and PK.secret_hits(T) == [], (PK.personal_hits(T) + PK.secret_hits(T))[:5]
    assert PK.baseline_slack(T) == [], PK.baseline_slack(T)                                                      # the baseline names no hit that is gone

def test_a_git_worktree_is_a_git_checkout_for_the_package_build(tmp_path):
    root = _repo(tmp_path, None, "wtsrc"); wt = tmp_path / "wt"
    _git(root, "worktree", "add", "-q", "-b", "wtbranch", str(wt))                                               # a real worktree: its .git is a FILE ("gitdir: ..."), not a folder (the prover's block runs the suite in one)
    assert os.path.isfile(wt / ".git") and not os.path.isdir(wt / ".git")
    assert PK.tracked(str(wt)) == PK.tracked(root) and "requirements.txt" in PK.tracked(str(wt))                 # strict: a worktree is a git checkout, never "not a git checkout"
    assert PK.packed_files(root=str(wt), strict=False) == PK.packed_files(root=root, strict=False)               # and the .git file is never read as a top-level entry no list names

def test_guide_check_sees_a_new_untracked_file_in_a_git_worktree(tmp_path):
    root = _repo(tmp_path, None, "gcsrc"); wt = tmp_path / "gcwt"
    _git(root, "worktree", "add", "-q", "-b", "gcbranch", str(wt))                                               # a real worktree: its .git is a FILE, so an isdir test on it says "no git here"
    assert os.path.isfile(wt / ".git") and not os.path.isdir(wt / ".git")
    (wt / "docs" / "new_paper.md").write_bytes(b"# a paper typed beside the file it names, not yet committed\n")   # neither committed nor ignored (the repo's .gitignore holds only work/)
    (wt / "work").mkdir(); (wt / "work" / "scratch.txt").write_bytes(b"x")                                      # ignored: git would not add it, so the guides may not name it
    got = GC._paths(str(wt))
    assert "requirements.txt" in got, sorted(got)                                                              # the tracked files stand
    assert "docs/new_paper.md" in got, "guide_check did not list the new file git would add: ls-files -o was skipped in the worktree (.git is a file)"
    assert "work/scratch.txt" not in got, sorted(got)                                                          # and --exclude-standard still holds the ignored one out

def test_a_dead_git_link_fails_loudly_not_silently(tmp_path):
    dead = tmp_path / "dead"; dead.mkdir()
    (dead / ".git").write_bytes(("gitdir: " + (tmp_path / "nowhere").as_posix() + "\n").encode("utf-8"))        # a worktree folder whose main repo is gone: .git is a FILE pointing nowhere
    (dead / "requirements.txt").write_bytes(b"pytest\n")                                                       # a disk walk would find this and answer quietly
    for strict in (True, False):
        with pytest.raises(PK.PackageError, match="ls-files"): PK.tracked(str(dead), strict=strict)            # git's own refusal becomes the named stop, never a walk of the disk

def test_the_unpacked_package_stands_alone(tmp_path):
    if not os.path.exists(os.path.join(ROOT, ".git")): pytest.skip("builds the package from a git checkout - the seller's tree only")
    res = PK.build(str(tmp_path / "out")); names = _zip_names(res); assert "requirements.txt" in names
    dst = tmp_path / "unpacked"; zipfile.ZipFile(res["zip"]).extractall(dst)
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}; env.update({"WI_FAKE": "1", "WI_SMALL": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    def run(*a, t=420): return subprocess.run([sys.executable, *a], cwd=str(dst), env=env, capture_output=True, text=True, timeout=t)
    r = run("-c", "import whatifs.cli, tools.gen_docs, tools.package"); assert r.returncode == 0, r.stderr[-400:]
    r = run("-c", "from whatifs import truth; print(truth.issues())"); assert r.returncode == 0 and r.stdout.strip() == "[]", (r.stdout + r.stderr)[-600:]
    r = run("-c", "from tools import gen_docs; print(repr(gen_docs.drift()))"); assert r.returncode == 0 and r.stdout.strip().splitlines()[-1] == "''", (r.stdout + r.stderr)[-600:]
    r = run("-m", "pytest", "--collect-only", "-q", "-p", "no:xdist", "-p", "no:cacheprovider"); assert r.returncode == 0, (r.stdout + r.stderr)[-600:]

def test_the_channel_name_is_one_cell_and_the_shown_places_read_it(setting, monkeypatch):
    from whatifs import show as SHW, specials as SP
    setting("CHANNEL_NAME", core.DEFAULTS["CHANNEL_NAME"][0]); assert core.channel_name() == core.DEFAULTS["CHANNEL_NAME"][0] and core.channel_text("a " + core.CHANNEL_TOKEN + " b") == "a " + core.channel_name() + " b"
    setting("CHANNEL_NAME", "Other Show"); assert core.channel_name() == "Other Show"
    assert core.channel_text("of '" + core.CHANNEL_TOKEN + "'") == "of 'Other Show'"
    assert "SHOW FORMAT 'OTHER SHOW'" in SHW.prompt_block()
    c = SP.concept("cast_intro"); assert c["title"] == "Meet the court: Other Show" and c["beats"][-1]["card"] == "OTHER SHOW"
    assert core.CHANNEL_TOKEN not in json.dumps(c) and core.CHANNEL_TOKEN in json.dumps(SP.CAST_INTRO)               # the data keeps the token, the use puts the name in
    monkeypatch.setattr("whatifs.models.ask", lambda *a, **k: None)                                                  # the writer gives nothing: the special falls back to the cast intro
    c2 = SP.concept("special"); assert c2["format"] == "cast_intro" and c2["title"] == "Meet the court: Other Show" and core.CHANNEL_TOKEN not in json.dumps(c2) and any(b.get("card") == "OTHER SHOW" for b in c2["beats"]), c2
    setting("CHANNEL_NAME", "  "); assert core.channel_name() == core.DEFAULTS["CHANNEL_NAME"][0]                    # an empty cell falls back to its default, never to a blank name

def test_the_docs_scan_reads_the_comments_of_the_worker_file(tmp_path):
    root = str(tmp_path / "r"); os.makedirs(os.path.join(root, "mission_control")); os.makedirs(os.path.join(root, "docs", "CURRENT"))
    with open(os.path.join(root, "mission_control", "w.js"), "w", encoding="utf-8", newline="\n") as f: f.write("/* Fixes (build chat, recorded in CHANGES.md): one */\nconst a = 1;\n")
    TRU.reset(); found = [f for f in TRU.scan(root) if f["file"].startswith("mission_control/")]; TRU.reset()
    assert [(f["file"], f["rule"]) for f in found] == [("mission_control/w.js", "history_pointer")], found
    assert os.path.join(ROOT, "mission_control", "worker.js") in TRU.doc_files(ROOT)                               # the real Worker file is read; it is clean (the test of the tree)


# ------------------------------------------------------------------ step 8: the organisation's cycle is data, and one reader proves it
import copy, datetime as dt
from whatifs.org import cycle as CY, memos as MEMO

SINCE8 = "2026-11-01T00:00:00Z"                                                                         # the chain's own clock: every row below is dated from it (no test reads today's date)
def _at(h): return dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc) + dt.timedelta(hours=h)
def _hh(h): return core.iso(_at(h))
_EV8 = [{"source": "tests/test_v12_b10.py", "date": "2026-11-01", "type": "build record", "finding": "written by the test to prove the reader"}]
_LOOK = {"owner": "owner memo", "research": "research memo", "assess": "assessment", "creative": "creative memo", "decision": "decision memo"}

def _w(st, h, memo, key):
    return MEMO.write(dict(memo, dedupe_key=key, evidence=memo.get("evidence", []), done_when=memo.get("done_when", "proven by the rows of the chain")), st, _at(h))["id"]

def _chain(st, tag="c"):
    """The fourteen links written through memos.write / memos.resolve / st.append, each dated after the one before it. Returns the ids the checks name."""
    ids = {}
    ids["owner"] = _w(st, 1, {"type": "owner_memo", "from_dept": "D0", "to_depts": ["D1"], "subject": "Owner input 1 (chain)", "body": {"verbatim": "make the sky a character", "interpretation": "the sky speaks in the next episode"}}, "o|" + tag)
    ids["research"] = _w(st, 2, {"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": "Research on the sky as a character", "links": {"verified": "rnd.verify"}, "evidence": _EV8,
                                 "body": {"question": "does a speaking sky hold viewers", "findings": ["the sky held viewers in the channel's own data"], "confidence": 0.6, "proposed_actions": ["let the sky speak once an episode"],
                                          "expected_impact": "a little more viewing held", "target_depts": ["D6"], "gap": {"source": "owner", "ref": ids["owner"]}}}, "r|" + tag)
    ids["assess"] = _w(st, 3, {"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "subject": "Assessment of the sky research",
                               "body": {"memo_ref": ids["research"], "verdict": "accept", "jury": ["claude", "gemini"], "rationale": "both families scored it up, the canary was rejected by both",
                                        "scores": {k: 7 for k in ("evidence", "novelty", "impact", "feasibility", "cost", "risk")}}}, "a|" + tag)
    MEMO.resolve(ids["research"], "D3", "assessment_memo", ids["assess"], "scored", st, _at(3))
    ids["creative"] = _w(st, 4, {"type": "creative_memo", "from_dept": "D6", "to_depts": ["C"], "subject": "An idea: the sky wakes at dusk",
                                 "body": {"idea": "the sky wakes at dusk and comments on the case", "kind": "idea", "rationale": "it gives the long video a second voice at no cost"}}, "k|" + tag)
    tk = {}
    for cls in "ABCDE":
        tgt = "palace:chain-item" if cls == "A" else f"setting:CHAIN_{cls}"
        tk[cls] = _w(st, 5.5, {"type": "ticket", "from_dept": "C", "to_depts": ["D6"], "subject": f"Chain ticket of class {cls}", "done_when": "the engine verified the change",
                               "body": {"lever_class": cls, "target": tgt, "value": {"x": cls}, "acceptance_test": "the next plan cites it or the change is taken back", "rollback": "put the old value back"}}, f"t{cls}|" + tag)
    ids["tk"] = tk
    ids["decision"] = _w(st, 5.5, {"type": "decision_memo", "from_dept": "C", "to_depts": ["D10"], "subject": "Council: the sky wakes at dusk",
                                   "body": {"decision": "DO: let the sky speak once an episode.", "why": "the research held and the board accepted it.", "memos_cited": [ids["assess"]],
                                            "lever_class": "A", "tickets": [tk["A"]], "owner_approval": False}, "done_when": "every addressed department loaded it"}, "d|" + tag)
    ids["decision_d"] = _w(st, 5.3, {"type": "decision_memo", "from_dept": "C", "to_depts": ["D10"], "subject": "Council: a fact the engine may state",
                                     "body": {"decision": "DO: state the accepted fact.", "why": "the board accepted it on the data.", "memos_cited": [ids["assess"]],
                                              "lever_class": "D", "tickets": [tk["D"]], "owner_approval": False}, "done_when": "every addressed department loaded it"}, "d3|" + tag)
    st.append("Sessions", [{"id": "S-COUNCIL", "dept": "C", "trigger": "session", "status": "ok", "started": _hh(5), "ended": _hh(5.5)},
                           {"id": "S-COUNCIL-D", "dept": "C", "trigger": "session", "status": "ok", "started": _hh(5.2), "ended": _hh(5.4)},
                           {"id": "S-NEXT", "dept": "D6", "trigger": "plan", "status": "ok", "started": _hh(7), "ended": _hh(7.2),
                            "steps": json.dumps([{"step": "ACT", "citations": [{"id": "chain-item", "where": "the sky wakes at dusk"}], "unverified": []}])},
                           {"id": "S-TAKE", "dept": "D4", "trigger": "draft", "status": "ok", "started": _hh(11), "ended": _hh(11.2)}])
    st.append("Council_Log", [{"ts": _hh(5.5), "session_id": "S-COUNCIL", "kind": "decision", "item_ref": "memo:" + ids["assess"], "form": "fact", "pick": "A", "decision": ids["decision"]},
                              {"ts": _hh(5.3), "session_id": "S-COUNCIL-D", "kind": "decision", "item_ref": "memo:" + ids["creative"], "form": "fact", "pick": "A", "decision": ids["decision_d"]}])
    st.append("Decisions", [{"id": "DEC-CHAIN-" + c, "ts": _hh(5.5), "rule": "CHAIN", "ticket": tk[c]} for c in "BC"])          # Strategy's own rows: B and C are issued by its engine (execute._engine_own), never by the Council
    st.append("Tickets", [{"id": tk[c], "created": _hh(5.5), "from_dept": "D1" if c in "BC" else "C", "dept": "D6", "lever_class": c, "target": "palace:chain-item" if c == "A" else f"setting:CHAIN_{c}",
                           "state": "dry" if c == "E" else "verified", "applied_at": "" if c == "E" else _hh(6), **({"decision_ref": "DEC-CHAIN-" + c} if c in "BC" else {})} for c in "ABCDE"])
    ids["problem"] = _w(st, 8, {"type": "problem_memo", "from_dept": "D8", "to_depts": ["D12"], "subject": "A frame check failed on the chain episode", "evidence": _EV8,
                                "body": {"what_failed": "a frozen frame at the second minute", "where": "the final cut", "attempt": 1}, "done_when": "QA re-ran the check and it passed"}, "p|" + tag)
    ids["repair"] = _w(st, 9, {"type": "repair_memo", "from_dept": "D12", "to_depts": ["D8"], "subject": "Repair of the frozen frame", "evidence": _EV8,
                               "body": {"problem_ref": ids["problem"], "fix": "the shot was re-rendered with motion", "proof": "the check passed on the second run"}}, "x|" + tag)
    MEMO.resolve(ids["problem"], "D8", "repair_memo", ids["repair"], "fixed", st, _at(9))
    ids["perf"] = _w(st, 10, {"type": "performance_memo", "from_dept": "D10", "to_depts": ["D4"], "subject": "The chain episode after seven days", "evidence": _EV8,
                              "body": {"window": "7d", "video": "EP-CHAIN", "metrics": {"held": 0.5}}, "done_when": "every addressed department loaded it"}, "f|" + tag)
    st.append("Takeaways", [{"id": "TK-1", "ts": _hh(11.5), "session_id": "S-TAKE", "dept": "D4", "trigger": "draft", "kind": "run", "palace_item": "chain-item"}])
    st.append("Palace_Versions", [{"version": 1, "ts": _hh(12), "actor": "librarian", "action": "add", "item_id": "chain-item", "item_version": 1}])
    return ids

def _fresh(tmp_path, name):
    st = core.LocalStore(str(tmp_path / (name + ".json"))); st.ensure_tabs(); core._store = st; return st

def _names(res): return [n for n, _ok, _ev in res]
def _first_red(res): return next((n for n, ok, _ev in res if not ok), None)

def _copy(st, tmp_path, name):
    s2 = core.LocalStore(str(tmp_path / (name + ".json"))); s2.d = copy.deepcopy(st.d); return s2

def _drop(st, tab, key, val): st.d[tab] = [r for r in st.d[tab] if r.get(key) != val]
def _set(st, tab, key, val, **ch):
    for r in st.d[tab]:
        if r.get(key) == val: r.update(ch)
def _body(st, mid, fn):
    row = next(r for r in st.d["Memos"] if r["id"] == mid); b = json.loads(row["body"]); fn(b); row["body"] = json.dumps(b)

def _cases(ids):
    """(link, how, the change to the rows): each takes ONE link's row away or points it somewhere else."""
    tk = ids["tk"]
    return [("owner_memo", "remove", lambda s: _drop(s, "Memos", "id", ids["owner"])),
            ("research_memo", "remove", lambda s: _drop(s, "Memos", "id", ids["research"])),
            ("research_memo", "re-point", lambda s: _body(s, ids["research"], lambda b: b["gap"].update(ref="OM-stranger"))),
            ("assessment", "remove", lambda s: _drop(s, "Memos", "id", ids["assess"])),
            ("assessment", "re-point", lambda s: _body(s, ids["assess"], lambda b: b.update(memo_ref="RM-stranger"))),
            ("creative_memo", "remove", lambda s: _drop(s, "Memos", "id", ids["creative"])),
            ("council", "remove", lambda s: (_drop(s, "Sessions", "id", "S-COUNCIL"), _drop(s, "Sessions", "id", "S-COUNCIL-D"))),                       # the run holds two Council sessions (D's decision is a second one): none left
            ("council", "re-point", lambda s: [_set(s, "Council_Log", "session_id", x, session_id="S-STRANGER") for x in ("S-COUNCIL", "S-COUNCIL-D")]),
            ("decision", "remove", lambda s: _drop(s, "Memos", "id", ids["decision"])),
            ("decision", "re-point", lambda s: _set(s, "Council_Log", "session_id", "S-COUNCIL", decision="DM-stranger")),
            ("tickets", "remove", lambda s: _drop(s, "Tickets", "id", tk["E"])),
            ("tickets", "remove", lambda s: _drop(s, "Tickets", "id", tk["A"])),
            ("tickets", "remove", lambda s: _drop(s, "Tickets", "id", tk["B"])),
            ("tickets", "remove", lambda s: _drop(s, "Tickets", "id", tk["C"])),
            ("tickets", "remove", lambda s: _drop(s, "Tickets", "id", tk["D"])),
            ("tickets", "re-point", lambda s: _set(s, "Tickets", "id", tk["B"], lever_class="A")),
            ("next_episode_cites", "remove", lambda s: _drop(s, "Sessions", "id", "S-NEXT")),
            ("next_episode_cites", "re-point", lambda s: _set(s, "Sessions", "id", "S-NEXT", steps=json.dumps([{"step": "ACT", "citations": [{"id": "other-item", "where": "x"}]}]))),
            ("qa_problem", "remove", lambda s: _drop(s, "Memos", "id", ids["problem"])),
            ("qa_problem", "re-point", lambda s: _set(s, "Memos", "id", ids["problem"], from_dept="D14")),                                           # RULING_B10D (1): a stranger's problem memo is not Quality's problem
            ("repair", "remove", lambda s: _drop(s, "Memos", "id", ids["repair"])),
            ("repair", "re-point", lambda s: _body(s, ids["repair"], lambda b: b.update(problem_ref="PM-stranger"))),
            ("performance_memo", "remove", lambda s: _drop(s, "Memos", "id", ids["perf"])),
            ("takeaways", "remove", lambda s: _drop(s, "Takeaways", "id", "TK-1")),
            ("takeaways", "re-point", lambda s: _set(s, "Takeaways", "id", "TK-1", session_id="S-NOPE")),
            ("librarian", "remove", lambda s: _set(s, "Takeaways", "id", "TK-1", palace_item="")),
            ("playbook_bumped", "remove", lambda s: _drop(s, "Palace_Versions", "item_id", "chain-item")),
            ("playbook_bumped", "re-point", lambda s: _set(s, "Palace_Versions", "item_id", "chain-item", item_id="other-item")),
            ("next_episode_cites", "no applied_at", lambda s: _set(s, "Tickets", "id", tk["A"], applied_at="")),            # RULING_B10D B6 (CODEREVIEW_B10M_B F5): a floor that is not a time is never ok - the palace ticket was never applied
            ("research_memo", "not verified", lambda s: _set(s, "Memos", "id", ids["research"], links=json.dumps({"verified": ""}))),               # RULING_B10D B15 (READER_RD-B10M-B-TG F6): the research memo must carry rnd.verify
            ("decision", "not Council's", lambda s: _set(s, "Memos", "id", ids["decision"], from_dept="D6")),                                        # a decision memo of another department is no Council decision
            ("repair", "problem not closed", lambda s: _set(s, "Memos", "id", ids["problem"], status="open"))]                                    # the problem memo is open again: no repair stands on it

def test_the_cycle_names_exactly_the_missing_link(tmp_path):
    st = _fresh(tmp_path, "base"); ids = _chain(st)
    res = CY.walk(st, since=SINCE8); names = [n for n, _f in CY.CHAIN]
    assert len(names) == 14 and len(set(names)) == 14 and _names(res) == names, _names(res)                  # fourteen links, always fourteen results, in the cycle's order
    assert all(ok for _n, ok, _e in res), [r for r in res if not r[1]]
    assert dict((n, e) for n, _o, e in res)["owner_memo"] == ids["owner"] and dict((n, e) for n, _o, e in res)["council"] == "S-COUNCIL"         # the evidence is the row id it stands on
    for link, how, change in _cases(ids):
        s2 = _copy(st, tmp_path, "case"); change(s2); r2 = CY.walk(s2, since=SINCE8); i = names.index(link)
        assert len(r2) == 14, (link, how, len(r2))
        assert _first_red(r2) == link, (link, how, "the first red link is", _first_red(r2), r2[i])           # the FIRST red link is the one touched ...
        assert [n for n, ok, _e in r2 if ok] == names[:i], (link, how, [r for r in r2 if r[1]])             # ... and every earlier link stays green
        assert all(not ok for _n, ok, _e in r2[i:]) and "stands on" in r2[-1][2] or link == "playbook_bumped", (link, how, r2[-1])
    assert all(not ok and e == "no since given" for _n, ok, e in CY.walk(st, since="")), "an empty since must never make a link true"          # K8.2: no caller passes ""

def test_a_link_met_by_a_strangers_row_is_red(tmp_path):
    st = _fresh(tmp_path, "base"); ids = _chain(st); tk = ids["tk"]; names = [n for n, _f in CY.CHAIN]
    s = _copy(st, tmp_path, "t1")                                                                              # (1) a second decision of the SAME session carries the class A ticket; the chain's own decision does not
    other = _w(s, 5.6, {"type": "decision_memo", "from_dept": "C", "to_depts": ["D10"], "subject": "Council: a different matter",
                        "body": {"decision": "DO: something else entirely.", "why": "a stranger's reasons for it.", "memos_cited": [ids["assess"]], "lever_class": "A", "tickets": [tk["A"]], "owner_approval": False},
                        "done_when": "every addressed department loaded it"}, "d2|c")
    _body(s, ids["decision"], lambda b: b.update(tickets=[tk[c] for c in "BCDE"]))
    s.append("Council_Log", [{"ts": _hh(5.6), "session_id": "S-COUNCIL", "kind": "decision", "item_ref": "memo:other", "decision": other}])
    r = CY.walk(s, since=SINCE8); assert _first_red(r) == "tickets" and "not carried out" in r[names.index("tickets")][2] and tk["E"] in r[names.index("tickets")][2], r[names.index("tickets")]      # NEEDS RULING (T-B10-T3a): K8 part 5 (i) names the own ticket that was not carried out (E, 'dry'); the old words "class A" cannot be said here - case (1b) keeps them
    s = _copy(st, tmp_path, "t1b")                                                                              # (1b) the same stranger decision, but no Council session logged it: the chain's own ticket A is named by no logged decision
    other = _w(s, 5.6, {"type": "decision_memo", "from_dept": "C", "to_depts": ["D10"], "subject": "Council: a different matter",
                        "body": {"decision": "DO: something else entirely.", "why": "a stranger's reasons for it.", "memos_cited": [ids["assess"]], "lever_class": "A", "tickets": [tk["A"]], "owner_approval": False},
                        "done_when": "every addressed department loaded it"}, "d2|c")
    _body(s, ids["decision"], lambda b: b.update(tickets=[tk[c] for c in "BCD"]))
    s.append("Council_Log", [{"ts": _hh(5.6), "session_id": "S-STRANGER", "kind": "decision", "item_ref": "memo:other", "decision": other}])
    r = CY.walk(s, since=SINCE8); assert _first_red(r) == "tickets" and "class A" in r[names.index("tickets")][2], r[names.index("tickets")]
    s = _copy(st, tmp_path, "t2"); _drop(s, "Memos", "id", ids["assess"])                                      # (2) the assessment of another research memo does not stand in for the chain's own
    _w(s, 3.5, {"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "subject": "Assessment of another matter",
                "body": {"memo_ref": "RM-stranger", "verdict": "accept", "jury": ["claude", "gemini"], "rationale": "a stranger's assessment, scored by the same jury",
                         "scores": {k: 7 for k in ("evidence", "novelty", "impact", "feasibility", "cost", "risk")}}}, "a2|c")
    assert _first_red(CY.walk(s, since=SINCE8)) == "assessment"
    s = _copy(st, tmp_path, "t3"); _set(s, "Palace_Versions", "item_id", "chain-item", item_id="stranger-item")    # (3) a version of some other item is not the chain's version
    assert _first_red(CY.walk(s, since=SINCE8)) == "playbook_bumped"
    s = _copy(st, tmp_path, "t3b"); _set(s, "Palace_Versions", "item_id", "chain-item", ts=_hh(-1))                       # (3b) a version of the chain's item from before the run is not this run's (RULING_B10D (3); CODEREVIEW_B10M_B F3)
    assert _first_red(CY.walk(s, since=SINCE8)) == "playbook_bumped"
    s = _copy(st, tmp_path, "t3c"); _set(s, "Palace_Versions", "item_id", "chain-item", ts=_hh(-24))                      # (3c) a palace version older than the takeaway is not the bump (READER_RD-B10M-B-TG F4, verbatim)
    assert _first_red(CY.walk(s, since=SINCE8)) == "playbook_bumped"
    s = _copy(st, tmp_path, "t3d"); _set(s, "Palace_Versions", "item_id", "chain-item", ts=_hh(5))                        # (3d) inside the run but before the takeaway that named the item (11.5 h): the floor is the takeaway, not only `since`
    assert _first_red(CY.walk(s, since=SINCE8)) == "playbook_bumped"
    s = _copy(st, tmp_path, "t4"); _set(s, "Sessions", "id", "S-NEXT", steps=json.dumps([{"step": "ACT", "citations": [{"id": "stranger-item", "where": "x"}]}]))      # (4) a session that cites another item
    assert _first_red(CY.walk(s, since=SINCE8)) == "next_episode_cites"
    s = _copy(st, tmp_path, "t4b"); _set(s, "Sessions", "id", "S-NEXT", steps=json.dumps([{"step": "ACT", "citations": [{"id": "chain-item", "where": "x"}], "unverified": ["chain-item"]}]))     # a claim code did not verify is no citation
    assert _first_red(CY.walk(s, since=SINCE8)) == "next_episode_cites"
    s = _copy(st, tmp_path, "t4c"); _set(s, "Tickets", "id", tk["A"], target="setting:CHAIN_A")                 # 8c-1: a ticket that changes no palace item is named so
    r = CY.walk(s, since=SINCE8); assert _first_red(r) == "next_episode_cites" and "no palace item" in r[names.index("next_episode_cites")][2]
    s = _copy(st, tmp_path, "t5"); _body(s, ids["research"], lambda b: b["gap"].update(ref="OM-of-a-stranger"))  # (5) REV2 12 (d): a research memo of another owner memo's gap
    assert _first_red(CY.walk(s, since=SINCE8)) == "research_memo"
    s = _copy(st, tmp_path, "t5b"); _body(s, ids["research"], lambda b: b["gap"].update(source="agenda"))
    assert _first_red(CY.walk(s, since=SINCE8)) == "research_memo"
    s = _copy(st, tmp_path, "t6"); _drop(s, "Sessions", "id", "S-COUNCIL"); _drop(s, "Sessions", "id", "S-COUNCIL-D"); _drop(s, "Council_Log", "session_id", "S-COUNCIL"); _drop(s, "Council_Log", "session_id", "S-COUNCIL-D")        # (6) REV2 12 (b): only the hand-written pair - a ticket and a decision memo in C's name - and no Council session
    r = CY.walk(s, since=SINCE8); red = [n for n, ok, _e in r if not ok]
    assert [n for n, ok, _e in r if ok] == names[:4] and {"council", "decision", "tickets"} <= set(red), r
    assert ids["decision"] in {m["id"] for m in MEMO.rows(s)} and all(t["id"] in {m["id"] for m in MEMO.rows(s)} for t in s.d["Tickets"]), "the pair itself must still be in the store"
    def tk_ev(s): r = CY.walk(s, since=SINCE8); return _first_red(r), r[names.index("tickets")]
    s = _copy(st, tmp_path, "ta"); _stranger_a(s, ids); _set(s, "Tickets", "id", tk["A"], state="dry")        # (a) K8b part 5 (a): the chain decision's own class A ticket is only "dry" - a stranger's verified A, carried by a real Council decision, does not stand in for it
    red, row = tk_ev(s); assert red == "tickets" and not row[1] and "not carried out" in row[2] and f"{tk['A']} (dry)" in row[2], row
    s = _copy(st, tmp_path, "ta2"); _body(s, ids["decision"], lambda b: b.update(tickets=[tk[c] for c in "BCD"])); _set(s, "Tickets", "id", tk["A"], state="dry")        # (a2) the decision names no A of its own: a "dry" row of class A does not meet A
    red, row = tk_ev(s); assert red == "tickets" and row[2].startswith("no carried-out ticket of this run") and row[2].endswith("class A"), row
    s = _copy(st, tmp_path, "tb"); _set(s, "Tickets", "id", tk["B"], created=_hh(-1))                          # (b) a class B row created before `since` is not this run's B
    red, row = tk_ev(s); assert red == "tickets" and row[2].startswith("no carried-out ticket of this run") and row[2].endswith("class B"), row
    s = _copy(st, tmp_path, "tc0"); _stranger_a(s, ids); _body(s, ids["decision"], lambda b: b.update(tickets=[tk[c] for c in "BCD"])); _set(s, "Tickets", "id", tk["A"], state="refused")      # (c) first: the stranger's A DOES meet rule (ii) when the decision names no A of its own ...
    assert tk_ev(s)[1][1], "the stranger's verified A, carried by a real Council decision, must meet rule (ii) for this case to mean anything"
    s = _copy(st, tmp_path, "tc"); _stranger_a(s, ids); _set(s, "Tickets", "id", tk["A"], state="refused")      # ... and the decision's OWN ticket in "refused" is red all the same (rule (i))
    red, row = tk_ev(s); assert red == "tickets" and not row[1] and f"{tk['A']} (refused)" in row[2], row
    s = _copy(st, tmp_path, "td"); _set(s, "Tickets", "id", tk["E"], state="verified")                         # (d) K8b part 5 (d): a class E row that was really "verified" is no dry run - E is met only by a "dry" row
    red, row = tk_ev(s); assert red == "tickets" and row[2].startswith("no carried-out ticket of this run") and row[2].endswith("class E"), row
    s = _copy(st, tmp_path, "td2"); _set(s, "Tickets", "id", tk["B"], state="dry")                             # (d) and a "dry" row of class B does not meet B
    red, row = tk_ev(s); assert red == "tickets" and row[2].startswith("no carried-out ticket of this run") and row[2].endswith("class B"), row
    s = _copy(st, tmp_path, "td3"); _set(s, "Tickets", "id", tk["E"], created=_hh(-1))                         # (d) a "dry" E row created before `since` is not this run's E
    red, row = tk_ev(s); assert red == "tickets" and row[2].startswith("no carried-out ticket of this run") and row[2].endswith("class E"), row

def _stranger_a(s, ids, tag="x"):
    """A second Council decision of the real session S-COUNCIL-D carries a verified class A ticket of its own (a stranger to the chain decision): it meets rule (ii) for A."""
    sid = "TK-STRANGER-" + tag
    other = _w(s, 5.6, {"type": "decision_memo", "from_dept": "C", "to_depts": ["D10"], "subject": "Council: a stranger's matter " + tag,
                        "body": {"decision": "DO: a different change.", "why": "a stranger's reasons for it.", "memos_cited": [ids["assess"]], "lever_class": "A", "tickets": [sid], "owner_approval": False},
                        "done_when": "every addressed department loaded it"}, "ds|" + tag)
    s.append("Council_Log", [{"ts": _hh(5.6), "session_id": "S-COUNCIL-D", "kind": "decision", "item_ref": "memo:" + ids["creative"], "form": "fact", "pick": "A", "decision": other}])
    s.append("Tickets", [{"id": sid, "created": _hh(5.6), "from_dept": "C", "dept": "D6", "lever_class": "A", "target": "palace:stranger-item", "state": "verified", "applied_at": _hh(6)}])
    return sid

def test_walk_writes_nothing(tmp_path):
    st = _fresh(tmp_path, "base"); _chain(st); before = copy.deepcopy(st.d); cells = copy.deepcopy(core.settings())
    CY.walk(st, since=SINCE8); CY.walk(st, since="")
    assert st.d == before, [t for t in before if before[t] != st.d.get(t)]                                     # no tab gained or changed a row
    assert core.settings() == cells, "walk wrote a setting"

# RULING_B10D B12-B15 (READER_RD-B10M-B-TG F2, F3, F5, F6): every by-time floor, Strategy's own door and the error clause of the walk are pinned
@pytest.mark.parametrize("link,redate", [
    ("owner_memo", lambda s, ids: _set(s, "Memos", "id", ids["owner"], created=_hh(-1))),
    ("research_memo", lambda s, ids: _set(s, "Memos", "id", ids["research"], created=_hh(0.5))),
    ("creative_memo", lambda s, ids: _set(s, "Memos", "id", ids["creative"], created=_hh(2.5))),
    ("council", lambda s, ids: [_set(s, "Sessions", "id", x, started=_hh(3.5)) for x in ("S-COUNCIL", "S-COUNCIL-D")]),
    ("next_episode_cites", lambda s, ids: _set(s, "Sessions", "id", "S-NEXT", started=_hh(5.8))),
    ("qa_problem", lambda s, ids: _set(s, "Memos", "id", ids["problem"], created=_hh(6.5))),
    ("performance_memo", lambda s, ids: _set(s, "Memos", "id", ids["perf"], created=_hh(8.5))),
    ("takeaways", lambda s, ids: _set(s, "Takeaways", "id", "TK-1", ts=_hh(9.5)))])
def test_a_by_time_link_dated_before_the_link_it_stands_on_is_red(tmp_path, link, redate):
    st = _fresh(tmp_path, "base"); ids = _chain(st); s = _copy(st, tmp_path, "early"); redate(s, ids)
    assert _first_red(CY.walk(s, since=SINCE8)) == link

def test_a_class_b_or_c_ticket_without_strategys_own_row_is_red(tmp_path):
    st = _fresh(tmp_path, "base"); ids = _chain(st); names = [n for n, _f in CY.CHAIN]
    s = _copy(st, tmp_path, "nb"); _drop(s, "Decisions", "id", "DEC-CHAIN-B")
    r = CY.walk(s, since=SINCE8); assert _first_red(r) == "tickets" and r[names.index("tickets")][2].endswith("class B"), r
    s = _copy(st, tmp_path, "nc"); _set(s, "Tickets", "id", ids["tk"]["C"], from_dept="C")
    r = CY.walk(s, since=SINCE8); assert _first_red(r) == "tickets" and r[names.index("tickets")][2].endswith("class C"), r

def test_a_link_that_raises_is_red_and_named_never_green(tmp_path, monkeypatch):
    st = _fresh(tmp_path, "base"); _chain(st); names = [n for n, _f in CY.CHAIN]; i = names.index("repair")
    def boom(st, since, ctx): raise KeyError("planted")
    monkeypatch.setattr(CY, "CHAIN", tuple((n, boom if n == "repair" else f) for n, f in CY.CHAIN))
    r = CY.walk(st, since=SINCE8); assert len(r) == 14 and r[i][2].startswith("unreadable: KeyError") and not any(ok for _n, ok, _e in r[i:])
    monkeypatch.setattr(st, "rows", lambda tab: (_ for _ in ()).throw(RuntimeError("sheet down")))
    assert all(not ok and "could not be read" in e for _n, ok, e in CY.walk(st, since=SINCE8))

def test_a_repair_verified_by_a_session_older_than_the_problem_is_red(tmp_path):
    st = _fresh(tmp_path, "base"); ids = _chain(st)                                                            # RULING_B10D B15 (READER_RD-B10M-B-TG F6): a problem closed by repair_verified stands on a session dated AFTER it (the chain's problem is dated 8 h)
    st.append("Sessions", [{"id": "S-VERIFY", "dept": "D8", "trigger": "qa", "status": "ok", "started": _hh(7.5), "ended": _hh(7.6)}])
    s = _copy(st, tmp_path, "early"); _set(s, "Memos", "id", ids["problem"], resolution=json.dumps({"by": "D8", "ts": _hh(9), "kind": "repair_verified", "ref": "S-VERIFY", "note": "a later run was clean"}))
    assert _first_red(CY.walk(s, since=SINCE8)) == "repair"
    s = _copy(s, tmp_path, "late"); _set(s, "Sessions", "id", "S-VERIFY", started=_hh(8.5))                  # the same closing, the session now after the problem: the link is met (the date alone decides)
    assert _first_red(CY.walk(s, since=SINCE8)) is None


# ------------------------------------------------------------------ step 9: the matrix holds every rule, proven both ways
from tools import gen_docs as GD
from whatifs import contract as CON

def _matrix_text(): return open(GD.MATRIX, encoding="utf-8").read().replace("\r\n", "\n")
def _matrix_copy(tmp_path, text, name="m.md"):
    p = tmp_path / name; p.write_text(text, encoding="utf-8", newline="\n"); return str(p)
def _rows_naming(text, check):
    return [l for l in text.splitlines() if l.startswith("| ") and "`" in l and f"`contract:{check}`" in re.findall(r"`[^`]+`", l)]
def _without(text, check):
    gone = set(_rows_naming(text, check)); return "\n".join(l for l in text.splitlines() if l not in gone) + "\n", gone

def _lost_with(text, gone):
    """the checks no row names once the rows `gone` are away: the ids those rows named and no remaining row names"""
    kept = "\n".join(l for l in text.splitlines() if l not in gone)
    named = lambda t: {r.split(":", 1)[1] for l in t.splitlines() if l.startswith("| ") for r in re.findall(r"`([^`]+)`", l) if r.startswith("contract:")}
    return sorted(named("\n".join(gone)) - named(kept))

def test_every_check_has_a_row_and_a_removed_row_is_named(tmp_path):
    assert GD.matrix_gaps() == [], GD.matrix_gaps()                                                            # the tree: every check of the contract and every rule of 01 section 7 and redesign 11.9 has a row
    text = _matrix_text(); short, gone = _without(text, "council_held")
    assert gone, "no row names council_held"
    assert GD.matrix_gaps(_matrix_copy(tmp_path, short)) == _lost_with(text, gone) and "council_held" in _lost_with(text, gone)     # the row of council_held away: that name (and only what those rows alone named) is returned
    short, gone = _without(text, "takeaways_written"); assert GD.matrix_gaps(_matrix_copy(tmp_path, short)) == ["takeaways_written"], "the row of takeaways_written removed: named"
    outside = next(f for f, *_ in CON.FEATURES if f not in GD.SECTION_7 + GD.REDESIGN_11_9 and len(_lost_with(text, set(_rows_naming(text, f)))) == 1)          # a FEATURES id that neither fixed list names
    short, gone = _without(text, outside); assert GD.matrix_gaps(_matrix_copy(tmp_path, short)) == [outside], outside

def test_drift_is_red_on_a_gap(tmp_path, monkeypatch):
    monkeypatch.setattr(GD, "render", lambda: open(GD.OUT, encoding="utf-8").read().replace("\r\n", "\n"))     # the committed file equals the code, so only the matrix can make it red
    assert GD.drift() == "", GD.drift()
    short, _gone = _without(_matrix_text(), "takeaways_written"); monkeypatch.setattr(GD, "MATRIX", _matrix_copy(tmp_path, short))
    d = GD.drift(); assert "ENFORCEMENT_MATRIX.md has no row for" in d and "takeaways_written" in d, d

def test_a_name_left_in_prose_is_still_a_gap(tmp_path):
    text = _matrix_text(); short, gone = _without(text, "takeaways_written")
    lines = short.splitlines(); i = next(k for k, l in enumerate(lines) if l.startswith("| ") and "`" in l)
    lines[i] = "| takeaways_written is written about here in words only " + lines[i][2:]                       # the bare word in another row's first column
    assert "takeaways_written" in "\n".join(lines) and GD.matrix_gaps(_matrix_copy(tmp_path, "\n".join(lines) + "\n")) == ["takeaways_written"]

def test_a_missing_matrix_raises(tmp_path):
    with pytest.raises(OSError): GD.matrix_gaps(str(tmp_path / "no_such_matrix.md"))

def test_the_fixed_lists_name_only_real_checks():
    ids = {f for f, *_ in CON.FEATURES}
    assert len(GD.SECTION_7) == 12 and len(GD.REDESIGN_11_9) == 11 and len(set(GD.SECTION_7 + GD.REDESIGN_11_9)) == 23, "the two lists hold 12 and 11 names"
    assert [n for n in GD.SECTION_7 + GD.REDESIGN_11_9 if n not in ids] == [], "a name of a fixed list that is no check of the contract"

# ------------------------------------------------------------------ step 10: the first run is verified by code (issues 18, 92, 117, 212, 214)
from whatifs import firstrun as FR, episode as EP10

_SETUP10 = {}
def _green_store(tmp_path, name, chain=True):
    """A store after manage.setup() (the first run's own start) and, when asked, the fourteen links of step 8; the cells a first tick leaves are set."""
    st = _fresh(tmp_path, name); core.set_setting("STORY_ON", "FALSE")      # 1 Jan 2027: said here, in this Sheet of its own: with the story road on, the old long videos and their assessors rest, and a neighbour had left it on (red in company, green alone)
    if "d" not in _SETUP10:                                                                          # manage.setup() takes about a minute: its result is kept for the next store of this run
        core.set_setting("SETUP_FILLS_BENCH", "FALSE")
        from whatifs import manage; manage.setup(); _SETUP10["d"] = copy.deepcopy(st.d)
    else: st.d = copy.deepcopy(_SETUP10["d"]); core._settings_cache = None
    for k, v in (("STORY_ON", "FALSE"), ("TWO_SCREENS_ON", "TRUE"), ("ORG_SINCE", SINCE8), ("OWNER_VERDICT_SINCE", SINCE8)): core.set_setting(k, v)
    if chain: _chain(st)
    return st

N10 = _at(24)                                                                                    # the chain's own clock for the health calls (the Librarian's age is read against it, never against today)
def _reds(rows): return [r for r in rows if not r["ok"]]
def _only_red(rows, group, needle):
    red = _reds(rows)
    assert len(red) == 1 and red[0]["group"] == group and needle in red[0]["line"], [(r["group"], r["line"]) for r in red]

def test_firstrun_is_green_after_a_rehearsal_and_names_each_fault(tmp_path, monkeypatch):
    st = _green_store(tmp_path, "fr")
    rows = FR.check(st, now=N10)
    assert not _reds(rows), [r["line"] for r in _reds(rows)]
    assert sorted({r["group"] for r in rows}) == [1, 2, 3, 4, 5, 6, 7] and all(set(r) == {"group", "what", "tab", "cell", "ok", "line"} for r in rows)
    assert [r["line"] for r in rows if r["group"] == 4] == [f"{n}: seen" for n in _names(CY.walk(st, since=SINCE8))], "group 4 prints each link of the chain as seen"
    assert any(r["line"] == "Takeaways: 1 rows since the organisation was installed" for r in rows)
    # fault 1 (group 2): TWO_SCREENS_ON FALSE
    core.set_setting("TWO_SCREENS_ON", "FALSE"); _only_red(FR.check(st, now=N10), 2, "two screens"); core.set_setting("TWO_SCREENS_ON", "TRUE")
    saved = copy.deepcopy(st.d["Settings"]); _drop(st, "Settings", "key", "PAUSED"); _only_red(FR.check(st, now=N10), 2, "the first is PAUSED"); st.d["Settings"] = saved      # RULING_B10D D7 (B-TG F9): a setting with no row is red
    # fault 2 (group 3): a tab whose header lacks a column of core.TABS; and a tab that cannot be read
    real = core.LocalStore.header
    monkeypatch.setattr(core.LocalStore, "header", lambda self, tab: [c for c in core.TABS[tab] if c != "ts"] if tab == "Floor_Log" else real(self, tab))
    _only_red(FR.check(st, now=N10), 3, "tab Floor_Log: the column ts is missing")
    def boom(self, tab):
        if tab == "Specials": raise RuntimeError("no such tab")
        return real(self, tab)
    monkeypatch.setattr(core.LocalStore, "header", boom); _only_red(FR.check(st, now=N10), 3, "tab Specials: cannot be read")
    monkeypatch.setattr(core.LocalStore, "header", real)
    # fault 3 (group 3): a quota error row in the tick's log
    st.append("Run_Log", [{"ts": SINCE8, "job": "tick", "level": "ERROR", "message": "Sheets busy after retries"}]); _only_red(FR.check(st, now=N10), 3, "a Sheets quota error"); st.d["Run_Log"] = []
    real_rows = core.LocalStore.rows; monkeypatch.setattr(core.LocalStore, "rows", lambda self, tab: (_ for _ in ()).throw(RuntimeError("quota")) if tab == "Run_Log" else real_rows(self, tab))
    _only_red(FR.check(st, now=N10), 3, "Run_Log: cannot be read"); monkeypatch.setattr(core.LocalStore, "rows", real_rows)
    # fault 4 (group 5): the first tick has not run
    core.set_setting("OWNER_VERDICT_SINCE", ""); _only_red(FR.check(st, now=N10), 5, "OWNER_VERDICT_SINCE is empty"); core.set_setting("OWNER_VERDICT_SINCE", SINCE8)
    # fault 5 (group 6): an unsafe Characters row, and a cast that cannot be read at all
    st.append("Characters", [{"id": "X9", "name": "Tim", "philosophy": "a little boy who tells the court everything"}]); _only_red(FR.check(st, now=N10), 6, "X9: child characters are not allowed")
    _drop(st, "Characters", "id", "X9")
    from whatifs import show as SHOW
    def cast_boom(rows): raise RuntimeError("bad row")
    real_bi = SHOW.bible_issues; monkeypatch.setattr(SHOW, "bible_issues", cast_boom); _only_red(FR.check(st, now=N10), 6, "the cast cannot be read"); monkeypatch.setattr(SHOW, "bible_issues", real_bi)
    # fault 6 (group 6): a measured identity call while the cell still holds the shipped bound (the key planted, REV2 17 b)
    monkeypatch.setitem(core.DEFAULTS, "RESTYLE_ID_EST_INR", ("40", "planted by the test"))
    core.set_setting("RESTYLE_ID_EST_INR", "40")
    assert not _reds(FR.check(st, now=N10)) and any("no identity call is measured yet" in r["line"] for r in FR.check(st, now=N10))
    st.append("Cost_Log", [{"ts": SINCE8, "item": "restyle_identity", "basis": "measured", "measured_inr": "3.2"}])
    _only_red(FR.check(st, now=N10), 6, "still holds the shipped bound"); core.set_setting("RESTYLE_ID_EST_INR", "3.2"); assert not _reds(FR.check(st, now=N10))
    # THREE CASES THAT STAY GREEN: Takeaways empty is "not yet"; the unit key not in DEFAULTS is "not in this build"; a store with no council at all
    st.d["Takeaways"] = []; rows = FR.check(st, now=N10); assert not _reds(rows) and "Takeaways: not yet" in [r["line"] for r in rows]
    monkeypatch.delitem(core.DEFAULTS, "RESTYLE_ID_EST_INR"); rows = FR.check(st, now=N10); assert not _reds(rows) and "the identity unit: not in this build" in [r["line"] for r in rows]
    # group 7 (a reading, typed with step 11; REV2 16 c): the seed is on the Sheet after setup; a duty due tomorrow is LISTED and the result is GREEN
    assert len(st.rows("Duties")) == 5 and [r["date"] for r in st.rows("Duties") if r["cells"]] == ["2027-01-01"]      # THIRD PR (the desk, 12 Dec 2026): + GitHub two-factor sign-in (pin moved BY DESIGN)
    st.append("Duties", [{"date": "2026-11-03", "what": "plant the tomorrow duty", "where": "nowhere", "cells": "", "done": "", "told": "", "late": "", "was": "", "every": ""}])
    rows = FR.check(st, now=N10); lines7 = [r["line"] for r in rows if r["group"] == 7]
    assert not _reds(rows) and "due 2026-11-03: plant the tomorrow duty" in lines7 and "waits for: first_weekly" in " ".join(lines7), lines7
    _drop(st, "Duties", "what", "plant the tomorrow duty")
    bare = _green_store(tmp_path, "bare", chain=False); rows = FR.check(bare, now=N10)
    assert not _reds(rows) and all("not yet" in r["line"] for r in rows if r["group"] == 4), "a channel with no council yet is GREEN; its links print as not yet"

def test_firstrun_names_an_organisation_or_registry_that_is_not_ok(tmp_path, monkeypatch):
    """RULING_B10D D7 (B-TG F7): group 1 is red when the organisation, the palace or the registry says not ok - or cannot be asked."""
    from whatifs.org import runner as ORG, registry as REG
    st = _green_store(tmp_path, "g1")
    monkeypatch.setattr(ORG, "health", lambda st, now=None: {"ok": False, "problems": ["planted: watchdog late"]})
    _only_red(FR.check(st, now=N10), 1, "the organisation: NOT ok - planted: watchdog late")
    monkeypatch.setattr(ORG, "health", lambda st, now=None: (_ for _ in ()).throw(RuntimeError("down")))
    _only_red(FR.check(st, now=N10), 1, "cannot be asked: RuntimeError")
    monkeypatch.undo(); monkeypatch.setattr(ORG, "health", lambda st, now=None: {"ok": True, "problems": []}); monkeypatch.setattr(REG, "entry_issues", lambda: ["planted registry issue"])      # ORG.health reads the registry too: stubbed ok, so only the registry's own row is red
    _only_red(FR.check(st, now=N10), 1, "the registry: planted registry issue")

def test_a_group_that_cannot_run_is_one_red_row(tmp_path, monkeypatch):
    """RULING_B10D D7 (B-TG F8): a group that crashes gives ONE red row naming it - never a green first run."""
    from whatifs.org import duties as DUT7
    st = _green_store(tmp_path, "gx", chain=False)
    monkeypatch.setattr(DUT7, "due", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("planted")))
    _only_red(FR.check(st, now=N10), 7, "group 7 could not run: RuntimeError planted")

def test_firstrun_holds_no_reading_that_nothing_judges_and_names_a_duty_the_seed_lacks(tmp_path):
    """RULING_B10D D5 (M5) and D6 (M6): the six-check reading of Feature_Ledger is gone (it judged nothing); a duty of the seed that has no row is red in group 2."""
    from whatifs.org import duties as DUT6
    assert not hasattr(FR, "ORG_CHECKS")
    st = _green_store(tmp_path, "ds", chain=False)
    assert not [r for r in FR.check(st, now=N10) if r["what"].startswith("the check ")]
    with open(DUT6.SEED, encoding="utf-8") as f: first = json.load(f)[0]["what"]
    saved = copy.deepcopy(st.d["Duties"]); _drop(st, "Duties", "what", first)
    _only_red(FR.check(st, now=N10), 2, "Duties: 1 duty(ies) of the seed have no row"); st.d["Duties"] = saved
    assert not _reds(FR.check(st, now=N10))

def test_a_production_before_the_first_tick_syncs_or_holds(tmp_path, monkeypatch):
    from whatifs.org import verdicts as OV
    _green_store(tmp_path, "pf", chain=False); core.set_setting("OWNER_VERDICT_SINCE", ""); core.set_setting("OWNER_VERDICT_ON", "TRUE"); core.set_setting("PREFLIGHT_ON", "TRUE")
    seen = []; monkeypatch.setattr(EP10.PF, "check", lambda: (seen.append(1), (False, "stopped by the test"))[1])
    r = EP10.produce("2026-11-01T10:00:00Z")                                          # sync case: the empty cell is set, the production goes on to the next gate
    assert r.get("skipped") == "preflight" and str(core.S("OWNER_VERDICT_SINCE")).strip() and seen == [1], r
    core.set_setting("OWNER_VERDICT_SINCE", ""); seen.clear(); monkeypatch.setattr(OV, "sync", lambda now=None: 0)      # hold case: the sync leaves the cell empty
    r = EP10.produce("2026-11-01T10:00:00Z")
    assert r == {"ok": False, "skipped": "first_tick"} and seen == [], "the production went on before the first tick"
    assert any(str(a.get("dedupe_key") or "").startswith("watch_blind|first_tick|") for a in core.store().rows("Owner_Actions")), "the first-tick hold tells him, not only a WARN (RULING_B10D B11; READER_RD-B10M-B-SF 8)"
    core.set_setting("OWNER_VERDICT_ON", "FALSE")                                       # the verdicts' own switch off: there is no first-three count to protect
    r = EP10.produce("2026-11-01T10:00:00Z"); assert r.get("skipped") == "preflight" and seen == [1]

def test_firstrun_writes_nothing(tmp_path, monkeypatch):
    st = _green_store(tmp_path, "w"); before = copy.deepcopy(st.d); saves = []
    real = core.LocalStore.save; monkeypatch.setattr(core.LocalStore, "save", lambda self: (saves.append(1), real(self))[1])
    FR.check(st, now=N10); core.LocalStore.header(st, "Specials")
    assert saves == [] and st.d == before, "firstrun wrote to the store"

def test_the_command_ends_red_with_the_first_red_line(monkeypatch, capsys):
    from whatifs import cli
    mk = lambda ok, line: {"group": 1, "what": "x", "tab": "", "cell": "", "ok": ok, "line": line}
    monkeypatch.setattr(sys, "argv", ["cli", "firstrun"])
    monkeypatch.setattr(FR, "check", lambda st=None, now=None: [mk(True, "fine one"), mk(False, "the first red line"), mk(False, "a later red line")])
    with pytest.raises(SystemExit) as e: cli.main()
    out = capsys.readouterr().out.strip().splitlines(); assert e.value.code == 1 and out[-1] == "FIRST RUN: RED - the first red line", out
    monkeypatch.setattr(FR, "check", lambda st=None, now=None: [mk(True, "fine one"), mk(True, "fine two")])
    cli.main(); assert capsys.readouterr().out.strip().splitlines()[-1] == "FIRST RUN: GREEN (2 / 2)"

class _Resp:
    def __init__(self, code, body): self.status_code = code; self._b = body; self.text = json.dumps(body) if body is not None else ""
    def json(self): return self._b

def _stub_sheet(monkeypatch, answers):
    monkeypatch.setattr(core, "_SHEET_CALLS", {"n": 0, "quota": 0, "minute": {}}); monkeypatch.setattr(core, "gheaders", lambda: {}); monkeypatch.setattr(core.time, "sleep", lambda s: None)
    monkeypatch.setattr(core.requests, "request", lambda method, url, **kw: answers.pop(0))
    return core.SheetStore("SHEET")

def test_the_store_counts_its_calls_and_its_quota_errors(monkeypatch):
    sh = _stub_sheet(monkeypatch, [_Resp(429, {"error": "quota"}), _Resp(200, {"values": [["a"]]})])
    assert sh._req("GET", "u") == {"values": [["a"]]}
    assert core.sheet_calls() == {"n": 2, "quota": 1, "busiest_minute": 2, "failed": 0}, core.sheet_calls()      # RULING_B10D D2: the 429 sent again is a second request
    # SheetStore.header (REV3 27): the row 1 the Sheet holds, short or empty (no test builds a SheetStore on a fake service elsewhere: the stub above is the fake)
    short = core.TABS["Floor_Log"][:-1]
    sh = _stub_sheet(monkeypatch, [_Resp(200, {"values": [short, ["x"]]}), _Resp(200, {})])
    h = sh.header("Floor_Log"); assert h == short and [c for c in core.TABS["Floor_Log"] if c not in h] == [core.TABS["Floor_Log"][-1]]
    assert sh.header("Floor_Log") == []                                                  # an empty tab: no header at all

def test_a_retry_is_one_more_call_on_the_count(monkeypatch):
    """RULING_B10D D2 (A-CR 2): Google counts every request against the minute's quota - a request sent again after a 429 is counted again."""
    sh = _stub_sheet(monkeypatch, [_Resp(429, {"error": "quota"}), _Resp(429, {"error": "quota"}), _Resp(200, {"values": [["a"]]})])
    before = core.sheet_calls()["n"]
    assert sh._req("GET", "u") == {"values": [["a"]]}
    assert core.sheet_calls()["n"] - before == 3 and core.sheet_calls()["quota"] == 2, core.sheet_calls()

def test_firstrun_reads_the_last_ticks_sheet_count_from_the_log(tmp_path):
    """RULING_B10D D4 (B-SF 2): the count firstrun judges is the one the last TICK logged - not the count of the process that asks; a new channel has none yet (a reading)."""
    st = _green_store(tmp_path, "sc", chain=False); st.d["Run_Log"] = []
    rowf = lambda: next(r for r in FR.check(st, now=N10) if r["what"] == "the last tick's Sheet count")
    assert rowf()["ok"] and "not in the log yet" in rowf()["line"], rowf()
    st.append("Run_Log", [{"ts": SINCE8, "job": "tick", "level": "INFO", "message": 'sheet calls: {"n": 40, "quota": 0, "busiest_minute": 12}'}])
    assert not _reds(FR.check(st, now=N10)) and "busiest minute 12" in rowf()["line"], rowf()
    st.append("Run_Log", [{"ts": SINCE8, "job": "tick", "level": "INFO", "message": 'sheet calls: {"n": 90, "quota": 2, "busiest_minute": 60}'}])
    _only_red(FR.check(st, now=N10), 3, "quota errors 2")

def test_the_tick_command_logs_its_sheet_calls_on_every_way_out(monkeypatch, tmp_path):
    """RULING_B10D D4: `tick` ends with the one log line firstrun reads - when the tick returns and when it crashes."""
    from whatifs import cli, manage
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out.txt")); monkeypatch.setenv("WI_CRASH_FILE", str(tmp_path / "job.txt")); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "tick"])
    counted = lambda: [r["message"] for r in core.store().rows("Run_Log") if str(r.get("message") or "").startswith("sheet calls: {")]
    core.flush_log(); before = len(counted())
    monkeypatch.setattr(manage, "tick", lambda: {"action": "none"}); cli.main(); core.flush_log()
    assert len(counted()) == before + 1 and set(json.loads(counted()[-1][len("sheet calls: "):])) == {"n", "quota", "busiest_minute", "failed"}, counted()
    def boom(): raise RuntimeError("planted tick failure")
    monkeypatch.setattr(manage, "tick", boom)
    with pytest.raises(RuntimeError, match="planted"): cli.main()
    core.flush_log(); assert len(counted()) == before + 2, counted()

# ------------------------------------------------------------------ step 11: a dated duty is a row with a clock (issue 159; MISS B 313)
from whatifs import notify as NT11
from whatifs.org import duties as DUT

def _d(y, m, d): return dt.datetime(y, m, d, 9, tzinfo=dt.timezone.utc)                               # the test's own clock: every sweep gets its day as an argument
WHAT11 = "re-read Google's price page and set both Flash cells"
CELLS11 = "PRICE_GEM_FLASH_IN,PRICE_GEM_FLASH_OUT"
def _duty_store(tmp_path, name, **kw):
    st = _fresh(tmp_path, name); core.set_setting("DUTIES_ON", "TRUE"); core.set_setting("TWO_SCREENS_ON", "TRUE")
    row = dict(date="2027-01-01", what=WHAT11, where="PLATFORM_FACTS", cells=CELLS11, done="", told="", late="", was="", every=""); row.update(kw)
    st.append("Duties", [row]); return st
def _duty(st, what=WHAT11, date=None): return next(r for r in st.rows("Duties") if r["what"] == what and (date is None or r["date"] == date))
def _msgs(st, kind="duty"): return [r for r in st.rows("Owner_Actions") if r["kind"] == kind]

def test_a_dated_duty_reaches_him_before_its_day_and_is_never_silent_after(tmp_path, monkeypatch):
    st = _duty_store(tmp_path, "d1")
    assert [r["what"] for r in DUT.due(_d(2026, 12, 25), 14, st)] == [WHAT11] and DUT.due(_d(2026, 12, 10), 14, st) == [], "due lists the row inside 14 days only"
    assert DUT.sweep(_d(2026, 12, 24), st) == 0 and _msgs(st) == [], "8 days before: nothing yet"
    assert DUT.sweep(_d(2026, 12, 25), st) == 1 and DUT.sweep(_d(2026, 12, 26), st) == 0
    m = _msgs(st); assert len(m) == 1 and m[0]["dedupe_key"] == f"duty|2027-01-01|{WHAT11}" and "2027-01-01" in m[0]["text"] and "PLATFORM_FACTS" in m[0]["text"], "exactly one memo, keyed"
    row = _duty(st); assert row["told"] and not row["late"] and json.loads(row["was"]) == {"PRICE_GEM_FLASH_IN": str(core.S("PRICE_GEM_FLASH_IN")), "PRICE_GEM_FLASH_OUT": str(core.S("PRICE_GEM_FLASH_OUT"))}, row
    # 2 Jan, nothing changed: escalated once, urgent, and "Done" still open
    assert DUT.sweep(_d(2027, 1, 2), st) == 1 and DUT.sweep(_d(2027, 1, 3), st) == 0
    late = _msgs(st); assert len(late) == 2 and late[1]["dedupe_key"] == f"duty_late|2027-01-01|{WHAT11}" and late[1]["urgent"] == "TRUE" and late[1]["text"].startswith("LATE"), late
    assert _duty(st)["late"] and not _duty(st)["done"]
    # only one of the two cells changed: still late, never closed
    st2 = _duty_store(tmp_path, "d2"); DUT.sweep(_d(2026, 12, 25), st2); core.set_setting("PRICE_GEM_FLASH_IN", "0.9")
    assert DUT.sweep(_d(2027, 1, 2), st2) == 1 and not _duty(st2)["done"], "a duty closes only when EVERY named cell changed"
    # both cells changed after the memo: closed by code, nothing more is sent, the messages still open are closed
    st3 = _duty_store(tmp_path, "d3"); DUT.sweep(_d(2026, 12, 25), st3); core.set_setting("PRICE_GEM_FLASH_IN", "0.9"); core.set_setting("PRICE_GEM_FLASH_OUT", "4.5")
    assert DUT.sweep(_d(2027, 1, 2), st3) == 0 and "by code" in _duty(st3)["done"] and len(_msgs(st3)) == 1 and _msgs(st3)[0]["status"] == "ANSWERED"
    assert DUT.sweep(_d(2027, 1, 9), st3) == 0 and len(st3.rows("Duties")) == 1
    # a duty with no `cells` closes only by his Done
    st4 = _duty_store(tmp_path, "d4", cells=""); DUT.sweep(_d(2026, 12, 25), st4); core.set_setting("PRICE_GEM_FLASH_IN", "1.5")
    assert DUT.sweep(_d(2027, 1, 2), st4) == 1 and not _duty(st4)["done"]
    # DUTIES_ON FALSE: nothing is sent, nothing is written, and firstrun's group 7 still lists the row
    st5 = _duty_store(tmp_path, "d5"); core.set_setting("DUTIES_ON", "FALSE")
    assert DUT.sweep(_d(2026, 12, 25), st5) == 0 and DUT.sweep(_d(2027, 1, 2), st5) == 0 and _msgs(st5) == [] and not _duty(st5)["told"]
    out = []; FR._g7(st5, _d(2026, 12, 25), out); assert [(r["ok"], r["line"]) for r in out] == [(True, f"due 2027-01-01: {WHAT11}")]

def test_the_done_tap_closes_a_duty_through_the_answer_door_and_a_row_with_every_renews_once(tmp_path, monkeypatch):
    st = _duty_store(tmp_path, "d6", every="90", cells=""); DUT.sweep(_d(2026, 12, 25), st)
    monkeypatch.delitem(NT11.HANDLERS, "duty", raising=False)                                           # the handler must come from notify._ensure_handlers, not from an earlier test
    aid = _msgs(st)[0]["id"]; assert NT11.answer(aid, "DONE", who="owner") == "Done - noted"
    rows = st.rows("Duties"); closed = _duty(st, date="2027-01-01"); assert closed["done"] and len(rows) == 2, rows
    day = dt.date.fromisoformat(closed["done"][:10]); nxt = _duty(st, date=(day + dt.timedelta(days=90)).isoformat())
    assert nxt["every"] == "90" and not nxt["done"] and not nxt["told"], "ONE new row, dated the closing day + every"
    assert NT11.answer(aid, "DONE", who="owner") == 'That was already settled: you tapped "Done".' and len(st.rows("Duties")) == 2 and _duty(st, date="2027-01-01") == closed, "the closed row is never edited again"      # JOIN4: REVIEW1 A11's plain words for a second tap (was: "<id> already ANSWERED")
    assert DUT._close(st, "2027-01-01", WHAT11, _d(2027, 3, 1), "again") is False and len(st.rows("Duties")) == 2

def test_a_row_waiting_for_an_event_is_dated_once_and_never_told_before(tmp_path):
    st = _duty_store(tmp_path, "d7", date="after:first_weekly+7", cells="", what="read the first weekly run")
    st.append("Duties", [dict(date="after:first_e_ticket+EXEC_VERIFY_DAYS", what="watch the first build", where="", cells="", done="", told="", late="", was="", every="")])
    assert DUT.due(_d(2030, 1, 1), 14, st) == [] and DUT.sweep(_d(2030, 1, 1), st) == 0 and _msgs(st) == [], "an undated row is never told"
    assert [ev for ev, _ in DUT.waiting(st)] == ["first_weekly", "first_e_ticket"]
    out = []; FR._g7(st, _d(2030, 1, 1), out); assert [r["line"] for r in out] == ["waits for: first_weekly: read the first weekly run", "waits for: first_e_ticket: watch the first build", "the dates: no duty is due in the next 14 days"] and all(r["ok"] for r in out)
    st.append("Sessions", [{"id": "S1", "dept": "D2", "trigger": "daily", "started": "2026-12-01T10:00:00Z"}, {"id": "S2", "dept": "D2", "trigger": "weekly", "started": "2026-12-20T10:00:00Z"}])
    st.append("Tickets", [{"id": "T1", "created": "2026-12-05T10:00:00Z", "lever_class": "B"}, {"id": "T2", "created": "2026-12-06T10:00:00Z", "lever_class": "E"}])
    DUT.sweep(_d(2026, 12, 21), st); assert [r["date"] for r in st.rows("Duties") if r["what"] == "read the first weekly run"] == ["2026-12-27"]
    assert [r["date"] for r in st.rows("Duties") if r["what"] == "watch the first build"] == [(dt.date(2026, 12, 6) + dt.timedelta(days=int(core.S("EXEC_VERIFY_DAYS")))).isoformat()]
    st.append("Sessions", [{"id": "S3", "dept": "D2", "trigger": "weekly", "started": "2026-12-01T10:00:00Z"}]); DUT.sweep(_d(2026, 12, 21), st)
    assert [r["date"] for r in st.rows("Duties") if r["what"] == "read the first weekly run"] == ["2026-12-27"], "a row is dated once and never moved"

def test_a_duty_whose_date_code_cannot_read_is_named_not_silent(tmp_path):
    """RULING_B10D D8 (B-TG F11): a row typed '1 Jan 2027' is neither due nor waiting - firstrun group 7 names it (a reading, never red)."""
    st = _duty_store(tmp_path, "d9", date="1 Jan 2027"); out = []; FR._g7(st, _d(2026, 12, 25), out)
    assert any("1 Jan 2027" in r["line"] and "cannot be read" in r["line"] and r["ok"] for r in out)

def test_the_seed_is_the_same_for_every_owner_and_is_written_once(tmp_path):
    st = _fresh(tmp_path, "d8"); assert DUT.seed(st, _d(2026, 11, 29)) == 5 and DUT.seed(st, _d(2026, 11, 29)) == 0      # THIRD PR (the desk, 12 Dec 2026): + GitHub two-factor sign-in, setup + 30 days (pin moved BY DESIGN)
    rows = {r["date"]: r for r in st.rows("Duties")}
    assert rows["2027-01-01"]["cells"] == CELLS11 and "Flash" in rows["2027-01-01"]["what"] and rows["2027-02-27"]["every"] == "90", sorted(rows)       # the runner's price: setup day + 90
    assert {r["date"] for r in st.rows("Duties")} - {"2027-01-01", "2027-02-27", "2026-12-29"} == {"after:first_e_ticket+EXEC_VERIFY_DAYS", "after:first_weekly+7"}
    assert not any(re.search(r"10 Jan|1 Feb|2027-01-10|2027-02-01", json.dumps(r)) for r in st.rows("Duties")), "no date of his own is in the seed (MISS B 313: the launch session reads each from its page)"
    import whatifs.manage as MG
    assert "DUT10.sweep()" in inspect.getsource(MG.tick) and "DUT10.seed(st)" in inspect.getsource(MG.setup), "the tick sweeps and setup seeds"
    assert "json.load(open(" not in inspect.getsource(DUT.seed), "the seed file is read through a with-block and closed (RULING_B10D B7; CODEREVIEW_B10M_B F7)"
    assert "watch_blind|duties|" in inspect.getsource(MG.tick), "a duties step that cannot run is told to him once a day, never only a WARN (RULING_B10D B10; READER_RD-B10M-B-SF 6)"

def test_duties_are_off_in_a_test_unless_it_sets_them():
    assert core.S("DUTIES_ON", bool) is False, "tests/conftest.py gives every test DUTIES_ON FALSE: the dated seed duty (2027-01-01) never makes another test depend on today's date (RULING_B10D (4)); a duties test sets TRUE itself"

def test_a_cell_that_cannot_be_read_never_closes_a_duty(tmp_path, monkeypatch):
    real = DUT.S                                                                                            # RULING_B10D B8 (READER_RD-B10M-B-SF 3): an unreadable cell is "unknown", never "changed"
    def blind(k, *a, **kw):
        if k in CELLS11.split(","): raise RuntimeError("the cell cannot be read")
        return real(k, *a, **kw)
    st = _duty_store(tmp_path, "d11"); DUT.sweep(_d(2026, 12, 25), st); assert json.loads(_duty(st)["was"]), "the duty was told with a snapshot of its cells"
    monkeypatch.setattr(DUT, "S", blind)                                                                    # the sweep of the day after cannot read either cell: it must not read that as "both changed"
    assert DUT.sweep(_d(2027, 1, 2), st) == 1 and not _duty(st)["done"], "an unreadable cell never closes a duty (it is told late, as any open duty)"
    monkeypatch.setattr(DUT, "S", real); st3 = _duty_store(tmp_path, "d12"); monkeypatch.setattr(DUT, "S", blind); DUT.sweep(_d(2026, 12, 25), st3)         # told while its cells cannot be read: `was` holds nothing to compare with
    monkeypatch.setattr(DUT, "S", real); core.set_setting("PRICE_GEM_FLASH_IN", "0.9"); core.set_setting("PRICE_GEM_FLASH_OUT", "4.5")
    assert DUT.sweep(_d(2027, 1, 2), st3) == 1 and not _duty(st3)["done"], "a snapshot that could not be read is no baseline: both cells changed after it still do not close the duty by code"

def test_a_duty_first_seen_after_its_day_is_told_late_once_with_its_snapshot(tmp_path):                 # RULING_B10D B17 (READER_RD-B10M-B-TG F12, verbatim)
    st = _duty_store(tmp_path, "d10"); assert DUT.sweep(_d(2027, 1, 2), st) == 1 and DUT.sweep(_d(2027, 1, 3), st) == 0
    r = _duty(st); assert r["told"] and r["late"] and set(json.loads(r["was"])) == set(CELLS11.split(","))

def test_a_duty_card_has_no_clock_and_is_still_open_after_the_inform_keep_time(tmp_path):                 # RULING_B10D B18 (READER_RD-B10M-B-TG F13)
    assert "duty" in NT11.WAITS, "a duty card is a card with no clock: it waits on his list until he taps Done"
    st = _duty_store(tmp_path, "d13"); assert DUT.sweep(_d(2026, 12, 25), st) == 1 and DUT.sweep(_d(2027, 1, 2), st) == 1
    m = _msgs(st); assert len(m) == 2 and [r["status"] for r in m] == ["ANSWERED", "OPEN"] and not any(r["expires_at"] for r in m), m      # JOB 19 (12, job 16 C6): the late card replaces the first
    NT11.expire_defaults(dt.datetime(2100, 1, 1, tzinfo=dt.timezone.utc))                                  # a day long after INFORM_KEEP_H (and after any 72 h default): the clock is the test's own, never today's
    assert [r["status"] for r in _msgs(st)] == ["ANSWERED", "OPEN"], "a duty card is never closed by time (not by INFORM_KEEP_H, not by a 72 h card default)"


# ------------------------------------------------------------------ K8 patch P1 (RULING_K8 M0, M5): the Council is refused what the engine refuses; a refused ticket nobody was told of is a problem
def _k8_item(): return {"kind": "tool_fact", "title": "Shorts may carry one pinned comment", "summary": "A Short may carry one pinned comment that links the long video.",
                        "departments": ["D4"], "stages": ["all"], "topic_tags": ["research", "tool"], "priority": 2,
                        "evidence": [{"source": "Feature_Ledger row", "date": core.iso()[:10], "type": "own data", "finding": "the check failed with a 74 second gap"}]}

def _k8_ticket(tag, links=None):
    from whatifs.org import memos as MEM
    m = {"type": "ticket", "from_dept": "C", "to_depts": ["D4"], "subject": f"Add a fact to the knowledge store {tag}",
         "body": {"lever_class": "A", "target": f"palace:k8|{tag}", "value": _k8_item(), "acceptance_test": "a later run of D4 is served the item", "rollback": "retire the item"},
         "done_when": "the Execution Engine verified the change or took it back", "dedupe_key": f"k8|{tag}"}
    if links: m["links"] = links
    return MEM.write(m)

def _k8_problem_memo():
    from whatifs.org import memos as MEM
    return MEM.write({"type": "problem_memo", "from_dept": "D1", "to_depts": ["D4"], "owner_visible": False, "subject": "Risk: the last scripts are converging",
                      "body": {"what_failed": "the last scripts are converging", "where": "Decisions:x", "attempt": 1, "error_class": "repetition_trend"},
                      "evidence": [{"source": "Decisions:x", "date": core.iso()[:10], "type": "own data", "finding": "the last scripts are converging"}],
                      "dedupe_key": "risk|repetition", "done_when": "the watch's next reading of repetition no longer fires"})["id"]

def _k8_council_sits(cases=None, depts=("D4",), tag="k8"):
    """A Council session whose one item is a research memo the Board accepted as a tool fact (as tests/test_v12_council_2.py am() writes it); `cases` = the researcher's body.cases."""
    from whatifs import cli as CLI
    from whatifs.org import memos as MEM, board as BRD
    core.set_setting("COUNCIL_ON", "TRUE")
    shares = {q: (0.0 if d == "risk" else 1.0) for q, d, _t in BRD.QUESTIONS}; fams = {"claude": shares, "gemini": shares}; min_ev = float(core.S("BOARD_MIN_EVIDENCE", float))
    ev = [{"source": "Feature_Ledger row", "date": core.iso()[:10], "type": "own data", "finding": "the check failed with a 74 second gap"}]
    rb = {"question": f"Does the tool finding {tag} hold for the show?", "findings": [f"The measured finding {tag} holds for a channel like ours. [youtube.com]"], "confidence": 0.7,
          "proposed_actions": ["Use the finding in the next video."], "expected_impact": "higher 30-second retention", "target_depts": list(depts), "kind": "tool", "evidence_ceiling": 10, "predictions": []}
    if cases is not None: rb["cases"] = cases
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Research {tag}: a tool question", "evidence": ev, "body": rb, "owner_visible": False, "dedupe_key": f"research|{tag}"})
    v, sc = BRD.verdict(fams, 10, 0.0, "tool", 0, "", min_ev); assert v == "accept"
    MEM.write({"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "subject": f"Assessment ({v}): {r['subject']}"[:140],
               "body": {"memo_ref": r["id"], "scores": sc, "verdict": v, "jury": ["claude:opus", "gemini:gem_pro"], "rationale": "ACCEPT by code on the test's own checklist shares.",
                        "checklist": {"families": fams, "min_evidence": min_ev, "orders": 2}, "canary": "rejected by claude, gemini (memo B)", "kind": "tool",
                        "evidence_ceiling": 10, "author_family": "", "predictions": 0, "cost_inr": 0.0},
               "evidence": ev, "links": {"research": r["id"], "session": "S-BOARD"}, "owner_visible": False, "dedupe_key": f"assess|{r['id']}"})
    CLI.council_round()
    return [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]

def test_the_council_is_refused_what_the_engine_refuses():
    from whatifs.org import execute as EXE, memos as MEM
    core.set_setting("CORE_PIN_ON", "TRUE"); core.set_setting("CORE_SCREEN_ON", "TRUE")
    t = _k8_ticket("bare"); why, plan = EXE.dry_run(MEM.get(t["id"]))
    assert plan is None and why.startswith("it touches a pinned measure (") and why.endswith(" - a knowledge item cannot be an experiment: it starts when it resolves a problem memo"), why
    assert EXE.apply(MEM.get(t["id"])) == "refused" and EXE._get(t["id"], core.store())["note"] == why      # dry_run says exactly what _start writes
    pm = _k8_problem_memo(); ok = _k8_ticket("linked", links={"problem_memo": pm})
    assert EXE.dry_run(MEM.get(ok["id"]))[0] == ""                                                           # a real problem memo: the same ticket passes the screen
    core.set_setting("CORE_SCREEN_ON", "FALSE"); assert EXE.dry_run(MEM.get(t["id"]))[0] == ""             # FALSE = as built
    core.set_setting("CORE_SCREEN_ON", "TRUE")
    ds = _k8_council_sits(); assert len(ds) == 1, ds; d = ds[0]
    assert d["body"]["decision"] == "No change: the engine cannot make it." and d["body"]["lever_class"] == "none" and d["body"]["tickets"] == []
    assert d["links"]["refused"] == why[:300] and d["body"]["why"].startswith(why[:300])                    # the Council logs the engine's own words, byte for byte
    assert not [m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("decision_ref") == d["id"]]      # and names no ticket

def test_a_refused_ticket_nobody_above_was_told_of_is_a_problem_of_its_decision():
    import datetime as dt
    from whatifs.org import execute as EXE, memos as MEM, council as COUNCIL
    core.set_setting("CORE_PIN_ON", "TRUE"); core.set_setting("CORE_SCREEN_ON", "TRUE")
    t = _k8_ticket("m5"); tid = t["id"]
    d = MEM.write(COUNCIL._decision(f"memo:{tid}", "A fact the Council meant to add", "Add the fact by a lever A ticket to D4", "the Board accepted it", "A", [tid], [tid], {"basis": "test"}))
    assert EXE.apply(MEM.get(tid)) == "refused"
    mine = lambda: [x for x in EXE.decision_issues()[0] if tid in x]
    got = mine(); assert len(got) == 1 and got[0].startswith(f"decision {d['id']} names ticket {tid}, which the engine refused ('it touches a pinned measure") and got[0].endswith("') and nobody above was told"), (got, MEM.get(tid)["level"])
    core.store().update("Memos", "id", tid, {"level": 2, "owner_notified": f"{core.iso()} k8-test"})      # somebody above was told: the owner's card is out
    assert mine() == [] and EXE._get(tid, core.store())["state"] == "refused"


# ------------------------------------------------------------------ K8b-1 (a) (RULING_K8b): the Council is refused what the INVEST gate refuses (item 158: a medium change needs its case)
def _k8b_ticket(case=None, links=None):
    """A class A ticket dict from C to an unpinned department (D10), as the Council hands one to dry_run: its id is not in the store."""
    item = dict(_k8_item(), departments=["D10"])
    b = {"lever_class": "A", "target": "palace:k8b|case", "value": item, "acceptance_test": "a later run of D10 is served the item", "rollback": "retire the item"}
    if case is not None: b["case"] = case
    t = {"id": "T-K8B-DRY", "type": "ticket", "from_dept": "C", "to_depts": ["D10"], "subject": "Add a fact to the knowledge store k8b", "body": b,
         "done_when": "the Execution Engine verified the change or took it back", "dedupe_key": "k8b|case"}
    if links: t["links"] = links
    return t

def test_the_council_is_refused_what_the_invest_gate_refuses():
    from whatifs.org import execute as EXE, memos as MEM
    core.set_setting("INVEST_CASE_ON", "TRUE")
    t = _k8b_ticket(); why, plan = EXE.dry_run(t)
    assert plan is None and why == "a medium change needs its case: " + ", ".join(EXE.CASE_FIELDS), why                  # the seven fields
    stored = MEM.write({k: v for k, v in dict(t, subject=t["subject"] + " stored", dedupe_key="k8b|stored").items() if k != "id"})
    assert EXE.apply(MEM.get(stored["id"])) == "refused" and EXE._get(stored["id"], core.store())["note"] == why      # dry_run says exactly what _start writes
    case = {"number": "shorts_engaged_90d", "by": "10 percent", "evidence": ["Feature_Ledger row 1"], "cost_inr": 0, "test": "a later run of D10 is served the item",
            "kill": "undo it if the number has not risen", "read_on": core.iso()[:10]}
    assert EXE._case_missing(case) == []
    assert EXE.dry_run(_k8b_ticket(case=case))[0] == ""                                                             # a whole case: the gate lets it through
    pm = _k8_problem_memo(); assert EXE.dry_run(_k8b_ticket(links={"problem_memo": pm}))[0] == ""                       # PROTECTED: it resolves a real problem memo
    assert EXE.size_of({"id": "T-K8B-DRY", "dept": "D10", "from_dept": "C", "lever_class": "A"}, core.store(), m=_k8b_ticket()) == "MEDIUM"      # m = the memo not stored yet
    core.set_setting("INVEST_CASE_ON", "FALSE"); assert EXE.dry_run(_k8b_ticket())[0] == ""                                # FALSE = as built


def test_the_two_case_refusals_are_one_constant_the_council_tests_against():
    """RULING_B10D A4 (A-SF 3): the words the INVEST gate refuses with are ONE tuple, built into both sentences, and the Council's kept-branch asks that tuple - never its own copy of the words."""
    from whatifs.org import execute as EXE, council as COUNCIL
    st = core.store(); core.set_setting("BOARD_MIN_EVIDENCE", "5"); assert len(EXE.CASE_REFUSALS) == 2
    row = {"id": "T-K8B-DRY", "dept": "D10", "from_dept": "C", "lever_class": "A"}
    size, why = EXE._invest_screen(row, None, st, m=_k8b_ticket())                                              # a medium change with no case
    assert size == "MEDIUM" and why.startswith(EXE.CASE_REFUSALS[0] + ": ") and why.startswith(EXE.CASE_REFUSALS), (size, why)
    big = {"id": "T-K8B-BIG", "type": "ticket", "from_dept": "D3", "to_depts": ["D3"], "body": {"lever_class": "B", "target": "BOARD_MIN_EVIDENCE", "value": 6, "case": {"cost_inr": 500}}}
    row2 = {"id": "T-K8B-BIG", "dept": "D3", "from_dept": "D3", "lever_class": "B", "target": "BOARD_MIN_EVIDENCE", "old": "5", "new": 6}
    size2, why2 = EXE._invest_screen(row2, big["body"]["case"], st, m=big)                                        # a change above D3's cap with a part of a case
    assert size2 == "LARGE" and why2.startswith(EXE.CASE_REFUSALS[1] + ": ") and why2.startswith(EXE.CASE_REFUSALS), (size2, why2)
    assert "EXE.CASE_REFUSALS" in inspect.getsource(COUNCIL), "the Council's kept branch has its own copy of the refusal words"

# ------------------------------------------------------------------ K8b-1 (b) + K8c (RULING_K8b, RULING_K8c): a Council ticket made on a research memo carries the case the engine needs
def _k8c_idea_sits(cases, tag):
    """A Council session whose one item is a technique research memo (with the researcher's `cases`) the Board gave "test" (as tests/test_v12_council_8.py am() writes it): the jury says Do it."""
    from whatifs import cli as CLI
    from whatifs.org import memos as MEM, board as BRD
    core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("ORG_SINCE", core.iso(core.now_utc() - __import__("datetime").timedelta(days=30)))
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    shares = {q: (0.0 if d == "risk" else 1.0) for q, d, _t in BRD.QUESTIONS}; fams = {"claude": shares, "gemini": shares}; min_ev = float(core.S("BOARD_MIN_EVIDENCE", float))
    ev = [{"source": "Feature_Ledger row", "date": core.iso()[:10], "type": "own data", "finding": "the check failed with a 74 second gap"}]
    web = [{"source": "a study of openings", "url": "https://www.example.org/retention-study", "date": core.iso()[:10], "type": "measured", "finding": "the open that asks the title's question held more viewers"}]
    preds = [{"action": 0, "metric": "ctr", "direction": "up", "horizon_videos": 2}]
    rb = {"question": f"Does the technique finding {tag} hold for the show?", "findings": [f"The measured finding {tag} holds for a channel like ours. [youtube.com]"], "confidence": 0.7,
          "proposed_actions": ["Use the finding in the next video."], "expected_impact": "higher 30-second retention", "target_depts": ["D4"], "kind": "technique", "evidence_ceiling": 10, "predictions": preds}
    if cases is not None: rb["cases"] = cases
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Research {tag}: a technique question", "evidence": ev + web, "body": rb, "owner_visible": False, "dedupe_key": f"research|{tag}"})
    v, sc = BRD.verdict(fams, 10, 0.0, "technique", len(preds), "", min_ev); assert v == "test"
    a = MEM.write({"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "subject": f"Assessment ({v}): {r['subject']}"[:140],
                   "body": {"memo_ref": r["id"], "scores": sc, "verdict": v, "jury": ["claude:opus", "gemini:gem_pro"], "rationale": "TEST by code on the test's own checklist shares.",
                            "checklist": {"families": fams, "min_evidence": min_ev, "orders": 2}, "canary": "rejected by claude, gemini (memo B)", "kind": "technique",
                            "evidence_ceiling": 10, "author_family": "", "predictions": len(preds), "cost_inr": 0.0},
                   "evidence": ev, "links": {"research": r["id"], "session": "S-BOARD"}, "owner_visible": False, "dedupe_key": f"assess|{r['id']}"})
    CLI.council_round()
    return r, a, [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]

def test_a_council_ticket_carries_the_case_the_engine_needs():
    import datetime as dt
    from whatifs.org import execute as EXE, memos as MEM, council as COUNCIL
    core.set_setting("INVEST_CASE_ON", "TRUE")
    cs = [{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2}]
    r, a, ds = _k8c_idea_sits(cs, "c1"); assert len(ds) == 1, ds; d = ds[0]
    assert d["body"]["decision"].startswith("Do it"), d["body"]["decision"]
    ts = [m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("decision_ref") == d["id"]]; assert len(ts) == 1, ts; t = ts[0]
    case = t["body"]["case"]
    assert set(EXE.CASE_FIELDS) <= set(case) and EXE._case_missing(case) == [], case                         # all seven fields, none missing
    assert case["number"] == cs[0]["number"] and case["by"] == cs[0]["by"]                                   # the researcher's own words
    days = int(core.S("EXEC_VERIFY_DAYS", float)) * cs[0]["horizon_videos"]
    assert case["read_on"] == (core.parse_iso(t["created"]) + dt.timedelta(days=days)).date().isoformat(), (case["read_on"], t["created"])      # EXEC_VERIFY_DAYS x horizon_videos
    assert case["number"] in case["kill"] and case["read_on"] in case["kill"]                                # the kill rule names both
    assert case["evidence"] == [a["id"], r["id"]]                                                            # the assessment and the research memo
    EXE.engine_tick(); row = EXE._get(t["id"], core.store())
    assert row["state"] != "refused", row.get("note")                                                        # it passed the INVEST gate
    prm = next((x for x in core.store().rows("Decisions") if x.get("id") == "PRM-" + t["id"]), None)
    assert prm and prm["state"] == "open" and prm["key"] == cs[0]["number"], prm
    # the read date follows the horizon and the setting, with a fixed clock (no today's date)
    now = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc); rm = {"body": {"cases": cs + [dict(cs[0], action=1, horizon_videos=3)]}}
    got = COUNCIL._case_from(rm, 1, ["A-1", "R-1"], "it works", now)
    assert got["read_on"] == (now + dt.timedelta(days=3 * core.S("EXEC_VERIFY_DAYS", float))).date().isoformat() and got["evidence"] == ["A-1", "R-1"] and got["test"] == "it works"
    assert COUNCIL._case_from(rm, 5, ["A-1"], "x", now) == {} and COUNCIL._case_from({"body": {}}, None, ["A-1"], "x", now) == {}      # no case named for it: {}, never a filler
    long = COUNCIL._case_of("n" * 90, "b" * 400, [f"cite-{i}" * 100 for i in range(7)], "a" * 500, "2026-01-01")
    assert len(long["number"]) == 80 and len(long["by"]) == 300 and len(long["evidence"]) == 5 and all(3 <= len(e) <= 300 for e in long["evidence"]) and len(long["test"]) == 300
    assert COUNCIL._ticket("r", "A", "D10", "palace:x", {}, "s", "a", "b", "d", "P2")["body"]["case"] == {}   # no case given: {} (the default)


def test_a_council_session_tells_its_drafters_and_its_jury_the_channels_own_name():
    """B10D A13 (A-TG 6), the Council's half: the system prompt of every drafter (council_draft_*) and every juror (council_*) of one session holds the channel's name
    from the cell and never the literal token (a spy at the one doorway: fake mode never reads a system prompt)."""
    from whatifs import models as MODELS
    core.set_setting("CHANNEL_NAME", "Other Show"); seen = []
    def tap(task, system, prompt): seen.append((str(task), str(system))); return system
    MODELS.ASK_TAPS.append(tap)
    try: _k8c_idea_sits([{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2}], "a13")
    finally: MODELS.ASK_TAPS.remove(tap)
    council = [(t, s) for t, s in seen if t.startswith("council_")]
    assert {t for t, _s in council} >= {"council_draft_gemini", "council_draft_claude", "council_gemini", "council_claude"}, [t for t, _s in seen]      # drafters and jurors of both families
    bad = [t for t, s in council if core.CHANNEL_TOKEN in s or "Other Show" not in s]
    assert not bad, bad


def test_a_research_memo_without_cases_is_the_honest_no_change():
    from whatifs.org import execute as EXE, memos as MEM
    core.set_setting("INVEST_CASE_ON", "TRUE")
    ds = _k8_council_sits(None, ["D10"], "c2"); assert len(ds) == 1, ds; d = ds[0]       # the researcher named no number: the ticket carries {} and the engine says what is missing
    assert d["body"]["decision"] == "No change: the engine cannot make it." and d["body"]["tickets"] == []
    assert d["body"]["why"].startswith("a medium change needs its case: ") and all(f in d["body"]["why"] for f in EXE.CASE_FIELDS), d["body"]["why"]
    assert not [m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("decision_ref") == d["id"]]


def test_an_action_whose_number_is_not_a_channel_number_is_said_in_the_run_log():
    """RULING_B10D A6 (A-SF 5): a researcher's number that is no key of strategy.METRICS leaves the action out of `cases` - and says so (a WARN), never silently."""
    from whatifs.org import rnd as RND
    bad = {"action": "Make the cold open differ every time", "metric": "retention", "direction": "up", "horizon_videos": 2, "number": "retention", "by": "a tenth more"}
    cases = []; RND._actions({"proposed_actions": [bad]}, set(RND.metrics()), cases); core.flush_log()
    assert cases == [], cases
    rows = [r for r in core.store().rows("Run_Log") if "names no readable channel number ('retention'" in str(r.get("message"))]
    assert len(rows) == 1 and rows[0]["level"] == "WARN" and "its Council ticket will carry no case" in rows[0]["message"], rows

# ------------------------------------------------------------------ K8c-3 (RULING_K8c): a finding and a creative idea have no research memo - code builds their case; a missing case never retires a finding
def _k8c_finding(sig, depts):
    """A finding seen in TAKEAWAY_ACCEPT_RUNS native runs of D6 (as tests/test_v12_council_3.py finding() files one), addressed to `depts`; its Palace row (status proposed)."""
    from whatifs.org import palace as PAL, runner as RUN
    tk = {"did": "Wrote the script for EP1 with 900 words and 14 punchlines", "worked": ["punchlines landed every 38 seconds"], "failed": [], "signature": sig,
          "next_time": "Keep punchlines under 40 seconds apart and open on the viewer.", "measures": {"words": 900, "punchlines": 14}}
    for i in range(int(core.S("TAKEAWAY_ACCEPT_RUNS", int))):
        r = RUN.run("D6", "assets", lambda b, tk=tk: (b.take(), RUN.Out({}, takeaways=[tk]))[1], key=f"{sig}|k{i}"); assert r.ok
    it = next(x for x in PAL.rows() if x["kind"] == "takeaway" and x["title"].startswith(f"D6 assets: {sig}"))
    core.store().update(PAL.TAB, "id", it["id"], {"departments": json.dumps(list(depts))})
    return PAL.get(it["id"])

def _k8c_creative(key, idea):
    from whatifs.org import memos as MEM
    return MEM.write({"type": "creative_memo", "from_dept": "D5", "to_depts": ["C"], "urgency": "P2", "subject": f"An idea from the packager {key}", "owner_visible": False,
                      "body": {"idea": idea, "kind": "idea", "rationale": "The owner named objects as a breakout flavour."}, "dedupe_key": f"creative|{key}"})

def _k8c_sits():
    from whatifs import cli as CLI
    core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("ORG_SINCE", core.iso(core.now_utc() - __import__("datetime").timedelta(days=30)))
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE"); core.set_setting("INVEST_CASE_ON", "TRUE")
    CLI.council_round()

def test_a_finding_and_a_creative_idea_carry_codes_case():
    import datetime as dt
    from whatifs.org import execute as EXE, memos as MEM, palace as PAL
    core.set_setting("INVEST_CASE_ON", "TRUE")
    f1, f2 = _k8c_finding("pace:long", ["D6"]), _k8c_finding("shorts:cut", ["D6"])      # the second one's title names a Short
    c1, c2 = _k8c_creative("k1", "Open every case file on a single object the viewer sees first."), _k8c_creative("k2", "Cut a Short that shows the verdict before the trial.")
    _k8c_sits()
    assert PAL.get(f1["id"])["status"] == "proposed" and PAL.get(f2["id"])["status"] == "proposed"          # not retired: the Council sent a whole case
    ts = [m for m in MEM.rows() if m["type"] == "ticket" and m["from_dept"] == "C"]
    by_target = lambda tg: next(m for m in ts if m["body"]["target"] == tg)
    tl, tsh = by_target(f"palace:{f1['id']}"), by_target(f"palace:{f2['id']}")
    days = int(core.S("EXEC_VERIFY_DAYS", float)) * int(core.S("EXEC_ARM_OUTPUTS", int))
    def check(t, number, cited):
        case = t["body"]["case"]
        assert set(EXE.CASE_FIELDS) <= set(case) and EXE._case_missing(case) == [], case                    # all seven fields, none missing
        assert case["number"] == number and case["evidence"] == cited, case
        assert case["read_on"] == (core.parse_iso(t["created"]) + dt.timedelta(days=days)).date().isoformat(), (case["read_on"], t["created"])      # EXEC_VERIFY_DAYS x EXEC_ARM_OUTPUTS
        assert case["number"] in case["kill"] and case["read_on"] in case["kill"] and case["by"] == "more than the videos before it"
    check(tl, "long_hours_per_video_28d", [f1["id"]]); check(tsh, "shorts_engaged_first_days", [f2["id"]])
    creative = [m for m in ts if m not in (tl, tsh)]; assert len(creative) == 2, [m["subject"] for m in creative]   # both ideas are put to the test by a ticket of their own
    for t in creative: check(t, "shorts_engaged_first_days" if "Short" in json.dumps(t["body"]["value"]) else "long_hours_per_video_28d", t["body"]["case"]["evidence"])
    assert {t["body"]["case"]["evidence"][0] for t in creative} == {c1["id"], c2["id"]}
    EXE.engine_tick()
    for t in [tl, tsh] + creative:
        row = EXE._get(t["id"], core.store()); assert row["state"] != "refused", (t["subject"], row.get("note"))      # past the INVEST gate
        prm = next((x for x in core.store().rows("Decisions") if x.get("id") == "PRM-" + t["id"]), None)
        assert prm and prm["state"] == "open" and prm["key"] == t["body"]["case"]["number"], (t["subject"], prm)
    from whatifs.org import council as COUNCIL
    now = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)       # a fixed clock: no today's date
    got = COUNCIL._code_case("A Shorts opener", ["F-1"], "it works", now)
    assert got["number"] == "shorts_engaged_first_days" and got["evidence"] == ["F-1"] and got["test"] == "it works"
    assert got["read_on"] == (now + dt.timedelta(days=core.S("EXEC_VERIFY_DAYS", float) * core.S("EXEC_ARM_OUTPUTS", int))).date().isoformat()
    assert COUNCIL._code_case("A shortage of time", ["F-1"], "x", now)["number"] == "long_hours_per_video_28d" and COUNCIL._code_case(None, [], "x", now)["number"] == "long_hours_per_video_28d"


def test_a_finding_without_its_case_is_kept_not_retired(monkeypatch):
    import json as _j
    from whatifs.org import execute as EXE, memos as MEM, palace as PAL, council as COUNCIL
    core.set_setting("CORE_PIN_ON", "TRUE"); core.set_setting("CORE_SCREEN_ON", "TRUE")
    keep, gone = _k8c_finding("pace:keep", ["D10"]), _k8c_finding("pace:pinned", ["D4"])
    monkeypatch.setattr(COUNCIL, "_code_case", lambda *a, **k: {})                 # the Council's own defect: it sent no case
    said = []; monkeypatch.setattr(COUNCIL, "log", lambda m, *a, **k: said.append((str(m), a, k)))
    _k8c_sits()
    e = PAL.get(keep["id"]); assert e["status"] == "proposed", e["status"]         # kept: a missing case is the Council's defect, not the item's
    line = [m for m, a, k in said if keep["id"] in m and "kept, not retired" in m and "a medium change needs its case" in m]; assert line, said
    assert any(("ERROR" in a or k.get("level") == "ERROR") for m, a, k in said if keep["id"] in m and "kept, not retired" in m), said      # said loudly
    g = PAL.get(gone["id"]); ev = [x for x in core.store().rows(PAL.VTAB) if x.get("item_id") == gone["id"]]
    assert g["status"] == "retired" and "the engine cannot serve it" in _j.dumps([g] + ev, default=str), g["status"]      # another refusal (the core screen): still retired
    assert not [m for m in MEM.rows() if m["type"] == "ticket" and m["body"]["target"] == f"palace:{keep['id']}"]      # and no ticket was sent for the kept one


# ------------------------------------------------------------------ K8e (RULING_K8e 4): only a research idea has a research memo behind it - every other source gets code's case
def test_an_idea_no_research_memo_stands_behind_carries_codes_case():
    import datetime as dt
    from whatifs.org import execute as EXE, memos as MEM, council as COUNCIL
    core.set_setting("INVEST_CASE_ON", "TRUE"); now = core.now_utc()
    did = MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": ["D4"], "subject": "TEST: the Council's decision behind the ticket",
                     "body": {"decision": "Do it: try the idea as a test.", "why": "TEST: the set-up of a stored decision.", "memos_cited": ["M-ABC123"],
                              "lever_class": "A", "tickets": [], "owner_approval": False}})["id"]
    row = [{"source": "Owner_Verdicts:V-9", "date": core.iso()[:10], "type": "own data"}]
    item = COUNCIL._idea("verdict:V-9", "verdict", "Not good: 'a title'", "The opening of this video lost me before the first ten seconds were over, and the middle dragged.",
                         ["D4", "D5", "D6"], "P1", None, "", row, None, "", 0, [])
    t, cand, why = COUNCIL.compile_(item, COUNCIL._as_test(item, item["text"], now), did, core.store(), now)
    assert t is not None and why == "", why                                                                  # his line became a ticket the engine can read
    case = t["body"]["case"]
    assert set(EXE.CASE_FIELDS) <= set(case) and EXE._case_missing(case) == [], case                          # all seven fields, none missing
    assert case["evidence"] == ["verdict:V-9"] and case["number"] == "long_hours_per_video_28d", case        # its own record; the per-video number of a long film
    # a research idea whose memo has NO cases row: rule (a) is unchanged - the honest "No change", never code's number in the researcher's place
    rb = {"question": "Does the finding k8e hold for the show?", "findings": ["The measured finding k8e holds for a channel like ours. [example.org]"], "confidence": 0.7,
          "proposed_actions": ["Open on the question the title asks within the first ten seconds."], "expected_impact": "higher 30-second retention", "target_depts": ["D4"],
          "kind": "technique", "evidence_ceiling": 10, "predictions": [{"action": 0, "metric": "ret30", "direction": "up", "horizon_videos": 2}]}
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": "Research k8e: a technique question", "owner_visible": False, "dedupe_key": "research|k8e", "body": rb,
                   "evidence": [{"source": "Feature_Ledger row", "date": core.iso()[:10], "type": "own data", "finding": "the check failed with a 74 second gap"}]})
    a = {"id": "M-A" + r["id"][2:], "type": "assessment_memo", "urgency": "P2", "body": {"memo_ref": r["id"], "verdict": "test"}}
    ri = COUNCIL.idea_of(a, {r["id"]: r}); assert ri["src"] == "research"
    t2, cand2, why2 = COUNCIL.compile_(ri, COUNCIL._as_test(ri, ri["text"], now), did, core.store(), now)
    assert (t2, cand2) == (None, None) and why2.startswith("a medium change needs its case"), (t2, why2)


# ------------------------------------------------------------------ RULING_B10B 22: a re-validation answers "is it still true?" - a "still true" memo proposes nothing, and code's case carries the ticket
def _rv_fact(days_left, key, kind="tool_fact", depts=("D6",)):
    """An accepted Palace item whose review date is `days_left` days from now (as tests/test_v12_council_9.py fact() builds it)."""
    import datetime as dt
    from whatifs.org import palace as PAL
    D = dt.timedelta(days=1); now = core.now_utc(); url = "https://support.google.com/youtube/answer/1311392"
    it = {"kind": kind, "key": key, "title": f"The fact {key}", "summary": f"The voice tool costs 5 dollars a month for 30 minutes of speech ({key}).",
          "departments": list(depts), "stages": ["all"], "topic_tags": ["tool", "price"], "priority": 2,
          "evidence": [{"source": "YouTube Help" if kind == "policy_rule" else "the tool's price page", "url": url if kind == "policy_rule" else "https://www.example.org/pricing",
                        "date": core.iso(now - 40 * D)[:10], "type": "official", "finding": "5 dollars a month"}]}
    r = PAL.add(it, "council", status="accepted")
    core.store().update(PAL.TAB, "id", r["id"], {"review_by": core.iso(now + days_left * D)})
    return PAL.get(r["id"])

def _rv_sits(item, finding, cases):
    """The re-validation research memo of `item` (kind "revalidate") with `cases` as its body.cases (None = no row) and the Board's accepted assessment of it."""
    import datetime as dt
    from whatifs.org import memos as MEM, board as BRD
    D = dt.timedelta(days=1); now = core.now_utc()
    ev = [{"source": "Feature_Ledger row", "date": core.iso(now - 2 * D)[:10], "type": "own data", "finding": "the tool billed the same amount this month"},
          {"source": "the tool's price page", "url": "https://www.example.org/pricing", "date": core.iso()[:10], "type": "official", "finding": "the price as listed today"}]
    rb = {"question": f"Is the fact {item['id']} still true as written?", "findings": [finding], "confidence": 0.7, "proposed_actions": ["Keep the fact as it is written."],
          "expected_impact": "the fact the departments are served stays true", "target_depts": ["D6"], "kind": "revalidate", "evidence_ceiling": 10, "predictions": [], "palace_ref": item["id"]}
    if cases is not None: rb["cases"] = cases
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Re-validate {item['id']}", "evidence": ev, "body": rb,
                   "owner_visible": False, "dedupe_key": f"research|reval|{item['id']}"})
    shares = {q: (0.0 if d == "risk" else 1.0) for q, d, _t in BRD.QUESTIONS}; fams = {"claude": shares, "gemini": shares}; min_ev = float(core.S("BOARD_MIN_EVIDENCE", float))
    v, sc = BRD.verdict(fams, 10, 0.0, "revalidate", 0, "", min_ev); assert v == "accept"
    a = MEM.write({"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "urgency": "P1", "subject": f"Assessment ({v}): {r['subject']}"[:140],
                   "body": {"memo_ref": r["id"], "scores": sc, "verdict": v, "jury": ["claude:opus", "gemini:gem_pro"], "rationale": f"{v.upper()} by code on the test's own checklist shares.",
                            "checklist": {"families": fams, "min_evidence": min_ev, "orders": 2}, "canary": "rejected by claude, gemini (memo B)", "kind": "revalidate",
                            "evidence_ceiling": 10, "author_family": "", "predictions": 0, "cost_inr": 0.0},
                   "evidence": ev, "links": {"research": r["id"], "session": "S-BOARD"}, "owner_visible": False, "dedupe_key": f"assess|{r['id']}"})
    return r, a

def test_a_fact_review_without_research_cases_carries_codes_case():
    import datetime as dt
    from whatifs import cli as CLI
    from whatifs.org import execute as EXE, memos as MEM, palace as PAL
    core.set_setting("INVEST_CASE_ON", "TRUE"); core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("STRATEGY_ON", "FALSE")
    core.set_setting("ORG_SINCE", core.iso(core.now_utc() - 30 * dt.timedelta(days=1)))
    _rv_fact(400, "policy|seat", kind="policy_rule", depts=("all",))                  # the Council LOADs only with knowledge it is served (tests/test_v12_council_8.py POLICY)
    still = "The voice tool still costs 5 dollars a month for 30 minutes of speech."; changed = "The price has changed to 9 dollars a month for 30 minutes of speech."
    row = {"action": 0, "number": "shorts_engaged_first_days", "by": "more engaged views of a Short", "horizon_videos": 2}
    conf = _rv_fact(5, "tool|conf"); chg = _rv_fact(5, "tool|chg"); kept = _rv_fact(5, "tool|kept")
    rc, ac = _rv_sits(conf, still, None); rg, ag = _rv_sits(chg, changed, None); rk, ak = _rv_sits(kept, still, [row])
    CLI.council_round()
    def decision(it): (d,) = [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C" and (m["links"] or {}).get("palace_ref") == it["id"]]; return d
    def ticket(d): (t,) = [m for m in MEM.rows() if m["type"] == "ticket" and m["body"].get("decision_ref") == d["id"]]; return t
    # (1) confirmed, the researcher proposed nothing: code's case, whole, citing the decision's own memos
    d = decision(conf); assert d["body"]["decision"].startswith("Do it: re-validate the fact"), d["body"]["decision"]
    t = ticket(d); case = t["body"]["case"]
    assert t["body"]["lever_class"] == "A" and set(EXE.CASE_FIELDS) <= set(case) and EXE._case_missing(case) == [], case
    assert case["evidence"] == d["body"]["memos_cited"] == [ac["id"], rc["id"]], (case["evidence"], d["body"]["memos_cited"])
    EXE.engine_tick(); got = EXE._get(t["id"], core.store()); assert got["state"] == "applied" and got["need"] == "served", got.get("note")      # as test_v12_council_9 asserts
    # (2) changed, the researcher proposed nothing: the new fact is made by a ticket with a whole case
    d = decision(chg); assert d["body"]["decision"].startswith("Do it: replace the fact"), d["body"]["decision"]
    t = ticket(d); case = t["body"]["case"]
    assert set(EXE.CASE_FIELDS) <= set(case) and EXE._case_missing(case) == [] and case["evidence"] == [ag["id"], rg["id"]], case
    EXE.engine_tick(); assert PAL.get(chg["id"])["status"] == "superseded", PAL.get(chg["id"])["status"]
    # (3) confirmed WITH the researcher's row: rule (a) is unchanged - his number, never code's
    t = ticket(decision(kept)); assert t["body"]["case"]["number"] == row["number"] and t["body"]["case"]["by"] == row["by"], t["body"]["case"]


# ------------------------------------------------------------------ K8c-1 (W2): what the Council put to the test has a budget of its own
def test_what_the_council_put_to_the_test_has_room_of_its_own(setting):
    from whatifs.org import palace as P
    def text(word):
        return (f"{word} " * 80)[:300].strip() + " " + f"the {word} rule applies to the shot plan of every case before it is drawn"          # 300-400 characters: one item costs about a hundred tokens
    def add(title, status, **k):
        it = {"key": "k8c1|" + title, "kind": "technique", "title": title, "summary": text(title.split()[0].lower())[:P.SUMMARY_MAX], "departments": ["D4"], "stages": ["writing"],
              "evidence": [{"source": "a dated study", "date": "2026-06-01", "type": "measured"}]}
        it.update(k); return P.add(it, "council", status)
    acc = [add(f"Alpha{n} accepted opening rule", "accepted") for n in range(3)]
    full = P.playbook("D4", record=False)
    assert full["left_out"] == 0 and full["tokens"] >= P.MIN_CAP and set(full["items"]) == {a["id"] for a in acc}, full
    cap = full["tokens"]                                                                                     # the accepted items fill their cap exactly
    before = P.playbook("D4", record=False, cap=cap); assert before["items"] == full["items"] and before["cap"] == cap and before["tokens"] == cap
    tested = add("Zulu tested by the council", "testing", topic_tags=["council-test", "idea"], stages=["all"], priority=2)
    other = add("Yankee testing with no tag", "testing", topic_tags=["idea"], stages=["all"], priority=2)
    mine = P.est_tokens(f"- [{tested['id']}] TESTING: {tested['summary']}\n")
    assert 0 < mine <= int(P.test_tokens()) and tested["id"] != other["id"], (mine, P.test_tokens())
    out = P.playbook("D4", record=False, cap=cap)
    assert tested["id"] in out["items"] and other["id"] not in out["items"], out["items"]
    assert [i for i in out["items"] if i != tested["id"]] == before["items"], "an accepted item left or moved"
    assert out["cap"] == before["cap"] + mine and out["tokens"] == before["tokens"] + mine and out["left_out"] == before["left_out"] + 1, (out["cap"], before["cap"], mine)
    setting("COUNCIL_TEST_TOKENS", "0"); off = P.playbook("D4", record=False, cap=cap)
    assert off["text"] == before["text"] and off["playbook_id"] == before["playbook_id"] and off["cap"] == before["cap"] and tested["id"] not in off["items"], "with no test room the playbook is today's"
    setting("COUNCIL_TEST_TOKENS", "5000"); assert P.test_tokens() == 2000, P.test_tokens()                    # RUL-B10B item 10: the clamp is the only code that makes 0..2000 true
    setting("COUNCIL_TEST_TOKENS", "-1"); assert P.test_tokens() == 0, P.test_tokens()
    setting("COUNCIL_TEST_TOKENS", "240")                                                                      # the default back

# ------------------------------------------------------------------ K8b-5 (T2b): the readers of a 'dry' ticket (strategy reader 9, desk.py 121)
def _dry_row(tid, ref, state="dry", note="a code change, written down and not started: organisation builds are off (ORG_BUILDS_ON) - make it faster"):
    r = {c: "" for c in core.TABS["Tickets"]}; r.update(id=tid, decision_ref=ref, state=state, note=note)
    core.store().append("Tickets", [r])                                                                        # the plain text "dry" is the state execute.dry_record writes


def test_a_held_build_the_owner_was_never_told_of_is_named_by_the_decision_check():
    """RULING_B10D A5 (A-SF 4): a "dry" ticket is closed and counted finished, so only the owner's card tells him a build was asked for and kept - no card, a named problem."""
    from whatifs import notify as NT
    from whatifs.org import execute as EXE
    st = core.store(); _dry_row("T-drytold", ""); words = "held while organisation builds are off, and the owner was never told"
    mine = lambda: [x for x in EXE.decision_issues(st)[0] if "T-drytold" in x]
    assert len(mine()) == 1 and words in mine()[0], mine()                                                     # a dry row and no Owner_Actions row of its kind
    NT.send("org_build_held", "The organisation asked for a code change: a sound check. The request is kept on ticket T-drytold.", (), tier="week", default="nothing is built", expires_h=72, dedupe_key="org_build|T-drytold")
    assert mine() == [], mine()                                                                                # the card went out: not named

def test_a_dry_row_is_no_action_on_a_finding():
    """K8b-5 reader 9 (RULING_K8b): a dry run wrote the change down and started nothing, so the finding it cites still has no action; a real ticket still closes it."""
    from whatifs.org import strategy as STR
    st = core.store()
    _dry_row("TK-dry1", "W-k8b9")
    assert STR._closure("W-k8b9", st) == ("", ""), "a dry row was taken for an action on its finding"
    _dry_row("TK-real1", "W-k8b9", state="queued")
    assert STR._closure("W-k8b9", st) == ("TK-real1", ""), "a real ticket after the dry one must still close the finding"

def test_a_dry_ticket_is_no_action_on_its_finding():
    """RULING_B10D A8 (A-TG 1): the three states that changed nothing are named in strategy.NO_ACTION; the behavioural twin is tests/test_v12_v4c_10.py (a finding whose only ticket is dry still gives "act or explain:")."""
    from whatifs.org import strategy as STR
    assert {"refused", "failed", "dry"} <= set(STR.NO_ACTION), STR.NO_ACTION


def _desk_adopted(n, ticket):
    core.store().append("Owner_Desk", [{"n": n, "ts": core.iso(core.now_utc()), "sha": "s" + n, "verbatim": "have the engine change the code", "verdict": "ADOPTED",
                                         "how": "a code change as a ticket now", "memo": "", "ticket": ticket, "action": "", "briefed": core.iso(core.now_utc())}])


def test_the_desk_shows_a_dry_ticket_as_not_done_never_taken(setting):
    """K8b-5 (iv) (RULING_K8b): a dry run is not done, so an adopted desk verdict whose ticket went dry is stored REFUSED, shown NOT DONE, told once - never TAKEN."""
    from whatifs import dash as DA
    from whatifs.org import desk as DK
    setting("TWO_SCREENS_ON", "TRUE")
    _dry_row("T-drydesk", "")
    _desk_adopted("921", "T-drydesk"); _desk_adopted("922", "T-nobuild")
    DK._next_steps(core.store(), core.now_utc())
    rows = {str(r["n"]): r for r in core.store().rows("Owner_Desk")}
    assert rows["921"]["verdict"] == "REFUSED" and rows["921"]["briefed"] == "" and "written down and not started" in rows["921"]["how"], rows["921"]
    assert rows["921"]["how"].startswith("a code change, written down and not started") and "refused" not in rows["921"]["how"], rows["921"]      # RUL-B10B item 6: his words, not the engine refused it
    assert rows["922"]["verdict"] == "ADOPTED", "a ticket the engine has no row for stays as it was"
    shown = {str(i["n"]): i["verdict"] for i in DA._inputs(True)}
    assert shown["921"] == "NOT DONE" and shown["921"] != "TAKEN", shown
    now = core.now_utc(); b = DK.lines(now)
    assert len([l for l in b if l.startswith('Your input 921 ("have the engine change the code"): NOT DONE')]) == 1, b
    assert DK.briefed(now) >= 1 and not [l for l in DK.lines(now) if l.startswith("Your input 921")]           # told once


# ------------------------------------------------------------------ K8-R2 / K8b-5 (T2a): the dry run of a code change is ONE row of Tickets and changes nothing
_BUILD = {"spec": "Add a check that measures the silence before each punchline and fails the final gate when it is under the bar.", "files": ["whatifs/contract.py"],
          "tests_to_add": ["a test that fails when the pause before a punchline is missing"], "acceptance": "the new check is in the matrix and green"}


def _ticket(cls, to, target, value, subject):
    from whatifs.org import memos as MEM
    return MEM.write({"type": "ticket", "from_dept": "C", "to_depts": [to], "subject": subject,
                      "body": {"lever_class": cls, "target": target, "value": value, "acceptance_test": "the next video passes its check with the new value", "rollback": "put the earlier value back"},
                      "done_when": "the change is verified by later evidence or rolled back"})


def test_a_dry_run_is_one_row_that_changes_nothing(setting, monkeypatch):
    import datetime as dt
    from whatifs import builds as BLD
    from whatifs.org import memos as MEM, execute as EXE
    sent = []
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    monkeypatch.setattr(BLD, "pr_state", lambda n: {"checks": "pending", "merged": False, "head": "h1", "state": "open", "merge_sha": ""})
    setting("ORG_BUILDS_ON", "FALSE"); setting("BUILDS_ON", "TRUE"); st = core.store()
    other = _ticket("B", "D4", "JOKE_EVERY_SEC_LONG", 10, "Change JOKE_EVERY_SEC_LONG for the next videos")        # another memo, untouched by the dry run
    t = _ticket("E", "D12", "code:pause-check", dict(_BUILD), "Add a sound check for the pause before a punchline")
    other_before = dict(MEM.get(other["id"])); cells = dict(core.settings(refresh=True)); ids = {m["id"] for m in MEM.rows(st)}
    ledger = lambda: list(st.rows("Lever_Changes")); owner = lambda: [a for a in st.rows("Owner_Actions") if a["kind"] == "org_build_held"]
    assert EXE.apply(MEM.get(t["id"])) == "dry"
    rows = list(st.rows("Tickets")); mine = [r for r in rows if r["id"] == t["id"]]
    assert len(rows) == 1 and len(mine) == 1 and mine[0]["state"] == "dry" and mine[0]["lever_class"] == "E" and mine[0]["request_id"] == "" and mine[0]["change_id"] == "", rows
    assert "written down and not started" in mine[0]["note"] and "ORG_BUILDS_ON" in mine[0]["note"] and "Add a sound check" in mine[0]["note"], mine[0]["note"]
    assert ledger() == [] and not sent and not [m for m in MEM.rows(st) if m["type"] == "build_request"], "a dry run changed or started something"
    assert dict(core.settings(refresh=True)) == cells, "a dry run changed a setting"
    closed = MEM.get(t["id"])
    assert closed["status"] == "rejected" and "a dry run" in closed["resolution"]["note"], "the ticket memo is closed"              # a live memo would climb the SLA ladder to him
    assert dict(MEM.get(other["id"])) == other_before and {m["id"] for m in MEM.rows(st)} == ids, "another memo changed"
    held = owner(); assert len(held) == 1 and t["id"] in held[0]["text"], held                                                    # the owner is told once that a build was asked for and kept
    assert EXE.apply(MEM.get(t["id"])) == "dry"
    for _ in range(2): EXE.engine_tick(st)
    assert [r["state"] for r in st.rows("Tickets") if r["id"] == t["id"]] == ["dry"], list(st.rows("Tickets"))                  # the tick took up the OTHER ticket (its own road): the dry one is still alone in its state
    assert [r for r in ledger() if r["ticket_id"] == t["id"]] == [] and len(owner()) == 1 and not sent, "a second apply or a tick did something"
    late = core.now_utc() + dt.timedelta(days=60)
    assert not [p for p in EXE.decision_issues(st, late)[0] + EXE.lever_issues(st, late)[0] if t["id"] in p], "a dry ticket is named past its deadline"
    assert EXE.overview(st)["dry"] == 1 and "dry" in EXE.DONE and "dry" in EXE.STATES
    a = _ticket("A", "D4", "palace:rule", "a rule", "A knowledge change")
    with pytest.raises(ValueError, match="lever class E"): EXE.dry_record(MEM.get(a["id"]))
    setting("ORG_BUILDS_ON", "TRUE"); t2 = _ticket("E", "D12", "code:pause-check-2", dict(_BUILD), "Add a second sound check")
    EXE.apply(MEM.get(t2["id"])); assert EXE._get(t2["id"], st)["state"] != "dry" and [w for w, _ in sent] == ["claude-build.yml"], "with builds on, apply goes the old road"


# ------------------------------------------------------------------ T5a: the rehearsal's M3 block and E request (source-reading; the rehearsal itself is never run here)
def _rehearsal_between(a, b):
    src = open(os.path.join(ROOT, "tools", "rehearsal.py"), encoding="utf-8").read()
    i = src.find(a); assert i >= 0, ("the rehearsal has lost " + a)
    j = src.find(b, i); assert j > i, (b + " does not stand after " + a)
    return src[i:j]


def test_the_rehearsal_makes_the_councils_decision_on_his_input_a_verified_change():
    blk = _rehearsal_between("CLI5.council_round()", "_S89")
    need = ['(m["body"].get("gap") or {}).get("source") == "owner"',            # his input's own research memo, found - never a ticket made by hand
            'assert tk10, ("the Council\'s decision on his input names no ticket"',
            'dep10 = tk10[0]["to_depts"][0]', "OREG.PROMPT[dep10]",            # the run is of the ticket's own department, its trigger and key from the registry
            'assert key10 == "director"',                                       # RULING_B10B 12: ORGR.work is a director call, so a ticket to another department stops the run by name
            "ORGR.work(dep10, trig10,", "fake_key=key10",
            'assert all((rows10.get(t10["id"]) or {}).get("state") == "verified" for t10 in tk10)']
    assert [n for n in need if n not in blk] == [], [n for n in need if n not in blk]
    assert blk.count("EXE4.engine_tick(") == 4 and blk.find("ORGR.work(dep10") < blk.find('assert all((rows10.get'), "the ticket is taken up, the run follows, then the engine judges"
    assert 'ORGR.work("D6"' not in blk and "desk_late(" not in blk and "REHEARSAL: GREEN" not in blk
    e = blk[blk.find("tkE = OMEM.write("):]                                    # the class E build request: one memo from D8 to D12, then the engine tick; Operations' own run writes the row
    assert '"from_dept": "D8", "to_depts": ["D12"]' in e and '"lever_class": "E"' in e and 'rowE.get("state") == "dry" and rowE.get("dept") == "D12"' in e
    assert e.find("EXE4.engine_tick(store())") < e.find('rowE.get("state") == "dry"'), "the request is judged after the engine ran"


# ------------------------------------------------------------------ T5c: the rehearsal's class B through Strategy's own review (source-reading; the rehearsal itself is never run here)
def test_the_rehearsal_proves_class_b_through_strategys_own_review():
    import re
    blk = _rehearsal_between('print("strategy:", sum(', "appetite_of as app13")
    src = open(os.path.join(ROOT, "tools", "rehearsal.py"), encoding="utf-8").read()
    assert blk.count("CLI8.strategy_round()") == 3, "Strategy's real review runs three times: the real clock, the planted day, the verifying run"
    assert blk.count('assert row8.get("state") == "verified"') == 1
    a = blk[blk.find('assert row8.get("state") == "verified"'):].split("\n")[0]
    assert all(w in a for w in ('"B"', '"D1"', "(D1 review) finished a complete run")), a      # verified, class B, from D1, by a complete D1 run after the change
    assert re.search(r"finally:\s*STR4\.now_utc = real8", blk), "the planted day is restored in a finally"
    assert blk.count('"EPARM{i8:02d}') == 2 and blk.count("EPARM") == 3 and "days=60" in blk      # twelve planted long videos and twelve readings of the channel's past, ids no production writes
    assert blk.find('st.append("Episodes"') < blk.find('st.append("Analytics"') < blk.find("CLI8.strategy_round()") < blk.find("real8 = STR4.now_utc") < blk.find("dec8 = next(") < blk.find("EXE4.engine_tick(st)") < blk.find("row8 = next("), "rows first, then the rounds in the ruled order"
    for bad in ("STR4.decide(", ".decide_trial(", 'ORGR.work("D1"'):
        assert bad not in src, ("Strategy's decision is made by its own rule, never by hand: " + bad)
    assert 'st.rows("Episodes")[-1]' not in src, "the long video's own row is read by its id, not as the last row (twelve planted rows stand after it)"
    assert 'ep10()["status"] == "LIVE"' in src and src.count('next(x for x in st.rows("Episodes") if x.get("episode_id") == epid)') == 2


# ------------------------------------------------------------------ RULING_B10F: the pair's forced long format is cleared for Strategy's rule ARMS (source-reading; the rehearsal itself is never run here)
def test_the_rehearsal_clears_the_pairs_forced_long_format_for_rule_arms():
    """RULING_B10F (the rehearsal TEST row's red at tools/rehearsal.py:340 on f86ae5d): every pair runs with WI_FORMAT set, and strategy.effect then reads
    every FORMAT_SHARE_ value as the cells - at_target holds and rule ARMS never moves. The block clears it for its three rounds and puts it back (V4's finish C22)."""
    blk = _rehearsal_between('print("strategy:", sum(', "appetite_of as app13")
    pop, back = blk.find('wf8 = os.environ.pop("WI_FORMAT", None)'), blk.find('if wf8 is not None: os.environ["WI_FORMAT"] = wf8')
    assert -1 < pop < blk.find("CLI8.strategy_round()"), "WI_FORMAT is cleared before Strategy's first round of the block"
    assert blk.rfind("CLI8.strategy_round()") < back < blk.find("row8 = next("), "WI_FORMAT is put back after the verifying round, for the rest of the pair"


# ------------------------------------------------------------------ T5b: the rehearsal's two long videos after the trial (source-reading; the rehearsal itself is never run here)
def test_the_rehearsal_makes_two_long_videos_after_the_trial():
    blk = _rehearsal_between("CLI5.council_round()", "from whatifs.core import S as _S89")
    src = open(os.path.join(ROOT, "tools", "rehearsal.py"), encoding="utf-8").read()
    assert blk.count("EP.produce(") == 2 and blk.count("EP.produce(slot10a, episode_id=ep10a)") == 1 and blk.count("episode_id=ep10b") == 1, "two long videos, each with its own id, are made after the trial"
    p1, p2 = blk.find("EP.produce("), blk.rfind("EP.produce(")
    assert blk.count("OWNER_NEXT_PREMISE") == 1 and p1 < blk.find("OWNER_NEXT_PREMISE") < p2, "his own topic is set in front of the second production only - the first is about the run's own real Short (RULING_B10D (1))"
    assert blk.count('assert rowc.get("state") == "verified"') == 1
    a = blk[blk.find('assert rowc.get("state") == "verified"'):].split("\n")[0]
    assert "long video(s) made after the change carry arm" in a, a                                  # the verdict is _verify_arm's own words
    assert p2 < blk.find("EXE4.engine_tick(store())", p2) < blk.find("rowc = next(") < blk.find('assert rowc.get("state") == "verified"'), "the trial is read back after both videos and a tick of the engine"
    assert blk.count('FAKE_FAULTS["drive"]') == 2 and blk.find('PUB.FAKE_FAULTS["drive"] = {"download_fail": 1}') < p1 < blk.find('FAKE_FAULTS["drive"]["download_fail"] == 0') < p2, "ONE Drive fault, armed in front of the first video after the trial and met before the second; none in front of his own topic (RULING_B10D (1))"
    assert blk.count('rm10a = OMEM4.find(live=False, type="repair_memo", episode_id=ep10a); assert len(rm10a) == 1 and') == 1, "links 9-10: the repair of the first video after the trial is asserted"
    assert blk.count('("cycle link 8: the Council') == 1, "cycle link 8: the Council's ticket changes a palace item - asserted in the rehearsal"
    assert blk.count('        assert any(str((rows10.get(t10["id"]) or {}).get("target") or "").startswith("palace:") for t10 in tk10), ("cycle link 8: the Council') == 1, "link 8's palace target is an assert, never switched off"      # B10-B202: the pin holds the assert's own text, so `assert True or ...` is red
    f = 'PUB.FAKE_FAULTS["drive"] = {"download_fail": 1}'; assert 1 <= src.count(f) <= 2
    i = src.find(f)
    while i >= 0:                                                                                    # every forced Drive failure is met and asserted before the next production
        q1 = src.find("EP.produce(", i); chk = src.find('["download_fail"] == 0', q1); q2 = src.find("EP.produce(", q1 + 1)
        assert q1 > i and chk > q1 and (q2 < 0 or chk < q2), "a forced Drive failure is not asserted met before the next production"
        i = src.find(f, i + 1)


def test_the_rehearsal_asserts_all_fourteen_before_it_says_green():
    src = open(os.path.join(ROOT, "tools", "rehearsal.py"), encoding="utf-8").read()                # the SOURCE is read; the rehearsal is never run here
    assert src.count("t0_10 = now_utc().strftime(") == 1 and 0 <= src.find("t0_10 = now_utc().strftime(") < src.index('set_setting("OWNER_VERDICT_SINCE"'), "the chain's start is taken once, before the verdict day is set"
    assert 0 <= src.find("res10 = CY10.walk(store(), since=t0_10)") < src.find("assert len(res10) == 14 and not bad10") < src.find("/ 14 links GREEN") < src.find('print("REHEARSAL: GREEN")'), "the fourteen links are read, asserted and counted before the last line"
    assert 0 <= src.find("/ 14 links GREEN") < src.find("assert not red10") < src.find('print("REHEARSAL: GREEN")'), "the first-run check is asserted before the last line"      # RULING_B10D B16 (READER_RD-B10M-B-TG F10)
    assert 'since=""' not in src and src.count("CY10.walk(") == 1, "one reader of the cycle, never an empty since"
    assert src.count('print("REHEARSAL: GREEN")') == 1, "one last line"


# ------------------------------------------------------------------ step 12 (6b first half): the guide checker and the table of what each card asks
from tools import guide_check as GC

def _guide(tmp_path, text, name="g.md"):
    p = tmp_path / name; p.write_text(text, encoding="utf-8", newline="\n"); return str(p)

_GOOD_GUIDE = ("# a guide\n"
               "1. the session | DO: run `cli rehearsal`, read `whatifs/cli.py` | CHECK: the last line -> REHEARSAL: GREEN (the count follows) | IF RED: read the first red line\n"
               "2. YOUR HAND | DO: set `ROOM_MODE` and keep `ANTHROPIC_KEY` secret | CHECK: tab `Settings`, cell `ROOM_MODE` shows 2 or `GREEN` at https://example.com/a/b | IF RED: ask\n"
               "```\n1. a step in a fence with no check and `cli nosuchcmd` -> NEVER PRINTED\n```\n")

def test_the_guides_name_only_what_exists_and_every_step_has_its_check(tmp_path, capsys):
    assert GC.check(_guide(tmp_path, _GOOD_GUIDE)) == []
    bad = {"1. the session | DO: run `cli rehearsal` | IF RED: stop\n": "without CHECK:",                                          # (1) a step without its check
           "2. the session | DO: set `ROOM_MODEE` | CHECK: see it | IF RED: ask\n": "ROOM_MODEE",                             # (2) a renamed cell
           "3. the session | DO: run `cli nosuchcmd` | CHECK: see it | IF RED: ask\n": "cli nosuchcmd",                       # a command cli.main does not have
           "4. the session | DO: read `whatifs/nosuch.py` | CHECK: see it | IF RED: ask\n": "whatifs/nosuch.py",              # a path nobody tracks
           "5. YOUR HAND | DO: open tab `Nosuchtab` | CHECK: see it | IF RED: ask\n": "Nosuchtab",                              # a tab TABS does not hold
           "6. the session | DO: run `cli rehearsal` | CHECK: the last line -> THE ROCKET LEFT (x) | IF RED: ask\n": "THE ROCKET LEFT"}   # (3) a line the code never prints
    for i, (line, word) in enumerate(bad.items()):
        out = GC.check(_guide(tmp_path, "# g\n" + line, f"b{i}.md"))
        assert len(out) == 1 and word in out[0] and out[0].startswith(f"b{i}.md:2: "), (word, out)
    assert GC.main([_guide(tmp_path, _GOOD_GUIDE)]) == 0 and "GUIDE CHECK: GREEN" in capsys.readouterr().out
    assert GC.main([_guide(tmp_path, "# g\n" + "".join(bad), "all.md")]) == 1 and "GUIDE CHECK: RED (6 faults" in capsys.readouterr().out
    out = GC.check(_guide(tmp_path, "# g\n```\n1. the session | DO: x | IF RED: y\n", "open.md"))                       # an unclosed fence switches every check below it off: that is itself a fault
    assert len(out) == 1 and out[0].startswith("open.md:2: ") and "unclosed" in out[0], out
    for g in GC.GUIDES:                                                                                   # the three guides of the package, once they are typed (6c)
        if os.path.exists(os.path.join(ROOT, g)): assert GC.check(os.path.join(ROOT, g)) == [], g

def test_a_line_only_a_docstring_holds_is_not_a_printed_line(tmp_path):
    root = tmp_path / "r"; (root / "whatifs").mkdir(parents=True); (root / "tools").mkdir()
    (root / "whatifs" / "cli.py").write_text("def main():\n    cmd = 'x'\n    return cmd == 'x'\n", encoding="utf-8", newline="\n")
    (root / "whatifs" / "m.py").write_text('"""Prints ROCKET: GREEN when it left."""\n\ndef go():\n    """Also says ROCKET: GREEN."""\n    print("ROCKET: LEFT")\n', encoding="utf-8", newline="\n")
    line = "1. the session | DO: run `cli x` | CHECK: the last line -> {q} | IF RED: ask\n"
    doc = GC.check(_guide(tmp_path, "# g\n" + line.format(q="ROCKET: GREEN"), "doc.md"), root=str(root))
    assert len(doc) == 1 and "ROCKET: GREEN" in doc[0] and "printed by no code" in doc[0], doc                       # only a docstring holds it: a fault
    assert GC.check(_guide(tmp_path, "# g\n" + line.format(q="ROCKET: LEFT"), "print.md"), root=str(root)) == []     # a print holds it: no fault

def test_a_guide_check_with_no_argument_names_each_missing_guide_never_green(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(GC, "ROOT", str(tmp_path)); assert GC.main([]) == 1
    out = capsys.readouterr().out; assert out.count("the guide is missing") == len(GC.GUIDES) and "GUIDE CHECK: RED" in out, out
    assert GC.main([str(tmp_path / "nosuch.md")]) == 1 and "nosuch.md: the guide is missing" in capsys.readouterr().out         # a paper named and not there

def test_the_card_table_has_one_line_a_kind_and_says_what_silence_does(monkeypatch):
    from whatifs import notify as N
    monkeypatch.setattr(N, "NAMES", {"org_stuck": "Stuck", "zz_asks": "Asks", "zz_none": "Silent", "zz_stale": "Stale"})
    for k in ("zz_asks", "zz_none", "zz_stale"): monkeypatch.setitem(N.KINDS, k, (N.CARD, "plan"))
    monkeypatch.setitem(N.DEFAULTS, "zz_stale", lambda row: None)                                         # left in the dict by an earlier run: no feature registers it
    def _silence(row): return None
    _silence.__module__ = "whatifs.zz"                                                                        # a feature's function, as the table reads it
    monkeypatch.setattr(N, "_ensure_handlers", lambda: monkeypatch.setitem(N.DEFAULTS, "zz_asks", _silence))
    rows = []; GD._cards(rows.append)
    assert rows[0].startswith("## 15. What each card asks and what silence does") and rows[1] == "| Card | Kind | Class | Group | If you do not answer |", rows[:2]
    assert rows[3:] == ["| Stuck | org_stuck | card | needs | it waits on your list |",
                        "| Asks | zz_asks | card | plan | what the card itself says will happen |",
                        f"| Silent | zz_none | card | plan | {N.CARD_FALLBACK} |",
                        f"| Stale | zz_stale | card | plan | {N.CARD_FALLBACK} |"], rows[3:]
    monkeypatch.undo()
    doc = GD.render(); sec = doc[doc.index("## 15. What each card asks and what silence does"):]
    assert all(f"| {k} | {N.klass(k)} | {N.group(k)} |" in sec for k in N.NAMES) and sec.count("\n| ") == len(N.NAMES) + 1, "a kind of NAMES has no line"


# ------------------------------------------------------------------ step 12, part b second half: `cli demo`, `cli setup --ask`, the buyer's-name test (REV2 21 (b))
import time
from tools import demo as DM
from whatifs import buyer as BUY, models as MODELS

def _env_without(*names):
    """The environment of this run without any provider key / sheet (every secret name the workflows read), WI_DEMO_CHILD and the names given."""
    from tools.package import SECRET_NAMES
    return {k: v for k, v in os.environ.items() if k not in SECRET_NAMES and k not in names and k != "WI_DEMO_CHILD"}

def _seconds_of(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, timeout=60)
    return float(r.stdout.strip() or 0)

def test_the_demo_refuses_a_run_outside_fake_mode_in_a_way_python_O_cannot_remove(tmp_path, monkeypatch, capsys):
    assert "assert FAKE" not in open(DM.__file__, encoding="utf-8").read()                                         # an assert is removed by python -O: the refusal is a plain exit
    monkeypatch.setattr(core, "FAKE", False)
    with pytest.raises(SystemExit) as e: DM.run(str(tmp_path / "o"))
    assert e.value.code == 1 and "DEMO: RED - the demo runs in fake mode only" in capsys.readouterr().out and not (tmp_path / "o").exists()

def test_the_demo_says_red_and_copies_nothing_when_a_video_was_not_made(tmp_path, monkeypatch, capsys):
    from whatifs import manage as MG, episode as EP, shorts2 as SH
    stale = tmp_path / "stale.mp4"; stale.write_bytes(b"x" * 10)
    monkeypatch.setattr(MG, "setup", lambda: None)
    monkeypatch.setattr(EP, "produce", lambda slot: {"ok": False, "problems": ["contract:joke_density"], "master": str(stale)})
    monkeypatch.setattr(SH, "run", lambda **k: {"ok": True, "path": str(stale)})
    with pytest.raises(SystemExit) as e: DM.run(str(tmp_path / "out"))
    assert e.value.code == 1 and capsys.readouterr().out.strip().splitlines()[-1].startswith("DEMO: RED - the long video was not made: ")
    assert not (tmp_path / "out" / "long_video.mp4").exists()

def test_the_demo_makes_one_long_video_and_one_short_without_any_key(tmp_path):
    # the seams: no key and no sheet reach the demo; the folder is named by --out, else demo
    env = DM.child_env({"FAL_KEY": "k", "SHEET_ID": "s", "ANTHROPIC_KEY": "a", "PATH": "p", "WI_FAKE": "0"}, str(tmp_path))
    assert not [k for k in env if k in ("FAL_KEY", "SHEET_ID", "ANTHROPIC_KEY")] and env["PATH"] == "p", "a provider variable reached the demo"
    assert env["WI_SMALL"] == "1" and env["WI_DEMO_CHILD"] == "1" and env["WI_WORK"] == os.path.join(str(tmp_path), "work")
    assert DM.out_dir([]) == "demo" and DM.out_dir(["--out", "x"]) == "x" and DM.out_dir(["--out"]) == "demo"
    # the child never starts another child and never runs outside fake mode: no WI_FAKE in its environment = a refusal, no video
    r = subprocess.run([sys.executable, "-m", "whatifs.cli", "demo", "--out", str(tmp_path / "refused")], env={**_env_without("WI_FAKE"), "WI_DEMO_CHILD": "1"},
                       cwd=ROOT, capture_output=True, text=True, timeout=200)
    assert r.returncode != 0 and not os.path.exists(tmp_path / "refused" / "long_video.mp4"), ("a demo child ran outside fake mode", r.returncode, r.stdout[-300:])
    # the command itself: no WI_FAKE and a (useless) key in the environment - it sets fake mode itself, makes the two videos, prints the two paths and DEMO: GREEN
    out = tmp_path / "demo"; t0 = time.time()
    r = subprocess.run([sys.executable, "-m", "whatifs.cli", "demo", "--out", str(out)], env={**_env_without("WI_FAKE", "WI_WORK", "WI_SMALL"), "FAL_KEY": "useless-key"},
                       cwd=ROOT, capture_output=True, text=True, timeout=2400)      # THE ONE PR: was 900 s - two whole fake films; a busy machine took it past 15 min (no test depends on machine speed)
    lines = r.stdout.strip().splitlines(); took = time.time() - t0
    assert r.returncode == 0 and lines[-1] == "DEMO: GREEN", (r.returncode, "seconds", round(took), lines[-4:], r.stderr[-300:])
    big, small = out / "long_video.mp4", out / "short.mp4"
    assert lines[-3] == "long video: " + str(big) and lines[-2] == "short: " + str(small), lines[-4:]
    assert _seconds_of(str(big)) > 5 and 5 < _seconds_of(str(small)) < 90 and _seconds_of(str(big)) > _seconds_of(str(small)), "the two files are not one long video and one Short"
    assert sorted(p.name for p in out.iterdir() if p.is_file()) == ["long_video.mp4", "short.mp4"], "the folder holds more than the two videos"

def test_the_offline_writer_keeps_the_tease_it_is_given_and_measures_it_in_f2(setting):
    """RULING_PR1B (the demo's EP202612021313, F2): asked for the mandatory rewrite of a narration that ends on the next-episode tease, the offline writer
    keeps that line last (whatifs/fakes.py _keep_given_tease) so _punch_to_rule measures it and room.py has nothing to put back after the last measured fix
    - the tease put back unmeasured took the long video from 6 punchlines needing 6 to 6 needing 7 (contract:joke_density, a 'must' only in F2)."""
    from whatifs import fakes as FK, formats as FMT, enforce as EN, hooks as HK
    tease, hook = "[DIRECTOR] [callback] Next simulation: You Can Hear The Wi-Fi Now", "Right now you and eight billion people wake up"      # a 9-word line
    given = ["## BEAT 1", "[WITNESS] [tension] YOU wake up. Your pillow floats. What If Every Pillow Floated Away?",
             "[PUNCH] [DIRECTOR] [calm] Right now, you and about eight billion people are doing something ordinary. At hour 1 the tide clock stalls.",
             "[SKEPTIC] But at exactly noon, all of you do it at once.", "[PUNCH] DIRECTOR: That adds up to a number nobody has ever written down for you.",
             "[SKEPTIC] [aside] And somewhere, you still reply 'k' to a long text... [beat] classic.",
             "[JUDGE] [aside] Mm. If you would have survived that, hit like. If you would not, hit like anyway. Sit down.",
             "## BEAT 2", "[PUNCH] [tension] [DIRECTOR] The first ten seconds look harmless to you. By year 1 the reefs go quiet.",
             "[SKEPTIC] Then the water in front of you starts to change colour.", "[pause:short]",
             "[PUNCH] [DIRECTOR] [reveal] By the end of the hour, the coastline you know has moved.", "## BEAT 3", "[tension] [SKEPTIC] And the strangest part is what happens to you.",
             "[PUNCH] DIRECTOR: So you keep both feet on the floor... just in case.", "[DIRECTOR] [calm] The next case is already filed. Subscribe, and your seat on the jury is saved.",
             "[JUDGE] [calm] Send this to the friend who would vote guilty without reading the evidence. Mm. You know the one."]
    ask = lambda lines: ("MANDATORY FIX (RETENTION FIX + INSIDE FIX; keep every label, tag, [PUNCH]/[SEND]/[AWE] marker and fact; change only what fixes these): "
                         "Title: What If Every Pillow Floated Away | the first twenty seconds need a promise\nNARRATION:\n" + "\n".join(lines) + "\nRewrite the full narration.")
    setting("INSIDE_ON", "TRUE")                                  # the shipped voice (the demo's): the stand-in speaks to 'you', its lines are longer than the older tests' (tests/conftest.py OLD_INSIDE)
    with FMT.using("F2"):
        assert FMT.rule("joke_density") == "must"
        # the shape that broke: the answer to this narration WITHOUT its tease, the tease then put back by code unmeasured (room.py after the last fix), is short of the joke rule
        old = HK.apply_to_script(json.loads(FK.fake_reply("writer", ask(given)))["script"] + "\n" + tease, hook)[0]
        assert len(EN.punch_lines(old)) < EN.joke_need(old), "this narration is no longer the shape that broke: " + str((len(EN.punch_lines(old)), EN.joke_need(old)))
        # the fix: given the tease last, the writer keeps it last and measures it
        script = json.loads(FK.fake_reply("writer", ask(given + [tease])))["script"]
        assert script.split("\n")[-1] == tease, script.split("\n")[-3:]
        t = HK.apply_to_script(script, hook)[0]
        assert len(EN.punch_lines(t)) >= EN.joke_need(t), (len(EN.punch_lines(t)), EN.joke_need(t))
        assert EN.biggest_gap_lines(t) <= EN.joke_gap_max(), (EN.biggest_gap_lines(t), EN.joke_gap_max())

def test_code_says_the_next_episode_tease_once_even_when_its_headline_has_no_long_word(setting):
    """RULING_PR1D (tests/test_v12_inside.py, the whole F2 trial without the ladder): room.ensure_tease knew the tease only by the 5-letter
    words of its headline and premise - 'Next simulation: You Can Hear The Wi-Fi Now' has none of 'could', 'every', 'signal' - so after the last measured fix
    code put its OWN line back a second time: the video said its tease twice and 6 punchlines needing 6 became 6 needing 7 (106.0 s). Said once, kept once."""
    from whatifs import room as RM
    setting("NEXT_TEASE_ON", "TRUE")
    t = {"premise": "What if you could hear every Wi-Fi signal?", "headline": "You Can Hear The Wi-Fi Now", "line": "Next simulation: You Can Hear The Wi-Fi Now"}
    line = "[DIRECTOR] [callback] Next simulation: You Can Hear The Wi-Fi Now"
    s1 = RM.ensure_tease({"script": "## BEAT 1\n[DIRECTOR] Hello there."}, t, "EP")
    assert s1["script"].split("\n")[-1] == line, s1                                       # missing: code still appends it (the rule is not thinned)
    assert RM.ensure_tease(s1, t, "EP") == s1, "code put its own tease back a second time"
    s2 = {"script": s1["script"] + "\n[JUDGE] [calm] Mm. Court is adjourned."}             # the writer's sign-off after it: still among the last three lines
    assert RM.ensure_tease(s2, t, "EP") == s2
    s3 = {"script": "## BEAT 1\n" + line + "\n[DIRECTOR] One.\n[DIRECTOR] Two.\n[DIRECTOR] Three."}     # said too early: not among the last three, so appended
    assert RM.ensure_tease(s3, t, "EP")["script"].split("\n")[-1] == line

def test_setup_asks_for_every_buyer_setting_and_names_a_missing_answer(tmp_path, monkeypatch, capsys):
    qs = BUY.questions(); keys = [q["key"] for q in qs]
    assert keys and len(set(keys)) == len(keys) and all(k in core.DEFAULTS for k in keys), "a question names a cell that is not a key of DEFAULTS"
    assert "CHANNEL_NAME" in keys and all(q["ask"].strip().endswith("?") and q["example"].strip() for q in qs), "a question without a plain ask or an example"
    full = {q["key"]: q["example"] for q in qs}; full["CHANNEL_NAME"] = "Other Show"
    # asked one by one: every question is put, in order, and the answers come back as given
    asked = []; said = iter(full[k] for k in keys)
    assert BUY.collect(None, lambda prompt: (asked.append(prompt), next(said))[1]) == full and len(asked) == len(keys) and all(k in a for k, a in zip(keys, asked))
    # a missing answer is NAMED and nothing is written - no default is put in its place; an empty answer, an unknown key and a closed input are named alike
    def refused(answers):
        f = tmp_path / "a.json"; f.write_text(json.dumps(answers), encoding="utf-8")
        with pytest.raises(SystemExit) as e: BUY.run(["--answers", str(f)])
        return str(e.value)
    before = [dict(r) for r in core.store().rows("Settings")]
    miss = {k: v for k, v in full.items() if k != keys[1]}
    msg = refused(miss); assert keys[1] in msg and "Nothing was set" in msg and keys[0] not in msg, msg
    assert core.store().rows("Settings") == before, "a refused setup wrote a setting"
    assert keys[0] in refused({**full, keys[0]: "  "}) and "ZZ_NOT_A_CELL" in refused({**full, "ZZ_NOT_A_CELL": "x"})
    def closed(prompt): raise EOFError
    with pytest.raises(SystemExit) as e: BUY.collect(None, closed)
    assert all(k in str(e.value) for k in keys)
    # the command: the answers file, then manage.setup as today, then one set_setting an answer
    f = tmp_path / "full.json"; f.write_text(json.dumps(full), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["cli", "setup", "--ask", "--answers", str(f)])
    from whatifs import cli as CLI
    CLI.main(); said_out = capsys.readouterr().out.strip().splitlines()
    assert said_out[-1] == f"SETUP ASK: GREEN ({len(keys)} answers set)", said_out[-3:]
    assert {k: core.S(k) for k in keys} == full and len(core.store().rows("Settings")) > len(keys) and core.channel_name() == "Other Show"


def test_the_showrunner_chat_names_the_buyers_channel(setting):
    from whatifs import owner_brief as OB
    setting("CHANNEL_NAME", "Other Show"); told = []
    def tap(task, system, prompt): told.append((task, str(system))); return system
    MODELS.ASK_TAPS.append(tap)
    try: OB._discuss({"idea": "the Moon had rings", "turns": []}, "make it stronger")
    finally: MODELS.ASK_TAPS.remove(tap)
    s = [x for t, x in told if t == "owner_chat_deep"]
    assert s and "'Other Show'" in s[0] and core.CHANNEL_TOKEN not in s[0], s[:1]

def test_an_answers_file_that_is_not_an_object_stops_the_setup_naming_the_file(tmp_path):
    f = tmp_path / "l.json"; f.write_text("[1]", encoding="utf-8")
    with pytest.raises(SystemExit) as e: BUY.collect(str(f))
    assert str(f) in str(e.value) and "JSON object" in str(e.value), str(e.value)


# ------------------------------------------------------------------ step 12, part c: the buyer's five papers and LICENSE.txt
def _read(rel):
    with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as f: return f.read()

def test_the_demo_and_the_package_folders_are_ignored_by_git():
    ign = _read(".gitignore").splitlines(); assert "demo/" in ign and "package_out/" in ign, ign                    # a buyer's unpacked folder has no git to ask: the file itself says so
    if os.path.exists(os.path.join(ROOT, ".git")):                                                                 # the seller's tree: git itself says so
        for p in ("demo/x.json", "package_out/x.zip"): assert subprocess.run(["git", "check-ignore", "-q", p], cwd=ROOT).returncode == 0, p

def test_the_buyers_papers_and_the_licence_stand_and_hold_what_a_buyer_needs():
    # (1) the five papers exist, are required current docs, are plain text of a buyer (no word, price, path or key of the seller), and the licence stands in the root
    for f in NEW_PAPERS:
        assert f in TRU.REQUIRED_DOCS, f
        assert len(_read(f"docs/CURRENT/{f}").splitlines()) >= 8, f
    texts = {f"docs/CURRENT/{f}": _read(f"docs/CURRENT/{f}") for f in NEW_PAPERS}; texts["LICENSE.txt"] = _read("LICENSE.txt")
    assert PK.personal_hits(texts) == [] and PK.secret_hits(texts) == []
    assert not [(p, w) for p, t in texts.items() for w in TRU.PERSONAL + ("cr" + "ore", "item 70", "2" + "0k", "₹", "owner said") if w.lower() in t.lower()]
    assert not [p for p, t in texts.items() if re.search(r"\bRs\.? ?[0-9]", t)], "a price in a buyer's paper"
    # (2) every one of the five names only what exists (the checker of 6b), the three guides are the checker's own list, each step has its four parts
    assert [g for g in GC.GUIDES if not os.path.exists(os.path.join(ROOT, g))] == [] and all(GC.check(os.path.join(ROOT, p)) == [] for p in texts if p.endswith(".md"))
    for g in GC.GUIDES:
        steps = [ln for ln in _read(g).splitlines() if GC.STEP_RE.match(ln)]
        assert steps and all(re.match(r"[0-9]+\. (the session|YOUR HAND) \| DO: [^|]+ \| CHECK: [^|]+ \| IF RED: [^|]+$", ln) for ln in steps), g
    # (3) the licence holds the points the design names: one buyer, own channels, no resale, no warranty, outside services under their terms, no promise of income
    lic = _read("LICENSE.txt")
    for need in ("ONE buyer", "own channels", "No resale, no republication", "No warranty", "own terms", "No promise of income"):
        assert need.lower() in lic.lower(), need
    # (4) BYPRODUCTS gives the count of the baseline and the command, and says a buyer on another subject replaces the seed and the cast
    by = _read("docs/CURRENT/BYPRODUCTS.md"); n, k = sum(TRU.PERSONAL_BASELINE.values()), len(TRU.PERSONAL_BASELINE)
    assert f"{n} hits in {k} files" in by and "truth.PERSONAL_BASELINE" in by and "replaces the seed and the cast" in by, (n, k)
    assert "Palace_Items" in by and core.CHANNEL_TOKEN in by, "BYPRODUCTS lost the stored-token line (RULING_B10C row 5)"
    # (5) DAILY_ROUTINE points at the generated table and does not copy it
    day = _read("docs/CURRENT/DAILY_ROUTINE.md"); head = "What each card asks and what silence does"
    assert head in day and "## 15. " + head in _read("docs/CURRENT/SYSTEM.md") and "| Card | Kind |" not in day and "docs/CURRENT/SYSTEM.md" in day
    # (6) the setup guide says what the code does: the morning message goes to the cell OPERATOR_EMAIL, and the number of questions is the number buyer.json holds
    setup = _read("docs/CURRENT/SETUP_GUIDE.md")
    assert "goes to `OWNER_EMAIL`" not in _read("docs/CURRENT/SETUP_GUIDE.md"), "the guide sends the morning message to the seller's secret; the code sends it to the cell OPERATOR_EMAIL"
    assert "answer its " + "one two three four five six".split()[len(BUY.questions()) - 1] + " questions" in setup, "the guide's number of questions is not buyer.json's"


def test_a_buyers_channel_never_shows_the_sellers_name(tmp_path, monkeypatch):
    """REV2 21 (b) and RULING_B10A J2: CHANNEL_NAME = Other Show, the demo's path on a Sheet with the cells as shipped, on a PACKED seed: no text handed to a writer
    (the prompts, the palace's lines, the frozen canary tasks) and no row, title, description, caption or message of the run holds the seller's channel name or
    CHANNEL_TOKEN; the buyer's name DOES reach a prompt (the control: without it the test could pass for nothing). The packer rewrites only the packed copy: his own seed
    files are byte-equal before and after."""
    import hashlib
    from whatifs import drift
    from whatifs.org import palace
    seed = palace.SEED_DIR; names = [w.lower() for w in TRU.PERSONAL]
    def sums(): return {f: hashlib.sha256(open(os.path.join(seed, f), "rb").read()).hexdigest() for f in sorted(os.listdir(seed))}
    before = sums()
    # (i) the packed copy of every seed file: no name of PERSONAL in any case, the token where the name was
    packed = tmp_path / "packed_seed"; packed.mkdir()
    for f in sorted(os.listdir(seed)):
        if not f.endswith(".json"): continue
        raw = open(os.path.join(seed, f), "rb").read(); out = PK.seed_rewrite(raw)
        (packed / f).write_bytes(out)
        assert not [w for w in names if w in out.decode("utf-8").lower()], ("a packed seed file still holds the seller's channel name", f)
        if f in ("owner.json", "golden.json"): assert not any(w in raw.decode("utf-8").lower() for w in names) and core.CHANNEL_TOKEN in raw.decode("utf-8") and core.CHANNEL_TOKEN in out.decode("utf-8"), f      # B19 (25 Dec 2026): the token stands in the repo itself
    assert core.CHANNEL_TOKEN in (packed / "owner.json").read_text(encoding="utf-8")
    pk = PK.packed_files(strict=False)                                                             # a whole pack of his tree reads and rewrites nothing of it
    txt = {p: b for p, b in pk.items() if p.startswith(PK.SEED_DIR) and not p.endswith(".json")}   # RULING_B10C row 6: the packer rewrites only .json - a .txt seed file goes out as it is
    assert any(p.endswith("everyday.txt") for p in txt), sorted(txt)
    for p, b in sorted(txt.items()): assert not [w for w in names if w in b.decode("utf-8", errors="replace").lower()], ("a packed non-json seed file holds the seller's channel name", p)
    assert sums() == before, "the packer changed his own seed files"
    monkeypatch.setattr(palace, "SEED_DIR", str(packed)); monkeypatch.setattr(drift, "GOLDEN", str(packed / "golden.json"))
    # (ii) the buyer's Sheet: the cells as shipped, then his channel's name
    monkeypatch.setattr(core, "_store", core._store); monkeypatch.setattr(core, "_settings_cache", None)                # put back what the older tests left
    core._store = core.LocalStore(str(tmp_path / "buyer_sheet.json")); core._store.ensure_tabs(); core._settings_cache = None
    core.set_setting("CHANNEL_NAME", "Other Show")
    told = []
    def tap(task, system, prompt): told.append(str(system) + "\n" + str(prompt)); return system
    MODELS.ASK_TAPS.append(tap)
    try: res = DM.run(str(tmp_path / "demo"))
    finally: MODELS.ASK_TAPS.remove(tap)
    # (iii) every prompt, every row of every tab (Settings and Palace_Items included) and the text files of the two videos
    st = core.store(); bad = names + [core.CHANNEL_TOKEN.lower()]
    assert [r["key"] for r in st.rows("Settings") if str(r.get("value")) == core.CHANNEL_TOKEN] == ["IG_AUDIO_NAME"], "RULING_B10E (1): the one Settings cell shipped as the bare token is IG_AUDIO_NAME - a template its one reader resolves at the send"
    shown = [(tab, str(v)) for tab in core.TABS for row in st.rows(tab) for v in row.values()]               # (tab, text)
    for d in {os.path.dirname(p) for p in (res.get("work_long"), res.get("work_short")) if p}:
        shown += [("file", open(os.path.join(d, f), encoding="utf-8", errors="replace").read()) for f in os.listdir(d) if f.endswith((".json", ".txt", ".md", ".srt", ".vtt", ".ass"))]
    assert len(told) > 20, len(told)
    leaks = [(i, w) for i, p in enumerate(told) for w in bad if w in p.lower()] + [(tab, w) for tab, s in shown for w in bad if w in s.lower() and not (tab == "Palace_Items" and w == core.CHANNEL_TOKEN.lower()) and not (tab == "Settings" and s == core.CHANNEL_TOKEN)]
    # NEEDS RULING (T-B10-AJ2): a founded palace row KEEPS the token (title/summary of the owner.concept rows): the palace puts the name in when it hands a line to a writer. The name is checked in every row; the token only outside Palace_Items.
    assert not leaks, ("the seller's channel name or the token reached a writer or a viewer-facing text", leaks[:6])
    # (iii-b) RULING_B10C row 5: every Palace_Items row that keeps the token reads, as the palace hands it to a writer, with the buyer's channel name: neither the token nor a name of the seller
    now = core.now_utc(); founded = [r for r in palace.rows(core.store()) if core.CHANNEL_TOKEN in (str(r["title"]) + " " + str(r["summary"]))]
    handed = [(r["id"], core.channel_text(palace._line(r, now)).lower()) for r in founded]
    assert handed, "no Palace_Items row keeps the token: the stored token the ruling keeps is not there"
    assert not [(i, w) for i, s in handed for w in bad if w in s], ("a palace line handed to a writer still holds the token or the seller's channel name", [i for i, _ in handed][:6])
    assert any("other show" in s for _, s in handed), "no founded palace line reads with the buyer's channel name"
    # (iv) the positive control: the buyer's name is in a prompt (the owner.concept line of the palace)
    assert any("other show" in p.lower() for p in told), "the buyer's name was not used anywhere: the test would pass for nothing"
    # (v) the frozen canary tasks of every role: his name nowhere, the buyer's name somewhere
    gold = json.load(open(str(packed / "golden.json"), encoding="utf-8")); seen = []
    for role in gold:
        for t in drift.golden(role):
            s = json.dumps(t, ensure_ascii=False).lower(); seen.append(s)
            assert not [w for w in bad if w in s], ("a frozen canary task holds the seller's channel name or the token", role)
    assert seen and any("other show" in s for s in seen), "no canary task names the buyer's channel"
    assert sums() == before, "the run changed his own seed files"


# ------------------------------------------------------------------ RULING_B10D D9-D12 (fix job Db)
def test_the_room_value_decision_is_filed_under_the_ledger_not_under_a_list_that_no_longer_holds_it():
    """RULING_B10D D9: his BUILD decision owner.room_value_test stays, but B10 removed its four cells and its tab, so it is no longer 'applied in' truth.py:UNREAD_SETTINGS;
    the ledger names it as NOT BUILT, OPEN (section F) so that it is neither lost nor shown as built."""
    seed = json.load(open(os.path.join(ROOT, "whatifs", "org", "seed", "owner.json"), encoding="utf-8"))
    item = next(i for i in seed["items"] if i["key"] == "owner.room_value_test")
    assert "whatifs/truth.py:UNREAD_SETTINGS" not in item["applied_in"] and item["applied_in"] == ["docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md"], item["applied_in"]
    led = open(os.path.join(ROOT, "docs", "CURRENT", "OWNER_REQUIREMENTS_LEDGER.md"), encoding="utf-8").read()
    f_start, g_start = led.index("## F. WHAT IS DELIBERATELY NOT BUILT"), led.index("## G. OWNER ACTIONS STILL PENDING")
    row = [l for l in led[f_start:g_start].splitlines() if "owner.room_value_test" in l]
    assert len(row) == 1 and "NOT BUILT, OPEN" in row[0] and "room value test" in row[0] and "his BUILD decision" in row[0], row

def test_no_viewer_or_writer_text_names_the_sellers_brand(setting):
    """RULING_B10D (6): 'Reality Engine' is the product's name (truth.py 49) - never a name a buyer's viewer sees or his writer is told."""
    from whatifs import specials as SP, formats as FMT, craft as CR
    for m in (SP, FMT, CR): assert "Reality Engine" not in open(m.__file__, encoding="utf-8").read(), m.__name__
    assert core.DEFAULTS["IG_AUDIO_NAME"][0] == core.CHANNEL_TOKEN
    assert sorted(k for k, v in core.DEFAULTS.items() if core.CHANNEL_TOKEN in str(v[0])) == ["IG_AUDIO_NAME"]      # RULING_B10E (1): the one cell shipped as the token
    reads = [ln for dp, _, fs in os.walk(os.path.dirname(core.__file__)) for f in fs if f.endswith(".py") for ln in open(os.path.join(dp, f), encoding="utf-8").read().splitlines() if 'S("IG_AUDIO_NAME"' in ln]
    assert len(reads) == 1 and 'channel_text(str(S("IG_AUDIO_NAME")' in reads[0], reads      # its one reader (release.py) puts the buyer's name in at every send
    setting("CHANNEL_NAME", "Other Show")                                                    # beyond the ruling: the name is put in where the text is USED (the module data keeps the token)
    assert core.CHANNEL_TOKEN in FMT.SHORT_HOUSE and core.CHANNEL_TOKEN in CR.INTAKE_PROMPT
    brief = FMT.short_brief(next(iter(FMT.SHORT_BRIEF)))
    assert "for the channel Other Show:" in brief and core.CHANNEL_TOKEN not in brief, brief[:200]
    told = []
    CR.intake_technique({"id": "x1", "title": "t"}, ask_fn=lambda role, system, user, **k: told.append(system) or {}, episode="T")
    assert told and "head of craft for Other Show, a channel of drawn what-if stories" in told[0] and core.CHANNEL_TOKEN not in told[0], told

def test_an_empty_channel_name_falls_back_loudly_once(monkeypatch, setting):
    """RULING_B10D D12 (C-SF F6): an empty CHANNEL_NAME cell is no silent fallback - the shipped default name is used and the owner is told once per process."""
    monkeypatch.setattr(core, "_CHANNEL_WARNED", [], raising=False); core.flush_log()
    def warns(): core.flush_log(); return [r for r in core.store().rows("Run_Log") if str(r.get("message", "")).startswith("CHANNEL_NAME is empty")]
    setting("CHANNEL_NAME", "")
    assert core.channel_name() == core.DEFAULTS["CHANNEL_NAME"][0] and core.channel_name() == core.DEFAULTS["CHANNEL_NAME"][0]     # asked twice
    w = warns(); assert len(w) == 1 and w[0]["level"] == "WARN" and "tab Settings" in w[0]["message"] and "default name" in w[0]["message"], w
    setting("CHANNEL_NAME", "Other Show"); assert core.channel_name() == "Other Show" and len(warns()) == 1                         # a name that is set says nothing


def test_the_rehearsal_lifts_the_similarity_line_only_for_the_two_long_videos_after_the_trial():
    """RULING_B10G: the offline writer has ONE long text, so the long videos after the trial are ~81% like the first (B10P red: contract:originality).
    The rehearsal names SCRIPT_SIMILARITY_MAX = 1 for those two only (RULING_V4bFS, as tools/sweep.py:342), puts the real line back at once and
    proves the guard RAN for both (a fingerprint and a PASS of check originality)."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "tools" / "rehearsal.py").read_text(encoding="utf-8")
    lift, back = 'set_setting("SCRIPT_SIMILARITY_MAX", "1")', 'set_setting("SCRIPT_SIMILARITY_MAX", sim10)'
    assert src.count(lift) == 1 and src.count(back) == 1, "the line is lifted once and put back once"
    assert src.index(lift) < src.index("r10a = EP.produce(") < src.index("r10b = EP.produce(") < src.index(back) < src.index("RULING_B10G: the originality guard did not run")


def test_check_originality_holds_a_near_copy_at_its_real_line_and_a_guard_that_did_not_run(setting):
    """RULING_B10G: the rehearsal's named line never reaches the check itself - at the shipped line an 81% script is held, and under ANY line a
    script whose guard never ran is held."""
    from whatifs import contract as CT
    setting("SCRIPT_SIMILARITY_MAX", "0.35")
    assert CT.p_similarity({"d": {"script_similarity": 0.81}}) == (CT.FAIL, "81% similar to an earlier script")
    assert CT.p_similarity({"d": {"script_similarity": 0.30}})[0] == CT.PASS
    assert CT.p_similarity({"d": {}}) == (CT.FAIL, "the similarity guard did not run")
    setting("SCRIPT_SIMILARITY_MAX", "1")
    assert CT.p_similarity({"d": {}}) == (CT.FAIL, "the similarity guard did not run")


def test_the_rehearsal_lifts_the_impact_variety_line_only_for_the_two_long_videos_after_the_trial():
    """RULING_B10I: the offline writer has ONE long text, so a long video after the trial has the same 10-s event pattern as the one before it
    (B10R red: contract:impact_map 'V9: 1.00 similar to a recent episode (max 0.97)'). The rehearsal names IMPACT_VARIETY_MAX = 1.01 for those
    two only (p_impact holds at sim >= the line and a cosine reaches 1.0, so the named line sits ABOVE 1), as SCRIPT_SIMILARITY_MAX (RULING_B10G),
    puts the real line back at once and proves the check RAN and PASSED for both (an Impact_Maps row and a PASS of check impact_map)."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "tools" / "rehearsal.py").read_text(encoding="utf-8")
    lift, back = 'set_setting("IMPACT_VARIETY_MAX", "1.01")', 'set_setting("IMPACT_VARIETY_MAX", imp10)'
    assert src.count(lift) == 1 and src.count(back) == 1 and src.count('set_setting("IMPACT_VARIETY_MAX"') == 2, "the line is lifted once and put back once"
    assert src.index(lift) < src.index("r10a = EP.produce(") < src.index("r10b = EP.produce(") < src.index(back) < src.index("RULING_B10I: the Impact Map check did not run")


def test_the_rehearsal_owes_the_next_draft_the_newest_aired_case_not_the_trials():
    """RULING_B10J: B10 K8d-2 airs two long videos (ep10a, ep10b) after the trial episode ep12, so the next draft's continuity debt is the NEWEST aired case
    (canon.must_cite: ONE id) - the B6a assert that named ep12's case was red on B10R F2/S2 (['PI-AE24E88B35'] = ep10b's case). The rehearsal derives the
    newest from the three cases of its run itself, asserts exactly that one id, and checks the callback of THAT id."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "tools" / "rehearsal.py").read_text(encoding="utf-8")
    assert 'ld6.get("must") == [rec6["id"]]' not in src, "the debt is pinned to the trial's case by name"
    new, cite = 'len(ld6.get("must") or []) == 1 and ld6["must"][0] in due6', 'if c.get("id") == ld6["must"][0]), "")'
    assert src.count("for x6 in (ep12, ep10a, ep10b)") == 1 and src.count(new) == 1 and src.count(cite) == 1, "the debt is not derived from the three aired cases"
    assert src.index("r10b = EP.produce(") < src.index("for x6 in (ep12, ep10a, ep10b)") < src.index(new) < src.index(cite) < src.index("the callback to the newest aired case is not in the next draft's script")


def test_the_continuity_debt_is_the_newest_aired_case_of_two(setting):
    """RULING_B10J: with two cases on air the writer's debt is ONE id, the one that went on air LAST (canon.must_cite / newest_case) - the rule the
    rehearsal now asserts; a newest case left out of the playbook gives no debt, never the older one instead."""
    import datetime as dt
    from whatifs.org import canon as CANON, palace as PAL
    setting("CANON_CALLBACK_ON", "TRUE")
    st = core.store(); t1 = core.now_utc() - dt.timedelta(hours=2); t2 = t1 + dt.timedelta(minutes=30)
    room = lambda p: {"spine": {"premise": p, "headline": p[:40]}, "script": {"script": "[DIRECTOR] " + p}}
    a = CANON.record("EP202601010101", room("What if every pillow floated away at night?"), st=st, now=t1)
    b = CANON.record("EP202601010102", room("What if the moon forgot to rise for one night?"), st=st, now=t1)
    assert a and b and a != b
    assert CANON.on_air("EP202601010101", "VIDA", st=st, now=t1) and CANON.on_air("EP202601010102", "VIDB", st=st, now=t2)
    rs = PAL.rows(st)
    assert CANON.newest_case(rs)["id"] == b and CANON.must_cite("D4", [a, b], rs) == [b]
    assert CANON.must_cite("D4", [a], rs) == []


def test_check_impact_map_holds_a_near_copy_at_its_real_line(setting):
    """RULING_B10I: the rehearsal's named line never reaches the check itself - at the shipped 0.97 a video whose 10-s event pattern is a copy
    of a recent episode's is held (V9); only a line above every cosine lets it through."""
    from whatifs import contract as CT, enforce as EN
    units = [{"start": 0.3, "end": 2.0, "text": "Would you open the door?", "speaker": "DIRECTOR", "punch": True},
             {"start": 12.0, "end": 14.0, "text": "Exhibit one: the door.", "speaker": "SKEPTIC"},
             {"start": 21.0, "end": 23.0, "text": "It opens.", "speaker": "DIRECTOR", "punch": True}]
    core.store().append("Impact_Maps", [{"ts": core.iso(), "episode_id": "EPOLD", "signature": json.dumps(EN.signature(units, 23.0)), "summary": "{}"}])
    setting("IMPACT_VARIETY_MAX", "0.97")
    st, ev = CT.p_impact({"units": [dict(u) for u in units], "shots": [], "ep": "EPNEW"})
    assert st == CT.FAIL and "V9: 1.00 similar to a recent episode (max 0.97)" in ev, (st, ev)
    setting("IMPACT_VARIETY_MAX", "1.01")
    st, ev = CT.p_impact({"units": [dict(u) for u in units], "shots": [], "ep": "EPNEW"})
    assert "V9:" not in ev, (st, ev)


def test_the_rehearsal_lifts_the_joke_line_only_for_the_two_long_videos_after_the_trial():
    """RULING_B10K: the offline writer (whatifs/fakes.py _punch_to_rule) counts ONE opening line of SHORT_HOOK_WORDS_MAX words, but a long video about
    a Short whose hook has no question and no 'you' opens on TWO (the lab's line, then the Short's: hooks.run_hooks), so ep10a of B10S F2/S2 had 6
    punchlines where its script needed 7 (contract:joke_density, a 'must' only in F2). The rehearsal names JOKE_EVERY_SEC_LONG = 20 for those two
    only, as SCRIPT_SIMILARITY_MAX (RULING_B10G) and IMPACT_VARIETY_MAX (RULING_B10I), puts the real line back at once and proves the check RAN
    for both and PASSED where the format holds it."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "tools" / "rehearsal.py").read_text(encoding="utf-8")
    lift, back = 'set_setting("JOKE_EVERY_SEC_LONG", "20")', 'set_setting("JOKE_EVERY_SEC_LONG", jk10)'
    assert src.count(lift) == 1 and src.count(back) == 1 and src.count('set_setting("JOKE_EVERY_SEC_LONG"') == 2, "the line is lifted once and put back once"
    assert src.index(lift) < src.index("r10a = EP.produce(") < src.index("r10b = EP.produce(") < src.index(back) < src.index("RULING_B10K: the joke rule did not run")


def test_check_joke_density_holds_six_punchlines_that_need_seven_at_its_real_line(setting):
    """RULING_B10K: the rehearsal's named line never reaches the check itself - at the shipped 15 s a 112-s script (280 words at 150 a minute)
    with six [PUNCH] lines needs seven and is held, as ep10a of B10S F2/S2 was; only the rehearsal's 20 s lets it through."""
    from whatifs import contract as CT
    setting("WPM_ESTIMATE", "150")
    text = "\n".join(("[PUNCH] " if i in (1, 3, 5, 7, 9, 11) else "") + "[DIRECTOR] " + " ".join(["word"] * 20) for i in range(14))
    ctx = {"room": {"script": {"script": text}}}
    setting("JOKE_EVERY_SEC_LONG", "15")
    st, ev = CT.p_joke_density(ctx)
    assert st == CT.FAIL and "6 punchlines (need 7)" in ev, (st, ev)
    setting("JOKE_EVERY_SEC_LONG", "20")
    st, ev = CT.p_joke_density(ctx)
    assert st == CT.PASS and "6 punchlines (need 5)" in ev, (st, ev)


@pytest.mark.parametrize("real", [
    {"id": "SHB202612020521", "engaged": "1531", "watched": "78.0", "subs": "2", "shares": "10"},       # B10Q F1/S1: the month took it at rank sum 19 (reh_F1_S1.log 104)
    {"id": "SH202612020521", "engaged": "1844", "watched": "73.0", "subs": "1", "shares": "14"}])       # the other real Short of that run (reh_F1_S1.log 93)
def test_the_rehearsal_month_never_takes_the_runs_own_real_short(real):
    """RULING_B10H (B10Q red at rehearsal 486): the month's twelve planted Shorts read above every real candidate on all four measures the promote rule
    ranks, so its four promotions (rehearsal 316-319, by ladder.rank itself) never take the run's own real Short; after the month, the slow-clock reading
    the K8b block plants (rehearsal 487-488) ranks that Short first - the first long video after the trial is about it (RULING_B10D (1))."""
    import datetime as dt
    from tools import rehearsal as RH
    from whatifs import ladder as LAD
    real = dict(real, topic="the run's own real Short", state="READ", evidence="measured", posted="2026-11-27T05:21:00Z", views="4000", days="3")
    month = RH.month_shorts("EP202612020521", dt.datetime(2026, 11, 23, 5, 21, tzinfo=dt.timezone.utc), [real])
    assert len(month) == 12 and len({m["id"] for m in month}) == len({m["topic"] for m in month}) == 12
    assert all(m["state"] == "READ" and m["evidence"] == "measured" and not m.get("format") for m in month), "a planted Short is not a measured candidate, or carries a format the CEO's arm rules would count"
    mr = LAD.measures(real)
    for k in LAD.MEASURES:
        assert all(LAD.measures(m)[k] > mr[k] for m in month), ("a planted Short of the month reads at or below the run's own real Short", k)
    pool = [real] + month; taken = []
    for _ in range(4):
        klass, order = LAD.rank([r for r in pool if r["id"] not in taken], min_engaged=30)
        assert klass == "measured"; taken.append(order[0][0]["id"])
    assert real["id"] not in taken and len(set(taken)) == 4, ("the month took the run's own real Short", taken)
    left = [r for r in month if r["id"] not in taken]
    top = max([1000] + [int(float(r["engaged"])) for r in left + [real]])
    read = dict(real, engaged=str(10 * top), watched="99.0", subs=str(10 * top), shares=str(10 * top))
    klass, order = LAD.rank(left + [read], min_engaged=30)
    assert klass == "measured" and order[0][0]["id"] == real["id"], ("after the month the run's own real Short is not ranked first by its reading", order[0][1])
    src = open(os.path.join(ROOT, "tools", "rehearsal.py"), encoding="utf-8").read()
    call = 'LAD12.read(t4); st.append("Ladder", month_shorts(epid, b4, LAD12.candidates()))'
    assert src.count(call) == 1 and src.find(call) < src.find("prom4 = []") and "400 + 37 * i4" not in src, "the rehearsal's month is not planted from the run's own candidates"
