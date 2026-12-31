"""K34 (31 Dec 2026): every kind of film tried once, and the places in the orders that made a kind tame, alike or confused. Offline: the orders are read, nobody is asked."""
import pytest

from whatifs import comicidea as CI, comicwrite as CW, loudcover as LC, telling as TL, tellkind as TK


@pytest.fixture(autouse=True)
def painted(setting):
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "WORLDS_ON", "POWER_LAW_ON"): setting(k, "TRUE")


def _idea(kind): return {"title": "What If You Had It", "wish": "to have it", "pitch": "one rule", "power": True, "form": "power", "tell_kind": kind}


class Heard(Exception):
    pass


def _telling_order(idea, tmp_path):
    def ask(role, prompt, system="", **kw): raise Heard(system)
    with pytest.raises(Heard) as got: TL.tell(idea, {}, CW.Purse("K34", spent=lambda ep: 0.0, keep=0.0, stop=1e9), ask, CW.Book("K34", str(tmp_path / idea["tell_kind"] if idea["tell_kind"] else tmp_path / "none")))
    return got.value.args[0]


def test_the_law_of_a_power_film_goes_to_a_power_film_alone(tmp_path):
    for kind in ("WISH", "THRONE", "DANGER"):
        assert "THE LAW OF A POWER FILM" not in _telling_order(_idea(kind), tmp_path), kind
        assert not CW._power_film(_idea(kind)) and "THE LAW OF A POWER FILM" not in CW._plot_system(CW.SPINE, power=True, film={"tell_kind": kind}), kind
    for kind in ("POWER", ""):
        assert "THE LAW OF A POWER FILM" in _telling_order(_idea(kind), tmp_path), kind
        assert CW._power_film(_idea(kind)), kind


def test_nature_is_not_only_a_body_that_changes():
    said = TK.blocks()["NATURE"] + TK.hook({"tell_kind": "NATURE"}).split("\nNATURE: ")[1] + LC.BUILDS["NATURE"] + LC.RULE_C["NATURE"]
    for gone in ("your own hand first", "this body of mine", "the change has already begun", "the change begun on it", "the change has begun on his own skin"): assert gone not in said, gone
    assert "wild" in TK.blocks()["NATURE"] and "wild" in LC.RULE_C["NATURE"]


def test_the_idea_order_says_the_title_limit_its_screen_enforces():
    from whatifs import clickrules as CK
    assert f"at most {CK.TITLE_MOST} characters" in CI._idea_system()
    assert CK.title_faults("What If You " + "x" * CK.TITLE_MOST)      # and a longer one is sent back


@pytest.mark.parametrize("kind, scene", [("RISE", "holds the door for him"), ("MIND", "all obeying")])
def test_a_thumbnail_layout_orders_no_scene_the_film_may_not_have(kind, scene):
    idea = {"situation": "a moment", "hero": "he eats soup", "others": "a man in his socks", "place": "a kitchen", "word": "", "from_line": 0}
    assert scene not in LC.order(idea, {"title": "T", "paper": {"tell_kind": kind, "people": [{"name": "hero"}]}})


def test_the_teller_is_shown_by_a_deed_and_does_not_declare_himself():
    assert "the first time the I is seen" not in TL.TELL and 'never "I\'m the man who"' in TL.TELL and "(man, woman)" in TL.TELL


def test_love_films_are_not_all_sent_into_a_kitchen():
    assert "kitchen" not in TK.line({"tell_kind": "LOVE"}, "SCENES")


@pytest.mark.parametrize("kind, witness", [("ESCAPE", "one of the crew"), ("THRONE", "stood behind the chair"), ("RISE", "an old friend who was there")])
def test_the_hero_tells_his_own_film_and_no_witness_does(kind, witness):
    assert witness not in TK.blocks()[kind] and "TOLD BY the " in TK.blocks()[kind]


def test_the_judge_asks_a_power_idea_only_for_what_its_form_says():
    from whatifs import worlds as W
    for form in ("power", "limit", "only_you"): assert "catch" in W.required_fields(form) and "force" not in W.required_fields(form), form
    said = CI._judge_system().split("sense = ")[1].split("?")[0]
    assert "catch" in said and "somebody or something" not in said, said
