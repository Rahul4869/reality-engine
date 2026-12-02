"""v12 B6b step 8 - converge and decide: an option stands only before the family that did not draft it, the widest margin wins and then the idea as
proposed, a trial is filed with Strategy and the decision says so, the jury reads the platform rule a trial stands on, nothing standing is a decision,
a stored decision must be the code's own, a void jury decides no idea and the next valid session closes its memo; with Strategy off a trial is the
Council's own ticket, a creative idea is a test and world-building canon, above its limit he is asked, no more ideas than the session may judge, an option
the engine would refuse never reaches the ballot, a trial Strategy does not take is a no change the check accepts, a costly trial Strategy starts waits for
his OK (RULINGS_U2d 2). No clock: times are passed."""
import datetime as dt, json
import pytest
from whatifs import core, cli as CLI, fakes, models as M, contract as CON, playbook as PB
from whatifs.org import memos as MEM, board as BRD, palace as PAL, strategy as STR, execute as EXE
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

D = dt.timedelta(days=1); H = dt.timedelta(hours=1)
URL = "https://support.google.com/youtube/answer/1311392"
Q = "TEST: the sentence a filer would quote from the policy page."
def NOW(): return core.now_utc()

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("ORG_SINCE", core.iso(NOW() - 30 * D)); yield

def st(): return core.store()
def ev(now=None): return [{"source": "Feature_Ledger row", "date": core.iso(now)[:10] if now else core.iso()[:10], "type": "own data", "finding": "the check failed with a 74 second gap"}]
def round_(): return CLI.council_round()
def decisions(): return [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C"]
def shares(want): return {q: (0.0 if d == "risk" or (want == "reject" and d == "evidence") else 1.0) for q, d, _t in BRD.QUESTIONS}
def put_links(mid, **ch): st().update("Memos", "id", mid, {"links": json.dumps(dict(MEM.get(mid)["links"], **ch))})
def issues(mid): return COUNCIL.decision_issues(MEM.get(mid), {x["id"]: x for x in MEM.rows()}, st())

POLICY = {"kind": "policy_rule", "title": "YouTube's rule on inauthentic content", "summary": "YouTube demonetises mass-produced, repetitive content (its own Help page).",
          "departments": ["all"], "stages": ["all"], "topic_tags": ["policy", "youtube"], "priority": 2}      # "all": the Council LOADs only with knowledge it is served (an item for D4 alone leaves C none)
def policy_item(key="policy|yt", url=URL + "?hl=en", day=None, finding=Q):
    """As tests/test_v12_council_5.py adds it: the Palace's accepted reading of a YouTube policy page (RULINGS_U2d 1)."""
    return PAL.add(dict(POLICY, key=key, evidence=[{"source": "YouTube Help", "url": url, "date": day or core.iso()[:10], "type": "official", "finding": finding}]), "council", status="accepted")

WEB = [{"source": "a study of openings", "url": "https://www.example.org/retention-study", "date": core.iso()[:10], "type": "measured", "finding": "the open that asks the title's question held more viewers"}]
def am(kind, want, key="q1", now=None, urg="P1", web=False):
    """As in tests/test_v12_council_4.py: a research memo and the Board's assessment of it whose checklist gives the wanted verdict."""
    preds = [{"action": 0, "metric": "ctr", "direction": "up", "horizon_videos": 2}] if kind == "technique" else []
    rb = {"question": f"Does the {kind} finding {key} hold for the show?", "findings": [f"The measured finding {key} holds for a channel like ours. [youtube.com]"], "confidence": 0.7,
          "proposed_actions": ["Use the finding in the next video."], "expected_impact": "higher 30-second retention", "target_depts": ["D4"], "kind": kind, "evidence_ceiling": 10,
          "predictions": preds, "cases": [{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2}]}      # v12 B10 K8c: the researcher's number (INVEST gate)
    r = MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Research {key}: a {kind} question", "evidence": ev(now) + (WEB if web else []), "body": rb,
                   "owner_visible": False, "dedupe_key": f"research|{key}"}, now=now)
    fams = {"claude": shares(want), "gemini": shares(want)}; min_ev = float(core.S("BOARD_MIN_EVIDENCE", float))
    v, sc = BRD.verdict(fams, 10, 0.0, kind, len(preds), "", min_ev); assert v == want
    a = MEM.write({"type": "assessment_memo", "from_dept": "D3", "to_depts": ["C"], "urgency": urg, "subject": f"Assessment ({v}): {r['subject']}"[:140],
                   "body": {"memo_ref": r["id"], "scores": sc, "verdict": v, "jury": ["claude:opus", "gemini:gem_pro"], "rationale": f"{v.upper()} by code on the test's own checklist shares.",
                            "checklist": {"families": fams, "min_evidence": min_ev, "orders": 2}, "canary": "rejected by claude, gemini (memo B)", "kind": kind,
                            "evidence_ceiling": 10, "author_family": "", "predictions": len(preds), "cost_inr": 0.0},
                   "evidence": ev(now), "links": {"research": r["id"], "session": "S-BOARD"}, "owner_visible": False, "dedupe_key": f"assess|{r['id']}"}, now=now)
    assert BRD.assessment_issues(a) == []
    return r, a

def fam(b, r): return dict({q: b for q in ("B1", "B2", "B3")}, **{q: r for q in ("R1", "R2", "R3", "R4")})


