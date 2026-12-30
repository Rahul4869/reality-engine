"""Two small doors (28 Dec 2026): A - any merge that turns main red is offered back by takeback (a person's
merge is never merged by the machine: one card, his Merge decides; a take-back itself is never taken back);
B - a dearer candidate text model must be named better in at least half the looks, not only "the same".
Offline."""
import datetime as dt, json
import pytest

from whatifs import builds as BLD, core, drift as DR, takeback as TB
from tests.test_ow25_takeback import GitHub, NOW


def told(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") in ("repair_waiting", "repair_back")]


@pytest.fixture
def hub(setting, monkeypatch):
    setting("REPAIR_TAKE_BACK", "TRUE"); setting("REPAIR_TAKEN_BACK", ""); monkeypatch.setenv("GH_REPO", "o/r")
    g = GitHub(); monkeypatch.setattr(TB, "_api", g.api)
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="owner": g.merged.append(str(n)) or (True, f"merged #{n}"))
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inp, ref="main": g.made.append(("dispatch", ref)) or True)
    return g


# ---------------------------------------------------------------- A. any merge

def test_a_persons_merge_that_turned_main_red_gets_one_card_and_is_never_merged_by_the_machine(hub):
    hub.log[0] = ("c1", "c0", "His own change (#12)", hub.log[0][3])
    assert TB.look(NOW) == "made"
    tree = next(b for p, b in hub.made if p == "git/trees"); pr = next(b for p, b in hub.made if p == "pulls")
    assert {(e["path"], e["sha"]) for e in tree["tree"]} == {("whatifs/x.py", "old"), ("tests/t.py", None)}  # _make, as for the bot
    assert pr["base"] == "main" and "#12" in pr["title"] and hub.merged == []
    cards = told(); assert len(cards) == 1 and cards[0]["kind"] == "repair_waiting" and cards[0]["dedupe_key"] == "repair_waiting|back|12"
    txt = cards[0]["text"]
    assert "#12" in txt and "red" in txt and "way back is ready" in txt and "https://github.com/o/r/pull/15" in txt
    assert "Nothing happens without your Merge" in txt
    assert core.S("REPAIR_TAKEN_BACK") == "12|15|owner"
    n_made = len(hub.made)
    assert TB.look(NOW) == "waits"; assert TB.look(NOW) == "waits"
    assert hub.merged == [] and len(hub.made) == n_made and len(told()) == 1          # no second card each half hour


def test_the_bots_own_repair_is_still_taken_back_and_merged_by_the_machine(hub):
    TB.look(NOW); assert hub.merged == [] and not told() and core.S("REPAIR_TAKEN_BACK") == "12|15|waits"
    TB.look(NOW); assert hub.merged == ["15"] and len(told()) == 1 and told()[0]["kind"] == "repair_back"
    assert "#12" in told()[0]["text"] and "as it was before" in told()[0]["text"]      # letter for letter as before


def test_a_take_back_pull_request_itself_is_never_taken_back(hub):
    hub.log[0] = ("c1", "c0", "Take back #9: His own change (#15)", hub.log[0][3])
    TB.look(NOW); TB.look(NOW); assert not hub.made and not hub.merged and not told()


def test_a_persons_merge_with_a_later_change_of_the_same_file_gets_no_pull_request_but_one_card(hub):
    hub.log[0] = ("c1", "c0", "His own change (#12)", hub.log[0][3])
    hub.trees["c2"] = dict(hub.trees["c1"], **{"whatifs/x.py": "newer"})
    hub.log.insert(0, ("c2", "c1", "Another change (#13)", "2027-01-05T11:50:00Z")); hub.checks["c2"] = "failure"
    TB.look(NOW); TB.look(NOW)
    assert not [1 for p, _b in hub.made if p == "git/trees"] and not hub.merged
    cards = told(); assert len(cards) == 1 and "#12" in cards[0]["text"] and "by hand" in cards[0]["text"]
    assert core.S("REPAIR_TAKEN_BACK") == "12||done"


def test_the_newest_red_merge_wins_over_an_older_green_one_and_a_green_newer_merge_is_skipped(hub):
    hub.log[0] = ("c1", "c0", "His own change (#12)", hub.log[0][3])
    hub.trees["c2"] = dict(hub.trees["c1"]); hub.log.insert(0, ("c2", "c1", "A green change (#13)", "2027-01-05T11:50:00Z")); hub.checks["c2"] = "success"
    assert TB._find(NOW)[:2] == ("12", "His own change (#12)")
    TB.look(NOW); tree = next(b for p, b in hub.made if p == "git/trees"); assert tree["base_tree"] == "Tc2" and not hub.merged


def test_off_still_means_no_pull_request_for_a_persons_merge(hub, setting):
    hub.log[0] = ("c1", "c0", "His own change (#12)", hub.log[0][3]); setting("REPAIR_TAKE_BACK", "FALSE")
    assert TB.look(NOW) == "" and not hub.made and not hub.merged and not told()


# ---------------------------------------------------------------- B. a dearer model must be better

CUR, CAND = "fake-cur-1", "fake-cand-2"


