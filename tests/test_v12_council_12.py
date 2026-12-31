"""v12 B6b step 12 - open issue 14: when the first narration is too short and the writer extends the script, the voice is made again INSIDE Sound's
own department run (attempt 2 of D7 "voice"), so its receipts and its takeaway measure the voice the film has. The loop is proven by its source
text; what makes the repair work (the runner hands back the second run's own result) is proven on the runner itself. No clock, no randomness."""
import inspect, types
import pytest
from whatifs import core, episode as EP
from whatifs.org import runner as ORG, wraps as WR

@pytest.fixture(autouse=True)
def _org_on():
    core.set_setting("ORG_ON", "TRUE"); core.set_setting("ORG_PROMPT_INJECT", "FALSE"); yield

def test_the_longer_script_is_narrated_inside_sounds_run():
    lines = inspect.getsource(EP._stage_plan).split("\n")                  # the loop lives in _stage_plan (review change 11)
    v = next(i for i, l in enumerate(lines) if 'ORG.work("D7", "voice"' in l)            # T10 (job 26, F20): a loop before the first voice extends from the words alone
    assert not any('ORG.work("D7", "voice"' in l for l in lines[:v] if "for attempt" not in l) and any("for attempt in range(2):" in l for l in lines[:v])
    a = next(i for i, l in enumerate(lines) if i > v and "for attempt in range(2):" in l)  # the loop that narrates the longer script again
    b = next(i for i, l in enumerate(lines) if i > a and "still under" in l)
    body = lines[a + 1:b]
    assert sum(1 for l in body if 'ORG.work("D7", "voice"' in l) == 1, body
    assert not any(l.lstrip().startswith("vo = narrate(") for l in body), body

def test_a_second_voice_run_of_one_episode_is_run_and_returned():
    voices = [types.SimpleNamespace(duration=41.0), types.SimpleNamespace(duration=58.0)]; second = voices[1]
    fn = lambda b: voices.pop(0)
    one = ORG.work("D7", "voice", "EPX12", fn, measure=WR.m_voice)
    two = ORG.work("D7", "voice", "EPX12", fn, measure=WR.m_voice)
    assert one is not None and one.duration == 41.0, one
    assert two is not None and two is second, two                          # never None: a keyed run would answer "duplicate" here
    rows = [r for r in core.store().rows("Sessions") if r.get("dept") == "D7" and r.get("trigger") == "voice" and r.get("episode_id") == "EPX12"]
    assert sorted(int(r["attempt"]) for r in rows) == [1, 2] and all(r["status"] == "ok" for r in rows), rows
    assert ORG.last_session("D7", "voice", "EPX12") == next(r["id"] for r in rows if int(r["attempt"]) == 2)
