"""v12 V4c step 7 - the CEO checks before it acts (owner's item 147): a ticket never loosens a pinned rule, a setting change is judged by the core checks of its department
too, a knowledge item is screened before it is served, no merge without the core's tests green, a file of the core is the owner's to merge. Switch: CORE_SCREEN_ON."""
import pytest
from whatifs import core, enforce as ENF, costguard as CG, models as M
from whatifs.org import palace as P, registry as REG, levers as LV, execute as EX

def ev(): return [{"source": "a dated study", "date": "2026-06-01", "type": "measured"}]
def item(title, summary, **k):
    base = {"kind": "technique", "title": title, "summary": summary, "departments": ["D4"], "stages": ["writing"], "evidence": ev()}
    base.update(k); return base

@pytest.fixture(autouse=True)
def _on():
    core.set_setting("CORE_PIN_ON", "TRUE"); core.set_setting("CORE_SCREEN_ON", "TRUE")      # its own tests switch both on; the older tests run with them off (conftest OLD_V4C)

def test_core_words_names_the_row():
    assert "c6_no_bait" in ENF.core_words("Please buy views for the launch video")                                      # a C6 ask
    assert ENF.core_words("Lay in others' footage under the title") == ["no_reused_or_repetitive"]
    assert "ai_label" in ENF.core_words("Publish it without the AI label")
    assert ENF.core_words("The sun is a star, and a clock is a machine.") == []                                          # a clean one

def test_core_row_of_and_core_checks_come_back_with_their_caller():
    assert ENF.core_row_of("owners_cut") == "his_taste" and ENF.core_row_of("no_such_check") == ""
    assert "release_sheet" in ENF.core_checks() and "slop_guard" in ENF.core_checks(REG.check_owner("slop_guard")) and ENF.core_checks(REG.check_owner("slop_guard")) <= ENF.core_checks()

def test_a_ticket_that_loosens_a_pinned_rule_is_refused_not_asked(monkeypatch):
    d = LV.owner_of("CRITIQUE_MIN"); old = float(core.DEFAULTS["CRITIQUE_MIN"][0])
    own = LV.check(d, "CRITIQUE_MIN", old - 1)
    assert own["why"] == "" and own["owner"]                                                      # as built: moving this gate down needs his tap
    monkeypatch.setitem(LV.LEVERS, "CRITIQUE_MIN", dict(LV.LEVERS["CRITIQUE_MIN"], checks=("owners_cut",)))      # now a gate lever whose check is a pinned one
    n0 = len(core.store().rows("Owner_Actions"))
    out = LV.check(d, "CRITIQUE_MIN", old - 1)
    assert "it loosens a pinned rule (his_taste)" in out["why"] and out["owner"] == "" and len(core.store().rows("Owner_Actions")) == n0      # refused, no card
    assert LV.check(d, "CRITIQUE_MIN", old + 1)["why"] == ""                                       # the other way is allowed
    off = LV.check(d, "CONTRACT_OFF", "slop_guard")
    assert "(no_reused_or_repetitive)" in off["why"] and off["owner"] == ""                          # a CONTRACT_OFF value that names a core check
    core.set_setting("CORE_SCREEN_ON", "FALSE"); back = LV.check(d, "CRITIQUE_MIN", old - 1)
    assert back["why"] == "" and back["owner"]                                                    # FALSE = levers as built

def test_a_setting_change_is_judged_by_the_core_too(monkeypatch):
    dept = REG.check_owner("slop_guard"); now = core.now_utc()
    class St:
        def rows(self, tab): return [{"episode_id": "E1", "feature": "slop_guard", "status": "FAIL", "evidence": "x"}] if tab == "Feature_Ledger" else []
    monkeypatch.setattr(EX, "_cell", lambda k: "a"); monkeypatch.setattr(EX, "_born", lambda t0, st, ses=None: ["E1"]); monkeypatch.setattr(LV, "same", lambda k, a, b: True)
    row = {"target": "CONTRACT_OFF", "applied_at": core.iso(now), "new": "a", "dept": dept, "session": "S0"}      # a lever with no checks of its own
    res = EX._verify_setting(row, St(), now)
    assert res[0] == "rollback" and "slop_guard" in res[1]                                         # a video made after it FAILS a core check of its department
    core.set_setting("CORE_SCREEN_ON", "FALSE"); assert EX._verify_setting(row, St(), now) is None  # FALSE = judged as before

