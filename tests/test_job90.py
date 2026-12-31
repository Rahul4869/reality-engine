"""JOB 90: the long film's writer held to today's plan. Made-up stories only."""
import json, os, re
import pytest
from whatifs import comicwrite as CW, comicfilm as CF, filmlaws as FL, core
from tests import test_comicwrite as T


@pytest.fixture(autouse=True)
def plan(monkeypatch, setting): setting("COMIC_DRAWER", "cutout"); monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0))      # the made-up papers have people of the flat drawings; the stage's tests set their own drawer


def cell(monkeypatch, **cells):
    had = {k: v[0] for k, v in core.DEFAULTS.items()}
    monkeypatch.setattr(core, "settings", lambda refresh=False: dict(had, **cells))


# A: the length comes from comicfilm.SECONDS
def test_a_the_length_and_the_order_come_from_the_films_seconds(monkeypatch, tmp_path):
    assert CW.order_s() == (500, 525) and CW.all_words() == (1344, 1848)
    lines = T.good() * 2; assert any("not 480 to 660" in f for f in CW.counts(lines, CW.estimate(lines)))
    seen = []
    class W(T.Writer):
        def __call__(self, role, prompt, **kw): seen.append((kw["step"], kw["system"])); return super().__call__(role, prompt, **kw)
    CW.run(T.IDEA, "A1", ask=W(), spent=lambda ep: 0.0, work=str(tmp_path))
    words = next(s for k, s in seen if k == "words")
    assert "500 to 525 seconds" in words and "8 to 11 minutes" in words and "9 to 14" not in words and "1,340 to 1,850 words" in CW.law() and "540 to 840" not in CW.law()


def test_a_a_stage_film_is_told_it_is_jointed_people_who_do_things(monkeypatch):
    assert "drawn comic" in CW._system(CW.SPINE)
    cell(monkeypatch, COMIC_DRAWER="stage", PAINTED_ON="FALSE"); s = CW._system(CW.SPINE)
    assert "jointed people who DO things" in s and "camera stands still" in s and "drawn comic:" not in s


# D: the first ten seconds are three steps
def test_d_the_opening_is_three_steps_of_two_to_four_seconds_with_the_power_in_the_first():
    assert FL.faults(FL.named(T.good()), "long") == []
    ls = T.good(); ls[1]["say"] += " and waits there for long"; got = FL.faults(FL.named(ls), "long"); assert any('"proof" lasts' in s and "2 to 4" in s for s in got), got
    ls = T.good(); ls[0].pop("power"); assert any("first sentence" in s for s in FL.faults(FL.named(ls), "long"))
    for w in ("three steps", "2 to 4 s", "second question", "by second 2.5", "by second 2", "first sentence"): assert w in CW.WORDS_ASK, w


# E: the big moments, one list in the paper
def a_moment(**kw):
    return dict({"line": 0, "word": "", "at": 0.0, "build": [{"from": -1.0, "to": 0.0, "sound": "beep", "cut": "near"}], "out_from": 0.0, "out_to": 1.5, "hit_sound": "gong", "face_from": "calm", "face_to": "surprised"}, **kw)


def test_e_the_paper_holds_one_list_of_moments_and_a_moment_line_may_hold_three_seconds(tmp_path):
    got = CW.run(T.IDEA, "E1", ask=T.Writer(), spent=lambda ep: 0.0, work=str(tmp_path))
    ms = got["paper"]["moments"]
    assert len(ms) == 5 and all(set(m) == set(a_moment()) for m in ms) and not any("moment" in l for l in got["lines"]) and all(got["lines"][m["line"]]["big"] for m in ms)
    line = {"say": "he waits", "place": "p", "hold": 3}
    assert CW.read_line(line)["hold"] == 1.5 and CW.read_line(dict(line, moment={"word": ""}))["hold"] == 3.0 and CW._hold({"hold": 3, "big": True}) == 3.0


