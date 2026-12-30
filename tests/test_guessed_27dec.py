"""THE ENDING NOBODY GUESSES (27 Dec 2026): two strangers guess the ending from the first two thirds of the spine; a guessed ending is tried in full at two thirds and fails in the mend. Made-up stories only (a man and a kettle)."""
import pytest
from whatifs import comicwrite as CW, core
from tests.test_comicwrite import IDEA, Writer, spine, steps

GUESS_TEXT = "he gives up the kettle and it works"


@pytest.fixture(autouse=True)
def _on(setting):
    setting("COMIC_DRAWER", "cutout"); setting("ENDING_GUESS_ON", "TRUE")


class Guesser(Writer):
    """The comic writer's faked answers, plus the guessing strangers and their judge."""
    def __init__(self, right=(True, True), bad=False, **kw):
        super().__init__(**kw); self.right = list(right); self.bad = bad; self.seen = []; self.nguess = 0
        self.answers = [{"guess": GUESS_TEXT, "sure": 80}, {"guess": GUESS_TEXT, "sure": 70}]

    def __call__(self, role, prompt, **kw):
        self.seen.append((kw.get("step"), prompt, kw.get("system") or ""))
        if kw.get("step") == "guess":
            self.log.append((role, "guess"))
            if self.bad: return {}
            if "RIGHT OR WRONG" in (kw.get("system") or ""): return {"right": list(self.right)}
            got = self.answers[min(self.nguess, len(self.answers) - 1)]; self.nguess += 1; return dict(got)
        return super().__call__(role, prompt, **kw)


def mend_prompts(w): return [p for s, p, _y in w.seen if s == "mend"]


