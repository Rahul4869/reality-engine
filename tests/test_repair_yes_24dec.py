"""His yes on repairs (24 Dec 2026): with cell AUTO_MERGE_REPAIRS TRUE a repair the Repair Bot asked for, every check green and no guarded file in it, goes live without his tap; he is told after, with
the way back as one tap. FALSE (as shipped) = every repair waits for his Merge, as before. No keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, builds as BLD, dash as DS, notify as NT, takeback as TB
from tools.repair import ATTEMPT
from tests.test_ow25_takeback import GitHub

SIG, REF = "sig" + "ab12cd34ef", "claude/repair-9001"
def _file(name="whatifs/plainmod.py", patch="@@ -1 +1 @@\n-    return was\n+    return now", status="modified", deletions=1): return {"filename": name, "status": status, "additions": 1, "deletions": deletions, "patch": patch}
def _rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def _cards(): return [r for r in _rows("build_ready") if r["status"] == "OPEN"]
def _in(hours): return core.now_utc() + dt.timedelta(hours=hours)

class Hub:
    def __init__(self): self.checks, self.files, self.merged, self.pulls = "green", [_file(), _file("tests/test_new.py", "@@ -0,0 +1 @@\n+def test_x(): assert True", "added", 0)], [], {}
    def state(self, n): return {"mergeable": True, "checks": self.checks, "merged": str(n) in self.merged, "head": "h", "state": "closed" if str(n) in self.merged else "open", "merge_sha": "", "cross": False}
    def pull(self, n, ref=REF, sig=SIG): self.pulls[str(n)] = {"state": "open", "merged": False, "head": {"ref": ref}, "body": f"The caption line. {sig}"}

@pytest.fixture
def hub(setting, monkeypatch):
    h = Hub(); setting("QUIET_HOURS_IST", "00:00-00:00"); setting("TWO_SCREENS_ON", "TRUE"); setting("AUTO_MERGE_REPAIRS", "TRUE"); real = BLD.merge_pr
    monkeypatch.setattr(BLD, "pr_state", h.state); monkeypatch.setattr(BLD, "pr_files", lambda n: h.files); monkeypatch.setitem(BLD.FAKE_GH, "pulls", h.pulls)
    def merge(n, why="owner"):
        ok, msg = real(n, why)
        if ok: h.merged.append(str(n))
        return ok, msg
    monkeypatch.setattr(BLD, "merge_pr", merge); h.pull(50); core.log(f"{ATTEMPT}{SIG} whatifs/plainmod.py"); core.flush_log(); return h

def test_the_cell_ships_false_and_false_waits_for_his_tap(hub, setting):
    assert core.DEFAULTS["AUTO_MERGE_REPAIRS"][0] == "FALSE"; setting("AUTO_MERGE_REPAIRS", "FALSE")
    BLD.build_ready("50", "repair", REF); BLD.sweep(); c, = _cards()
    assert hub.merged == [] and "Tap Merge" in c["text"] and "by itself" not in c["text"] and not _rows("repair_back")

def test_with_his_yes_a_green_repair_goes_in_once_and_he_is_told_after_with_the_way_back(hub):
    BLD.build_ready("50", "repair", REF); assert not _cards() and hub.merged == []                    # no card: nothing is asked of him
    BLD.sweep(); BLD.sweep(); BLD.sweep(); assert hub.merged == ["50"] and not _cards()
    r, = _rows("repair_back"); assert "#50" in r["text"] and "live" in r["text"] and json.loads(r["buttons"]) == [["Take it back", "TAKEBACK #50"]] and not NT.asks_him(r)
    d, = [x for x in DS._decided_two() if x["id"] == r["id"]]; assert list(d["verbs"]) == ["Take it back"]      # on his dashboard, under "Decided for you"

@pytest.mark.parametrize("name", [".github/workflows/pipeline.yml", "tools/repair.py", "whatifs/governor.py", "whatifs/publish.py", "whatifs/core.py"])
def test_a_guarded_file_waits_for_his_tap(hub, name):
    hub.files.append(_file(name)); BLD.build_ready("50", "repair", REF); BLD.sweep(); BLD.sweep(); c, = _cards()
    assert hub.merged == [] and "Tap Merge" in c["text"] and name in c["text"] and NT.asks_him(c)

@pytest.mark.parametrize("bad", [_file(patch=None), _file(patch="@@ -1 +1 @@\n+import subprocess\n+subprocess.run(['x'])"), _file(status="removed"), _file(status="renamed"),
                                 _file("tests/test_old.py", "@@ -1 +1 @@\n-    assert a == 1\n+    assert a"), _file("tests/conftest.py", deletions=0)])
def test_what_green_tests_do_not_prove_waits_for_his_tap(hub, bad):
    hub.files.append(bad); BLD.build_ready("50", "repair", REF); BLD.sweep(); assert hub.merged == [] and len(_cards()) == 1

def test_a_red_check_waits_for_his_tap(hub):
    hub.checks = "red"; BLD.build_ready("50", "repair", REF); BLD.sweep(); hub.checks = "green"; BLD.sweep(); c, = _cards(); assert hub.merged == [] and "a check failed" in c["text"]

def test_a_missing_check_waits_and_after_a_day_it_is_his_card(hub):
    hub.checks = "pending"; BLD.build_ready("50", "repair", REF); BLD.sweep(); BLD.repairs_in(_in(23)); assert hub.merged == [] and not _cards()
    BLD.repairs_in(_in(25)); assert hub.merged == [] and len(_cards()) == 1

@pytest.mark.parametrize("ref, sig", [("claude/feature-9001", SIG), (REF, ""), (REF, "sig0000000000")])
def test_a_change_the_bot_did_not_ask_for_gets_its_card_at_once(hub, ref, sig):
    hub.pull(51, ref, sig); BLD.build_ready("51", "repair", ref); assert len(_cards()) == 1; BLD.sweep(); assert hub.merged == []

@pytest.mark.parametrize("kind", ["feature", "tweak"])
def test_a_feature_and_a_tweak_are_as_before(hub, kind):
    BLD.build_ready("50", kind, REF); BLD.sweep(); assert len(_cards()) == 1 and hub.merged == []

def test_the_same_fault_has_no_second_try_that_day(hub):
    BLD.build_ready("50", "repair", REF); BLD.sweep(); hub.pull(52); BLD.build_ready("52", "repair", REF); BLD.sweep(); BLD.sweep()
    assert hub.merged == ["50"] and len(_cards()) == 1 and "#52" in _cards()[0]["text"]

def test_a_merge_github_refused_is_his_card_and_never_tried_again_that_day(hub, monkeypatch):
    tried = []; monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": tried.append(n) or (False, f"#{n} not merged: GitHub said 405"))
    BLD.build_ready("50", "repair", REF); BLD.sweep(); BLD.sweep(); assert tried == ["50"] and len(_cards()) == 1 and "GitHub refused it" in _cards()[0]["text"] and not _rows("repair_back")

def test_a_break_just_after_the_merge_still_tells_him(hub, monkeypatch):
    BLD.build_ready("50", "repair", REF); real = BLD.told_live; monkeypatch.setattr(BLD, "told_live", lambda n: 1 / 0); BLD.sweep(); assert hub.merged == ["50"] and not _rows("repair_back")
    monkeypatch.setattr(BLD, "told_live", real); BLD.sweep(); assert hub.merged == ["50"] and len(_rows("repair_back")) == 1

def test_his_pause_and_a_silent_github_wait(hub, setting, monkeypatch):
    BLD.build_ready("50", "repair", REF); setting("PAUSED", "TRUE"); BLD.sweep(); assert hub.merged == []
    setting("PAUSED", "FALSE"); state = hub.state; monkeypatch.setattr(BLD, "pr_state", lambda n: 1 / 0); BLD.sweep(); assert hub.merged == [] and not _cards()
    monkeypatch.setattr(BLD, "pr_state", state); BLD.sweep(); assert hub.merged == ["50"]

def test_his_tap_takes_it_back_by_a_pull_request_that_waits_for_its_own_checks(hub, setting, monkeypatch):
    BLD.build_ready("50", "repair", REF); BLD.sweep(); r, = _rows("repair_back"); setting("REPAIR_TAKE_BACK", "FALSE"); setting("REPAIR_TAKEN_BACK", "")
    g = GitHub(); g.log[0] = ("c1", "c0", "[repair] the caption line (#50)", "2027-01-05T11:20:00Z"); monkeypatch.setattr(TB, "_api", g.api); monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: True)
    assert "is being taken back" in NT.answer(r["id"], "TAKEBACK #50"); tree = next(b for p, b in g.made if p == "git/trees"); assert {(e["path"], e["sha"]) for e in tree["tree"]} == {("whatifs/x.py", "old"), ("tests/t.py", None)}
    hub.checks = "pending"; TB.look(); assert hub.merged == ["50"]
    hub.checks = "green"; TB.look(); TB.look(); assert hub.merged == ["50", "15"] and any("As you asked" in x["text"] and "#50" in x["text"] for x in _rows("repair_back"))

def test_his_tap_waits_for_a_silent_github_and_for_another_take_back(hub, setting, monkeypatch):
    setting("REPAIR_TAKEN_BACK", "49|14|his"); hub.checks = "pending"; monkeypatch.setattr(TB, "_api", lambda *a: 1 / 0)
    TB.ask("50"); assert core.S("REPAIR_TAKEN_BACK") == "49|14|his"                                   # the one under way ends first
    hub.checks = "green"; TB.look(); assert hub.merged == ["14"]; TB.look(); assert BLD._live()["back"]      # asked again at the next tick
    TB.look(_in(25)); TB.look(_in(26)); w, = _rows("repair_waiting"); assert "#50" in w["text"] and "coding assistant" in w["text"] and not BLD._live()["back"]
