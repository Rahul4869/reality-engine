"""RED1 (4 Dec 2026): the offline stand-in director handed TWO lines on trial tries both, each in a shot of its own (whatifs/fakes.py fake_cite).
The red of 4 Dec: in the rehearsal's organisation cycle the researcher's first-shot trial and the Council's creative trial reached D6 in the same second;
the stand-in tried only the first-shot line, so the creative line was never cited and the engine rightly took it back (an open problem memo: sweep C red)."""
import json
import pytest
from whatifs import fakes as FK
from whatifs.org import cite as CITE

FIRST = "- [PI-0000000002] TESTING: Open the next shot plan on what the owner asked for ('the sea at night'): the first shot shows it before any other picture"
IDEA = "- [PI-0000000004] TESTING: Rehearsal idea of the organisation's cycle: open the deep-sea Short on the light going out, not on the title."
CALM = "- [PI-0000000001] ACCEPTED: keep the opening calm and quiet"

def _text(line): return line.split(": ", 1)[1]
def _ids(o): return [c["id"] for c in o.get("applied_items") or []]
def _sys(*lines): return "KNOWLEDGE PALACE\n" + "\n".join(lines) + "\n" + CITE.RULE

@pytest.mark.parametrize("order", ["first_shot_line_first", "idea_line_first"])
def test_two_lines_on_trial_are_both_tried_each_in_a_shot_of_its_own_and_both_cited(order):
    res = json.loads(FK.fake_reply("director", "There are 3 shots\n0: a line")); assert len(res["shots"]) == 3
    trials = [FIRST, IDEA] if order == "first_shot_line_first" else [IDEA, FIRST]
    out = FK.fake_cite(dict(res), _sys(CALM, *trials))
    assert [s["prompt"] for s in out["shots"][:2]] == [_text(FIRST)[:160], _text(IDEA)[:160]], [s["prompt"] for s in out["shots"]]      # the first-shot line keeps shot 0; the other takes shot 1
    assert out["shots"][2] == res["shots"][2] and [s["type"] for s in out["shots"]] == [s["type"] for s in res["shots"]]               # only the prompts of the tried shots change
    assert "PI-0000000002" in _ids(out) and "PI-0000000004" in _ids(out), _ids(out)                                                      # both lines it applied are cited
    assert res["shots"][1]["prompt"] == "A floating pillow over a city, shot 1"                                                           # the reply it was handed is not changed in place
    one = FK.fake_cite(dict(res, shots=res["shots"][:1]), _sys(CALM, *trials))                                                           # ONE shot: no shot is left for the second line
    assert [s["prompt"] for s in one["shots"]] == [_text(FIRST)[:160]] and "PI-0000000002" in _ids(one) and "PI-0000000004" not in _ids(one), _ids(one)      # not tried, never claimed
    other = "- [PI-0000000005] TESTING: Try a floating pillow over a city with a slow push in for the second picture"
    none = FK.fake_cite(dict(res), _sys(CALM, IDEA, other))                                                                               # no line names the first shot
    assert none["shots"] == res["shots"] and "PI-0000000004" not in _ids(none)                                                           # the shots stay as written (as tests/test_v12_creative.py pins for one such line)


def test_two_council_trials_served_to_d6_in_the_same_second_are_both_verified_and_neither_is_taken_back():
    """The road of the red, through the real engine: two Council trials (council._as_test, council._ticket) to D6 - the researcher's first-shot line and the
    rehearsal's creative idea - applied in one engine pass; then the stand-in director's next shot plans (as tools/rehearsal.py runs them). Before RED1 the
    creative trial was served three times, never cited, rolled back, and its problem memo stayed open (tools/sweep.py counts that as a failure)."""
    from whatifs import core, models as M
    from whatifs.org import council as COUNCIL, execute as EXE, memos as MEM, runner as RUN, wraps as WR, schemas as SC
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")
    own = ('QUESTION: The owner asked: "the sea at night" (meaning: open on the sea at night). What is the strongest evidence-backed way to deliver it in our show, '
           'and what could go wrong?\nKIND: owner\nTODAY: 2026-12-01\nWHAT WE ALREADY KNOW: nothing\n\nSearch, then return the JSON.')
    texts = {"research": json.loads(FK._fake_research(own))["proposed_actions"][0]["action"], "creative": _text(IDEA)}
    tks = {}
    for src, text in texts.items():
        it = COUNCIL._as_test({"ref": f"memo:M-RED1{src.upper()}", "title": text[:80], "depts": ["D6"], "src": src, "evidence": [], "cited": []}, text, core.now_utc())["item"]
        acc = "a later complete run of D6 is served the item (and cites it where its work carries the playbook)"
        tks[src] = MEM.write(COUNCIL._ticket(f"memo:M-RED1{src.upper()}", "A", "D6", f"palace:{it['key']}", dict(it, **{"as": "test"}), it["title"], acc, "retire the item", "", "P2"))
    EXE.engine_tick()
    assert {s: EXE._get(t["id"], core.store())["state"] for s, t in tks.items()} == {"research": "applied", "creative": "applied"}
    director = lambda b: M.ask("director", "DIRECTOR RULES", "Shot list for the next case.", fake_key="director").get("shots", [])
    for k in range(core.S("EXEC_VERIFY_RUNS", int)):
        RUN.work("D6", "plan", "", director, measure=WR.m_shots, key=f"red1: shot plan {k}"); EXE.engine_tick()
    rows = {s: EXE._get(t["id"], core.store()) for s, t in tks.items()}
    assert {s: r["state"] for s, r in rows.items()} == {"research": "verified", "creative": "verified"}, {s: (r["state"], r.get("note")) for s, r in rows.items()}
    back = [m["subject"] for m in MEM.rows() if m["type"] == "problem_memo" and m["status"] in SC.LIVE and str(m["subject"]).endswith("was taken back by the engine")]
    assert back == [], back
