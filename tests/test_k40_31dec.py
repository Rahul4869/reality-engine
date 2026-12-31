"""31 Dec 2026 (K40): two more titles for YouTube's own test, our best films beside our worst, the dare of a told film, and words that sound like a machine in a told story.
Offline: fake asks, a fake seller, a voice of tones; every story, name and title here is made up."""
import datetime as dt, json, os, re, types

import pytest

from tests.test_paintfilm_28dec import NOW, clean_paint, lines9, road, script_of, seed      # noqa: F401 (the fixtures of the whole painted road)
from whatifs import clickrules as CK, comicfilm as CF, comicidea as CI, comicwrite as CW, core, lifetime as LIFE, longlearn as LL, storyshort as SS, telling as TL

D = dt.timedelta(days=1)
T1, T2 = "What If You Had To Pay A Night For Every Wish", "What If Your Sister Kept The Only Key To The Sun"


@pytest.fixture(autouse=True)
def _quiet_owner(monkeypatch):
    from whatifs import notify as NT, publish as PUB
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)


def _painted_told(setting):
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "WORLDS_ON"): setting(k, "TRUE")


# ------------------------------------------------------------------ 1. three titles
class Titles:
    def __init__(self, *titles): self.calls, self.titles = [], list(titles)
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.calls.append({"role": role, "prompt": prompt, "system": system, "step": step, "max_tokens": max_tokens})
        return {"titles": self.titles}


def test_two_more_titles_pass_the_rules_and_say_no_word_of_the_covers(setting):
    main = "What If You Could Light A Lantern By Asking"
    ask = Titles("What If You Owned The Harbour",                 # says a cover's word
                 "The Lantern Bill",                              # no 'What If', no YOU
                 main,                                            # the film's own title again
                 T1, T1, T2)
    got = CI.more_titles(main, "You ask, and the lantern lights. The harbour pays.", "HARBOUR not again", ask, bill="a year of sleep", episode="SF1")
    assert got == [T1, T2]
    call = ask.calls[0]
    assert len(ask.calls) == 1 and call["role"] == CI.IDEA_ROLE and call["step"] == "more_titles" and call["max_tokens"] <= 700
    assert "harbour" in call["prompt"].lower() and "a year of sleep" in call["prompt"] and "You ask, and the lantern lights." in call["prompt"] and main in call["prompt"]
    assert all(CK.title_faults(t, words="HARBOUR not again") == [] for t in got)


def test_the_title_call_is_the_title_craft_for_the_grown_up_viewer(setting):
    _painted_told(setting)
    from whatifs import tellkind as TK
    ask = Titles(T1, T2); CI.more_titles("What If You Could Light A Lantern", "story", "", ask)
    assert TK.GROWN_UP["title"] in ask.calls[0]["system"]


def test_a_broken_title_call_gives_no_title(setting):
    def ask(*a, **k): raise RuntimeError("no answer")
    assert CI.more_titles("What If You Flew", "story", "", ask) == []
    assert CI.more_titles("What If You Flew", "story", "", Titles()) == []
    assert CI.more_titles("What If You Flew", "story", "", lambda *a, **k: ["not", "a", "dict"]) == []


def _paper(fid="SCTITLE", **kw):
    p = dict({"id": fid, "title": "What If You Could Light A Lantern By Asking", "flags": {}, "seconds": 500.0}, **kw); CF._keep(p, NOW); return p


def test_the_titles_are_asked_once_a_film_and_never_paid_twice(setting, monkeypatch, tmp_path):
    ask = Titles(T1, T2); monkeypatch.setattr(CW, "_door", ask)
    script = {"drawer": "stage", "painted": {}, "lines": [{"say": "You ask, and the lantern lights."}], "paper": {"bill": "a year of sleep"}}
    p = _paper()
    assert CF._more_titles(p, script, str(tmp_path)) == [T1, T2] and CF._more_titles(p, script, str(tmp_path)) == [T1, T2] and len(ask.calls) == 1
    killed = _paper("SCKILLED", titles_asked=True)      # a job was killed inside the call
    assert CF._more_titles(killed, script, str(tmp_path)) == [] and len(ask.calls) == 1


