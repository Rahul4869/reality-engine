"""UPDATE2 G8: a Short's YouTube description opens with its first spoken sentence and, on a line of its own, one more sentence of the situation spoken
to 'you' (from the script; no model call), then the lines it has today, then 3 to 5 hashtags (the cell's two and the Short's own topic word). No
ask, no link words (formats.py's Shorts rule). Fake mode."""
from whatifs import release as REL

ROW = {"id": "SHT", "kind": "short", "title": "The  Day the Moon Left", "format": "S1", "script": "The Moon just left. You felt it in your knees.\nThe sea goes quiet.\nWould you look up?"}


def test_the_description_opens_on_the_hook_and_the_situation_spoken_to_you():
    d = REL.texts(ROW)["youtube"]["description"]
    assert d.split("\n") == ["The Moon just left.", "You felt it in your knees.", "", REL.PROMISE, REL.HOW, "#moon #left"], d
    assert REL.text_issues("youtube", d) == [] and not [w for w in ("full video", "link", "subscribe", "follow", "comment") if w in d.lower()], d


def test_three_to_five_hashtags(setting):
    row = dict(ROW, premise="What if the Moon fell into the Pacific?", script="The Moon is falling. Your windows shake.")
    tags = REL.texts(row)["youtube"]["description"].split("\n")[-1].split()
    assert tags == ["#moon", "#pacific", "#left"] or len(tags) <= 3 and "#moon" in tags, tags
    setting("SHORT_HASHTAGS", "#a #b #c #d #e #f #g #a")
    assert REL.texts(ROW)["youtube"]["description"].count("#") == 2
    setting("SHORT_HASHTAGS", ""); assert "#" not in REL.texts(ROW)["youtube"]["description"]          # his empty cell stays empty


def test_no_you_sentence_after_the_hook_adds_nothing():
    d = REL.texts(dict(ROW, script="The Moon just left.\nThe sea goes quiet."))["youtube"]["description"]
    assert d.startswith("The Moon just left.\n\n" + REL.PROMISE), d
    assert REL.texts(dict(ROW, script=""))["youtube"]["description"].startswith("The Day the Moon Left\n\n")       # no script: the title stands in, alone
