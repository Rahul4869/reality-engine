"""1 Jan 2027: the scenes of a film's little stories are staged so that they also stand whole in an upright picture: said before the film is painted, kept with the scene, never more than two in a row. Offline, WI_FAKE=1."""
import copy
import pytest
from whatifs import comicwrite as CW, flowplan as FP, scenecut as SC
from tests.test_flowplan_30dec import LINES, PEOPLE, Purse, answer, clock_of, paper, times_of


def staged(marks, ask=None):
    rows, clock, asked = paper(), clock_of(), []; scenes = FP.for_phone(FP.cut(rows, times_of(clock), clock), marks)
    def door(role, prompt, system="", **k):
        asked.append((system, prompt)); d = answer(prompt)
        for x in d["scenes"]: x["mid"] = [.35, .65]
        return ask(d) if ask else d
    return scenes, FP.direct(rows, times_of(clock), clock, Purse(), door, scenes=scenes), asked


def test_a_storys_scenes_are_staged_for_the_phone_too_but_never_its_first_and_never_three_in_a_row():
    scenes, made, asked = staged([{"first": 1, "last": len(LINES) - 2}]); up = [bool(s.get("upright")) for s in scenes]; inside = [k for k, s in enumerate(scenes) if any(1 <= n - 1 <= len(LINES) - 2 for n in s["lines"])]
    assert any(up) and not up[inside[0]] and not any(all(up[k:k + 3]) for k in range(len(up))) and [bool(s.get("upright")) for s in made["scenes"]] == up
    assert all(s["upright"] == {"mid": [.35, .65]} for s in made["scenes"] if s.get("upright")) and all(FP.UPRIGHT in system for system, _p in asked) and sum(p.count('"upright": true') for _s, p in asked) == sum(up)
    shots = FP.shots({**made, "people": made["people"]}, {FP.field(s["n"]): {"pic": f"{s['n']}.png"} for s in made["scenes"]}); assert [s["flow"].get("upright") for s in shots] == [s.get("upright") for s in made["scenes"]]


def test_two_stories_side_by_side_give_no_three_in_a_row():
    scenes, _made, _a = staged([{"first": 0, "last": 5}, {"first": 4, "last": len(LINES) - 1}]); up = [bool(s.get("upright")) for s in scenes]; assert any(up) and not any(all(up[k:k + 3]) for k in range(len(up)))


@pytest.mark.parametrize("mid, wide, kept", [([.3, .7], True, {"wide": True}), ([.7, .3], None, {}), (["left", "right"], None, {}), (None, None, {}), ([.2, 1.4], None, {}), ([.2, .5], False, {"mid": [.2, .5]})])
def test_what_he_did_not_say_is_not_guessed(mid, wide, kept):
    def ask(d):
        for x in d["scenes"]: x["mid"] = mid; x["wide"] = wide
        return d
    _s, made, _a = staged([{"first": 1, "last": 9}], ask); got = [s["upright"] for s in made["scenes"] if "upright" in s]; assert got and all(g == kept for g in got)


def test_without_little_stories_the_director_hears_what_he_always_heard():
    _s, made, asked = staged([]); assert not any("upright" in s for s in made["scenes"]) and not any(FP.UPRIGHT in system or '"upright"' in p for system, p in asked)


def test_the_little_stories_are_asked_once_and_kept_for_the_shorts(monkeypatch):
    asked = []; monkeypatch.setattr(SC, "marks_on", lambda: True); monkeypatch.setattr(SC, "marks_of", lambda *a, **k: asked.append(1) or [{"first": 1, "last": 4}])
    assert SC.marks_kept({}, {}, "FILMX", "t") == SC.marks_kept({}, {}, "FILMX", "t") == [{"first": 1, "last": 4}] and asked == [1] and SC._state("FILMX")["marks"] == [{"first": 1, "last": 4}]
    monkeypatch.setattr(SC, "marks_of", lambda *a, **k: []); assert SC.marks_kept({}, {}, "FILMY") == [] and "marks" not in SC._state("FILMY")      # nothing could be asked: its Shorts ask in their own time
    monkeypatch.setattr(SC, "marks_of", lambda *a, **k: 1 / 0); assert SC.marks_kept({}, {}, "FILMZ") == []


def test_the_switch_is_its_own_cell_and_ships_on(setting):
    from whatifs import core
    assert core.DEFAULTS["PHONE_STAGE_ON"][0] == "TRUE" and FP.upright_on(); setting("PHONE_STAGE_ON", "FALSE"); assert not FP.upright_on()
    setting("PHONE_STAGE_ON", "TRUE"); setting("OWN_SCENES_ON", "FALSE"); assert FP.upright_on()      # the older cell OWN_SCENES_ON (own stage scenes, 27 Dec) has no say here