def test_a_film_with_no_money_left_goes_on_with_its_one_title(setting, monkeypatch, tmp_path):
    ask = Titles(T1, T2); monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(CF, "_fits", lambda p, need, after: False)
    p = _paper("SCPOOR")
    assert CF._more_titles(p, {"painted": {}, "lines": []}, str(tmp_path)) == [] and ask.calls == [] and "two more titles" in p["left_out"]
    setting("MORE_TITLES_ON", "FALSE"); monkeypatch.setattr(CF, "_fits", lambda p, need, after: True)
    assert CF._more_titles(_paper("SCOFF"), {"painted": {}, "lines": []}, str(tmp_path)) == [] and ask.calls == []


def test_the_cover_words_are_those_of_the_chosen_loud_pictures(setting, tmp_path):
    p = _paper("SCWORDS", loud_ideas=[{"word": "NOT YET", "bubble": "pay me"}, {"word": "unused"}, {"sign": "CLOSED"}])
    CK.note("SCWORDS", loud_chosen=[1, 3])
    said = CF._cover_said(p, {"lines": []}, str(tmp_path)).lower()
    assert "not yet" in said and "pay me" in said and "closed" in said and "unused" not in said and "lantern" not in said
    CK.note("SCWORDS", loud_chosen=[1])      # one loud picture only: the other cover is a still with code's words on it
    assert "lantern" in CF._cover_said(p, {"lines": []}, str(tmp_path)).lower() or "light" in CF._cover_said(p, {"lines": []}, str(tmp_path)).lower()


def test_both_reminders_hold_the_two_titles_and_no_public_title_changes(setting, monkeypatch):
    from whatifs import hdgate as HD, notify as NT, publish as PUB
    core.store().append("Specials", [{"ts": core.iso(NOW - D), "id": "SFCARD", "kind": "setfilm", "format": "comic", "title": "What If You Could Light A Lantern", "status": "POSTED", "yt_id": "yt_card"}])
    CK.note("SFCARD", more_titles=[T1, T2])
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"privacy": "public"}); monkeypatch.setattr(PUB, "yt_status", lambda vid: "public"); monkeypatch.setattr(PUB, "yt_playlist", lambda *a, **k: True)
    monkeypatch.setattr(CK, "_both_covers", lambda fid: True); monkeypatch.setattr(CK, "_thumb_links", lambda fid: ["https://drive.example/a", "https://drive.example/b"])
    HD.film_cards(NOW)
    card = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "end_screen")
    assert f"\n{T1}\n{T2}\n" in card["text"] and CK.TITLES_HEAD in card["text"] and "drive.example/a" in card["text"]
    CK._test_card("SFREM", "yt_rem", NOW)
    assert not any(r.get("episode_id") == "SFREM" and T1 in r.get("text", "") for r in core.store().rows("Owner_Actions"))      # no titles on record: the card is as before
    CK.note("SFREM", more_titles=[T1, T2]); core.store().replace("Owner_Actions", [])
    CK._test_card("SFREM", "yt_rem", NOW)
    test = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ab_ready")
    assert f"\n{T1}\n{T2}\n" in test["text"] and NT.long_card(test) and T2 in NT.phone(test)
    assert [r["title"] for r in core.store().rows("Specials") if r["id"] == "SFCARD"] == ["What If You Could Light A Lantern"]


# ------------------------------------------------------------------ 2. our best against our worst
def _own(fid, views, title, first, left=None, sources=None, age=20 * D, now=None, fmt="comic"):
    now = now or core.now_utc()
    stranger = json.dumps({"curve": {"7": {"s": left, "lost": 30}}}) if left is not None else ""
    core.store().append("Specials", [{"ts": core.iso(now - age), "id": fid, "kind": "setfilm", "format": fmt, "title": title, "status": "POSTED", "yt_id": "yt_" + fid, "hook": first, "stranger": stranger, "sec": 500}])
    core.store().append(LIFE.TAB, [{"yt_id": "yt_" + fid, "video_key": fid, "kind": "long", "published": core.iso(now - age), "marks": json.dumps({"7": [7.0, views]}), "days": "[]", "covered": 8,
                                    "sources": json.dumps(sources or {"RELATED_VIDEO": [[0, views, views]]})}])


SIX = (("SFA", 9000, "What If You Were Born In A Glass Town", "You wake and the town is glass.", 300),
       ("SFB", 8000, "What If You Were Raised By The Tide", "You hear the tide say your name.", 280),
       ("SFC", 4000, "What If You Sold Your Shadow To The Old Ferry Man", "The ferry man counts your coins twice before he speaks.", 200),
       ("SFD", 3500, "What If You Could Read The Rain On Every Window", "The rain writes on the window of the school.", 190),
       ("SFE", 1200, "What If You Suddenly Found A Very Large Bag Of Old Coins", "It was an ordinary day in the middle of the week when something odd happened.", 90),
       ("SFF", 1000, "What If You Suddenly Won A House That Nobody Wanted To Buy", "There are many houses in the world and this one is about to be yours.", 100))


