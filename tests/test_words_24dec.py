"""SECOND WORDS (help desk 4, 24 Dec 2026; list row 50): the writer hands in a second version of its weakest lines, the words alone, and a reader who never saw the story hears old and new side by side and keeps the better one. One round, nothing is held.
WHY A CHOICE AND NO MARK: the same reader could not tell our better lines from our older ones by a mark from 0 to 10 (3 of 6 films), and could side by side (6 and 5 of 6 films). The finished film's own marks stay a note. Fake mode, no keys."""
import copy, json, os
import pytest
from whatifs import direction as DIR
from whatifs import core, costguard as CG, models as M, storymarks as MK, storyrun as RUN, storyshort as ST, storywords as SW

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
RAW = json.load(open(os.path.join(HERE, "fake.json"), encoding="ascii"))["story"]
TOLD = "An old woman drinks green tea. A young man lies. I do not know why there are two cups. He comes home. She forgives him."
def fresh(): return ST.read(copy.deepcopy(RAW))
def line(st, n): return ST.spoken(st)[n - 1]["say"]
def other(n, tail="now"): w = line(fresh(), n).rstrip(".!?").split(); return " ".join(w[:-1] + [tail]) + "."      # a second version of the same length

@pytest.fixture(autouse=True)
def _on(setting): [setting(k, core.DEFAULTS[k][0]) for k in ("STORY_RETELL_ON", "STORY_SECOND_WORDS_ON")]

@pytest.fixture
def asked(monkeypatch):
    """The callers stood in. `new` = the lines handed in {number: words}; `keep` = the numbers whose NEW line the reader prefers."""
    a = type("A", (), {"log": [], "new": {3: other(3), 5: other(5)}, "keep": (3,), "say": {}})
    def ask(role, system, prompt, **k):
        a.log.append((role, system, prompt, k)); x = a.say.get(role)
        if isinstance(x, Exception): raise x
        if role in a.say: return copy.deepcopy(x)
        if role == "story_writer": return {"lines": [{"n": n, "say": s} for n, s in a.new.items()]} if k.get("fake_key") == "story_second" else copy.deepcopy(RAW)
        if role == "story_retell": return TOLD
        if role == "jury": return {}
        picks = []      # the reader: it finds under which letter the new line stands, as a person does, by reading
        for n, s in a.new.items():
            if f"LINE {n}\n" not in prompt: continue
            new = "A" if f'LINE {n}\n    A: "{s}"' in prompt else "B"; picks.append({"n": n, "pick": new if n in a.keep else "AB".replace(new, ""), "why": "x"})
        return {"picks": picks}
    monkeypatch.setattr(M, "ask", ask); return a

def roles(a): return [x[0] for x in a.log]


def test_the_line_the_reader_prefers_stands_and_the_other_stays(asked):
    was = fresh(); st = SW.better(fresh(), "S1"); assert roles(asked) == ["story_writer", "story_words", "story_words"] and line(st, 3) == other(3) and line(st, 5) == line(was, 5)
    assert [l["say"] for i, l in enumerate(ST.spoken(st), 1) if i != 3] == [l["say"] for i, l in enumerate(ST.spoken(was), 1) if i != 3] and [ST.seen(x) for x in ST.shots(st)] == [ST.seen(x) for x in ST.shots(was)]
    assert st["second_words"] == {"asked": 2, "kept": 1}


@pytest.mark.parametrize("letter", ["A", "B"])
def test_a_reader_who_loves_one_letter_keeps_no_old_line(asked, monkeypatch, letter):
    """2 Jan 2027: he answers the same letter whatever stands under it; the old line he kept wins nothing when the letters are changed, and only the lines he kept are asked again."""
    real = M.ask; shown = []
    def ask(role, system, prompt, **k):
        if role != "story_words": return real(role, system, prompt, **k)
        got = [n for n in asked.new if f"LINE {n}\n" in prompt]; shown.append((got, prompt)); return {"picks": [{"n": n, "pick": letter, "why": "x"} for n in got]}
    monkeypatch.setattr(M, "ask", ask); many = 0
    for ep in ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"):
        shown.clear(); st = SW.better(fresh(), ep); assert line(st, 3) == other(3) and line(st, 5) == other(5) and st["second_words"] == {"asked": 2, "kept": 2}, ep
        kept = [n for n in asked.new if f'    {letter}: "{line(fresh(), n)}"' in shown[0][1]]; assert [x[0] for x in shown[1:]] == ([kept] if kept else []); many += len(shown)
        if len(kept) == 1: other_ = 8 - kept[0]; assert f'SAID: "{other(other_)}"' in shown[1][1]      # the line he took already stands as it will be heard
    assert 8 < many <= 16


def test_without_a_second_reading_the_first_one_stands(asked, monkeypatch):
    real = M.ask; n = []
    def ask(role, system, prompt, **k):
        if role == "story_words": n.append(1)
        if len(n) == 2: raise RuntimeError("away")
        return real(role, system, prompt, **k)
    monkeypatch.setattr(M, "ask", ask); st = SW.better(fresh(), "S1"); assert len(n) == 2 and line(st, 3) == other(3) and line(st, 5) == line(fresh(), 5)


