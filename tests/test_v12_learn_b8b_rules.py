"""v12 B8b steps 5 and 8 (DESIGN_B8b, section 2b) - a doctor-note type that repeats is filed ONCE at Strategy's one door with the policy reading B6b uses, and the
door takes only a page of YouTube's own about its rules. Planted Doctor_Notes rows, a planted Palace policy item, fixed times passed in (no clock, no unseeded
randomness), fake mode, no keys, no network."""
import datetime as dt, json, re
import pytest
from whatifs import core, playbook as PB
from whatifs.core import store, iso
from whatifs.org import learning as LRN, palace as PAL, strategy as STR

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
URL = "https://support.google.com/youtube/answer/1311392"
Q = "TEST: the sentence a filer would quote from the policy page."
READING = {"url": URL, "date": "2026-11-20", "sentence": Q}
POLICY = {"kind": "policy_rule", "title": "YouTube's rule on inauthentic content", "summary": "YouTube demonetises mass-produced, repetitive content (its own Help page).",
          "departments": ["D4"], "stages": ["all"], "topic_tags": ["policy", "youtube"], "priority": 2}
T = "unpaid_setup"


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def policy_item(key="policy|yt", finding="quote: " + Q, url=URL):
    """The Palace item of RULINGS_U2d 4: a policy_rule whose evidence is a page of YouTube's own, the day read and the sentence."""
    return PAL.add(dict(POLICY, key=key, evidence=[{"source": "YouTube Help", "url": url, "date": "2026-11-20", "type": "official", "finding": finding}]), "council", status="accepted")


def say(ep, t=T, n=1, ago=1):
    """n notes of type t on ONE script, logged `ago` days before NOW."""
    LRN.notes(ep, [{"type": t, "note": f"note {k} of {t}", "beat": str(k)} for k in range(n)], "fable", now=NOW - ago * DAY)


def three(t=T, eps=("E1", "E2", "E3")):
    for ep in eps: say(ep, t)


def cands(): return store().rows("Candidates")


# ------------------------------------------------------------------ step 5: the count
def test_five_notes_on_one_script_are_one_script():
    policy_item(); say("E1", n=5); say("E2")
    assert LRN.note_rules(store(), NOW)["filed"] == [] and cands() == []                    # two scripts, seven notes: not three
    say("E3"); assert LRN.note_rules(store(), NOW)["filed"] == [T] and len(cands()) == 1


def test_other_and_none_are_never_a_rule():
    policy_item()
    for ep in ("E1", "E2", "E3", "E4", "E5"): say(ep, "other", n=2)
    for ep in ("E6", "E7", "E8"): LRN.notes(ep, [], "fable", now=NOW - DAY)                  # a clean script: one row of type "none"
    assert {r["type"] for r in store().rows("Doctor_Notes")} == {"other", "none"}
    assert LRN.note_rules(store(), NOW) == {"filed": [], "waiting": [], "exam": []} and cands() == []
    assert any("doctor notes of a type the list cannot name: on 5 scripts of the last 28 days" == x for x in LRN.summary(store(), NOW))     # D10 sees a list grown too small


def test_a_type_is_a_candidate_only_from_three_scripts():
    policy_item(); say("E1"); say("E2"); say("E3", ago=40)                                  # the third script's note is older than DOCTOR_NOTE_DAYS
    assert LRN.note_rules(store(), NOW)["filed"] == [] and cands() == []
    say("E4"); assert LRN.note_rules(store(), NOW)["filed"] == [T]
    r = cands()[0]; src = json.loads(r["sources"])
    assert [s["url"] for s in src] == ["sheet:Doctor_Notes/E1", "sheet:Doctor_Notes/E2", "sheet:Doctor_Notes/E4"] and all(s["date"] == "2026-11-30" for s in src)


