"""v12 B6b step 5 - the options of an idea; Strategy's seat: an idea becomes an option only in a form the engine can make (a rulebook trial where
the rulebook can run it, else a technique marked as a test, a world-building idea as canon by ticket); a trial is filed in Strategy's arm book, only
with the YouTube page, the day and the sentence it stands on (RULINGS_U2d 1), and a costly one is filed like any other (F-FIX-U2b); Strategy's
portfolio, his own cells and a key under his hand are never the Council's. No clock: times are passed."""
import datetime as dt, json
import pytest
from whatifs import core
from whatifs.org import memos as MEM, palace as PAL, execute as EXE, strategy as STR
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); yield

def st(): return core.store()
def today(): return core.iso()[:10]
def ev(): return [{"source": "Feature_Ledger row", "date": today(), "type": "own data", "finding": "the check failed with a 74 second gap"}]
def web(url="https://www.example.org/retention-study", finding="the open that asks the title's question held more viewers", typ="measured", day=None):
    return {"source": "a study of openings", "url": url, "date": day or today(), "type": typ, "finding": finding}
RULE = "Open on the question the title asks within the first ten seconds."
Q = "TEST: the sentence a filer would quote from the policy page."
URL = "https://support.google.com/youtube/answer/1311392"
DID = "M-TESTDEC01"

def rm(depts=("D4",), metric="ret30", evidence=None, key="r1", cost=0):
    """A research memo with one prediction and (unless `evidence` is given) dated https evidence."""
    rb = {"question": f"Does the finding {key} hold for the show?", "findings": [f"The measured finding {key} holds for a channel like ours. [example.org]"], "confidence": 0.7,
          "proposed_actions": [RULE + " -> predicts ret30 up"], "expected_impact": "higher 30-second retention", "target_depts": list(depts), "kind": "technique",
          "evidence_ceiling": 10, "predictions": [{"action": 0, "metric": metric, "direction": "up", "horizon_videos": 2}], "cases": [{"action": 0, "number": "long_hours_per_video_28d", "by": "more watch hours per long video", "horizon_videos": 2}]}      # v12 B10 K8c
    if cost: rb["cost_inr"] = cost
    return MEM.write({"type": "research_memo", "from_dept": "D2", "to_depts": ["D3"], "subject": f"Research {key}: a technique question",
                      "evidence": (ev() + [web()]) if evidence is None else evidence, "body": rb, "owner_visible": False, "dedupe_key": f"research|{key}"})

def idea(r):
    """The Board's "test" on `r`, read the way the session reads it (the assessment is only read here, never written)."""
    a = {"id": "M-A" + r["id"][2:], "type": "assessment_memo", "urgency": "P2", "body": {"memo_ref": r["id"], "verdict": "test"}}
    return COUNCIL.idea_of(a, {r["id"]: r})

def creative(kind, key="c1"):
    m = MEM.write({"type": "creative_memo", "from_dept": "D5", "to_depts": ["C"], "subject": f"A {kind} from the packager {key}",
                   "body": {"idea": f"Open every case file on a single object the viewer sees first ({kind} {key}).", "kind": kind, "rationale": "The owner named objects as a breakout flavour."},
                   "owner_visible": False, "dedupe_key": f"creative|{key}"})
    return COUNCIL.idea_of(m, {})

POLICY = {"kind": "policy_rule", "title": "YouTube's rule on inauthentic content", "summary": "YouTube demonetises mass-produced, repetitive content (its own Help page).",
          "departments": ["D4"], "stages": ["all"], "topic_tags": ["policy", "youtube"], "priority": 2}
def policy_item(key="policy|yt", url=URL + "?hl=en", day=None, finding=Q):
    return PAL.add(dict(POLICY, key=key, evidence=[{"source": "YouTube Help", "url": url, "date": day or today(), "type": "official", "finding": finding}]), "council", status="accepted")

def applied(t):
    """Write the ticket, then the Council's decision that cites it (v12 B10 K8e: in real mode the session always writes it, and the INVEST gate reads its word, execute._start), then apply."""
    w = MEM.write(t)
    MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": w["to_depts"], "subject": "TEST: the Council's decision that cites the ticket",
               "body": {"decision": "Do it: the change of the test.", "why": "TEST: the Council's word the INVEST gate reads (execute._start).", "memos_cited": ["M-ABC123"],
                        "lever_class": w["body"]["lever_class"], "tickets": [w["id"]], "owner_approval": False}})
    return EXE.apply(w)