@pytest.mark.parametrize("spoil", [dict(face_to=""), dict(build=[]), dict(build=[{"from": -1, "to": 0, "sound": "", "cut": "near"}]), dict(at=None)])      # counted on 23 films, 27 Dec 2026: a hush of the wrong length (out_to 1.0 or 3.5 s) is shortened by code, never a fault
def test_e_an_empty_field_or_a_wrong_length_is_a_fault(spoil):
    ls = T.good(); ls[30]["moment"].update(spoil); got = FL.faults(FL.named(ls), "long"); assert len(got) == 1 and "moment" in got[0], got


def test_e_moments_at_gives_film_seconds_from_the_word_the_end_and_a_silent_line():
    lines = [CW.read_line({"say": s, "place": "p"}) for s in ("the kettle sings now", "SILENCE [the cup falls, 4]", "he sits down")]
    clock = CW.estimate(lines); assert clock["lines"][1] == {"first": 4, "last": 4, "who": ""} and clock["words"][4]["w"] == "" and clock["words"][4]["t1"] - clock["words"][4]["t0"] == pytest.approx(4)
    paper = {"moments": [a_moment(word="sings", at=0.5), a_moment(line=1, word=0, at=1.0), a_moment(line=2)]}
    a, b, c = CW.moments_at(paper, clock); w = clock["words"]
    assert a["hit"] == pytest.approx(w[2]["t0"] + 0.5, abs=0.01) and a["build"][0]["from"] == pytest.approx(a["hit"] - 1, abs=0.01) and a["out_to"] == pytest.approx(a["hit"] + 1.5, abs=0.01)
    assert b["hit"] == pytest.approx(w[4]["t0"] + 1.0, abs=0.01) and c["hit"] == pytest.approx(w[-1]["t1"], abs=0.01) and c["hit_sound"] == "gong"


# G: the cast is fixed
def test_g_the_cast_is_the_people_the_stage_draws_and_only_they_have_a_voice(monkeypatch):
    from whatifs import stagerows as SR
    here = os.path.join(os.path.dirname(SR.__file__), "stage")
    looks = set(re.findall(r"^  (\w+): \{ name:", open(os.path.join(here, "people.js"), encoding="utf-8").read(), re.M)) - {"plain"} | set(re.findall(r"^  (\w+): of\(", open(os.path.join(here, "people_more.js"), encoding="utf-8").read(), re.M))
    pairs = dict(re.findall(r"(\w+): '(\w+)'", re.search(r"const NAMES = \{([^}]*)\}", open(os.path.join(here, "paper.js"), encoding="utf-8").read()).group(1)))
    assert {pairs.get(n, n) for n in SR.CAST_TEXT} == looks and all(pairs[a] == b for a, b in SR.CAST_ALSO.items())
    assert CW.read_line({"say": "x", "place": "p", "who": "Tom"})["who"] == "Tom"      # a film of drawings draws anybody
    cell(monkeypatch, COMIC_DRAWER="stage", PAINTED_ON="FALSE")
    assert all(f"{n}: {t}" in CW._system(CW.SPINE) for n, t in SR.CAST_TEXT.items())
    assert CW.read_line({"say": "x", "place": "p", "who": "Nina"})["who"] == "Nina"
    with pytest.raises(ValueError, match="cast"): CW.read_line({"say": "x", "place": "p", "who": "Tom"})
    with pytest.raises(ValueError, match="cast"): CW.read_spine(T.spine())


