"""SAFECHANGE point 5 (22 Dec 2026): a code change that turns out bad. A job that was green before a merge and fails twice in a row after it, or the first Short after
it lost to an error of the code = ONE card with ONE tap "Go back"; the tap makes the pull request that takes the change out (Rs 0), its checks run, his Merge puts it in."""
import json, re
import pytest
from whatifs import builds as BLD, core, notify as NT, shorts2 as SH
from whatifs.core import iso
from tools import newest as NW
from tests import safechange_kit as K
from tests.safechange_kit import T0, D
from tests.test_repair_hears_shorts import _bench, _fail, _wf
from tests.test_safechange_again import road, run          # noqa: F401 (a fixture)


class Hub:
    """GitHub as the way back reads it: main's commits oldest first, each with its whole tree; what it was asked to make is in `sent`."""
    def __init__(self): self.log = []; self.sent = []; self.pulls = []; self.refuse = ""
    def merge(self, n, at, tree, title="A change"): self.log.append({"sha": f"c{len(self.log)}", "tree": dict(tree), "at": iso(at), "msg": f"{title} (#{n})" if n else title})
    def api(self, method, path, body=None):
        by = {c["sha"]: c for c in self.log}
        if method != "GET":
            if self.refuse: raise RuntimeError(self.refuse)
            self.sent.append((method, path, body)); return {"sha": "new", "number": 90}
        if path.startswith("commits?"):
            assert "sha=main" in path; return [{"sha": c["sha"], "parents": [{"sha": self.log[i - 1]["sha"]}] if i else [], "commit": {"message": c["msg"], "committer": {"date": c["at"]}}} for i, c in reversed(list(enumerate(self.log)))]
        if path == "git/ref/heads/main": return {"object": {"sha": self.log[-1]["sha"]}}
        if path.startswith("git/commits/"): return {"tree": {"sha": "t-" + path.split("/")[-1]}}
        if path.startswith("git/trees/"): return {"truncated": False, "tree": [{"path": p, "mode": "100644", "type": "blob", "sha": b} for p, b in by[path.split("/")[2].split("?")[0]]["tree"].items()]}
        if path.startswith("pulls?"): return self.pulls
        raise AssertionError((method, path))


@pytest.fixture
def hub(fresh_store, monkeypatch):
    h = Hub(); monkeypatch.setattr(NW, "_api", h.api); monkeypatch.setattr(BLD, "dispatch", lambda wf, inp, ref="main": h.sent.append(("RUN", wf, ref)) or True)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); h.merge(0, T0 - 9 * D, {"a.py": "a1", "b.py": "b1", "gone.py": "g1"}, "the start")
    h.merge(11, T0 - 5 * D, {"a.py": "a1", "b.py": "b2", "gone.py": "g1"}); return h
def bad(h, at=T0): h.merge(12, at, {"a.py": "a2", "b.py": "b2", "new.py": "n1"}, "Voice timing")      # a.py changed, gone.py taken out, new.py put in
def offers(): return K.cards("go_back")
def runs(*words, first=T0 + 4 * D): return json.dumps([{"conclusion": w, "createdAt": iso(first - i * D)} for i, w in enumerate(words)])      # the newest first, a day apart
def failed_again(monkeypatch, tmp_path, *words):
    RP, _c, _s = _bench(monkeypatch, tmp_path, runs=runs(*words)); _fail("boom"); monkeypatch.setattr(RP, "_same_error_recently", lambda sig: True); RP.main(); return RP


# ------------------------------------------------------------------ a job that was green
def test_a_green_job_that_fails_twice_after_a_merge_is_one_card_with_one_tap(hub, monkeypatch, tmp_path):
    bad(hub, T0 + 2.5 * D); RP = failed_again(monkeypatch, tmp_path, "failure", "failure", "success", "success"); RP.main()
    c, = offers(); assert json.loads(c["buttons"]) == [["Go back", "GOBACK 12"]] and "Voice timing" in c["text"] and "Special reel" in c["text"] and "twice" in c["text"], c
    assert hub.sent == []                                                                      # the card alone changes nothing


@pytest.mark.parametrize("why, words, at", [("once is not twice", ("failure", "success", "success"), 3.5), ("it was red before the merge too", ("failure", "failure", "failure", "success"), 2.5),
                                            ("no merge since it was green", ("failure", "failure", "success"), 1.5), ("it was never green", ("failure", "failure"), 2.5), ("a cancelled run says nothing", ("failure", "cancelled", "success"), 2.5)])
def test_no_card_when_the_merge_is_not_what_turned_it_red(hub, monkeypatch, tmp_path, why, words, at):
    bad(hub, T0 + at * D); failed_again(monkeypatch, tmp_path, *words); assert offers() == [], why


def test_the_cell_switches_it_off(hub, monkeypatch, tmp_path):
    bad(hub, T0 + 2.5 * D); core.set_setting("GO_BACK_ON", "FALSE"); failed_again(monkeypatch, tmp_path, "failure", "failure", "success"); assert offers() == []