def _six(n=6, **kw):
    for fid, views, title, first, left in SIX[:n]: _own(fid, views, title, first, left, **kw)


def test_under_three_long_films_nothing_is_said(setting):
    _six(2)
    assert LL.ends_line("idea") == "" and LL.ends_line("story") == ""      # K40b: from three films of 300 views on, a hint (test_k40b_31dec)


def test_six_films_give_one_line_for_the_idea_writer_and_one_for_the_storyteller(setting):
    _six()
    idea, story = LL.ends_line("idea"), LL.ends_line("story")
    for line in (idea, story):
        assert line.startswith("OF OUR OWN FILMS these were opened most: ") and "; these least: " in line and "\n" not in line
        most, least = line.split("; these least: ")
        assert "Glass Town" in most and "Raised By The Tide" in most and "Won A House" in least and "Bag Of Old Coins" in least and "Ferry Man" not in line
    assert "A rule: " in idea and "shorter titles" in idea
    assert "You wake and the town is glass." in story and "left at 5:00" in story and "A rule: " in story and "lost most viewers later" in story


def test_a_difference_is_a_rule_only_when_no_worst_film_beats_a_best_one(setting):
    for i, (fid, views, title, first, _left) in enumerate(SIX):
        _own(fid, views, title, first, (300, 120, 200, 190, 150, 60)[i])      # one of the worst kept its viewers longer (150 s) than one of the best (120 s)
    story = LL.ends_line("story")
    assert "A lead, not sure: " in story and "lost most viewers later" in story and "A rule: " not in story


def test_a_film_with_a_paid_or_outside_push_is_left_out(setting):
    _six(5)
    _own("SFPAID", 500000, "What If You Bought A Crowd", "You pay and they come.", 400, sources={"ADVERTISING": [[0, 400000, 1]], "RELATED_VIDEO": [[0, 100000, 1]]})
    assert "Bought A Crowd" not in LL.ends_line("idea") and "a hint, no law" in LL.ends_line("idea")      # five of our own: a hint; the paid one is no sixth
    _own("SFOUT", 500000, "What If You Were Posted Everywhere", "A link goes round.", 400, sources={"EXT_URL": [[0, 400000, 1]], "RELATED_VIDEO": [[0, 100000, 1]]})
    assert "Posted Everywhere" not in LL.ends_line("story") and "a hint, no law" in LL.ends_line("story")
    _own("SFSIX", 1000, "What If You Lost A Boot", "Your boot walks away.", 90)
    line = LL.ends_line("idea")
    assert line and "Bought A Crowd" not in line and "Posted Everywhere" not in line


def test_young_untested_and_switched_off_count_for_no_law(setting):
    _six(5)
    _own("SFNEW", 7000, "What If You Were Young", "You are new.", 100, age=6 * D)
    assert "Were Young" not in LL.ends_line("idea") and "a hint, no law" in LL.ends_line("idea")      # six days public is not seven
    _own("SFTINY", 40, "What If You Were Tiny", "You are small.", 100)
    assert "Were Tiny" not in LL.ends_line("idea") and "a hint, no law" in LL.ends_line("idea")      # under 900 it makes no sixth tested film, under 300 it is in no hint either
    _own("SFSIX", 950, "What If You Lost A Boot", "Your boot walks away.", 90)
    assert LL.ends_line("idea") and "a hint" not in LL.ends_line("idea")
    setting("BEST_WORST_ON", "FALSE")
    assert LL.ends_line("idea") == "" and LL.ends_line("story") == ""


def test_the_idea_writer_reads_the_line_beside_our_past_titles(setting):
    _six()
    seen = []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        seen.append(prompt); return {"ideas": []}
    CI.make(["to be seen"], ask)
    assert LL.ends_line("idea") in seen[0]


# ------------------------------------------------------------------ 3 and the written film: the dare and the storyteller's line in a told painted film
TOLD = ('I was a boy of nine when the lamp first answered me. "Light," I said, and it lit. My mother hid it under the bed, and the whole street went dark. '
        'By morning the baker was at the door with his empty lantern, and behind him stood the mayor, and behind the mayor stood everybody. "Light them all," said the mayor. "Each one costs me a night of sleep," I said. '
        'He did not care. So I lit them, one after another, until my eyes would not close any more. Then I lit the last one, and it was the sun.')