def _vrows(named):
    return ([{"kind": "look", "task": t, "named": n} for t, n in zip(("t1", "t1", "t2", "t2", "t3", "t3"), named)]
            + [{"kind": "planted", "named": "whole"}] + [{"kind": "mech", "task": t, "ok": True} for t in ("t1", "t2", "t3")])


def _walk(monkeypatch, cur_price, cand_price, extra_state=None):
    core.store().replace("Models", [{"role": "sonnet", "provider": "anthropic", "model": CUR, "chosen_at": "2026-11-01T00:00:00+00:00"}])
    st = {"state": "canary", "cand": CAND, "cur": CUR, **(extra_state or {})}
    core.set_setting("TEXT_MODEL_STATE", json.dumps({"sonnet": st}))
    prices = {}
    if cur_price: prices[CUR] = cur_price
    if cand_price: prices[CAND] = cand_price
    core.set_setting("MODEL_PRICES", json.dumps(prices))
    lines = []; monkeypatch.setattr(DR, "log", lambda msg, *a, **k: lines.append(str(msg)))
    return lines


def _models(): return {r["role"]: r["model"] for r in core.store().rows("Models")}


def test_a_dearer_candidate_named_better_in_fewer_than_half_the_looks_is_rejected_with_one_line(monkeypatch):
    lines = _walk(monkeypatch, {"in": 1, "out": 3}, {"in": 2, "out": 6})
    rows = _vrows(["cand", "same", "same", "cand", "same", "same"])          # today's count: 6 of 6 named cand/same = PASS
    assert DR.canary_verdict(rows) == "PASS"
    assert DR.decide("sonnet", CAND, rows) == "FAIL"
    assert _models()["sonnet"] == CUR                                        # the role keeps its model
    assert not [r for r in core.store().rows("Model_Changes") if r.get("kind") == "switch"]
    st = DR._tstate()["sonnet"]; assert st["state"] == "rejected" and CAND in st["rejected"]
    dear = [x for x in lines if "dearer" in x]; assert len(dear) == 1 and "2 of 6" in dear[0] and CAND in dear[0]


def test_a_dearer_candidate_named_better_in_half_the_looks_still_takes_the_role(monkeypatch):
    _walk(monkeypatch, {"in": 1, "out": 3}, {"in": 2, "out": 6})
    assert DR.decide("sonnet", CAND, _vrows(["cand", "same", "cand", "same", "cand", "same"])) == "PASS"
    assert _models()["sonnet"] == CAND


@pytest.mark.parametrize("cand_price", [{"in": 1, "out": 3}, {"in": 0.5, "out": 1.5}])
def test_an_equal_or_cheaper_candidate_is_judged_as_today_even_when_only_the_same(monkeypatch, cand_price):
    _walk(monkeypatch, {"in": 1, "out": 3}, cand_price)
    assert DR.decide("sonnet", CAND, _vrows(["same"] * 6)) == "PASS" and _models()["sonnet"] == CAND


def test_an_unknown_price_of_either_model_is_judged_as_today(monkeypatch):
    _walk(monkeypatch, {"in": 1, "out": 3}, None)
    assert DR.decide("sonnet", CAND, _vrows(["same"] * 6)) == "PASS" and _models()["sonnet"] == CAND
    _walk(monkeypatch, None, {"in": 9, "out": 9}, {"base": "some-other-model"})
    assert DR.decide("sonnet", CAND, _vrows(["same"] * 6)) == "PASS" and _models()["sonnet"] == CAND


def test_a_dearer_candidate_still_takes_the_role_when_the_current_model_is_ending(monkeypatch):
    _walk(monkeypatch, {"in": 1, "out": 3}, {"in": 2, "out": 6})
    day = (core.now_utc().date() + dt.timedelta(days=30)).isoformat()
    core.store().append("Expiry_Calendar", [{"item": f"Text model sonnet ({CUR}) is retired by its maker", "expires": day, "renew": "", "reminded": ""}])
    assert DR.decide("sonnet", CAND, _vrows(["same"] * 6)) == "PASS" and _models()["sonnet"] == CAND


@pytest.mark.parametrize("extra", [{"not_found": [CUR]}, {"gone": CUR}, {"prev_retired": True}])
def test_a_dearer_candidate_still_takes_the_role_when_the_current_model_is_already_refused(monkeypatch, extra):
    _walk(monkeypatch, {"in": 1, "out": 3}, {"in": 2, "out": 6}, extra)
    assert DR.decide("sonnet", CAND, _vrows(["same"] * 6)) == "PASS" and _models()["sonnet"] == CAND


def test_a_dearer_candidate_that_fails_today_is_rejected_as_today_without_the_dearer_line(monkeypatch):
    lines = _walk(monkeypatch, {"in": 1, "out": 3}, {"in": 2, "out": 6})
    assert DR.decide("sonnet", CAND, _vrows(["cur"] * 6)) == "FAIL"
    assert _models()["sonnet"] == CUR and CAND in DR._tstate()["sonnet"]["rejected"] and not [x for x in lines if "dearer" in x]