def stored_did():
    """The id of a STORED Council decision memo under the Council's limit (built like tests/test_v12_exec.py:500-504): a Council ticket always has its
    stored decision, and a ticket whose decision memo cannot be read waits for his OK (RULINGS_U2l X2 - a set-up change)."""
    return MEM.write({"type": "decision_memo", "from_dept": "C", "to_depts": ["D4"], "subject": "TEST: the Council's decision behind the ticket",
                      "body": {"decision": "Try the idea as a test of the rulebook.", "why": "TEST: the set-up of a stored decision.", "memos_cited": ["M-ABC123"],
                               "lever_class": "A", "tickets": [], "owner_approval": False}})["id"]


def test_a_research_idea_is_a_rulebook_trial_when_the_rulebook_can_run_it():
    now = core.now_utc(); it = idea(rm())
    opt = COUNCIL.plain(it, now)
    assert (opt["form"], opt["role"], opt["metric"], opt["source_url"]) == ("trial", "writer", "open", "https://www.example.org/retention-study") and opt["rule"] == RULE
    core.set_setting("STRATEGY_ON", "TRUE"); policy_item(url=URL)
    t, cand, why = COUNCIL.compile_(it, opt, DID, st(), now)
    assert t is None and why == "" and cand["policy"] == {"url": URL, "date": today(), "sentence": Q}
    row = STR.file(cand, now)
    assert row["state"] == "filed" and json.loads(row["policy"]) == cand["policy"]
    core.set_setting("STRATEGY_ON", "FALSE")
    t, cand, why = COUNCIL.compile_(it, opt, DID, st(), now)
    assert cand is None and why == "" and t["body"]["lever_class"] == "C" and t["to_depts"] == ["D4"] and t["body"]["target"] == "playbook:writer"
    assert EXE.dry_run(dict(t, id=MEM.id_for(t, st(), now)), st(), now)[0] == ""


def test_a_trial_carries_the_page_the_day_and_the_sentence_or_is_not_filed():
    now = core.now_utc(); core.set_setting("STRATEGY_ON", "TRUE")
    it = idea(rm()); opt = COUNCIL.plain(it, now); assert opt["form"] == "trial"
    t, cand, why = COUNCIL.compile_(it, opt, DID, st(), now)                                                     # (a) nothing to read
    assert (t, cand) == (None, None) and "no reading of a YouTube policy page" in why and st().rows(STR.CAND) == []
    nothing = web(url=URL, finding="no quoted text returned by the search tool", typ="official")                  # (b) a reading of nothing
    assert COUNCIL.compile_(dict(it, evidence=it["evidence"] + [nothing]), opt, DID, st(), now)[1] is None
    video = web(url="https://www.youtube.com/watch?v=abc", finding="quote: " + Q, typ="official")                  # (c) a video is no policy page
    assert COUNCIL.compile_(dict(it, evidence=it["evidence"] + [video]), opt, DID, st(), now)[1] is None
    own = web(url=URL, finding="quote: " + Q, typ="official")                                                     # (d) the idea's own quoted page
    mine = dict(it, evidence=it["evidence"] + [own])
    t, cand, why = COUNCIL.compile_(mine, opt, DID, st(), now)
    assert t is None and why == "" and cand["policy"] == {"url": URL, "date": own["date"][:10], "sentence": Q} and STR.file(cand, now)["state"] == "filed"
    other = "https://support.google.com/youtube/answer/2801973"; yday = (now - dt.timedelta(days=1)).date().isoformat()   # (e) the Palace's reading
    policy_item(key="policy|old", url=other, day=yday)
    assert COUNCIL.compile_(mine, opt, DID, st(), now)[1]["policy"]["url"] == URL                                 # the idea's own wins
    assert COUNCIL.policy_of(it, st(), now) == {"url": other, "date": yday, "sentence": Q}
    newer = policy_item(key="policy|new", url=URL + "?hl=en-GB")
    assert COUNCIL.policy_of(it, st(), now) == {"url": URL + "?hl=en-GB", "date": today(), "sentence": Q}         # the newest
    PAL.transition(newer["id"], "retired", "council", "TEST: the newer reading is retired by the test")
    assert COUNCIL.policy_of(it, st(), now)["url"] == other                                                       # a retired item is not servable
    core.set_setting("STRATEGY_ON", "FALSE")                                                                      # (f) Strategy off: the Council's own ticket
    t, cand, why = COUNCIL.compile_(dict(it, evidence=[]), opt, DID, st(), now)
    assert cand is None and why == "" and t["body"]["lever_class"] == "C"


