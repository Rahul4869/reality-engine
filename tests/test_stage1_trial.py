"""STAGE 1, row 45 (24 Dec 2026): the story road's own figure for its one trial. SWITCHED OFF as it ships (0): the rule of the launch slate stands to the letter. No money is spent here: every row is made up."""
import pytest
from whatifs import core, governor as G, shorts2 as SH, storyshort as ST
from tests.test_rehearse_22dec import _shorts, _spend, ready, topic      # noqa: F401 - fixtures

def row(sid, slate, status="FAILED (x)", **k): core.store().append("Specials", [{"ts": core.iso(), "id": sid, "kind": "short", "format": "D", "slate": slate, "status": status, "title": "", **k}])

@pytest.fixture
def past(setting):
    """Two broken tries: one of the launch slate at Rs 400, one of the story road at Rs 70."""
    setting("STORY_ON", "TRUE"); row("SHSLATE", "1-thundercloud"); row("SHSTORY", ST.MARK + "x"); _spend("SHSLATE", "fal", 400); _spend("SHSTORY", "fal", 70); core.flush_costs()

def test_it_ships_off_and_then_every_row_counts_and_594_is_the_stop(past):
    assert G.STORY_TRIAL_MOST_INR == 0 and G.TRIAL_MOST_INR == 594.0 and G.trial_most() == 594.0; G.trial_starts(); assert G.trial_left_inr() == 594 - 5 - 470
    assert G.trial_row({"slate": "1-thundercloud"}) and G.trial_row({"slate": "story:x"}) and not G.trial_row({"slate": ""}) and not G.trial_row({})

def test_with_a_figure_only_the_storys_rows_count_and_the_figure_is_the_stop(past, monkeypatch, setting):
    monkeypatch.setattr(G, "STORY_TRIAL_MOST_INR", 300.0); assert G.trial_most() == 300.0; G.trial_starts(); assert G.trial_left_inr() == 300 - 5 - 70
    _spend("SHNOW", "fal", 225); assert G.monthly_cap_reached() and G.monthly_cap_reached(maintenance=True)
    setting("STORY_ON", "FALSE"); assert G.trial_most() == 594.0; G.trial_starts(); assert G.trial_left_inr() == 594 - 5 - 470 and G.trial_row({"slate": "1-thundercloud"})      # the older road keeps its own rule

def test_a_made_short_of_the_slate_stops_the_storys_trial_only_while_there_is_no_figure(topic, monkeypatch, setting):
    from whatifs import storyrun as STR
    setting("STORY_ON", "TRUE"); ran = []; monkeypatch.setattr(STR, "run", lambda *a, **k: ran.append(1) or {"ok": True}); t = core.iso(); row("SHMADE", "1-thundercloud", "AWAITING_APPROVAL", made=t)
    r = SH.run(force=True, rehearse=True); assert r["skipped"] == "trial_made" and "SHMADE" in r["why"] and ran == []
    monkeypatch.setattr(G, "STORY_TRIAL_MOST_INR", 300.0); assert SH.run(force=True, rehearse=True)["ok"] and ran == [1]
    row("SHTOLD", ST.MARK + "x", "AWAITING_APPROVAL", made=t); r = SH.run(force=True, rehearse=True); assert r["skipped"] == "trial_made" and "SHTOLD" in r["why"] and ran == [1]      # and one story is one trial
