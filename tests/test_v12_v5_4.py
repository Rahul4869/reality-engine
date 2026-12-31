"""v12 V5 step 4: the Observatory's sheet on the rows of the aspect map - closed questions, yes / no traits, and trial sentences of ours."""
import re
import pytest
from whatifs import core, contract as CON, aspects as ASP, playbook as PB

@pytest.fixture(autouse=True)
def _map_on():
    core.set_setting("ASPECT_MAP_ON", "TRUE")

def _trait(tid, **kw): return [dict(t, **kw) if t["id"] == tid else t for t in ASP.TRAITS]

def test_the_sheet_has_22_closed_questions_and_42_traits_each_on_a_row():
    Q, T = ASP.QUESTIONS, ASP.TRAITS; rows = {a["id"] for a in ASP.ASPECTS}
    assert list(Q) == [f"q{i:02d}" for i in range(1, 23)] and [t["id"] for t in T] == [f"t{i:02d}" for i in range(1, 43)] and ASP.issues() == []
    assert len({t["name"] for t in T}) == 42 and all(t["aspect"] in rows and t["q"] in Q and t["for"] in ("", "short") for t in T)
    for t in T:                                                            # each trait is computed by code from its one question
        q = Q[t["q"]]; op = t["test"][0]
        if op == "in": assert q["kind"] == "enum" and t["test"][1] and set(t["test"][1]) <= set(q["values"]), t["id"]
        elif op == "yes": assert q["kind"] == "yn" and len(t["test"]) == 1, t["id"]
        else: assert op in ("le", "ge", "eq") and q["kind"] == "num" and q["lo"] <= t["test"][1] <= q["hi"], t["id"]
        assert bool(t["rule"]) == bool(t["dept"]) == bool(t["metric"]), t["id"]          # a trait with no sentence of ours has no department and no metric
    assert all((q["kind"] == "enum") == ("values" in q) and (q["kind"] == "num") == ("lo" in q and "hi" in q) for q in Q.values())
    assert CON.p_aspect_map({})[0] == CON.PASS

def test_more_than_51_traits_fail_and_the_reason_is_arithmetic(monkeypatch):
    assert ASP.T_MAX == 51 and 0.5 ** 10 * 51 <= 0.05 < 0.5 ** 10 * 52 and 0.5 ** 10 * len(ASP.TRAITS) <= 0.05
    extra = [dict(t, id=f"t{43 + i}", name=f"{t['name']}_again") for i, t in enumerate(ASP.TRAITS[:10])]
    monkeypatch.setattr(ASP, "TRAITS", list(ASP.TRAITS) + extra)
    assert "the sheet has 52 traits: above 51, ten pairs can never be a pattern" in ASP.issues() and CON.p_aspect_map({})[0] == CON.FAIL
    monkeypatch.setattr(ASP, "TRAITS", list(ASP.TRAITS)[:51]); assert ASP.issues() == []

def test_a_trait_on_no_row_fails(monkeypatch):
    monkeypatch.setattr(ASP, "TRAITS", _trait("t07", aspect="A99"))
    assert "trait t07 sits on aspect 'A99', which the map does not have" in ASP.issues() and CON.p_aspect_map({})[0] == CON.FAIL

def test_a_trait_that_asks_a_missing_question_fails(monkeypatch):
    monkeypatch.setattr(ASP, "TRAITS", _trait("t12", q="q99"))
    assert "trait t12 asks question 'q99', which the sheet does not have" in ASP.issues() and CON.p_aspect_map({})[0] == CON.FAIL

def test_an_open_text_question_fails(monkeypatch):
    monkeypatch.setattr(ASP, "QUESTIONS", dict(ASP.QUESTIONS, q23={"ask": "Describe the opening in your own words.", "kind": "text"}))
    assert "a question of the sheet is not closed: every answer is a listed value, a number or yes / no" in ASP.issues() and CON.p_aspect_map({})[0] == CON.FAIL

def test_every_sentence_passes_the_rulebooks_own_gate():
    ruled = [t for t in ASP.TRAITS if t["rule"]]; assert len(ruled) == 33
    for t in ruled:                                                        # alone: the weekly limit and "repeats an existing rule" are not in play
        ok, bad = PB.vet([{"rule": t["rule"], "source_url": "https://blog.youtube/news-and-events/a-planted-source", "department": t["dept"], "metric": t["metric"]}])
        assert len(ok) == 1 and bad == [], (t["id"], bad)

def test_a_sentence_that_games_the_platform_fails(monkeypatch):
    planted = "Ask every viewer to sub for sub in the first second of the video."
    assert 20 <= len(planted) <= 240 and PB.BAD.search(planted)
    monkeypatch.setattr(ASP, "TRAITS", _trait("t02", rule=planted))
    assert "the rulebook's own gate would refuse the sentence of: t02" in ASP.issues() and CON.p_aspect_map({})[0] == CON.FAIL

def test_no_question_asks_an_opinion():
    assert not [i for i, q in ASP.QUESTIONS.items() if re.search(r"\b(why|viral|good|best|better|works)\b", q["ask"], re.I)]

def test_the_two_ending_traits_are_for_a_short():
    assert [(t["id"], t["q"], t["aspect"]) for t in ASP.TRAITS if t["for"] == "short"] == [("t41", "q22", "A17"), ("t42", "q22", "A17")]
