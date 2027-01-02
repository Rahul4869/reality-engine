"""The unit suite in parallel parts (tests/_shard.py, tests/conftest.py, .github/workflows/checks.yml job guard_and_rehearsal). As ONE process it
reached 55% in 4 hours on GitHub's 2-core machine for private code, so the Checks job runs it as N parts, one machine each. Proven here: the
parts are a partition (every test in exactly one part), a malformed RE_SHARD stops the run, the workflow's matrix and its divisor are the same
N (a part can never be silently missing), the unit step's command is unchanged, and with RE_SHARD unset nothing is deselected. And, found by
the first six-part run: every test starts with an empty log buffer, so no test's line lands in another test's Run_Log."""
import copy, os
import pytest
import yaml
import tests.conftest as C
from tests import _shard as SH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDS = [f"tests/test_made_up_{k % 37}.py::test_case_{k}" + ("[a-b]" if k % 5 == 0 else "") for k in range(500)]


def _guard_job():
    return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "checks.yml"), encoding="utf-8"))["jobs"]["guard_and_rehearsal"]


def _matrix_problems(job):
    """Every way the job's parts can miss or repeat a test; [] = the matrix runs parts 1..N and each leg reads 'its part of N' with the same N."""
    st = job.get("strategy") or {}; mx = st.get("matrix") or {}; parts = mx.get("shard"); env = (job.get("env") or {}).get("RE_SHARD")
    bad = []
    if st.get("fail-fast") is not False: bad.append(f"strategy.fail-fast is {st.get('fail-fast')!r}, not false: one red part would cancel the others")
    if set(mx) != {"shard"}: bad.append(f"the matrix has the keys {sorted(mx)}, not only shard: legs would repeat or drop parts")
    if not isinstance(parts, list) or not parts or sorted(parts) != list(range(1, len(parts) + 1)): bad.append(f"matrix.shard is {parts!r}, not each of 1..N once")      # in any order: the longest part starts first (1 Jan 2027)
    elif env != "${{ matrix.shard }}/%d" % len(parts): bad.append(f"env RE_SHARD is {env!r}, not '${{{{ matrix.shard }}}}/{len(parts)}': the divisor differs from the matrix")
    elif len(parts) > SH.MAX_PARTS: bad.append(f"{len(parts)} parts, more than {SH.MAX_PARTS}")
    bad += [f"step {s.get('name') or s.get('run') or s.get('uses')!r} sets its own RE_SHARD" for s in job.get("steps") or [] if "RE_SHARD" in (s.get("env") or {})]
    return bad


class _Item:
    def __init__(self, nodeid): self.nodeid = nodeid


class _Config:
    def __init__(self):
        self.deselected = []; outer = self
        class _Hook:
            def pytest_deselected(self, items): outer.deselected.append(list(items))
        self.hook = _Hook()


def test_the_parts_are_a_partition_every_test_in_exactly_one():
    for n in (1, 2, 6):
        for x in IDS: assert sum(SH.in_shard(x, i, n) for i in range(1, n + 1)) == 1, (x, n)
        sizes = [sum(SH.in_shard(x, i, n) for x in IDS) for i in range(1, n + 1)]
        assert sum(sizes) == len(IDS) and min(sizes) > 0, sizes                                   # no part is empty on a real-sized list
    real = "tests/test_af_L7d.py::test_no_job_that_runs_the_pull_requests_tests_holds_a_secret_and_the_mail_runs_from_main"
    assert [i for i in range(1, 7) if SH.in_shard(real, i, 6)] == [6] and SH.in_shard("abc", 1, 6)      # crc32 (of 'abc': 0x352441C2), never Python's
                                                                                                        # seeded hash(): the same part on every machine


def test_the_slow_tests_are_dealt_by_their_seconds_and_no_part_is_over_45_minutes():
    """2 Jan 2027: 18 parts by a hash alone took 26 to 79 minutes, so the whole suite waited for one machine. The slow tests are dealt by what they were measured to take."""
    import json
    d = json.load(open(SH.SECONDS, encoding="utf-8")); n = len(_guard_job()["strategy"]["matrix"]["shard"]); slow = d["slow"]; assert len(slow) > 200
    whose, minutes = SH.deal(slow, d["rest"], n)
    for x in list(slow) + IDS: assert [i for i in range(1, n + 1) if SH.in_shard(x, i, n)] == [whose.get(x) or SH.zlib.crc32(x.encode()) % n + 1], x
    assert len(minutes) == n and max(minutes) < 41, minutes          # 4 minutes more: the machine is set up and Plan Guard runs
    assert SH.deal(dict(reversed(list(slow.items()))), d["rest"], n)[0] == whose, "the order of the list moves no test"
    was = SH.deal({"tests/a.py::one": 3000.0, "tests/a.py::two": 3000.0, "tests/b.py::three": 10.0}, 0, 3)[0]
    assert was["tests/a.py::one"] != was["tests/a.py::two"], "two long tests of one file never wait for each other"


def test_the_list_of_seconds_is_made_from_the_reports_of_a_run(tmp_path):
    (tmp_path / "a.xml").write_text('<testsuites><testsuite><testcase classname="tests.test_x" name="test_a[1]" time="9.04"/><testcase classname="tests.test_x" name="test_b" time="1.5"/></testsuite></testsuites>')
    (tmp_path / "b.xml").write_text('<testsuites><testsuite><testcase classname="tests.test_x" name="test_a[1]" time="3"/></testsuite></testsuites>')
    assert SH.measured(str(tmp_path)) == {"rest": 2, "slow": {"tests/test_x.py::test_a[1]": 9.0}}


