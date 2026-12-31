"""1 Jan 2027, WHO WATCHES US (the study of our viewer): the orders to our writers speak to him, and no order says two things. Offline, made-up examples only."""
import json
import pytest
from whatifs import comicfilm as CF, comicidea as CI, comicwrite as CW, core, filmlaws as FL, ladder as LAD, scenecut as SC, setplan as SPL, telling as TL, tellkind as TK
from tests import test_told_days_30dec as DAYS, test_travelwords_1jan as TRAVEL

NOW = core.parse_iso("2027-01-01T00:00:00Z")
TEEN = {"age": "teen", "sex": "her", "day": "school", "home": "a flat"}


@pytest.fixture
def painted(setting):
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON"): setting(k, "TRUE")


def test_every_step_works_for_the_same_man_home_from_work(painted):
    assert "a man of 25 to 34, home from work, tired" in TK.ANY and "when the hero begs or explains twice" in TK.ANY and "scrolls at night" not in TK.ANY
    assert TK.one() == "THE ONE VIEWER. " + TK.ANY and TK.MOST_OFTEN not in TK.one()
    for k in TK.blocks(): said = TK.one({"tell_kind": k}, be=True); assert said.endswith(TK.MOST_OFTEN) and said.count("Most often") == 1 and TK.viewer({"tell_kind": k}) in said, k


def test_the_new_hero_is_a_grown_up_and_may_be_one_twice_running():
    ask = CW._hero_ask([TEEN]); assert '"age": "adult|old"' in ask and "always a grown-up" in ask and "first of all his day and his home" in ask and "age or sex from the last one" not in ask
    man = {"age": "adult", "sex": "him", "day": "drives a night bus", "home": "a room over a bakery"}; other = dict(man, day="mends lifts", home="a houseboat")
    assert CW._hero_kind_faults(other, [man]) == [] and "too like one of the last four" in CW._hero_kind_faults(dict(man, home="a houseboat"), [man])[0]


def test_an_older_paper_with_a_teen_in_it_stays_ready_and_its_hero_is_still_read(painted):
    p = {"id": "SCOLD", "title": "T", "step": "ready", "told_by": "ab6f1772", "hero_kind": TEEN}; SPL._row(CF.PAPER, "SCOLD", NOW, json=json.dumps(p))
    assert CF.old_paper(p) == "" and TL.mark() == "ab6f1772" and CW._hero_history("SCNEW") == [TEEN]


def test_nobody_young_is_in_danger_or_in_love_and_family_is_allowed():
    said = TK.HE_IS_IN_IT; assert "nobody under 18 is in danger or in love; where years pass, they begin at eighteen or later." in said["he_story"] and TK.HE_IS_IN_IT["he_story"] in TK.for_step("X", "telling") or not TK.one()
    for k in ("he_idea", "he_judge"): assert "a family matter" not in said[k] and "a family quarrel he only watches" in said[k]
    assert "A brother, a father or a friend HE can lose is his own wish." in said["he_idea"] and "somebody under 18 is in danger or in love" in TL.KIDS_ASK


def test_the_shelf_of_wishes_is_grown_up_and_as_long_as_it_was():
    w = CI.OWN_WISHES; assert len(w) == len(set(w)) == 54 and all(len(x.split()) <= CI.WISH_WORDS for x in w)
    assert not {"to meet yourself as a child", "to be small enough to hide anywhere", "to give the poor what the rich stole", "to find everything you ever lost", "to walk through the dream of another person", "to grow as tall as a mountain"} & set(w)
    assert {"to be missed by everyone who used you", "to have one who stays when everyone leaves", "to be the strong one nobody suspects", "to stay ordinary to one old friend", "to choose how your own story ends", "to win your father one more good year", "to never need sleep again"} <= set(w)
    assert "say the grown wish under it" in CI.WISH_SYSTEM


def test_the_teller_changes_too_and_no_film_drops_off_the_list():
    for n in range(12): SPL._row(CI.REC, f"SC{n:02d}", core.parse_iso(f"2026-12-{n + 1:02d}T00:00:00Z"), title=f"What If You Could Hear Lamp {n}", json=json.dumps({"id": f"SC{n:02d}", "title": f"What If You Could Hear Lamp {n}"}))
    said = TL._before("SCNEW"); assert TL.ANOTHER_TELLER in said and said.count("\n- ") == TL.BEFORE_N and len(said) <= TL.BEFORE_MOST == 560 + len(TL.ANOTHER_TELLER)


