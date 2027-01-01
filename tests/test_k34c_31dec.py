"""JOB K34c: the loud glow stays on every cover, in the colour of the film's own kind (the desk's ruling of 31 December 2026). See docs/CURRENT/SYSTEM.md."""
import re

from whatifs import loudcover as LC, tellkind as TK

IDEA = {"situation": "a moment", "hero": "calm, holding on", "others": "a crowd in awe", "place": "a harbour", "word": "", "from_line": 0}
OLD = "hot magenta neon from one side and electric cyan from the other"


def film(kind): return {"title": "Title One", "lines": [{"say": "a b", "seen": "c"}], "paper": {"tell_kind": kind, "people": [{"name": "Ann", "looks": "a green coat"}]}}
def glow(text): return re.search(r"strong painted light[^.]*?along every edge", text).group()


def test_every_kind_keeps_the_loud_glow_in_its_own_colour(setting):
    for k, v in (("COMIC_ON", "TRUE"), ("PAINTED_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE")): setting(k, v)
    said = {k: glow(LC.order(IDEA, film(k))) for k in LC.KINDS}
    for kind, line in said.items():
        assert all(colour in line for colour in LC.GLOW[kind]), (kind, line)
    assert not any(OLD in LC.order(IDEA, film(k)) for k in LC.KINDS)
    assert "lamp amber" in said["UNCANNY"] and not re.search(r"magenta|cyan|blue|violet", said["UNCANNY"])      # one small lamp
    assert "ice blue" in said["LOVE"] and "violet" in said["LOVE"] and "magenta" not in said["LOVE"] and "cyan" not in said["LOVE"]
    assert len(set(said.values())) >= 8, said      # the kinds no longer look alike at the edges
    assert set(LC.GLOW) == set(LC.KINDS)


def test_the_words_colour_still_stands_nowhere_else(setting):
    for k, v in (("COMIC_ON", "TRUE"), ("PAINTED_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE")): setting(k, v)
    for kind, colour, gone in (("LOVE", "hot magenta", "violet"), ("WISH", "molten gold with a gold glow", "gold"), ("DANGER", "signal red", None), ("RISE", "molten gold with a gold glow", "gold")):
        line = glow(LC.order(dict(IDEA, word="oh, fine.", colour=colour), film(kind)))
        assert gone is None or gone not in line, (kind, colour, line)
        assert "light" in line and "along every edge" in line


def test_one_call_of_ideas_may_not_put_a_lover_at_stake_more_than_one_time_in_three(setting):
    """K34c: six films of six had a woman he loves at stake; 19 of 24 ideas of one run did."""
    from whatifs import comicidea as CI
    for k, v in (("COMIC_ON", "TRUE"), ("PAINTED_ON", "TRUE"), ("WORLDS_ON", "TRUE"), ("TELLING_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE")): setting(k, v)
    order = CI._idea_system()
    assert "Only one idea in three puts a lover at stake." in order and "a foe that should win" in order
    assert "What is at stake is somebody we can see and would miss" in order and "can save them." in order      # the stake itself stays


def test_a_word_on_the_cover_must_mean_something_to_a_stranger(setting, monkeypatch):
    """K34c: four of six covers carried a word only the film explains ("CHIN", "TURN ROUND")."""
    from whatifs import models as M
    for k, v in (("COMIC_ON", "TRUE"), ("PAINTED_ON", "TRUE"), ("TELLING_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE")): setting(k, v)
    asked = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": []})
    LC.ideas({"id": "x"}, film("NATURE"))
    assert "that somebody SAYS in the film and a stranger understands alone, or a count" in asked[0]
