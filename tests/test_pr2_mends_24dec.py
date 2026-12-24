"""24 Dec 2026, what was still open in the writer's and the years' part. Fake mode, no keys, no network."""
import pytest
from whatifs import core, hdgate as HG, launch as LA, publicdoor as DOOR, release as REL, storyshort as ST
from tests.test_follow2_gap import _clean, _long, _up      # noqa: F401 - fixture
from tests.test_v12_release import H, NOW, _row, _short

def _story(sid): core.store().update("Specials", "id", sid, {"slate": f"{ST.MARK}{sid.lower()}"})

# ------------------------------------------------------------------ one film a day, after a rest too (help desk 4: "ONE film a day at most, evenly over the month")
def test_stories_that_waited_go_out_one_a_day_and_no_faster(monkeypatch, setting):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); ids = ["SHDAY1", "SHDAY2", "SHDAY3"]
    for sid, p in zip(ids, ("What if the Moon left tonight?", "What if rain fell upward?", "What if the wind stopped?")): _short(monkeypatch, setting, sid, premise=p); _story(sid)
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); out = lambda: [s for s in ids if _row(s)["yt_id"]]; seen = []
    for k in range(1, 49): REL.settle(NOW + k * H); seen.append(len(out()))
    assert seen[0] == 1 and seen[18] == 1 and seen[22] == 2 and seen[38] == 2 and seen[47] == 3, seen
    assert not [r for r in core.store().rows("Owner_Actions") if "a day" in str(r.get("text"))]      # no card, no line

@pytest.mark.parametrize("hours, waits", [(0, True), (19, True), (20, False), (40, False)])
def test_a_story_waits_for_the_next_day_of_another_short(monkeypatch, setting, hours, waits):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); _short(monkeypatch, setting, "SHDAY4"); _story("SHDAY4"); _up("SHX", hours); assert REL._same_day("SHDAY4", NOW) is waits

def test_a_long_video_and_a_short_of_another_kind_keep_the_hours_between_films_alone(monkeypatch, setting):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); _short(monkeypatch, setting, "SHDAY5"); _long("SCHEDULED", 6); _story("SHDAY5"); assert REL._same_day("SHDAY5", NOW) is False      # the long video of a set and its day's Short
    core.store().update("Specials", "id", "SHDAY5", {"slate": ""}); _up("SHX", 6); assert REL._same_day("SHDAY5", NOW) is False
