"""Q1 (29 Dec 2026), good at the first try: every reason a gate refuses a maker's work stands beforehand in that maker's order; a refusal is kept with its maker and read by it at the next film; the film's
record says a line a stage, and the owner hears a number only when it is bad. Offline, made-up stories only."""
import inspect, json, re
import pytest
from whatifs import comicidea as CI, comicwrite as CW, comicfilm as CF, community as CM, core, firsttry as FT, loudcover as LC, models as M, storydirect as SD, paintbuy as PB, paintplan as PP, scenecut as SC, stagewrite as ST, storycover as SCV, storypics as SP, storyshort as SS, telling as TL, tellkind as TK

RAISED = r'raise ValueError\(\s*f?"([^"]*)"'
ADDED = r'F\.append\(\s*f?"([^"]*)"'


def read_from(*functions, how=RAISED):
    """The refusals as the code words them."""
    return [m for f in functions for m in re.findall(how, inspect.getsource(f))]


def order(name):
    """What the maker is given before it starts."""
    return {"idea": CI._IDEA_SYSTEM_NEW, "spine": CW.SPINE + CW.DESC_ASK + CW.POWER_SPINE_ASK, "telling": TL.law() + TL.TELL, "paper": CW.law() + TL.DIVIDE + CW.LINE_FORM,
            "shots": ST.shots_system(set(), {}), "sheets": PP.sheets_system(), "cover": LC.TEMPLATE.replace("{OURS}", LC.OURS).replace("{BUILD}", LC.BUILD).replace("{TWO}", LC.TWO).replace("{PEOPLE}", TK.PEOPLE).replace("{TEXT}", "{TEXT} No other text, no logo, no border."), "hook": SC.HOOKWORDS_SYS, "answers": CM.ANSWER, "writer": SS.book() + SS.form(),
            "painter": SP.SHEET, "cover_short": SCV.COVER_FRAME}[name]