def test_the_plot_writer_hears_what_he_says_to_himself(painted):
    seen = []
    def ask(role, prompt, **kw): seen.append(prompt); raise CW.Held("money: enough heard")
    idea = {"title": "T", "wish": "to be heard", "own": "I want them to notice when I leave"}
    for i in (idea, dict(idea, own="")):
        with pytest.raises(CW.Held): CW.spine_step(i, CW.Purse("OWN", lambda ep: 0.0, 0, 1e9), ask, CW.Book("OWN", str(core.WORK) + "/own" + str(bool(i["own"]))))
    assert "wish: to be heard\nwhat he says to himself (the dare and the send-on moment touch THIS): I want them to notice when I leave" in seen[0] and "what he says to himself" not in seen[1]


def test_a_power_film_has_a_second_door(painted):
    said = TK.hook({"tell_kind": "POWER"}); assert "everybody who ever looked down on me should see me now. Or: they used what I can do and never asked about me" in said and "Never the same door twice running." in said


def test_the_pick_of_the_scenes_keeps_the_last_turn_for_the_film():
    assert len(SC.LOOK_SYS) <= 232 and "never the film's last turn" in SC.LOOK_SYS and "a face that hides one truth" in SC.LOOK_SYS


def test_under_a_little_story_stands_the_deal_of_its_film():
    TRAVEL.film(); r = dict(TRAVEL.scene(1), hook="story", hook_line="The kettle sings over the garden."); assert LAD.own_text(r).split("\n")[0] == f'"The kettle sings over the garden." {TRAVEL.QUESTION}'


def test_a_film_without_a_deal_keeps_the_old_question():
    TRAVEL.film({"title": TRAVEL.TITLE, "dare": TRAVEL.OLD}); r = dict(TRAVEL.scene(1), hook="story", hook_line="It sings."); assert LAD.own_text(r).split("\n")[0] == '"It sings." What would you do here?'
    assert LAD.own_text(dict(r, id="SHOWN1", slate="", turns="")).split("\n")[0].endswith("What would you do here?")


def test_the_listeners_score_stands_on_the_finished_paper(tmp_path, setting):
    got, _steps, book = DAYS.written(DAYS.IDEAS[0], tmp_path, setting); n = got["paper"].get("listener"); assert n == TL.listened(book) and (n is None or type(n) is int and 0 <= n <= 10)
    assert "listener" in got["paper"]


# ------------------------------------------------------------------ what only the voice reads: "huge" and "ear" (comicfilm._story)
def _people(more, i=1):
    from tests.test_comicwrite import spine
    d = spine(); d["people"][i].update(more); return d


@pytest.mark.parametrize("read", [CW.read_spine, CW.read_plot])
def test_a_sea_god_is_huge_and_an_ordinary_person_never_is(read, setting):
    [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON")]
    assert read(_people({"name": "The god of the sea", "huge": True}))["people"][1]["huge"] is True
    for no in (False, "", "no", None, 0): assert "huge" not in read(_people({"huge": no}))["people"][1], no
    assert '"huge": true for a being far larger than a human' in CW.SPINE and "only where needed, else left out" in CW.SPINE and "huge" not in CW.SPINE_KEYS


@pytest.mark.parametrize("read", [CW.read_spine, CW.read_plot])
def test_a_hard_name_is_spelt_for_the_ear_and_mia_never_is(read, setting):
    [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON")]
    got = read(_people({"name": "Oruzai", "ear": "Oh-ROO-zye"}))["people"][1]; assert got["ear"] == "Oh-ROO-zye" and got["name"] == "Oruzai"
    for no in ("Mia", "MIA", "Mi-a", "", None, 5, "say it softly: Mee-a!"): assert "ear" not in read(_people({"name": "Mia", "ear": no}))["people"][1], no
    assert '"ear": "the name as it is said aloud, where an English voice would say it wrong' in CW.SPINE


def test_a_plot_without_them_is_read_as_before(setting):
    [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON")]
    from tests.test_comicwrite import spine
    assert not {"huge", "ear"} & {k for p in CW.read_spine(spine())["people"] for k in p} and CW.read_plot(spine())["people"] == CW.read_spine(spine())["people"]
