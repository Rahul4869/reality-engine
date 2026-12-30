"""25 Dec 2026: every story's record says its cover in ONE sentence a picture maker can draw, by five rules: a real place everybody knows; the trick of the title proven in one look; two opposite faces that look at the thing or at each other, never
at us; two or three words with a number or a hard rule (set by code, so the sentence never holds them); the peak moment, things flying. The cover step (board L107) reads it. Fake mode, no keys, no money."""
import json, re
import pytest
from whatifs import storycover as COVER, storyshort as ST
from tests.test_story_write import asked, raw      # noqa: F401 - fixture

SHELF = [n[:-5] for n in json.loads(ST._file("first.json"))["stories"]] + ["boss", "read-minds"]
paper = lambda n: json.loads(ST._file(f"first/{n}.json"))
FLIES = r"\b(fl(y|ies|ying|ew)|whirl|shoot|shoots|burst|bursts|splash|splashing|spray|leap|hangs? in the air|in mid-leap|jump|jumps|streams?)\b"

@pytest.mark.parametrize("n", SHELF)
def test_every_story_has_its_cover_and_it_keeps_the_five_rules(n):
    d = paper(n); c = d["cover"]; t, w = c["draw"], c["words"]; ids = {f["id"] for f in d["figures"]}
    assert set(c) == {"draw", "words", "figures"} and t.isascii() and 120 <= len(t) <= ST.COVER_DRAW and t.endswith(".") and not re.search(r"[.!?]\s", t), "one sentence"
    assert 1 <= len(w.split()) <= COVER.WORDS and w == w.upper() and len(w) <= 16 and (re.search(r"\d", w) or w in ("LIE = FLY", "SHOES DON'T LIE", "NOT SENT YET", "DON'T LOOK!", "DON'T WAKE HER", "HE MUST OBEY")), "a number or a hard rule"
    assert w.strip("!") not in t.upper() and not re.search(r"\b(word|letters|sign that|reads|written|says)\b", t), "no writing is ordered: code sets the words"
    assert not re.search(r"\b(at us|towards us|the viewer|camera)\b", t) and re.search(r"\b(calm|calmly)\b", t) and re.search(r"\b(horror|terror|panic|wide open|round eyes|shock)\b", t), "two opposite faces, none of them looks at us"
    assert re.search(FLIES, t), "the peak moment: something flies"
    assert c["figures"] and set(c["figures"]) <= ids and 1 <= len(c["figures"]) <= 3
    assert not re.search(r"\b(vomit|blood|drown|chok|clutch\w* his (own )?(long )?neck|out of (his|her) mouth)", t), "nothing that means something else at first sight"

def test_a_story_as_it_is_read_keeps_its_cover_and_drops_one_that_is_none():
    good = {"draw": "x" * 60, "words": "1 WISH LEFT", "figures": ["YOU", "NOBODY"]}; ids = [f["id"] for f in ST.read(raw())["figures"]]; got = ST.read(dict(raw(), cover=good))["cover"]
    assert got["draw"] == good["draw"] and got["words"] == "1 WISH LEFT" and set(got["figures"]) <= set(ids) and "NOBODY" not in got["figures"]
    assert ST.read(dict(raw(), cover=dict(good, words="four words are too many")))["cover"]["words"] == ""
    for bad in (None, "a sentence", {}, {"draw": ""}, {"draw": "short"}, {"draw": 7}): assert "cover" not in ST.read(dict(raw(), cover=bad))

def test_the_writer_is_asked_for_it_by_the_five_rules(asked):
    ST.write("S1"); t = asked.log[0][1] + asked.log[0][2]; k = t.index('"cover": '); line = t[k:t.index("\n", k)]
    assert all(w in line for w in ("ONE sentence", "real place everybody knows", "PROVEN in one look", "two faces", "never at us", "things flying", "a number or a hard rule", "something else at first sight")) and t.count('"cover": ') == 1

def test_the_two_new_lines_of_the_story_book_are_in():
    b = ST._file("STORY_BRAIN.md"); assert b.count("THE EDGE OF THE POWER IS SEEN ONCE, IN A PICTURE") == b.count("BEFORE THE PUNCH A SHORT HOLD") == 1
