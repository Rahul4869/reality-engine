"""The open rows, row 15 (23 Dec 2026): after a Merge the FIRST job of any kind brings his Sheet the new settings - every one-time move of a cell and the row of every new cell - not only the daily job. Rs 0. Offline."""
import inspect, re, sys
import pytest

from whatifs import cellmoves as CM, cli, core, manage as MG

def rows(k): return [r for r in core.store().rows("Settings") if r.get("key") == k]
def forget(k): st = core.store(); st.replace("Settings", [r for r in st.rows("Settings") if r.get("key") != k]); core.settings(refresh=True)


@pytest.fixture(autouse=True)
def merged(setting, monkeypatch):
    setting("CELLS_EVERY_JOB_ON", "TRUE"); setting("CELLS_AT", ""); monkeypatch.setenv("GITHUB_REF", "refs/heads/main"); monkeypatch.setenv("GITHUB_SHA", "a" * 40)


def test_the_first_job_after_a_merge_moves_the_old_cell_and_adds_the_new_one(setting):
    setting("USD_INR", "99"); setting("USDINR_FLIPS_DONE", ""); forget("DOLLAR_LEAST_INR"); CM.first_job("special")
    assert core.S("USD_INR") == "117" and [r["value"] for r in rows("DOLLAR_LEAST_INR")] == ["113.3"] and core.S("CELLS_AT").startswith("a" * 12)


def test_once_for_one_version_and_again_for_the_next(monkeypatch):
    n = []; monkeypatch.setattr(MG, "usdinr_upgrade", lambda st: n.append(1)); CM.first_job("tick"); CM.first_job("special"); assert len(n) == 1
    monkeypatch.setenv("GITHUB_SHA", "b" * 40); CM.first_job("tick"); assert len(n) == 2


def test_what_he_typed_stays_and_no_row_is_doubled(setting):
    setting("SHORTS_PER_WEEK", "5"); CM.first_job("tick"); assert [r["value"] for r in rows("SHORTS_PER_WEEK")] == ["5"]
    keys = [r["key"] for r in core.store().rows("Settings")]; assert set(core.DEFAULTS) <= set(keys) and len([k for k in core.DEFAULTS if keys.count(k) != 1]) == 0


def test_never_from_a_branch_a_pull_request_or_the_jobs_that_do_it_themselves(monkeypatch):
    n = []; monkeypatch.setattr(CM, "moves", lambda st: n.append(1))
    for ref in ("refs/pull/7/merge", "refs/heads/desk/x", ""): monkeypatch.setenv("GITHUB_REF", ref); CM.first_job("tick")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    for c in ("learn", "setup", "build_ready", "prready", "rehearsal", "demo"): CM.first_job(c)
    assert not n


def test_one_move_that_fails_stops_neither_the_others_nor_the_job(monkeypatch, setting):
    setting("USD_INR", "99"); setting("USDINR_FLIPS_DONE", ""); monkeypatch.setattr(MG, "v12_upgrade", lambda st: 1 / 0); CM.first_job("tick"); assert core.S("USD_INR") == "117"
    monkeypatch.setattr(CM, "moves", lambda st: 1 / 0); setting("CELLS_AT", ""); CM.first_job("tick")


def test_every_one_time_move_of_the_daily_job_is_on_the_list_in_its_order():
    """A new move called in manage.learn belongs on cellmoves.MOVES too, or it reaches his Sheet hours after the Merge."""
    assert [n for n in re.findall(r"^    try: (\w+)\(st\)", inspect.getsource(MG.learn), re.M) if n != "ripe"] == list(CM.MOVES)


def test_every_job_asks_it_before_its_work(monkeypatch):
    n = []; monkeypatch.setattr(CM, "first_job", lambda cmd: n.append(cmd)); monkeypatch.setattr(MG, "tick", lambda: n.append("work") or {"action": "none"}); monkeypatch.setattr(sys, "argv", ["cli", "tick"]); cli.main()
    assert n[:2] == ["tick", "work"]
