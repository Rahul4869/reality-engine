"""HOW A LONG FILM ENDS (27 Dec 2026): one end, small payoffs planted early, and a question to the viewer that the first comment asks again. Made-up stories only (a man and a kettle)."""
import json

import pytest

from whatifs import comicfilm as CF, comicwrite as CW, filmlaws as FL, ladder as LAD, storyshort as SS
from tests.test_comicwrite import IDEA, Writer, good, steps
from tests.test_filmlaws_26dec import short
from tests.test_longposted_26dec import NOW, long, said      # noqa: F401 - said is a fixture

ASK = "is it the kettle or the window"


@pytest.fixture(autouse=True)
def _the_flat_drawer(setting): setting("COMIC_DRAWER", "cutout")      # the made-up papers have people of the flat drawings


def faults(ls, **more): return FL.faults(dict(FL.named(ls), **more), "long")
def sec(ls, i): return f"line {i} (at {CW.times(CW.estimate(ls))[0][i][0]:.1f} s)"


def said_in(say):
    """good() with this question; two lines before it are cut short, so that a long one does not run the film past law 10's minute."""
    ls = good(); ls[144]["say"] = ls[145]["say"] = ls[148]["say"] = "he waits"; ls[149]["say"] = say
    return ls


def one(ls, i, words):
    """Exactly this fault, on line i with its second, and the tail of the writer stays clean."""
    got = faults(ls)
    assert len(got) == 1 and got[0].startswith(sec(ls, i) + ": ") and words in got[0] and got[0].isascii(), got


def old():
    """A paper written before: its last line talks on, the picture asks to subscribe, nothing carries "paid_from"."""
    ls = good()
    for l in ls: l.pop("paid_from", None)
    ls[149].update(say="the man and the kettle wait now", shown="subscribe", ask=False)
    return ls


def test_a_paper_with_a_right_end_is_green():
    ls = good()
    assert ls[149]["say"] == ASK and ls[149]["ask"] and faults(ls) == [] and CW.tail_faults(ls) == [] and CW.counts(ls, CW.estimate(ls)) == []


# ------------------------------------------------------------------ (a) the question
def test_no_question_at_the_end_is_named_at_the_answer():
    ls = good(); ls[149]["ask"] = False
    one(ls, 148, "no question to the viewer")


@pytest.mark.parametrize("say, words", [("now tell me is it really the old kettle or is it the wide window there now", "17 words, over 16"),
                                        ("comment is it the kettle or the window", "comment"), ("is it the kettle you like or the window", "like"),
                                        ("subscribe is it the kettle or the window", "subscribe"), ("share is it the kettle or the window", "share")])
def test_a_question_too_long_or_begging_is_named(say, words):
    ls = said_in(say)
    got = faults(ls)
    assert got and all(x.startswith(sec(ls, 149) + ": ") for x in got) and any(words in x for x in got), got


def test_sixteen_words_are_not_too_many():
    ls = said_in("now tell me is it really the old kettle or is it the wide window there")
    assert len(ls[149]["say"].split()) == 16 and faults(ls) == []


# ------------------------------------------------------------------ (b) both sides are shown before
@pytest.mark.parametrize("say", ["is it the kettle or the giraffe", "is it the giraffe or the window", "is it the kettle and the window"])
def test_a_side_the_film_never_showed_is_named(say):
    ls = good(); ls[149]["say"] = say
    one(ls, 149, "both sides")


@pytest.mark.parametrize("say", ["is it Tom or the window", "is it place3 or the kettle", "The giraffe? Is it the kettle, or the window?", "Key or kettle?"])
def test_a_side_may_stand_in_a_name_a_place_or_a_thing(say):
    ls = said_in(say)
    assert faults(ls) == []


def test_a_word_of_a_later_line_or_a_small_word_shows_no_side():
    ls = good(); ls[149]["say"] = "is it the or the window"
    one(ls, 149, "both sides")


# ------------------------------------------------------------------ (c) no new danger, (d) small payoffs
@pytest.mark.parametrize("size", [7, 9])
def test_a_new_danger_after_the_last_out_is_named_where_it_comes(size):
    ls = good(); ls[142]["loss"] = {"what": "the bakery", "size": size, "way": "up"}      # the same worry again, so that law 10 counts no new one
    one(ls, 142, "after the last danger")