def test_a_doctor_rule_passes_the_rulebooks_own_gate_and_runs():
    """REV2 1, driven to the END as tests/test_v12_strategy.py 770-790 and tests/test_v12_learn_14.py drive their candidates: filed at the one door with the Palace's
    reading -> trial_move -> decide_trial -> the executor's vet takes the sheet link of a rule typed in code -> the arm stands as a trial -> a verified ticket -> the
    candidate is "running since" and the type is graduated."""
    from whatifs.org import memos as MEMO, execute as EX
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); PB.ensure_seed()
    policy_item(); three(); LRN.note_rules(store(), NOW)
    r = cands()[0]; assert r["state"] == "filed" and r["kind"] == "machine" and r["title"] == f"doctor note: {T}" and json.loads(r["policy"]) == READING
    assert STR.trial_move(NOW)["id"] == r["id"] and not LRN.graduated(T, store())
    row, memo = STR.decide_trial(STR.trial_move(NOW), NOW); MEMO.write(memo)
    assert memo["to_depts"] == ["D4"] and memo["body"]["target"] == "playbook:writer" and memo["body"]["value"]["rule"] == LRN.NOTE_RULES[T] and row["ticket"]
    EX.apply(MEMO.get(row["ticket"]), now=NOW)
    t = EX._get(row["ticket"], store()); assert t["state"] == "applied", t
    arm = next(x for x in PB.rows() if x["rule_id"] == t["new"]); assert arm["status"] == "trial" and arm["rule"] == LRN.NOTE_RULES[T] and arm["source"].startswith("sheet:Doctor_Notes/E")
    assert arm["evidence"] == "plausible"                                                    # never 'official': the page says nothing about the rule
    store().update("Tickets", "id", row["ticket"], {"state": "verified", "note": "verified"})
    STR.settle(NOW + dt.timedelta(hours=2)); assert re.fullmatch(r"running since \d{4}-\d{2}-\d{2}", cands()[0]["state"]), cands()[0]
    assert LRN.graduated(T, store())


def test_a_type_is_filed_once():
    policy_item(); three()
    assert LRN.note_rules(store(), NOW)["filed"] == [T]
    assert LRN.note_rules(store(), NOW + DAY)["filed"] == [] and len(cands()) == 1           # the same id twice is a no-op, and a filed type is not even handed to the door


def test_without_a_policy_reading_nothing_is_filed_and_the_next_run_files_it():
    three()
    assert LRN.note_rules(store(), NOW) == {"filed": [], "waiting": [T], "exam": []} and cands() == []
    assert "doctor note unpaid_setup: on 3 scripts, not filed - no reading of a YouTube policy page stands in the Palace" in LRN.summary(store(), NOW)
    policy_item(key="policy|none", finding="no quoted text returned by the search tool")      # REV2 2's leg: a finding that is no sentence is no reading
    assert LRN.note_rules(store(), NOW)["waiting"] == [T] and cands() == []
    policy_item(key="policy|quoted", finding="quote: " + Q)
    assert LRN.note_rules(store(), NOW + DAY)["filed"] == [T] and len(cands()) == 1
    assert json.loads(cands()[0]["policy"])["sentence"] == Q                                 # the sentence, without "quote: "


def test_a_type_is_graduated_only_while_its_trial_runs():
    store().append("Candidates", [{"id": "C-1", "ts": iso(NOW), "kind": "machine", "title": f"doctor note: {T}", "how": "{}", "sources": "[]", "policy": "{}",
                                   "filed_by": "D10", "state": "filed", "ticket": "", "note": ""}])
    for s in ("filed", "trial", "dropped: x", "refused: no policy reading"):
        store().update("Candidates", "id", "C-1", {"state": s}); assert LRN.graduated(T, store()) is False, s
    store().update("Candidates", "id", "C-1", {"state": "running since 2026-12-01"}); assert LRN.graduated(T, store()) is True
    assert LRN.graduated("slow_beat", store()) is False                                      # another type's row is not this type's


