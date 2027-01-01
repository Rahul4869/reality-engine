"""K30 mends of the covers, the thumbnail order, follow-up titles, the judge of ideas and January's money. Offline, made-up stories only. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json

import pytest

from whatifs import comicidea as CI


@pytest.fixture
def painted(setting): [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON", "WORLDS_ON", "POWER_LAW_ON")]


# B -------------------------------------------------------------- a round in which every idea got one no, on the painted road
@pytest.mark.parametrize("no", [False, "no", "no: it is thin"])
def test_a_painted_round_of_one_no_each_still_gives_its_best(painted, no):
    from whatifs import tellkind as KIND
    assert KIND.one(), "this is the painted road"
    ideas = [{"title": f"What If You {k}", "wish": "w", "form": "survive"} for k in range(3)]
    said = [{**{q: "yes" for q in CI._ASKED_NEW}, "n": n, "best": best, "own": "I want it now", q: no} for n, q, best in ((1, "see", 5), (2, "wants", 9), (3, "friend", 7))]
    assert [i["title"] for i in CI.judge(ideas, lambda *a, **k: json.dumps({"ideas": said}))] == ["What If You 1", "What If You 2", "What If You 0"]      # K46b: one no throws no idea away; the best stands first


# 4e ------------------------------------------------------------- the judge's strongest at phone size goes out; brightness only between equals
def _covers(tmp_path, monkeypatch, *rows):
    """rows = (the judge's click answer, saturation): the looked-at candidates."""
    from PIL import Image
    from whatifs import loudcover as LC, models as M
    cands, said = [], []
    for n, (click, sat) in enumerate(rows, 1):
        path = str(tmp_path / f"c{n}.jpg"); Image.new("RGB", (1280, 720), (60 * n, 40, 40)).save(path)
        cands.append({"n": n, "path": path, "faults": [], "facts": {"saturation": sat},
                      "idea": {"from_line": n, "at_s": float(n), "moment": f"moment {n}", "thing_giant": f"thing {n}", "word": ""}})
        said.append({"n": n, "childish": "no", "calm": "yes", "reacts": "yes", "click": click, "realistic": "no", "hero": "yes", "fingers": "yes",
                     "words": "", "only_words": "yes", "tells": "yes", "seen": "x"})
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"covers": said})
    LC._vision(cands, str(tmp_path), {"id": "K30"}, "sheet.jpg")
    return cands


def _sent(tmp_path, cands):
    from PIL import Image
    from whatifs import loudcover as LC
    out = LC.pick(cands, str(tmp_path), "K30")
    return [round(Image.open(p).convert("RGB").getpixel((8, 8))[0] / 60) for p in out]


@pytest.mark.parametrize("kept", ["FALSE", "TRUE"])
def test_the_thumbnail_the_judge_finds_strongest_goes_out(tmp_path, monkeypatch, setting, kept):
    setting("CLICK_KEPT_ON", kept)
    assert _sent(tmp_path, _covers(tmp_path, monkeypatch, (6, 0.9), (9, 0.3), (7, 0.5)))[0] == 2
    assert _sent(tmp_path, _covers(tmp_path, monkeypatch, ("8", 0.3), ("8", 0.9)))[0] == 2      # equals: the brighter
    assert _sent(tmp_path, _covers(tmp_path, monkeypatch, ("yes", 0.3), ("yes", 0.9)))[0] == 2      # no grade given: as before


def test_a_weak_grade_is_still_the_click_fault(tmp_path, monkeypatch):
    got = _covers(tmp_path, monkeypatch, (4, 0.9), (0, 0.9), ("no", 0.9), (5, 0.1), ("7/10", 0.1))
    assert [any(code == "click" for code, _ in c["faults"]) for c in got] == [True, True, True, False, False]


# 4c ------------------------------------------------------------- no kind but the power film's gets the power film's thumbnail
PICTURE = {"situation": "a moment", "hero": "calm, holding on", "others": "a crowd in awe", "place": "a harbour", "word": "", "from_line": 0}


def _film(kind): return {"title": "Title One", "lines": [{"say": "a b", "seen": "c"}], "paper": {"tell_kind": kind, "people": [{"name": "Ann", "looks": "a green coat"}]}}


def _asked(monkeypatch, kind):
    from whatifs import loudcover as LC, models as M
    asked = []; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": []})
    LC.ideas({"id": "x"}, _film(kind)); return asked[0]


