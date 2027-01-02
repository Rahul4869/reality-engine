"""2 Jan 2027: a person who calls is never heard as an animal or a crowd, and no voice of the library is bent to sound like another. No key, no network; every line is invented."""
import pytest

from whatifs import flowplan as FP, stagesound as SO


@pytest.mark.parametrize("name, said, seen, kept", [
    ("dog_growl", "He shouted for help across the ice.", "The man in the grey coat stands at the edge.", False), ("crowd_scream", "He called her name twice.", "The man stands alone.", False), ("kids_scream", "She cried out.", "The tall woman lifts her arm.", False),
    ("boss_roar", "He shouted for help across the ice.", "The man stands at the edge.", True), ("dog_growl", "He shouted, and the dog answered.", "The man stands at the edge.", True), ("crowd_scream", "He called her name.", "Behind him the crowd runs.", True),
    ("dog_bark", "Nobody was on the road.", "An empty road.", True), ("thunder", "He shouted into the storm.", "The man stands at the edge.", True)])
def test_who_calls_is_heard_as_a_person_or_by_the_narrators_words_alone(name, said, seen, kept): assert FP.own_voice(name, said, seen) is kept


def test_a_voice_that_comes_twice_is_not_bent_and_a_thing_still_is(monkeypatch):
    monkeypatch.setattr(SO, "_sisters_of", lambda n: []); blows = [{"name": n, "t": t} for n, t in (("boss_roar", 1.0), ("boss_roar", 9.0), ("door_slam", 2.0), ("door_slam", 12.0))]
    got = SO._turns(blows); assert got.get(id(blows[1]), ("boss_roar", 0)) == ("boss_roar", 0) and got[id(blows[3])] == ("door_slam", -2.0)
