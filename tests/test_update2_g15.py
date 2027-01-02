"""A Short's YouTube tags are its own topic words, short, with no fixed what-if phrase (2 Jan 2027, before: UPDATE2 G15's search phrases). Fake mode."""
from whatifs import release as REL, publish as PUB

ROW = {"id": "SHG15", "kind": "short", "title": "What If The Moon Fell?", "premise": "What if the Moon fell?", "format": "A",
       "script": "The Moon is falling. Your windows shake."}


def test_the_tags_are_the_shorts_own_words_and_youtube_keeps_each_whole():
    tags = REL.texts(ROW)["youtube"]["tags"]
    assert tags == ["moon", "fell"], tags
    assert PUB.clean_meta("t", "d", tags)[2] == tags