def test_a_models_rule_with_a_sheet_address_is_still_refused():
    """REV2 1: `own` is the closed list typed in code; a model's rule can never claim the sheet-address exemption."""
    rule = "Open every story on the stake before any background is given."
    c = [{"rule": rule, "department": "writer", "metric": "hold", "source_url": "sheet:Doctor_Notes/x", "evidence": "e", "why": "w"}]
    ok, bad = PB.vet(c, [], iso(NOW)); assert not ok and bad[0][1] == "no source link"
    ok, bad = PB.vet(c, [], iso(NOW), own=(rule,)); assert len(ok) == 1 and not bad
    mine = LRN.NOTE_RULES[T]; ok, bad = PB.vet([dict(c[0], rule=mine)], [], iso(NOW), own=tuple(LRN.NOTE_RULES.values())); assert len(ok) == 1 and not bad and ok[0]["evidence"] == "plausible"


# ------------------------------------------------------------------ step 5, mine: step 7's exam is filed by note_rules (J10's NEEDS RULING 3)
def test_a_running_rule_gets_its_exam_once_and_a_waiting_one_none():
    store().append("Candidates", [{"id": "C-1", "ts": iso(NOW), "kind": "machine", "title": f"doctor note: {T}", "how": "{}", "sources": "[]", "policy": "{}",
                                   "filed_by": "D10", "state": "running since 2026-12-01", "ticket": "", "note": ""},
                                  {"id": "C-2", "ts": iso(NOW), "kind": "machine", "title": "doctor note: slow_beat", "how": "{}", "sources": "[]", "policy": "{}",
                                   "filed_by": "D10", "state": "filed", "ticket": "", "note": ""}])
    assert LRN.note_rules(store(), NOW)["exam"] == [T] and LRN.note_rules(store(), NOW + DAY)["exam"] == []
    cs = [c for c in store().rows("Docket") if c["ref"].startswith("note:")]
    assert len(cs) == 1 and cs[0]["ref"] == f"note:{T}" and cs[0]["reading"] == "note_rate" and cs[0]["metric"] == "note_rate" and cs[0]["direction"] == "down"
    assert int(cs[0]["min_n"]) == int(core.S("DOCTOR_NOTE_MIN_N", int)) and cs[0]["kind"] == "question"


# ------------------------------------------------------------------ step 8: the door takes only a page about YouTube's rules
def _filed_with(url, n):
    return STR.file({"kind": "machine", "title": f"A rule {n}", "sources": [{"url": "sheet:Doctor_Notes/E1", "date": "2026-11-20"}], "policy": dict(READING, url=url), "filed_by": "test",
                     "how": {"lever_class": "C", "target": "playbook:writer", "value": {"rule": LRN.NOTE_RULES[T], "metric": "hold"}}}, NOW)


def test_a_watch_page_a_channel_or_a_search_is_no_policy_reading():
    bad = ["https://www.youtube.com/watch?v=abc", "https://www.youtube.com/@somechannel", "https://www.youtube.com/results?search_query=policy", "https://www.youtube.com/shorts/abc",
           "https://www.youtube.com/howyoutubeworksX/a", "https://support.google.com/adsense/answer/1"]
    for n, u in enumerate(bad):
        assert STR.policy_read(dict(READING, url=u)) is None, u
        assert _filed_with(u, n)["state"] == "refused: no policy reading", u
    good = ["https://support.google.com/youtube/answer/72431", "https://www.youtube.com/howyoutubeworks/policies/community-guidelines/", "https://blog.youtube/news-and-events/a-post"]
    for n, u in enumerate(good):
        assert STR.policy_read(dict(READING, url=u)) == dict(READING, url=u), u
        assert _filed_with(u, 100 + n)["state"] == "filed", u
    from whatifs.org import council as CNL
    assert CNL.POLICY_PAGES is STR.POLICY_PAGES                                               # never two lists


# ------------------------------------------------------------------ RUL-GJ2 J11-1: a refusal for room is a wait, not a verdict on the rule
def _slots(n):
    """The first n rows of the rulebook stand as trials, the rest of the first three do not."""
    for i, r in enumerate(PB.rows()[:3]): store().update("Playbook", "rule_id", r["rule_id"], {"status": "trial" if i < n else "active"})