def test_a_small_worry_after_the_last_out_may_stand():
    ls = good(); ls[142]["loss"] = {"what": "the bakery", "size": 6, "way": "up"}
    assert faults(ls) == []


@pytest.mark.parametrize("spoil", [lambda ls: ls[140].pop("paid_from"), lambda ls: ls[140].update(paid_from="a lid nobody planted"), lambda ls: ls[140].update(paid_from=100),
                                   lambda ls: ls[130].update(paid_from=ls[140].pop("paid_from"))], ids=["none", "not planted", "second half", "before the out"])
def test_fewer_than_two_payoffs_after_the_last_out_are_named_at_the_out(spoil):
    ls = good(); spoil(ls)
    one(ls, 136, "paid_from")


def test_a_payoff_may_name_the_line_of_the_first_half_by_its_number():
    ls = good(); ls[140]["paid_from"], ls[142]["paid_from"] = 4, 8
    assert faults(ls) == []


def test_a_paper_without_loss_marks_hears_nothing_of_the_dangers_and_payoffs():
    ls = good()
    for l in ls: l.pop("loss", None); l.pop("paid_from", None)
    got = faults(ls)
    assert len(got) == 1 and "no line says what can be lost" in got[0], got


def test_a_long_film_begs_for_nothing():
    ls = good(); ls[149]["shown"] = "subscribe"
    one(ls, 149, "subscribe, comment or share")


# ------------------------------------------------------------------ the tail
def test_talk_after_the_answer_is_still_a_tail():
    ls = old(); ls[149]["say"] = "the man and the kettle wait now and then they wait for morning"
    got = CW.tail_faults(ls)
    assert len(got) == 1 and got[0].startswith("line 148: ") and f"at most {FL.END_AFTER_S:g} s" in got[0], got


def test_only_the_question_stands_after_the_answer():
    ls = good(); ls.insert(149, dict(ls[148], say="and so he sits", answer=False, story_end=False))
    got = CW.tail_faults(ls)
    assert len(got) == 1 and got[0].startswith("line 149: ") and "only the question" in got[0], got
    ls = good(); ls.append(dict(ls[149], say="or is it", ask=False))
    assert any(x.startswith("line 150: ") and "only the question" in x for x in CW.tail_faults(ls))


def test_the_question_starts_soon_and_the_film_ends_soon_after_it():
    ls = good(); ls.insert(149, dict(ls[148], say="SILENCE [he waits, 7 s]", answer=False, story_end=False))
    assert any(x.startswith("line 150: ") and "at most 6 s" in x for x in CW.tail_faults(ls))
    ls = good(); ls[149].update(big=True, hold=3)
    got = CW.tail_faults(ls)
    assert len(got) == 1 and got[0].startswith("line 149: ") and "3.0 s after its question" in got[0], got
    ls = good(); ls[149]["say"] = "now tell me is it really the old kettle or is it the wide window there"
    assert CW.tail_faults(ls) == [], "the seconds count from the end of the question, not of the answer"


def test_the_ends_of_the_law_carry_the_new_tail_faults_with_their_seconds():
    ls = good(); ls.insert(149, dict(ls[148], say="and so he sits", answer=False, story_end=False))
    got = [x for x in CW.ends(ls, [{"name": f"tea {k}", "line": k} for k in range(8)]) if "only the question" in x]
    assert got and got[0].startswith("at ") and "next film" not in got[0], got


# ------------------------------------------------------------------ the writer is told
def test_a_line_keeps_the_question_and_its_payoff():
    l = CW.read_line({"say": "A or B?", "place": "porch", "ask": "true", "paid_from": "kettle"})
    assert l["ask"] is True and l["paid_from"] == "kettle"


def test_only_the_last_act_is_told_the_form_of_the_question(tmp_path):
    seen = []

    class Heard(Writer):
        def __call__(self, role, prompt, **kw):
            if kw["step"] == "words": seen.append(kw["system"])
            return super().__call__(role, prompt, **kw)

    CW.write(IDEA, "T1", ask=Heard(), spent=lambda ep: 0.0, work=str(tmp_path))
    assert len(seen) == 3 and [CW.END_ASK in s for s in seen] == [False, False, True]
    assert '"ask": true' in CW.END_ASK and '"paid_from"' in CW.END_ASK and " or " in CW.END_ASK and "\n" not in CW.END_ASK