# per maker: (a few words of each refusal as the code has it) -> the words of the order that say it beforehand
LAWS = {
    "writer": {
        "raw": "a title a viewer reads", "length": "COUNT BEFORE YOU HAND IT IN", "long": "COUNT BEFORE YOU HAND IT IN", "short": "COUNT BEFORE YOU HAND IT IN", "beats": "5 to 10 beats", "cut": "every field within its length", "first_shot": "The first shot",
        "beat_s": "a beat 1.2 to 9 seconds", "words": "words a second", "shots": "one to three shots", "dead": "never the same", "shot_s": "a shot 1 to 6 seconds", "sound": "WHAT IS HEARD IS REAL",
        "question": "a new question", "because": "BECAUSE", "carry": "carried over", "place": "seen or heard on both sides", "wordless": "one moment without words", "quiet": "never two in a row",
        "pictures": "THE PRICE TO PLAN WITH", "take": "A new picture is a clip", "frozen": "nobody stands still", "lifted": "A LIFTED THING", "one_question": "the ONE question", "core": '"core"',
        "feeling": "the feeling changes", "figures": "figures act", "clips": "CLIPS", "price": "one film's money carries it", "speakers": "voices with the narrator at the most", "voice": "a voice of its own",
        "hero": '"hero": true', "stretch": "inside a body", "few": '"hits"', "ask": "the lines only tell the story", "one_room": "the trouble grows at every step", "silence": "silence",
        "seed": "every seed, carry and plant", "nowhere": "was seen coming", "no_plant": "plant pays off", "slop": "in a person's own words", "unsafe": "everyday and harmless",
        "again": "it was told before", "send_to": '"send_to"', "topic": "ONE TOPIC, THE SAME WORDS"},
    "sheets": {
        "no list": '{"sheets": [', "at most {most} sheets": "PAINT_SHEETS_MAX", "move sheets, at most": "PAINT_MOVES_MAX", "stride sheets": "stride", "force sheets": "PAINT_FORCE_MAX",
        "needs a force sheet": "a shouted order line gets a force layer", "no table": "fields", "no id": '"id"', "there twice": "every sheet id and field name stands once in the whole list",
        "kind '": "figure|faces|place|things|move|force", "facing '": "facing", "pace '": "pace", "layout '": "layout", "of is empty": '"of"', "look is empty": "look sentence",
        "fields are not": "four", "force fields": "these four fields in this order", "has no name": '"name"', "text is empty": '"text"', "{why}": "No field text may hold",
        "used by no shot": "each field is one a shot uses", "seen from behind (that is": "back", "no catalogue poses": "deed", "where the camera stands": "camera",
        "a back figure sheet shows": "standing, arm raised, walking away, on one knee", "only for a strike": "only for a line the script marks strike, climax or moment",
        "not an ordinary being": "expects", "expects differs": "the same list on every sheet", "no back figure sheet": "A being seen from behind in two shots or more",
        "no figure sheet": "in more than two shots has a figure sheet", "no faces sheet": "speaks close has a faces sheet"},
    "spine": {
        "lacks ": "Answer ONLY with this JSON", "is empty": "Answer ONLY with this JSON", "scenes": "scenes", "not joined": "BUT", "changes nobody": "has", "seconds": '"s"', "people": "people",
        "carries": "carries", "bit the hero": "first half", "carries him": "last quarter", "one_place": "one_place", "power is not true or false": '"power": true',
        "kind": '"kind"', "second half": "after the middle scene", "keeps": "no later scene holds the lost thing", "uses": '"uses"', "first use": "by scene 2", "places": "4 places or more",
        "crowd": "half of them seen by a crowd or a city", "one person": "at most two seen by one", "last third": "the widest audience again in the last third", "alike": "no two wishes alike",
        "have no use": "never three scenes in a row without one",
        "; ": "Answer ONLY with this JSON", "nobody has anything": "has", "lasts {": '"s"', "planted": "planted", "voice '": "voice", "moves us": "moves", "ways out": "ways", "way out is shut": "ways", "gives him back": "no later scene holds the lost thing", "desc_hook": "desc_hook", "send_on": "send_on", "stranger": "a stranger who reads only the scenes"},
    "paper": {"not an object": "THE FORM OF A LINE", "joke": "joke kind", "words, over": "at most 30 words", "a line is empty": '"say"', "place is empty": "Every line has its place",
              "without lines": '{"lines": [', "no line holds a word": "every word once", "chapter": '"chapters"', "not in the cast": '"who"'},
    "telling": {"forbidden": "nothing a viewer could copy to get hurt", "real": "no real person", "too long": "%d to %d words", "too short": "%d to %d words", "place": "places that can be drawn"},
    "idea": {"friend": "tell a friend", "loses": "seen in pictures who loses what", "see": "seen in pictures", "stakes": "stakes", "wants": "tell a friend", "sense": "never nonsense",
             "asks": "leaves a big question open", "rule": "rule", "catch": "catch", "alike": "unlike every other idea here and our past titles"},
    "cover": {"maker's mark": "No other text, no logo", "writing": "{TEXT}", "wrong word": "{TEXT}", "hero": "{LOOKS}", "five fingers": "five fingers on every hand", "scary or ugly": "not ugly", "seen at once": "THE SITUATION", "bright": "never black", "corner": "lower right corner"},
    "hook": {"not 2 to 6": "2 to 6 words", "stock words": "stock filler words", "no person": "you or a person", "no deed": "a deed", "impossible thing": "the impossible thing or the danger", "question the first": "question the first picture already answers", "needs the film": "opens on the thing itself", "outside this": "quote that needs the film", "title": "not the same words", "recent hook": "a new one"},
    "answers": {"4 to 18 words": "4 to 18 words", "one sentence": "ONE sentence", "letters": "under 200 letters", "asks": "the one question back"},
    "painter": {"hands": "both open hands", "extra": "extra person", "writing": "text", "figure": "one single figure", "likeness": "same"},
    "cover_short": {"not clear small": "clear to see", "huge": "thing is huge"},
    "shots": {"not in the picture": "name somebody or something in that same row", "nobody alive": "living being"},
}
# the length of each maker's order before Q1; it grows by 12 per cent at most
# sheets: 8025 is this tree without Q1's lines (M15's laws of the planner and D2's laws of the eye joined the order after Q1 was cut; 5890 was before them)
# cover: 1850 is the order that was dictated and painted on 30 Dec 2026 (our own people, their looks, one word in a colour of its own); 1056 was the order before it; 2100 since 1 Jan 2027: what is still read at 168 pixels (eyes, brows, the hero's one lit garment, a calm stretch behind the words) joined it
BEFORE = {"idea": 2645, "spine": 4163, "telling": 2523, "paper": 14646, "shots": 15086, "sheets": 8025, "cover": 2100, "hook": 684, "answers": 1863, "writer": 39052, "painter": 452, "cover_short": 201}


@pytest.mark.parametrize("maker", sorted(LAWS))
def test_every_refusal_stands_in_its_makers_order(maker):
    said = order(maker)
    missing = [(k, v) for k, v in LAWS[maker].items() if v not in said and not (maker == "painter" and v in SP.NOT_THIS)]
    assert not missing, (maker, missing)


