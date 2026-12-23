"""SAFECHANGE point 2 (22 Dec 2026): one change at a time. All that changes by itself asks one book before it starts: is another change on trial? Then it waits,
the oldest asker first; a model its maker retires never waits. The book is tab Model_Changes (whatifs/changes.py), the waiting list the cell CHANGE_QUEUE."""
import datetime as dt, json
import pytest
from whatifs import core, drift as DR, steward as STW, clips as CL, brain as BR, changes as CH
from whatifs.core import iso
from whatifs.org import execute as EX, memos as MEM
from tests.conftest import OLD_DRIFT
from tests import safechange_kit as K
from tests.safechange_kit import T0, D, OLD, NEW, G
from tests.test_v12_money import market, _listing, _quiet, KLING, HEY      # noqa: F401 (market is a fixture)
from tests.test_short_fixes import _drift_on      # noqa: F401 (the drift switched on)
from tests.test_models_22dec import world      # noqa: F401 (a fixture of desk)
from tests.test_reproof import desk, _public, _tested_and_waiting      # noqa: F401 (desk is a fixture)


def open_change(at=T0, role="opus", to=NEW, frm=OLD, kind="switch"):
    """A change on trial, as the pipeline writes it."""
    core.store().append("Model_Changes", [{"ts": iso(at), "role": role, "from": frm, "to": to, "why": "x", "kind": kind}])


def settle(role="opus", at=T0): assert CH.close(next(r for r in K.changes(role) if not r["state"]), "kept", at + 25 * D)


def walk(role, cand, monkeypatch):
    """`role` stands before its paid shadow test; returns the list of the tests that ran."""
    K.tab(opus=NEW, sonnet=OLD, haiku=OLD); DR._put(role, state="canary", cand=cand, cur=OLD); ran = []
    monkeypatch.setattr(DR, "canary", lambda r, cur, c, ask=None: ran.append((r, c)) or "VOID"); monkeypatch.setattr(DR, "decide", lambda *a: "VOID")
    return ran


def test_a_newer_text_model_waits_before_its_paid_test_and_goes_when_the_other_is_settled(monkeypatch):
    open_change(); ran = walk("sonnet", NEW, monkeypatch)
    for i in range(1, 4): assert DR.advance(T0 + i * D)["sonnet"] == "canary"
    assert ran == [] and K.in_use("sonnet") == OLD and K.cards() == []                       # nothing paid, nothing moved, nobody told
    waits = [r for r in K.changes("sonnet") if r["kind"] == "canary_wait"]; assert len(waits) == 1 and "one change at a time" in waits[0]["why"] and "opus" in waits[0]["why"]
    settle(); DR.advance(T0 + 26 * D); assert ran == [("sonnet", NEW)]


def test_the_oldest_asker_goes_first(monkeypatch):
    open_change(); assert not CH.may_start("sonnet", T0 + D)[0] and not CH.may_start("hero", T0 + 2 * D)[0] and not CH.may_start("sonnet", T0 + 3 * D)[0]
    settle(at=T0 - 20 * D)
    ok, why = CH.may_start("hero", T0 + 6 * D); assert not ok and "sonnet" in why
    assert CH.may_start("sonnet", T0 + 6 * D)[0]; assert CH.may_start("hero", T0 + 6 * D)[0]      # its turn is over: the next one
    assert json.loads(core.S("CHANGE_QUEUE") or "{}") == {}


def test_one_that_stopped_asking_holds_nobody_up():
    open_change(); assert not CH.may_start("sonnet", T0 + D)[0]; settle()
    assert not CH.may_start("hero", T0 + 8 * D)[0] and CH.may_start("hero", T0 + 10 * D)[0]      # sonnet asked last nine days ago


def test_a_retired_model_never_waits(monkeypatch):
    open_change(); K.tab(opus=NEW, sonnet=OLD)
    assert DR._emergency("sonnet", OLD, "clau" + "de-x-3") == "switched" and K.in_use("sonnet") == "clau" + "de-x-3"
    core.set_setting("FAL_HERO_MODEL", "m/a"); core.set_setting("MODEL_PLANNED", json.dumps({"hero": {"to": "m/b", "usd": 0.3, "on": "2027-01-05", "why": "m/a retires 2027-01-12"}}))
    assert STW.apply_planned(T0 + 2 * D) == ["hero"] and core.S("FAL_HERO_MODEL") == "m/b"


def test_a_clip_maker_that_tested_better_waits_in_its_plan(monkeypatch):
    open_change(); core.set_setting("FAL_HERO_MODEL", "m/a"); core.set_setting("MODEL_PLANNED", json.dumps({"hero": {"to": "m/b", "usd": 0.3, "on": "2027-01-05", "why": "tested better (8.0 vs 6.0)"}}))
    assert STW.apply_planned(T0 + 2 * D) == [] and core.S("FAL_HERO_MODEL") == "m/a" and "hero" in json.loads(core.S("MODEL_PLANNED"))
    settle(); assert STW.apply_planned(T0 + 26 * D) == ["hero"] and core.S("FAL_HERO_MODEL") == "m/b"


def test_no_clip_test_is_paid_for_while_its_winner_could_not_go(monkeypatch):
    from whatifs import bakeoff as BK
    paid = []; monkeypatch.setattr(BK, "judge_pair", lambda *a: paid.append(a) or {"ok": False}); core.set_setting("MODEL_CANDIDATES", json.dumps([{"id": "m/b", "usd": 0.3}]))
    open_change(core.now_utc()); assert STW.test_candidates() is None and paid == [] and len(json.loads(core.S("MODEL_CANDIDATES"))) == 1
    settle(at=core.now_utc()); STW.test_candidates(); assert len(paid) == 1


