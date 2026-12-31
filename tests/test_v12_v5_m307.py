"""v12 V5 step 12 (miss 307; launch pack): EVIDENCE FIRST - the cast as methods. Grimm argues from the strongest sourced evidence against, Vale from the best
support, the verdict follows the exhibits' own swings (a code check), and the point that decides it stands on a sourced exhibit. No keys, no network, no clock."""
import json
import pytest
from whatifs import core, contract as CT, show as SHOW, fakes, room as ROOM
from whatifs.sampler import draw as DRAW

@pytest.fixture(autouse=True)
def _evidence_on():
    core.set_setting("EVIDENCE_FIRST_ON", "TRUE")          # tests/conftest.py OLD_OBS runs every older test with it FALSE; this file judges it

def ex(i, kind="DATA", src="NOAA tide records, 2023"): return {"id": i, "kind": kind, "what": "w", "source": src, "credit": src, "objection": ""}
def sw(after, side, n): return {"after": after, "side": side, "n": n}
def plan(exhibits, swings, winner, detail="the tide tables"): return {"exhibits": exhibits, "meter_swings": swings, "verdict": {"winner": winner, "detail": detail, "style": ""}}

GOOD = plan([ex("A"), ex("B")], [sw("A", "grimm", 1), sw("B", "vale", 2)], "vale")
K1 = "each side must move the meter on an exhibit: Grimm on the strongest evidence against, Vale on the best support"
K3 = "the point that decides the verdict stands on no exhibit with a real source"

def test_a_plan_where_both_sides_argue_on_an_exhibit_and_the_meter_decides_passes():
    assert core.DEFAULTS["EVIDENCE_FIRST_ON"][0] == "TRUE" and SHOW.evidence_issues(GOOD) == []
    assert CT.p_evidence_first({"d": {"show_plan": GOOD}}) == (CT.PASS, "both sides argue on an exhibit, the verdict follows the meter, the deciding exhibit is sourced")
    grimm = plan([ex("A", "REAL_AGENCY", "ESA, 2021"), ex("B")], [sw("A", "grimm", 3), sw("B", "vale", 1)], "grimm")
    assert SHOW.evidence_issues(grimm) == []                  # Grimm may win - on an exhibit of a sourced kind

def test_vale_must_move_the_meter_on_an_exhibit():
    p = plan([ex("A"), ex("B")], [sw("A", "grimm", 2), sw("witness", "vale", 3)], "grimm")          # Vale moves it on the witness only: not on an exhibit
    assert SHOW.evidence_issues(p) == [K1]
    p2 = plan([ex("A"), ex("B")], [sw("A", "vale", 2), sw("witness", "grimm", 3)], "vale")          # and Grimm too
    assert SHOW.evidence_issues(p2) == [K1]
    r = CT.p_evidence_first({"d": {"show_plan": p}}); assert r[0] == CT.FAIL and K1 in r[1] and r[1].startswith("1 problem(s): ")

def test_a_verdict_against_the_meter_fails():
    p = plan([ex("A"), ex("B")], [sw("A", "vale", 1), sw("B", "grimm", 2)], "vale")                  # the exhibits' swings say grimm, the verdict says vale
    assert SHOW.evidence_issues(p) == ["the verdict says vale and the exhibits' swings say grimm"]

def test_a_deciding_exhibit_without_a_source_fails():
    p = plan([ex("A", "DATA", ""), ex("B")], [sw("A", "vale", 2), sw("B", "grimm", 1)], "vale")      # a DATA exhibit whose source is "", given to evidence_issues directly
    assert SHOW.evidence_issues(p) == [K3]
    assert SHOW.evidence_issues(plan([ex("A"), ex("B")], [sw("A", "vale", 2), sw("B", "grimm", 1)], "vale")) == []          # the same plan with the source: clean

def test_a_reconstruction_cannot_decide_a_verdict():
    p = plan([ex("A", "RECON", "artist's impression, 2020"), ex("B")], [sw("A", "vale", 3), sw("B", "grimm", 1)], "vale")
    assert SHOW.evidence_issues(p) == [K3]                  # the kind decides, whatever a reconstruction names as its source
    tie = plan([ex("A", "RECON", ""), ex("B")], [sw("A", "vale", 2), sw("B", "vale", 2), sw("B", "grimm", 1)], "vale")
    assert SHOW.evidence_issues(tie) == []                  # on a tie the LAST exhibit named by a swing toward the winner decides (B, sourced)

