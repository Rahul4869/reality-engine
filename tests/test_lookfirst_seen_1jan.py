"""1 Jan 2027, from real takes of the machine: what an order names stays and what it leaves out vanishes; a word that is a drawn sign is drawn; a hidden limb grows a new one; who sits stands up when told to bounce.
Thirteen invented scenes stand here for the thirteen that were tried. See docs/CURRENT/SYSTEM.md."""
import json, os, re
import numpy as np
import pytest
from whatifs import lookfirst as LF, paintalive as PA
from tests.test_lookfirst_31dec import Desk, NORA, PEOPLE, TIM, flowing, row, shot      # flowing is a fixture

P = lambda looks, at, has=(), near=True: {"who": "told", "looks": looks, "at": at, "near": near, "has": list(has)}
MAN, WOMAN, CHILD = "broad man with a short beard, in a closed brown coat", "tall woman with black hair, in a closed red coat", "small boy in a blue cap and a closed grey jacket"
S13 = [
    dict(people=[P(MAN, "on the right, one arm stretched out"), P(WOMAN, "in the middle")], acts=1, part="the stretched right arm, over the table", deed="swings the stretched arm down and points at the map"),
    dict(people=[P(WOMAN, "on the left, the head over the fence")], acts=1, part="the head, over the fence", deed="turns the head slowly to the road"),
    dict(people=[P(MAN, "at the lower left, looking up at the gate")], acts=0, part="", things=["a brass lock with a blue ring of light, in the middle of the gate"], deed="the stone gate bends slowly outward and its hinges tear open"),
    dict(people=[P(MAN, "at the top of the wall"), P(CHILD, "hanging by one raised arm")], acts=1, part="both arms, over the edge", things=["a lamp with a green ring, on the wall above them"], deed="pulls the rope upward with the whole weight"),
    dict(people=[P(CHILD, "in the middle, hanging by one arm, legs in the air")], acts=1, part="the legs, free in the air", deed="swings the legs slowly to the left"),
    dict(people=[P(MAN, "on the left, knee-deep in the reeds")], acts=1, part="the whole body", deed="takes one long step to the right and reaches out one hand"),
    dict(people=[P(WOMAN, "in the middle", ["a round basket with five eggs in both hands"])], acts=1, part="both hands, on the basket", deed="lowers the shaking basket a little and looks down at the eggs"),
    dict(people=[P(WOMAN, "in the middle", ["a white apron over the coat"]), P(CHILD, "in front of her")], acts=1, part="both arms, around the boy", deed="pulls the boy closer to the chest"),
    dict(people=[P(MAN, "in the middle, both arms spread wide")], acts=1, part="the spread arms", deed="leans back with the whole weight and holds the spread arms firm"),
    dict(people=[P(MAN, "on the right, one foot on the step")], acts=1, part="the right arm, on the rail above", deed="pulls the body up by the rail until he stands on the step"),
    dict(people=[P(MAN, "on the left, one fist raised", ["a white apron over the coat"]), P(CHILD, "beside him")], acts=1, part="the raised right fist", deed="pumps the raised fist up to the sky"),
    dict(people=[P(CHILD, "sitting on a crate, both hands on its edge")], acts=1, part="the right hand, on the edge of the crate", deed="bounces once and points up at the kite"),
    dict(people=[P(MAN, "on hands and knees on the planks")], acts=1, part="both shoulders", deed="pushes the shoulders slowly up, the arms trembling"),
]
ROWS = [{"n": k + 1, "light": "a courtyard in warm evening light", "crowd": "", "missing": [], "things": [], **r} for k, r in enumerate(S13)]
def seen(k, **more): return LF.parse({"rows": [{**ROWS[k - 1], "n": 1, **more}]}, [{"key": "a"}], PEOPLE)["a"]
def say(k, **more): return LF.words(seen(k, **more), {"n": k, "flow": {"who": []}})


# ------------------------------------------------------------------ 1. everything that is seen is named
def test_what_is_worn_over_the_clothes_or_held_stands_in_the_order():
    assert "white apron" in say(8) and "the white apron" in say(8).split("keeps")[1] and "white apron" in say(11) and "white apron" not in say(1)


def test_what_glows_hangs_or_stands_beside_them_stays_as_it_is():
    t = say(4); assert "lamp with a green ring, on the wall above them" in t and re.search(r"lamp with a green ring[^.]*stays as it is\.", t), t
    two = say(4, things=["a lamp with a green ring, on the wall", "a red flag, at the top"]); assert "all of them stay as they are." in two