def test_an_option_stands_only_before_the_family_that_did_not_draft_it():
    good, weak = fam(1.0, 0.0), dict(fam(1.0, 0.0), B1=0.0, B2=0.0)
    assert COUNCIL.stands({"gemini": good, "claude": good}, "", 6.5, 2.5)                       # (a) a plain option both pass
    b = {"gemini": good, "claude": dict(good, B2=0.0, B3=0.0)}                                    # mean benefit 6.7 passes; claude alone 3.3 does not
    assert COUNCIL.passes(COUNCIL.scores(COUNCIL._mean(b)), 6.5, 2.5) and not COUNCIL.stands(b, "gemini", 6.5, 2.5)   # (b)
    c = {"gemini": weak, "claude": good}                                                          # (c) claude passes it, the mean passes, gemini alone would not
    assert COUNCIL.passes(COUNCIL.scores(COUNCIL._mean(c)), 6.5, 2.5) and COUNCIL.stands(c, "gemini", 6.5, 2.5)
    assert not COUNCIL.stands({"gemini": good, "claude": dict(good, R1=1.0)}, "", 6.5, 2.5)      # (d) one full yes on R1 by one family


def test_the_widest_margin_wins_then_the_idea_as_proposed():
    good, less = fam(1.0, 0.0), dict(fam(1.0, 0.0), B3=0.5)
    o = lambda l, a, p, s: {"label": l, "author": a, "plain": p, "families": {"gemini": s, "claude": s}}
    assert COUNCIL.converge([o("A1", "", True, less), o("A2", "claude", False, good)], 6.5, 2.5) == ("A2", [])
    assert COUNCIL.converge([o("A1", "claude", False, good), o("A2", "", True, good)], 6.5, 2.5) == ("A2", [])
    bad = {"label": "A1", "author": "", "plain": True, "families": {"gemini": good, "claude": fam(0.0, 1.0)}}
    assert COUNCIL.converge([bad], 6.5, 2.5) == ("", ["gemini"])


def test_an_idea_is_filed_with_strategy_and_the_decision_says_so():
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item()     # RULINGS_U2d 1 part 5: else the dry run refuses it
    _r, a = am("technique", "test", web=True); round_()
    ds = decisions(); assert len(ds) == 1; d = ds[0]
    assert d["body"]["lever_class"] == "none" and d["body"]["tickets"] == [] and d["links"]["basis"] == "jury"
    c = [x for x in st().rows(STR.CAND) if x["id"] == d["links"]["candidate"]]
    assert c and c[0]["state"] == "filed" and c[0]["filed_by"] == "C"
    assert MEM.get(a["id"])["status"] == "resolved"
    assert EXE.decision_issues(now=NOW() + 3 * H)[0] == []
    assert issues(d["id"]) == []
    assert str((STR.trial_move(NOW()) or {}).get("id")) == c[0]["id"]


def test_a_picked_drafted_trial_files_its_candidate():
    """Code review 3 (the council_10:67 ruling, a test seam): the fake jury picks the drafted trial of a technique finding when Strategy and the Playbook are on and the
    policy page is served - no gate patch, so council.py's `state == "filed"` branch runs: the decision reads as a trial and its candidate is a filed Strategy row."""
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item()
    _r, a = am("technique", "test", web=True); round_()
    ds = decisions(); assert len(ds) == 1; d = ds[0]
    assert d["body"]["decision"].startswith("Try it as the next trial of the rulebook")
    c = [x for x in st().rows(STR.CAND) if x["id"] == d["links"]["candidate"]]
    assert c and c[0]["state"] == "filed"


def test_the_jury_reads_the_platform_rule_a_trial_stands_on(monkeypatch):
    kept, real = [], COUNCIL.jury
    def spy(labels, blocks, rules, sid, by, now): kept.append(rules); return real(labels, blocks, rules, sid, by, now)
    monkeypatch.setattr(COUNCIL, "jury", spy)
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item(); am("technique", "test", web=True); round_()
    assert kept and "PLATFORM RULE" in kept[-1] and Q in kept[-1]
    rows = st().rows(STR.CAND); assert len(rows) == 1 and json.loads(rows[0]["policy"])["sentence"] == Q


def test_with_strategy_off_the_jury_reads_no_platform_rule(monkeypatch):
    kept, real = [], COUNCIL.jury
    def spy(labels, blocks, rules, sid, by, now): kept.append(rules); return real(labels, blocks, rules, sid, by, now)
    monkeypatch.setattr(COUNCIL, "jury", spy)
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item(); am("technique", "test", web=True); round_()
    assert kept and "PLATFORM RULE" not in kept[-1]


def test_nothing_stands_and_that_is_a_decision(monkeypatch):
    real = fakes._fake_council
    def no(p):
        out = json.loads(real(p)); return json.dumps({"answers": {l: dict(a, B1="no", B2="no") if "B1" in a else a for l, a in out["answers"].items()}})
    monkeypatch.setattr(fakes, "_fake_council", no)
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    _r, a = am("technique", "test"); round_()
    ds = decisions(); assert len(ds) == 1; d = ds[0]
    assert d["body"]["lever_class"] == "none" and d["body"]["tickets"] == [] and "reopened only by new evidence" in d["body"]["why"]
    assert d["links"]["pick"] == "" and MEM.get(a["id"])["status"] == "resolved" and issues(d["id"]) == []
    round_(); assert len(decisions()) == 1


