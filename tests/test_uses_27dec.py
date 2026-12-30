"""THE WISH OF THE CLICK (27 Dec 2026): the spine's uses of the power - every use grants a wish the viewer has had, bigger and before more people, its result seen at once; code counts them in uses_faults (a soft fault in soft_faults). Made-up stories only."""
import copy
import json
import pytest
from whatifs import comicwrite as CW, storyshort as SS
from tests.test_comicwrite import spine


@pytest.fixture(autouse=True)
def bought_drawings(setting): setting("COMIC_DRAWER", "cutout")      # the made-up spine has people of the flat drawings


def good():
    return spine()


def test_a_good_spine_has_no_uses_fault():
    d = good()
    assert CW.uses_faults(d) == [] and CW.soft_faults(d) == []
    assert CW.read_spine(copy.deepcopy(d), strict=True)["uses"]


def test_the_limits_are_named():
    assert (CW.USES_LEAST, CW.USES_MOST, CW.USES_FIRST_SCENE, CW.USES_PLACES_LEAST, CW.USES_ONE_MOST, CW.USES_GAP_MOST) == (6, 12, 2, 4, 2, 2)
    assert CW.USES_CROWD_SHARE == 0.5 and CW.USES_SEEN == ("one", "few", "crowd", "city")


def _fewer(d):
    keep = (0, 2, 4, 5, 6)
    d["uses"] = [d["uses"][k] for k in keep]


def _more(d):
    extra_wishes = ("a hot bath after a double shift", "sleep through the whole loud night", "a train that waits just for me", "my houseplants watered while I am away", "one song stuck in my head gone")
    for k, wish in zip((2, 3, 4, 5, 6), extra_wishes):
        d["uses"].append(dict(d["uses"][k], wish=wish, does="he uses the power again", result="it happens at once and is seen"))


def _first_late(d):
    d["uses"][0]["scene"] = 3
    d["uses"][1]["scene"] = 4


def _places(d):
    for u in d["uses"]:
        u["place"] = "kitchen"


def _crowd_share(d):
    d["uses"][2]["seen_by"] = "few"
    d["uses"][5]["seen_by"] = "few"


def _one_alone(d):
    d["uses"][1]["seen_by"] = "one"
    d["uses"][3]["seen_by"] = "one"


def _last_third(d):
    d["uses"][6]["seen_by"] = "crowd"


def _alike(d):
    d["uses"][7]["wish"] = d["uses"][0]["wish"]


def _gap(d):
    d["uses"][2]["scene"] = 6


CASES = [
    ("fewer than 6", _fewer, "uses"),
    ("more than 12", _more, "uses"),
    ("first use later than scene 2", _first_late, "first use"),
    ("fewer than 4 places", _places, "places"),
    ("fewer than half seen by a crowd or the city", _crowd_share, "crowd or the city"),
    ("more than 2 seen by one alone", _one_alone, "one person alone"),
    ("no last-third use as big as the first third's most seen", _last_third, "last third"),
    ("two wishes alike", _alike, "alike"),
    ("more than 2 scenes in a row without a use", _gap, "no use"),
]


@pytest.mark.parametrize("spoil, word", [(c[1], c[2]) for c in CASES], ids=[c[0] for c in CASES])
def test_each_uses_fault_alone_gives_exactly_its_one_sentence(spoil, word):
    d = good()
    spoil(d)
    got = CW.uses_faults(d)
    assert len(got) == 1 and word in got[0], got
    with pytest.raises(ValueError) as e:
        CW.read_spine(copy.deepcopy(d), strict=True)
    assert got[0] in str(e.value)


@pytest.mark.parametrize("spoil, word", [
    (lambda d: d["uses"][3].update(wish=""), "wish"),
    (lambda d: d["uses"][5].update(does=""), "does"),
    (lambda d: d["uses"][5].update(result=""), "result"),
    (lambda d: d["uses"][4].update(scene=99), "scene"),
])
def test_a_use_without_wish_does_result_or_its_scene_is_exactly_one_fault(spoil, word):
    d = good()
    spoil(d)
    got = CW.uses_faults(d)
    assert len(got) == 1 and word in got[0], got


def test_an_old_spine_without_uses_is_read_leniently_and_refused_when_strict():
    d = good()
    d.pop("uses")
    assert CW.read_spine(copy.deepcopy(d))["rule"]
    assert CW.uses_faults(d) and "uses" in CW.uses_faults(d)[0]
    assert "the spine lacks uses" in CW.soft_faults(d)
    with pytest.raises(ValueError, match="uses"):
        CW.read_spine(copy.deepcopy(d), strict=True)


def test_the_spine_text_names_every_key_of_a_use():
    for k in ("uses", "wish", "does", "result", "scene", "place", "seen_by"):
        assert f'"{k}"' in CW.SPINE, k
    assert "one|few|crowd|city" in CW.SPINE and "at most 12 words" in CW.SPINE
    assert "wish the viewer has had" in CW.SPINE and "within five seconds" in CW.SPINE
    assert "bigger than the last" in CW.SPINE and "before more people" in CW.SPINE and "the first by second 5" in CW.SPINE
    assert "a phone call could settle" in CW.SPINE and "A use, made up:" in CW.SPINE


def test_the_laws_third_point_says_wish():
    pt = {int(l.split(".")[0]): l for l in SS._file("LONG_LAW.md").split("THE ARC AND THE ENDS", 1)[1].splitlines() if l[:1].isdigit()}
    assert "wish" in pt[3] and "NEW USE" in pt[3] and "phone call" in pt[3]


def test_the_second_try_hears_every_fault_and_no_fault_quotes_the_story():
    d = good(); _places(d); _crowd_share(d); _alike(d); F = CW.uses_faults(d); asked = []; assert len(F) == 3
    assert not any(u["wish"] in f for u in d["uses"] for f in F), "a fault can reach the public log"

    class Purse:
        ep = "B1"
        def call(self, guarded, step, system, prompt, role): asked.append(prompt); return json.dumps(d)
    with pytest.raises(CW.Held) as e: CW.ask_read(Purse(), None, "spine", "S", "P", lambda x: CW.read_spine(x, strict=True))
    assert len(asked) == 2 and all(f in asked[1] for f in F) and len(str(e.value)) < 300
    asked.clear(); out = CW.ask_read(Purse(), None, "spine", "S", "P", lambda x: CW.read_spine(x, strict=True, counted=False))
    assert len(asked) == 1 and out["count_notes"] == F      # RULES 41: the spine step's own road: the plot is not bought anew, its one mend hears every count