def test_a_thing_the_deed_moves_is_named_but_not_told_to_stay():
    t = say(7); assert "basket" in t and "basket" not in t.split("keeps")[1] and "stays as it is" not in t


def test_every_order_still_has_at_most_eight_sentences():
    for k in range(1, 14):
        if not LF.away(seen(k)): t = say(k); assert len(re.findall(r"\.(?:\s|$)", t)) <= LF.SENTENCES_MOST, (k, t)
    full = say(4, people=[P(MAN, "left"), P(WOMAN, "right"), P(CHILD, "behind"), P(WOMAN, "far", near=False)], crowd="people on the hill", things=["a lamp, on the wall", "a fire, at the back"]); assert len(re.findall(r"\.(?:\s|$)", full)) <= LF.SENTENCES_MOST


# ------------------------------------------------------------------ 2. words that are drawn as signs
def test_no_word_that_is_drawn_as_a_sign_stands_in_an_order():
    for k in range(1, 14): assert not re.search(r"\b(?:shak|trembl|vibrat|flash|quiver|flicker)", say(k)), say(k)
    assert "lowers the basket a little and looks down at the eggs" in say(7) and "pushes the shoulders slowly up, and stays on the knees." in say(13)
    for bad, good in (("shakes the head", "turns the head from side to side"), ("the lantern flashes", "the lantern grows brighter and dims again"), ("trembles and steps back", "moves a little from side to side and steps back")): assert LF.meant(bad) == good
    assert LF.meant("grabs a handshake of wheat") == "grabs a handshake of wheat"


# ------------------------------------------------------------------ 3. a deed the machine cannot make
def test_a_thing_that_bends_or_breaks_is_not_the_machines():
    assert LF.away(seen(3)) and not any(LF.away(seen(k)) for k in range(1, 14) if k != 3)
    assert not LF.away(seen(3, deed="a great wave rolls slowly over the deck")) and not LF.away(seen(3, acts=1, deed="bends down to the lock"))


def test_a_deed_without_a_path_gets_a_small_one():
    t = say(9); assert "firm" not in t and "leans back with the whole weight" in t and "the shoulders go slowly with it" in t
    assert "the chest and the shoulders rise slowly and sink" in say(9, deed="stands still and holds on")


# ------------------------------------------------------------------ 4. nobody moves what cannot be seen; who sits stays seated
@pytest.mark.parametrize("k, more, word", [(1, {"part": "the hands, under water"}, "cannot be seen"), (1, {"part": "the head"}, "arm"), (1, {"part": ""}, "arm"), (1, {"part": "the right arm, cut off by the edge"}, "cannot be seen"), (3, {}, "thing")])
def test_an_answer_that_cannot_be_moved_so_is_found(k, more, word): assert word in LF.fault(seen(k, **more))


def test_a_good_answer_has_no_fault():
    for k in range(1, 14):
        if k != 3: assert LF.fault(seen(k)) == "", k
    assert LF.fault(seen(1, part=None)) == ""      # an answer without the part is no fault: the old answers had none


def test_who_sits_stays_seated_and_who_lies_stays_lying():
    t = say(12); assert "stays seated" in t and "bounce" not in t and not re.search(r"\bstands\b", t.split("the camera")[0]), t
    t = say(1, people=[P(MAN, "on the right"), P(WOMAN, "sitting on a crate"), P(CHILD, "kneeling at the well")]); assert "and stays seated there, breathing" in t and "and stays on the knees there, breathing" in t and "stands still there" not in t


def test_a_faulty_one_leans_in_and_nobody_is_asked_again(flowing):      # K83 (1 Jan 2027, his item 1931: no petty second tries)
    def see(rows):
        return [row(r["n"], (dict(NORA, has=[]), TIM), part="both arms, on the wheel" if r["n"] != 2 else "the hands, under water", deed="lifts both arms from the wheel", things=[]) for r in rows]
    p, script, wd = flowing(); desk = Desk(wd, see); PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert [len(a) for a in desk.asked] == [8] and len(desk.jobs) == 8 and ["lifts both arms from the wheel" in j["words"] for j in desk.jobs] == [LF.MILD not in j["words"] for j in desk.jobs] == [k != 1 for k in range(8)]
    desk2 = Desk(wd); PA.order(p, script, wd, desk2.take, desk2.ask, room=9.0); assert not desk2.asked      # the paid answer is kept: nothing is paid twice


