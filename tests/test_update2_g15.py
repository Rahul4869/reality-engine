"""UPDATE2 G15: a Short's YouTube tags are its three fixed words PLUS up to five search phrases built by code from its own title and premise - the
question as people type it ("what if ...", "what would happen if ...", "what to do if ..." where the premise is a danger) and the subject's own words.
No model call; each phrase whole (publish.clean_meta cuts a tag over 30 characters: a longer phrase is left out); the tags inside YouTube's 500
characters; only the Short's own words, so no other channel's name. Fake mode."""
from whatifs import release as REL, publish as PUB

ROW = {"id": "SHG15", "kind": "short", "title": "What If The Moon Fell?", "premise": "What if the Moon fell?", "format": "A",
       "script": "The Moon is falling. Your windows shake."}


def test_the_tags_are_the_fixed_words_and_the_search_phrases():
    tags = REL.texts(ROW)["youtube"]["tags"]
    assert tags == ["whatif", "science", "what if", "what if the moon fell", "what to do if the moon fell", "moon"], tags
    assert all(len(t) <= 30 for t in tags) and sum(len(t) + (2 if " " in t else 0) for t in tags) + len(tags) - 1 <= 500
    assert PUB.clean_meta("t", "d", tags)[2] == tags                                            # YouTube's cleaning keeps every tag whole


def test_no_danger_no_what_to_do_and_a_long_phrase_is_left_out_whole():
    row = dict(ROW, premise="What if your shadow walked away?", title="Your Shadow Walks Away", subject="your shadow")
    assert REL.texts(row)["youtube"]["tags"] == ["whatif", "science", "what if", "your shadow"]   # "what if your shadow walked away" is 31 characters
    assert REL.search_phrases(dict(row, premise="What if it rained up?")) == ["what if it rained up", "your shadow"]
    assert len(REL.search_phrases(dict(row, premise="What if a flood hit your town?"))) <= 5