DARE = {"claim": "Nobody should ever have to light a whole town.", "ask": "Which lantern would you leave dark?"}
PLOT = {"rule": "a lamp lights when the boy asks it", "want": "to sleep", "bill": "a night of sleep for each light", "people": [{"name": "boy", "sex": "he", "want": "to sleep"}, {"name": "mayor", "sex": "he", "want": "light"}],
        "scenes": [{"what": f"deed {i}: the boy lights a lantern and pays for it", "join": "BUT", "has": {"boy": "less sleep"}, "s": 30} for i in range(9)], "dare": DARE,
        "send_on": {"line": "Then I lit the last one, and it was the sun.", "who": "the boy lights the sun", "why": "one wants to tell it"}}


class Writer:
    def __init__(self): self.calls = []
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.calls.append({"step": step, "system": system, "prompt": prompt})
        if step == "telling": return {"telling": TOLD, "kind": "WISH"}
        if step == "telling_reader": return {"stop": "", "why": "", "know": "does he ever sleep", "clear": True, "stay": True}
        if step == "spine": return json.loads(json.dumps(PLOT))
        if step == "words":
            said = prompt.split("THE WORDS OF THIS ACT\n", 1)[1].split("\n\n")[0]
            return {"lines": [{"say": s.strip(), "who": "", "place": "street", "seen": "the lanterns"} for s in re.findall(r"[^.!?]+[.!?]+\"?|[^.!?]+$", said) if s.strip()], "chapters": []}
        return {}
    def of(self, step): return next(c for c in self.calls if c["step"] == step)


def _write(tmp_path, monkeypatch, setting, ep="SCTOLD"):
    _painted_told(setting)
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)
    ask = Writer()
    idea = {"title": "What If You Could Light A Lantern By Asking", "wish": "to be obeyed by light", "tell_kind": "WISH"}
    got = CW.write(idea, ep, ask=ask, spent=lambda e: 0.0, work=str(tmp_path / ep))
    return ask, got


def test_a_told_painted_film_has_its_dare_already_from_its_plot_step(tmp_path, monkeypatch, setting):
    """Point 3 was there: the order of the plot step (comicwrite.SPINE, "dare") goes out for a told film too, and the dare stands on its paper."""
    ask, got = _write(tmp_path, monkeypatch, setting)
    paper, lines = got[0], got[1]
    assert paper["telling"] == TOLD and '"dare": {"claim"' in ask.of("spine")["system"] and "THE STORY IS ALREADY TOLD" in ask.of("spine")["prompt"]
    assert paper["dare"] == DARE and not any("dare" in l for l in lines)
    p = {"title": "What If You Could Light A Lantern By Asking", "plan": {}}
    rec = CF.short_rec(p, {"engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"}, {"paper": paper, "lines": lines})
    assert rec["dare"] == DARE
    from whatifs import ladder as LAD, setplan as SPL
    SPL._row(CF.REC, "SCTOLD", NOW, json=json.dumps(rec))
    said = LAD._long_question({"id": "SCTOLD", "title": p["title"]}, nxt={})
    assert DARE["claim"] in said and DARE["ask"] in said


def test_the_storyteller_reads_our_best_and_worst(tmp_path, monkeypatch, setting):
    _six()
    ask, _got = _write(tmp_path, monkeypatch, setting)
    assert LL.ends_line("story") in ask.of("telling")["prompt"] and LL.ends_line("story") not in ask.of("telling")["system"]


