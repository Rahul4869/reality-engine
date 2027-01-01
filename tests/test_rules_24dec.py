"""24 Dec 2026, items 1312 and 1313 of the orders: no rule of a film may rest on one remark, one film or a guess and hold films back. What still holds a story: it cannot be read, it is not safe, it was told before, it is longer than 59.5 seconds,
or two viewers of the finished film do not know what happened. Everything else is a note, given once to the rewrite. Fake mode, no keys, no money."""
import time_machine
import json
import pytest
from whatifs import core, shorts2 as SH, storypics as SP, storyrun as RUN, storyshort as ST, storysound as SS, storyview as VIEW
from whatifs.storyshort import first_list as SHIPPED      # as they ship: tests/conftest.py gives the older tests the older stories
from tests import conftest as CF
from tests.test_story_write import FAULTS, asked, codes, raw      # noqa: F401 - fixture

@pytest.fixture(autouse=True)
def _reader(setting): setting("STORY_SECOND_READER_ON", "TRUE")

def roles(a): return [x[0] for x in a.log]
def small(**k):
    """One place, no plant, a weak last line, 11 new pictures and 9 clips: everything that held a story before this day."""
    r = raw(); spot = r["places"][0]["id"]; r["places"] = r["places"][:1]; r["plant"] = {"what": "", "first": "", "pays": 0}; r["beats"][-1]["lines"][-1]["say"] = "The weather is fine."; xs = [x for b in r["beats"] for x in b["shots"]]
    for b in r["beats"]: b["place"] = spot; [x.pop("place", None) for x in b["shots"]]
    for x in xs:
        if len(ST.pictures(ST.read(r))) >= 11 and len(ST.filmed(ST.read(r))) >= 9: break
        if x.get("same") or x.get("take"):
            [x.pop(c, None) for c in ("same", "take", "reverse", "near", "flip", "light", "lifted")]; x["figures"] = [r["figures"][0]["id"]]
    return r | k
TASTE = {"no_one_question": "five sketches", "last_line": "it speaks of the weather", "plant": "there is none", "cheap": "it laughs at her age", "all_well": "from second 5 to second 30", "so_what": "nobody ever wished for it", "end": "the Moon should go out"}


# ------------------------------------------------------------------ what no longer holds, and what does
def test_one_place_no_plant_a_weak_last_line_and_a_large_film_hold_nothing(asked):
    st = ST.read(small()); assert len({x["place"] for x in ST.shots(st)}) == 1 and len(ST.pictures(st)) >= 11 and len(ST.filmed(st)) >= 9 and ST.broken(ST.faults(st)) == []
    asked.say.update(jury=[TASTE], story_writer=[small()], story_reader=[TASTE]); st, notes = ST.write("S1"); assert ST.spoken(st)[-1]["say"] == "The weather is fine." and roles(asked) == ["story_writer", "jury", "story_writer", "story_reader"]      # said once to the rewrite, and then it is filmed
    assert all(w in asked.log[2][2] for w in ("five sketches", "it speaks of the weather", "it laughs at her age", "the Moon should go out", "new pictures; 8 are planned for")) and {n.split(":")[0] for n in notes} >= {"pictures", "clips"}

def test_one_that_is_not_safe_is_held(asked):
    r = small(); FAULTS["unsafe"](r); asked.say.update(story_writer=[r], story_reader=[{}])
    with pytest.raises(ST.Held, match="knife"): ST.write("S1")
    asked.say.update(story_writer=[small()], jury=[TASTE], story_reader=[{"unsafe": "he jumps from a roof to try it"}])
    with pytest.raises(ST.Held): ST.write("S2")

@pytest.mark.parametrize("k", ["sign", "why_twice", "plant", "shape", "never", "seeds"])
def test_what_the_form_lets_the_writer_leave_empty_is_no_answer_that_cannot_be_read(k):
    r = raw(); r[k] = [] if k == "seeds" else {} if k == "plant" else ""; assert ST.broken(ST.faults(ST.read(r))) == []; r.pop(k); assert ST.broken(ST.faults(ST.read(r))) == []

def test_what_holds_is_a_short_list():
    assert set(ST.BROKEN) == {"json", "unsafe", "again", "length", "price", "raw"} and set(ST.HOLD_HEAVY) == {"unsafe"} and VIEW.HOLDS == "happened"
    r = raw(); r["beats"] = r["beats"] * 2; r["plant"]["pays"] = r["one_question"]["answered"] = len(r["beats"]); assert any("59.5 is the most" in x for x in ST.broken(ST.faults(ST.read(r))))

