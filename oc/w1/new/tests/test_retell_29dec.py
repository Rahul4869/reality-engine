"""The stranger's retelling of the opening (29 Dec 2026): strangers, judge, mend, round two, its cost and its lesson."""
import importlib
import os
import pytest
from whatifs import comicwrite as CW
from whatifs import core
from whatifs import retell as RT
from tests.test_comicwrite import good, spine as base_spine, IDEA, Writer


@pytest.fixture(autouse=True)
def _the_old_drawer(setting): setting("COMIC_DRAWER", "cutout")


@pytest.fixture(autouse=True)
def _retell_cell(setting): setting("RETELL_ON", "TRUE")


def truth(sp=None, title="The singing kettle"):
    return RT.truth_of(sp or base_spine(), title)


def answer(sp=None, **over):
    t = truth(sp)
    d = {"who": t["hero"], "can": t["can"], "rule": t["rule"], "how": t["how"],
         "loss": t["loss"], "wait": t["wait"], "unclear": []}
    if t["foe"]: d["foe"] = t["foe"]
    d.update(over)
    return d


def riddle(sp=None):
    d = answer(sp)
    d["rule"] = "GUESS"; d["wait"] = "GUESS"
    return d


def marks(right=None, n=2, asked=None):
    asked = list(asked or RT.FIELDS)
    right = set(asked) if right is None else set(right)
    return {"marks": [{"s": s, "f": f, "v": "right" if f in right else "wrong"} for s in range(n) for f in asked]}


def marks2(right=None, asked=None, v="right"):
    asked = list(asked or RT.FIELDS)
    right = set(asked) if right is None else set(right)
    return {"marks": [{"s": 0, "f": f, "v": v if f in right else "wrong"} for f in asked]}


def ask(say):
    class A:
        def __init__(self): self.log = []
        def __call__(self, role, prompt, **kw):
            step = kw["step"]; self.log.append((step, prompt, role))
            if step not in say: raise AssertionError(f"unexpected step {step}")
            v = say[step]
            return v() if callable(v) else v
    return A()


def purse(ep="T1"):
    return CW.Purse(ep, spent=lambda ep: 0.0)


def mended(lines, i=0):
    l = dict(lines[i]); words = l["say"].split()
    l["say"] = " ".join(words[:-1] + ["now"]) if len(words) > 1 else l["say"] + " now"
    return CW.read_line(l)


def test_a_clear_opening_costs_three_small_stranger_calls_and_changes_nothing(tmp_path):
    lines = good(); sp = base_spine()
    a = ask({"retell_a": answer(sp), "retell_b": answer(sp), "retell_judge": lambda: marks(set(RT.asked_of(truth(sp))), 2, RT.asked_of(truth(sp)))})
    got = RT.make(lines, sp, purse(), a, CW.Book("T2", str(tmp_path)), title="The singing kettle")
    steps = [s for s, _p, _r in a.log]
    assert steps == ["retell_a", "retell_b", "retell_judge"], steps
    assert [r for _s, _p, r in a.log][:2] == ["story_retell", "story_retell"]
    assert got["lines"] == lines and got["retell"] == {}
    assert sorted(x for x in (os.path.basename(y) for y in tmp_path.iterdir()) if x.startswith("retell_")) == ["retell_a.json", "retell_b.json", "retell_judge.json"]


def test_the_stranger_order_has_the_meaning_of_every_field_and_numbered_lines_from_zero_with_who(tmp_path):
    lines = good(); sp = base_spine(); sp["foe"] = "the sister"
    a = ask({"retell_a": answer(sp), "retell_b": answer(sp), "retell_judge": lambda: marks(set(RT.asked_of(truth(sp))), 2, RT.asked_of(truth(sp)))})
    RT.make(lines, sp, purse(), a, CW.Book("T2b", str(tmp_path)), title="The singing kettle")
    prompt = a.log[0][1]
    assert "0. second" in prompt and "1. second" in prompt
    assert "hero" in prompt and "narrator" in prompt
    for phrase in ("who acts and why", "what he can do", "its rule in one sentence", "what was SEEN to do it",
                   "who is against him and what he wants", "what the hero stands to lose", "what must happen next"):
        assert phrase in prompt, phrase
    assert '"falls"' not in prompt