def test_both_strangers_guessing_the_ending_mends_it_even_when_they_named_nothing_else(tmp_path):
    w = Guesser(right=(True, True)); got = CW.run(IDEA, "G1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w)[:9] == ["spine", "guess", "guess", "guess", "strangers", "strangers", "mend", "strangers", "strangers"]
    assert [r for r, s in w.log if s == "guess"] == ["gem_pro", "story_reader", "gem_pro"]
    asked = mend_prompts(w); assert len(asked) == 1
    for words in (f'"{GUESS_TEXT}"', "TRIED in full at about two thirds and FAIL", "planted in the first minute",
                  "the end he did not see", "same one rule", "bigger and more dangerous", "hero's own idea", "in deeds"):
        assert words in asked[0], words
    assert got["guessed"] == {"guesses": w.answers, "right": [True, True], "n": 2} and got["paper"]["guessed"]["n"] == 2


def test_the_guess_sees_only_the_first_two_thirds_and_the_judge_sees_the_guesses_and_the_last_scenes(tmp_path):
    w = Guesser(); purse = CW.Purse("G2", spent=lambda ep: 0.0); book = CW.Book("G2", str(tmp_path))
    got = CW.guess_step(spine(), purse, w, book)
    asked = [(p, y) for s, p, y in w.seen if s == "guess"]
    assert len(asked) == 3                            # the two guesses, then the judge
    for prompt, _system in asked[:2]:
        assert "8. BUT scene 7 with the kettle" in prompt and "scene 11 with the kettle" not in prompt, prompt
    judge, _system = asked[2]                         # the judge sees the guesses and the real last scenes
    assert GUESS_TEXT in judge and "12. BUT scene 11 with the kettle" in judge


def test_one_stranger_guessing_is_the_same_note_softer_and_still_mends(tmp_path):
    w = Guesser(right=(True, False)); got = CW.run(IDEA, "G3", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w).count("mend") == 1 and got["guessed"]["n"] == 1
    asked = mend_prompts(w)[0]
    assert "one stranger guessed" in asked and "both strangers guessed" not in asked and f'"{GUESS_TEXT}"' in asked
    assert "TRIED in full at about two thirds and FAIL" in asked


def test_nobody_guessing_mends_nothing(tmp_path):
    w = Guesser(right=(False, False)); got = CW.run(IDEA, "G4", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert "mend" not in steps(w) and got["guessed"] == {"guesses": w.answers, "right": [False, False], "n": 0}


def test_a_guess_that_cannot_be_read_never_holds_the_film(tmp_path, capsys):
    w = Guesser(bad=True); got = CW.run(IDEA, "G5", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert got["guessed"] == {"guesses": [], "right": [], "n": 0} and "mend" not in steps(w)
    assert capsys.readouterr().out.count("ending guess skipped") == 1


def test_no_money_for_the_guess_is_nobody_guessed_and_no_call_is_made(tmp_path):
    w = Guesser(); purse = CW.Purse("G6", spent=lambda ep: 449.0)
    got = CW.guess_step(spine(), purse, w, CW.Book("G6", str(tmp_path)))
    assert got == {"guesses": [], "right": [], "n": 0} and w.log == []


def test_a_resumed_film_never_pays_for_the_guess_twice(tmp_path):
    book = CW.Book("G7", str(tmp_path)); first = CW.guess_step(spine(), CW.Purse("G7", spent=lambda ep: 0.0), Guesser(), book)
    w = Guesser(bad=True); again = CW.guess_step(spine(), CW.Purse("G7", spent=lambda ep: 0.0), w, book)
    assert again == first and w.log == []


def test_the_cut_is_a_counted_place_at_about_two_thirds():
    assert CW.guess_cut(spine()) == 8                 # 12 scenes: the first eight, never the climax at the end
    nine = spine(); nine["scenes"] = nine["scenes"][:9]
    assert CW.guess_cut(nine) == 6
    assert CW.read_guess({"guess": "  he   gives up ", "sure": 150}) == {"guess": "he gives up", "sure": 100}
    assert CW.read_guess({"guess": "the end", "sure": -5})["sure"] == 0
    assert CW.read_right({"right": [True, "yes"]}) == [True, True] and CW.read_right({"right": [0, False]}) == [False, False]
    with pytest.raises(ValueError): CW.read_right({"right": [True]})


def test_switch_off_skips_the_guess_and_the_cell_ships_true(tmp_path, setting):
    assert core.DEFAULTS["ENDING_GUESS_ON"][0] == "TRUE"
    setting("ENDING_GUESS_ON", "FALSE")
    w = Writer(); got = CW.run(IDEA, "G8", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert "guess" not in steps(w) and got["guessed"] == {"guesses": [], "right": [], "n": 0}


def test_the_money_tells_the_guess_step_right(setting):
    setting("PROMISE_ON", "TRUE")      # the promise steps stand in the writing price while their cell does, as the guess does
    from whatifs import comicfilm as CF
    assert CW.ROLE["guess"] == CW.ROLE["strangers"] and CW.CALLS["guess"] == 3 and CW.STEP_INR["guess"] > 0
    steps_inr = {k: v for k, v in CW.STEP_INR.items() if k not in ("moments", "guess") + CW.MASTER_STEPS and not k.startswith("retell_")}      # the craft masters are bought at the film, not in the writing
    usual = float(sum(CW.inr(v) for v in steps_inr.values())) + CW.repair_inr()
    assert CF.writing_inr() == pytest.approx(usual + CW.inr(CW.STEP_INR["guess"])) and CF.writing_inr(most=True) > CF.writing_inr()


def test_the_law_says_the_ending_is_tried_and_fails_and_keeps_its_marks():
    law = CW.law(); lines = ("The ending the viewer expects is tried in full and fails.",
                             "No riddle, hidden word, wise line, keepsake, letter, portrait, locket or last words is the climax: the biggest danger is.",
                             "One rule a child can repeat; a second rule is shown happening, never explained.")
    assert sum(len(x) for x in lines) + 2 <= 500
    for line in lines:
        assert line in law and not line[0].isdigit() and not line.startswith("- ")
    assert len(CW.law_marks()) == len([x for x in law.splitlines() if x.strip()])
    assert CW.new_points([m for m, x in CW._points()[0] if x not in lines]) == list(lines)


def test_the_lesson_book_reads_guessed_beside_how_long_viewers_stay():
    from tests.test_comicwrite import good
    from whatifs import lessons as LS
    assert "guessed" in LS.FEATURES
    paper = {"lines": good()[:10], "guessed": {"guesses": [{"guess": "a", "sure": 80}, {"guess": "b", "sure": 10}], "right": [True, False], "n": 1}}
    assert LS.paper_features(paper)["guessed"] == 0.5 and LS.features_at(paper, 1.0)["guessed"] == 0.5
    assert LS.paper_features({"lines": good()[:10]})["guessed"] == LS.NOT_KNOWN   # never read: not known, never 0
