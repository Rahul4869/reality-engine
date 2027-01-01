"""M14 (29 Dec 2026): the program watches its own film in motion and with sound and mends what would make a stranger leave. Painted road of test_paintfilm_28dec; the stranger is a stand-in; no key, no net."""
import copy, datetime, json, os
import pytest
import time_machine
from whatifs import comiccheck as CC, comicfilm as CF, core, models as M, paintfilm as PF, release as REL, setfilm as SF, viewer as VW
import tests.test_realwalk_28dec      # noqa: F401 (read while the real checker stands: it keeps the real prices of its looks)
from tests.test_paintfilm_28dec import NOW, Killed, clean_paint, lines9, road, script_of, seed      # noqa: F401 (road and clean_paint are fixtures)

FID = "SCM14"
REAL_VERDICT = CC.verdict
# the four faults of the practice film: a figure that slid like a cutout, one that sat in the air, a hit almost without a sound, a soft guitar under danger
FOUR = [{"second": 2.5, "kind": "picture", "wrong": "slides like a cutout", "instead": "runs with his legs"},
        {"second": 9.0, "kind": "picture", "wrong": "hangs in the air", "instead": "sits on a wall"},
        {"second": 12.3, "kind": "sound", "wrong": "silent blow", "instead": "a heavy thud as the moon hits"},
        {"second": 14.5, "kind": "sound", "wrong": "wrong mood", "instead": "tense danger music"}]


FOUR_READ = [{**m, "second": float(m["second"])} for m in FOUR]


def said(moments=(), gone=None, about="a yard that glows"):
    return {"about": about, "moments": [dict(m) for m in moments], "gone": gone}


class Eye:
    """The stand-in stranger: its answers in turn; what stood on the disk when it was first asked."""
    def __init__(self, wd):
        self.wd, self.answers, self.asked, self.first = wd, [], [], {}
        self.sure, self.sured = [], []      # the second look at a grave fault: its answers in turn (none left = it sees it too), and what it was asked

    def __call__(self, system, prompt, path, **kw):
        if "four seconds round second" in prompt:
            self.sured.append(prompt); return self.sure.pop(0) if self.sure else {"broken": [{"second": 0, "what": "it"}]}
        if not self.asked:
            for n in ("script.json", "comic.json", "voice.json"):
                with open(os.path.join(self.wd, n), encoding="utf-8") as f: self.first[n] = json.load(f)
            self.first["sha"] = REL.sha(os.path.join(self.wd, "film.mp4"))
            self.first["voice"] = REL.sha(os.path.join(self.wd, "voice.wav"))
        self.asked.append(prompt)
        a = self.answers.pop(0) if self.answers else said()
        return a() if callable(a) else a


@pytest.fixture
def eye(road, monkeypatch, setting, tmp_path):
    import sys, whatifs
    from whatifs import stagejob as SJ
    monkeypatch.setattr(SJ, "WORK", str(tmp_path / "machines"))      # every test its own drawing machines: what one drew is not on the next one's disk
    monkeypatch.setitem(sys.modules, "whatifs.comiccheck", CC); monkeypatch.setattr(whatifs, "comiccheck", CC, raising=False)      # the real one, its two looks stood in
    monkeypatch.setattr(CC, "verdict", lambda rec, path=None: ("pass", {"why": "", "faults": [], "mend": [], "not_checked": [], "digest": REL.sha(path)}))
    monkeypatch.setattr(CC, "alike", lambda row, last: [])
    stranger = Eye(road.wd); monkeypatch.setattr(M, "ask_video", stranger)
    moods = []
    real_music = CF.music
    monkeypatch.setattr(CF, "music", lambda mood, n, name: moods.append((mood, n)) or real_music(mood, n, name))
    road.eye, road.moods = stranger, moods
    return road


def make(road):
    p = CF.current() or seed(FID, road.wd, script_of(lines9()))
    try: return CF.make(p, road.wd, NOW, have={"script": {}} if not SF._rows(p) else None)
    except CF.Waits:
        return CF.make(CF.current(), road.wd, NOW)


def disk(road, name):
    with open(os.path.join(road.wd, name), encoding="utf-8") as f: return json.load(f)


def sha(road, name="film.mp4"): return REL.sha(os.path.join(road.wd, name))


def shot_at(script, v, t):
    return next(i for i, (a, b) in enumerate(PF.shot_times(script, v)) if a <= t < b)


def paper(): return next(d for _r, d in CF.papers() if d["id"] == FID)


