"""25 Dec 2026: NO TEXT OF OUR STORIES BREAKS OFF. The reader keeps 600 letters of a picture's text and 400 of what happens in it, and cuts the rest without a word: STOP TIME's picture at the river bank ended in the middle of a sentence, and so it would have been drawn.
The cut itself stays: the words of a picture are how a picture that is paid is known again. So every file of ours is short enough. Fake mode, no keys, no money."""
import json, os
import pytest
from whatifs import storyshort as ST

FILES = sorted(os.listdir(os.path.join(ST.DATA, "first")))
KNOWN = {("shoes.json", "/openings/2/picture")}      # two letters too long, of the second way to open the film; its first picture is paid


def texts(v, at=""):
    if isinstance(v, str): yield at, " ".join(v.split())
    elif isinstance(v, dict):
        for k, x in v.items(): yield from texts(x, f"{at}/{k}")
    elif isinstance(v, list):
        for k, x in enumerate(v, 1): yield from texts(x, f"{at}/{k}")


def broken_off(raw):
    """Where a text of the file was cut by the reader."""
    kept = {t for _at, t in texts(ST.read(raw))}; return [at for at, t in texts(raw) if t not in kept and any(len(k) >= 100 and t.startswith(k) for k in kept)]


@pytest.mark.parametrize("n", FILES)
def test_every_text_of_a_story_is_read_to_its_last_letter(n): assert {(n, at) for at in broken_off(json.loads(ST._file(os.path.join("first", n))))} <= KNOWN


def test_a_text_that_is_too_long_is_found():
    raw = json.loads(ST._file("first/stop-time.json")); raw["beats"][3]["shots"][1]["start"] += " He looks back. " * 12; assert broken_off(raw) == ["/beats/4/shots/2/start"]
