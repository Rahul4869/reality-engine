"""The open rows, row 16 (23 Dec 2026): a merged repair that turns main's tests red is taken back by a pull request of the same bot, and he reads one line. OFF unless REPAIR_TAKE_BACK is TRUE. Offline."""
import datetime as dt, inspect, json
import pytest

from whatifs import builds as BLD, core, manage as MG, takeback as TB

NOW = dt.datetime(2027, 1, 5, 12, tzinfo=dt.timezone.utc)
def told(): return [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") in ("repair_waiting", "repair_back")]


class GitHub:
    """main: c0 (green) <- c1 the repair #12 of whatifs/x.py (its tests red); later commits can be put on top."""
    def __init__(self):
        self.trees = {"c0": {"whatifs/x.py": "old", "a.py": "a"}, "c1": {"whatifs/x.py": "bad", "a.py": "a", "tests/t.py": "t"}}; self.log = [("c1", "c0", "Repair whatifs/x.py (#12)", "2027-01-05T11:20:00Z"), ("c0", "c9", "A change (#11)", "2027-01-04T11:00:00Z")]
        self.checks = {"c1": "failure", "c0": "success"}; self.made = []; self.merged = []; self.prs = []
    def api(self, method, path, body=None):
        if path.startswith("commits?"): return [{"sha": s, "parents": [{"sha": p}], "commit": {"message": m + "\n\nbody", "committer": {"date": t}}} for s, p, m, t in self.log]
        if path.startswith("commits/") and "check-runs" in path: c = path.split("/")[1]; return {"check_runs": [{"name": "guard_and_rehearsal", "status": "completed" if c in self.checks else "queued", "conclusion": self.checks.get(c)}, {"name": "tick", "status": "completed", "conclusion": "failure"}]}
        if path.startswith("git/trees/"): return {"tree": [{"path": p, "mode": "100644", "type": "blob", "sha": s} for p, s in self.trees[path.split("/")[2].split("?")[0]].items()]}
        if path == "git/ref/heads/main": return {"object": {"sha": self.log[0][0]}}
        if path.startswith("git/commits/"): return {"tree": {"sha": "T" + path.split("/")[-1]}}
        if method == "POST": self.made.append((path, body)); return {"sha": "new", "number": 15}
        raise AssertionError(path)


@pytest.fixture
def hub(setting, monkeypatch):
    setting("REPAIR_TAKE_BACK", "TRUE"); setting("REPAIR_TAKEN_BACK", ""); g = GitHub(); monkeypatch.setattr(TB, "_api", g.api)
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="owner": g.merged.append(str(n)) or (True, f"merged #{n}")); monkeypatch.setattr(BLD, "dispatch", lambda wf, inp, ref="main": g.made.append(("dispatch", ref)) or True); return g


def test_a_repair_that_turned_main_red_is_taken_back_and_he_reads_one_line(hub):
    TB.look(NOW); tree = next(b for p, b in hub.made if p == "git/trees"); pr = next(b for p, b in hub.made if p == "pulls")
    assert {(e["path"], e["sha"]) for e in tree["tree"]} == {("whatifs/x.py", "old"), ("tests/t.py", None)} and pr["base"] == "main" and "#12" in pr["title"] and not hub.merged and not told()
    TB.look(NOW); assert hub.merged == ["15"] and len(told()) == 1 and "#12" in told()[0] and "as it was before" in told()[0]
    n = len(hub.made); hub.checks["c1"] = "failure"; TB.look(NOW); assert len(hub.made) == n and len(told()) == 1       # once for one repair


@pytest.mark.parametrize("case", ["green", "running", "red before", "old", "a later red tick only"])      # 28 Dec 2026: "not a repair" is taken back too (a person's merge waits for his Merge) - tests/test_twodoors_28dec.py
def test_nothing_is_taken_back_otherwise(hub, case):
    if case in ("green", "a later red tick only"): hub.checks["c1"] = "success"
    if case == "running": hub.checks.pop("c1")
    if case == "red before": hub.checks["c0"] = "failure"
    if case == "old": hub.log[0] = hub.log[0][:3] + ("2027-01-03T11:20:00Z",)
    TB.look(NOW); assert not hub.made and not told()


def test_a_later_change_of_the_same_file_is_never_overwritten_he_is_told_instead(hub):
    hub.trees["c2"] = dict(hub.trees["c1"], **{"whatifs/x.py": "newer"}); hub.log.insert(0, ("c2", "c1", "Another change (#13)", "2027-01-05T11:50:00Z")); hub.checks["c2"] = "failure"
    TB.look(NOW); TB.look(NOW); assert not hub.made and len(told()) == 1 and "by hand" in told()[0]


def test_a_later_change_of_another_file_stays(hub):
    hub.trees["c2"] = dict(hub.trees["c1"], **{"a.py": "a2"}); hub.log.insert(0, ("c2", "c1", "Another change (#13)", "2027-01-05T11:50:00Z"))
    TB.look(NOW); tree = next(b for p, b in hub.made if p == "git/trees"); assert tree["base_tree"] == "Tc2" and "a.py" not in [e["path"] for e in tree["tree"]]


def test_the_take_back_is_merged_only_when_its_own_checks_are_green(hub, monkeypatch):
    TB.look(NOW); monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": (False, f"#{n} not merged: checks are pending")); TB.look(NOW); assert not told() and core.S("REPAIR_TAKEN_BACK").endswith("waits")
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": (False, f"#{n} not merged: checks are red")); TB.look(NOW); TB.look(NOW); assert len(told()) == 1 and "#15" in told()[0]


def test_off_by_default_no_call_and_the_tick_asks_it(hub, setting, monkeypatch):
    assert core.DEFAULTS["REPAIR_TAKE_BACK"][0] == "FALSE"; setting("REPAIR_TAKE_BACK", "FALSE"); monkeypatch.setattr(TB, "_api", lambda *a: 1 / 0); assert TB.look(NOW) == ""
    assert inspect.getsource(MG.tick).count("TKB.look()") == 2


def test_github_silent_is_a_line_in_the_log_never_a_stop(hub, monkeypatch):
    monkeypatch.setattr(TB, "_api", lambda *a: 1 / 0); assert TB.look(NOW) == "" and not told()