def test_the_judge_has_his_own_order_and_gets_the_title_and_the_true_definitions(tmp_path):
    lines = good(); sp = base_spine()
    sp["foe"] = {"name": "the sister", "want": "the truth at any price"}
    a = ask({"retell_a": answer(sp), "retell_b": answer(sp), "retell_judge": lambda: marks(set(RT.asked_of(truth(sp))), 2, RT.asked_of(truth(sp)))})
    RT.make(lines, sp, purse(), a, CW.Book("T2c", str(tmp_path)), title="The singing kettle")
    step, prompt, role = a.log[-1]
    assert step == "retell_judge" and role == "story_reader"
    # own system is observable through the order the fake got; the prompt carries truth, not stranger wording
    assert "THE PROMISE OF THE TITLE: The singing kettle" in prompt
    assert "the sister" in prompt and "steam spells the truth on the window" in prompt and "scene 1 with the kettle" in prompt
    assert "the bakery he built alone" in prompt
    j = ask({"retell_a": answer(sp), "retell_b": answer(sp), "retell_judge": lambda: marks(set(RT.asked_of(truth(sp))), 2, RT.asked_of(truth(sp)))})
    RT.make(lines, sp, purse(), j, CW.Book("T2d", str(tmp_path / "x")), title="The singing kettle")
    # the judge's system cannot be the stranger's two-person instruction: role check and prompt form differ
    assert "judge" in RT._judge_system(2, RT.asked_of(truth(sp))).lower()
    assert "marks" in RT._judge_system(2, RT.asked_of(truth(sp)))
    assert RT._judge_system(2, RT.asked_of(truth(sp))) != RT.RETELL_ORDER


def test_no_foe_and_no_unseen_truth_are_not_asked():
    sp = base_spine(); sp.pop("foe", None)
    t = RT.truth_of(sp)
    asked = RT.asked_of(t)
    assert "foe" not in asked and "falls" not in RT.FIELDS and "loss" in RT.FIELDS
    minimal = RT.truth_of({"people": [{"name": "hero"}]})
    assert RT.asked_of(minimal) == ["who"]


def test_an_opening_of_riddles_loses_rule_and_wait_and_is_mended_once_through_line_form(tmp_path):
    lines = good(); sp = base_spine(); asked = RT.asked_of(truth(sp))
    base = [CW.read_line(dict(l)) for l in lines]
    a = ask({"retell_a": riddle(sp), "retell_b": riddle(sp),
             "retell_judge": lambda: marks(set(asked) - {"rule", "wait"}, 2, asked),
             "retell_mend": lambda: {"lines": [{"i": 0, "to": [mended(base)]}]},
             "retell_c": answer(sp),
             "retell_judge2": lambda: marks2(asked, asked)})
    got = RT.make(lines, sp, purse(), a, CW.Book("T3", str(tmp_path)), title="The singing kettle")
    steps = [s for s, _p, _r in a.log]
    assert steps == ["retell_a", "retell_b", "retell_judge", "retell_mend", "retell_c", "retell_judge2"], steps
    mend_s, mend_p, mend_role = a.log[3]
    assert mend_s == "retell_mend" and mend_role == "story_writer"
    assert "THE FORM OF A LINE" in mend_p or "THE FORM OF A LINE" in CW.LINE_FORM
    assert "THE MEND" not in mend_s and "whole mended spine" not in mend_p
    assert got["lines"][0] is not lines[0] and got["lines"][0]["say"] != lines[0]["say"]
    assert got["lines"][0]["opening"] == lines[0].get("opening") and got["lines"][0].get("power") == lines[0].get("power")
    assert got["retell"] == {"lost": [], "unclear": []}


def test_the_third_retelling_is_judged_and_a_wrong_answer_is_lost_even_when_it_is_not_the_word_guess(tmp_path):
    lines = good(); sp = base_spine(); asked = RT.asked_of(truth(sp))
    base = [CW.read_line(dict(l)) for l in lines]
    third = answer(sp); third["rule"] = "a wrong rule, not the guess word"
    a = ask({"retell_a": riddle(sp), "retell_b": riddle(sp),
             "retell_judge": lambda: marks(set(asked) - {"rule", "wait"}, 2, asked),
             "retell_mend": lambda: {"lines": [{"i": 0, "to": [mended(base)]}]},
             "retell_c": third,
             "retell_judge2": lambda: marks2(set(asked) - {"rule"}, asked),
             "retell_mend2": lambda: {"lines": [{"i": 0, "to": [mended(base, 1)]}]}})
    got = RT.make(lines, sp, purse(), a, CW.Book("T4", str(tmp_path)), title="The singing kettle")
    steps = [s for s, _p, _r in a.log]
    assert steps == ["retell_a", "retell_b", "retell_judge", "retell_mend", "retell_c", "retell_judge2", "retell_mend2"], steps
    assert "The second mend order" in a.log[-1][1] and a.log[-1][2] == "story_writer"
    assert got["retell"]["lost"] == ["rule"] and "rule" in got["retell"]["lesson"]