def test_a_shard_value_is_i_of_n_or_the_run_stops():
    assert SH.parse_shard("1/6") == (1, 6) and SH.parse_shard("6/6") == (6, 6) and SH.parse_shard("1/1") == (1, 1) and SH.parse_shard("32/32") == (32, 32)
    for bad in ("0/6", "7/6", "a/b", "3", "", "1/0", "1/33", " 1/6x", "1/6 ", "-1/6", "1/6/6", None):
        with pytest.raises(SH.UsageError, match="RE_SHARD"): SH.parse_shard(bad)
    assert SH.from_env({}) is None and SH.from_env({"RE_SHARD": ""}) is None                     # EMPTY means unset: the whole suite
    assert SH.from_env({"RE_SHARD": "2/6"}) == (2, 6)
    with pytest.raises(SH.UsageError, match="not of the form"): SH.from_env({"RE_SHARD": " "})     # anything else that is not i/N stops the run


def test_the_workflow_runs_parts_1_to_n_and_each_leg_reads_the_same_n():
    job = _guard_job()
    assert _matrix_problems(job) == [], _matrix_problems(job)
    parts = job["strategy"]["matrix"]["shard"]; assert job["env"]["RE_SHARD"] == "${{ matrix.shard }}/%d" % len(parts) and len(parts) >= 2
    for find, change in ((("env", "RE_SHARD"), "${{ matrix.shard }}/%d" % (len(parts) - 1)),        # the other way round: each fault is seen
                         (("strategy", "matrix"), {"shard": parts[:-1]}), (("strategy", "matrix"), {"shard": parts[:-1] + parts[:1]}),
                         (("strategy", "fail-fast"), True),
                         (("strategy", "matrix"), {"shard": parts, "os": ["a", "b"]})):
        broken = copy.deepcopy(job); broken[find[0]][find[1]] = change
        assert _matrix_problems(broken), (find, change)
    broken = copy.deepcopy(job); broken["steps"][-1].setdefault("env", {})["RE_SHARD"] = "1/1"
    assert _matrix_problems(broken)


def test_the_unit_step_still_runs_the_whole_tests_folder():
    unit = next(s for s in _guard_job()["steps"] if str(s.get("name", "")).startswith("Unit tests"))
    assert "python -m pytest tests -q" in unit["run"] and "RE_SHARD" not in unit["run"]


def test_without_re_shard_the_hook_deselects_nothing(monkeypatch):
    monkeypatch.delenv("RE_SHARD", raising=False)
    items = [_Item(x) for x in IDS]; cfg = _Config()
    C.pytest_collection_modifyitems(cfg, items)
    assert [it.nodeid for it in items] == IDS and cfg.deselected == [] and C.pytest_report_header(cfg) is None
    monkeypatch.setenv("RE_SHARD", ""); C.pytest_collection_modifyitems(cfg, items); assert len(items) == len(IDS) and cfg.deselected == []


def test_with_re_shard_the_hook_keeps_its_part_and_reports_the_rest(monkeypatch):
    monkeypatch.setenv("RE_SHARD", "2/6")
    items = [_Item(x) for x in IDS]; cfg = _Config()
    C.pytest_collection_modifyitems(cfg, items)
    kept = [it.nodeid for it in items]; dropped = [it.nodeid for it in cfg.deselected[0]]
    assert kept == [x for x in IDS if SH.in_shard(x, 2, 6)] and sorted(kept + dropped) == sorted(IDS) and not set(kept) & set(dropped) and kept
    assert C.pytest_report_header(cfg) == "RE_SHARD 2/6: this run holds one of 6 parts of the suite"
    monkeypatch.setenv("RE_SHARD", "7/6")
    with pytest.raises(SH.UsageError, match="7/6"): C.pytest_collection_modifyitems(_Config(), [_Item(x) for x in IDS])


def test_every_test_starts_with_an_empty_log_buffer(tmp_path):
    """Found by the six-part run: core.log keeps up to 40 lines in memory and flushes them into whatever store is current, so a line an earlier
    test left in the buffer landed in a later test's Run_Log (tests/test_v12_v5_9.py, part 5). The per-test reset of tests/conftest.py empties
    it. Proven by running that reset itself on a planted line, so the proof never depends on which two tests share a part."""
    from whatifs import core
    planted = {"ts": core.iso(), "job": "setup", "episode_id": "", "level": "INFO", "message": "planted: a line an earlier test left in the buffer"}
    with core._lock: core._logbuf.append(planted)
    reset = getattr(C.fresh_store, "__wrapped__", C.fresh_store)(tmp_path)                  # the autouse fixture's own body (pytest's or the stand-in's)
    try:
        next(reset)
        assert core._logbuf == [], core._logbuf
        core.flush_log(); assert not [r for r in core.store().rows("Run_Log") if "planted: a line an earlier test" in str(r.get("message"))]
    finally:
        for _ in reset: pass
        with core._lock: core._logbuf[:] = [x for x in core._logbuf if x is not planted]      # red or green, the planted line never reaches a later test


def test_a_part_that_keeps_none_of_a_real_suite_stops_the_run(monkeypatch):
    other = [x for x in IDS if SH.in_shard(x, 1, 2)]                                               # every one of these is in part 1 of 2
    monkeypatch.setenv("RE_SHARD", "2/2")
    with pytest.raises(SH.UsageError, match="keeps none"): C.pytest_collection_modifyitems(_Config(), [_Item(x) for x in other[:SH.MIN_COLLECTED]])
    few = [_Item(x) for x in other[:3]]; cfg = _Config()                                          # a narrowed run (-k, one file) of a few tests may keep none
    C.pytest_collection_modifyitems(cfg, few); assert few == [] and len(cfg.deselected[0]) == 3