def test_none_of_our_eighteen_ready_stories_is_held(monkeypatch):
    import glob, os
    monkeypatch.setattr(ST, "first_list", SHIPPED)
    for p in glob.glob(os.path.join(os.path.dirname(ST.__file__), "data", "story", "first", "*.json")):
        with open(p, encoding="ascii") as f: x = json.load(f)
        assert ST.broken(ST.faults(ST.read(x) | {"id": x["id"]})) == [], p


def test_a_title_nearly_one_that_waits_goes_back_once_and_then_holds_and_one_place_by_two_names_is_a_note(asked, monkeypatch):
    """The twin check (storysame, board row 6b) stands in the story check itself: write asks it, not only its own tests."""
    monkeypatch.setattr(ST, "first_list", SHIPPED); twin = raw() | {"title": "What If You Floated Whenever You Lied?", "topic_words": [], "other_title": ""}
    asked.say["story_writer"] = [twin, raw()]; st, _notes = ST.write("S1"); assert st["title"] == raw()["title"] and "What If Every Lie Made You Float?" in asked.log[2][2]
    asked.log.clear(); asked.say["story_writer"] = [twin]
    with pytest.raises(ST.Held, match="nearly the same as 'What If Every Lie Made You Float"): ST.write("S2")
    r = raw(); r["places"] += [{"id": "HALLWAY", "words": "a narrow hallway with a red carpet"}, {"id": "CORRIDOR", "words": "a narrow corridor with a red carpet"}]; r["beats"][1]["shots"][0]["place"] = "HALLWAY"; r["beats"][2]["shots"][0]["place"] = "CORRIDOR"
    c = ST.faults(ST.read(r)); assert "place" in [k for k, _s in c] and ST.broken(c) == []


# ------------------------------------------------------------------ what the writer is told
def _ships(setting):
    """The story road with every look and reader of it on and its ceiling, as they ship: tests/conftest.py gives the older tests neither."""
    setting("STORY_ON", "TRUE"); [setting(k, core.DEFAULTS[k][0]) for k in (*CF.OLD_RETELL, *CF.OLD_SHORTLEARN)]      # with the older tests' translation from the first film on, Rs 3 a film, the writer is told one picture fewer

def _dear(p, c):
    from whatifs import looks as LK, sellers as SL
    return (p * LK.plan_usd() + c * SL.usd("clip_heygen_768_5s")) * core.S("USD_INR", float)

def _fits(p, c):
    """Would the road begin a film of so many new pictures and clips? The same sum as storyrun._run's, after its writing is paid."""
    from whatifs import costguard as CG, governor as G
    shots = [{"i": i, "src": "picture" if i < p else "same", "type": "kling" if i < c else "still", "start": i * 4, "end": i * 4 + 4} for i in range(max(p, c, 14))]; need = sum(x["inr"] for x in CG.lines("short", fmt=RUN.FORM, shots=shots, seconds=55) if x["stage"] == "visuals")
    return need <= core.S("STORY_FILM_MAX_INR", float) - G.TRIAL_END_INR - G.TRIAL_ORDER_INR - G._after_inr() - sum(x["inr"] for x in RUN.lines([]) if x["key"] in ("writing", "story_director", "second_words", "second_reader", "story_draw", "story_retell", "story_judge", "voice"))

BOTH_DAYS = [("2026-12-31T08:00:00Z", (7, 6)), ("2027-01-01T08:00:00Z", (6, 4))]      # Google's prices step on 1 January 2027: the month then carries less a Short. Until 1 Jan 2027 it was (8, 7) and (6, 7): one look was counted at a third of its measured bill (storyrun.LOOK_TOK)

@pytest.mark.parametrize("day, size", BOTH_DAYS)
def test_the_form_tells_a_price_and_one_range_for_length_and_pace(setting, day, size):
    with time_machine.travel(day, tick=True): _form_tells(setting, size)

def _form_tells(setting, size):
    f = " ".join(ST.form().split()); assert "@@" not in f and "THE PRICE TO PLAN WITH: 8 NEW PICTURES AND 7 CLIPS" in f and "It is a price and no rule" in f and "AT MOST 8" not in f and "Rs " in ST.prices()
    assert RUN.carried() is None and "together" not in ST.prices(); _ships(setting); m = RUN.carried(); assert f"all of them together may cost about Rs {m:.0f}, and a story past that is not filmed" in " ".join(ST.form().split()); assert _fits(*size) and _dear(*size) < m and not _fits(11, 9) and _dear(11, 9) > m and _fits(12, 2) and _dear(12, 2) < m      # the wall is money alone, and the writer knows where it stands
    assert "32 to 46 seconds in all" in f and "2.8 to 3.2 words a second while somebody speaks" in f and "ONE place in which something keeps changing" in f and "or as many as the story needs" in f and "There is no cut in time" not in f and "no flashback in the first 5 seconds" in f
    assert not any(w in f for w in ("100 to 110", "2.5 to 4 seconds", "TOO LARGE", "4 to 8 of them")) and "tells" not in ST.JUDGE and '"twice"' in ST.JUDGE