def test_a_stored_decision_must_be_the_codes_own():
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    am("technique", "test"); round_()
    d = decisions()[0]; ln = d["links"]; assert ln["pick"] and issues(d["id"]) == []
    put_links(d["id"], pick="Z9"); assert any("is not the code's pick" in x for x in issues(d["id"]))
    put_links(d["id"], pick=ln["pick"]); fs = json.loads(json.dumps(ln["checklist"]))
    for f in fs["families"][ln["pick"]]: fs["families"][ln["pick"]][f]["R1"] = 1.0; break
    put_links(d["id"], checklist=fs); assert any("is not the code's pick" in x for x in issues(d["id"]))
    put_links(d["id"], checklist=ln["checklist"], canary=""); assert any("no planted canary" in x for x in issues(d["id"]))
    one = json.loads(json.dumps(ln["checklist"])); one["families"] = {l: {k: v for k, v in s.items() if k == "gemini"} for l, s in one["families"].items()}
    put_links(d["id"], canary=ln["canary"], checklist=one); assert any("fewer than two model families" in x for x in issues(d["id"]))


def test_a_void_jury_decides_no_idea_and_the_next_valid_session_closes_its_memo(monkeypatch):
    real = M.ask
    def ask(role, system, prompt, **kw):
        if role == "council_claude": raise RuntimeError("the judge is down")
        return real(role, system, prompt, **kw)
    monkeypatch.setattr(M, "ask", ask)
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    _r, a = am("technique", "test"); _r2, b = am("technique", "reject", key="q2"); round_()
    ds = decisions(); assert len(ds) == 1 and ds[0]["links"]["basis"] == "board"
    assert MEM.get(a["id"])["status"] != "resolved"
    assert [m for m in MEM.rows() if m["type"] == "problem_memo" and m["from_dept"] == "C" and m["dedupe_key"] == "council|void"]
    log = [r for r in st().rows(COUNCIL.LOG) if r.get("kind") == "judge"]; assert log and all(r["pick"] == "void" for r in log)
    assert MEM.get(b["id"])["status"] == "resolved"                                                # the Board's reject in the SAME void session: decided all the same
    pm = [m for m in MEM.rows() if m["type"] == "problem_memo" and m["from_dept"] == "C" and m["dedupe_key"] == "council|void"][0]
    for s in st().rows("Sessions"):                                                               # the session row aged 21 hours (VOID_RETRY_H 20), the judge mended
        if s.get("dept") == "C" and s.get("trigger") == "session": st().update("Sessions", "id", s["id"], {"started": core.iso(NOW() - 21 * H)})
    monkeypatch.setattr(M, "ask", real); round_()
    assert [d for d in decisions() if d["links"]["basis"] == "jury"] and MEM.get(a["id"])["status"] == "resolved"
    p = MEM.get(pm["id"]); assert p["status"] == "resolved" and "repair_verified" in json.dumps(p, default=str)


def owner_msgs(kind): return [r for r in st().rows("Owner_Actions") if r["kind"] == kind]      # tests/test_v12_exec.py's helper, copied
def cm(kind, key, cost=0, urg="P2"):
    """A creative memo of the packager (as tests/test_v12_council_5.py writes one)."""
    b = {"idea": f"Open every case file on a single object the viewer sees first ({kind} {key}).", "kind": kind, "rationale": "The owner named objects as a breakout flavour."}
    if cost: b["cost_inr"] = cost
    return MEM.write({"type": "creative_memo", "from_dept": "D5", "to_depts": ["C"], "urgency": urg, "subject": f"A {kind} from the packager {key}", "body": b,
                      "owner_visible": False, "dedupe_key": f"creative|{key}"})
def _tested(): return [r for r in PAL.rows() if r["kind"] == "technique" and "council-test" in r["topic_tags"]]
def ideas_out(monkeypatch):
    """What step 8's `_ideas` returned in each session (its acts and its measures, before the runner files them)."""
    seen, real = [], COUNCIL._ideas
    def spy(*a):
        r = real(*a); seen.append(r); return r
    monkeypatch.setattr(COUNCIL, "_ideas", spy); return seen
PLAIN_RULE = "Use the finding in the next video."                                                  # am()'s proposed action: the plain option of a trial


def test_with_strategy_off_the_trial_is_the_councils_own_ticket():
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    am("technique", "test", web=True); round_()
    d = decisions()[0]; assert d["body"]["lever_class"] == "C" and len(d["body"]["tickets"]) == 1 and "candidate" not in d["links"]
    t = MEM.get(d["body"]["tickets"][0]); assert t["from_dept"] == "C" and t["to_depts"] == ["D4"] and t["body"]["decision_ref"] == d["id"]
    EXE.engine_tick(); assert EXE._get(t["id"], st())["state"] == "applied"                       # no video is being made
    assert [r for r in st().rows(PB.TAB) if r.get("rule") == PLAIN_RULE] and issues(d["id"]) == []


