"""THE 3D PAPER'S FAULTS (2 Jan 2027, after the writer's rehearsal): code mends what is mechanical, the writer gets the rest in portions, a film never dies of taste. No key, no network."""
import copy, json, os, types
import pytest
from tests.test_kit3d_2jan import PAPER, V, _checker, _desk, _rich, _script, kit      # noqa: F401
from tests.test_stagejob import NOW, world      # noqa: F401
from whatifs import kit3d as KT, setfilm as SF, tellkind as TK

W, END = KT.words_of(V), float(V["seconds"])


def _mend(paper):
    """The two code hands of _settle, on the kit's own checker."""
    p = {"id": "SC1"}; KT._code(p, paper, W, END, gentle=True); KT._code(p, paper, W, END); return paper


def test_code_alone_puts_right_what_is_mechanical():
    q = _mend(copy.deepcopy(PAPER)); assert KT.broken(q, W, END) == [], KT.broken(q, W, END)[:3]
    q = copy.deepcopy(PAPER); q["place"] = "raod"; q["cast"]["ann"] = {"look": {"wear": "x"}}
    q["shots"][1] = {"from": "She kneels", "zoom": 1, "who": {"ann": {"do": [["kneel_down", "+0"], ["point", "+0.2", "camera"]], "face": "purple"}}, "cam": {"move": "swoop"}}
    q = _mend(q); assert KT.broken(q, W, END) == [], KT.broken(q, W, END)[:3]
    drawn = KT.soft(q); assert drawn["place"] == "road" and "wear" not in drawn["cast"]["ann"]["look"] and "zoom" not in json.dumps(q["shots"])      # a wrong name is taken by code as it is drawn (soften.py)


def test_a_shot_too_long_is_made_two():
    q = _mend(copy.deepcopy(PAPER)); assert not [x for x in KT.check(q, W, END) if "longer than" in x] and len(q["shots"]) > len(PAPER["shots"])


def test_the_writer_gets_all_faults_in_portions():
    bad = [f"shot {n}: x" for n in range(1, 61)] + ["the head: y"]
    got = KT._portions(bad); assert len(got) == 3 and sum(map(len, got)) == 61 and got[0][0] == "the head: y" and max(len({x.split(":")[0] for x in g}) for g in got) <= KT.MEND_SHOTS


def test_the_writer_is_asked_three_rounds_and_then_the_code_strips_the_shot(kit, world, monkeypatch, tmp_path):
    _rich(monkeypatch); _checker(kit, "if 'do' in P['shots'][1]['who'].get('ann', {}): E.append('shot 2, ann: something code has no hand for')")
    wd, s = _desk(world, tmp_path); asked = []
    def ask(role, prompt, system="", step="", **k):
        asked.append(step); return json.dumps(PAPER if step == "kit_paper" else {"shots": {"2": PAPER["shots"][1]}})
    assert KT.take(world.p, s, V, wd, ask=ask) is True and asked == ["kit_paper"] + ["kit_paper_mend"] * KT.MEND_ROUNDS and "do" not in s["kit3d"]["shots"][1]["who"]["ann"]
    assert s["kit3d"]["mended"] and KT.most_inr() > KT.usual_inr()
    again = _script(None); assert KT.take(world.p, again, V, wd, ask=lambda *a, **k: pytest.fail("a resumed job asks nothing again")) is True


def test_the_mend_may_send_two_shots_for_one():
    new = KT._mended(PAPER, {"shots": {"2": [PAPER["shots"][1], {"from": "+3", "who": {"ann": {}}}]}})
    assert len(new["shots"]) == len(PAPER["shots"]) + 1 and new["shots"][2] == {"from": "+3", "who": {"ann": {}}} and new["shots"][3] == PAPER["shots"][2]


def test_the_rules_lose_only_the_builders_parts_and_the_deeds_are_listed_once(monkeypatch, tmp_path):
    names = KT._names(); assert names.count("scramble:") <= 1
    rules = KT._rules(); assert "## 3." in rules and "## 4." not in rules and "## 5." not in rules and "Also refused" in rules and "Several at the dumpster" not in rules
    (tmp_path / "PAPER.md").write_text("# P\n## 1. a\n## 4. b\nhidden\n## 5. c\nhidden\n## The viewer's rules\nkept\n", encoding="utf-8"); monkeypatch.setattr(KT, "HERE", str(tmp_path))
    assert "kept" in KT._rules() and "hidden" not in KT._rules()


def test_the_order_says_what_the_viewer_must_see_and_has_its_send_on():
    assert "Every shot shows what its words name" in KT.ORDER and "never another gesture" in KT.ORDER and "send-on line" in KT.ORDER
    told = KT._told({"lines": [{"say": "One."}], "paper": {"send_on": {"line": "Would you open it?", "who": "Ann"}}}, {"clock": {"words": [{"w": "One", "t0": 0.0}], "lines": [{"first": 0, "last": 0}]}})
    assert told.splitlines()[0] == 'SEND-ON LINE: "Would you open it?" (Ann)'


def test_the_director_has_his_viewer_not_the_story_writers_words():
    assert TK.STEPS["kit_paper"] == ("pictures", "movement", "he_picture") and TK.STEPS["kit_paper_mend"] == ("pictures", "movement")
    assert "Told dry" not in TK.for_step("SYS", "kit_paper")


@pytest.mark.parametrize("said", [
    "The first five seconds SHOW the promise happening, several times if it repeats, each time another place and body; then one clean breath.",
    "ONE flight that arrives at a person, or by something that happens there; never by a row of standing people.",
    "Two people in one picture never do the same deed in the same second.",
    "What moves into danger shows the danger once, without words, in the first 12 s.",
    "A number that is said is seen, and is right. What repeats or runs out has a counter in the picture from the first minute on.",
    "nobody goes from standing to sitting, or from whole to hurt, without cause. A wound, a stain, a thing in the hand stays until the story changes it.",
    "The one who tells never stares at us without a reason.",
    "Before second 65 the viewer knows the rule, or the question that makes the next minute different from this one.",
    "At least three lights in the first minute."])
def test_the_writer_is_told_what_the_viewer_needs_before_it_writes(said):
    assert said in KT.ORDER