def _layout(kind):
    from whatifs import loudcover as LC
    return LC.order(PICTURE, _film(kind)).split("THE SITUATION:")[1].split("PLACE:")[0]


def _rule_c(prompt): return next(x for x in prompt.split("\n") if x.startswith("c. "))


@pytest.mark.parametrize("kind", ["WISH", "DANGER", "NATURE", "ESCAPE", "DETECTIVE", "MIND", "THRONE", "RISE", "MYSTERY", "TIME", "UNCANNY", "LOVE"])
def test_every_kind_has_its_own_two_thumbnail_lines(painted, monkeypatch, kind):
    from whatifs import tellkind as TK
    order, asked, power = _layout(kind), _asked(monkeypatch, kind), _asked(monkeypatch, "POWER")
    for word in ("RIGHT, enormous", "something enormous", "how enormous"): assert word not in order + asked, word
    assert _rule_c(asked) != _rule_c(power) and order != _layout("POWER")
    assert len(order) <= 330 + len(TK.HARD.get(kind, "")) or kind == "LOVE"      # a measure of its own since 1 Jan 2027: the power film's line lost its "up to the top edge"
    assert len(_rule_c(asked)) <= len(_rule_c(power)) or kind == "LOVE"


def test_all_kinds_layouts_differ_and_power_and_no_kind_keep_theirs(painted):
    from whatifs import tellkind as TK
    kinds = [k for k in TK.blocks() if k != "POWER"]
    assert len({_layout(k) for k in kinds} | {_layout("POWER")}) == len(kinds) + 1
    assert _layout("") == _layout("POWER") and "RIGHT, enormous" in _layout("")


# 4d ------------------------------------------------------------- a follow-up of a hit with a new story is never a numbered part
NUMBERED = [", Part Two", ", Part 2", " - Part Two", " (Part 2)", ", Part II", " Part Two", ", part two", ": Pt. 2"]


@pytest.mark.parametrize("end", NUMBERED)
def test_a_follow_up_is_never_numbered_as_a_part(painted, end):
    from whatifs import longlearn as LL
    old = "What If You Could Stop Anyone" + end
    new = LL._next_title(old, [old])
    assert new.startswith("What If You Could Stop Anyone") and "part" not in new.lower() and "pt." not in new.lower() and new != "What If You Could Stop Anyone", new
    idea = {"title": "What If You Could Never Lose Your Home" + end, "wish": "to keep the house", "engine": "grows", "palette": "warm", "opening": "thing",
            "ending": "gift", "world": "school", "form": "survive", "force": "the bank", "price": "your sleep", "stakes": "your home"}
    stand, out = CI.screen([idea])
    assert [i["title"] for i in stand] == ["What If You Could Never Lose Your Home"], out


def test_the_word_part_alone_stays_in_a_title():
    from whatifs import longlearn as LL
    assert LL._next_title("What If You Lost Part Of Your Shadow").startswith("What If You Lost Part Of Your Shadow")
    assert LL._next_title("What If You Could Only Keep One Part").startswith("What If You Could Only Keep One Part")


# I -------------------------------------------------------------- the director hears who the people are and who the I is
STORY = {"people": [{"name": "hero", "voice": "CHILD"}, {"name": "Mina", "voice": "CHILD", "sex": "she"}, {"name": "Gran", "voice": "OLDWOMAN"}]}
TOLD = [{"who": "", "say": "I was nine, and I never told anyone."}, {"who": "Mina", "say": "Look at me."}]


def test_the_papers_people_are_read_by_their_own_fields():
    from whatifs import comicfilm as CF
    cast = CF.paper_people(STORY, TOLD, "Darian")
    assert [(q["name"], q["sex"], q["child"], q["i"]) for q in cast] == [("hero", "he", True, True), ("Mina", "she", True, False), ("Gran", "she", False, False)]
    assert CF.paper_people(STORY, TOLD, "Alicia")[0]["sex"] == "she"      # the narrator's voice
    assert CF.paper_people(dict(STORY, hero_kind={"age": "child", "sex": "her"}), TOLD, "Darian")[0]["sex"] == "she"      # the story says otherwise
    words = {"people": [{"name": "hero", "voice": "HE", "look": "a mother of two, her apron"}]}
    assert CF.paper_people(words, [{"who": "", "say": "You wake."}], "Darian") == [{"name": "hero", "sex": "he", "child": False, "i": False}]      # never by a word


