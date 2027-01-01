"""RULES 49 to 52 (30 Dec 2026, the checker's look at the open gates): two listeners in a row are the story's gate, before a voice or a picture is bought; what two readers told differently reaches the teller;
a mend nobody can place wipes nothing out; three unreadable replies stop the day; a Short can still be cut from a film whose rows are plain."""
import copy
import json
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, scenecut as SC, telling as TL
from tests.test_comicwrite import spine as make_spine

YES = {"stop": "", "why": "", "know": "more", "clear": True, "stay": True}


def cells(setting):
    setting("COMIC_DRAWER", "stage"); setting("TELLING_ON", "TRUE"); setting("PAINTED_ON", "TRUE"); setting("PROMISE_ON", "FALSE")


def listened(tmp_path, setting, *answers):
    cells(setting); text = " ".join(["It"] + ["goes"] * (TL.shortest_words() + 20) + ["on."]); said = list(answers); steps = []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        steps.append(step)
        if step == "telling": return json.dumps({"telling": text})
        if step == "telling_reader": return json.dumps(said.pop(0))
        return json.dumps({"old": "It goes", "new": "Now it goes"})
    return TL.tell({"title": "t", "wish": "w"}, make_spine(), CW.Purse("T49", spent=lambda ep: 0.0, keep=0.0, stop=9999.0), ask, CW.Book("T49", work=str(tmp_path))), steps


def test_a_story_its_listener_holds_is_heard_once(tmp_path, setting):
    got, steps = listened(tmp_path, setting, YES); assert steps == ["telling", "telling_reader"] and got.startswith("It goes")


def test_a_story_two_listeners_cannot_follow_ends_before_a_voice_is_bought(tmp_path, setting):
    with pytest.raises(CW.Held, match="two in a row"): listened(tmp_path, setting, dict(YES, clear=False, why="I am lost"), dict(YES, clear="false"))


def test_an_opinion_of_two_listeners_ends_no_story(tmp_path, setting):      # 30 Dec 2026, his word: a bad check throws excellent things away
    got, steps = listened(tmp_path, setting, dict(YES, stay=False), dict(YES, stay="false")); assert got.startswith("Now it goes")
    assert steps == ["telling", "telling_reader", "telling_mend", "telling_reader", "telling_mend"]      # 1 Jan 2027: what the second one names is mended once too; still two listeners, still no end of the story, and no asking without end


@pytest.mark.parametrize("second", [YES, "nobody can read this"])
def test_one_no_gets_one_mend_and_a_second_listener_and_goes_on(tmp_path, setting, second):
    got, steps = listened(tmp_path, setting, dict(YES, clear=False), *([second] * 2)); assert got.startswith("Now it goes")
    assert steps[:4] == ["telling", "telling_reader", "telling_mend", "telling_reader"]


def test_a_telling_no_voice_can_hold_is_held_before_the_voice(tmp_path, setting, monkeypatch):
    monkeypatch.setattr(CW, "seconds", lambda: (1.0, 4.0))
    with pytest.raises(CW.Held, match="before any voice"): listened(tmp_path, setting, YES)


def test_seven_scenes_without_a_number_wipe_no_plot_out():
    old = make_spine(); old["scenes"] = [dict(copy.deepcopy(old["scenes"][0]), what=f"deed {i}") for i in range(14)]; some = [{"what": f"new {i}"} for i in range(7)]
    with pytest.raises(ValueError, match="number"): CW._laid_on(old, {"scenes": some})
    whole = CW._laid_on(old, {"scenes": [{"what": f"new {i}"} for i in range(12)]}); assert len(whole["scenes"]) == 12
    laid = CW._laid_on(old, {"scenes": [dict(s, n=i + 1) for i, s in enumerate(some)]}); assert len(laid["scenes"]) == 14 and laid["scenes"][6]["what"] == "new 6" and laid["scenes"][7]["what"] == "deed 7"


def test_a_loss_written_as_a_sentence_is_the_loss(setting):
    cells(setting); d = make_spine(); d["gives_up"] = "his own voice"
    got = CW.read_plot(d); assert got["gives_up"]["what"] == "his own voice"
    CW.agree(got, [{"rule": got["rule"], "loss": "his own voice"}] * 2)


@pytest.mark.parametrize("how, step", [("broken: spine could not be read twice: no JSON", "spine could not be read twice"), ("broken: a job ended in its writing", ""), ("refused: the strangers still differ", "strangers")])
def test_an_unreadable_reply_counts_for_the_stop_after_three_and_a_killed_job_does_not(how, step):
    assert CF._step_of(how) == step


def test_a_short_can_be_cut_from_plain_rows_and_a_stage_film_still_needs_a_deed(setting):
    setting("MOVE_LAW_ON", "TRUE"); rows = [{"kind": "scene", "who": [{"person": "hero", "action": "idle"}], "beats": []}] * 3
    assert not SC._all_tell(rows, [0, 1], {}) and SC._all_tell(rows, [0, 1], {"rows_by_code": True})
    assert not SC._all_tell(rows, [0, 1], {"rows_by_code": True, "told": {"0": "x"}})      # what the viewer named still rules