def test_the_refusals_are_read_out_of_the_code_and_none_is_without_its_line():
    codes = set(re.findall(r'add\("([a-z_0-9]+)"', inspect.getsource(SS.faults))) | {"long", "short", "length"}
    assert codes - set(LAWS["writer"]) == set(), "a new refusal of the Short's writer has no line in its order"
    for maker, found in (("sheets", read_from(PP.sheet_faults, how=ADDED)), ("spine", read_from(CW.read_spine, CW._spine_parts, CW.read_loss) + read_from(CW.uses_faults, how=ADDED)), ("paper", read_from(CW.read_line, CW.read_act, TL._read_divided))):
        assert found, maker
        lost = [m for m in found if not any(k in m for k in LAWS[maker])]
        assert not lost, (maker, lost)
    assert set(CI._ASKED_NEW) | {"rule", "catch"} <= set(LAWS["idea"])
    hooks = read_from(SC.hook_faults, how=r'faults\.append\(\s*f?"([^"]*)"')
    assert hooks and not [m for m in hooks if not any(k in m for k in LAWS["hook"])], hooks


@pytest.mark.parametrize("maker", sorted(BEFORE))
def test_no_order_grows_by_more_than_twelve_per_cent(maker):
    assert len(order(maker)) <= BEFORE[maker] * 1.12, (maker, len(order(maker)), BEFORE[maker])


@pytest.fixture(autouse=True)
def _on(setting): setting("FIRST_GO_ON", "TRUE")


# ------------------------------------------------------------------ the telling does not come too short for the film
def test_a_telling_too_short_for_the_film_is_told_anew_before_a_voice_is_bought(tmp_path, monkeypatch):
    from tests.test_telling_29dec import Ask, IDEA, SPINE, purse
    monkeypatch.setattr(CW, "seconds", lambda: (60.0, 120.0))
    long = "And the river ran up the hill to the boy. " * 25
    ask = Ask(telling=[{"telling": "He won."}, {"telling": long}])
    got = TL.tell(IDEA, SPINE, purse(), ask, CW.Book("Q1", str(tmp_path / "Q1")))
    assert got == long.strip() and ask.steps() == ["telling", "telling", "telling_reader"] and "too short" in ask.log[1]["prompt"]


def test_the_longer_telling_costs_no_film_and_changes_no_words_already_divided(tmp_path, monkeypatch):
    from tests.test_telling_29dec import Ask, IDEA, SPINE, purse
    monkeypatch.setattr(CW, "seconds", lambda: (60.0, 120.0))
    class Poor(Ask):
        def __call__(self, role, prompt, system="", **kw):
            if kw.get("step") == "telling" and "TOO SHORT" in prompt: raise CW.Held("money: nothing left")
            return super().__call__(role, prompt, system=system, **kw)
    with pytest.raises(CW.Held, match="money"): TL.tell(IDEA, SPINE, purse(), Poor(telling={"telling": "He won."}), CW.Book("Q2", str(tmp_path / "Q2")))      # 30 Dec 2026: a voice for it would be paid and thrown away: the film waits for its money, before any voice
    book = CW.Book("Q3", str(tmp_path / "Q3")); book.get("telling", purse(), lambda: "He won."); book.get("told_act1", purse(), lambda: {"lines": [], "chapters": []})
    ask = Ask(); assert TL.tell(IDEA, SPINE, purse(), ask, book) == "He won." and "telling" not in ask.steps()


def test_a_refusal_replayed_by_a_resumed_job_is_counted_once():
    for _ in range(3): FT.refused("spine", "two readers told it differently", "F1")
    assert len([r for r in core.store().rows("Lessons") if r.get("applies_to") == "maker:spine"]) == 1


# ------------------------------------------------------------------ learning
class Ask:
    def __init__(self, *say): self.log, self.say = [], list(say)
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        self.log.append((step, prompt)); return self.say.pop(0) if self.say else {"ok": 1}


def read(d):
    if "ok" not in d: raise ValueError("gives_up is in the first half, at 'the old mill'")
    return d


def purse(): return CW.Purse("F1", spent=lambda ep: 0.0, keep=0, stop=1e9)


def test_a_second_try_is_kept_with_its_maker_and_read_by_it_at_the_next_film():
    assert FT.taught("spine") == ""
    ask = Ask({"bad": 1}, {"ok": 1}); CW.ask_read(purse(), ask, "spine", "s", "THE IDEA", read)
    assert "gives_up is in the first half" in FT.taught("spine") and "old mill" not in FT.taught("spine") and FT.taught("paper") == ""
    assert FT.stages("F1") == {"spine": "second try"}
    ask = Ask(); CW.ask_read(purse(), ask, "spine", "s", "THE IDEA", read)
    assert "gives_up is in the first half" in ask.log[0][1] and ask.log[0][1].startswith("THE IDEA")
    for step in ("words", "strangers", "telling_reader"):
        ask = Ask(); CW.ask_read(purse(), ask, step, "s", "P", read); assert ask.log[0][1] == "P", step