# H: marks asked in the orders, two repairs, then not ready
def test_h_a_faulty_paper_gets_two_repairs_and_then_is_not_ready_with_its_faults(tmp_path):
    class W(T.Writer):
        def __init__(self): super().__init__(); self.lines[0].pop("to_hero")
        def __call__(self, role, prompt, **kw):
            if kw["step"] != "laws": return super().__call__(role, prompt, **kw)
            self.log.append((role, "laws")); line = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])[0]
            return {"lines": [{"i": line.pop("i"), "to": [line]}]}
    w = W()
    with pytest.raises(CW.NotReady) as e: CW.run(T.IDEA, "H1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert T.steps(w).count("laws") == 2 and "shots" not in T.steps(w) and any("by second 2" in f for f in e.value.faults) and e.value.paper["rule"] == T.RULE and isinstance(e.value, CW.Held)


def test_h_one_repair_costs_about_18_rupees_and_the_marks_are_asked(monkeypatch):
    from whatifs import stagewrite as ST
    assert 16 <= CW.repair_inr() <= 20
    for m in FL.MARKS: assert f'"{m}"' in CW.WORDS_ASK, m
    s = ST.shots_system({"hero"}); assert all(f'"{m}"' in s for m in ("moment", "find", "power"))


# F: our sound names
class Repairs(T.Writer):
    """The writer whose repair gives every line back as it was."""
    def __call__(self, role, prompt, **kw):
        self.said = getattr(self, "said", []) + [(kw["step"], kw["system"], prompt)]
        if kw["step"] != "laws": return super().__call__(role, prompt, **kw)
        self.log.append((role, "laws")); line = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])[0]
        return {"lines": [{"i": line.pop("i"), "to": [line]}]}