def test_a_creative_idea_is_tried_as_a_test_and_world_building_becomes_canon():
    core.set_setting("STRATEGY_ON", "FALSE"); a, b = cm("idea", "c1"), cm("world_building", "c2"); round_(); EXE.engine_tick()
    assert [r for r in _tested() if r["status"] == "testing" and a["id"] in json.dumps(r, default=str)]          # CODEREVIEW_B6b_2 R1: the item of memo a, not any testing item
    assert [r for r in PAL.rows() if r["kind"] == "world_canon" and r["status"] == "accepted"]
    assert MEM.get(a["id"])["status"] == "resolved" and MEM.get(b["id"])["status"] == "resolved"


@pytest.mark.parametrize("cost", [400, 100])
def test_above_its_limit_the_council_asks_him_and_nothing_changes_before_his_tap(cost):
    core.set_setting("STRATEGY_ON", "FALSE"); cm("idea", "c1", cost=cost); round_()
    d = decisions()[0]; assert bool(d["body"].get("owner_approval")) is (cost == 400) and len(d["body"]["tickets"]) == 1
    tid = d["body"]["tickets"][0]; EXE.engine_tick(); row = EXE._get(tid, st()); msgs = owner_msgs("org_lever")
    if cost == 400:
        assert row["state"] == "awaiting_owner" and len(msgs) == 1 and not _tested()
        assert "above the Council's own limit" in msgs[0]["text"]
        EXE.engine_tick(); assert len(owner_msgs("org_lever")) == 1                                 # asked once
        EXE._on_answer({}, f"APPROVE {tid}"); assert EXE._get(tid, st())["state"] == "applied" and _tested()
    else: assert row["state"] == "applied" and msgs == [] and _tested()                         # under the limit: no card, applied at once


def test_no_more_ideas_than_the_session_may_judge(monkeypatch):
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("COUNCIL_MAX_ITEMS", "5")
    seen, real = [], COUNCIL._ideas
    def spy(*a):
        r = real(*a); seen.append(r["acts"]); return r
    monkeypatch.setattr(COUNCIL, "_ideas", spy)
    ms = [cm("idea", f"c{k}") for k in range(1, 7)] + [cm("idea", "c7", urg="P0")]; round_()
    items = {d["links"]["item"] for d in decisions()}; assert len(decisions()) == 5 and f"memo:{ms[-1]['id']}" in items      # the P0 one among the five
    late = [m for m in ms if f"memo:{m['id']}" not in items]; assert len(late) == 2
    for m in late:
        assert seen[-1][m["id"]][0] == "deferred" and "over this session's limit" in seen[-1][m["id"]][1] and MEM.get(m["id"])["status"] != "resolved"


def test_an_option_the_engine_would_refuse_never_reaches_the_ballot(monkeypatch):
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE"); PB.ensure_seed()
    seed = next(r for r in st().rows(PB.TAB) if r.get("status") == "active" and r.get("department") == "writer")
    monkeypatch.setattr(fakes, "_fake_council_draft", lambda prompt, key: json.dumps({"drafts": {"A": {"form": "trial", "role": "writer", "rule": seed["rule"], "metric": "open",
                                                                                                   "why": "a sharper opening"}} if str(key).endswith("claude") else {}}))
    kept, real = [], COUNCIL.jury
    def spy(labels, blocks, rules, sid, by, now): kept.append(blocks); return real(labels, blocks, rules, sid, by, now)
    monkeypatch.setattr(COUNCIL, "jury", spy)
    seen = ideas_out(monkeypatch); am("technique", "test", web=True); round_()      # a dated https source: the menu offers a trial
    assert kept and seed["rule"] not in json.dumps(kept[-1]) and "Use the finding in the next video" in json.dumps(kept[-1])
    m = seen[-1]["meas"]; assert m["options_refused"] == 1 and m["stood"] == m["options"] >= 1                 # the offline jury passes every option but the canary


def test_a_trial_strategy_does_not_take_is_a_no_change_the_check_accepts(monkeypatch):
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item()
    monkeypatch.setattr(STR, "file", lambda c, now=None, st=None: dict(c, id="K-NOTTAKEN", state="parked: the arm book holds a trial already"))
    am("technique", "test", web=True); round_()
    d = decisions()[0]
    assert "Strategy's arm book did not take it" in json.dumps(d["body"]) and d["body"]["lever_class"] == "none" and d["body"]["tickets"] == []
    assert d["links"]["unfiled"] and "candidate" not in d["links"] and issues(d["id"]) == [] and CON.p_council_held({})[0] == "PASS"
    put_links(d["id"], unfiled=""); assert any("no such candidate" in x for x in issues(d["id"]))


def _rm_costly(cost=300):
    """tests/test_v12_council_5.py's research memo: one prediction, dated https evidence and a monthly cost."""
    rb = {"question": "Does the finding r1 hold for the show?", "findings": ["The measured finding r1 holds for a channel like ours. [example.org]"], "confidence": 0.7,
          "proposed_actions": ["Open on the question the title asks within the first ten seconds. -> predicts ret30 up"], "expected_impact": "higher 30-second retention",
          "target_depts": ["D4"], "kind": "technique", "evidence_ceiling": 10, "predictions": [{"action": 0, "metric": "ret30", "direction": "up", "horizon_videos": 2}], "cases": [{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2}], "cost_inr": cost}
    return MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": "Research r1: a technique question", "evidence": ev() + WEB, "body": rb,
                      "owner_visible": False, "dedupe_key": "research|r1"})


