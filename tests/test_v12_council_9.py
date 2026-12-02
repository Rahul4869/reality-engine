"""v12 B6b step 9 - miss B 15 (open issues 8 and 39): the Council re-validates an expiring fact. Read the same way by both families in every order:
confirmed - a class A ticket moves the review date through the Palace's own door and the engine proves it was served (never a citation); changed - a
new item built by code replaces it and the old text is never served again; anything else changes nothing; a rollback gives the old date back and never
retires a fact confirmed true (review change 1); his own words are never re-dated or replaced by lever. No clock: times are passed."""
import datetime as dt
import pytest
from whatifs import core, cli as CLI, models as M
from whatifs.org import memos as MEM, board as BRD, palace as PAL, execute as EXE
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

D = dt.timedelta(days=1)
URL = "https://support.google.com/youtube/answer/1311392"
def NOW(): return core.now_utc()

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("ORG_SINCE", core.iso(NOW() - 30 * D)); core.set_setting("STRATEGY_ON", "FALSE")
    fact(400, kind="policy_rule", depts=("all",), key="policy|seat")      # the Council LOADs only with knowledge it is served (tests/test_v12_council_8.py POLICY)
    yield

def st(): return core.store()
def round_(): return CLI.council_round()
def decisions(iid): return [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C" and (m["links"] or {}).get("palace_ref") == iid]
def issues(d): return COUNCIL.decision_issues(d, {x["id"]: x for x in MEM.rows()}, st())
def tickets(iid): return [r for r in EXE._rows(st()) if r["target"] == f"palace:{iid}"]
def events(iid, action): return [r for r in st().rows(PAL.VTAB) if r["item_id"] == iid and r["action"] == action]
def shares(want): return {q: (0.0 if d == "risk" or (want == "reject" and d == "evidence") else 1.0) for q, d, _t in BRD.QUESTIONS}
def EV(): return [{"source": "Feature_Ledger row", "date": core.iso(NOW() - 2 * D)[:10], "type": "own data", "finding": "the tool billed the same amount this month"},
                  {"source": "the tool's price page", "url": "https://www.example.org/pricing", "date": core.iso()[:10], "type": "official", "finding": "the price as listed today"}]

STILL = "The voice tool still costs 5 dollars a month for 30 minutes of speech."
CHANGED = "The price has changed to 9 dollars a month for 30 minutes of speech."
def fact(days_left, kind="tool_fact", depts=("D6",), key="tool|voice", owner=False, derived=None):
    """An accepted Palace item whose review date is `days_left` days away (negative: already past)."""
    it = {"kind": kind, "key": key, "title": f"The fact {key}", "summary": f"The voice tool costs 5 dollars a month for 30 minutes of speech ({key}).",
          "departments": list(depts), "stages": ["all"], "topic_tags": ["tool", "price"], "priority": 2,
          "evidence": [{"source": "YouTube Help" if kind == "policy_rule" else "the tool's price page", "url": URL if kind == "policy_rule" else "https://www.example.org/pricing",
                        "date": core.iso(NOW() - 40 * D)[:10], "type": "official", "finding": "5 dollars a month"}]}
    if owner: it["owner_input"] = True; it["evidence"][0]["type"] = "owner decision"
    if derived: it["derived_from"] = list(derived)
    r = PAL.add(it, "owner" if owner else "council", status="accepted")
    st().update(PAL.TAB, "id", r["id"], {"review_by": core.iso(NOW() + days_left * D)})
    return PAL.get(r["id"])

def reval(item, findings):
    """The research memo that re-asks the fact (kind "revalidate", palace_ref) and the Board's accepted assessment of it."""
    rb = {"question": f"Is the fact {item['id']} still true as written?", "findings": list(findings), "confidence": 0.7, "proposed_actions": ["Keep the fact as it is written."],
          "expected_impact": "the fact the departments are served stays true", "target_depts": ["D6"], "kind": "revalidate", "evidence_ceiling": 10, "predictions": [],
          "palace_ref": item["id"]}      # RULING_B10D A7: no "cases" entry - a "still true" memo names no number, so code's own case (council._code_case, RUL-B10B) is what passes the INVEST gate
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Re-validate {item['id']}", "evidence": EV(), "body": rb,
                   "owner_visible": False, "dedupe_key": f"research|reval|{item['id']}"})
    fams = {"claude": shares("accept"), "gemini": shares("accept")}; min_ev = float(core.S("BOARD_MIN_EVIDENCE", float))
    v, sc = BRD.verdict(fams, 10, 0.0, "revalidate", 0, "", min_ev); assert v == "accept"
    a = MEM.write({"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "urgency": "P1", "subject": f"Assessment ({v}): {r['subject']}"[:140],
                   "body": {"memo_ref": r["id"], "scores": sc, "verdict": v, "jury": ["claude:opus", "gemini:gem_pro"], "rationale": f"{v.upper()} by code on the test's own checklist shares.",
                            "checklist": {"families": fams, "min_evidence": min_ev, "orders": 2}, "canary": "rejected by claude, gemini (memo B)", "kind": "revalidate",
                            "evidence_ceiling": 10, "author_family": "", "predictions": 0, "cost_inr": 0.0},
                   "evidence": EV(), "links": {"research": r["id"], "session": "S-BOARD"}, "owner_visible": False, "dedupe_key": f"assess|{r['id']}"})
    assert BRD.assessment_issues(a) == []
    return r, a