def logged(word):
    core.flush_log(); return [r["message"] for r in core.store().rows("Run_Log") if word in r["message"]]


# ------------------------------------------------------------------ the question and its answer
def test_the_question_asks_what_a_mend_needs_in_the_allowed_words():
    q = CC.STRANGER_Q
    for w in ("slides like a cutout", "hangs in the air", "still picture", "looks cheap", "wrong face or gesture", "cannot tell what happens",
              "silent blow", "too quiet", "too loud", "wrong mood", "words not understood", "sound at the wrong moment", "four", "leave for good", "one plain sentence"):
        assert w in q, w


def test_unknown_words_and_broken_entries_are_dropped_never_a_crash():
    got = CC.stranger.__globals__["read_moments"]([
        {"second": 3, "wrong": "is purple"}, {"second": "x", "wrong": "too loud"}, {"second": 999, "wrong": "too loud"}, "junk", None, {"wrong": "too quiet"},
        {"second": 4, "kind": "sound", "wrong": "Slides like a cutout.", "instead": "walks"}, {"second": 5, "wrong": "too quiet"}], 18.0)
    assert [(m["second"], m["kind"], m["wrong"]) for m in got] == [(4.0, "picture", "slides like a cutout"), (5.0, "sound", "too quiet")]
    assert len(CC.read_moments([{"second": i, "wrong": "too loud"} for i in range(9)], 18.0)) == 4
    assert CC.read_moments("junk", 18.0) == []


# ------------------------------------------------------------------ the four faults are mended
def test_the_four_faults_are_mended_and_only_their_segments_are_drawn_again(eye):
    eye.eye.answers = [said(FOUR, gone=15), said()]
    make(eye)
    first, script, v = eye.eye.first, disk(eye, "script.json"), disk(eye, "voice.json")
    old, new = first["script.json"]["painted"]["shots"], script["painted"]["shots"]
    hit = {shot_at(first["script.json"], v, 2.5), shot_at(first["script.json"], v, 9.0)}
    assert {i for i in range(len(old)) if old[i] != new[i]} == hit
    segs = PF.segments(script, v)
    assert PF.LAST["drawn"] and {segs[i]["shot"] for i in PF.LAST["drawn"]} == hit
    assert eye.ask.n("paint_sheets") == 1 and [eye.seller.n(x) for x in ("figure of ana", "figure of ben", "faces of ana", "place of yard")] == [1, 1, 1, 1]      # no new sheet
    rec = disk(eye, "comic.json")
    before = first["comic.json"]["sounds"]
    assert any(abs(t - 12.3) < 0.05 and n == "thud" for t, n in rec["sounds"]) and not any(abs(t - 12.3) < 0.5 for t, _n in before)
    assert any(mood == "MYSTERY" for mood, _n in eye.moods) and not any(mood == "MYSTERY" for mood, _n in eye.moods[:1])
    assert sha(eye) != first["sha"] and sha(eye, "voice.wav") == first["voice"] and v == first["voice.json"]      # the clock and the voices untouched
    assert len(eye.eye.asked) == 2 and paper()["eye"]["kept"] == "mended"
    assert rec["stranger"]["digest"] == sha(eye) and rec["stranger"]["said"]["about"] == "a yard that glows"


def test_the_sound_mends_change_the_level_of_the_effect_and_the_duck(setting):
    from whatifs import eyemend as EYE
    script = {"eye_sound": [{"t": 8.3, "wrong": "silent blow", "instead": ""}, {"t": 3.0, "wrong": "too loud", "instead": ""},
                            {"t": 13.0, "wrong": "sound at the wrong moment", "instead": ""}, {"t": 6.2, "wrong": "words not understood", "instead": ""}]}
    got = EYE.effects(script, [{"t": 8.4, "name": "thud", "gain": 1.0}, {"t": 3.1, "name": "slap", "gain": 1.0}, {"t": 15.0, "name": "bell", "gain": 1.0}])
    by = {e["name"]: e for e in got}
    assert len(got) == 3 and by["thud"]["gain"] == 2.0 and by["slap"]["gain"] == 0.5 and by["bell"]["t"] == 13.0      # a blow almost without a sound is made louder, not doubled
    lines = [{"place": x} for x in ("yard", "pier", "pier", "yard")]
    clock = {"words": [{"t0": 2.0 * i, "t1": 2.0 * i + 1} for i in range(4)], "lines": [{"first": i, "last": i} for i in range(4)]}
    assert EYE.scene({"lines": lines}, clock, 4.5, 8.0) == (2.0, 6.0)      # the bed's mood changes for that scene alone
    v = {"units": [{"line": 2, "start": 4.0, "end": 5.6}, {"line": 3, "start": 6.0, "end": 7.6}]}
    assert EYE.ducks(script, v) == {3: 4.0}


