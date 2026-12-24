"""STAGE 1b, row 3 (24 Dec 2026): the writer's book is the paper as it stands, the form of a film is ONE narrator and a chain, and nothing cuts away before second 2. Chain and last line are notes of taste: they go into the one rewrite and hold
nothing. Fake mode, no keys, no network."""
import hashlib, os
import pytest
from whatifs import storyshort as ST
from tests.test_story_write import asked, codes, raw      # noqa: F401 - fixture


def test_the_book_is_the_paper_with_its_newest_rules():
    b = " ".join(ST.book().split()); assert all(t in b for t in ("BUT NOW (trouble) - SO YOU (what he does about it)", "YOU are the one who does it, from the first word", "FIRST SENTENCE = what somebody DOES this second", "THE TITLE QUESTION comes back in the middle"))
    p = os.path.join(os.path.dirname(ST.__file__), "data", "story", "STORY_BRAIN.md"); assert hashlib.sha256(open(p, "rb").read()).hexdigest() == ST.BOOKS["STORY_BRAIN.md"] == "30b58b56d2349a7bf2f0a62dd98e6f3a1c8ffc786fd9cfc458c141b0fcb83a66"

def test_the_form_is_one_narrator_a_chain_and_a_last_line_that_answers_the_first_and_it_wins_over_the_book():
    f = " ".join(ST.form().split()); at = f.index("THE FORM OF THE FILM"); t = f[at:at + 900]
    assert all(w in t for w in ("where the book says otherwise, this form wins", "ONE narrator", '"you"', "present tense", "short", "BECAUSE", "BUT NOW", "SO YOU", "The last line answers the first", "no cut in time", "no last line that another film has"))

def test_the_first_shot_stands_two_and_a_half_seconds_at_least_and_a_shorter_one_is_a_note():
    f = " ".join(ST.form().split()); assert "The first shot lasts 2.5 to 4 seconds: ONE whole thing, large, with the deed of the title already going on in it; nothing cuts away before it ends." in f and "before second 2" not in f and "0.4 to 1 second" not in f and "very short shots" not in f and "the CAUSE and its EFFECT are both seen within the first two seconds" in f
    r = raw(); x = r["beats"][0]["shots"][0]
    for s, there in ((2.4, True), (2.5, False), (4.0, False)): x["seconds"] = s; st = ST.read(r); assert ("first_shot" in codes(st)) is there, s
    x["seconds"] = 1.9; st = ST.read(r); assert not [say for say in ST.broken(ST.faults(st)) if "first shot" in say] and "first_shot" not in ST.BROKEN

def test_a_film_lasts_42_to_59_seconds_at_the_pace_of_the_niche(monkeypatch):
    f = " ".join(ST.form().split()); assert "43 to 48 seconds in all and 100 to 110 spoken words" in f and "2.5 to 2.6 words a second over the whole film" in f and "about 3 words a second while somebody speaks" in f and "45 seconds" not in f and ST.WPS == 3.0
    st = ST.read(raw())
    for want, code in ((42.2, []), (40.0, []), (39.9, ["length"])):
        monkeypatch.setattr(ST, "seconds", lambda st: want); found = ST.faults(st); assert [c for c, _s in found if c in ("length", "long")] == code and any("must run 42 to 59.5" in say for say in ST.broken(found)) is bool(code), want


# ------------------------------------------------------------------ the chain and the last line
def test_the_judge_names_the_beats_that_can_be_taken_out_and_a_last_line_that_answers_nothing(asked):
    assert '"list": [' in ST.JUDGE and "taken out" in ST.JUDGE and '"last_line": ' in ST.JUDGE
    asked.say["jury"] = [{"list": [3, 5], "last_line": "it speaks of the weather"}]; asked.say["story_writer"] = [raw(), raw()]; st, notes = ST.write("S1")
    assert [x[0] for x in asked.log] == ["story_writer", "jury", "story_writer"] and st["title"] and notes == []      # the calls a story has anyway; nothing is held
    back = asked.log[2][2]; assert "beat 3 can be taken out and the next one still makes sense" in back and "beat 5 can be taken out" in back and "the last line does not answer the first: it speaks of the weather" in back

@pytest.mark.parametrize("said", [[], None, "none", [0, "x", {"beat": 2}, 99]])
def test_what_the_judge_cannot_mean_is_left_out(asked, said):
    st = ST.read(raw()); n = len(st["beats"]); asked.say["jury"] = [{"list": said, "last_line": "none"}]; assert ST.judge(st, "S1")[0] == []
    asked.say["jury"] = [{"list": [n, 2, 3, 4, 5]}]; assert [c for c, _s in ST.judge(st, "S1")[0]] == ["list"] * 3 and not {"list", "last_line"} & set(ST.BROKEN)      # after the last beat nothing comes that could make sense