def test_a_split_verdict_needs_no_deciding_exhibit():
    p = plan([ex("A", "RECON", ""), ex("B", "RECON", "")], [sw("A", "grimm", 1), sw("B", "vale", 1)], "split", detail="")
    assert SHOW.evidence_issues(p) == []
    assert SHOW.evidence_issues(plan([ex("A"), ex("B")], [sw("A", "grimm", 1), sw("B", "vale", 1)], "split")) == []

def test_the_writers_brief_carries_the_rule_only_with_both_switches_on(setting):
    rule = SHOW.EVIDENCE_RULE
    assert rule == (" METHODS: Grimm argues from the strongest sourced evidence AGAINST the claim and Vale from the best sourced support FOR it - each moves the meter at least "
                    "once on an exhibit; the verdict goes to the side the meter favours; and the point that decides it stands on an exhibit of kind REAL_AGENCY or DATA with its real source.")
    b = SHOW.prompt_block([])
    assert b.index(SHOW.TRIAL_GRAMMAR) + len(SHOW.TRIAL_GRAMMAR) == b.index(rule)          # directly after TRIAL_GRAMMAR
    setting("EVIDENCE_FIRST_ON", "FALSE"); b = SHOW.prompt_block([]); assert rule not in b and SHOW.TRIAL_GRAMMAR in b
    setting("EVIDENCE_FIRST_ON", "TRUE"); setting("TRIAL_GRAMMAR_ON", "FALSE"); b = SHOW.prompt_block([]); assert rule not in b and SHOW.TRIAL_GRAMMAR not in b

def test_a_film_without_a_trial_is_not_applicable(setting):
    assert CT.p_evidence_first({"d": {}}) == (CT.NA, "no trial in this film") and CT.p_evidence_first({}) == (CT.NA, "no trial in this film")
    assert CT.p_evidence_first({"d": {"show_plan": {}}})[0] == CT.NA
    setting("TRIAL_GRAMMAR_ON", "FALSE"); assert CT.p_evidence_first({"d": {"show_plan": GOOD}}) == (CT.NA, "trial grammar off")
    setting("TRIAL_GRAMMAR_ON", "TRUE"); setting("EVIDENCE_FIRST_ON", "FALSE")
    bad = plan([ex("A")], [], "vale"); assert CT.p_evidence_first({"d": {"show_plan": bad}})[0] == CT.NA          # the switch off: the plan is not judged for it
    ids = [f[0] for f in CT.FEATURES]; assert ids.index("evidence_first") == ids.index("exhibits") + 1          # the row stands directly after exhibits, at the script gate
    assert dict((f[0], f[1]) for f in CT.FEATURES)["evidence_first"] == "script"

def test_the_fake_plan_passes():
    d = DRAW("EPM307", "collective"); ROOM.run_room(d, "EPM307")          # the rehearsal's and the sweep's road: the fake Showrunner's plan, validated, stored on the spine
    assert d["show_plan"] and d["show_plan"].get("fallback") is not True
    assert SHOW.evidence_issues(d["show_plan"]) == [] and CT.p_evidence_first({"d": d})[0] == CT.PASS

def test_the_fake_plan_is_as_built_with_the_switch_off(setting):
    """DEVIATION (TYPED_GJ_J1): the tree's fake plan already holds the second sourced DATA exhibit, the two swings and the verdict that typing point 4 asked for,
    so nothing in fakes.py moves; this pins it byte for byte, switch on or off."""
    for v in ("FALSE", "TRUE"):
        setting("EVIDENCE_FIRST_ON", v)
        sp = json.loads(fakes.fake_reply("showrunner", "x"))["show_plan"]
        assert [(e["id"], e["kind"], e.get("source")) for e in sp["exhibits"]] == [("A", "RECON", None), ("B", "DATA", "NASA Glenn Research Center"), ("C", "RECON", None)]
        assert sp["meter_swings"] == [{"after": "A", "side": "grimm", "n": 1}, {"after": "B", "side": "vale", "n": 2}] and sp["verdict"] == {"winner": "vale", "detail": "lift"}
    setting("EVIDENCE_FIRST_ON", "FALSE")
    assert CT.p_evidence_first({"d": {"show_plan": plan([ex("A")], [], "vale")}}) == (CT.NA, "evidence first off")