def test_only_a_silent_blow_adds_a_sound_and_only_the_effect_at_that_second_is_the_one_meant():
    from whatifs import eyemend as EYE
    hits = [{"t": 5.0, "name": "bell", "gain": 1.0}]
    assert EYE.effects({"eye_sound": [{"t": 9.0, "wrong": "too quiet", "instead": "louder"}]}, hits) == hits      # there is no effect to raise: a thud is not made up
    got = EYE.effects({"eye_sound": [{"t": 6.5, "wrong": "silent blow", "instead": "a splash"}]}, hits)
    assert got[0] == hits[0] and (got[1]["t"], got[1]["name"]) == (6.5, "splash")      # the bell 1.5 s before is another moment


def test_the_better_film_is_kept_when_the_second_is_worse(eye):
    eye.eye.answers = [said(FOUR, gone=15), said(FOUR[:1], gone=5)]
    make(eye)
    first = eye.eye.first
    assert sha(eye) == first["sha"] and disk(eye, "comic.json")["sounds"] == first["comic.json"]["sounds"]
    assert disk(eye, "script.json")["painted"]["shots"] == first["script.json"]["painted"]["shots"] and "eye_sound" not in disk(eye, "script.json")
    assert paper()["eye"]["kept"] == "first" and disk(eye, "comic.json")["stranger"] == {"digest": first["sha"], "said": {"about": "a yard that glows", "leave": [], "lost": [], "moments": FOUR_READ, "gone": 15.0, "viral": None, "thing": "", "thing_at": None, "send": None}}      # RULES 15 (V1): the one question also asks what the viewer asks
    lame = [r["lesson"] for r in core.store().rows("Lessons") if r["lesson"].startswith("lame: ")]
    assert any("slides like a cutout" in x for x in lame) and any("wrong mood" in x for x in lame)


@pytest.mark.parametrize("second, kept", [(said(FOUR[:1], gone=15), "mended"), (said(FOUR, gone=16), "mended"), (said(FOUR, gone=15), "first"), (said(FOUR[:3], gone=15), "mended"), (said([], gone=14), "first"), (said(FOUR[:2], gone=None), "mended"), (None, "first")])      # None = nobody compared them: the first stays (mend 7, 1 Jan 2027)
def test_later_leaving_wins_then_fewer_faults(eye, second, kept):
    eye.eye.answers = [said(FOUR[:3], gone=15), second]
    make(eye)
    assert paper()["eye"]["kept"] == kept
    assert (sha(eye) == eye.eye.first["sha"]) == (kept == "first")


# ------------------------------------------------------------------ a killed job
def test_killed_after_the_look_it_goes_on_and_pays_nothing_twice(eye, monkeypatch):
    eye.eye.answers = [said(FOUR, gone=15), said()]
    real = SF._store
    def die(p, what, *a, **k):
        if what == "eyefirst": raise Killed()
        return real(p, what, *a, **k)
    monkeypatch.setattr(SF, "_store", die)
    with pytest.raises(Killed): make(eye)
    assert len(eye.eye.asked) == 1
    monkeypatch.setattr(SF, "_store", real)
    mends = []; replan = PF.replan
    monkeypatch.setattr(PF, "replan", lambda *a, **k: mends.append(1) or replan(*a, **k))
    make(eye)
    assert len(eye.eye.asked) == 2 and mends == [1] and paper()["eye"]["kept"] == "mended"


def test_killed_in_the_second_look_nobody_compared_them_and_the_first_film_stays(eye):
    def die(): raise Killed()
    eye.eye.answers = [said(FOUR, gone=15), die]
    with pytest.raises(Killed): make(eye)
    for n in ("film.mp4", "comic.json", "script.json"): os.remove(os.path.join(eye.wd, n))      # the next job has another machine: everything comes back from the Drive
    make(eye)
    assert len(eye.eye.asked) == 2 and sha(eye) == eye.eye.first["sha"] and disk(eye, "script.json")["painted"]["shots"] == eye.eye.first["script.json"]["painted"]["shots"]      # the look is not paid twice, and what nobody compared is not kept (mend 7, 1 Jan 2027)
    assert paper()["eye"]["kept"] == "first"