def test_f_a_sound_that_is_not_ours_gets_a_repair_and_is_then_left_out_with_one_note(tmp_path):
    from whatifs import storysound as SS, stagewrite as ST
    w = Repairs(); w.lines[30]["moment"] = dict(w.lines[30]["moment"], hit_sound="a mighty boom")
    got = CW.run(T.IDEA, "F1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    words = next(s for k, s, _p in w.said if k == "words"); assert ", ".join(SS.placed()) in words and ", ".join(SS.placed()) in ST.shots_system({"hero"})
    assert any("a mighty boom" in p for k, _s, p in w.said if k == "laws") and got["paper"]["moments"][0]["hit_sound"] == ""
    assert [n for n in got["soft"] if "a mighty boom" in n] and len([n for n in got["soft"] if "sound" in n]) == 1


# B: no tail into a next film
def test_b_the_film_ends_within_two_and_a_half_seconds_of_its_last_answer():
    lines = T.good(); ch = [{"name": f"tea {k}", "line": 10 * k} for k in range(10)]
    assert CW.ends(lines, ch) == []
    lines[149].update(say="the man and the kettle wait now for a very long time again", ask=False)
    assert any("after its last question" in f for f in CW.ends(lines, ch))
    lines = T.good(); lines[149]["say"] = "now see NEXT_FILM"; assert any("next film" in f for f in CW.ends(lines, ch))
    for text in (CW.WORDS_ASK, CW.law()): assert "NEXT_FILM" not in text and "2.5 s after" in text


# C: no sad stretch over 15 s
def test_c_a_sad_stretch_over_fifteen_seconds_is_a_fault_after_the_climax_too():
    ls = T.good()
    for l in ls[130:135]: l["sad"] = True
    got = FL.faults(FL.named(ls), "long"); assert len(got) == 1 and "sad for 21" in got[0], got


# I: one hidden thing
def test_i_the_find_is_a_thing_that_is_never_spoken_and_stands_in_the_paper(tmp_path, monkeypatch):
    got = CW.run(T.IDEA, "I1", ask=T.Writer(), spent=lambda ep: 0.0, work=str(tmp_path))
    assert got["paper"]["find"] == {"what": "spoon", "where_line": 40, "first_comment": "Did you see the spoon?"} and not any("find" in l for l in got["lines"])
    for spoil, why in ((dict(first_comment=""), "first_comment"), (dict(what="kettle"), "spoken"), (dict(what="a red spoon"), "one plain word")):
        ls = T.good(); ls[40]["find"].update(spoil); f = FL.faults(FL.named(ls), "long"); assert len(f) == 1 and why in f[0], f
    from whatifs import stagewrite as ST
    from tests import test_stagewrite as TS
    lines = TS.paper(); rooms = TS.rooms(); rows = [TS.plain(i, lines=lines) for i in range(40)]
    out = ST.put_find(rows, {"find": {"what": "spoon", "where_line": 7}}, rooms)
    assert [t["what"] for t in out[7]["things"]].count("spoon") == 1 and ST.hard_faults(out, lines, {"hero", "Nina", "boss"}, rooms) == ST.hard_faults(rows, lines, {"hero", "Nina", "boss"}, rooms)


# M: a rule sentence is said once
def test_m_the_same_rule_sentence_is_never_said_twice():
    ls = T.good(); ls[50].update(say="the kettle sings at every lie", power="kettle"); ls[90].update(say="the kettle sings at every lie", power="kettle")
    got = FL.faults(FL.named(ls), "long"); assert len(got) == 1 and "twice" in got[0], got
    assert "large numbers" in CW.law()


# N, N2 and the first 8 seconds: the shot maker's rules
def test_n_a_speaker_shows_the_face_with_no_hand_at_the_mouth_two_stand_whole_and_no_card_follows_a_card():
    from whatifs import stagewrite as ST
    from tests import test_stagewrite as TS
    lines = TS.paper(); rooms = TS.rooms()
    rows = [TS.plain(i, lines=lines) for i in range(12)]
    rows[1]["camera"] = dict(rows[1]["camera"], size="eyes"); rows[1]["who"][0].update(action="eat", faces=None)      # line 1 is the hero's
    two = [dict(rows[2]["who"][0]), dict(rows[2]["who"][0], person="Nina", spot="right")]
    rows[2] = dict(rows[2], who=two, camera={"view": "front", "on": "all", "size": "waist", "move": "still"})
    card = lambda i: dict(rows[i], kind="insert", who=[], things=[], beats=[], camera=dict(ST.CAMERA, on="all", size="thing"), insert={"what": "number", "text": "3 spoons", "with": ""})
    rows[6], rows[7] = card(6), card(7)
    out = ST.shown(rows, lines, rooms)
    assert out[1]["camera"]["size"] == "face" and out[1]["who"][0]["action"] == "talk" and out[1]["who"][0]["faces"] == "you"
    assert out[2]["camera"]["size"] == "whole" and out[6]["kind"] == "insert" and out[7]["kind"] == "scene"
    for w in ("never a row of kind", "both whole", "no hand"): assert w in ST.shots_system({"hero"}), w      # 27 Dec: no full cards at all any more


def test_n_a_picture_without_a_living_being_in_the_first_eight_seconds_is_a_hard_fault():
    from whatifs import stagewrite as ST
    from tests import test_stagewrite as TS
    lines = TS.paper(); rooms = TS.rooms(); rows = [TS.plain(i, lines=lines) for i in range(8)]
    people = {"hero", "Nina", "boss"}
    assert not [f for f in ST.hard_faults(rows, lines, people, rooms) if "living being" in f]
    bare = dict(rows[0], who=[], camera=dict(rows[0]["camera"], on="all", size="room"))
    for k in (0, 1):
        got = ST.hard_faults(rows[:k] + [dict(bare, line=k)] + rows[k + 1:], lines, people, rooms); assert any(f.startswith(f"row {k}: no living being") for f in got), got


# J, K: the ideas
def test_j_an_idea_without_stakes_rule_or_catch_is_out_and_the_judge_asks_each():
    from whatifs import comicidea as CI
    from tests import test_comicidea as TI
    for k in ("rule", "catch", "stakes"):
        stand, out = CI.screen([dict(TI.idea(), **{k: ""})]); assert stand == [] and k in out[0][1], out
        assert k in CI.ASKED and k in CI.JUDGE_SYSTEM and f'"{k}"' in CI.IDEA_SYSTEM
    assert "one impossible thing" in CI.IDEA_SYSTEM.lower() and "never mostly hurt" in CI.IDEA_SYSTEM


def test_k_two_weeks_of_ideas_wait_under_their_own_cell_one_round_a_day(monkeypatch):
    from whatifs import comicidea as CI
    cell(monkeypatch, COMIC_FILMS_MONTH="12", COMIC_IDEAS_ON=""); assert CI.stock() == 6 and not CI.ideas_on()
    cell(monkeypatch, COMIC_FILMS_MONTH="20", COMIC_ON="TRUE", COMIC_IDEAS_ON=""); assert CI.stock() == 10 and CI.ideas_on()      # no cell yet: it follows COMIC_ON
    cell(monkeypatch, COMIC_ON="TRUE", COMIC_IDEAS_ON="FALSE"); assert not CI.ideas_on()
    cell(monkeypatch, COMIC_IDEAS_ON="TRUE"); assert CI.ideas_on()


def test_k_no_round_of_ideas_is_paid_while_the_pipeline_is_paused(monkeypatch):
    from whatifs import comicidea as CI, manage as MG
    paid = []; monkeypatch.setattr(CI, "_round", lambda *a, **k: (paid.append(1), ([], []))[1]); monkeypatch.setattr(CI, "ideas_on", lambda: True)
    from whatifs import governor as G; monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(MG, "paused", lambda *a: True); assert CI.weekly([], ask=lambda *a, **k: {}) is None and paid == []
    monkeypatch.setattr(MG, "paused", lambda *a: False); assert CI.weekly([], ask=lambda *a, **k: {}) is not None and paid == [1]


# L: what our films have taught
def test_l_the_lessons_stand_in_the_ideas_order_and_the_spine_when_the_module_is_there(monkeypatch, tmp_path):
    import sys, types
    from whatifs import comicidea as CI
    assert CW.learned() == ""
    asked = []
    import whatifs; made = types.SimpleNamespace(lines=lambda n: ["a made-up lesson %d" % n]); monkeypatch.setitem(sys.modules, "whatifs.longlearn", made); monkeypatch.setattr(whatifs, "longlearn", made, raising=False)      # the real one is here now and stands on the package too
    CI.make(["to be seen"], lambda role, prompt, **kw: asked.append(prompt) or {})
    CW.spine_step({"title": "t", "wish": "w"}, CW.Purse("L1", spent=lambda ep: 0.0), lambda role, prompt, **kw: asked.append(prompt) or T.spine(), CW.Book("L1", str(tmp_path)))
    assert all("a made-up lesson 8" in p for p in asked) and len(asked) == 2


# the two strangers: a loss both told alike is not refused
def _told(loss, rule=T.RULE): return {"retell": "a man and a kettle", "rule": rule, "loss": loss, "leave": 0, "next": "", "back": False}

def test_two_strangers_who_tell_the_same_loss_agree_though_the_bill_tells_a_mechanism():
    d = dict(T.spine(), bill="Every song costs a coin from the jar. The jar is what the fair pays him in. When it sings all night the jar runs dry. The judge counts it at noon. He signs the paper.")
    d["gives_up"] = dict(d["gives_up"], what="4,300 pounds of the fair's purse, two winters of rent")
    a, b = _told("He walks away from 4,300 pounds, two winters' rent."), _told("the 4300 he had won, enough for two winters of rent")
    assert CW.agree(d, [a, b]) == [] and not CW.alike(a["loss"], d["bill"])


@pytest.mark.parametrize("a, b", [("he loses his bakery", "he loses his sister"), ("the man gives up 4,300 pounds", "the man gives up his boat for good"), ("he loses 300 pounds", "he loses 9,000 pounds of flour")])
def test_two_strangers_with_different_losses_do_not_agree(a, b):
    d = T.spine(); assert [x for x in CW.agree(d, [_told(a), _told(b)]) if x.startswith("the loss")]


def test_two_strangers_who_agree_with_each_other_but_not_with_the_story_do_not_pass():
    assert any(x.startswith("the loss") for x in CW.agree(T.spine(), [_told("he loses his dog in the snow"), _told("his dog, lost in the snow")]))