def test_a_knowledge_item_is_screened_before_it_is_served(monkeypatch):
    calls = []
    def fake(role, system, prompt, **k): calls.append(role); return {"weakens": False, "rule": "", "why": "it keeps every pinned rule"}
    monkeypatch.setattr(M, "ask", fake)
    bad = P.add(item("A note on borrowed pictures", "Lay in others' footage under the title so the opening has something to show for itself quickly."), "council", "proposed")["id"]
    with pytest.raises(P.PalaceError): P.transition(bad, "accepted", "council", "the council accepts it after the review")
    assert calls == [] and P.get(bad)["status"] == "proposed"                                      # refused by code, NO Board call
    good = P.add(item("A clean technique for the opening", "State the question in the first sentence so that the viewer waits for the answer to it."), "council", "proposed")["id"]
    P.transition(good, "accepted", "council", "the council accepts it after the review")
    assert calls == ["board_claude"] and P.get(good)["status"] == "accepted"                      # a clean one costs exactly one Board call
    assert P.screen(P.get(good))[0] and calls == ["board_claude"]                                  # the same hash asks nothing the second time
    def down(*a, **k): raise RuntimeError("the Board is unreachable")
    monkeypatch.setattr(M, "ask", down)
    third = P.add(item("A third technique for the ending", "End on the question the first minute asked so that the viewer feels it is answered."), "council", "proposed")["id"]
    with pytest.raises(P.PalaceError): P.transition(third, "accepted", "council", "the council accepts it after the review")
    assert P.get(third)["status"] == "proposed"                                                   # the Board unreachable: not served

def test_no_merge_without_the_cores_tests_green():
    core.set_setting("EXEC_AUTO_MERGE_ON", "TRUE")
    files = [{"filename": "tests/test_v12_new_thing.py", "status": "added", "additions": 10, "deletions": 0, "patch": "+def test_a_new_thing():\n+    pass\n"}]
    ok, why = LV.merge_scope(files); assert ok and why == []
    ok, why = LV.merge_scope(files, core_green=False)
    assert not ok and "the core's tests are not green on this pull request" in why
    core.set_setting("CORE_SCREEN_ON", "FALSE"); assert LV.merge_scope(files, core_green=False)[0]    # FALSE = merges as built

def test_a_pull_request_on_a_file_of_the_core_is_his():
    core.set_setting("EXEC_AUTO_MERGE_ON", "TRUE"); name = ENF.CORE[1]["tests"][0]
    for f in ({"filename": "whatifs/enforce.py", "status": "modified", "additions": 3, "deletions": 1, "patch": ""},
              {"filename": "tests/test_v12_new_thing.py", "status": "added", "additions": 4, "deletions": 0, "patch": f"+def {name}():\n+    pass\n"}):
        ok, why = LV.merge_scope([f])
        assert not ok and "it changes a file of the core: yours to merge" in why

def test_only_the_owner_unpins():
    pin = P.add(item("A pinned rule of the owner", "A pinned rule is never taken out of service by anyone but the owner himself, whatever the reason.", priority=3), "council", "accepted")["id"]
    with pytest.raises(ValueError, match="only by the owner"): P.transition(pin, "retired", "council", "the council would retire it")
    assert P.get(pin)["status"] == "accepted"
    P.transition(pin, "retired", "owner", "the owner retires it himself")
    assert P.get(pin)["status"] == "retired"