@pytest.mark.parametrize("day, size", BOTH_DAYS)
def test_a_room_that_grows_too_tight_takes_from_the_plan_the_writer_is_told_and_never_a_story_that_is_written(setting, monkeypatch, day, size):
    with time_machine.travel(day, tick=True): _room_grows_tight(setting, monkeypatch, size)

def _room_grows_tight(setting, monkeypatch, shipped):
    assert ST.planned() == (8, 7); _ships(setting); assert ST.planned() == shipped; full = _dear(8, 7)      # no ceiling = the full plan; what ships, by the day
    for less, size in ((1, (7, 7)), (8, (6, 7)), (16, (8, 6)), (23, (7, 6))):
        monkeypatch.setattr(RUN, "carried", lambda *a: full - less); assert ST.planned() == size and _dear(*size) <= full - less, less
        assert f"THE PRICE TO PLAN WITH: {size[0]} NEW PICTURES AND {size[1]} CLIPS" in " ".join(ST.form().split())
    st = ST.read(raw()); n = len(ST.pictures(st)); monkeypatch.setattr(ST, "planned", lambda: (n - 1, 7)); say = dict(ST.faults(st)); assert f"{n} new pictures; {n - 1} are planned for" in say["pictures"]
    broke = ST.broken(ST.faults(st))
    if shipped == (8, 7): assert broke == []      # one picture over the plan is told, and the written story stands
    else: assert len(broke) == 1 and "more than one film may" in broke[0], broke      # at the prices of 2027 the same written story costs more than a film may: that alone refuses it

def test_every_cost_line_of_a_story_film_is_kept_back_somewhere_so_the_writers_number_is_true(setting):
    from whatifs import governor as G
    _ships(setting); [setting(k, "TRUE") for k in ("SHORT_ANSWERS_ON", "STORY_FRAMES_ON", "REPEAT_JUDGES_ON")]      # RULES 15 (V1): two of these lines are asked only with the repeating judges
    keys = {x["key"] for x in RUN.lines([]) if x["stage"] != "visuals"}; assert {"writing", "voice", "answers", "four_frames", "ugly_film", "film_marks"} <= keys      # what is bought from a maker is asked for by itself (storyrun._run)
    lost = keys - set(RUN.BEFORE) - set(G.TRIAL_AFTER); assert not lost, f"{sorted(lost)}: a new cost line belongs into storyrun.BEFORE (paid before the film is whole) or governor.TRIAL_AFTER (paid after it)"
    assert not set(RUN.BEFORE) & set(G.TRIAL_AFTER)

def test_the_book_is_shorter_has_its_rules_first_and_its_hints_marked():
    b = ST._file("STORY_BRAIN.md"); rules, hints = b.split("## 3. RULES THAT HOLD")[1].split("## 4. HINTS")[0], b.split("## 4. HINTS")[1].split("## 5.")[0]
    assert len(b) < 15000 and all(w in rules for w in ("EACH PHRASE HAS ITS OWN PICTURE", "QUICK MOTION AND ACTION", "CONCRETE WORDS", "REAL SOUNDS", "A WISH EVERYBODY HAS", "A SMILE")) and "none is a must" in hints and all(w in hints for w in ("BUT NOW", "ONE PROMISE, SEVERAL WISHES", "ONE PLACE", "OUR MAN"))
    five = b.split("FIVE QUESTIONS")[1].split("\n")[0]; assert five.count("?") == 5 and "no order and no form" in five
    assert "subscription" not in b and "never ask" not in b.lower()      # the trial of an ask is the posting side's: the book forbids none

def test_a_story_of_several_wishes_needs_no_chain():
    r = raw(); [b.update(because="", carry={}) for b in r["beats"][1:]]; assert {"because", "carry"} <= set(codes(ST.read(r))); r["built"] = "wishes"; st = ST.read(r); assert st["built"] == "wishes" and not {"because", "carry"} & set(codes(st))

def test_from_the_sixth_film_on_the_hero_may_be_somebody_else():
    line = "somebody NEW who fits this story better"; assert "the young man is the hero of our first films" in ST.ask_words() or line in ST.ask_words()
    from unittest import mock
    told = [{"id": f"P{i}", "title": f"T{i}", "well": "LOVE", "power": f"p{i}", "core": {}, "text": "", "short": "", "built": "", "ends_with": []} for i in range(5)]
    with mock.patch.object(ST, "past", lambda ahead=False: told[:4]): assert line not in ST.ask_words()
    with mock.patch.object(ST, "past", lambda ahead=False: told): assert line in ST.ask_words() and "a woman, an old man, a child, a pet" in ST.ask_words()


