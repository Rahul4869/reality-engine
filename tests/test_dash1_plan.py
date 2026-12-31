"""DASH1 P: the dashboard's plan is a few plain lines read from its rows and cells - no markup, no internal counts. See docs/CURRENT/SYSTEM.md."""
from whatifs import dash as DS, owner_view as OV

def test_the_plan_is_six_plain_lines_at_most(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(OV, "today", lambda now=None: {"next_slot": {"ist": "Sat 19 Dec, 7:05 pm"}})
    lines = DS.build_snapshot()["plan"]["lines"]
    assert 3 <= len(lines) <= 6 and not any("*" in l or "Counting:" in l or "Formats F1" in l for l in lines)
    assert lines[0].startswith("This month: ") and any(l.startswith("Next long video: Sat 19 Dec, 7:05 pm") for l in lines)
    assert any(l.startswith("Money this month: Rs ") and " used of Rs " in l for l in lines)

def test_the_cell_off_keeps_the_plan_as_before(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("DASH_TIDY_ON", "FALSE")
    monkeypatch.setattr(OV, "today", lambda now=None: {"next_slot": {"ist": "Sat 19 Dec, 7:05 pm"}})
    assert not any(l.startswith("This month: ") for l in DS.build_snapshot()["plan"]["lines"])