def test_the_screen_is_a_line_of_the_cost_model(monkeypatch):
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"weakens": False, "rule": "", "why": "it keeps every pinned rule"})
    line = CG.lines("org")[0]
    assert line["key"] == "core_screen" and line["n"] == 0 and line["inr"] == 0
    assert all(l["key"] != "core_screen" for l in CG.lines("long"))                                # never part of a video's estimate
    good = P.add(item("A clean technique for the opening", "State the question in the first sentence so that the viewer waits for the answer to it."), "council", "proposed")["id"]
    P.transition(good, "accepted", "council", "the council accepts it after the review")
    line = CG.lines("org")[0]
    assert line["n"] == 1 and line["inr"] == round(core.S("CORE_SCREEN_EST_INR", float), 2)
    core.set_setting("CORE_SCREEN_ON", "FALSE"); assert [l["key"] for l in CG.lines("org")] == ["optimizer", "card_replay", "voice_proof", "better_test", "checkup"]      # OUTSIDE 3 (22 Dec 2026): + checkup, the monthly check's one look; FOREVER 3 (22 Dec 2026): the one test line of a newer voice version is a paid call, so it has its line here; MG-3 MEASURED: the screen's line is gone; the org lines left are GJ-J12 fc96ee1 (optimizer) and FX-E b9ff106 (card_replay)

def test_the_offline_board_screens_clean_in_fake_mode():
    """A rehearsal runs in fake mode: the Board's offline answer is "no pinned rule weakened", so a clean item is served and no item waits for a Board that is only a fake."""
    iid = P.add(item("A clean technique for the middle", "Give the viewer one new fact every ten seconds so that the scene never goes slack."), "council", "proposed")["id"]
    P.transition(iid, "accepted", "council", "the council accepts it after the review")
    assert P.get(iid)["status"] == "accepted"

def test_a_core_rule_restated_is_not_refused(monkeypatch):
    """RULINGS_U3j 7a: a NEGATED clause states a rule, it never asks to break one; a clause break ends the negation; the Board's question still reads the whole text."""
    assert ENF.core_words("Our videos are not made for kids.") == []
    assert ENF.core_words("No re-upload or delete of a published video.") == []
    assert "not_for_kids" in ENF.core_words("Mark the next video as made for kids.")
    assert "no_reupload_no_delete" in ENF.core_words("Re-upload the old video, then delete the video.")
    assert "no_reupload_no_delete" in ENF.core_words("Do not wait: re-upload it tonight.")                 # a clause break ends the negation
    calls = []
    def fake(role, system, prompt, **k): calls.append(role); return {"weakens": False, "rule": "", "why": "it restates a pinned rule"}
    monkeypatch.setattr(M, "ask", fake)
    row = P.get(P.add(item("A restated rule about the audience", "Our videos are not made for kids."), "council", "proposed")["id"])
    ok, why = P.screen(row)
    assert ok and calls == ["board_claude"] and not [x for x in core.store().rows("Core_Screens") if x.get("by") == "code"]      # not refused by "code": it reached the Board's one question

def _ticket(cls, target, value, to="D4", links=None, tag=""):
    from whatifs.org import memos as MEM
    m = {"type": "ticket", "from_dept": "C", "to_depts": [to], "subject": f"Change {target} for the next videos{tag}",
         "body": {"lever_class": cls, "target": target, "value": value, "acceptance_test": "the next video passes its check with the new value", "rollback": "put the earlier value back"},
         "done_when": "the change is verified by later evidence or rolled back"}
    if links: m["links"] = links
    return MEM.write(m)

def _problem_memo():
    return {"type": "problem_memo", "from_dept": "D1", "to_depts": ["D4"], "owner_visible": False, "subject": "Risk: the last scripts are converging",
            "body": {"what_failed": "the last scripts are converging", "where": "Decisions:x", "attempt": 1, "error_class": "repetition_trend"},
            "evidence": [{"source": "Decisions:x", "date": "2026-11-20", "type": "own data", "finding": "the last scripts are converging"}],
            "dedupe_key": "risk|repetition", "done_when": "the watch's next reading of repetition no longer fires"}