def test_a_change_already_taken_back_is_not_offered_again_but_the_one_before_it_is(hub, monkeypatch, tmp_path):
    hub.merge(12, T0 + 2.3 * D, {"a.py": "a2"}, "Voice timing"); hub.merge(13, T0 + 2.5 * D, {"a.py": "a2", "c.py": "c1"}, "Colours"); hub.merge(14, T0 + 3.5 * D, {"a.py": "a2"}, "Go back: change #13")
    failed_again(monkeypatch, tmp_path, "failure", "failure", "success"); c, = offers(); assert "GOBACK 12" in c["buttons"]


# ------------------------------------------------------------------ his tap
def offered(): BLD.went_bad("It failed twice.", iso(T0 - D), iso(T0 + D)); return offers()[-1]


def test_the_tap_makes_the_pull_request_that_takes_the_change_out_and_waits_for_his_merge(hub):
    bad(hub); hub.merge(13, T0 + 2 * D, {"a.py": "a2", "b.py": "b2", "new.py": "n1", "later.py": "l1"}, "Another file"); c = offered(); said = NT.answer(c["id"], "GOBACK 12")
    assert [(m, p) for m, p, _b in hub.sent] == [("POST", "git/trees"), ("POST", "git/commits"), ("POST", "git/refs"), ("POST", "pulls"), ("RUN", "checks.yml")], (said, hub.sent)
    t = hub.sent[0][2]; assert t["base_tree"] == "t-c3" and {e["path"]: e["sha"] for e in t["tree"]} == {"a.py": "a1", "gone.py": "g1", "new.py": None}      # as before #12; #11 and #13 stay
    assert hub.sent[1][2]["parents"] == ["c3"] and hub.sent[3][2]["title"] == "Go back: change #12" and hub.sent[3][2]["base"] == "main"
    m, = K.cards("build_ready"); assert "MERGE #90" in m["buttons"] and not any(p.endswith("/merge") for _m, p, _b in hub.sent)
    assert offers()[0]["status"] == "ANSWERED"


def test_a_later_change_of_the_same_files_goes_out_with_it_and_the_card_says_so(hub):
    bad(hub); hub.merge(13, T0 + 2 * D, {"a.py": "a3", "b.py": "b2", "new.py": "n1", "side.py": "s1"}, "On top of it"); hub.merge(14, T0 + 2.1 * D, {"a.py": "a3", "b.py": "b2", "new.py": "n1", "side.py": "s1", "z.py": "z1"}, "Far away")
    c = offered(); assert "#13" in c["text"] and "#14" not in c["text"]; NT.answer(c["id"], "GOBACK 12")
    assert {e["path"]: e["sha"] for e in hub.sent[0][2]["tree"]} == {"a.py": "a1", "gone.py": "g1", "new.py": None, "side.py": None} and hub.sent[3][2]["title"] == "Go back: changes #12, #13"


def test_a_way_back_that_is_open_already_is_not_made_twice(hub):
    bad(hub); c = offered(); hub.pulls = [{"number": 90, "head": {"ref": "claude/back-12-x"}}]; assert "#90" in NT.answer(c["id"], "GOBACK 12") and hub.sent == []


def test_a_refusal_of_github_is_said_and_the_card_stays(hub):
    bad(hub); c = offered(); hub.refuse = "GitHub said 403 to POST git/trees: no"; said = NT.answer(c["id"], "GOBACK 12")
    assert "403" in said and said.startswith(NT.UNDONE) and offers()[0]["status"] == "OPEN" and K.cards("build_ready") == []


# ------------------------------------------------------------------ the first Short after a merge
def lost(monkeypatch, words, days=3):
    def write(*a, **k): raise words if isinstance(words, Exception) else AttributeError(words)
    monkeypatch.setattr(SH, "write", write); return run(days)


def test_the_first_short_after_a_merge_lost_to_an_error_is_the_same_card(hub, road, monkeypatch):
    K.short(1, T0 - D); bad(hub); lost(monkeypatch, "'NoneType' object has no attribute 'strip'"); c, = offers(); assert "GOBACK 12" in c["buttons"] and "first new Short" in c["text"]


def test_a_lost_short_that_the_merge_did_not_cause_makes_no_card(hub, road, monkeypatch):
    bad(hub); K.short(1, T0 + D); lost(monkeypatch, "boom"); assert offers() == []                      # a Short was made with the new code already
    hub.merge(13, T0 + 4 * D, {"a.py": "a9"}); lost(monkeypatch, "boom", 5); assert offers() == []      # the one before this merge was lost too: it was broken before
    K.short(2, T0 + 6 * D); hub.merge(14, T0 + 6.5 * D, {"a.py": "a10"}); lost(monkeypatch, RuntimeError("Claude 529: overloaded"), 8); assert offers() == []      # a provider that was down is no fault of the code


def test_the_words_of_a_provider_that_is_down_are_the_repair_jobs_own():
    run_ = next(s["run"] for s in _wf("repair.yml")["jobs"]["repair"]["steps"] if s.get("id") == "k"); assert BLD.NOT_CODE == re.search(r'grep -qiE "([^"]+)"', run_).group(1)