def test_a_costly_trial_strategy_starts_waits_for_his_ok():
    now = NOW(); core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item(url=URL)
    r = _rm_costly(); it = COUNCIL.idea_of({"id": "M-A" + r["id"][2:], "type": "assessment_memo", "urgency": "P2", "body": {"memo_ref": r["id"], "verdict": "test"}}, {r["id"]: r})
    opt = dict(COUNCIL.plain(it, now), owner="it would cost about Rs 300 a month, above the Council's own limit")
    _t, cand, why = COUNCIL.compile_(it, opt, "M-TESTDEC01", st(), now); assert why == "" and cand["policy"]
    assert STR.file(cand, now)["state"] == "filed"
    c = STR.trial_move(now); _row, memo = STR.decide_trial(c, now); t = MEM.write(memo)
    trials = lambda: [x for x in st().rows(PB.TAB) if x.get("status") == "trial"]
    assert EXE.apply(MEM.get(t["id"]), now=now) == "awaiting_owner" and EXE._get(t["id"], st())["state"] == "awaiting_owner"
    msgs = owner_msgs("org_lever"); assert len(msgs) == 1 and "above the Council's own limit" in msgs[0]["text"] and trials() == []
    EXE.apply(MEM.get(t["id"]), now=now); assert len(owner_msgs("org_lever")) == 1                       # the apply run again: still ONE message
    EXE._on_answer(msgs[0], f"APPROVE {t['id']}"); assert EXE._get(t["id"], st())["state"] == "applied" and len(trials()) == 1
    assert EXE._council_gate({"id": "T-NOBODYS", "decision_ref": ""}, st()) == ""                      # a Tickets row no candidate names


# ---- code review 1 of B6b (N\CODEREVIEW_B6b_1.md findings 1, 3, 4, 5; job FIX-B6b-a) ----
def c_sessions(): return [r for r in st().rows("Sessions") if r.get("dept") == "C" and r.get("trigger") == "session"]


def test_eight_ideas_and_the_canary_all_get_a_letter():
    """Finding 1: COUNCIL_MAX_ITEMS allows 8 ideas and the canary makes 9 lettered items - every one gets a letter, every idea is decided, the session ends ok."""
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("COUNCIL_MAX_ITEMS", "8")
    ms = [cm("idea", f"c{k}") for k in range(1, 9)]; round_()
    assert len(decisions()) == 8 and {d["links"]["item"] for d in decisions()} == {f"memo:{m['id']}" for m in ms}
    rows = c_sessions(); assert len(rows) == 1 and rows[0]["status"] == "ok"


def test_oversized_fact_ticket_is_refused_once_not_a_crash():
    """Finding 3: a valid research memo whose fact's ticket is over the memo body limit is a "no change" decided ONCE with the gate's reason - the
    session does not crash and the assessment is resolved (it never returns every session)."""
    r, a = am("tool", "accept")
    body = dict(r["body"], findings=[f"Finding {k}: " + ("the measured share of viewers who stayed past the open rose on a channel like ours; " * 6)[:480] for k in range(9)])
    evid = [{"source": f"a dated study {k}", "date": core.iso()[:10], "type": "measured", "finding": ("a dated reading of the same finding, measured on its own channel " * 4)[:240]} for k in range(6)]
    assert len(json.dumps(body, ensure_ascii=False)) < COUNCIL.SC.BODY_MAX                         # the research memo itself is within the limit
    st().update("Memos", "id", r["id"], {"body": json.dumps(body), "evidence": json.dumps(evid)}); round_()
    ds = decisions(); assert len(ds) == 1 and ds[0]["body"]["lever_class"] == "none" and ds[0]["body"]["tickets"] == []
    assert f"over {COUNCIL.SC.BODY_MAX} characters" in ds[0]["links"]["refused"] and ds[0]["links"]["assessment"] == a["id"]
    assert MEM.get(a["id"])["status"] == "resolved" and [x["status"] for x in c_sessions()] == ["ok"]
    assert not [m for m in MEM.rows() if m["type"] == "ticket" and m["from_dept"] == "C"]


def test_owner_gated_council_ticket_never_fails_decisions_executed():
    """Finding 4: a Council ticket waiting for his tap (his card sent, the memo at level 0) is with him: past its deadline and no watchdog tick, the
    check decisions_executed names no problem with it."""
    core.set_setting("STRATEGY_ON", "FALSE"); cm("idea", "c1", cost=400); round_()
    tid = decisions()[0]["body"]["tickets"][0]; EXE.engine_tick(); assert EXE._get(tid, st())["state"] == "awaiting_owner"
    t = MEM.get(tid); assert t["level"] == 0 and t["owner_notified"]
    later = core.parse_iso(t["sla_due"]) + dt.timedelta(hours=EXE.GRACE_H + 3)
    assert [p for p in EXE.decision_issues(now=later)[0] if tid in p] == []


def test_a_costly_trial_filed_in_session_carries_his_card():
    """Finding 5: the session itself carries his cost card into the trial it files with Strategy (council.py's `owner=owner`), so the trial waits for his OK."""
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item()
    r, _a = am("technique", "test", web=True); st().update("Memos", "id", r["id"], {"body": json.dumps(dict(r["body"], cost_inr=300))}); round_()
    d = decisions()[0]; c = [x for x in st().rows(STR.CAND) if x["id"] == d["links"].get("candidate")]
    assert c and c[0]["state"] == "filed"
    how = json.loads(c[0]["how"]) if isinstance(c[0]["how"], str) else c[0]["how"]
    assert "Rs 300 a month, above the Council's own limit" in how["owner"]