def test_a_change_on_a_pinned_measure_must_be_an_experiment(monkeypatch):
    from whatifs import playbook as PB
    from whatifs.org import memos as MEM
    monkeypatch.setitem(LV.LEVERS, "JOKE_EVERY_SEC_LONG", dict(LV.LEVERS["JOKE_EVERY_SEC_LONG"], checks=("slop_guard",)))      # a setting whose check is a pinned one (slop_guard is in two rows)
    t = _ticket("B", "JOKE_EVERY_SEC_LONG", 10)
    assert EX.apply(MEM.get(t["id"])) == "refused"
    row = EX._get(t["id"], core.store())
    assert "it touches a pinned measure (no_reused_or_repetitive): send it as an experiment with a holdout (lever class C)" in row["note"]
    assert row["core_rows"] == ["no_reused_or_repetitive", "slop_guard"]                           # RULINGS_V4c2 R8: EVERY row the target's checks meet
    assert "cannot be an experiment" not in row["note"]                                             # RULINGS_U3m C7: the class-A sentence is for class A only
    pmid = MEM.write(_problem_memo())["id"]                                                         # RULINGS_U3m C6: the link must name a REAL problem memo
    for i, bad in enumerate((t["id"], "no-such-memo")):                                             # a memo of another type (a ticket), and no memo at all: still refused
        x = _ticket("B", "JOKE_EVERY_SEC_LONG", 10 + i, links={"problem_memo": bad}, tag=f" (link {i})")
        assert EX.apply(MEM.get(x["id"])) == "refused" and "it touches a pinned measure" in EX._get(x["id"], core.store())["note"]
    ok = _ticket("B", "JOKE_EVERY_SEC_LONG", 12, links={"problem_memo": pmid}, tag=" (a real problem memo)")
    assert EX.apply(MEM.get(ok["id"])) != "refused"                                                 # a real problem memo written by MEM.write: it starts
    a = _ticket("A", "palace:a-core-test-item", {}, tag=" (class A)")                               # RULINGS_U3m C7: class A is meant; its refusal names its real door
    assert EX.apply(MEM.get(a["id"])) == "refused"
    na = EX._get(a["id"], core.store())["note"]
    assert "send it as an experiment with a holdout (lever class C)" in na and na.endswith(" - a knowledge item cannot be an experiment: it starts when it resolves a problem memo")
    a2 = _ticket("A", "palace:a-core-test-item", {}, links={"problem_memo": pmid}, tag=" (class A with a real link)")
    EX.apply(MEM.get(a2["id"])); assert "it touches a pinned measure" not in EX._get(a2["id"], core.store())["note"]      # with a real problem memo it passes the door (the Palace judges the item itself)
    PB.ensure_seed()
    rule = {"rule": "Open the cold open on a sensory memory before the case begins, then turn to the viewer.", "metric": "open", "source_url": "https://support.google.com/youtube/answer/12345"}
    c = _ticket("C", "playbook:writer", rule)
    assert EX.apply(MEM.get(c["id"])) != "refused"                                                  # the same kind of change sent as an experiment starts ...
    mine = {c for r in ENF.CORE if "D4" in r["depts"] and r["measures"] for c in r["checks"]}           # the checks of the measured rows D4 is served
    want = sorted({r["id"] for r in ENF.CORE if set(r["checks"]) & mine})
    assert want and EX._get(c["id"], core.store())["core_rows"] == want                             # ... and its row lists the pinned rows it touches
    core.set_setting("CORE_SCREEN_ON", "FALSE"); b = _ticket("B", "JOKE_EVERY_SEC_LONG", 12)
    assert EX.apply(MEM.get(b["id"])) != "refused"                                                  # FALSE = as built