def test_an_idea_the_rulebook_cannot_run_is_a_palace_test():
    now = core.now_utc(); did = stored_did()          # RULINGS_U2l X2: a set-up change
    for i, r in enumerate((rm(evidence=ev(), key="n1"), rm(depts=("D7",), key="n2"), rm(metric="joke_density", key="n3"))):
        it = idea(r); opt = COUNCIL.plain(it, now)
        assert (opt["form"], opt["as"], opt["item"]["kind"]) == ("knowledge", "test", "technique") and "council-test" in opt["item"]["topic_tags"]
        t, cand, why = COUNCIL.compile_(it, opt, did, st(), now)
        assert why == "" and cand is None and t["body"]["lever_class"] == "A", why
        assert applied(t) == "applied" and PAL.get(PAL.item_id(opt["item"]["key"]))["status"] == "testing"


def test_a_world_building_idea_is_canon_by_ticket_and_any_other_idea_is_a_test():
    now = core.now_utc(); did = stored_did()          # RULINGS_U2l X2: a set-up change
    it = creative("world_building"); opt = COUNCIL.plain(it, now)
    assert opt["form"] == "canon" and opt["item"]["kind"] == "world_canon"
    t, cand, why = COUNCIL.compile_(it, opt, did, st(), now)
    assert why == "" and t["body"]["lever_class"] == "A" and applied(t) == "applied" and PAL.get(PAL.item_id(opt["item"]["key"]))["status"] == "accepted"
    for k in ("idea", "experiment", "bank"):
        opt = COUNCIL.plain(creative(k, key=k), now)
        assert (opt["form"], opt["as"], opt["item"]["departments"]) == ("knowledge", "test", ["D5"])


def test_a_rule_the_rulebook_already_holds_does_not_compile():
    now = core.now_utc(); core.set_setting("STRATEGY_ON", "TRUE"); policy_item(url=URL)
    st().append("Playbook", [{"rule_id": "PB-HELD", "department": "writer", "rule": RULE, "metric": "open", "source": "https://www.example.org/retention-study", "status": "trial", "plays_on": 0, "sum_on": 0}])
    it = idea(rm()); t, cand, why = COUNCIL.compile_(it, COUNCIL.plain(it, now), DID, st(), now)
    assert (t, cand) == (None, None) and "repeats an existing rule" in why


def test_strategys_levers_and_his_are_never_the_councils():
    now = core.now_utc(); s = lambda k: COUNCIL._strategy_says({"form": "setting", "key": k, "value": "1"}, st(), now)
    assert s(STR.PORTFOLIO[0]) != "" and s(STR.OWNER_ONLY[0]) != "" and s("REHOOK_MAX_GAP_SEC") == ""
    core.set_setting("STRATEGY_ON", "FALSE")
    assert "Strategy's own lever" in s(STR.PORTFOLIO[0])                         # refused by what it is, not only by a hand on it
    core.set_setting("STRATEGY_ON", "TRUE"); STR.hand("REHOOK_MAX_GAP_SEC", "60", now)
    assert "by hand" in s("REHOOK_MAX_GAP_SEC") and s("REHOOK_MAX_GAP_SEC") == "he set it by hand: nothing moves it while his hand is on it"
    later = now + dt.timedelta(days=float(core.S("STRATEGY_UNDO_FREEZE_DAYS", float)) + 1)
    assert COUNCIL._strategy_says({"form": "setting", "key": "REHOOK_MAX_GAP_SEC", "value": "1"}, st(), later) == ""


def test_a_costly_trial_is_filed_with_strategy_and_never_a_ticket_of_the_councils():
    now = core.now_utc(); core.set_setting("STRATEGY_ON", "TRUE"); policy_item(url=URL)
    it = idea(rm(cost=300))
    opt = dict(COUNCIL.plain(it, now), owner="it would cost about Rs 300 a month, above the Council's own limit")
    t, cand, why = COUNCIL.compile_(it, opt, DID, st(), now)
    assert t is None and why == "" and cand["how"]["owner"] == opt["owner"] and STR.file(cand, now)["state"] == "filed"
    core.set_setting("STRATEGY_ON", "FALSE")
    t, cand, why = COUNCIL.compile_(it, opt, DID, st(), now)
    assert cand is None and why == "" and t["body"]["lever_class"] == "C"