def test_the_painted_mend_leaves_the_checks_money_alone(eye, monkeypatch):
    kept = []
    real = PF._purse
    monkeypatch.setattr(PF, "_purse", lambda p, after="voice", extra=0.0: (kept.append(extra), real(p, after, extra))[1])
    eye.eye.answers = [said(FOUR[:2], gone=15), said()]
    make(eye)
    assert kept and kept[-1] >= CF.look_inr(18.0, own=True)      # the shots writer's purse keeps the check still to come


def test_killed_in_the_paid_mend_ask_it_is_not_asked_again(eye, monkeypatch):
    eye.eye.answers = [said(FOUR, gone=15), said()]
    real = PF.replan
    monkeypatch.setattr(PF, "replan", lambda *a, **k: (_ for _ in ()).throw(Killed()))
    with pytest.raises(Killed): make(eye)
    monkeypatch.setattr(PF, "replan", lambda *a, **k: pytest.fail("the shots were asked a second time"))
    make(eye)
    assert len(eye.eye.asked) == 2 and sha(eye) != eye.eye.first["sha"]      # the sound is mended, the film goes on


def test_killed_in_the_look_itself_nothing_is_held_and_nothing_paid_twice(eye):
    def die(): raise Killed()
    eye.eye.answers = [die]
    with pytest.raises(Killed): make(eye)
    row = make(eye)
    assert row and len(eye.eye.asked) == 1 and disk(eye, "comic.json")["stranger"] == {"digest": sha(eye), "said": {}}


# ------------------------------------------------------------------ no room, no answer, garbage
def test_no_room_in_the_purse_the_film_goes_on_as_today_with_one_line(eye, monkeypatch, setting):
    from whatifs import eyemend as EYE
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    monkeypatch.setattr(CF, "stop", lambda p, after="": 1.0)
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json"); was = sha(eye)
    eye.eye.asked.clear()      # RULES 15 (V1): the film made above had its one viewer
    assert EYE.step(p, script, v, eye.wd) is None and eye.eye.asked == [] and sha(eye) == was and len(logged("stranger's eye")) == 1


def test_when_only_one_look_fits_the_second_is_dropped_never_the_first(eye, monkeypatch, setting):
    from whatifs import eyemend as EYE
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    spent = [0.0]
    monkeypatch.setattr(CF, "_had", lambda fid: spent[0]); monkeypatch.setattr(CF, "stop", lambda p, after="": 150.0)
    monkeypatch.setattr(CC, "watch_inr", lambda sec, usual=False: 100.0); monkeypatch.setattr(PF, "_ask_most", lambda *a, **k: 1.0)
    def first():
        spent[0] += 100.0; return said(FOUR, gone=15)
    eye.eye.answers = [first]; del eye.eye.asked[:]
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json")
    assert EYE.step(p, script, v, eye.wd) is not None
    assert len(eye.eye.asked) == 1 and p["eye"]["kept"] == "first" and p["eye"]["unjudged"] and len(logged("second look is dropped")) == 1      # mend 7: what nobody compared is not kept


@pytest.mark.parametrize("answer", [None, "blah", [], {"about": ""}, {"about": "x", "moments": "junk", "gone": "soon"},
                                    {"about": "x", "moments": [{"second": 3, "wrong": "is purple"}], "gone": 4}, {"about": "x", "leave": [{"second": "?"}]}])
def test_a_dead_service_or_garbage_changes_nothing_and_holds_nothing(eye, answer):
    eye.eye.answers = [answer]
    row = make(eye)
    assert row and sha(eye) == eye.eye.first["sha"] and len(logged("stranger's eye")) <= 1
    assert len(eye.eye.asked) == (2 if answer is None else 1)      # RULES 15 (V1): nothing answered, nothing paid: the one viewer asks of the finished film


def test_a_stranger_that_raises_never_stops_the_film(eye):
    def boom(): raise RuntimeError("the service is dead")
    eye.eye.answers = [boom]
    assert make(eye)


def test_a_mend_that_breaks_keeps_the_first_film(eye, monkeypatch):
    eye.eye.answers = [said(FOUR, gone=15)]
    real = PF.film
    def film(*a, **k):
        if eye.eye.asked: raise RuntimeError("the drawer broke")
        return real(*a, **k)
    monkeypatch.setattr(PF, "film", film)
    assert make(eye)
    assert sha(eye) == eye.eye.first["sha"] and disk(eye, "script.json")["painted"]["shots"] == eye.eye.first["script.json"]["painted"]["shots"]