def test_a_reply_refused_twice_is_a_fallback_on_the_film():
    with pytest.raises(CW.Held): CW.ask_read(purse(), Ask({"bad": 1}, {"bad": 1}), "paint_sheets", "s", "p", read)
    assert FT.stages("F1") == {"sheets": "fallback used"}


def test_a_refusal_under_a_wrapped_purse_is_still_this_films():
    class Wrapped:
        def __init__(self): self.p = purse()
        def call(self, ask, step, system, prompt, role=None): return self.p.call(ask, step, system, prompt, role)
    CW.ask_read(Wrapped(), Ask({"bad": 1}, {"ok": 1}), "paint_sheets", "s", "p", read)
    assert FT.stages("F1") == {"sheets": "second try"}


def test_the_lesson_stays_short_and_each_is_said_once():
    for n in range(9): FT.refused("hook", f"the hook had {n} words " + "and more " * 30, "F9")
    FT.refused("hook", "it began with and", "F9"); FT.refused("hook", "it began with and", "F10")
    got = FT.taught("hook")
    assert got.count("it began with and") == 1 and len(got) <= 200 and FT.taught("writer") == ""


def test_every_maker_reads_its_own_lessons():
    assert "painter" in FT.ALSO_READS["writer"]
    for maker, fn in (("idea", CI), ("writer", SS), ("hook", SC), ("cover", LC), ("answers", CM), ("director", SD)):
        assert f'taught("{maker}")' in inspect.getsource(fn), maker
    assert {FT.MAKER_OF_STEP[s] for s in ("spine", "mend", "words", "laws", "telling", "shots", "reshoot", "rooms", "paint_sheets")} == {"spine", "paper", "telling", "shots", "sheets"}


def test_the_craft_masters_do_not_take_another_makers_lesson():
    from whatifs import masters as MA
    FT.refused("paper", "a line's seen has 40 words, a face too many", "F1"); FT.refused("sound", "the hit sound was outside its shot", "F1")
    assert not any("40 words" in x for x in MA.learned("acting")) and any("outside its shot" in x for x in MA.learned("sound"))


def test_the_shorts_writer_reads_its_own_and_the_painters_lesson(monkeypatch):
    asked = []
    def ask(role, system, prompt, **kw): asked.append(prompt); raise ValueError("stop here")
    monkeypatch.setattr(M, "ask", ask)
    FT.refused("writer", "a place jump with nothing in both", "S1"); FT.refused("painter", "hand: a third hand", "S1"); FT.refused("spine", "not for this writer", "S1")
    SS._draft("THE ORDER", "S2")
    assert asked[0].startswith("THE ORDER") and "place jump" in asked[0] and "third hand" in asked[0] and "not for this writer" not in asked[0]


def test_a_listeners_taste_never_reaches_the_telling_and_the_switch_off_keeps_nothing(setting):
    FT.refused("telling", "a listener wanted to stop there: slow", "F1"); assert FT.taught("telling") == ""
    FT.refused("telling", "the voice ran 420 s: tell it longer", "F1", "fallback"); assert "tell it longer" in FT.taught("telling")
    setting("FIRST_GO_ON", "FALSE"); FT.refused("hook", "x", "F1"); assert FT.taught("telling") == ""
    setting("FIRST_GO_ON", "TRUE"); assert FT.taught("hook") == ""


# ------------------------------------------------------------------ the count
def test_the_record_says_a_line_a_stage_and_one_number():
    FT.refused("paper", "x", "F2"); FT.refused("sheets", "y", "F2"); FT.refused("sheets", "z", "F2", "fallback"); FT.refused("posting", "the thumbnail was refused", "F2", "fallback")
    got = FT.pieces("F2", ("spine", "paper", "sheets", "title"))
    assert got["stages"] == ["spine: first try", "paper: second try", "sheets: fallback used", "title: first try", "posting: fallback used"]
    assert (got["good"], got["of"], got["worst"]) == (2, 5, "sheets")


def test_the_evening_message_hears_of_it_only_when_it_is_bad(monkeypatch):
    from whatifs import notify as NT, publish as PUB
    mails = []; monkeypatch.setattr(PUB, "email", lambda subject, body: mails.append(body))
    FT.note_film("F3", "Good Film", FT.pieces("F3", FT.LONG)); NT.digest(force=True)
    assert "good at the first try" not in mails[-1]
    for m in ("spine", "paper", "sheets", "shots"): FT.refused(m, "x", "F4")
    FT.refused("sheets", "y", "F4")
    FT.note_film("F4", "Bad Film", FT.pieces("F4", FT.LONG)); NT.digest(force=True)
    assert "8 of 12 pieces good at the first try" in mails[-1] and "most second tries: sheets" in mails[-1] and "Bad Film" in mails[-1]


def test_the_film_record_carries_its_stages():
    assert "firsttry" in inspect.getsource(CF.record) or "FT.pieces" in inspect.getsource(CF.record)