def test_what_is_faulty_only_leans_forward(flowing):
    p, script, wd = flowing(); desk = Desk(wd, lambda rows: [row(r["n"], part="the hands, under water", deed="lifts one giant finger") for r in rows]); PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert len(desk.asked) == 1 and all(LF.MILD in j["words"] and "finger" not in j["words"] for j in desk.jobs)


def test_a_things_deed_is_not_given_to_the_machine(flowing, capsys):
    p, script, wd = flowing(); desk = Desk(wd, lambda rows: [row(r["n"], acts=0, deed="the iron door bends outward and its hinges tear open") if r["n"] == 2 or len(rows) == 1 else row(r["n"]) for r in rows]); known = PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    assert len(desk.jobs) == 8 and "bends" not in desk.jobs[1]["words"] and LF.MILD in desk.jobs[1]["words"] and "not the machine's" in capsys.readouterr().out      # the people there move, the door does not
    kept = json.load(open(os.path.join(wd, LF.FILE), encoding="utf-8")); assert sum("iron door bends" in str(v["seen"].get("wanted")) for v in kept.values()) == 1      # what was wanted stays on record: our own movement can take it


# ------------------------------------------------------------------ 5. the painting rules, and the difference is kept
def test_what_the_plan_and_the_painting_say_differently_is_written_down(flowing):
    folk = [dict(PEOPLE[0]), dict(PEOPLE[1])]; s = [shot(n) for n in range(1, 9)]; s[0]["flow"]["worn"] = {"Nora": "a closed red coat, a silver helmet"}
    p, script, wd = flowing(s); desk = Desk(wd, lambda rows: [row(r["n"], (dict(NORA, has=["a white apron over the coat"]), TIM), things=[]) for r in rows]); PA.order(p, script, wd, desk.take, desk.ask, room=9.0)
    kept = [v["seen"] for v in json.load(open(os.path.join(wd, LF.FILE), encoding="utf-8")).values()]; told = [d for x in kept for d in x["differs"]]
    assert any("white apron" in d and "painted" in d for d in told) and any("silver helmet" in d and "not painted" in d for d in told)
    assert "white apron" in desk.jobs[0]["words"] and "helmet" not in desk.jobs[0]["words"]


def test_a_film_that_was_looked_at_before_is_looked_at_once_more_and_else_keeps_what_was_seen(flowing, monkeypatch):
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "look_kept", lambda key: None)      # since bd78976f an answer is also kept on the Sheet and not paid twice; of a film looked at before the things were read off there is none
    p, script, wd = flowing(); desk = Desk(wd); PA.order(p, script, wd, desk.take, desk.ask, room=9.0); path = os.path.join(wd, LF.FILE); known = json.load(open(path, encoding="utf-8")); assert len(known) == 8
    for v in known.values(): [v["seen"].pop(k) for k in ("things", "part", "empty", "differs")]
    with open(path, "w", encoding="utf-8") as f: json.dump(known, f)
    def dead(*a): raise RuntimeError("down")
    again = Desk(wd); PA.order(p, script, wd, again.take, dead, room=9.0); assert [j["words"] for j in again.jobs] == [j["words"] for j in desk.jobs]      # a film begun before today keeps its orders
    new = Desk(wd); PA.order(p, script, wd, new.take, new.ask, room=9.0); assert len(new.asked) == 1 and all("things" in v["seen"] for v in json.load(open(path, encoding="utf-8")).values())


def test_an_answer_nobody_can_read_is_not_kept_as_the_look(flowing):
    """What is kept on the Sheet is found by every later visit (bd78976f): an answer without one scene in it would have shut the look for good."""
    p, script, wd = flowing(); blind = Desk(wd, see=lambda rows: {"note": "no pictures"}); PA.order(p, script, wd, blind.take, blind.ask, room=9.0); assert blind.asked
    new = Desk(wd); PA.order(p, script, wd, new.take, new.ask, room=9.0); assert len(new.asked) == 1 and all(j["words"].startswith("A hand-drawn comic painting") for j in new.jobs)
    last = Desk(wd); os.remove(os.path.join(wd, LF.FILE)); PA.order(p, script, wd, last.take, last.ask, room=9.0); assert not last.asked      # and one that was read is paid once, though the job's folder is gone


