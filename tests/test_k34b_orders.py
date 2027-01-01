"""K34b (31 Dec 2026): the eight rulings on what K34 found and left. Offline: the orders are read, nobody is asked."""
import json

import pytest

from whatifs import comicidea as CI, comicwrite as CW, flowplan as FP, loudcover as LC, telling as TL, tellkind as TK, worlds as W

STAKES = "What is at stake is somebody we can see and would miss, not a contract or a number, and only the hero can save them"


@pytest.fixture(autouse=True)
def painted(setting):
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "WORLDS_ON", "POWER_LAW_ON", "CLICK_KEPT_ON"): setting(k, "TRUE")


# 1 ------------------------------------------------------------------ this power only for an idea that has one
def _judged(ideas):
    heard = []
    def ask(role, prompt, system="", **kw): heard.append((system, prompt)); return {"ideas": []}
    CI.judge(ideas, ask)
    return heard[0]


def test_only_this_power_is_said_only_of_an_idea_that_has_a_power():
    idea = {"title": "What If You Had It", "wish": "to have it", "pitch": "x", "form": "power"}
    system, prompt = _judged([dict(idea, power=False)])
    assert STAKES in system and "THIS power" not in system and "[power]" not in prompt
    system, prompt = _judged([dict(idea, power=True), dict(idea, title="What If You Lost It", power=False)])
    assert STAKES in system and "marked [power], only THIS power can" in system
    lines = prompt.split("\n"); assert lines[1].endswith("[power]") and "[power]" not in lines[2]
    assert STAKES.replace("the hero", 'the hero (if "power": true, only THIS power)') in CI._idea_system()


# 2 ------------------------------------------------------------------ a new kind can exist
BLOCK = {"secret": "I never said goodbye", "feelings": "joy, and knowing it ends", "contrast": "a full chair and an empty one",
         "picture": "two glasses, one man", "peak": "the last message", "turn": "he came to say it first", "hold": "each message gives one thing back and takes one hour"}
NEW = {"title": "What If You Had One Night", "wish": "to say goodbye", "tell_kind": "Farewell", "kind_block": BLOCK}


def test_the_idea_order_offers_a_name_of_its_own_with_its_block():
    s = CI._idea_system()
    assert '"kind_block"' in s and "Only where none of them fits" in s
    for k in BLOCK: assert f'"{k}"' in TK.choose(), k


def test_a_new_kind_stands_and_its_block_goes_where_a_kinds_block_goes():
    assert TK.of(NEW) == "FAREWELL"
    for said in (TK.hook(NEW), TK.note(NEW)):
        assert "FAREWELL" in said and "ONE PICTURE: two glasses, one man" in said and "\nOTHER:" not in said
    assert TK.ANY in TK.note(NEW) and TK.line(NEW, "FEELS") == BLOCK["feelings"]
    assert "FAREWELL" in TK.asked(NEW) and "HOLD: each message" in TK.plot_lines(NEW)
    assert not TK.takes_power_law(NEW) and not TK.forceful(NEW)


def test_one_of_the_thirteen_where_one_fits_and_half_a_block_is_no_kind():
    assert TK.of(dict(NEW, tell_kind="LOVE")) == "LOVE" and "two glasses" not in TK.hook(dict(NEW, tell_kind="LOVE"))
    assert TK.of(dict(NEW, tell_kind="HOMECOMING", kind_block={"secret": "x"})) == ""
    assert TK.of(dict(NEW, tell_kind="HOMECOMING", kind_block=None)) == ""


def test_a_filed_new_kind_is_known_to_a_later_job():
    CI.file_ideas([dict(NEW, tell_kind="FAREWELL", title="What If You Had One Night Left", engine="rule", palette="night", opening="thing", ending="gift")])
    TK._OWN.clear(); TK._SOUGHT.clear()
    paper = {"tell_kind": "FAREWELL"}      # a paper holds the name alone
    assert TK.of(paper) == "FAREWELL" and "two glasses" in TK.note(paper)
    assert TK.name("banana") == ""


def test_screen_keeps_the_new_kind_and_its_block():
    d = {"title": "What If Your Friend Came Back to Your Door for One Night", "wish": "to say goodbye to him", "engine": "rule", "palette": "night",
         "opening": "thing", "ending": "gift", "world": "monster", "form": "limit", "rule": "one night", "catch": "you forget him", "stakes": "him",
         "tell_kind": "Farewell", "kind_block": BLOCK}
    stand, out = CI.screen([d])
    got = (stand or [x for x, _w in []])
    assert got and got[0]["tell_kind"] == "FAREWELL" and got[0]["kind_block"]["picture"] == "two glasses, one man", out


def test_a_new_kind_gets_no_power_cover():
    film = {"title": "T", "lines": [{"say": "a b", "seen": "c"}], "paper": dict(NEW, people=[{"name": "Ann", "looks": "a green coat"}])}
    text = LC.order({"situation": "s", "hero": "h", "others": "o", "place": "p", "word": "", "from_line": 0}, film)
    assert "RIGHT, enormous" not in text and "the gold of the power itself" not in text and "two glasses, one man" not in text.split("THE SITUATION:")[0]


# 3 ------------------------------------------------------------------ grown-ups at work, never a school
def test_the_school_card_is_grown_ups_at_work():
    card = W.card_text("school")
    assert "grown-ups at work, never a school" in card
    for gone in ("teacher", "exam", "a good mark", "school and work"): assert gone not in card, gone