def test_a_mend_keeps_only_say_and_seen_and_is_refused_when_the_law_faults_grow(tmp_path):
    lines = good(); sp = base_spine(); asked = RT.asked_of(truth(sp))
    base = [CW.read_line(dict(l)) for l in lines]
    bad = dict(base[2], say="the man leverages the kettle near window two again", who="narrator", plant="newplant")
    a = ask({"retell_a": riddle(sp), "retell_b": riddle(sp),
             "retell_judge": lambda: marks(set(asked) - {"rule", "wait"}, 2, asked),
             "retell_mend": lambda: {"lines": [{"i": 2, "to": [bad]}]},
             "retell_c": answer(sp),
             "retell_judge2": lambda: marks2(asked, asked)})
    got = RT.make(lines, sp, purse(), a, CW.Book("T4b", str(tmp_path / "a")), title="The singing kettle")
    assert got["lines"][2] is lines[2], "a mend that adds law faults is refused"
    assert any("law faults" in x for x in got["retell"].get("dropped", []))


def test_a_mend_that_changes_too_much_or_too_many_lines_is_refused_and_logged(tmp_path, capsys):
    lines = good(); sp = base_spine(); asked = RT.asked_of(truth(sp))
    base = [CW.read_line(dict(l)) for l in lines]
    many = [{"i": i, "to": [dict(base[i], say=base[i]["say"] + " now")]} for i in range(9)]
    a = ask({"retell_a": riddle(sp), "retell_b": riddle(sp),
             "retell_judge": lambda: marks(set(asked) - {"rule", "wait"}, 2, asked),
             "retell_mend": lambda: {"lines": many},
             "retell_c": answer(sp),
             "retell_judge2": lambda: marks2(asked, asked)})
    got = RT.make(lines, sp, purse(), a, CW.Book("T4c", str(tmp_path)), title="The singing kettle")
    assert got["lines"] == lines
    assert any("9 lines changed" in x or "over 8" in x for x in got["retell"].get("dropped", []))
    assert "retell mend left lines out" in capsys.readouterr().out


def test_the_second_loss_never_holds_the_film_and_an_unreadable_retell_is_logged(tmp_path, capsys):
    lines = good(); sp = base_spine(); asked = RT.asked_of(truth(sp))
    base = [CW.read_line(dict(l)) for l in lines]
    a = ask({"retell_a": riddle(sp), "retell_b": riddle(sp),
             "retell_judge": lambda: marks(set(asked) - {"rule", "wait"}, 2, asked),
             "retell_mend": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]},
             "retell_c": riddle(sp),
             "retell_judge2": lambda: marks2(set(asked) - {"rule", "wait"}, asked),
             "retell_mend2": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]}})
    got = RT.make(lines, sp, purse(), a, CW.Book("T4d", str(tmp_path / "a")), title="The singing kettle")
    assert got["retell"]["lost"] == ["rule", "wait"]
    w = RetellWriter({"retell_a": "not json at all"})
    got2 = CW.run(IDEA, "R2b", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert got2["paper"]["retell"].get("note")
    assert "retell swallowed" in capsys.readouterr().out


def test_the_retell_result_and_its_lesson_survive_a_reload(tmp_path):
    sp = base_spine(); asked = RT.asked_of(truth(sp))
    base = [CW.read_line(dict(l)) for l in good()]
    say = {"retell_a": riddle(sp), "retell_b": riddle(sp),
           "retell_judge": lambda: marks(set(asked) - {"rule", "wait"}, 2, asked),
           "retell_mend": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]},
           "retell_c": riddle(sp),
           "retell_judge2": lambda: marks2(set(asked) - {"rule", "wait"}, asked),
           "retell_mend2": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]}}
    w = RetellWriter(say)
    got = CW.run(IDEA, "R1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert got["paper"]["retell"]["lost"] == ["rule", "wait"]
    lesson = got["paper"]["retell"]["lesson"]
    importlib.reload(RT)
    assert lesson in CW.learned()
    again = CW.run(IDEA, "R1", ask=RetellWriter({}), spent=lambda ep: 0.0, work=str(tmp_path))
    assert again["paper"]["retell"] == got["paper"]["retell"] and again["lines"] == got["lines"]


def test_an_unclear_film_goes_on_with_its_note_for_the_owner(tmp_path):
    sp = base_spine(); asked = RT.asked_of(truth(sp))
    base = [CW.read_line(dict(l)) for l in good()]
    unclear = answer(sp, unclear=[0, 1])
    say = {"retell_a": unclear, "retell_b": unclear,
           "retell_judge": lambda: marks2(asked, asked),
           "retell_mend": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]},
           "retell_c": unclear,
           "retell_judge2": lambda: marks2(asked, asked)}
    got = CW.run(IDEA, "R3", ask=RetellWriter(say), spent=lambda ep: 0.0, work=str(tmp_path))
    assert got["paper"]["retell"]["unclear"] == [0, 1]
    assert any("stayed unclear" in x for x in got["soft"]), got["soft"]