def test_off_nothing_is_asked(eye, setting):
    setting("STRANGER_MENDS_ON", "FALSE")
    assert core.DEFAULTS["STRANGER_MENDS_ON"][0] == "TRUE"
    make(eye)
    assert not (paper().get("eye") or {}).get("asked") and len(eye.eye.asked) == 1      # RULES 15 (V1): the mend step asks nothing; the one viewer of the finished film still asks once


# ------------------------------------------------------------------ the door
def test_the_door_does_not_ask_again_for_the_same_bytes(eye, monkeypatch):
    eye.eye.answers = [said(FOUR[2:3], gone=15), said(about="a mended yard")]
    row = make(eye)
    monkeypatch.setattr(CC, "code_faults", lambda p, rec: ([], {"seconds": rec["seconds"]}))
    never = lambda *a, **k: pytest.fail("the same film was paid for twice")
    status, ev = REAL_VERDICT(row, os.path.join(eye.wd, "film.mp4"), see=never, watch=never)
    assert status == "pass" and ev["stranger"]["about"] == "a mended yard", ev
    assert "a stranger: a mended yard" in next(r for r in core.store().rows("Specials") if r["id"] == FID)["checks"]


# ------------------------------------------------------------------ not painted
def test_a_film_that_is_not_painted_has_its_sound_mended_and_its_pictures_noted(eye, setting, monkeypatch):
    from whatifs import eyemend as EYE, comicshots as CS
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json")
    script.pop("painted"); script["drawer"] = "cutout"; script["pictures"] = []
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: None)
    eye.eye.answers = [said(FOUR, gone=15), said()]; del eye.eye.asked[:]
    monkeypatch.setattr(PF, "replan", lambda *a, **k: pytest.fail("no painted mend for a film that is not painted"))
    made = EYE.step(p, script, v, eye.wd)
    assert made and any(abs(t - 12.3) < 0.05 and n == "thud" for t, n in made["sounds"]) and p["eye"]["kept"] == "mended"


def test_on_our_stage_the_picture_fault_goes_to_the_viewers_stage_mend(eye, setting, monkeypatch):
    from whatifs import eyemend as EYE
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json")
    script.pop("painted"); script["drawer"] = "stage"
    mended = []
    monkeypatch.setattr(CF, "mend", lambda p, s, ev, wd: mended.extend(ev["mend"]) or 0.0)
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: None); monkeypatch.setattr(CF, "sound", lambda *a, **k: {"path": os.path.join(eye.wd, "film.mp4"), "sounds": [], "missed": [], "heard": ""})
    monkeypatch.setattr(CF, "record", lambda p, s, v, made: {"sounds": [], "missed": []})
    eye.eye.answers = [said(FOUR[:2], gone=15), said()]; del eye.eye.asked[:]
    EYE.step(p, script, v, eye.wd)
    assert sorted({m["scene"] for m in mended}) == [1, 4], mended      # the rows on screen at 2.5 s and 9.0 s


def test_every_kept_step_can_still_be_fetched_by_the_next_job(eye):
    eye.eye.answers = [said(FOUR, gone=15), said()]
    make(eye)
    d = os.path.join(eye.wd, "again"); os.makedirs(d)
    assert set(SF._back(CF.current(), d)) >= {"film", "script", "eyefirst"}


def test_a_stage_film_that_waits_for_its_machines_is_mended_once(eye, setting, monkeypatch):
    from whatifs import eyemend as EYE
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json")
    script.pop("painted"); script["drawer"] = "stage"
    mended, draws = [], []
    def scenes(*a, **k):
        draws.append(1)
        if len(draws) == 1: raise CF.Waits("its pictures are being drawn")
    monkeypatch.setattr(CF, "mend", lambda p, s, ev, wd: mended.append(ev["mend"]) or 0.0)
    monkeypatch.setattr(CF, "scenes", scenes); monkeypatch.setattr(CF, "sound", lambda *a, **k: {"path": os.path.join(eye.wd, "film.mp4"), "sounds": [], "missed": [], "heard": ""})
    monkeypatch.setattr(CF, "record", lambda p, s, v, made: {"sounds": [], "missed": []})
    eye.eye.answers = [said(FOUR[:2], gone=15), said()]; del eye.eye.asked[:]
    with pytest.raises(CF.Waits): EYE.step(p, script, v, eye.wd)
    asked = len(mended)
    assert EYE.step(p, script, v, eye.wd) is not None and len(mended) == asked and len(draws) == 2 and len(eye.eye.asked) == 1      # the same bytes (stood-in sound): no second look


