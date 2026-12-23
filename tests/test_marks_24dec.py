"""THE THREE MARKS (help desk 4, 24 Dec 2026; list row 50): before a picture of a NEW story is paid a fresh reader marks every spoken phrase - has it its own exact picture, is it concrete and said as a friend says it - and says where one smiles.
What is under the line goes into the rewrite; two rewrites at most, then the better version goes on. It repairs, it never promises and never holds. Fake mode, no keys."""
import copy, json, os
import pytest
from whatifs import core, costguard as CG, models as M, storymarks as MK, storyrun as RUN, storyshort as ST

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
RAW = json.load(open(os.path.join(HERE, "fake.json"), encoding="ascii"))["story"]
TOLD = "An old woman drinks green tea. A young man lies. I do not know why there are two cups. He comes home. She forgives him."

def fresh(): return ST.read(copy.deepcopy(RAW))
N = len(MK.phrases(fresh()))
def marked(fit=9, words=9, smile=(1, 2, 3), **odd):
    """The reader's answer: every phrase the same, but those named by number: p3=(5, 9) = phrase 3 has FIT 5 and WORDS 9."""
    o = {int(k[1:]): v for k, v in odd.items()}; return {"marks": [{"n": n, "fit": o.get(n, (fit, words))[0], "words": o.get(n, (fit, words))[1], "why": f"because {n}"} for n in range(1, N + 1)], "smile": list(smile)}

@pytest.fixture(autouse=True)
def _on(setting): [setting(k, core.DEFAULTS[k][0]) for k in ("STORY_RETELL_ON", "STORY_MARKS_ON", "STORY_FIT_MIN", "STORY_WORDS_MIN")]

@pytest.fixture
def asked(monkeypatch):
    log, say = [], {"story_writer": [RAW], "jury": [{}], "story_retell": [TOLD], "story_marks": [marked()]}
    def ask(role, system, prompt, **k):
        log.append((role, system, prompt, k)); a = say[role]; x = a.pop(0) if len(a) > 1 else a[0]
        if isinstance(x, Exception): raise x
        return copy.deepcopy(x)
    monkeypatch.setattr(M, "ask", ask); return type("A", (), {"log": log, "say": say})

def roles(a): return [x[0] for x in a.log]


def test_every_spoken_sentence_is_a_phrase_with_its_beat_and_its_pictures():
    st = fresh(); st["beats"][0]["lines"] = [{"who": "NARRATOR", "tone": "close", "say": "Miss. Take it back. You say... nothing at all."}]; p = [x for x in MK.phrases(st) if x["beat"] == 1]
    assert [x["say"] for x in p] == ["Miss.", "Take it back.", "You say... nothing at all."] and [x["n"] for x in MK.phrases(st)] == list(range(1, len(MK.phrases(st)) + 1))
    assert " ".join(x["say"] for x in MK.phrases(fresh())) == " ".join(" ".join(l["say"].split()) for l in ST.spoken(fresh()))


def test_the_reader_first_told_it_back_from_the_pictures_and_then_gets_the_words(asked):
    st = dict(fresh(), retold=TOLD); m = MK.read(st, "S1"); role, system, prompt, k = asked.log[0]
    assert role == "story_marks" and k["episode"] == "S1" and TOLD in prompt and all(f'{x["n"]}. ' in prompt and x["say"] in prompt for x in MK.phrases(st)) and all(ST.seen(x) in prompt for x in ST.shots(st))
    assert "eats the trophy" in system and "many consequences" in system and st["power"] not in prompt      # what the writer thinks of it is not shown
    assert (m["fit"], m["words"], m["low"], m["smile"]) == (9.0, 9.0, 0, [True, True, True]) and MK.passed(m)


def test_the_line_is_the_desks_and_stands_in_cells(asked, setting):
    assert (core.DEFAULTS["STORY_MARKS_ON"][0], core.DEFAULTS["STORY_FIT_MIN"][0], core.DEFAULTS["STORY_WORDS_MIN"][0]) == ("TRUE", "8.5", "8")
    ok = lambda **k: (asked.say.update(story_marks=[marked(**k)]), MK.passed(MK.read(fresh(), "S1")))[1]
    assert ok() and not ok(fit=8) and not ok(words=7) and not ok(p2=(6, 9)) and ok(p2=(9, 6))      # one phrase under 7 fails the pictures; one weak line only pulls the words' average down
    setting("STORY_FIT_MIN", "7.5"); assert ok(fit=8)


def test_a_third_without_a_smile_is_asked_for_one_but_where_it_is_meant_tender(asked):
    st = fresh(); n = len(st["beats"]); asked.say["story_marks"] = [marked(smile=(1,))]; st["mood"] = {"main": "PLAYFUL", "second": "TENDER", "turn_beat": n - 1, "back_beat": 0}
    m = MK.read(st, "S1"); got = [s for c, s in MK.asks(st, m) if c == "smile"]; assert m["smile"] == [True, False, True] and len(got) == 1 and "second third" in got[0] and MK.passed(m)      # it is asked for, it fails nothing


def test_two_things_said_over_one_long_picture_are_found_by_code(asked):
    st = fresh(); b = st["beats"][1]; b["shots"] = b["shots"][:1]; b["shots"][0]["seconds"] = 4.5; b["lines"] = [{"who": "NARRATOR", "tone": "close", "say": "She smiles. Her cup turns green."}]
    said = [s for c, s in MK.asks(st, MK.read(st, "S1")) if c == "long_picture" and s.startswith("beat 2:")]; assert len(said) == 1 and "2 things" in said[0] and "4.5 s" in said[0]
    b["shots"][0]["seconds"] = 2.8; assert not [1 for c, s in MK.asks(st, MK.read(st, "S1")) if c == "long_picture" and s.startswith("beat 2:")]