def split(monkeypatch):
    """The claude judge reads every fact as neither true nor changed; the gemini judge keeps the offline juror's reading."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        out = real(role, system, prompt, **kw)
        if role == "council_claude" and isinstance(out, dict):
            out = dict(out, answers={l: dict(a, C1="no", C2="no") if "C1" in a else a for l, a in (out.get("answers") or {}).items()})
        return out
    monkeypatch.setattr(M, "ask", ask)


def test_a_confirmed_fact_gets_a_new_review_date_and_nothing_else():
    it = fact(5); _r, a = reval(it, [STILL]); round_()
    (d,) = decisions(it["id"])
    assert d["body"]["lever_class"] == "A" and d["links"]["reading"] == "confirmed" and issues(d) == [] and MEM.get(a["id"])["status"] == "resolved"
    EXE.engine_tick()
    (row,) = tickets(it["id"]); assert row["state"] == "applied" and row["need"] == "served"       # D6's work carries the playbook: a citation is NOT asked
    cur = PAL.get(it["id"]); due = core.parse_iso(PAL._review_by("tool_fact", NOW()))
    assert abs(core.parse_iso(cur["review_by"]) - due) < D and core.parse_iso(cur["review_by"]) > NOW() + 10 * D
    assert cur["version"] == it["version"] and cur["content_hash"] == it["content_hash"] and cur["status"] == "accepted"
    assert [e["actor"] for e in events(it["id"], "revalidate")] == ["council"]
    PAL.expire(now=NOW() + 10 * D); assert PAL.get(it["id"])["status"] == "accepted"


def test_an_expired_fact_is_served_again_once_confirmed():
    it = fact(-3); PAL.expire()
    assert PAL.get(it["id"])["status"] == "expired" and it["id"] not in PAL.playbook("D6", record=False)["items"]
    reval(it, [STILL]); round_(); EXE.engine_tick()
    assert PAL.get(it["id"])["status"] == "accepted" and it["id"] in PAL.playbook("D6", record=False)["items"]


def test_a_rollback_gives_the_old_date_back():
    it = fact(-3); PAL.expire(); old_rb = PAL.get(it["id"])["review_by"]
    kid = fact(30, key="tool|voice-minutes", derived=[it["id"]])
    reval(it, [STILL]); round_(); EXE.engine_tick(); assert PAL.get(it["id"])["status"] == "accepted"
    later = NOW() + 15 * D; EXE.reconcile(now=later)
    (row,) = tickets(it["id"]); assert row["state"] == "rolled_back"
    assert PAL.get(it["id"])["review_by"] == old_rb and [e["actor"] for e in events(it["id"], "unvalidate")] == ["council"]
    PAL.expire(now=later); assert PAL.get(it["id"])["status"] == "expired"
    assert not [e for e in st().rows(PAL.VTAB) if e["item_id"] == it["id"] and e["to_status"] == "retired"]      # review change 1: never retired
    k = PAL.get(kid["id"]); assert k["status"] == "accepted" and k["review_by"] == kid["review_by"]
    PAL.revalidate(it["id"], "council", "served once more by a second re-validation"); assert PAL.get(it["id"])["status"] == "accepted"


def test_a_changed_fact_is_replaced_and_the_old_text_is_never_served_again():
    it = fact(5); kid = fact(30, key="tool|voice-minutes", derived=[it["id"]]); pol = fact(5, kind="policy_rule", depts=("all",), key="policy|voice")
    r, _a = reval(it, [CHANGED]); reval(pol, [CHANGED]); round_()
    (d,) = decisions(it["id"]); (dp,) = decisions(pol["id"])
    assert d["links"]["reading"] == "changed" and d["body"]["lever_class"] == "A" and issues(d) == []
    assert dp["links"]["reading"] == "changed" and dp["body"]["lever_class"] == "D" and issues(dp) == []          # a policy_rule goes by class D
    EXE.engine_tick()
    old = PAL.get(it["id"]); assert old["status"] == "superseded" and old["superseded_by"]
    new = PAL.get(old["superseded_by"]); assert PAL.servable(new, NOW()) and new["status"] != "expired"
    assert new["summary"].startswith("The price has changed to 9 dollars") and [e["source"] for e in new["evidence"]] == [e["source"] for e in r["evidence"]]
    assert it["id"] not in new["derived_from"]
    assert PAL.get(kid["id"])["status"] == "expired"                       # what was derived from the OLD text goes back for re-validation
    assert it["id"] not in PAL.playbook("D6", record=False)["items"]


def test_two_families_that_read_it_differently_change_nothing(monkeypatch):
    split(monkeypatch)
    it = fact(5); _r, a = reval(it, [STILL]); round_()
    (d,) = decisions(it["id"])
    assert d["body"]["lever_class"] == "none" and d["body"]["decision"].startswith("Not re-validated") and d["body"]["tickets"] == [] and not tickets(it["id"])
    assert d["links"]["reading"] == "unclear" and issues(d) == [] and MEM.get(a["id"])["status"] == "resolved"
    assert PAL.get(it["id"])["review_by"] == it["review_by"]


def test_the_reading_is_pure():
    T, C = {"C1": True, "C2": False}, {"C1": False, "C2": True}
    assert COUNCIL.reading([T, T, T, T]) == "confirmed" and COUNCIL.reading([C, C]) == "changed"
    assert COUNCIL.reading([T, {"C1": True, "C2": True}]) == "unclear" and COUNCIL.reading([T, {"C1": None, "C2": False}]) == "unclear"
    assert COUNCIL.reading([]) == "unclear" and COUNCIL.reading([T, C]) == "unclear"


def test_his_own_words_are_never_re_dated_or_replaced_by_lever():
    it = fact(5, owner=True); r, a = reval(it, [STILL])
    t1 = COUNCIL._ticket(f"memo:{a['id']}", "A", "D6", f"palace:{it['id']}", {"revalidate": True, "note": "confirmed by a test of its own"}, "s", "a", "r", "M-TEST1", "P1", case=COUNCIL._code_case("s", ["M-ABC123"], "a", NOW()))      # v12 B10 K8e: code's own case (the INVEST gate is on)
    w1, _op = EXE.dry_run(dict(t1, id="T-TEST1")); assert w1 and "Owner Office" in w1
    nit = COUNCIL._fact_item(r, a, NOW(), old=it)
    t2 = COUNCIL._ticket(f"memo:{a['id']}", "A", "D6", f"palace:{nit['key']}", dict(nit, supersedes=it["id"]), "s", "a", "r", "M-TEST2", "P1", case=COUNCIL._code_case("s", ["M-ABC123"], "a", NOW()))      # v12 B10 K8e: code's own case
    w2, _op = EXE.dry_run(dict(t2, id="T-TEST2")); assert w2 and "Owner Office" in w2
    round_()
    (d,) = decisions(it["id"]); assert d["body"]["lever_class"] == "none" and d["body"]["tickets"] == [] and issues(d) == []
    assert PAL.get(it["id"])["review_by"] == it["review_by"]


def test_only_owner_council_and_learning_take_a_re_validation_back():
    it = fact(5)
    with pytest.raises(PAL.PalaceError, match="may not take a re-validation back"):
        PAL.unvalidate(it["id"], "D4", "2020-01-01T00:00:00Z", "a test of the rule on who may")
    r = PAL.unvalidate(it["id"], "council", "2020-01-01T00:00:00Z", "a test of the rule on who may")
    assert str(r["review_by"]).startswith("2020-01-01") and [e["actor"] for e in events(it["id"], "unvalidate")] == ["council"]


def test_a_stored_reading_must_be_the_codes_own(monkeypatch):
    split(monkeypatch)
    it = fact(5); reval(it, [STILL]); round_()
    (d,) = decisions(it["id"]); assert issues(d) == []
    bad = dict(d, links=dict(d["links"], reading="confirmed"))
    assert any("is not the code's reading" in p for p in issues(bad))


def test_a_changed_fact_not_verified_is_rolled_back_to_neither():
    """Code review 1 finding 26 (RULINGS_U2l, NOTHING MORE): a "changed" ticket no run verified is rolled back by retiring the new item; the old stays
    superseded (never served again) - the department is served neither."""
    it = fact(5); reval(it, [CHANGED]); round_(); EXE.engine_tick()
    old = PAL.get(it["id"]); nid = old["superseded_by"]; assert old["status"] == "superseded" and nid
    EXE.reconcile(st(), NOW() + 15 * D)                                     # EXEC_VERIFY_DAYS 14: no run of D6 was served the new item
    assert PAL.get(nid)["status"] == "retired" and PAL.get(it["id"])["status"] == "superseded"
    pb = PAL.playbook("D6", record=False)["items"]; assert nid not in pb and it["id"] not in pb
    assert [r for r in EXE._rows(st()) if r["state"] == "rolled_back" and (nid in str(r["target"]) or it["id"] in str(r["target"]))]


def test_a_revalidation_that_left_the_fact_past_its_review_date_is_not_present():
    """Code review 1 finding 25 (FIX-B6b-d): the read-back of a re-validation ticket fails while the item is still past its review date and passes once the
    Palace has re-dated it (PAL.revalidate)."""
    it = fact(-3)
    row = {"target": f"palace:{it['id']}", "new": it["content_hash"], "old": "the fact is past its review due date", "dept": "D6"}
    ok, why = EXE._present_knowledge(row, st(), NOW()); assert ok is False and "still past its review date" in why
    PAL.revalidate(it["id"], "council", "confirmed by a test", st=st(), now=NOW())
    ok, why = EXE._present_knowledge(row, st(), NOW()); assert ok is True, why


def test_a_session_reads_no_more_facts_than_it_may(monkeypatch):
    """Code review 1 finding 28 (FIX-B6b-d): the facts over FACTS_MAX wait for the next session ("deferred"), the others are decided."""
    monkeypatch.setattr(COUNCIL, "FACTS_MAX", 1)
    a1, a2 = fact(5, key="tool|f1"), fact(5, key="tool|f2"); _r1, m1 = reval(a1, [STILL]); _r2, m2 = reval(a2, [STILL])
    seen, real = [], COUNCIL._ideas
    def spy(*a):
        r = real(*a); seen.append(r["acts"]); return r
    monkeypatch.setattr(COUNCIL, "_ideas", spy); round_()
    acts = seen[-1]; late = [m for m in (m1, m2) if acts.get(m["id"], ("",))[0] == "deferred"]
    assert len(late) == 1 and "over this session's limit of facts" in acts[late[0]["id"]][1]
    assert len(decisions(a1["id"])) + len(decisions(a2["id"])) == 1 and MEM.get(late[0]["id"])["status"] != "resolved"


def test_a_fact_no_judge_answered_is_deferred_not_unclear(monkeypatch):
    """Code review 1 finding 9 (RULINGS_U2l 9, re-ruled by RULINGS_U3d 2): a fact NO judge answered (every pair None/None) waits for the next session - it is
    never read "unclear" with the untrue "do not read the findings the same way"; the judges stay counted (the jury is not void); a pair with one answer counts."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        out = real(role, system, prompt, **kw)
        if role in ("council_claude", "council_gemini") and isinstance(out, dict):
            out = dict(out, answers={l: a for l, a in (out.get("answers") or {}).items() if not str(l).startswith("Z")})
        return out
    monkeypatch.setattr(M, "ask", ask)
    it = fact(5); _r, a = reval(it, [STILL])
    seen, real_ideas = [], COUNCIL._ideas
    def spy(*x):
        r = real_ideas(*x); seen.append(r); return r
    monkeypatch.setattr(COUNCIL, "_ideas", spy); round_()
    res = seen[-1]
    assert res["acts"][a["id"]] == ("deferred", "the jury did not answer the fact: it is read in the next session") and res["meas"]["facts_unanswered"] == 1
    assert decisions(it["id"]) == [] and not [m for m in MEM.rows() if m["type"] == "decision_memo" and "do not read the findings the same way" in str(m["body"])]
    assert MEM.get(a["id"])["status"] != "resolved" and PAL.get(it["id"])["review_by"] == it["review_by"] and not tickets(it["id"])
    assert COUNCIL.reading([{"C1": True, "C2": False}, {"C1": None, "C2": None}]) == "confirmed"