def test_the_painter_is_asked_only_where_every_part_fits(eye, monkeypatch, setting):
    from whatifs import eyemend as EYE, paintplan as PP
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr(CF, "stop", lambda p, after="": 300.0)
    monkeypatch.setattr(PF, "ask_usual", lambda step: 90.0); monkeypatch.setattr(PF, "shot_parts", lambda lines=None: 4)      # 3 x 90 and the fourth at its most: over what is left
    monkeypatch.setattr(PF, "replan", lambda *a, **k: pytest.fail("asked without room for every part"))
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json")
    eye.eye.answers = [said(FOUR[:2], gone=15), said()]; del eye.eye.asked[:]
    assert EYE.step(p, script, v, eye.wd) is None and p["eye"]["kept"] == "first" and len(eye.eye.asked) == 1
    assert any("slides like a cutout" in r["lesson"] for r in core.store().rows("Lessons"))      # what was not mended stays in the lesson book


def test_where_new_shots_do_not_fit_the_sound_is_still_mended(eye, monkeypatch, setting):
    from whatifs import eyemend as EYE
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr(CF, "stop", lambda p, after="": 300.0)
    monkeypatch.setattr(PF, "ask_usual", lambda step: 90.0); monkeypatch.setattr(PF, "shot_parts", lambda lines=None: 4)
    monkeypatch.setattr(PF, "replan", lambda *a, **k: pytest.fail("asked without room"))
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json"); shots = copy.deepcopy(script["painted"]["shots"])
    eye.eye.answers = [said(FOUR[1:3], gone=15), said()]; del eye.eye.asked[:]
    made = EYE.step(p, script, v, eye.wd)
    assert made and any(abs(t - 12.3) < 0.05 and n == "thud" for t, n in made["sounds"]) and script["painted"]["shots"] == shots and p["eye"]["kept"] == "mended"


def test_nothing_changed_means_no_second_look(eye, setting, monkeypatch):
    from whatifs import eyemend as EYE
    setting("STRANGER_MENDS_ON", "FALSE"); make(eye); setting("STRANGER_MENDS_ON", "TRUE")
    p = paper(); script, v = disk(eye, "script.json"), disk(eye, "voice.json")
    script.pop("painted"); script["drawer"] = "cutout"
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: pytest.fail("nothing to draw")); monkeypatch.setattr(CF, "sound", lambda *a, **k: pytest.fail("nothing to mix"))
    eye.eye.answers = [said(FOUR[:2], gone=15)]; del eye.eye.asked[:]
    EYE.step(p, script, v, eye.wd)
    assert len(eye.eye.asked) == 1 and p["eye"]["kept"] == "first"


@pytest.mark.parametrize("watched, asks", [(True, False), (False, True)])
def test_the_doors_money_gate_asks_nothing_only_where_the_door_asks_nothing(eye, monkeypatch, watched, asks):
    from whatifs import publicdoor as DOOR
    swept, gates = [], []
    monkeypatch.setattr(DOOR, "verdict", lambda fid: ("pass" if swept else "void", {})); monkeypatch.setattr(DOOR, "sweep", lambda *a, **k: swept.append(1))
    monkeypatch.setattr(CC, "verdict", lambda rec, path=None: ("pass", {"digest": REL.sha(path), "faults": [], "mend": [], **({} if watched else {"watched": False})}))
    real = CF._pays
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: (gates.append(need) if what == "the door's look" else None, real(p, what, need, after))[1])
    make(eye)
    assert len(gates) == int(asks) and all(g > 0 for g in gates), gates      # no gate at all where nothing is asked


def test_the_step_yields_first_no_gate_counts_it_against_the_painter_or_the_masters(setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    from whatifs import besidehit as BH; monkeypatch.setattr(BH, "still_inr", lambda p: 0.0)      # the look beside a hit (1 Jan 2027) hangs on the same cell and IS kept for (_never_falls): left out here, the mends alone are meant
    p = {"id": "SCWALK", "seconds": 500.0}
    def sums():
        s = PF._sheet_purse(p); a = PF._ask_purse(p); return s.keep, getattr(s, "all_usual", None), a.keep, a.all_usual, PF._never_falls(p, 500.0)
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr(CF, "_out", lambda fid: 0.0)
    on = sums(); setting("STRANGER_MENDS_ON", "FALSE")
    assert sums() == pytest.approx(on)


def test_the_first_look_is_asked_at_the_calls_own_price(eye, monkeypatch):
    needs = []
    real = CF._pays
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: (needs.append(need) if what == "the stranger's look" else None, real(p, what, need, after))[1])
    make(eye)
    assert needs == [pytest.approx(CC.viewer_inr(18.0), abs=0.01)]      # RULES 15 (V1): his question carries the direction      # what is kept back for the looks after it is not part of this call's price