def _drawn(called, look):
    return {"people": [{"name": "hero", "called": called, "look": look, "clothes": "a green jumper", "child": False}], "scenes": [{"n": 1, "place": "a yard", "who": ["hero"], "view": "near", "first": "The teller stands by the old gate.", "goes": [{"on": "", "does": "The teller kicks the gate wide open."}]}]}


def test_a_teller_drawn_as_the_other_sex_is_named_in_the_one_second_ask():
    from whatifs import flowplan as FP
    rows = [{"say": "I never told anyone."}]; cast = [{"name": "hero", "sex": "he", "child": True, "i": True}]; asked = []
    def ask(role, prompt, system="", **k):
        asked.append(prompt); return _drawn("the girl in the green jumper", "nine, thin, two plaits")
    made = FP.direct(rows, [(0, 4.0)], None, None, ask, cast=cast)
    head = asked[0].split("THE STORY SO FAR")[0]
    assert "hero: he, a child, the I who tells" in head and len(asked) == 1      # K83: no second ask for the he or she: code mends it at the first answer
    got = made["people"][0]
    assert got["child"] is True and "girl" not in got["called"] + got["look"] and "boy" in got["called"], got      # drawn wrong: code mends it


def test_a_drawing_that_says_no_sex_gets_the_papers():
    from whatifs import flowplan as FP
    cast = [{"name": "hero", "sex": "she", "child": False, "i": False}]; asked = []
    made = FP.direct([{"say": "You wake."}], [(0, 4.0)], None, None, lambda role, prompt, **k: asked.append(prompt) or _drawn("the tall one in the green jumper", "thirty, thin"), cast=cast)
    assert len(asked) == 1 and made["people"][0]["look"].startswith("a woman, "), made["people"][0]


def test_the_writer_gives_every_person_he_or_she_and_shows_who_the_i_is():
    from whatifs import comicwrite as CW, telling as TL
    assert '"sex": "he or she"' in CW.SPINE_SHAPE if hasattr(CW, "SPINE_SHAPE") else '"sex": "he or she"' in open(CW.__file__, encoding="utf-8").read()
    assert 'who the I is' in TL.TELL


# I, wider ------------------------------------------------------- every speaker stands in the paper's people; voice and picture take it from there
def _told():
    paper = {"people": [{"name": "hero", "voice": "HE", "sex": "he"}, {"name": "Mina", "voice": "CHILD", "sex": "she"}]}
    lines = [{"who": "", "say": "I never told anyone."}, {"who": "hero", "say": "Run."}, {"who": "Mina", "say": "No."}, {"who": "Gran", "say": "Come in."}, {"who": "girl", "say": "Wait."}]
    return paper, lines


def test_every_speaker_stands_in_the_papers_people_once():
    from whatifs import comicfilm as CF
    paper, lines = _told(); CF.settle_people(paper, lines, "Darian")
    by = {q["name"]: q for q in paper["people"]}
    assert set(by) == {"hero", "Mina", "Gran", "girl"} and all(q["sex"] in ("he", "she") and isinstance(q["child"], bool) for q in paper["people"]), paper
    assert by["Mina"]["child"] is True and by["girl"]["sex"] == "she" and by["girl"]["child"] is True and by["Gran"]["child"] is False
    cast = CF._cast(lines, paper["people"], paper)
    assert CF.KINDS[cast["Gran"]] == by["Gran"]["sex"] and CF.KINDS[cast["hero"]] == "he" and cast["Mina"] == "CHILD", cast
    was = json.dumps(paper); CF.settle_people(paper, lines, "Alicia")
    assert json.dumps(paper) == was      # settled once: never guessed twice


def test_the_voice_follows_the_casts_own_field_never_a_word():
    from whatifs import comicfilm as CF
    people = [{"name": "hero", "look": "a mother of two, her apron"}, {"name": "Mina", "voice": "MAN", "sex": "she"}, {"name": "doctor", "sex": "he"}]
    cast = CF.cast_voices(["hero", "Mina", "doctor"], people, {"people": people})
    assert cast["hero"] == "HE" and CF.KINDS[cast["Mina"]] == "she" and CF.KINDS[cast["doctor"]] == "he", cast
    assert CF.hero_voice({"people": [{"name": "hero", "sex": "she", "look": "a man's coat"}]}) == "SHE"


def test_the_story_is_built_with_everyone_who_speaks():
    from whatifs import comicwrite as CW
    assert "everyone who speaks among them" in CW.SPINE and "everyone who speaks among them" in CW.kind_step(CW.SPINE)


