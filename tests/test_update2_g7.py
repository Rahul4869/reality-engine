"""UPDATE2 G7 (prompts.py): of the two thumbnail candidates a long video already gets, the RUNNER-UP is asked as two panels (before | after, or
you | the thing) with the same 1-3 words; the main one stays as today. No real person's face, no other channel's look. Fake mode."""
from whatifs import prompts as P


def test_the_runner_up_is_two_panels_with_the_same_words():
    r = P.RUNNER_UP
    assert "TWO PANELS side by side in one 16:9 frame" in r and "before | after" in r and "you | the thing" in r, r
    assert "thumb_text_b is the SAME 1-3 words as thumb_text" in r and "no real person's face, no other channel's look" in r, r
    assert r.count("DIFFERENT idea") == 1 and "under-performs" in r                     # the order U1 J 199 placed, still one order


def test_the_main_thumbnail_stays_as_today():
    assert "EXACTLY THREE elements, nothing else: (1) ONE focal subject" in P.PACKAGER and "PANEL" not in P.PACKAGER.upper()
    assert P.PACKAGER.count("@@RUNNER_UP@@") == 1