def test_the_law_says_it():
    law = SS._file("LONG_LAW.md"); pt = {int(l.split(".")[0]): l for l in law.split("THE ARC AND THE ENDS", 1)[1].splitlines() if l[:1].isdigit()}
    end = pt[33].split(". ", 1)[1]
    assert end.startswith("THE END.") and len(end.split()) <= 90 and law.isascii()
    for w in ("no new danger", "nothing big", "planted in the first half", "five seconds", "first scene", "first minute", "question", "two words", "No other film", "subscription"): assert w in end, w
    assert "question to the viewer" in pt[19]


# ------------------------------------------------------------------ a paper written before
def seeded(tmp_path, lines):
    """A Book that already holds its last act, as one written before this change does."""
    got = {"lines": [CW.read_line(x) for x in lines[100:]], "chapters": [{"name": f"tea for one 2{j}", "line": 12 * j} for j in range(4)]}
    (tmp_path / "act3.json").write_text(json.dumps({"result": got, "usual": 0, "most": 0}))
    w = Writer(); w.lines = lines; return w


def test_a_paper_kept_in_a_book_from_before_goes_through_and_so_does_its_mend(tmp_path):
    w = seeded(tmp_path, old())
    _spine, lines, _ch, _book, _purse = CW.write(IDEA, "T2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert "laws" not in steps(w) and lines[149]["shown"] == "subscribe"
    w = Writer(laws=lambda p: {"lines": []}); w.lines = old()
    CW.write(IDEA, "T2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path), points=[["33. THE END."]])
    assert steps(w) == ["laws"]


def test_a_paper_written_now_is_judged_also_when_its_job_goes_on_later(tmp_path):
    w = Writer(laws=lambda p: {"lines": [{"i": 0, "to": [CW.read_line(old()[0])]}]}); w.lines = old()
    for _ in range(2):
        with pytest.raises(CW.NotReady) as x: CW.write(IDEA, "T3", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
        assert any("no question to the viewer" in f for f in x.value.faults)


def test_an_old_paper_still_asks_once_after_its_story():
    assert faults(old(), old_end=True) == []
    ls = old(); ls[149].pop("shown"); ls[60]["shown"] = "subscribe"
    got = faults(ls, old_end=True)
    assert len(got) == 1 and "before the story has ended" in got[0], got


# ------------------------------------------------------------------ the first comment
def commented(setting, said, lines):
    setting("PAUSED", "FALSE"); setting("SHORT_OWN_COMMENT_ON", "TRUE"); long("SF1")
    rec = {"engine": "rule", "palette": "sea", "opening": "thing", "ending": "gift"}
    CF.SPL._row(CF.REC, "SF1", NOW, json=json.dumps(CF.short_rec({"title": "T"}, rec, {"lines": lines})))
    assert LAD.own_comment(NOW) == 1
    return said[0][1]


def test_the_first_comment_asks_the_films_own_question(setting, said):      # noqa: F811
    assert commented(setting, said, good()) == ASK + "?"


def test_a_question_that_has_its_mark_is_taken_word_for_word(setting, said):      # noqa: F811
    ls = good(); ls[149]["say"] = "So: the kettle, or the window?"
    assert commented(setting, said, ls) == "So: the kettle, or the window?"


def test_a_film_without_the_question_gets_the_comment_as_before(setting, said):      # noqa: F811
    ls = old(); ls[61]["say"] = "is it the kettle or the window"      # the ONE question inside the story is not the end's
    assert commented(setting, said, ls) == '"What if SF1": what would you have done first?'


# ------------------------------------------------------------------ a Short
def test_a_short_is_untouched():
    ls = short()
    assert FL.faults(FL.named(ls), "short") == []
    ls[-1].update(ask=False); ls[6].update(say="subscribe for the next walk")
    assert FL.faults(FL.named(ls), "short") == []
