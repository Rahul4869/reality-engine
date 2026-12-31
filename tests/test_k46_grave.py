"""K46 (2): a grave fault the program saw is never posted: made again on two days, on the third told by the view beside it, else private; a small one is noted and the film goes out. See docs/CURRENT/SYSTEM.md."""
import copy, datetime as dt

import pytest

from whatifs import comiccheck as CC, comicfilm as CF, core, eyemend as EYE, governor as G, notify as NT, paintalive as PA, release as REL, setfilm as SF
from tests.test_k46_nothing_stands import drawn, known_for, view
from tests.test_m14_stranger_mends import FID, eye, make, paper, said      # noqa: F401 (fixture)
from tests.test_paintfilm_28dec import NOW, clean_paint, road      # noqa: F401 (fixtures)

GRAVE = {"second": 9.0, "wrong": "extra head or arm", "instead": "one head"}      # the shot at 9 s is drawn visibly anew by the stand-in painter
SMALL = {"second": 9.0, "wrong": "wrong mood", "instead": "soft"}
THUD = {"second": 12.3, "wrong": "silent blow", "instead": "a heavy thud"}      # it changes the film's bytes: the stand-in's redrawn shots alone do not


@pytest.fixture
def told(monkeypatch):
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append((kind, str(k.get("dedupe_key")), text)))
    return lambda: [t for _k, key, t in sent if key.startswith("grave|")]


def posted(): return [r for r in core.store().rows("Specials") if str(r.get("id")) == FID]


def again(road): return CF.make(CF.current(), road.wd, NOW)


def test_the_eye_can_name_the_grave_faults_and_they_come_first():
    for w in CC.GRAVE_WRONG: assert w in CC.STRANGER_Q, w
    got = CC.read_moments([{"second": k, "wrong": "too loud"} for k in range(4)] + [{"second": 9, "wrong": "Torn face."}], 18.0)
    assert len(got) == 4 and got[0]["wrong"] == "torn face" and got[0]["kind"] == "picture"
    assert [m["wrong"] for m in EYE.grave(got)] == ["torn face"] and not EYE.grave([SMALL, {"wrong": "wrong face or gesture"}, {"wrong": "looks cheap"}])      # an opinion is never grave
    flows = EYE._faults({"moments": got, "gone": 3.0}, True)
    assert flows[0]["wrong"] == "torn face"      # it is taken up first, before what makes him leave


def test_a_grave_fault_that_stays_holds_the_film_for_two_days_and_on_the_third_it_goes_on_without_that_view(eye, told, monkeypatch):
    eye.eye.answers = [said([GRAVE, THUD]), said([GRAVE])]
    with pytest.raises(CF.Waits, match="day 1 of 3"): make(eye)
    assert not posted() and len(told()) == 1 and paper()["eye"]["grave_days"] == 1 and len(eye.eye.asked) == 2
    painted = eye.ask.n("paint_shots"); eye.eye.answers = [said([GRAVE])]      # (the redrawn shot of day 2 gives the stand-in the same bytes: no new look is bought for them)
    with pytest.raises(CF.Waits, match="day 2 of 3"): again(eye)
    assert not posted() and len(told()) == 1 and eye.ask.n("paint_shots") > painted      # made again
    looked = len(eye.eye.asked); painted, dropped = eye.ask.n("paint_shots"), []
    monkeypatch.setattr(PA, "drop", lambda script, v, seconds: dropped.append(seconds) or True)
    assert again(eye)["id"] == FID
    assert dropped == [[9.0]] and posted() and eye.ask.n("paint_shots") == painted and len(eye.eye.asked) == looked and not paper().get("still")      # not made a third time


def test_where_no_view_beside_it_can_tell_it_the_film_stays_private(eye, told):
    eye.eye.answers = [said([GRAVE]), said([GRAVE]), said([GRAVE])]
    with pytest.raises(CF.Waits, match="day 1 of 3"): make(eye)
    with pytest.raises(CF.Waits, match="day 2 of 3"): again(eye)
    assert not posted()
    again(eye)      # this road's paintings have no clips: nothing can run on
    assert paper()["still"] is True and posted()


def test_a_grave_fault_mended_the_same_day_goes_out_as_before(eye, told):
    eye.eye.answers = [said([GRAVE, THUD]), said()]
    make(eye)
    assert posted() and not told() and not paper()["eye"].get("grave_days") and not paper().get("still")


def test_a_small_fault_that_stays_is_noted_and_the_film_goes_out(eye, told):
    eye.eye.answers = [said([SMALL]), said([SMALL])]
    make(eye)
    assert posted() and not told() and not paper()["eye"].get("grave_days") and not paper().get("still")


def test_a_day_of_making_it_again_is_something_new_so_the_film_is_not_given_up(monkeypatch):
    monkeypatch.setattr(SF, "_rows", lambda p: {}); t = core.now_utc(); p = {"id": "F46", "step": "sound", "eye": {}}
    for day, hours in ((1, 0), (2, 80)):
        p["eye"]["grave_days"] = day; assert not CF._dry(p, t + dt.timedelta(hours=hours)), day


# ------------------------------------------------------------------ told another way: the view is not shown, the one beside it goes on
def _painted(missing=()):
    plans = [view(0, 2.0), view(1, 1.5), view(2, 2.0)]
    painted = {"plans": plans, "shots": [{"lines": [k + 1], "t0": t0, "t1": t1} for k, (t0, t1) in enumerate(((0, 2), (2, 3.5), (3.5, 5.5)))], "alive": known_for(plans, [k for k in range(3) if k not in missing])}
    PA.lay(plans, painted["alive"])
    return {"lines": [{"say": "a"}, {"say": "b"}, {"say": "c"}], "painted": painted}