def test_an_i_inside_a_quote_makes_nobody_the_teller():
    from whatifs import comicfilm as CF
    got = CF.paper_people({"people": [{"name": "Ann"}]}, [{"who": "", "say": 'Her brother shouted "I am here" and ran.'}], "Darian")
    assert got[0]["i"] is False and got[0]["sex"] == "", got


def test_only_the_one_pointed_at_is_judged_not_who_stands_beside():
    from whatifs import flowplan as FP
    cast = [{"name": "hero", "sex": "she", "child": False, "i": False}]; asked = []
    made = FP.direct([{"say": "You wake."}], [(0, 4.0)], None, None, lambda role, prompt, **k: asked.append(prompt) or _drawn("the round-headed tall one beside the old man's cart", "thirty, thin"), cast=cast)
    assert len(asked) == 1 and "old man's cart" in made["people"][0]["called"] and made["people"][0]["look"].startswith("a woman, "), made["people"][0]


def test_the_mend_by_code_reaches_the_scene_words_too():
    from whatifs import flowplan as FP
    def answer():
        d = _drawn("the girl in the green jumper", "nine, thin")
        d["scenes"][0].update(first="The girl in the green jumper stands by the old gate.", goes=[{"on": "", "does": "The girl kicks the gate wide open."}]); return d
    made = FP.direct([{"say": "I ran."}], [(0, 4.0)], None, None, lambda role, prompt, **k: answer(), cast=[{"name": "hero", "sex": "he", "child": True, "i": True}])
    s = made["scenes"][0]
    assert "girl" not in (s["first"] + s["goes"][0]["does"]).lower() and "boy" in s["first"] and "boy" in s["goes"][0]["does"], s


def test_a_second_ask_that_fails_does_not_throw_the_first_answer_away():
    from whatifs import flowplan as FP
    asked = []
    def ask(role, prompt, **k):
        asked.append(prompt); return _drawn("the girl in the green jumper", "nine, thin") if len(asked) == 1 else "no answer at all"
    made = FP.direct([{"say": "I ran."}], [(0, 4.0)], None, None, ask, cast=[{"name": "hero", "sex": "he", "child": True, "i": True}])
    assert len(asked) == 1 and "boy" in made["people"][0]["called"] and "girl" not in made["people"][0]["called"] and made["scenes"], made      # K83: code mends the paper's he at the first answer: no second ask to fail


def test_the_sex_and_a_missing_scene_are_named_in_the_same_ask():
    from whatifs import flowplan as FP
    asked = []
    def ask(role, prompt, **k):
        asked.append(prompt); d = _drawn("the girl in the green jumper", "nine, thin")
        if len(asked) == 1: d["scenes"][0]["goes"] = []
        return d
    FP.direct([{"say": "I ran."}], [(0, 4.0)], None, None, ask, cast=[{"name": "hero", "sex": "he", "child": True, "i": True}])
    assert "hero is he" in asked[1] and "scenes 1 have no place" in asked[1], asked[1][-600:]


def _cover(sex):
    person = {"name": "Mina", "want": "to get home", "voice": "WOMAN" if sex == "she" else "MAN", "sex": sex}
    return {"title": "What If You Could Stop Anyone", "paper": {"tell_kind": "DANGER", "people": [person]}, "lines": [{"say": "Run.", "who": "Mina", "seen": "a door"}]}


def test_the_cover_calls_a_heroine_she_and_a_hero_he(painted, monkeypatch):
    from whatifs import loudcover as LC, models as M
    idea = {"situation": "a door breaks", "hero": "calm, one hand on the latch", "others": "a huge wave", "place": "a harbour", "word": "", "from_line": 0}
    her, him = LC.order(idea, _cover("she")), LC.order(idea, _cover("he"))
    assert "BEHIND her" in her and "she does not" in her and "BEHIND him" not in her and "BEHIND him" in him and "he does not" in him, her
    asked = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {})
    LC.ideas({"id": "F"}, _cover("she"))
    assert "Mina (she)" in asked[0] and "one small woman" in asked[0] and "does not know she exists" in asked[0], asked[0][:1500]


def test_the_teller_of_a_built_story_hears_each_persons_he_or_she(painted):
    from whatifs import telling as TL
    got = TL._brief({"title": "What If You Could Stop Anyone", "wish": "w"}, {"people": [{"name": "Ola", "sex": "she", "want": "to get home"}, {"name": "Bo", "want": "rest"}]})
    assert "- Ola (she): wants to get home" in got and "- Bo: wants rest" in got, got
