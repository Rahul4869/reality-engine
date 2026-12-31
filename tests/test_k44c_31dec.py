"""K44c: a bought scene names nobody's garments again, the picture shows them; who is not in it and comes in is told whole. See docs/CURRENT/SYSTEM.md."""
import re
from whatifs import flowplan as FP, paintalive as PA, samplekinds as SK

WHO = [{"name": "Bram", "called": "the round-headed broad man in the orange vest", "look": "about 30, broad, short black beard", "clothes": "an orange vest, grey trousers, black boots"},
       {"name": "Warden", "called": "the round-headed tall man in the long green coat", "look": "about 50, tall, grey moustache", "clothes": "a long green coat, a black hat, brown shoes"}]
NORA = {"name": "Nora", "called": "the round-headed thin woman in the yellow raincoat", "look": "about 40, thin, long red hair", "clothes": "a long yellow raincoat, white gloves"}
FIRST = "Bram stands wide on the planks with his arm drawn back, Warden faces him, mouth open."


def shot(who=WHO, later="The planks split and Warden drops to the waist.", **more):
    return {"secs": 6.9, "flow": {"first": FIRST, "who": who, "goes": [{"at": 0.0, "does": "The round-headed broad man in the orange vest swings his arm at the hat and roars."}, {"at": 3.0, "does": later}], **more}}


def test_a_bought_scene_names_no_garment_the_picture_already_shows():
    for secs in (5.0, 8.0):
        t = FP.words(shot(), 0.0, 4.5 if secs == 5.0 else 6.9, secs)
        assert not re.search(r"trousers|boots|shoes", t), t
        assert "the very same face, hair and closed clothes" in t and "about 30" not in t
        assert t.count("orange vest") <= 1 and t.count("green coat") <= 1, t      # said once, to point him out
        assert not re.search(r"\bBram\b|\bWarden\b|round-headed", t), t      # a name means nothing to the maker
        assert "swings his arm at the hat" in t and "drops to the waist" in t and f"unbroken {'five' if secs == 5.0 else 'eight'}-second" in t and "everybody stays in motion" in t


def test_who_is_not_in_the_first_picture_and_comes_in_later_is_told_whole():
    t = FP.words(shot(WHO + [NORA], "Nora runs in along the quay and catches the hat."), 0.0, 6.9, 8.0)
    assert "long red hair" in t and "a long yellow raincoat, white gloves" in t and "thin woman" in t, t
    listed = t.split("In it: ")[1].split(". ")[0]; assert "yellow raincoat" not in listed and "broad man" in listed, listed
    assert "grey trousers" not in t and "Only what is in the picture is ever seen" not in t      # she is not in it and is seen
    there = FP.words(shot(WHO + [NORA], "Warden drops."), 0.0, 6.9, 8.0)      # nobody says she comes in: she stands in the painting
    assert "long red hair" in there and "gloves" not in there and "Only what is in the picture is ever seen" in there


def test_every_maker_of_a_bought_scene_starts_from_our_painting():
    assert all(SK.KINDS[k]["start"] for k in PA.GREAT_SCENE.values())


def test_a_bought_scene_is_told_that_each_of_its_people_is_there_once():
    for who, n in ((WHO, "two"), (WHO + [NORA], "three")):
        t = FP.words(shot(who, "Warden drops."), 0.0, 6.9, 8.0)
        assert f"each of these {n} is there exactly once" in t, t
    assert "exactly once" not in FP.words(shot(WHO[:1], "Bram drops."), 0.0, 6.9, 8.0)
    assert "each of these two is there" in FP.words(shot(WHO + [NORA], "Nora runs in along the quay."), 0.0, 6.9, 8.0)      # who comes in later is not counted as standing there


def test_what_changes_in_a_bought_scene_stays_changed():
    assert "Whatever changes stays changed." in FP.words(shot(), 0.0, 6.9, 8.0)


def test_each_way_round_the_rule_fails_for_another_reason(setting):
    from whatifs import comicwrite as CW
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    said = [s for s in re.split(r"(?<=[.!?]) ", CW.plot_law()) if "round it" in s]
    assert len(said) == 1 and "fail" in said[0] and "another reason" in said[0], said
    assert said[0].strip() in CW._plot_system(CW.SPINE, power=False)


def test_a_scene_in_which_somebody_is_copied_is_told_no_count():
    for later in ("A second Bram steps out of him.", "Warden doubles and both of him shout.", "Copies of Warden crowd the planks.", "Bram splits in two."):
        assert "exactly once" not in FP.words(shot(later=later), 0.0, 6.9, 8.0), later
    assert "exactly once" in FP.words(shot(later="At the second blow Warden drops."), 0.0, 6.9, 8.0)


def test_the_one_against_him_learns_so_no_round_comes_twice(setting):
    from whatifs import comicwrite as CW
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    said = [s for s in re.split(r"(?<=[.!?]) ", CW.plot_law()) if "learns" in s and "twice" in s]
    assert len(said) == 1 and "trick" in said[0], said
    assert said[0].strip() in CW._plot_system(CW.SPINE, power=False)


def test_the_bought_order_is_shorter_than_the_one_that_listed_every_garment():
    who = [dict(WHO[0], clothes="an orange work vest over a navy sweater, grey trousers, black boots"), dict(WHO[1], clothes="a long green coat, a black bowler hat, black boots")]
    for clip, secs, before in ((8.0, 6.9, 1237), (5.0, 4.8, 1141)):      # K44b's own lengths for this cast and these deeds
        t = FP.words({"secs": 4.8, "flow": {"who": who, "goes": [{"at": 0.0, "does": "The broad man in the orange vest swings his arm at the hat and shouts."}, {"at": 2.0, "does": "The black hat slams down over the tall man's eyes and the planks split under him."}], "power_look": {"what": "a dark ring closes round the named thing", "colour": "violet"}, "power": "small"}}, 0.0, secs, clip)
        assert len(t) <= before - 40, (len(t), t)


def test_a_second_try_does_not_stand_a_late_comer_in_the_first_picture():
    s = shot(WHO + [NORA], "Nora runs in along the quay and catches the hat.")
    t = FP.words(FP.other_way(s, "a melted hand"), 0.0, 6.9, 8.0)      # her entrance is not in the second order: she is neither there nor told
    assert "yellow raincoat" not in t and "long red hair" not in t and "each of these two is there exactly once" in t, t