def test_a_weak_phrase_goes_into_the_rewrite_with_its_beat_its_words_and_the_reason(asked):
    p = MK.phrases(fresh())[5]; q = MK.phrases(fresh())[7]; asked.say["story_marks"] = [marked(p6=(5, 9), p8=(9, 4)), marked()]
    st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "story_retell", "jury", "story_marks", "story_writer", "story_retell", "story_marks"]; again = asked.log[4][2]
    assert f'beat {p["beat"]}, "{p["say"]}": this is not what one sees at that moment (5 of 10: because 6)' in again and f'beat {q["beat"]}, "{q["say"]}"' in again and "4 of 10: because 8" in again and "same length" in again
    assert st["marks"] == {"fit": 9.0, "words": 9.0, "low": 0, "smile": [True, True, True]} and notes == []


def test_a_story_that_passes_costs_no_rewrite(asked):
    st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "story_retell", "jury", "story_marks"] and notes == [] and st["marks"]["fit"] == 9.0


def test_two_rewrites_at_most_and_then_the_better_version_goes_on(asked):
    better, worse = dict(copy.deepcopy(RAW), title=RAW["title"] + " Again"), dict(copy.deepcopy(RAW), title=RAW["title"] + " Once More")
    asked.say.update(story_writer=[RAW, better, worse], story_marks=[marked(fit=6), marked(fit=8), marked(fit=7)]); st, notes = ST.write("S1")
    assert roles(asked).count("story_writer") == 3 and roles(asked).count("story_marks") == 3 and st["title"] == better["title"] and st["marks"]["fit"] == 8.0 and any(n.startswith("marks:") for n in notes)      # said on its row, never held


def test_the_second_rewrite_is_told_only_what_is_still_weak(asked):
    asked.say["story_marks"] = [marked(p6=(5, 9)), marked(p9=(6, 9)), marked()]; ST.write("S1"); w = [x[2] for x in asked.log if x[0] == "story_writer"]
    assert "because 9" in w[2] and "because 6" not in w[2] and "for the last time" in w[2]


def test_a_reader_who_does_not_answer_holds_nothing(asked, monkeypatch, setting):
    said = []; monkeypatch.setattr(MK, "log", lambda t, *a, **k: said.append(t))
    for bad in (RuntimeError("away"), "", None, {"marks": []}, {"marks": [{"n": 1, "fit": "x"}]}, {"marks": marked()["marks"][:3]}):
        asked.log.clear(); said.clear(); asked.say["story_marks"] = [bad]; st, notes = ST.write("S1"); assert roles(asked).count("story_writer") == 1 and "marks" not in st and notes == [] and len(said) == 1 and "nothing is held" in said[0], bad
    asked.log.clear(); setting("STORY_MARKS_ON", "FALSE"); ST.write("S1"); assert "story_marks" not in roles(asked)


def test_a_mark_that_is_no_number_from_0_to_10_is_none(asked):
    a = marked(); a["marks"][0]["fit"] = 99; a["marks"][1]["words"] = -3; asked.say["story_marks"] = [a]; assert MK.read(fresh(), "S1") is None


def test_the_chosen_opening_is_not_asked_to_change(asked):
    asked.say.update(jury=[{"opening": 4, "opening_why": "it is already in her cup"}], story_marks=[marked(p1=(5, 5)), marked()]); ST.write("S1"); w = [x[2] for x in asked.log if x[0] == "story_writer"]
    assert len(w) == 1 or "because 1)" not in w[1]


def test_a_ready_written_story_is_not_marked_again(asked): ST.story("S1"); assert asked.log == []


def test_the_writer_knows_the_three_before_he_writes(): assert "EVERY PHRASE HAS ITS OWN PICTURE" in ST.form() and "SMILE" in ST.form()


def test_its_money_is_in_the_plan_and_its_limit_in_the_code():
    assert M.ROUTES["story_marks"][0] != M.ROUTES["story_writer"][0] and "story_marks" in CG.PRODUCTION; L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["story_marks"]["inr"] <= 12
    assert "never a proof" in MK.__doc__ and "repairs" in MK.__doc__


# ------------------------------------------------------------------ the finished film
def test_the_finished_film_gets_the_same_marks_as_a_note(monkeypatch, tmp_path):
    import numpy as np; got = []
    monkeypatch.setattr("whatifs.opening._frame", lambda p, t: np.zeros((64, 36, 3), np.uint8)); st = fresh(); units = [{"text": l["say"], "start": 2.0 * k, "end": 2.0 * k + 1.8} for k, l in enumerate(ST.spoken(st))]
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: got.append((system, prompt, images, k)) or marked(fit=8, words=7, smile=(1,)))
    rec = json.loads(MK.film("", tmp_path / "f.mp4", st, units, "S1")); assert rec["marks"]["answer"] == {"fit": 8.0, "words": 7.0, "low": 0, "smile": [True, False, False]} and rec["marks"]["status"] == "marked"
    assert len(got[0][2]) == N and got[0][3]["roles"] == ("gem_flash",) and all(x["say"] in got[0][1] for x in MK.phrases(st))
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None); assert json.loads(MK.film('{"eye": {"status": "pass"}}', tmp_path / "f.mp4", st, units, "S1")) == {"eye": {"status": "pass"}, "marks": {"status": "unread", "why": "the film's pictures were not marked", "answer": None}}