def test_the_weekly_value_pick_waits_and_a_dead_clip_maker_does_not(market, setting, monkeypatch):
    _quiet(monkeypatch); _listing(monkeypatch); setting("FAL_HERO_MODEL", KLING); setting("PRICE_KLING_USD", "0.42"); open_change(core.now_utc())
    assert CL.review()["pick"] == HEY and core.S("FAL_HERO_MODEL") == KLING
    STW._save({KLING: {"status": "dead"}}); CL.review(); assert core.S("FAL_HERO_MODEL") == HEY


def lever(target, value, **k):
    return MEM.write({"type": "ticket", "from_dept": "D1", "to_depts": ["D14"], "subject": f"Change {target} for the next Shorts",
                      "body": {"lever_class": "B", "target": target, "value": value, "acceptance_test": "the next Short passes its checks with it", "rollback": "put the earlier value back"},
                      "done_when": "the change is verified by later evidence or rolled back", **k})


def test_a_setting_of_a_short_waits_and_how_many_shorts_does_not():
    core.set_setting("INVEST_CASE_ON", "FALSE"); core.set_setting("CORE_SCREEN_ON", "FALSE"); now = core.now_utc(); open_change(now - D)
    was = core.S("SHORT_SHARE_S1"); t = lever("SHORT_SHARE_S1", int(was) + 5); assert EX.apply(MEM.get(t["id"]), now=now) == "queued" and core.S("SHORT_SHARE_S1") == was
    assert "one change at a time" in EX._get(t["id"], core.store())["note"]
    n = lever("SHORTS_PER_WEEK", int(core.S("SHORTS_PER_WEEK")) + 1); out = EX.apply(MEM.get(n["id"]), now=now); assert "one change at a time" not in EX._get(n["id"], core.store())["note"], out
    settle(at=now); EX.reconcile(now=now + D); assert EX._get(t["id"], core.store())["state"] in ("applied", "awaiting_owner")
    row = EX._get(t["id"], core.store()); assert row["state"] != "applied" or K.changes("SHORT_SHARE_S1")[0]["kind"] == "lever"


def test_a_ticket_that_waits_its_turn_for_weeks_is_never_late():
    """Its memo's clock would run out in days and climb the ladder to him: waiting for its turn is not being late."""
    core.set_setting("INVEST_CASE_ON", "FALSE"); core.set_setting("CORE_SCREEN_ON", "FALSE"); core.set_setting("OWNER_ACT_ONLY_ON", "FALSE"); now = core.now_utc(); open_change(now - D)
    t = lever("SHORT_SHARE_S1", int(core.S("SHORT_SHARE_S1")) + 5); assert EX.apply(MEM.get(t["id"]), now=now) == "queued"
    for i in (3, 10, 20): MEM.watchdog(now=now + i * D); assert MEM.get(t["id"])["level"] == 0, i


def test_the_weight_of_an_opening_holds_still_and_moves_when_its_turn_comes():
    from tests.test_v11_brain import _seed, NOW
    _seed({"verdict_first": 0.72, "countdown": 0.55, "you_pov": 0.62}); open_change(NOW - D)
    assert BR.update_library(NOW, "short") == {} and core.store().rows("Technique_Evidence") == []
    BR.update_library(NOW, "long")                                                             # a long video's openings change no Short
    settle(at=NOW); assert BR.update_library(NOW + D, "short")["short:hook:verdict_first"] == "proven"


def test_a_judges_paid_proof_waits_too(desk, monkeypatch):
    monkeypatch.setattr(desk.RP, "_topic", lambda now: "")                                          # H5: the topic gate's own first proof is no change of a judge
    _public(5); _tested_and_waiting(desk, monkeypatch); open_change(desk.day)
    for _ in range(3): desk.tick()
    assert desk.sent == [] and DR._tstate()["gem_pro"]["state"] == "proof"
    settle(at=desk.day); desk.tick(); assert len(desk.sent) == 1


def test_a_trial_of_the_learning_part_holds_the_book_like_any_other():
    CH.note("SHORT_TRIAL", "", "open on the question", "a trial over 20 Shorts", "trial", "TR-1", T0)
    assert not CH.may_start("opus", T0 + D)[0] and CH.watch(T0 + D) == [] and [c["role"] for c in CH.on_trial(T0 + D)] == ["SHORT_TRIAL"]


def test_the_living_clip_maker_of_the_long_videos_holds_the_book_for_a_week_only():
    open_change(role="living", to=core.S("FAL_LIVING_MODEL"), kind="")
    assert not CH.may_start("opus", T0 + 6 * D)[0] and CH.may_start("opus", T0 + 8 * D)[0]


def test_switched_off_all_goes_as_before():
    open_change(); core.set_setting("ONE_CHANGE_ON", "FALSE"); assert CH.may_start("sonnet", T0 + D) == (True, "")


def test_a_repair_of_the_code_never_touches_the_watch_the_book_or_the_lock():
    """The Repair Bot writes code by itself: what takes its bad change back, and the exact versions under it, are not its to change."""
    from tools import repair as RP
    assert {"whatifs/changes.py", "tools/newest.py", "packages.lock"} <= set(RP.PROTECTED)