def test_an_oversized_option_is_refused_by_the_gate_not_a_crash():
    """Code review 1 (FIX-B6b-b; FIX-B6b-a's "outside this brief"): compile_ asks the memo write gate BEFORE the ticket's id - an option whose ticket is
    over the body limit is a refused option with the gate's reason, never a MemoError out of MEM.id_for (a crashed session)."""
    item = {"ref": "memo:big", "urgency": "P1", "title": "a long idea"}
    opt = {"form": "knowledge", "text": "x", "item": {"key": "technique:big", "kind": "technique", "title": "A long idea", "departments": ["D4"], "summary": "x" * 7000}}
    t, cand, why = COUNCIL.compile_(item, opt, "M-none", st(), NOW())
    assert t is None and cand is None and "over 6000 characters" in why, why


def test_a_council_log_that_cannot_be_written_fails_the_session(monkeypatch):
    """Code review 1 (FIX-B6b-b, finding 7): the Council_Log rows are what makes an idea heard - a write that fails fails the session (the runner records
    it and nothing it decided leaves), never a WARN and an "ok" session whose decisions are judged again in the next one."""
    core.set_setting("STRATEGY_ON", "FALSE"); cm("idea", "c1")
    kind = type(st()); real = kind.append
    def append(self, tab, rows, *a, **k):
        if tab == "Council_Log": raise OSError("the sheet is gone")
        return real(self, tab, rows, *a, **k)
    monkeypatch.setattr(kind, "append", append)
    round_()
    s = [r for r in st().rows("Sessions") if r.get("dept") == "C" and r.get("trigger") == "session"]
    assert s and s[-1]["status"] != "ok" and decisions() == [], [(r.get("status"), r.get("error")) for r in s]


@pytest.mark.parametrize("cell,cost,card", [("250", 250, False), ("250", 251, True), ("0", 1, True), ("0", 0, False)])
def test_his_card_starts_above_the_councils_limit(cell, cost, card):
    """Code review 1 (FIX-B6b-b, finding 27): a cost exactly at COUNCIL_OWNER_COST_INR is the Council's own; one rupee above asks him; the cell at 0
    asks him of every costed idea and of none that costs nothing."""
    core.set_setting("COUNCIL_OWNER_COST_INR", cell)
    assert bool(COUNCIL._owner_gate({"cost_inr": cost})) is card


def test_the_jobs_call_the_council():
    """Code review 1 (FIX-B6b-b, finding 20): the daily learning job runs the Council after the Review Board and before the CEO's round; `produce`
    catches it up after research and before Strategy, before the video is made."""
    src = open(CLI.__file__, encoding="utf-8").read()
    assert "research_round(); council_round()" in src
    i = src.index('elif cmd == "produce":'); blk = src[i:src.index("elif cmd ==", i + 10)]
    assert blk.index("research_catch_up()") < blk.index("council_catch_up()") < blk.index("strategy_catch_up()") < blk.index("produce(slot)")





def test_a_void_session_meets_and_its_memo_carries_the_trouble(monkeypatch):
    """Code review 1 finding 8 (RULINGS_U2l, KEEP): a void session MET - council_held's schedule part does not fail on it; its trouble rides on the void problem
    memo to C and the 20 h retry clock, which needs that Sessions row."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        if role == "council_claude": raise RuntimeError("the judge is down")
        return real(role, system, prompt, **kw)
    monkeypatch.setattr(M, "ask", ask)
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    _r, a = am("technique", "test"); round_()
    T = COUNCIL._last(st()); assert T is not None and MEM.get(a["id"])["status"] != "resolved"
    assert COUNCIL.due(st(), T + 19 * H) is False and COUNCIL.due(st(), T + 21 * H) is True
    assert COUNCIL.schedule_issues(st(), T + 3 * D) == []
    assert [m for m in MEM.rows() if m["type"] == "problem_memo" and m["from_dept"] == "C" and m["dedupe_key"] == "council|void" and m["status"] != "resolved"]


def test_a_gate_refusal_files_no_candidate(monkeypatch):
    """Code review 1 finding 18 (RULINGS_U2l): the memo write gate is asked BEFORE Strategy files a trial - a refusal files nothing and the idea waits."""
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item()
    real = COUNCIL._checked
    monkeypatch.setattr(COUNCIL, "_checked", lambda ms, now: ["TEST: the gate refuses a decision that files a trial"]
                        if any(m.get("type") == "decision_memo" and "candidate" in (m.get("links") or {}) for m in ms) else real(ms, now))
    before = len(st().rows(STR.CAND)); said = []; monkeypatch.setattr(COUNCIL, "log", lambda m, *a, **k: said.append(m))
    _r, a = am("technique", "test", web=True); round_()
    assert len(st().rows(STR.CAND)) == before
    assert MEM.get(a["id"])["status"] != "resolved" and any("refused by the memo write gate" in m for m in said)


def test_a_void_memo_the_watchdog_lifted_out_of_the_councils_inbox_is_closed_by_the_next_valid_session(monkeypatch):
    """Code review 1 finding 19 (FIX-B6b-d): the production path - the 2 h ack clock lifts the void session's problem memo out of the Council's inbox before the
    20 h retry; the next valid session still closes it by `repair_verified`."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        if role == "council_claude": raise RuntimeError("the judge is down")
        return real(role, system, prompt, **kw)
    monkeypatch.setattr(M, "ask", ask)
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    _r, a = am("technique", "test"); round_()
    pm = [m for m in MEM.rows() if m["type"] == "problem_memo" and m["from_dept"] == "C" and m["dedupe_key"] == "council|void"][0]
    MEM.watchdog(now=NOW() + 3 * H)
    assert "C" not in MEM.holders(MEM.get(pm["id"]))                                              # lifted: not in the inbox the next session is briefed with
    for s in st().rows("Sessions"):
        if s.get("dept") == "C" and s.get("trigger") == "session": st().update("Sessions", "id", s["id"], {"started": core.iso(NOW() - 21 * H)})
    monkeypatch.setattr(M, "ask", real); round_()
    p = MEM.get(pm["id"]); assert p["status"] == "resolved" and "repair_verified" in json.dumps(p, default=str) and MEM.get(a["id"])["status"] == "resolved"