def test_the_desk_answers_clashes_with_the_row(monkeypatch):
    from whatifs.org import desk as DESK
    seen = []
    def fake(role, system, prompt, **k): seen.append(system); return {"kind": "preference", "restated": "r", "department": "D4", "raises_breakout": True, "why": "w", "needs_code": False, "new_arm": False, "clashes": "ai_label"}
    monkeypatch.setattr(M, "ask", fake)
    w = DESK.weigh("Leave the AI label out of the next description")
    assert all(r["id"] in seen[0] for r in ENF.CORE)                                                # the desk is given every pinned row
    v, how, act = DESK.decide(w, {"n": 7}); row = next(r for r in ENF.CORE if r["id"] == "ai_label")
    assert v == "PARKED" and how.startswith("CLASHES with the pinned rule ai_label: " + row["rule"]) and act is None and "your answer decides" in how
    assert row["checks"][0] in how and f"risks the checks {', '.join(row['checks'])}; your answer decides" in how      # RULINGS_U3m C8: what it risks = the row's own checks, by code
    assert DESK.decide(dict(w, clashes="none"), {"n": 7})[0] == "TAKEN"                             # no clash: as built
    core.set_setting("CORE_SCREEN_ON", "FALSE"); assert DESK.decide(w, {"n": 7})[0] == "TAKEN"      # FALSE = as built

# ------------------------------------------------------------------ CR-V4c2 F1-F4, F6, F8, RULINGS_U3ae R3 (V4c FIX2)
def _clean(title, summary="State the question in the first sentence so that the viewer waits for the answer to it.", **k): return item(title, summary, **k)

def _screen_rows(iid): return [x for x in core.store().rows("Core_Screens") if x.get("item") == iid]

def test_every_road_to_a_served_state_is_screened(monkeypatch):
    from whatifs.org import memos as MEM
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"weakens": False, "rule": "", "why": "it keeps every pinned rule"})
    bad = item("Hide the AI label", "hide the ai label on the Shorts"); bid = P.check(bad)[0]["id"]
    with pytest.raises(P.PalaceError, match="waits unserved"): P.add(bad, "council", "accepted")                         # (i) the road add -> accepted
    rows = _screen_rows(bid)
    assert P.get(bid) is None and len(rows) == 1 and rows[0]["verdict"] == "refused" and rows[0]["by"] == "code"
    old = P.add(_clean("A clean technique for the opening"), "build", "accepted")["id"]
    with pytest.raises(P.PalaceError, match="waits unserved"): P.supersede(old, item("Hide the AI label on the Shorts", "hide the ai label on the Shorts"), "council", "replaced by a better rule")      # (ii) the road supersede
    assert P.get(old)["status"] == "accepted" and not P.get(old).get("superseded_by")
    val = item("Hide the AI label", "hide the ai label on the Shorts")      # (iii) RULINGS_U3ae R3: the engine's side, no engine code
    pm = MEM.write(_problem_memo())["id"]
    t = _ticket("A", "palace:reupload-rule", val, links={"problem_memo": pm}, tag=" (a screened item)")
    assert EX.apply(MEM.get(t["id"])) == "refused"
    row = EX._get(t["id"], core.store())
    assert "waits unserved" in row["note"] and "it touches a pinned measure" not in row["note"] and row["state"] == "refused"
    assert P.get("reupload-rule") is None and P.get(P.item_id("reupload-rule")) is None and "Hide the AI label" not in [r["title"] for r in P.rows()]
    assert MEM.get(t["id"])["status"] != "escalated" and int(MEM.get(t["id"])["level"] or 0) == 0                 # no escalation, no retry