def test_a_palace_reading_with_no_quoted_text_is_no_reading():
    """RULINGS_U2e (i): the search tool's "no quoted text returned by the search tool" in a policy_rule's evidence is no sentence - the trial is refused."""
    now = core.now_utc(); core.set_setting("STRATEGY_ON", "TRUE")
    it = idea(rm()); opt = COUNCIL.plain(it, now)
    PAL.add(dict(POLICY, key="policy|none", evidence=[{"source": "YouTube Help", "url": URL, "date": today(), "type": "official", "finding": "no quoted text returned by the search tool"}]),
            "council", status="accepted")
    assert COUNCIL.policy_of(it, st(), now) is None
    t, cand, why = COUNCIL.compile_(it, opt, DID, st(), now)
    assert (t, cand) == (None, None) and "no reading of a YouTube policy page" in why
    policy_item(key="policy|quoted", url=URL, finding="quote: " + Q)                                              # RULINGS_U2f 2: the sentence, without "quote: "
    assert COUNCIL.policy_of(it, st(), now) == {"url": URL, "date": today(), "sentence": Q}


def test_the_palace_reading_comes_from_the_items_own_record(monkeypatch):
    """RULINGS_U2f item 2: the sentence is read from the item's own record (`PAL.body`) - the index row keeps no finding; a record that cannot be read is
    no reading, and the next readable rule still gives one; nothing raises."""
    now = core.now_utc(); it = idea(rm())
    q1, q2 = "TEST: the newer sentence a filer would quote.", "TEST: the older sentence a filer would quote."
    other = "https://support.google.com/youtube/answer/2801973"; yday = (now - dt.timedelta(days=1)).date().isoformat()
    a = policy_item(key="policy|q1", url=URL, finding="quote: " + q1)
    b = policy_item(key="policy|q2", url=other, day=yday, finding=q2)
    assert COUNCIL.policy_of(it, st(), now) == {"url": URL, "date": today(), "sentence": q1}
    real = PAL.body
    def unreadable(ids):
        def body(iid, s=None):
            if iid in ids: raise RuntimeError(f"TEST: the record of {iid} could not be fetched")
            return real(iid, s)
        return body
    monkeypatch.setattr(PAL, "body", unreadable({a["id"]}))
    assert COUNCIL.policy_of(it, st(), now) == {"url": other, "date": yday, "sentence": q2}
    monkeypatch.setattr(PAL, "body", unreadable({a["id"], b["id"]}))
    assert COUNCIL.policy_of(it, st(), now) is None


def test_the_policy_reading_asks_the_palaces_guard_and_the_review_day():
    """RULINGS_U1h 3 (the same table as V5's): a reading is a policy rule the Palace may serve AND whose review day has not passed."""
    now = core.now_utc(); it = idea(rm())
    a = policy_item(key="policy|guard", url=URL, finding="quote: " + Q)
    assert COUNCIL.policy_of(it, st(), now) == {"url": URL, "date": today(), "sentence": Q}                        # (i) as planted
    late = core.parse_iso(PAL.get(a["id"])["review_by"]) + dt.timedelta(days=1)
    assert COUNCIL.policy_of(it, st(), late) is None                                                              # (ii) past its review day
    st().update(PAL.TAB, "id", a["id"], {"superseded_by": "x"})                                                   # (iii) a supersede whose status write was lost
    assert COUNCIL.policy_of(it, st(), now) is None
    other = "https://support.google.com/youtube/answer/2801973"; q2 = "TEST: the sentence of the rule that replaced it."   # (iv) properly superseded
    old = policy_item(key="policy|old-rule", url=URL + "?hl=en-GB", finding="quote: " + Q)
    PAL.supersede(old["id"], dict(POLICY, key="policy|new-rule", evidence=[{"source": "YouTube Help", "url": other, "date": today(), "type": "official", "finding": "quote: " + q2}]),
                  "council", "TEST: the rule is replaced")
    assert COUNCIL.policy_of(it, st(), now) == {"url": other, "date": today(), "sentence": q2}