def test_retell_off_makes_no_call_and_is_left_out_of_the_price(tmp_path):
    from whatifs import costguard
    core.set_setting("RETELL_ON", "FALSE")
    assert RT.on() is False
    w = Writer()
    CW.write(IDEA, "T5", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert not [s for _r, s in w.log if s.startswith("retell")], w.log
    keys = {x["key"] for x in costguard.paid_steps("long")}
    assert not [k for k in keys if k.startswith("writing_retell")]


def test_every_retell_call_has_its_own_step_name_book_key_and_price(tmp_path):
    for n in ("retell_a", "retell_b", "retell_c", "retell_judge", "retell_judge2", "retell_mend", "retell_mend2"):
        assert n in CW.STEP_INR and n in CW.ROLE and CW.CALLS.get(n) == 1, n
    assert CW.ROLE["retell_a"][0] == CW.ROLE["retell_b"][0] == CW.ROLE["retell_c"][0] == "story_retell"
    assert CW.ROLE["retell_judge"][0] == CW.ROLE["retell_judge2"][0] == "story_reader"
    assert CW.ROLE["retell_mend"][0] == CW.ROLE["retell_mend2"][0] == "story_writer"
    assert sum(CW.STEP_INR[n] for n in ("retell_a", "retell_b", "retell_judge")) < 4
    from whatifs import costguard
    keys = {x["key"] for x in costguard.paid_steps("long")}
    assert {"writing_retell_a", "writing_retell_b", "writing_retell_judge", "writing_retell_mend"} <= keys


def test_the_retell_is_skipped_when_the_shots_are_already_planned(tmp_path, monkeypatch):
    os.makedirs(tmp_path, exist_ok=True)
    (tmp_path / "shots1.json").write_text('{"result": []}', encoding="utf-8")
    called = []
    monkeypatch.setattr(RT, "make", lambda *a, **k: called.append(1) or (_ for _ in ()).throw(AssertionError("retell called")))
    w = Writer()
    CW.write(IDEA, "T6", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert called == [] and not [s for _r, s in w.log if s.startswith("retell")], w.log


class RetellWriter(Writer):
    """The faked Writer, with the retell steps scripted."""

    def __init__(self, say, **kw):
        super().__init__(**kw); self.say = say

    def __call__(self, role, prompt, **kw):
        step = kw["step"]
        if step in self.say:
            self.log.append((role, step))
            v = self.say[step]
            return v() if callable(v) else v
        return Writer.__call__(self, role, prompt, **kw)


def test_the_first_deed_now_lets_a_line_say_who_he_is_and_still_forbids_the_rule():
    from whatifs import filmlaws as FL, paintplan as PP, storyshort as SS
    law = SS._file("LONG_LAW.md")
    assert "no line before it may explain (what the rule is, what happened before), except who he is" in law
    assert "except who he is" in CW.SPINE and "except who he is" in CW.WORDS_ASK and "except who he is" in PP.FIRST_DEED_ORDER
    assert FL._explains_before_deed({"say": "he is Tom, the baker"}) is False
    assert FL._explains_before_deed({"say": "the rule is that the kettle sings at a lie"}) is True
    assert FL._explains_before_deed({"say": "what happened before was the flood"}) is True