# 4 ------------------------------------------------------------------ the cover
def _lines(n=14):
    return [{"say": f"Still something happened because Marek kicked door number {i} and stayed there", "seen": f"sight {i}"} for i in range(n)]


def _cover_ideas(monkeypatch, lines_of_ideas):
    from whatifs import models as M
    asked = []
    idea = lambda i: {"situation": f"s{i}", "hero": "h", "others": "o", "place": "p", "said": "", "from_line": i}
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **kw: asked.append(prompt) or {"ideas": [idea(i) for i in lines_of_ideas]})
    got = LC.ideas({"id": "x"}, {"title": "Title One", "lines": _lines(), "paper": {"people": [{"name": "Marek"}]}})
    return asked[0], [x["from_line"] for x in got]


def test_the_writers_strongest_stays_first_within_thirty_seconds(monkeypatch):
    prompt, order = _cover_ideas(monkeypatch, [5, 0, 2])      # about 23 s, 0 s, 9 s: all inside 30
    assert order == [5, 0, 2]
    assert _cover_ideas(monkeypatch, [12, 5, 0])[1] == [12, 5, 0]      # K61: the strongest may be of any line and stays first; one of the first seconds is beside it
    assert "h. the first idea is your strongest" in prompt and "starts by second 10" not in prompt


def test_the_word_list_has_names_first_no_filler_and_no_cut(monkeypatch):
    prompt, _ = _cover_ideas(monkeypatch, [0])
    said = prompt.split('A "word" is one said by second 30: ')[1].split(".\n")[0].split(", ")
    assert said[0] == "MAREK" and "KICKED" in said and "DOOR" in said
    for filler in ("STILL", "SOMETHING", "BECAUSE", "THERE"): assert filler not in said, filler
    assert "STAYED" in said      # the last word of a line is not cut off


def test_no_look_is_never_a_name_twice_and_habit_and_want_are_no_looks(monkeypatch):
    q = {"name": "Ann", "habit": "bites her nail", "want": "the bar", "voice": "SHE"}
    assert LC._look_of(q) == ""
    prompt, _ = _cover_ideas(monkeypatch, [0])
    assert "Marek: Marek" not in prompt and "hero: hero" not in prompt
    text = LC.order({"situation": "s", "hero": "h", "others": "o", "place": "p", "word": "", "from_line": 0}, {"title": "T", "paper": {"people": [{"name": "hero", "habit": "hums", "want": "rest"}]}})
    assert "film picture: the hero." in text and "hums" not in text


def test_the_engine_word_never_goes_into_the_story_line():
    script = {"paper": {"rule": "one rule"}, "plan": {"wish": "to have it", "engine": "trade"}, "lines": []}
    assert LC._power_and_price({}, script) == "one rule; to have it"


# 5 ------------------------------------------------------------------ the half sentence
def test_point_three_of_a_power_films_law_is_a_whole_sentence():
    line = next(x for x in CW.law_for(True).split("\n") if x.startswith("3. "))
    assert line[3].isupper() and "nothing a phone call could settle" in line


# 6 ------------------------------------------------------------------ the director: the kind's own way wins
def test_the_directors_general_lines_give_way_to_the_kind():
    order = FP.asked()
    uncanny = FP.of_order(order, TK.note({"tell_kind": "UNCANNY"}))
    for gone in ("Nobody only stands, waits or looks.", "never a bare room", "something large and clear"): assert gone not in uncanny, gone
    assert "Nobody only stands" not in order      # since 2 Jan 2027 in no kind: people may stand, wait and look
    for kind in ("UNCANNY", "LOVE", "MYSTERY"): assert "the kind's way wins" in FP.of_order(order, TK.note({"tell_kind": kind})), kind
    assert "something large and clear" in FP.of_order(order, TK.note({"tell_kind": "POWER"})) and FP.of_order(order, "") == order
    assert "before a turn" in order and "nobody from behind" in order


# 7 ------------------------------------------------------------------ how a story begins
def test_the_telling_law_shows_the_hero_by_his_deed_and_no_two_begin_alike():
    law = TL.law()
    assert 'the first "I" says who that is' not in law and "known by what he does there" in law and "no two stories begin alike" in law
    for text in (law, TL.TELL): assert "I'm the man who" in text and "I'm a man who" in text


# 8 ------------------------------------------------------------------ "Mr." and "died"
def test_a_title_before_a_name_ends_no_sentence():
    assert TL._sentences("Then Mr. Kroll left. He ran to Dr. Weil! Was it St. Ives? No. He sat.") == [
        "Then Mr. Kroll left.", "He ran to Dr. Weil!", "Was it St. Ives?", "No.", "He sat."]


@pytest.mark.parametrize("wish", ["what if my best friend who died texted me back for one night",
                                  "what if the dead came back for one evening", "what if you could miss him and ring him up"])
def test_a_wish_about_a_loss_is_kept(wish):
    assert CI.wish_from_comment(wish) == wish


@pytest.mark.parametrize("wish", ["what if you could kill your boss for free", "what if I had cancer and it gave me powers"])
def test_a_wish_about_harm_or_illness_is_still_not_kept(wish):
    assert CI.wish_from_comment(wish) == ""
