"""RULES 72: the narrator was there. His feeling turns inside one unbroken take, where the writer says so; one mark for half a minute sounded read out."""
import os; os.environ.setdefault("WI_FAKE", "1")
from whatifs import breath as BR, storyvoice as SV


def _line(say, tone="", who="NARRATOR"): return {"who": who, "say": say, "tone": tone}


def _story(lines, power=None):
    return {"figures": [], "power": power, "beats": [{"lines": [l], "shots": [{"seconds": 3.0}], "sound": {"silence": 0}} for l in lines]}


def test_feelings_turn_inside_the_take_and_its_head_carries_the_first(setting):
    setting("VOICE_BREATH_ON", "TRUE")
    L = [_line("The boy falls from the roof of the tallest house in the whole old city.", "urgent"), _line("And the air under him turns as hard as a table made of stone.", "stunned"), _line("He sits up and asks for his hat.", "amused")]
    us = [u for u, _s in SV._units(_story(L))]
    assert us[0].mark == f"[{BR.MARK}, urgent]" and us[1].mark == "[stunned]" and us[2].mark == "" and len({u.take for u in us}) == 1      # one take; never a turn on two neighbouring sentences (31 Dec 2026)
    us = [u for u, _s in SV._units(_story(L, power=True))]; assert us[0].mark == f"[{BR.SWAGGER}, urgent]" and us[1].mark == "[stunned]"


def test_a_turn_needs_room_a_new_sentence_and_a_new_feeling():
    far = "He walks along the wall of the garden and counts every single stone in it."
    assert BR.turns([_line(far, "awe"), _line("It is high.", "awed"), _line("Then it opens.", "stunned"), _line("He laughs.", "amused")]) == ["", "", "[stunned]", ""]      # the same feeling is no turn; the next one waits for its room
    assert BR.turns([_line(far[:-1]), _line("and there it opens.", "stunned")]) == ["", ""]      # never in the middle of a sentence
    assert BR.turns([]) == [] and BR.felt("measured") == "" and BR.felt("unafraid") == "" and BR.felt("With dread") == "with dread"


def test_the_writer_is_told_where_to_say_it():
    from whatifs import telling as TL
    assert all(BR.felt(w) for w in ("urgent", "afraid", "stunned", "awed", "dread", "troubled", "defiant", "amused", "delighted", "triumphant", "sure"))
    said = TL.DIVIDE % 1; assert all(w in said for w in ("urgent", "afraid", "stunned", "awed", "dread", "troubled", "defiant", "amused", "delighted", "triumphant", "sure"))
    assert "read out, not told" in open(os.path.join(os.path.dirname(TL.__file__), "data", "story", "crafts", "VOICE.md"), encoding="utf-8").read()