def test_a_drafted_setting_is_class_b(monkeypatch):
    """Code review 1 finding 23 (FIX-B6b-d): a setting a drafter proposed reaches the dry run and the decision as a lever B ticket (the plain option is
    taken away, so the setting is the only option and stands)."""
    from whatifs.org import levers as LV
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    key = "ROOM_V2_DRAFTS"; sp = LV.LEVERS[key]; cur = core.S(key, float)
    ok = lambda v: not LV.check(LV.owner_of(key), key, v)["why"] and not LV.check(LV.owner_of(key), key, v)["owner"]
    val = next(v for v in (cur - sp["step"], cur + sp["step"]) if ok(v))
    monkeypatch.setattr(COUNCIL, "plain", lambda i, now: None)
    monkeypatch.setattr(fakes, "_fake_council_draft", lambda prompt, k: json.dumps({"drafts": {"A": {"form": "setting", "key": key, "value": val, "why": "one step smaller"}}
                                                                                  if str(k).endswith("claude") else {}}))
    am("technique", "test"); round_()
    (d,) = decisions(); assert d["body"]["lever_class"] == "B" and len(d["body"]["tickets"]) == 1 and d["links"]["pick"]
    assert issues(d["id"]) == []


def test_an_idea_nothing_can_make_is_a_no_change(monkeypatch):
    """Code review 1 finding 24 (FIX-B6b-d): an idea every option of which the engine refuses is decided at once: basis "engine", lever class none, the
    reason kept; the check accepts it and reads the basis (a forged one without the refusal fails)."""
    core.set_setting("STRATEGY_ON", "FALSE")
    monkeypatch.setattr(EXE, "dry_run", lambda t, st, now: ("the engine cannot make it", None))
    a = cm("idea", "c1"); round_()
    (d,) = decisions(); ln = d["links"]
    assert ln["basis"] == "engine" and d["body"]["lever_class"] == "none" and d["body"]["tickets"] == [] and "the engine cannot make it" in ln["refused"]
    assert MEM.get(a["id"])["status"] == "resolved" and issues(d["id"]) == []
    put_links(d["id"], refused=""); assert any("says the engine refused every option" in x for x in issues(d["id"]))


# ---- RULINGS_U3d 1 (code review 1 X2 re-ruled; job FIX-B6b-e) ----
def test_a_ticket_whose_decision_cannot_be_read_waits_for_him():
    """Code review 1 X2 (RULINGS_U2l, re-ruled by RULINGS_U3d 1): a ticket that names a decision nobody can read - no stored memo and no row of Strategy's
    Decisions tab - cannot show it is under the Council's limit: it waits for his OK."""
    tk = COUNCIL._ticket("idea:x2", "B", "D4", "JOKE_EVERY_SEC_LONG", 10, "Change JOKE_EVERY_SEC_LONG for the next videos", "the next video passes its check with the new value",
                                  "put the earlier value back", "M-NOWHERE001", "P2")
    t = MEM.write(dict(tk, body=dict(tk["body"], case=COUNCIL._code_case("Change JOKE_EVERY_SEC_LONG for the next videos", ["M-ABC123"], "the next video passes its check with the new value", core.now_utc()))))      # v12 B10 K8e: code's own case (the INVEST gate is on); the decision_ref stays unreadable - the test proves X2
    MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": t["to_depts"], "subject": "TEST: the Council's decision that cites the ticket",
               "body": {"decision": "Do it: the change of the test.", "why": "TEST: the Council's word the INVEST gate reads (execute._start).", "memos_cited": ["M-ABC123"],
                        "lever_class": t["body"]["lever_class"], "tickets": [t["id"]], "owner_approval": False}})      # the INVEST block passes on the citing DO; _council_gate then sends it to him
    assert "cannot be read" in EXE._council_gate({"id": t["id"], "decision_ref": "M-NOWHERE001"}, st())
    assert EXE.apply(MEM.get(t["id"]), now=NOW()) == "awaiting_owner"