def test_a_dropped_second_look_is_not_asked_by_the_door_either(eye, monkeypatch):
    from whatifs import eyemend as EYE
    real = EYE._room
    monkeypatch.setattr(EYE, "_room", lambda p, sec, need, what, look=False: False if what == "the stranger's look" and eye.eye.asked else real(p, sec, need, what, look))
    eye.eye.answers = [said(FOUR[2:3], gone=15)]
    make(eye)
    assert len(eye.eye.asked) == 1 and paper()["eye"]["kept"] == "first" and sha(eye) == eye.eye.first["sha"]      # mend 7: what nobody compared is not kept
    assert disk(eye, "comic.json")["stranger"]["digest"] == sha(eye) and disk(eye, "comic.json")["stranger"]["said"]["about"]      # the door finds these bytes answered for: nothing more is paid


def test_the_doors_money_is_kept_again_when_the_check_mends_the_film():
    p = {"id": "SCWALK", "seconds": 500.0, "rounds": 0, "again": 0}
    with_door = CF.rest_inr(p, "check")
    p["eye"] = {"for_door": CF._of(p)}
    assert CF.rest_inr(p, "check") == pytest.approx(with_door - CF.door_inr(500.0), abs=0.01)
    p["rounds"] = 1
    assert CF.rest_inr(p, "check") == pytest.approx(with_door, abs=0.01)


def test_a_step_that_breaks_before_any_answer_leaves_the_doors_money_kept(eye, monkeypatch):
    from whatifs import eyemend as EYE
    monkeypatch.setattr(CC, "stranger", lambda *a, **k: (_ for _ in ()).throw(AttributeError("no stranger here")))
    make(eye)
    assert "for_door" not in paper()["eye"] or paper()["eye"]["for_door"] is None
    assert "stranger" not in disk(eye, "comic.json")


@pytest.fixture(autouse=True)
def _december():
    """These walks count December's prices under the code's own stop of Rs 450; since 1 January 2027 the code counts Google's doubled ones (googleprices.STEP), which some of these films do not fit. January under the live stop: tests/test_january_1jan.py."""
    with time_machine.travel(datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc), tick=True): yield


@pytest.mark.parametrize("sec, mended", [(500.0, False), (525.0, False), (500.0, True), (525.0, True)])
def test_no_money_is_asked_where_there_is_no_stranger_to_ask(road, setting, monkeypatch, sec, mended):
    """The real road with its own stand-in checker (it has no stranger): nothing may be booked for a look that cannot be asked, or the film is held short of its covers."""
    from tests.test_realwalk_28dec import _film_walk
    booked = []
    real = CF._pays
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: (booked.append(what), real(p, what, need, after))[1])
    live = lambda k, v: setting(k, "1500" if k == "COMIC_FILM_MAX_INR" else v)      # 1 Jan 2027: under the live stop (tests/test_january_1jan.py: LIVE); the old one of Rs 450 is nobody's any more, and a film without its stranger came Rs 9 over it
    ended = _film_walk(road, live, monkeypatch, sec, mended=mended, watcher=False, paid=[])      # paid = the walk gives back how it ended, before its own line of Rs 450
    assert ended == "film done", ended
    assert "the stranger's look" not in booked, booked


def test_a_dead_service_writes_one_line(eye):
    eye.eye.answers = [None]
    make(eye)
    assert len(logged("stranger")) == 1, logged("stranger")


# ------------------------------------------------------------------ the walk of the money
def test_the_walk_of_a_films_cost_counts_the_step(setting, monkeypatch):
    from whatifs import besidehit as BH; monkeypatch.setattr(BH, "still_inr", lambda p: 0.0)      # the look beside a hit (1 Jan 2027) has its own line in the walk
    p = {"id": "SCWALK", "seconds": 500.0}
    with_it = CF.drawn_later_inr(p, 500.0); setting("STRANGER_MENDS_ON", "FALSE")
    from whatifs import paintplan as PP
    assert with_it - CF.drawn_later_inr(p, 500.0) == pytest.approx(CC.watch_inr(500.0, usual=True), abs=0.01)
    setting("PAINTED_ON", "TRUE"); without = CF.drawn_later_inr(p, 500.0); setting("STRANGER_MENDS_ON", "TRUE")
    assert CF.drawn_later_inr(p, 500.0) - without == pytest.approx(CC.watch_inr(500.0, usual=True) + PF.shot_parts() * PF.ask_usual(PP.SHOTS_STEP), abs=0.01)      # the mend asks every part of the paper's shots
    assert CF.drawn_later_inr(dict(p, eye={"done": True}), 500.0) == pytest.approx(without, abs=0.01)
    assert core.DEFAULTS["COMIC_FILM_MAX_INR"][0] == "450"


