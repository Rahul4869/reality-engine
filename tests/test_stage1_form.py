"""STAGE 1b, row 3 (24 Dec 2026): the writer's book is the paper as it stands, the form of a film is ONE narrator and a chain, and the deed of the title is there from the first frame. Chain and last line are hints: they go into the one rewrite and hold
nothing. Fake mode, no keys, no network."""
import hashlib, os
import pytest
from whatifs import storyshort as ST
from tests.test_story_write import asked, codes, raw      # noqa: F401 - fixture


def test_the_book_is_the_paper_with_its_newest_rules():
    b = " ".join(ST.book().split()); assert all(t in b for t in ("BUT NOW (trouble) - SO YOU (what he does about it)", "YOU are the one who does it, from the first word", "What somebody DOES, what a thing IS, never a mood", "the title question again at the worst moment"))
    p = os.path.join(os.path.dirname(ST.__file__), "data", "story", "STORY_BRAIN.md"); assert hashlib.sha256(open(p, "rb").read()).hexdigest() == ST.BOOKS["STORY_BRAIN.md"] == "8fd52c1af5466c9ac9a8c7b1d108cf74a3e776dfa6c60999500c20e6e03606b9"      # RULES 16: the book lost its "tired stranger"

def test_the_form_is_one_narrator_a_chain_and_a_last_line_that_answers_the_first_and_it_wins_over_the_book():
    f = " ".join(ST.form().split()); at = f.index("THE FORM OF THE FILM"); t = f[at:at + 1100]
    # RULES 16 (T1): sentences are plain and clear, never asked to be short
    assert all(w in t for w in ("where the book says otherwise, this form wins", "ONE narrator", '"you"', "present tense", "plain", "BECAUSE", "BUT NOW", "SO YOU", "the last line answers the first", "Hints, not rules", "A jump in time needs a bridge", "no last line that another film has"))

def test_the_first_shot_is_one_whole_thing_with_the_deed_in_it_and_no_second_is_asked_for():      # 24 Dec 2026, RULES_CHECK_FILMS row 5: 2.5 s came from two films
    f = " ".join(ST.form().split()); assert "The first shot: ONE whole thing, large, bright, with the deed of the title already going on in it at second 0, with or without a face." in f and "2.5 to 4 seconds" not in f and "before second 2" not in f and "0.4 to 1 second" not in f and "very short shots" not in f and "the CAUSE and its EFFECT are both seen within the first two seconds" in f
    r = raw(); x = r["beats"][0]["shots"][0]
    for s, there in ((0.9, True), (1.0, False), (2.4, False), (4.0, False)): x["seconds"] = s; st = ST.read(r); assert ("first_shot" in codes(st)) is there, s
    x["seconds"] = 0.9; st = ST.read(r); assert not [say for say in ST.broken(ST.faults(st)) if "first shot" in say] and "first_shot" not in ST.BROKEN

def test_a_film_lasts_as_long_as_its_story_and_never_a_minute(monkeypatch):
    f = " ".join(ST.form().split()); assert "as long as the story holds, 32 to 46 seconds in all; what does not change anything is cut" in f and "2.8 to 3.2 words a second while somebody speaks, as many words as the story needs (mostly 65 to 112)" in f and "45 seconds" not in f and ST.WPS == 3.0
    st = ST.read(raw())
    for want, code, holds in ((42.2, [], False), (28.0, [], False), (27.9, ["short"], False), (25.9, ["length"], True), (59.6, ["long"], False), (66.1, ["length"], True)):
        monkeypatch.setattr(ST, "seconds", lambda st: want); found = ST.faults(st); assert [c for c, _s in found if c in ("length", "long", "short")] == code and any("59.5 is the most" in say or "28 is the least" in say for say in ST.broken(found)) is holds, want


# ------------------------------------------------------------------ the chain and the last line
def test_the_judge_names_the_beats_that_can_be_taken_out_and_a_last_line_that_answers_nothing(asked):
    assert '"list": [' in ST.JUDGE and "nobody would miss" in ST.JUDGE and '"last_line": ' in ST.JUDGE
    asked.say["jury"] = [{"list": [3, 5], "last_line": "it speaks of the weather"}]; asked.say["story_writer"] = [raw(), raw()]; st, notes = ST.write("S1")
    assert [x[0] for x in asked.log] == ["story_writer", "jury", "story_writer"] and st["title"] and notes == []      # the calls a story has anyway; nothing is held
    back = asked.log[2][2]; assert "nobody would miss beat 3" in back and "nobody would miss beat 5" in back and "the last line does not land: it speaks of the weather" in back

@pytest.mark.parametrize("said", [[], None, "none", [0, "x", {"beat": 2}, 99]])
def test_what_the_judge_cannot_mean_is_left_out(asked, said):
    st = ST.read(raw()); n = len(st["beats"]); asked.say["jury"] = [{"list": said, "last_line": "none"}]; assert ST.judge(st, "S1")[0] == []
    asked.say["jury"] = [{"list": [n, 2, 3, 4, 5]}]; assert [c for c, _s in ST.judge(st, "S1")[0]] == ["list"] * 3 and not {"list", "last_line"} & set(ST.BROKEN)      # after the last beat nothing comes that could make sense

def test_the_writer_reads_the_oven_moment_word_for_word():
    """The owner's find (1326): a hint of section 4 in the book each order goes out with; no field of the form, no question of the judge."""
    line = ("- THE OVEN MOMENT (the owner's find, 1326): dough, cheese, oven, and all the while one waits for the golden pizza to be lifted out. By the second beat the viewer could DRAW the moment that is coming (that slipper will leave the floor); "
            "one thing in the picture shows how near we are and changes from beat to beat; the end gives exactly that, and one thing more. Never said aloud; what is held back is HOW it comes about.")
    b = ST.book(); assert line in b[b.index("## 4. HINTS"):b.index("## 5. ")].split("\n") and not any("oven" in w.lower().split() for w in (ST.form(), ST.JUDGE))

def test_what_the_viewer_waits_for_stands_in_the_first_two_beats():
    """The same find in our own stories: the bus of stop-time and the photo of the two brothers in the-reply are seen, small and unsaid, long before their beat. (REPAIR names its old violin in beat 2 since 25 Dec 2026: the vow is broken there.)"""
    import json; L = {n: json.loads(ST._file(f"first/{n}.json")) for n in ("stop-time", "the-reply")}; seen = lambda n: " ".join(x["start"] for b in L[n]["beats"][:2] for x in b["shots"]).lower(); said = lambda n: " ".join(l["say"] for b in L[n]["beats"][:2] for l in b["lines"]).lower()
    for n, thing, word in (("stop-time", "yellow school bus", "bus"), ("the-reply", "two small boys", "photo")): assert thing in seen(n) and word not in said(n), n