def test_a_verdict_mended_by_a_closing_swing_on_no_exhibit_fails():
    """REVIEW CHANGE 2 (c): `validate` makes the meter agree with the verdict by ADDING a closing swing after "verdict" that stands on no exhibit; K2 counts the
    exhibits' own swings, so the mended plan still fails."""
    raw = {"charge": "c", "defendant": "d", "intensity": 2, "exhibits": [{"kind": "DATA", "what": "a", "source": "NOAA, 2023", "objection": ""}, {"kind": "DATA", "what": "b", "source": "ESA, 2021", "objection": ""}],
           "meter_swings": [sw("A", "grimm", 2), sw("B", "vale", 1)], "verdict": {"winner": "vale", "detail": "the second exhibit"}, "clipbait_id": "A"}
    p, issues = SHOW.validate(raw, {}, [])
    assert any("meter swings did not add up to the verdict - repaired" in i for i in issues) and p["meter_swings"][-1]["after"] == "verdict"          # the repair happened
    assert SHOW._winner_of(SHOW.meter_total(p["meter_swings"])) == p["verdict"]["winner"] == "vale"          # and the whole meter now agrees with the verdict
    assert SHOW.evidence_issues(p) == ["the verdict says vale and the exhibits' swings say grimm"]          # but the exhibits' own swings do not
    r = CT.p_evidence_first({"d": {"show_plan": p}}); assert r[0] == CT.FAIL and "exhibits' swings say grimm" in r[1]

def test_a_preview_written_before_the_trial_grammar_is_not_applicable(setting):
    """RULING_GJ J1-2: evidence_first is a trial-grammar check like its siblings (exhibits, time_ladder, prototype, verdict_line): an owner-approved Script Preview
    written before TRIAL_GRAMMAR_SINCE could not know the grammar, so holding it would overrule his own approval."""
    import time as T
    setting("TRIAL_GRAMMAR_SINCE", core.iso())
    bad = plan([ex("A"), ex("B")], [sw("A", "grimm", 2), sw("witness", "vale", 3)], "grimm")          # fails K1: Vale moves the meter on the witness only
    assert SHOW.evidence_issues(bad) == [K1]
    old = {"from_preview": True, "preview_room_ts": T.time() - 86400 * 5, "show_plan": bad}
    assert CT.p_evidence_first({"d": old}) == (CT.NA, "owner-approved Script Preview written before the trial grammar")
    new = dict(old, preview_room_ts=T.time() + 60)                                                    # the same plan, the preview written after the cell
    r = CT.p_evidence_first({"d": new}); assert r[0] == CT.FAIL and K1 in r[1]


def test_the_deciding_exhibit_is_the_one_named_by_the_largest_swing_toward_the_winner():
    """FX-B (MG-B-TG 2): DESIGN_V5 'dec = the exhibit named by the largest swing of `on` toward `win` (the last on a tie)'. Every older plan had ONE swing toward the
    winner (or a tie), so a `dec` that took the last swing, or the smallest, passed every test; in these plans the winner has three swings and the order is varied."""
    a_recon = ex("A", "RECON", ""); b = ex("B"); c = ex("C")
    for swings in ([sw("A", "vale", 3), sw("B", "vale", 1), sw("C", "grimm", 1)],          # the unsourced reconstruction carries the verdict (3 against 1): it must fail, whether it comes first
                   [sw("B", "vale", 1), sw("A", "vale", 3), sw("C", "grimm", 1)],          # or second
                   [sw("B", "vale", 1), sw("C", "grimm", 1), sw("A", "vale", 3)]):         # or last
        assert SHOW.evidence_issues(plan([a_recon, b, c], swings, "vale")) == [K3], swings
    for swings in ([sw("A", "vale", 1), sw("B", "vale", 3), sw("C", "grimm", 1)],          # the sourced exhibit carries it (3 against 1): clean, wherever the small reconstruction swing stands
                   [sw("B", "vale", 3), sw("A", "vale", 1), sw("C", "grimm", 1)],
                   [sw("C", "grimm", 1), sw("B", "vale", 3), sw("A", "vale", 1)]):
        assert SHOW.evidence_issues(plan([a_recon, b, c], swings, "vale")) == [], swings

def test_the_owner_of_evidence_first_is_d4_the_writers():
    """FX-B (MG-B-TG 6): DESIGN_V5 step 12 names D4; `check_owner` answers D8 for a check it does not know, so a moved or lost key sent the problem memo to the wrong department."""
    from whatifs.org import registry as REG
    assert REG.CHECK_OWNER["evidence_first"] == "D4" and REG.check_owner("evidence_first") == "D4"