# ------------------------------------------------------------------ 1. one whole painted film through comicfilm.make
def test_one_whole_painted_film_carries_the_two_titles_the_dare_and_the_lines(road, monkeypatch, setting, tmp_path):
    _six()
    seen = []
    def idea_ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        seen.append(prompt); return {"ideas": []}
    CI.make(["to be obeyed by light"], idea_ask)
    assert LL.ends_line("idea") in seen[0]                                    # the idea writer's line
    short = CW.seconds; monkeypatch.setattr(CW, "seconds", lambda: (400.0, 525.0))      # the writing is judged by a whole film's length; the harness films a few seconds
    ask, got = _write(tmp_path, monkeypatch, setting, ep="SCWHOLEW")
    paper = got[0]; monkeypatch.setattr(CW, "seconds", short)
    assert LL.ends_line("story") in ask.of("telling")["prompt"]               # the storyteller's line
    assert paper["dare"] == DARE                                              # the told film's dare
    setting("TELLING_ON", "FALSE"); setting("TELL_KINDS_ON", "FALSE"); setting("WORLDS_ON", "FALSE")      # the harness films a made-up script of nine lines
    paint = road.ask
    def door(role, prompt, system="", max_tokens=0, episode=None, step=""):
        if step == "more_titles": paint.calls.append(step); return {"titles": [T1, T2]}
        return paint(role, prompt, system=system, max_tokens=max_tokens, episode=episode, step=step)
    monkeypatch.setattr(CW, "_door", door)
    script = script_of(lines9()); script["paper"]["dare"] = paper["dare"]; script["paper"]["bill"] = paper["bill"]
    p = seed("SCWHOLE", road.wd, script)
    with pytest.raises(CF.Waits):
        CF.make(p, road.wd, NOW, have={"script": {}})
    row = CF.make(p, road.wd, NOW)
    assert row["id"] == "SCWHOLE" and row["title"] == "The Painted Yard" and paint.n("more_titles") == 1
    rec = json.load(open(os.path.join(road.wd, "comic.json"), encoding="utf-8"))
    assert rec["more_titles"] == [T1, T2] and rec["title"] == "The Painted Yard" and len(rec["thumbnails"]) == 2
    assert CK.row("SCWHOLE")["more_titles"] == [T1, T2]
    kept = next(d for r, d in CI.newest(CI.REC) if r.get("id") == "SCWHOLE")
    assert kept["more_titles"] == [T1, T2] and kept["dare"] == DARE
    assert CK.titles_lines("SCWHOLE") == f"{CK.TITLES_HEAD}\n{T1}\n{T2}\n"
    from whatifs import ladder as LAD
    assert DARE["ask"] in LAD._long_question({"id": "SCWHOLE", "title": "The Painted Yard"}, nxt={})


def test_a_whole_painted_film_goes_on_when_the_title_call_fails(road, monkeypatch):
    paint = road.ask      # it raises on a step it does not know: the title call fails
    p = seed("SCNOTITLE", road.wd, script_of(lines9()))
    with pytest.raises(CF.Waits):
        CF.make(p, road.wd, NOW, have={"script": {}})
    row = CF.make(p, road.wd, NOW)
    assert row["id"] == "SCNOTITLE" and paint.n("more_titles") == 1
    rec = json.load(open(os.path.join(road.wd, "comic.json"), encoding="utf-8"))
    assert "more_titles" not in rec and len(rec["thumbnails"]) == 2 and CK.titles_lines("SCNOTITLE") == ""


# ------------------------------------------------------------------ 4. words that sound like a machine
NAMES = """Miss Pivotal keeps the shop on Delve Hill, and her brother Garner mends boats beside Crucial Creek. You know them both, because your aunt Vibrant sells them eels on Friday. One morning Miss Pivotal runs up the lane shouting that her goat has gone. You find Garner asleep in a boat called Showcase, and the goat asleep on Garner. Tapestry, the cat from the bakery, watches all of this from a barrel and says nothing, as cats do. You carry the goat home while Miss Pivotal walks beside you and talks about her mother, who was born in Nestled Cottage and never once locked the door. At the gate she gives you a pie. It is a plum pie, still warm, and you eat half of it before you reach Delve Hill again. Garner is waiting there with the other half of the boat, looking sorry, holding a rope that ties nothing to nothing at all today."""
JOKES = """You buy a parrot that only tells the truth, which is a poor thing to own on the day your landlord visits. He asks whether you have a dog. You say no. The parrot says the dog is under the bed, wearing your hat. That is not a dog, you explain, that is a rug with opinions. The landlord lifts the rug. The rug barks. You offer him tea, and the parrot mentions that the tea is from Tuesday. No shoes, no shirt, no biscuits, says the sign you painted for guests, and the landlord takes off his shoes to be difficult. By supper he lives with you. He pays no rent, he says, because it is his house, and you cannot argue with that, though the parrot tries. You move into the shed. The shed is damp, but it has one great advantage, which is that nobody in it can talk, apart from the second parrot."""
DIALOGUE = """The baker meets you at the door with flour to his elbows. "Let's be honest," he says, "this is crucial, and additionally the message was clear." You have no idea what he means. "It isn't just bread," he says. "It's a testament to my mother." His wife leans out of the window. "He could potentially stop," she says, "but here's the thing: he never does." You ask whether the oven is on. "Without further ado," says the baker, and opens it. Inside sits a loaf the size of a calf, breathing slowly. "Some might say it is alive," his wife tells you. "Let that sink in." You take one step back. The loaf takes one step forward. "Do not just stare, help me hold it," the baker shouts, and you seize the warm end while he seizes the other, and together you walk it into the yard, where it sits down and sighs."""

