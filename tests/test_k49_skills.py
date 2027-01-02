"""K49 (31 Dec 2026): each writer gets the lines of his kind, the director the crafts, a being looks like its name, and the first picture is asked alone. Offline, made-up stories only."""
import os
import pytest
from whatifs import comicwrite as CW, telling as TL, tellkind as TK
from tests.test_telling_29dec import Ask, purse
from tests.test_tellkind_30dec import KINDS

IDEA = {"title": "What If You Kept The Last Key", "wish": "to open every door"}
SPINE = {"rule": "the key opens one door a day", "people": [{"name": "Oren", "want": "his sister back"}, {"name": "Warden", "want": "the key"}], "scenes": [{"what": "Oren opens the wall of the city."}, {"what": "The Warden closes the sea."}]}


@pytest.fixture(autouse=True)
def _on(setting):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "PAINT_FLOW_ON"): setting(k, "TRUE")


def _teller(tmp_path, kind, spine=None, n=0):
    said = {"tell_kind": kind} if kind else {}; ask = Ask(telling={"telling": " ".join(["He walks on and she laughs at him."] * (TL.shortest_words() // 7 + 4))}); idea = dict(IDEA, power=kind in ("POWER", "WISH"), **said)
    TL.tell(idea, dict(spine, **said) if spine else {}, purse(), ask, CW.Book(f"T{kind}{n}", str(tmp_path / f"{kind}{n}"))); return ask.log[0]


def _own(kind, *words): return [TK.line({"tell_kind": kind}, w) for w in words if TK.line({"tell_kind": kind}, w)]


@pytest.mark.parametrize("kind", KINDS)
def test_the_teller_with_a_plot_reads_how_his_kind_is_told_once_and_no_other_kind(tmp_path, kind):
    got = _teller(tmp_path, kind, SPINE); text = got["system"] + got["prompt"]; mine = _own(kind, "TOLD BY", "FEELS", "TRUE TO THE REAL THING", "SCENES")
    assert len(mine) >= 3 and all(text.count(x) == 1 for x in mine) and "LIGHT:" not in text and "SOUND:" not in text and '"kind"' not in text
    assert not [k for k in KINDS if k != kind and any(x in text for x in _own(k, "TOLD BY", "FEELS"))]
    assert len(TK.told_lines({"tell_kind": kind})) <= 0.12 * (len(text) - len(TK.told_lines({"tell_kind": kind})))


def test_the_teller_from_the_bare_idea_reads_his_own_kind_alone_where_it_is_known_and_all_where_it_is_not(tmp_path):
    known, open_ = _teller(tmp_path, "ESCAPE", n=1)["system"], _teller(tmp_path, "", n=2)["system"]
    assert all(known.count(x) == 1 for x in _own("ESCAPE", "TOLD BY", "FEELS", "SCENES")) and _own("LOVE", "FEELS")[0] not in known and '"kind"' not in known and "WHAT THE STRONG ONES SHARE" in known
    assert "1. SIZE." not in known and all(_own(k, "TOLD BY")[0] in open_ for k in KINDS) and '"kind"' in open_ and len(known) < len(open_)


@pytest.mark.parametrize("kind", KINDS)
def test_the_plot_writer_reads_the_lines_of_his_kind_once(kind):
    text = CW._plot_system(CW.SPINE, power=kind in ("POWER", "WISH"), film={"tell_kind": kind}); assert all(text.count(x) == 1 for x in _own(kind, "TOLD BY", "FEELS", "TRUE TO THE REAL THING", "SCENES")) and text.count("HOLD: ") == 1
    assert ("THE LAW OF A POWER FILM" in text) is (kind == "POWER") and ("where a law above says otherwise" in text) is (kind == "WISH")
    mend = CW._plot_system(CW.PLOT_MEND, power=kind in ("POWER", "WISH"), film={"tell_kind": kind}); assert all(x in mend for x in _own(kind, "FEELS", "TRUE TO THE REAL THING")) and _own(kind, "SCENES")[0] not in mend


def test_the_strong_one_stands_before_somebody_weaker_and_the_danger_is_real(tmp_path):
    for text in (_teller(tmp_path, "POWER", SPINE, 3)["system"], CW._plot_system(CW.SPINE, power=True, film={"tell_kind": "POWER"})): assert text.count("in front of somebody weaker") == 1
    assert "what cold, thirst, height or pressure does to a body" in _teller(tmp_path, "DANGER", SPINE, 4)["system"]


def test_a_film_without_a_kind_is_ordered_as_before(tmp_path):
    assert TK.told_lines({}) == "" and TK.plot_lines({}) == "" and "THIS KIND" not in _teller(tmp_path, "", SPINE, 5)["system"]


# ------------------------------------------------------------------ F3, F4: the one who plans every scene of a flowing film has the crafts in his order
def test_the_directors_order_carries_the_crafts_once_and_has_not_swollen():
    from whatifs import flowplan as FP
    said = FP.asked(); assert said.isascii() and len(said) <= 4900
    for craft in ("the strongest is the quietest", "a short pull the other way", "a little too far", "what is heavy starts slowly", "Light changes on the deed", "Close when an eye or a hand decides", "wide when the size is the news", "many never move as one", "eyes lead, head follows, hands last", "what is struck gives way at once"): assert said.count(craft) == 1, craft
    assert FP.VIEW in said and FP.FIGHT in said      # what direct and of_order put their own words for


def test_a_being_is_what_its_name_promises_for_the_director_and_in_the_early_look():
    from whatifs import earlylook as EL, flowplan as FP
    people = next(l for l in FP.ORDER.splitlines() if l.startswith("PEOPLE.")); assert "god, king, monster, legend or machine of wonder" in people and "what its name promises" in people and "what its name promises" in EL.ASK


# ------------------------------------------------------------------ F5: the first picture alone
def test_a_first_picture_that_makes_nobody_ask_is_weak_and_is_painted_again():
    from whatifs import earlylook as EL
    assert "picture 1 alone: what do you ask yourself? If nothing, it is weak." in EL.ASK and len(EL.ASK) <= 622 * 1.12 + 92 and "the face that matters is too small to read on a phone; too dark to read on a phone" in EL.ASK      # order 10.4 of 1 Jan 2027: two faults more
    row = {"n": 3, "why": "small", "shows": "the whole wall falls"}; by = {1: 0, 2: 1, 3: 2}
    weak, strong = EL.read({"asks": "", "weak": [row], "strongest": 2}, by); assert [x["n"] for x in weak] == [1, 3] and weak[0]["shows"] == EL.FIRST_SHOWS and strong == 2
    assert [x["n"] for x in EL.read({"asks": "Why does the sea stand up?", "weak": [row]}, by)[0]] == [3] and [x["n"] for x in EL.read({"weak": [row]}, by)[0]] == [3]      # an answer that does not say it changes nothing
    own = {"n": 1, "why": "dull", "shows": "the sea stands"}; assert EL.read({"asks": "Nothing.", "weak": [row, own]}, by)[0] == [row, own]      # his own words for it stand
    assert len(EL.read({"asks": "", "weak": [{"n": n} for n in range(2, 9)]}, {n: n for n in range(1, 9)})[0]) == EL.WEAK_MOST


# ------------------------------------------------------------------ F6: one look, everywhere
def test_every_sheet_and_every_proof_shows_the_one_look_and_the_old_pictures_are_gone(setting):
    from whatifs import freemotion as FM, paintbuy as PB
    setting("PAINT_STYLE_PICTURE_ON", "TRUE")
    for sheet in ({"flow": "wide", "kind": "place"}, {"kind": "place"}, {"kind": "place", "moment": True}, {"kind": "figure"}, {"kind": "faces"}, {}): assert os.path.basename(PB.style_picture(sheet)) == "flow.jpg"
    assert {n for n, _w in FM.PROOF_STILLS} == {"data/story/style/flow_until_2jan_0930.jpg"} and not {"people.jpg", "place.jpg"} & set(os.listdir(PB.STYLE_DIR))


def test_a_kind_that_stands_only_with_the_plot_is_the_films_kind(tmp_path):
    ask = Ask(telling={"telling": " ".join(["He walks on and she laughs at him."] * (TL.shortest_words() // 7 + 4))}); book = CW.Book("TK", str(tmp_path / "TK")); TL.tell(dict(IDEA), dict(SPINE, tell_kind="ESCAPE"), purse(), ask, book)
    assert TL.kind_of(IDEA, book, purse()) == "ESCAPE" and "he loves a plan" in ask.log[1]["system"]
