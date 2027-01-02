"""K33 b: a thumbnail order says what each person it shows wears in the scene it shows, and a film without "wears" is ordered byte for byte as before part O. See docs/CURRENT/SYSTEM.md."""
import copy, hashlib, re
from whatifs import flowplan as FP, loudcover as LC

FIRST = "a tan coat, a yellow life jacket, grey trousers, black boots"
AFTER = "a yellow life jacket, a white shirt, grey trousers, black boots"
SOAKED = "a soaked red coat, long trousers, all of it closed"
PEOPLE = [{"name": "Bo", "called": "the man in the tan coat", "look": "tall, warm peach skin", "clothes": FIRST},
          {"name": "Ina", "called": "the small girl", "look": "six years old", "child": True, "clothes": "a red coat, long trousers, all of it closed"}]
PAPER = [{"name": "Bo", "look": "tall, warm peach skin", "clothes": "a tan coat"}, {"name": "Ina", "look": "a small girl in a red coat"}]
IDEA = {"situation": "Bo holds the rope while Ina watches", "hero": "jaw set, eyes on us", "others": "Ina, small and afraid, beside the black wave", "place": "the deck at night", "word": "hold"}


def film(wears=None, lines=((1,), (2,), (3,), (4,)), kind=""):
    """A flowing film of four lines; wears = {scene number: what the director said changes there}."""
    scenes = [{"n": k, "lines": list(of), "t0": k - 1.0, "t1": float(k), "secs": 6.0, "place": "the deck of a ship at night in a storm", "who": ["Bo", "Ina"], "view": "from the front",
               "first": "Bo stands large on the left and Ina small on the right, both braced against the wind.", "goes": [{"on": "", "at": 0.0, "does": "the man in the tan coat hauls the rope hand over hand with all his weight."}], "hits": []}
              for k, of in enumerate(lines, 1)]
    for n, w in (wears or {}).items(): scenes[n - 1]["wears"] = w
    if wears: FP.dress(scenes, PEOPLE)
    return {"title": "What If the Sea Wanted One Coat", "paper": {"people": copy.deepcopy(PAPER), **({"tell_kind": kind} if kind else {})},
            "lines": [{"who": "Bo", "say": f"words {k}", "seen": f"Bo does deed {k}"} for k in range(1, 5)], "painted": {"flow": {"people": copy.deepcopy(PEOPLE), "scenes": scenes}}}


def said(name, outfit): return f"{name} now wears {outfit}, no longer what the people's picture shows"


def order(script, line, **idea):
    return LC.order(dict(IDEA, **({"from_line": line} if line is not None else {}), **idea), script)


def test_the_thumbnail_wears_what_is_worn_in_the_scene_of_its_moment():
    script = film({3: {"Bo": AFTER}, 4: {"Ina": SOAKED}})
    before, at, later = (order(script, i) for i in (1, 2, 3))
    assert "now wears" not in before and "a tan coat" in before
    assert said("Bo (the hero)", AFTER) in at and "Ina now wears" not in at and "tan coat" not in at      # the paper's old coat is not ordered beside the new clothes
    assert said("Bo (the hero)", AFTER) in later and said("Ina", SOAKED) in later      # carried on, and each of those it shows


def test_only_whom_the_picture_shows_and_a_love_picture_shows_its_two():
    script = film({3: {"Bo": AFTER, "Ina": SOAKED}})
    assert "Ina now wears" not in order(script, 3, others="a black wave as high as a tower", situation="Bo holds the rope")
    love = film({3: {"Bo": AFTER, "Ina": SOAKED}}, kind="LOVE")
    two = order(love, 3, others="her eyes on his hand", situation="the rope between them")
    assert said("Bo (the hero)", AFTER) in two and said("Ina", SOAKED) in two
    alone = order(love, 3, alone=True)
    assert said("Bo (the hero)", AFTER) in alone and "Ina now wears" not in alone


def test_a_long_line_takes_its_last_scene_and_no_scene_claims_nothing():
    script = film({3: {"Bo": AFTER}}, lines=((1,), (2,), (2,), (3, 4)))
    assert said("Bo (the hero)", AFTER) in order(script, 1) and "now wears" not in order(script, 0)
    for nowhere in (None, 9):
        assert order(script, nowhere) == order(film(lines=((1,), (2,), (2,), (3, 4))), nowhere)


def test_without_wears_every_byte_is_as_before_part_o_but_for_at_first():
    """The three sums were made by the code at f34b76d~1 from this same film (part O then added "at first" to two sheet sentences)."""
    script = film(); flow = script["painted"]["flow"]; sum_ = lambda *texts: hashlib.sha256("\x00".join(texts).encode()).hexdigest()
    sheets = FP.scene_sheets(flow["scenes"], flow["people"]) + FP.scene_sheets(flow["scenes"], flow["people"], tall=True) + FP.cast_sheets(flow["people"])
    orders = [FP.order(s).replace("Wears at first ", "Wears ") for s in sheets]
    clips = [FP.words(s) for s in FP.shots(flow, {FP.field(n): {"pic": "a.png"} for n in range(1, 5)})]
    was = re.sub(r"strong painted light[^.]*?along every edge", "hot magenta neon from one side and electric cyan from the other along every edge", order(script, 2))      # K34c: the glow took the kind's colour; nothing else moved
    was = was.replace("clear black ink outline, rich painted light and depth,", "black ink outline, flat colour,")      # 31 Dec 2026: the thumbnail is ordered in the film's own painted look; nothing else moved
    was = was.replace("deep COLOURED background, never black: even its darkest part shows its colour.", "dark rich background so that everything lit pops.")      # 1 Jan 2027: what is still read at 168 pixels; the rest as it was
    was = re.sub(r" Each black eye is a quarter[^;]*; the hero's one garment is ONE clear, lit colour, brighter than the background\.", "", was).replace("RIGHT, enormous: ", "RIGHT, enormous, filling the rest of the picture up to the top edge: ").replace("RIGHT, enormous, with one calm empty stretch of sky behind the words: ", "RIGHT, enormous, filling the rest of the picture up to the top edge: ")
    was = re.sub(r" AT MOST THREE THINGS are sharp:.*?no flying drops\.", "", was)      # 1 Jan 2027: a cover keeps three things sharp; the rest as it was
    second = r" in each person's first picture; the exception is field [^,]*, somebody a second time, half from the side"      # and the people's page no longer says front and half from the side of one field, nor forbids a sleepy face
    orders = [o.replace("Exactly 2 people in this picture. ", "") for o in orders]      # K86: each field says how many are in it; the rest as it was
    orders = [re.sub(second, "", o).replace("nobody looks bored or empty", "nobody looks bored, sleepy or empty").replace("no logo, no drawn movement lines.", "no logo.") for o in orders]      # 1 Jan 2027: our own movement moves the sheets, so no line of movement is drawn into them
    assert sum_(was) == "92afb4f65cc620c7581dd11eb5a557218ebb58568e7999adb2e51458d2933e19"      # pinned anew on 2 Jan 2027: the one inked look (tellkind.PERSON, its words tested that morning) stands in every order
    assert sum_(*orders) == "70d5b2f6cf69ce0b4bdb82c061efffb2b5054ecf9357cf1004f35bffc11ff29a"
    assert sum_(*clips) == "1399fce85ec272b1898083557393900bc7f02b97d17c6059b3e4661742d6cfa6"      # 2 Jan 2027: "the same face" where a smooth round head stood