def test_the_reader_sees_both_without_knowing_which_is_new(asked):      # RULES 15 (V1): read past the direction, which heads every ask and has its own "new"
    SW.better(fresh(), "S1"); role, system, prompt, k = asked.log[1]; assert k["episode"] == "S1" and all(s in prompt for s in (other(3), line(fresh(), 3))) and "new" not in system[len(DIR.head("")):].lower().split() and "second version" not in system.lower() and all(ST.in_words(x) in prompt for x in ST.shots(fresh()))
    side = {ep: 'LINE 3\n    A: "' + other(3) in (asked.log.clear() or SW.better(fresh(), ep) and asked.log[1][2]) for ep in ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8")}; assert set(side.values()) == {True, False}      # the letters are drawn, by the film's number: the same again after a restart
    assert M.ROUTES["story_words"][0] != M.ROUTES["story_writer"][0]      # never the writer's own model


def test_the_first_line_a_line_that_breaks_the_length_and_one_that_is_not_there_are_not_offered(asked):
    long = line(fresh(), 5).rstrip(".") + " and then a good many more words than it had before."
    asked.new = {1: other(1), 5: long, 99: "No.", 3: other(3)}; asked.keep = (1, 3, 5); st = SW.better(fresh(), "S1"); assert line(st, 1) == line(fresh(), 1) and line(st, 5) == line(fresh(), 5) and line(st, 3) == other(3) and st["second_words"] == {"asked": 1, "kept": 1}


def test_a_second_line_that_breaks_the_story_is_put_back(asked, monkeypatch):
    real = ST.faults; monkeypatch.setattr(ST, "faults", lambda st, told=(): real(st, told) + ([("again", "told before")] if line(st, 3) == other(3) else [])); st = SW.better(fresh(), "S1"); assert line(st, 3) == line(fresh(), 3) and st["second_words"]["kept"] == 0


def test_who_does_not_answer_holds_nothing(asked, setting, monkeypatch):
    said = []; monkeypatch.setattr(SW, "log", lambda t, *a, **k: said.append(t))
    for role in ("story_writer", "story_words"):
        for bad in (RuntimeError("away"), "", None, {}, {"lines": "x", "picks": "x"}, {"lines": [{"n": "a"}], "picks": [{"n": 3, "pick": "C"}]}):
            asked.log.clear(); said.clear(); asked.say = {role: bad}; st = SW.better(fresh(), "S1"); assert ST.text(st) == ST.text(fresh()) and len(said) == 1 and "nothing is held" in said[0], (role, bad)
    asked.say = {}; asked.new = {}; asked.log.clear(); said.clear(); st = SW.better(fresh(), "S1"); assert roles(asked) == ["story_writer"] and said == [] and ST.text(st) == ST.text(fresh())      # nothing gets better: nobody is asked
    asked.log.clear(); setting("STORY_SECOND_WORDS_ON", "FALSE"); st = SW.better(fresh(), "S1"); assert asked.log == [] and "second_words" not in st


def test_a_new_story_gets_it_once_after_its_judge_and_a_ready_one_never(asked):
    st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "story_retell", "jury", "story_writer", "story_words", "story_words"] and line(st, 3) == other(3) and notes == []
    asked.log.clear(); ST.story("S1"); assert asked.log == []


def test_the_writer_knows_what_a_line_and_a_picture_must_be(): assert "EVERY PHRASE HAS ITS OWN PICTURE" in ST.form() and "SMILE" in ST.form()


def test_its_money_is_in_the_plan_and_its_limit_in_the_code():
    L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["second_words"]["inr"] <= 15 and "last_rewrite" not in L and "story_marks" not in L and "story_words" in CG.PRODUCTION
    assert not {"STORY_FIT_MIN", "STORY_WORDS_MIN"} & set(core.DEFAULTS) and core.DEFAULTS["STORY_SECOND_WORDS_ON"][0] == "TRUE"


# ------------------------------------------------------------------ the finished film's marks: a note
N = len(MK.phrases(fresh()))
def marked(fit=9, words=9, smile=(1, 2, 3)): return {"marks": [{"n": n, "fit": fit, "words": words, "why": ""} for n in range(1, N + 1)], "smile": list(smile)}

def test_every_spoken_sentence_is_a_phrase_with_its_beat_and_its_pictures():
    st = fresh(); st["beats"][0]["lines"] = [{"who": "NARRATOR", "tone": "close", "say": "Miss. Take it back. You say... nothing at all."}]; p = [x for x in MK.phrases(st) if x["beat"] == 1]
    assert [x["say"] for x in p] == ["Miss.", "Take it back.", "You say... nothing at all."] and [x["n"] for x in MK.phrases(st)] == list(range(1, len(MK.phrases(st)) + 1))


def test_the_finished_film_gets_its_marks_as_a_note(monkeypatch, tmp_path, setting):
    import numpy as np; got = []; setting("STORY_MARKS_ON", "TRUE"); setting("REPEAT_JUDGES_ON", "TRUE")      # RULES 15 (V1): the phrase marks are a repeating note, asked only with the judges that repeat
    monkeypatch.setattr("whatifs.opening._frame", lambda p, t: np.zeros((64, 36, 3), np.uint8)); st = fresh(); units = [{"text": l["say"], "start": 2.0 * k, "end": 2.0 * k + 1.8} for k, l in enumerate(ST.spoken(st))]
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: got.append((system, prompt, images, k)) or marked(fit=8, words=7, smile=(1,)))
    rec = json.loads(MK.film("", tmp_path / "f.mp4", st, units, "S1")); assert rec["marks"]["answer"] == {"fit": 8.0, "words": 7.0, "low": 0, "smile": [True, False, False]} and rec["marks"]["status"] == "marked"
    assert len(got[0][2]) == N and got[0][3]["roles"] == ("gem_flash",) and all(x["say"] in got[0][1] for x in MK.phrases(st))
    for bad in (None, {"marks": marked()["marks"][:3]}, {"marks": [dict(x, fit=99) for x in marked()["marks"]]}):
        monkeypatch.setattr(M, "ask_vision", lambda *a, **k: bad); assert json.loads(MK.film('{"eye": {"status": "pass"}}', tmp_path / "f.mp4", st, units, "S1")) == {"eye": {"status": "pass"}, "marks": {"status": "unread", "why": "the film's pictures were not marked", "answer": None}}
