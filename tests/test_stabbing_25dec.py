"""One word threw a whole story away (25 Dec 2026, the first round written ahead on the live channel): "a picture shows 'stabbing'". A finger that stabs at a paper, and a stable, are no violence; a knife and a man who is stabbed stay out."""
import copy
import pytest
from whatifs import storyshort as ST
from tests.test_story_write import raw

def shows(words):
    st = ST.read(raw()); st = copy.deepcopy(st); ST.shots(st)[1]["act"] = words; return [u for u in ST.unsafe(st) if "picture shows" in u]

@pytest.mark.parametrize("words", ["The boss is stabbing a finger at the paper.", "She stabs at the button with her thumb.", "He stabs his finger into the air.", "A horse looks out of its stable.", "He holds the ladder stable.", "She stabs the big red button."])
def test_a_finger_and_a_stable_are_no_violence(words): assert shows(words) == []

@pytest.mark.parametrize("words", ["A skilled cook sips his diet cola.", "She rifles through the drawer.", "A toaster is smoking on the shelf.", "A smoking toaster flies past.", "A bloodhound sniffs the shoe.", "He eats with a knife and fork.", "A butter knife slides over the toast.", "The kids fire a water gun.", "She holds a glue gun over the box.", "You see it with the naked eye.", "A blood-red door."])
def test_other_words_that_begin_like_a_harmful_one_or_mean_something_else(words): assert shows(words) == []

@pytest.mark.parametrize("words", ["He points a rifle.", "He is smoking on the stairs.", "A smoking gun.", "Blood on the floor.", "He lifts a knife.", "A gun lies on the table.", "She stands there naked.", "He holds a water gun and a pistol."])
def test_the_harmful_ones_stay_out(words): assert shows(words)

@pytest.mark.parametrize("words", ["He stabs the man.", "A man lies stabbed on the floor.", "Stabbing him in the back, he laughs.", "She stabs with a knife.", "He stabs her finger with a knife.", "A stab in the dark."])
def test_a_wound_stays_out(words): assert shows(words)
