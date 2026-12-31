"""26 Dec 2026: the story writer's answer was cut at its limit thirteen times in two days, each one paid and written again at a lower effort. K37: more room first; only a cut with the largest room lowers the effort, for one day."""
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

def test_a_role_cut_with_the_largest_room_starts_lower_for_a_day(claude, monkeypatch):
    asked, long = claude; long.add(("story_writer", "high")); said = []; monkeypatch.setattr(M, "log", lambda m, *a, **k: said.append(m))
    for _ in range(3): assert _ask() == {"ok": True}
    assert [e for _t, e in asked] == ["high", "high", "medium", "medium", "medium"]
    assert len([m for m in said if "for 24 hours it starts at medium" in m]) == 1 and M.effort_for("set_writer", "creative") == "high"

def test_a_cut_that_more_room_mends_changes_no_effort(claude, monkeypatch):
    asked, long = claude; small = []
    def say(r, system, prompt, mt, temp, search, ep=None, eff="", fanout=False, task="", **k):
        asked.append((task, eff))
        if mt + M.think_cap(task, eff) < 40000: small.append(mt); raise M.Truncated("cut")
        return '{"ok": true}'
    monkeypatch.setattr(M, "_claude", say)
    for _ in range(3): assert _ask() == {"ok": True}
    assert M.effort_for("story_writer", "creative") == "high" and [e for _t, e in asked] == ["high"] * 4 and len(small) == 1

def test_it_goes_down_step_by_step_and_never_below_low(claude):
    asked, long = claude; long |= {("story_writer", "high"), ("story_writer", "medium"), ("story_writer", "low")}
    for _ in range(8):
        with pytest.raises(RuntimeError): _ask()
    assert M.effort_for("story_writer", "creative") == "low"

def test_an_effort_he_or_a_desk_sets_anew_is_tried_as_it_is(claude, setting):
    asked, long = claude; long.add(("story_writer", "high")); _ask(); _ask(); setting("EFFORT_OVERRIDES", '{"story_writer": "xhigh"}')
    assert M.effort_for("story_writer", "creative") == "xhigh"
