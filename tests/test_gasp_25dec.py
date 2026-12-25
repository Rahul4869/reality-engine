"""Row L25 (25 Dec 2026): heard blind, gasp_man is a woman's gasp and chair_creak a door's hinge. The first is on no script and on no writer's list; the second stands only where a chair or a seat is in the picture."""
import glob, json, os, re
import pytest
from whatifs import storyshort as ST, storysound as SS

def hits():
    """(story, beat, the sound, the shot it stands on) of every story file, the ones that wait for a later place too."""
    files = glob.glob(os.path.join(os.path.dirname(ST.__file__), "data", "story", "first", "*.json")); assert len(files) >= 15
    return [(os.path.basename(f)[:-5], k, h, b["shots"][int(h.get("shot") or 1) - 1]) for f in files for k, b in enumerate(json.load(open(f, encoding="utf-8"))["beats"], 1) for h in b["sound"].get("hits") or []]

def test_no_story_and_no_writer_places_the_mans_gasp_and_its_recording_stays():
    assert not [x[:2] for x in hits() if x[2]["what"] == "gasp_man"]
    assert "gasp_man" not in SS.placed() and "gasp_man" in SS.library() and SS._rec("gasp_man") is not None and {"breath_in", "gasp", "chair_creak"} <= set(SS.placed())
    assert not re.search(r"\bgasp_man\b", ST.form()) and re.search(r"\bbreath_in\b", ST.form())

@pytest.mark.parametrize("story, beat, at", [("she-feels-it", 7, 0.2), ("fly-unseen", 5, 0.4), ("invisible", 7, 0.4), ("talk-to-animals", 1, 0.1)])
def test_he_breathes_in_sharply_instead(story, beat, at): assert [x for x in hits() if x[:2] == (story, beat) and x[2]["what"] == "breath_in" and x[2]["at"] == at]

def test_a_chair_creaks_only_where_one_is_seen():
    bad = [x[:2] for x in hits() if x[2]["what"] == "chair_creak" and not re.search(r"\b(?:chairs?|seats?)\b", " ".join(str(x[3].get(c) or "") for c in ("start", "act", "end")))]; assert not bad, bad
