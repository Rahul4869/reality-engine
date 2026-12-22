"""G2 step 5 (22 Dec 2026), break 1 of the test life: when Claude's money (or its key) is gone, a Short's tags are asked of the other strong family -
before, `short_psyche` could be done by Claude only, so every Short was written and then held, for ever, while the card said the work goes on."""
import pytest
from whatifs import core, contract as CON, costguard as CG, governor as G, models as MDL
from whatifs.org import finance as FIN, psyche as PSY

ITEMS = PSY.short_items("What if the sun rose twice?", "Two suns", ["Would you wake up?", "The sky turns gold."])
FULL = {"premise": "awe_scale", "title": "curiosity_gap", "hook": "curiosity_gap", "beats": {"1": "awe_scale", "2": "threat_survival"}, "lead": "awe_scale"}
MONEY = "claude 400: Your credit balance is too low to access the Anthropic API"
KEY = "claude 401: invalid x-api-key"


@pytest.fixture
def live(monkeypatch, setting):
    """The real models.ask with a stand-in wire: Claude refuses as told, Google answers."""
    setting("PSYCHE_TAGS_ON", "TRUE"); w = type("W", (), {})(); w.said = MONEY; w.calls = []; w.google = FULL
    import json
    def claude(*a, **k): w.calls.append("c"); raise RuntimeError(w.said)
    def gem(r, *a, **k):
        w.calls.append("g:" + r)
        if isinstance(w.google, Exception): raise w.google
        return json.dumps(w.google)
    monkeypatch.setattr(MDL, "FAKE", False); monkeypatch.setattr(MDL, "_claude", claude); monkeypatch.setattr(MDL, "_gemini", gem)
    monkeypatch.setattr(MDL, "_REFUSED", {}); monkeypatch.setattr(MDL.time, "sleep", lambda s: None); monkeypatch.setattr(MDL, "_refresh_models", lambda *a, **k: None)
    monkeypatch.setattr(MDL, "_drift_report", lambda *a, **k: None); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False)
    return w

def judged(dr): return CON.p_short_psyche({"ep": "SHG2", "short": {"script": {"title": "Two suns", "_drives": dr}}})


@pytest.mark.parametrize("said", [MONEY, KEY])
def test_a_shorts_tags_are_made_by_the_other_strong_family_when_claudes_account_refuses(live, said):
    live.said = said
    dr = PSY.tag("SHG2", ITEMS)
    assert judged(dr)[0] == "PASS", judged(dr)
    assert [c for c in live.calls if c != "c"] == ["g:gem_pro"], live.calls                                   # asked once, of a strong model, never a cheap one
    n = len(live.calls); assert judged(PSY.tag("SHG2", ITEMS))[0] == "PASS"                                   # and again while Claude is held in this job
    assert live.calls[n:].count("g:gem_pro") == 1


OUT = ["claude 529: overloaded", "Claude 503: upstream connect error", "HTTPSConnectionPool(host='api.anthropic.com'): Read timed out."]


@pytest.mark.parametrize("said", OUT)
def test_an_outage_of_claude_goes_over_to_the_other_strong_family_too(live, said):
    """TROUBLES 1 (23 Dec 2026): before, only a refused account went over; a day on which Claude did not answer held every Short of that day."""
    live.said = said
    assert judged(PSY.tag("SHG2", ITEMS))[0] == "PASS" and live.calls.count("g:gem_pro") == 1, live.calls


def test_a_bad_answer_is_not_passed_to_another_family_and_a_wrong_tag_still_holds(live):
    """Only who cannot answer is stood in for: a fault of the model's answer stays a fault."""
    live.said = "Claude opus declined this request"
    assert judged(PSY.tag("SHG2", ITEMS))[0] == "FAIL" and set(live.calls) == {"c"}, live.calls
    live.said = MONEY; live.google = dict(FULL, hook="greed")
    r = judged(PSY.tag("SHG2", ITEMS)); assert r[0] == "FAIL" and live.calls.count("g:gem_pro") == 2, (r, live.calls)      # the one retry, never a third


@pytest.mark.parametrize("said", ["Gemini 503: The model is overloaded", "Gemini 402: payment required"])
def test_when_nobody_can_give_the_tags_the_short_gets_a_note_and_is_not_held(live, said):
    """TROUBLES 1: a label says nothing about the film. The row says it plainly, holds at neither of the Short's gates, and does not when the ledger is read again."""
    from whatifs import shorts2 as SH
    live.google = RuntimeError(said); dr = PSY.tag("SHG2", ITEMS); r = judged(dr)
    assert r[0] == CON.NA and "nobody could" in r[1], r
    row = {"feature": "short_psyche", "stage": "short", "status": r[0], "evidence": r[1]}                     # as Feature_Ledger gives it back: without the part flag
    assert not SH._keeps(row), row
    assert CON.p_psyche_tags({"d": {"drives": dr}, "ep": "EPG2"})[0] == "FAIL"                                # a long video's floor needs the tag: as before


def test_the_switch_off_is_the_older_way(live, setting):
    setting("ACCOUNT_FAULT_ON", "FALSE")
    assert judged(PSY.tag("SHG2", ITEMS))[0] == "FAIL" and set(live.calls) == {"c"}


def test_the_role_is_the_boards_strong_google_chain_and_its_money_is_counted():
    assert MDL.ROUTES["psyche_g"] == ("board_g", "judge") and MDL.CHAINS["board_g"] == [("g", "gem_pro")] and "psyche_g" in CG.PRODUCTION
    assert "psyche_tags" in FIN.GOOGLE_ALSO                                                                   # a Short's Google part holds it: publicdoor.google_short
