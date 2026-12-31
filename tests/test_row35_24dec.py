"""Build list row 35 (24 Dec 2026): a story that is not written yet is priced as the films are now, not as the five longer ones of 23 December were."""
import json, os
from whatifs import storyrun as STR, storyshort as ST
from whatifs.storyshort import first_list      # as it ships (tests/conftest.py)

def test_the_mean_of_a_story_is_the_mean_of_the_shipped_films():
    films = first_list(); n = len(films); mean = lambda f: sum(f(x) for x in films) / n; assert n and (STR.MEAN["pictures"], STR.MEAN["clips"]) == (ST.PICTURES, ST.CLIPS)      # the size rule (24 Dec 2026)
    assert abs(STR.MEAN["pictures"] - mean(lambda x: len(ST.pictures(x)))) <= 1 and abs(STR.MEAN["clips"] - mean(lambda x: len(ST.filmed(x)))) <= 1 and abs(STR.MEAN["seconds"] - mean(ST.seconds)) <= 2