# ---- READERS_B6b_tg TG1 and CODEREVIEW_B6b_2 N1 (job FIX-B6b-f) ----
def test_a_fact_one_family_did_not_answer_is_deferred(monkeypatch):
    """READERS_B6b_tg TG1: council_gemini answers no fact while council_claude reads it "still true" - the fact is deferred, never re-dated on one family."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        out = real(role, system, prompt, **kw)
        if role == "council_gemini" and isinstance(out, dict):
            out = dict(out, answers={l: a for l, a in (out.get("answers") or {}).items() if not str(l).startswith("Z")})
        return out
    monkeypatch.setattr(M, "ask", ask)
    it = fact(5); _r, a = reval(it, [STILL])
    seen, real_ideas = [], COUNCIL._ideas
    def spy(*x):
        r = real_ideas(*x); seen.append(r); return r
    monkeypatch.setattr(COUNCIL, "_ideas", spy); round_()
    assert seen[-1]["acts"][a["id"]][0] == "deferred" and decisions(it["id"]) == []


def test_oversized_replacement_ticket_of_a_changed_fact_is_refused_once_not_a_crash(monkeypatch):
    """CODEREVIEW_B6b_2 N1: the re-validation path (_facts) asks the gate before the memo id - an oversized replacement ticket is a no change with the reason."""
    real = COUNCIL._fact_item
    monkeypatch.setattr(COUNCIL, "_fact_item", lambda *a, **k: dict(real(*a, **k), pad="x" * COUNCIL.SC.BODY_MAX))
    it = fact(5); _r, a = reval(it, [CHANGED]); round_()
    (d,) = decisions(it["id"]); assert d["body"]["lever_class"] == "none" and d["body"]["tickets"] == [] and f"over {COUNCIL.SC.BODY_MAX} characters" in d["links"]["refused"]
    assert [r["status"] for r in st().rows("Sessions") if r.get("dept") == "C" and r.get("trigger") == "session"] == ["ok"]


# ------------------------------------------------------------------ B10D A11 / A12 (A-TG 4, 5): which number and which case a Council ticket carries
def test_a_code_case_names_the_number_of_the_format_the_item_speaks_of():
    n = dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc)
    assert COUNCIL._code_case("Pin one comment under every Short", ["M-1"], "acc", n)["number"] == "shorts_engaged_first_days"      # a Short: its own per-video number
    assert COUNCIL._code_case("shortstop jokes in the long video", ["M-1"], "acc", n)["number"] == "long_hours_per_video_28d"      # "shortstop" is no Short

def test_a_research_ticket_takes_the_case_of_the_action_its_prediction_names():
    """compile_ reads the case of the prediction's own action: here action 1 (3 videos, a Shorts number) is the predicted one, action 0 (2 videos) is not."""
    now = NOW()
    did = MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": ["D4"], "subject": "TEST: the Council's decision behind the ticket",
                     "body": {"decision": "Do it: try the idea as a test.", "why": "TEST: the set-up of a stored decision.", "memos_cited": ["M-ABC123"],
                              "lever_class": "A", "tickets": [], "owner_approval": False}})["id"]
    cs = [{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2},
          {"action": 1, "number": "shorts_engaged_first_days", "by": "more engaged views in the first days of a Short", "horizon_videos": 3}]
    rb = {"question": "Does the finding a12 hold for the show?", "findings": ["The measured finding a12 holds for a channel like ours. [example.org]"], "confidence": 0.7,
          "proposed_actions": ["Open on the question the title asks within the first ten seconds.", "Pin one comment under every Short in its first hour."],
          "expected_impact": "higher 30-second retention", "target_depts": ["D4"], "kind": "technique", "evidence_ceiling": 10, "cases": cs,
          "predictions": [{"action": 1, "metric": "ret30", "direction": "up", "horizon_videos": 3}]}
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": "Research a12: a technique question", "owner_visible": False, "dedupe_key": "research|a12", "body": rb,
                   "evidence": [{"source": "Feature_Ledger row", "date": core.iso()[:10], "type": "own data", "finding": "the check failed with a 74 second gap"}]})
    a = {"id": "M-A" + r["id"][2:], "type": "assessment_memo", "urgency": "P2", "body": {"memo_ref": r["id"], "verdict": "test"}}
    ri = COUNCIL.idea_of(a, {r["id"]: r}); assert ri["src"] == "research" and ri["pred"]["action"] == 1
    t, _cand, why = COUNCIL.compile_(ri, COUNCIL._as_test(ri, ri["text"], now), did, st(), now); assert t is not None and why == "", why
    case = t["body"]["case"]
    assert case["number"] == "shorts_engaged_first_days" and case["by"] == cs[1]["by"], case                    # action 1's number and amount, not action 0's
    assert case["read_on"] == (now + dt.timedelta(days=3 * core.S("EXEC_VERIFY_DAYS", float))).date().isoformat(), case      # three videos, not two