@pytest.mark.parametrize("sec, moments", [(500.0, []), (525.0, []), (500.0, FOUR), (525.0, FOUR)])
def test_a_usual_film_on_the_real_road_gets_its_first_look_and_is_never_held(road, setting, monkeypatch, sec, moments):
    """test_realwalk_28dec's usual film, with the real checker behind it: its stranger is asked once, and the film is finished under the stop."""
    import sys, whatifs
    from tests.test_realwalk_28dec import _film_walk
    monkeypatch.setitem(sys.modules, "whatifs.comiccheck", CC); monkeypatch.setattr(whatifs, "comiccheck", CC, raising=False); monkeypatch.setattr(CC, "alike", lambda row, last: [])
    import glob, shutil
    for old in glob.glob(os.path.join(core.WORK, "**", f"*SCREAL{sec:g}*"), recursive=True):      # two walks of one length share a film id: the second is no resume of the first
        shutil.rmtree(old, ignore_errors=True) if os.path.isdir(old) else os.path.exists(old) and os.remove(old)
    asked = []
    monkeypatch.setattr(M, "ask_video", lambda *a, **k: asked.append(1) or said(moments, gone=20, about=f"a yard {sec:g} {len(moments)}"))
    made = CF.make
    def make(p, *a, **k):      # the walk books the check's and the door's looks at their usual; the stranger's look, which it does not know, is booked so too (its gate has asked the most)
        booked = CF._pays
        CF._pays = lambda p, what, need, after: booked(p, what, CC.watch_inr(sec, usual=True) if what == "the stranger's look" else need, after)
        try: return made(p, *a, **k)
        finally: CF._pays = booked
    monkeypatch.setattr(CF, "make", make)
    _film_walk(road, lambda k, x: setting(k, "480" if k == "COMIC_FILM_MAX_INR" else x), monkeypatch, sec)      # Rs 450 was this old road's stop before the prices of 1 January 2027; a painted film's is Rs 1,500
    assert asked == [1], asked      # the first look fits; the second is dropped first


def test_what_a_real_hit_shows_is_mended_in_the_same_one_round_and_the_better_film_stays(eye, monkeypatch):
    """1 Jan 2027: the film itself stands beside a hit of its kind; the stranger had nothing to say, and the seconds in which ours holds less get the one mend round."""
    from whatifs import besidehit as BH
    import tests.test_paintfilm_28dec as TP; row = TP._figure_row; monkeypatch.setattr(TP, "_figure_row", lambda d, x0, coat: row(d, x0, tuple(min(255, c + x0 // 10) for c in coat)))      # the stand-in painter draws all four poses alike: a mended shot gave the same bytes, and the same film is rightly not looked at twice
    other = "B" if BH.places(FID) == "A" else "A"; asked = []
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "h1", "title": "t", "link": "https://www.youtube.com/watch?v=h1", "length_s": 400, "same": "kind"}); monkeypatch.setattr(BH, "_clip", lambda film, parts, out: film)
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: asked.append(1) or json.dumps({"start": {"better": other, "weak_from": 2, "weak_to": 3, "loses_in": "who acts", "instead": "he runs at the gate"}, "highest": {"better": "even"}}))
    was = []; real = PF.replan; monkeypatch.setattr(PF, "replan", lambda p, script, lines, words, **k: was.append(words) or real(p, script, lines, words, **k))
    p = make(eye); rec = disk(eye, "comic.json"); e = (CF.current() or p)["eye"] if isinstance(CF.current() or p, dict) else {}
    assert len(asked) == 1 and len(was) == 1 and "he runs at the gate" in was[0][0] and rec["beside_hit"]["start"] == "hit", (asked, was)
    assert len(eye.eye.asked) == 2 and e.get("kept") in ("first", "mended")      # the mended film is looked at once more, and the better of the two stands
