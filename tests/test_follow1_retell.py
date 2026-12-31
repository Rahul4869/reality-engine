"""THE RETELL (FOLLOW1 row 8, 23 Dec 2026): a cheap reader gets a new story's pictures alone and tells it back; the judge the story has anyway compares. Fake mode, no keys."""
import copy, json, os
import pytest
from whatifs import core, costguard as CG, models as M, storyrun as RUN, storyshort as ST

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
RAW = json.load(open(os.path.join(HERE, "fake.json"), encoding="ascii"))["story"]
TOLD = "An old woman drinks green tea that makes her angry. A young man lies on the telephone. I do not know why there are two cups. He comes home. She forgives him."

@pytest.fixture(autouse=True)
def _on(setting): setting("STORY_RETELL_ON", "TRUE")

@pytest.fixture
def asked(monkeypatch):
    log, say = [], {"story_writer": [RAW], "jury": [{}], "story_retell": [TOLD]}
    def ask(role, system, prompt, **k):
        log.append((role, system, prompt, k)); a = say[role]; x = a.pop(0) if len(a) > 1 else a[0]
        if isinstance(x, Exception): raise x
        return copy.deepcopy(x)
    monkeypatch.setattr(M, "ask", ask); return type("A", (), {"log": log, "say": say})

def roles(a): return [x[0] for x in a.log]

def test_it_is_a_cheap_call_of_its_own_and_counted_where_the_money_is():
    assert core.DEFAULTS["STORY_RETELL_ON"][0] == "TRUE" and M.ROUTES["story_retell"] == ("haiku", "chore") and "story_retell" in CG.PRODUCTION
    L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["story_retell"]["inr"] <= 0.5

def test_the_stranger_gets_the_pictures_alone_shot_by_shot(asked):
    st = ST.read(copy.deepcopy(RAW)); assert ST.retell(st, "S1") == TOLD; role, system, prompt, k = asked.log[0]; seen = system + prompt; shots = [x for b in st["beats"] for x in b["shots"]]
    assert role == "story_retell" and k["want_json"] is False and k["episode"] == "S1" and all(f"{x['start']} -> {x['end']}" in prompt for x in shots) and len(prompt.splitlines()) == len(shots)
    for other in [st["title"], st["power"], st["rule"], st["moment"], st["send_to"], st["plant"]["what"] + ":", ST.book()[:80]] + [l["say"] for l in ST.spoken(st)] + [x["act"] for x in shots if x.get("act")]: assert other not in seen, other
    assert "five" in system and "did not understand" in system

def test_the_judge_that_is_asked_anyway_compares_and_the_beats_go_into_the_one_rewrite(asked):
    asked.say["jury"] = [{"misread": [{"beat": 3, "what": "the second cup is for him, the stranger saw no reason for it"}, {"beat": 99, "what": "no such beat"}]}]
    st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "story_retell", "jury", "story_writer"]      # no third reader
    assert TOLD in asked.log[2][2] and '"misread"' in asked.log[2][2]; again = asked.log[3][2]
    assert "beat 3: not understood from the pictures alone: the second cup is for him" in again and "no such beat" not in again and "never whether it will win" in again and TOLD not in again
    assert st["retold"] == TOLD and notes == []

def test_it_is_kept_with_the_story_to_be_read_later(asked):
    ST.story("S1", {"after": "none"}); row = ST.rows()[-1]; assert json.loads(row["json"])["retold"] == TOLD

def test_a_stranger_who_does_not_answer_holds_nothing_and_the_judge_is_asked_as_before(asked, monkeypatch, setting):
    said = []; monkeypatch.setattr(ST, "log", lambda t, *a, **k: said.append(t)); st = ST.read(copy.deepcopy(RAW))
    setting("STORY_RETELL_ON", "FALSE"); ST.write("S1"); plain = asked.log[-1][2]; assert roles(asked) == ["story_writer", "jury"] and not said and "misread" not in plain
    setting("STORY_RETELL_ON", "TRUE")
    for bad in (RuntimeError("away"), "", None):
        asked.say["story_retell"] = [bad]; said.clear(); got, notes = ST.write("S1"); assert asked.log[-1][0] == "jury" and asked.log[-1][2] == plain and notes == [] and "retold" not in got and len(said) == 1 and "nothing is held" in said[0]

def test_a_ready_written_story_is_not_retold(asked):
    st = ST.story("S1"); assert st["title"] == ST.first_list()[0]["title"] and asked.log == []

def test_a_stranger_who_understood_costs_no_rewrite(asked):
    asked.say["jury"] = [{"misread": []}]; _st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "story_retell", "jury"] and notes == []

def test_what_it_says_is_whether_it_is_understood_never_whether_it_wins(): assert "UNDERSTOOD" in ST.retell.__doc__ and "never whether it will win" in ST.retell.__doc__