def test_a_rule_refused_only_for_full_trial_slots_waits_and_is_filed_again():
    """RUL-GJ2 J11-1: (1) with every trial slot in use Strategy's door does not send a rulebook arm - it waits in the queue - while a candidate that is no
    rulebook arm is still taken; (2) a slot taken between the decision and the executor: the executor refuses for room, the decision is void, the SAME
    candidate is filed again (ticket cleared), no stuck memo, and once a slot is free and the gap has passed the door takes it again; (3) a refusal for any
    other reason still drops the candidate."""
    from whatifs.org import memos as MEMO, execute as EX
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("PLAYBOOK_ON", "TRUE"); PB.ensure_seed()
    policy_item(); three(); LRN.note_rules(store(), NOW)
    doc = cands()[0]; assert doc["state"] == "filed" and doc["kind"] == "machine" and json.loads(doc["how"])["target"].startswith("playbook:")
    # (1) three slots in use: the doctor rule waits, a candidate that is no rulebook arm is taken, a free slot lifts the wait
    _slots(3); assert STR.trial_move(NOW + DAY) is None
    store().append("Candidates", [{"id": "C-B", "ts": iso(NOW + DAY), "kind": "machine", "title": "a lever", "how": json.dumps({"lever_class": "B", "target": "SHORT_SHARE_S2", "value": "0.5"}),
                                   "sources": "[]", "policy": "{}", "filed_by": "test", "state": "filed", "ticket": "", "note": ""}])
    assert STR.trial_move(NOW + DAY)["id"] == "C-B"
    store().update("Candidates", "id", "C-B", {"state": "parked: taken out of this test"})
    _slots(2); assert STR.trial_move(NOW + DAY)["id"] == doc["id"]
    # (2) the race: decided with two slots used, a third trial stands before the executor runs
    row, memo = STR.decide_trial(STR.trial_move(NOW + DAY), NOW + DAY); MEMO.write(memo)
    _slots(3); EX.apply(MEMO.get(row["ticket"]), now=NOW + DAY)
    t = EX._get(row["ticket"], store()); assert t["state"] == "refused" and EX.SLOTS_FULL in t["note"], t
    STR.settle(NOW + DAY + 2 * dt.timedelta(hours=1))
    d = next(x for x in store().rows(STR.TAB) if x["id"] == row["id"]); assert d["state"] == "void", d
    c = next(x for x in cands() if x["id"] == doc["id"]); assert c["state"] == "filed" and c["ticket"] == "", c
    assert not [m for m in MEMO.find(store(), type="problem_memo", from_dept="D1") if str(m.get("dedupe_key")).startswith("strategy_stuck")]
    _slots(2); assert STR.trial_move(NOW + 30 * DAY)["id"] == doc["id"]
    # (3) a refusal for another reason (the rulebook refuses the arm: no source link) still drops the candidate
    other = STR.file({"kind": "machine", "title": "A rule with no source", "sources": [{"url": "sheet:Doctor_Notes/E1", "date": "2026-11-20"}], "policy": READING, "filed_by": "test",
                      "how": {"lever_class": "C", "target": "playbook:writer", "value": {"rule": "Open every story on the stake before any background is given.", "metric": "hold"}}}, NOW)
    row3, memo3 = STR.decide_trial(other, NOW + 31 * DAY); MEMO.write(memo3)
    EX.apply(MEMO.get(row3["ticket"]), now=NOW + 31 * DAY)
    t3 = EX._get(row3["ticket"], store()); assert t3["state"] == "refused" and EX.SLOTS_FULL not in t3["note"], t3
    STR.settle(NOW + 31 * DAY + dt.timedelta(hours=2))
    d3 = next(x for x in store().rows(STR.TAB) if x["id"] == row3["id"]); assert d3["state"] == "refused", d3
    c3 = next(x for x in cands() if x["id"] == other["id"]); assert c3["state"].startswith("dropped: the rulebook refuses the arm"), c3
