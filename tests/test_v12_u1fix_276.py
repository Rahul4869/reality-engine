"""U1 fix 276 (02 item 101, "I have only 16 GB"): tools/mem_probe.py measures the memory of a run - the WHOLE process tree every 2 s and the machine's
available memory - ends when the process ends, writes MEM_<label>.json, prints one line with THE RULE, and returns the command's own exit code."""
import json, os, subprocess, sys, time
from tools import mem_probe as MP

KEYS = {"peak_tree_mb", "peak_one_process_mb", "processes_at_peak", "min_available_mb", "samples", "seconds"}
GRAND = "import time; b = bytes([1]) * (200 * 1024 * 1024); time.sleep(3)"          # a GRANDCHILD holding 200 MB (every page written) for 3 s


def _child(code, mark):
    """A child that starts the grandchild, waits for it, writes when it ends (time.monotonic: one clock for every process) and exits with `code`."""
    return [sys.executable, "-c", f"import subprocess, sys, time; subprocess.call([sys.executable, '-c', {GRAND!r}]); "
                                  f"open({mark!r}, 'w').write(repr(time.monotonic())); sys.exit({code})"]


def test_the_whole_tree_is_measured_and_the_tool_returns_the_commands_own_exit_code_when_it_ends(tmp_path, capsys):
    for code in (0, 3):
        mark = str(tmp_path / f"end{code}")
        rc = MP.main(["--label", f"t{code}", "--out", str(tmp_path), "--", *_child(code, mark)]); back = time.monotonic()
        assert rc == code, (rc, code)
        assert back - float(open(mark).read()) < 5, back - float(open(mark).read())                      # within 5 s of the child's end
        j = json.load(open(tmp_path / f"MEM_t{code}.json", encoding="utf-8"))
        assert set(j) == KEYS and 200 <= j["peak_tree_mb"] < 600 and j["processes_at_peak"] >= 2 and j["samples"] >= 2, j
        assert j["peak_one_process_mb"] >= 200 and j["min_available_mb"] > 0, j
        line = capsys.readouterr().out.strip().splitlines()
        assert len(line) == 1 and line[0].startswith(f"mem_probe t{code}: peak tree ") and line[0].endswith(f"exit code {code}"), line


def test_a_process_born_before_its_parent_is_not_in_the_tree(monkeypatch):
    """RUL-MU2t: Windows keeps a dead parent's pid in its orphans; a new process that reuses that pid must not take them in (the whole-suite run 2
    counted 82 processes and 1,178 MB for a 200 MB grandchild under 6 pytest workers). A child counts only when it was born no earlier than its parent."""
    parents = {10: 1, 11: 10, 12: 11, 20: 10, 21: 20, 30: 11}          # 20 and 30 name a reused pid: both were born before 10 / 11
    born = {1: 5, 10: 100, 11: 110, 12: 110, 20: 50, 21: 60, 30: 105}  # 12 has its parent's very time (one clock step): it counts
    monkeypatch.setattr(MP, "_parents", lambda: parents); monkeypatch.setattr(MP, "_born", born.get)
    assert sorted(MP.tree(10)) == [10, 11, 12] and sorted(MP.tree(20)) == [20, 21]        # an orphan's own child, born after it, still counts
    monkeypatch.setattr(MP, "_born", lambda pid: None if pid == 11 else born[pid])
    # RUL-MU2u (was [10], "never joins the tree"): a birth that cannot be read takes its parent's (11 -> 100), so the live children under it still
    # count - 12, and also 30 (105), which 11's own 110 would drop: the probe errs toward too much (DOES NOT FIT), never toward too little.
    assert sorted(MP.tree(10)) == [10, 11, 12, 30]
    monkeypatch.setattr(MP, "_born", lambda pid: None if pid == 10 else born[pid])      # RUL-MU2u (TG F2): an unreadable ROOT takes 0 -
    assert sorted(MP.tree(10)) == [10, 11, 12, 20, 21]     # every child it names counts, deeper births still filter (30 out); never a TypeError


def test_the_real_birth_reading_puts_a_parent_before_its_child():
    """RUL-MU2u (CR-MU2t F1, both readers' F1): the REAL _born, not a stand-in. tree() is only as good as it: a constant birth, or the wrong FILETIME
    (the exit time reads 0 while a process runs), lets every reused pid back in with every other test green. Linux needs no birth: 0 for every pid."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(2)"])
    try:
        me, kid = MP._born(os.getpid()), MP._born(p.pid)        # Popen holds p's handle, so its birth stays readable even if it has already ended
        if os.name == "nt":
            assert me is not None and kid is not None and 0 < kid - me < 10**7 * 86400 * 7, (me, kid)  # 100 ns units: this process first, its child after, within a week
            assert me > 116444736000000000 and MP._born(0) is None, me                                  # the whole 64-bit FILETIME (after 1970); pid 0 is never opened
        else:
            assert me == kid == 0, (me, kid)
    finally: p.wait()


def test_reading_a_birth_closes_its_handle(monkeypatch):
    """RUL-MU2u (TG F3): _born opens one handle per process per sample (about 1,500 samples in a 52-minute block pre-check); each one is closed."""
    if os.name != "nt": return                                                   # Linux opens no handle
    real, shut = MP._k32.CloseHandle, []
    monkeypatch.setattr(MP._k32, "CloseHandle", lambda h: shut.append(h) or real(h))
    assert MP._born(os.getpid()) and len(shut) == 1 and shut[0], shut


def test_with_the_budget_at_100_mb_the_printed_rule_is_does_not_fit(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(MP, "BUDGET_MB", 100)
    assert MP.main(["--label", "small", "--out", str(tmp_path), "--", *_child(0, str(tmp_path / "e"))]) == 0
    assert ": DOES NOT FIT (the rule: the tree <= 100 MB and available >= 1,500 MB)" in capsys.readouterr().out
    monkeypatch.undo()
    assert (MP.BUDGET_MB, MP.FLOOR_MB) == (10000, 1500)
    assert MP.rule(10000, 1500) == "FITS" and MP.rule(10001, 1500) == "DOES NOT FIT" and MP.rule(500, 1499) == "DOES NOT FIT"


def test_a_running_process_is_watched_by_its_pid_until_it_ends(tmp_path):
    p = subprocess.Popen(_child(3, str(tmp_path / "e")))
    rc = MP.main(["--pid", str(p.pid), "--label", "bypid", "--out", str(tmp_path)]); p.wait()
    j = json.load(open(tmp_path / "MEM_bypid.json", encoding="utf-8"))
    assert 200 <= j["peak_tree_mb"] < 600 and j["processes_at_peak"] >= 2, j
    assert rc == (3 if os.name == "nt" else 0), rc                                                      # Linux gives no exit code of a process the tool did not start


def test_a_failed_sample_or_an_unwritable_json_never_changes_the_exit_code(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(MP, "sample", lambda root: 1 / 0)
    blocked = tmp_path / "a_file"; blocked.write_text("x")
    assert MP.main(["--label", "x", "--out", str(blocked), "--", sys.executable, "-c", "import sys; sys.exit(5)"]) == 5
    err = capsys.readouterr().err
    assert "a sample failed (ZeroDivisionError)" in err and "the json was not written" in err, err


def test_the_json_goes_to_the_notes_folder_beside_the_repo_by_default():
    root = os.path.dirname(os.path.dirname(os.path.abspath(MP.__file__)))
    assert MP.NOTES == os.path.join(os.path.dirname(root), "NOTES") and MP.SAMPLE_S == 2.0