def test_the_view_with_the_fault_is_never_shown_and_its_neighbour_tells_its_words():
    script = _painted()
    assert PA.drop(script, None, [2.5]) is True
    got = drawn(script["painted"]["plans"])
    assert all(pic and pic != "fields/alive_v1.mp4" for _s, pic, _a, _b in got) and sum(s for s, *_ in got) == pytest.approx(5.5)
    once = drawn(script["painted"]["plans"]); PA.again({"id": "F"}, script, ""); assert drawn(script["painted"]["plans"]) == once      # laid again it stays out
    assert PA.share(script["painted"]["plans"], script["painted"]["alive"]) == 1.0      # and no clip is ordered for it


def test_where_nothing_beside_it_can_tell_it_nothing_is_changed():
    script = _painted(missing=(0, 2)); was = copy.deepcopy(script)
    assert PA.drop(script, None, [2.5]) is False and script == was


# ------------------------------------------------------------------ the door
@pytest.mark.parametrize("fault,status", [(GRAVE, "fail"), (SMALL, "pass")])
def test_the_door_does_not_pass_a_film_its_stranger_saw_a_grave_fault_in(monkeypatch, tmp_path, fault, status):
    film = tmp_path / "f.mp4"; film.write_bytes(b"x" * 100); digest = REL.sha(str(film))
    rec = {"looked": digest, "stranger": {"digest": digest, "said": {**said([{**fault, "kind": "picture"}]), "leave": [], "lost": []}}, "title": "t", "rows": [], "lines": []}
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(film), digest)); monkeypatch.setattr(CC, "record", lambda row, wd: rec); monkeypatch.setattr(CC, "code_faults", lambda p, r: ([], {"seconds": 60}))
    monkeypatch.setattr(CC, "_closer", lambda path, t, still, out: path); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    assert CC.verdict({"id": "S46"}, again=lambda path, prompt, ep: {"broken": [{"second": 9, "what": "the head"}]})[0] == status


@pytest.mark.parametrize("answers,status", [([{"broken": []}], "pass"), (["no", {"verdict": "?"}], "fail")], ids=["not seen", "unreadable twice"])
def test_a_grave_fault_the_stranger_alone_saw_holds_no_film_at_the_door(monkeypatch, tmp_path, answers, status):
    """One wrong look must never throw a good film away: that second is looked at once more, and what is not seen again goes into the lesson book. What nobody could look at again holds."""
    film = tmp_path / "f.mp4"; film.write_bytes(b"x" * 100); digest = REL.sha(str(film))
    rec = {"looked": digest, "stranger": {"digest": digest, "said": {**said([{**GRAVE, "kind": "picture"}]), "leave": [], "lost": []}}, "title": "t", "rows": [], "lines": []}
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(film), digest)); monkeypatch.setattr(CC, "record", lambda row, wd: rec); monkeypatch.setattr(CC, "code_faults", lambda p, r: ([], {"seconds": 60}))
    monkeypatch.setattr(CC, "_closer", lambda path, t, still, out: path); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    left, asked = list(answers), []
    def again(path, prompt, ep): asked.append(prompt); return left.pop(0)
    assert CC.verdict({"id": "S46"}, again=again)[0] == status and len(asked) == len(answers) + (status == "fail") and "extra head or arm" in asked[0] and "second 9" in asked[0]
    assert status == "fail" or any("extra head or arm" in str(r.get("lesson")) for r in core.store().rows("Lessons"))


def test_a_grave_fault_nobody_could_look_at_again_holds_the_film_at_the_door(monkeypatch, tmp_path):
    film = tmp_path / "f.mp4"; film.write_bytes(b"x" * 100); digest = REL.sha(str(film))
    rec = {"looked": digest, "stranger": {"digest": digest, "said": {**said([{**GRAVE, "kind": "picture"}]), "leave": [], "lost": []}}, "title": "t", "rows": [], "lines": []}
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(film), digest)); monkeypatch.setattr(CC, "record", lambda row, wd: rec); monkeypatch.setattr(CC, "code_faults", lambda p, r: ([], {"seconds": 60}))
    monkeypatch.setattr(CC, "_second_look", lambda *a, **k: None)      # no money or no road: no look ran
    assert CC.verdict({"id": "S46"})[0] == "fail"


def test_a_grave_fault_the_stranger_alone_saw_is_not_made_again(eye, told):
    eye.eye.answers, eye.eye.sure = [said([GRAVE])], [{"broken": []}]
    make(eye)
    assert posted() and not told() and len(eye.eye.sured) == 1 and not paper()["eye"].get("grave_days") and not paper().get("still")


@pytest.mark.parametrize("fault,dropped", [({"second": 9.0, "wrong": "looks cheap", "instead": "a lit yard"}, [[9.0]]), (SMALL, [])])
def test_a_picture_fault_that_cannot_be_made_anew_is_mended_by_the_view_beside_it(eye, told, monkeypatch, fault, dropped):
    """K46b: sound faults were always mended, picture faults only with money for new shots."""
    got = []
    monkeypatch.setattr(EYE, "_pictures", lambda p, script, v, wd, seen: p["eye"].update(unmended=True))
    monkeypatch.setattr(PA, "on_screen", lambda script, v, t: {"fields/alive_v1.mp4"}); monkeypatch.setattr(PA, "drop", lambda script, v, seconds: got.append(seconds) or False)
    eye.eye.answers = [said([fault]), said([fault])]
    make(eye)
    assert got == dropped and posted() and not told()      # a small one never holds the film; a sound fault drops no view
