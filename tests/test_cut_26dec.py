"""26 Dec 2026: the story writer's answer was cut at its limit thirteen times in two days, each one paid and written again at a lower effort. A role that is cut twice in a row starts one effort lower from then on."""
import json
import pytest
from whatifs import core, models as M

@pytest.fixture
def claude(monkeypatch, setting):
    """A stand-in for Claude: `long` holds the (role, effort) pairs whose answers do not fit. Returns the efforts it was asked at."""
    asked, long = [], set()
    def say(r, system, prompt, mt, temp, search, ep=None, eff="", fanout=False, task="", **k):
        asked.append((task, eff))
        if (task, eff) in long: raise M.Truncated("cut")
        return '{"ok": true}'
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_claude", say); monkeypatch.setattr(M, "model", lambda r: "m"); monkeypatch.setattr("whatifs.governor.monthly_cap_reached", lambda **k: False)
    monkeypatch.setattr(M, "claude_allowed", lambda *a, **k: True, raising=False); monkeypatch.setattr(M.time, "sleep", lambda s: None); setting("EFFORT_OVERRIDES", ""); setting("EFFORT_CREATIVE", "high"); setting("LEVEL_EXAM_ON", "FALSE")          # 27 Dec 2026: room-before-effort and 7-day retry are pinned in test_levelexam_27dec; this pins the LEVEL_EXAM_ON=FALSE path
    return asked, long

def _ask(role="story_writer"): return M.ask(role, "s", "p", max_tokens=16000)

def test_the_story_writer_starts_at_medium_as_shipped():
    assert json.loads(core.DEFAULTS["EFFORT_OVERRIDES"][0]) == {"story_writer": "medium"} and M.effort_for("story_writer", "creative") == "medium"

def test_a_role_that_is_cut_twice_in_a_row_starts_lower_from_then_on(claude, monkeypatch):
    asked, long = claude; long.add(("story_writer", "high")); said = []; monkeypatch.setattr(M, "log", lambda m, *a, **k: said.append(m))
    for _ in range(4): assert _ask() == {"ok": True}
    assert [e for _t, e in asked] == ["high", "medium", "high", "medium", "medium", "medium"]
    assert len([m for m in said if "from now on" in m]) == 1 and M.effort_for("set_writer", "creative") == "high"

def test_one_cut_between_whole_answers_changes_nothing(claude):
    asked, long = claude
    for cut in (True, False, True, False):
        (long.add if cut else long.discard)(("story_writer", "high")); _ask()
    assert M.effort_for("story_writer", "creative") == "high" and [e for _t, e in asked] == ["high", "medium", "high", "high", "medium", "high"]

def test_it_goes_down_step_by_step_and_never_below_low(claude):
    asked, long = claude; long |= {("story_writer", "high"), ("story_writer", "medium"), ("story_writer", "low")}
    for _ in range(8):
        with pytest.raises(RuntimeError): _ask()
    assert M.effort_for("story_writer", "creative") == "low"

def test_an_effort_he_or_a_desk_sets_anew_is_tried_as_it_is(claude, setting):
    asked, long = claude; long.add(("story_writer", "high")); _ask(); _ask(); setting("EFFORT_OVERRIDES", '{"story_writer": "xhigh"}')
    assert M.effort_for("story_writer", "creative") == "xhigh"