def test_a_strategy_decision_is_recognised_and_one_that_names_nothing_waits():
    """RULINGS_U3d 1: a ref that names a row of Strategy's Decisions tab is Strategy's own record (the candidate check follows, unchanged); the same ref
    with no such row and no stored memo waits for him."""
    assert "cannot be read" in EXE._council_gate({"id": "T-DEC1", "decision_ref": "DEC-nowhere01"}, st())
    st().append(STR.TAB, [{"id": "DEC-nowhere01", "ts": core.iso(), "rule": "T", "key": "SHORTS_PER_MONTH", "old": "12", "new": "13", "state": "decided"}])
    assert EXE._council_gate({"id": "T-DEC1", "decision_ref": "DEC-nowhere01"}, st()) == ""


# ---- RULINGS_U3j 5a, READERS_B6b_sf 4, READERS_B6b_tg TG2 and TG6 (job FIX-B6b-f) ----
def test_a_ticket_that_names_a_memo_that_is_no_decision_waits_for_him():
    """RULINGS_U3j 5a: only a stored DECISION memo (or a Strategy decision) passes the gate; a stored assessment memo's id fails closed."""
    core.set_setting("STRATEGY_ON", "FALSE"); _r, a = am("technique", "test")
    assert "cannot be read" in EXE._council_gate({"id": "T-X1", "decision_ref": a["id"]}, st())
    d = MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": ["D4"], "subject": "TEST: the Council's decision behind the ticket",
                   "body": {"decision": "Try the idea as a test of the rulebook.", "why": "TEST: the set-up of a stored decision.", "memos_cited": ["M-ABC123"], "lever_class": "A", "tickets": [], "owner_approval": False}})
    assert "cannot be read" not in EXE._council_gate({"id": "T-X2", "decision_ref": d["id"]}, st())


def test_a_council_log_that_cannot_be_written_leaves_the_void_memo_open(monkeypatch):
    """READERS_B6b_sf 4: a lifted void memo is closed only after the Council_Log write - a write that fails fails the session and the memo stays open."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        if role == "council_claude": raise RuntimeError("the judge is down")
        return real(role, system, prompt, **kw)
    monkeypatch.setattr(M, "ask", ask)
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("PLAYBOOK_ON", "TRUE")
    _r, a = am("technique", "test"); round_()
    pm = [m for m in MEM.rows() if m["type"] == "problem_memo" and m["from_dept"] == "C" and m["dedupe_key"] == "council|void"][0]
    MEM.watchdog(now=NOW() + 3 * H)
    for s in st().rows("Sessions"):
        if s.get("dept") == "C" and s.get("trigger") == "session": st().update("Sessions", "id", s["id"], {"started": core.iso(NOW() - 21 * H)})
    monkeypatch.setattr(M, "ask", real)
    kind = type(st()); real_append = kind.append
    def append(self, tab, rows, *x, **k):
        if tab == "Council_Log": raise OSError("the sheet is gone")
        return real_append(self, tab, rows, *x, **k)
    monkeypatch.setattr(kind, "append", append); round_()
    assert MEM.get(pm["id"])["status"] != "resolved"


def test_an_idea_nothing_can_make_is_a_no_change_with_drafting_off(monkeypatch):
    """READERS_B6b_tg TG2: with drafting off the memo idea has a plain option the engine refuses: decided at once as a no change (basis "engine"), never waiting for ever."""
    core.set_setting("STRATEGY_ON", "FALSE"); core.set_setting("COUNCIL_DIVERGE_ON", "FALSE")
    monkeypatch.setattr(EXE, "dry_run", lambda t, st, now: ("the engine cannot make it", None))
    a = cm("idea", "c1"); round_()
    assert decisions()[0]["links"]["basis"] == "engine" and MEM.get(a["id"])["status"] == "resolved"


def test_a_gate_refusal_defers_the_memo_with_the_gates_words(monkeypatch):
    """READERS_B6b_tg TG6: the act on the memo of an idea the pre-gate refuses says why (the gate's own words)."""
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); policy_item()
    real = COUNCIL._checked
    monkeypatch.setattr(COUNCIL, "_checked", lambda ms, now: ["TEST: the gate refuses a decision that files a trial"]
                        if any(m.get("type") == "decision_memo" and "candidate" in (m.get("links") or {}) for m in ms) else real(ms, now))
    seen = ideas_out(monkeypatch); _r, a = am("technique", "test", web=True); round_()
    assert seen[-1]["acts"][a["id"]][0] == "deferred" and seen[-1]["acts"][a["id"]][1].startswith("refused by the memo write gate")


def test_an_approved_council_ticket_past_its_deadline_is_flagged_again():
    """READERS_B6b_tg TG4: after his APPROVE the ticket is no longer awaiting him - the owner_has_it exemption ends and the late ticket is named again."""
    core.set_setting("STRATEGY_ON", "FALSE"); cm("idea", "c1", cost=400); round_()
    tid = decisions()[0]["body"]["tickets"][0]; EXE.engine_tick(); t = MEM.get(tid)
    EXE._on_answer({}, f"APPROVE {tid}"); t = MEM.get(tid)
    later = core.parse_iso(t["sla_due"]) + dt.timedelta(hours=EXE.GRACE_H + 3)
    assert any("past its deadline" in p for p in EXE.decision_issues(now=later)[0] if tid in p), (MEM.get(tid)["status"], MEM.get(tid)["level"], MEM.get(tid)["owner_notified"], EXE._get(tid, st())["state"])