HEARD = ("You delve into the cellar and the dark answers.", "It was a crucial night for you.", "That changes everything for you, and you know it.", "Let that sink in before you open the door.",
         "You don't just hear the bell, you feel it in your teeth.", "It wasn't just a key. It was a promise.", "Here's the thing: the door was never locked.", "No sound. No light. Just you and the stairs.",
         "Every. Single. Night. You count them.", "The empty chair serves as a reminder of him.", "The lamp goes out, symbolizing your fear.", "Some might say you were lucky.", "Additionally, the river rose.",
         "The message was clear.", "Let's be honest, you were never going to sleep.", "A tapestry of voices fills your room.", "You could potentially lose the house.",
         "You wake. You stand. You look. You listen. You wait for it.")


@pytest.mark.parametrize("said", HEARD)
def test_a_heard_pattern_is_found_and_was_missing_in_our_check(said):
    assert SS.told_slop(said), said
    assert SS.slop(said) == [], said      # missing in the check that was there


@pytest.mark.parametrize("passage", (NAMES, JOKES, DIALOGUE), ids=("names", "jokes", "dialogue"))
def test_names_jokes_and_dialogue_do_not_trip_it(passage):
    assert 140 <= len(passage.split()) <= 160
    assert SS.told_slop(passage) == []


STORY = ("A mother had one night left with her boy. The river lord wanted him by dawn. You delve into the water and tell it to stand. It stood. "
         "\"Go back,\" said the lord. \"Make me,\" said the boy, and the whole river turned round and ran up the hill.")
BAD = "You delve into the water and tell it to stand."
GOOD = "You wade into the water and tell it to stand."


class Mender:
    def __init__(self, stop, mend=None): self.calls, self.stop, self.mend = [], stop, mend or {}
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.calls.append((step, prompt))
        if step == "telling": return {"telling": STORY}
        if step == "telling_reader": return {"stop": self.stop, "why": "nothing happens" if self.stop else "", "know": "who wins"}
        if step == "telling_mend": return self.mend
        return {}


def _tell(tmp_path, monkeypatch, ask, name):
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)
    spine = {"rule": "the water obeys", "people": [{"name": "boy", "want": "to stay"}], "scenes": []}
    return TL.tell({"title": "The Boy Who Told The River", "wish": "w"}, spine, CW.Purse(name, spent=lambda e: 0.0, keep=0, stop=1e9), ask, CW.Book(name, str(tmp_path / name)))


def test_the_one_mend_a_story_gets_anyway_is_told_of_it(tmp_path, monkeypatch, setting):
    setting("TELLING_ON", "TRUE")
    ask = Mender("It stood.", {"old": "It stood.", "new": "It stood like a wall.", "plain": [{"old": BAD, "new": GOOD}, {"old": "A mother had one night left with her boy.", "new": "No."}]})
    got = _tell(tmp_path, monkeypatch, ask, "SLOP1")
    assert [s for s, _p in ask.calls] == ["telling", "telling_reader", "telling_mend"]
    assert "delve" in ask.calls[2][1] and BAD in ask.calls[2][1] and '"plain"' in ask.calls[2][1]
    assert GOOD in got and "delve" not in got and "like a wall" in got and "A mother had one night left with her boy." in got      # only a sentence that was named is touched


def test_machine_words_never_cost_a_call_and_never_throw_a_story_away(tmp_path, monkeypatch, setting):
    setting("TELLING_ON", "TRUE")
    ask = Mender("")
    assert _tell(tmp_path, monkeypatch, ask, "SLOP2") == STORY and [s for s, _p in ask.calls] == ["telling", "telling_reader"]
    setting("SPOKEN_SLOP_ON", "FALSE")
    ask = Mender("It stood.", {"old": "It stood.", "new": "It stood like a wall."})
    _tell(tmp_path, monkeypatch, ask, "SLOP3")
    assert "machine" not in ask.calls[2][1] and '"plain"' not in ask.calls[2][1]