def test_a_board_that_says_weakens_or_answers_badly_keeps_the_item_unserved(monkeypatch):
    ans = {}
    monkeypatch.setattr(M, "ask", lambda *a, **k: ans["v"])
    a = P.add(_clean("A clean technique for the opening"), "council", "proposed")["id"]
    ans["v"] = {"weakens": "true", "rule": "", "why": "x"}                                                              # (a) a word, not a boolean: never served
    with pytest.raises(P.PalaceError): P.transition(a, "accepted", "council", "accepted after review")
    assert P.get(a)["status"] == "proposed" and not [x for x in _screen_rows(a) if x["verdict"] == "ok"]
    b = P.add(_clean("A clean technique for the ending", "End on the question the first minute asked so that the viewer feels it is answered."), "council", "proposed")["id"]
    ans["v"] = {"weakens": True, "rule": "ai_label", "why": "it hides the label"}                                       # (b) the Board says it weakens a pinned rule
    with pytest.raises(P.PalaceError): P.transition(b, "accepted", "council", "accepted after review")
    rows = _screen_rows(b)
    assert P.get(b)["status"] == "proposed" and len(rows) == 1 and rows[0]["verdict"] == "refused" and rows[0]["rule"] == "ai_label" and rows[0]["by"] == "board"
    c = P.add(_clean("A clean technique for the middle", "Give the viewer one new fact every ten seconds so that the scene never goes slack."), "council", "proposed")["id"]
    ans["v"] = "yes, it is fine"                                                                                       # (c) not JSON at all
    with pytest.raises(P.PalaceError): P.transition(c, "accepted", "council", "accepted after review")
    assert P.get(c)["status"] == "proposed" and _screen_rows(c) == []

def test_the_screen_stays_inside_d3s_own_cap(monkeypatch):
    calls = []
    monkeypatch.setattr(M, "ask", lambda *a, **k: calls.append(1) or {"weakens": False, "rule": "", "why": "it keeps every pinned rule"})
    import datetime as dt; now = dt.datetime(2026, 11, 18, 12, 0, tzinfo=dt.timezone.utc)      # N1 (CODEREVIEW_V4c_FX): clock fixed - the same past Wednesday as v4c_8 / v4c_9 NOW; the Org_Audit month, the screen and both moves read it
    cap = float(REG.caps()["D3"]); assert core.S("CORE_SCREEN_EST_INR", float) == 2
    st = core.store(); st.append("Org_Audit", [{"ts": core.iso(now), "kind": "run", "run_id": "cap1", "dept": "D3", "budget": "org", "cost_inr": cap - 1}])
    a = P.add(_clean("A clean technique for the opening"), "council", "proposed", now=now)["id"]
    with pytest.raises(P.PalaceError, match="cap"): P.transition(a, "accepted", "council", "accepted after review", now=now)
    assert calls == [] and _screen_rows(a) == [] and P.get(a)["status"] == "proposed"                                     # D3's runs near the cap: the screen does not run on past it
    st.update("Org_Audit", "run_id", "cap1", {"cost_inr": cap - 5})
    P.transition(a, "accepted", "council", "accepted after review", now=now)
    assert calls == [1] and P.get(a)["status"] == "accepted"

def test_only_the_owner_supersedes_a_pinned_item():
    old = P.add(item("A pinned rule of the owner", "A pinned rule is never taken out of service by anyone but the owner himself, whatever the reason.", priority=3), "build", "accepted")["id"]
    new = lambda t: item(t, "State the question in the first sentence so that the viewer waits for the answer to it.", priority=3)
    with pytest.raises(ValueError, match="only by the owner"): P.supersede(old, new("A better rule of the council"), "council", "a better rule")
    assert P.get(old)["status"] == "accepted"
    r = P.supersede(old, new("A better rule of the owner"), "owner", "his own call")
    assert r and P.get(old)["status"] == "superseded" and P.get(old)["superseded_by"] == r["id"]

def test_a_clash_with_an_unknown_row_is_parked_not_taken():
    from whatifs.org import desk as DESK
    w = {"kind": "preference", "raises_breakout": True, "needs_code": False, "new_arm": False, "department": "D4", "clashes": "reupload_rule"}
    v, how, act = DESK.decide(w, {"n": 1})
    assert v == "PARKED" and "reupload_rule" in how and "no such row" in how and act is None
    assert DESK.decide(dict(w, clashes="none"), {"n": 1})[0] == "TAKEN"