# ------------------------------------------------------------------ the camera's words stay, the light and the look follow the mood
def test_what_the_writer_asks_of_the_camera_stays_with_the_shot():
    r = raw(); x = next(x for b in r["beats"] for x in b["shots"] if (x.get("figures") or b["figures"]) and not x.get("hero") and not x.get("same")); x["camera"] = "close, from the side, a slow push in, punch at 1.2 s"; st = ST.read(r); k = next(i for i, y in enumerate(ST.shots(st), 1) if y["camera"] == x["camera"])
    assert ST.shots(st)[k - 1]["move"] == "a slow push in, punch at 1.2 s" and "The camera stays still." in SP.clip_words(st, k) and "push in" not in SP.clip_words(st, k)      # the bought clip stays still, our code moves it
    secs = [2.0] * len(ST.shots(st)); clock = [{"beat": 1, "start": 2.0 * i, "end": 2.0 * i + 2} for i in range(len(secs))]; pl = RUN.plan(st, {"clock": clock, "seconds": 2.0 * len(secs), "timeline": {"units": []}}); assert pl["shots"][k - 1]["move"] == "a slow push in, punch at 1.2 s"
    x["move"] = "whip to the door"; assert ST.shots(ST.read(r))[k - 1]["move"] == "whip to the door"; x.pop("move"); x["camera"] = "close, still"; assert "move" not in ST.shots(ST.read(r))[k - 1]

def test_a_great_story_is_wide_and_every_first_picture_is_bright():
    for main, wide in (("PLAYFUL", False), ("TENDER", False), ("EPIC", True), ("MYSTERY", True)):
        r = raw(); r["mood"] = {"main": main}; st = ST.read(r); k = next(i for i in ST.pictures(st) if i > 1 and ST.shots(st)[i - 1]["figures"] and not ST.shots(st)[i - 1].get("part")); w = SP.picture_words(st, k); assert ("clear to the horizon" in w) is wide and ("softly blurred" in w) is not wide and SP.LIGHT[main] in w
        one = SP.picture_words(st, 1); assert "dusk" not in one and "long soft shadows" not in one and any(t in one.lower() for t in ("bright", "gold light"))

def test_somebody_who_is_due_to_come_in_may_come_in():
    st = ST.read(raw()); k = next(i for i in ST.filmed(st) if ST.shots(st)[i - 1]["figures"]); x = ST.shots(st)[k - 1]; x["act"] = "She lifts the cup."; x["end"] = "The cup is at her lips."; assert "nothing comes in from the edges" in SP.clip_words(st, k)
    x["act"] = "A goat bursts in through the door."; assert "comes in from the edges" not in SP.clip_words(st, k)
    x["act"] = "His huge hand comes up and waves."; assert "comes in from the edges" not in SP.clip_words(st, k)
    x["act"] = "Then a big shadow falls over his seat."; assert "comes in from the edges" not in SP.clip_words(st, k)
    for act in ("One heel comes up all the same.", "White sheets of paper fly up.", "White sheets of paper fly through the air.", "Coffee jumps out of the cup."): x["act"] = act; assert "nothing comes in from the edges" in SP.clip_words(st, k), act      # it was in the picture already; the shoe film's paid clips 14 and 15 keep their words


# ------------------------------------------------------------------ the music, tried both ways
@pytest.mark.parametrize("n, how", [(1, ""), (2, ""), (3, ""), (4, "turn"), (5, "first beat"), (6, "turn"), (7, "")])
def test_films_four_to_six_try_where_the_music_begins(n, how, monkeypatch):
    monkeypatch.setattr(ST, "films_n", lambda: n - 1); sc = ST.story("SH1"); st = sc["story"]; assert st.get("music_from", "") == how and any(x.startswith("music:") for x in sc["story_notes"]) is bool(how) and (f"music: from the {how}" in ST.rows()[-1]["note"]) is bool(how)
    ks = range(1, len(st["beats"]) + 1); own = [b["sound"]["music"] for b in st["beats"]]; got = [SS.music_at(st, k) for k in ks]
    if how == "first beat": assert got[0] == "bed" and "out" not in got[:next((i for i, m in enumerate(own) if m != "out"), len(own))]
    else: assert got == own or how == "turn" and own[0] != "out" and got[0] == "out"


# ------------------------------------------------------------------ the first picture nobody understood (the refused film itself: tests/test_refused_24dec.py)
def test_no_story_is_passed_over_for_its_first_picture_and_his_ideas_are_still_counted():
    assert not any(hasattr(ST, n) for n in ("FIRST_MISSES", "missed")) and not hasattr(SH, "UNSEEN")
    assert ST._tried("nobody") == 0 and isinstance(ST._films(), list) and (ST.open_idea() is None or ST.open_idea()["id"])
