"""24 Dec 2026: what the desk's own paper of a story says of its first frame, its cover and a second clip out of one picture is in the film. No key, no network, no money."""
import copy
import pytest
from whatifs import storyrun as STR, storyshort as ST
from tests.test_story_write import raw

def two(**k):
    r = raw(); x = r["beats"][-1]["shots"][-1]; [x.pop(c, None) for c in ("same", "like", "reverse", "take", "near", "flip", "light")]; x.update({"same": 1, "seconds": 3.0, "figures": [r["figures"][0]["id"]], **k}); return r

def test_the_words_the_paper_wrote_for_the_first_frame_are_the_small_line():
    r = raw(); old = STR.topic_line(ST.read(copy.deepcopy(r))); r["first_frame"] = "INVISIBLE / EXCEPT ONE SOCK"; st = ST.read(r); assert old and STR.topic_line(st) == "INVISIBLE EXCEPT ONE SOCK"
    r["first_frame"] = "one two three four five six seven eight nine"; assert STR.topic_line(ST.read(r)) == old      # too long to be read in two seconds

def test_the_cover_is_the_one_the_paper_names():
    r = raw(); own = STR.cover_of(ST.read(copy.deepcopy(r))); k = next(x for x in ST.pictures(ST.read(copy.deepcopy(r))) if x != own[0]); r["thumb"] = {"shot": k, "words": "SHE SEES YOU"}; assert STR.cover_of(ST.read(r)) == (k, "SHE SEES YOU")
    r["thumb"] = {"shot": 99, "words": "SHE SEES YOU"}; assert STR.cover_of(ST.read(r)) == own; r["thumb"] = {"shot": k, "words": "far too many words for a cover"}; assert STR.cover_of(ST.read(r)) == (k, "")

def test_an_earlier_picture_may_be_filmed_a_second_time_and_be_seen_nearer():
    st = ST.read(two(take="clip", near="the little violin")); n = len(ST.shots(st)); x = ST.shots(st)[-1]; assert "take" not in x and x["near"] == "the little violin" and n in ST.filmed(st) and n not in ST.pictures(st) and ST.owner(st, n) == n
    r = two(take="clip"); r["beats"][-1]["shots"][-1].pop("same")
    with pytest.raises(ST.Unread, match="stands on no earlier shot"): ST.read(r)