def test_the_painter_draws_no_movement_lines():
    """Scene 7 of the trial: the white shake lines stood in its painting already, and the machine moved them."""
    from whatifs import flowplan as FP
    scenes = [{"n": n, "place": "hill", "view": "v", "who": ["Tim"], "first": "He leans back."} for n in range(1, 5)]; assert FP.order(FP.scene_sheets(scenes, FP.people_of(PEOPLE))[0]).endswith("no drawn movement lines.")


# ------------------------------------------------------------------ the money
def test_the_longer_answer_has_its_room():
    """Twelve scenes a question: their answers, as long as these thirteen are told here, stay well inside the 4,000 tokens of a look (between three and four letters a token)."""
    a = json.dumps({"rows": ROWS[:LF.LOT]}); assert len(a) / 3 < 3000 and LF.LOT * 300 <= 4000


# ------------------------------------------------------------------ 6. each thing with its owner, and the one in front told bare (the crown scene, 1 Jan 2027)
CROWN = dict(light="a long pier at night", crowd="", missing=[], things=[], empty="the planks on the right", acts=1, part="both hands, flat on the planks", deed="pushes the shoulders slowly up",
             people=[P("bald young man, in an open green jacket", "in front, on hands and knees"), P("small old king with a grey beard, in a long white robe", "at the end of the pier", ["a golden crown on the head", "a silver staff in the right hand"], near=False)])
def crown(**more): return LF.words(LF.parse({"rows": [{"n": 1, **CROWN, **more}]}, [{"key": "a"}], PEOPLE)["a"], {"n": 1, "flow": {"who": []}})


def test_a_thing_is_named_with_who_wears_it_and_the_one_in_front_is_bare():
    t = crown(); assert re.search(r"small old king with a grey beard, in a long white robe, with a golden crown on the head and a silver staff in the right hand, small and far off, at the end of the pier", t), t
    assert "bald young man, in an open green jacket, with a bare head" in t and "the golden crown" not in t.replace("with a golden crown", "") and t.count("crown") == 1
    near = crown(part="the whole body", deed="takes one long step to the left", people=[P("bald young man, in an open green jacket", "in front, both arms down"), P("old king, in a white robe", "on the left", ["a golden crown on the head", "a silver staff in the right hand"])]); assert "the golden crown of the old king" in near and "with a bare head and empty hands" in near


def test_hair_is_told_as_hair_and_one_thing_round_two_is_one_thing():
    t = crown(people=[P("tall woman with black hair, in a closed red coat", "in front"), CROWN["people"][1]]); assert "with the hair uncovered" in t and "bare head" not in t      # a bare head beside hair would be a bald one
    v = "a thick white vest around both of them"; t = crown(people=[P(WOMAN, "in front"), P(CHILD, "on the left", [v]), P(MAN, "on the right", [v])]); assert t.count("with a thick white vest around both of them") == 1 and t.count("the thick white vest of the") == 1


def test_the_things_are_told_in_plain_words():
    assert "; green lines of light, above the rail: all of them stay as they are." in say(2, things=["a lamp, on the wall", "green lines of light, above the rail"]) and "Water drops, under the roof, stay as they are." in say(2, things=["water drops, under the roof"])
    t = say(7, light="a pantry in warm lamp light", things=["a hanging lamp, at the upper right", "white movement lines, beside the basket"]); assert "A hanging lamp, at the upper right, stays as it is." in t and "lines, beside" not in t      # lamp light is no lamp, and painted movement lines are not called for


def test_nobody_is_told_bare_without_a_reason():
    assert "bare" not in say(1) and "empty hands" not in say(1) and "empty hands" not in crown() and "bare" not in crown(people=[P("bald man in a red hat", "in front"), P("old king", "behind", ["a golden crown on the head"])])


def test_the_empty_place_stays_empty_and_who_is_seen_from_behind_stays_so():
    assert "the planks on the right stay empty" in crown() and "nobody" not in crown().lower() and "empty" not in say(2)
    back = [P(MAN, "on the left, seen from behind, one fist raised"), P(CHILD, "beside him, seen from behind")]; t = say(11, people=back); assert "up to the sky, still seen from behind." in t and "stands still and seen from behind there" in t
    assert "still seen from behind" not in say(11, people=back, part="the whole body", deed="turns slowly round to the left")
