"""K82: one bad second never keeps a finished film or Short from going out (whatifs/badsecond.py, cell COVER_OVER_ON). Offline, WI_FAKE=1; the films and their sound are real files."""
import json, os, subprocess, sys
import numpy as np
import pytest
from whatifs import core, badsecond as BAD, comicfilm as CF, ownfilm as OF, paintalive as PA, setfilm as SF
from tests.test_comicfilm import NOW, road, row      # noqa: F401 - the fixtures of the comic film's own road
from tests.test_scenecut_26dec import LID, NOW as THEN, _kept, _long, film as short_film, road as short_road      # noqa: F401
from tests.test_ownfilm_2jan import _broken, cards, clip, flowing, quiet, film      # noqa: F401

HAND = "at 13 s: a broken hand (a look)"
DANGER = "at 13 s: a child in danger of the knife (a look)"


def no(fault): return ("fail", {"why": fault, "faults": [fault], "mend": [{"scene": 5}]})
def _ff(*args): return subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True, capture_output=True, timeout=600).stdout
def pcm(path): return _ff("-i", path, "-map", "0:a", "-f", "s16le", "-")
def packets(path): return subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-map", "0:a", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout
def frame(path, t): return np.frombuffer(_ff("-ss", f"{t}", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-vf", "scale=16:9", "-"), np.uint8).reshape(9, 16, 3).mean((0, 1))
def red(path, t): r, g, b = frame(path, t); return r > 150 and g < 90


@pytest.fixture
def drawn(monkeypatch):
    """Our own movement stood in: a red clip of the asked length, and what it was asked."""
    asked = []
    def draw(p, wd, pic, secs, name, tall=False, without=()):
        out = os.path.join(wd, BAD.DIR, name + ".mp4"); asked.append((name, pic, round(secs, 2), tall))
        _ff("-f", "lavfi", "-i", f"color=c=red:s={'90x160' if tall else '160x90'}:r=24:d={secs + .1:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", out); return out
    monkeypatch.setattr(BAD, "draw", draw); return asked


@pytest.fixture
def broken(road, setting, monkeypatch, drawn):
    """The check says no to the same second every time: both mend rounds and both drawings again are used up. road.look answers the one look at the covered stretches."""
    setting("COVER_OVER_ON", "TRUE"); road.verdicts += [no(HAND)] * 12; road.look, road.looked, road.sound = [[]], [], []
    sys.modules["whatifs.comiccheck"].covered_look = lambda path, what, fid, secs, **k: road.looked.append((what, secs)) or road.look[0]
    road.free = []; sys.modules["whatifs.comiccheck"].code_faults = lambda path, rec: ([(f, None) for f in road.free], {})      # what the free checks measure on the finished file
    real = BAD.compose
    def compose(base, out, parts):
        before = pcm(base), packets(base); real(base, out, parts); road.sound.append((before, (pcm(out), packets(out)))); return out
    monkeypatch.setattr(BAD, "compose", compose); road.drawn_cover = drawn; return road


def finished(fid): return os.path.join(CF.WORK, fid, "film.mp4")
def lessons(): return [r["lesson"] for r in core.store().rows("Lessons")]


def test_a_broken_hand_that_stays_goes_out_with_that_stretch_covered_and_nothing_bought(broken):
    r = CF.run(NOW); assert r["ok"], r; out = finished(r["id"])
    assert red(out, 13.0) and not red(out, 20.0) and not red(out, 28.0) and row(r["id"])["yt_id"] == "vidPUB"
    assert len(broken.looked) == 1 and [n[0][0] for n in broken.drawn_cover] == ["a"]
    assert any("covered, not shown" in x and "broken hand" in x for x in lessons())


def test_the_cover_buys_nothing_and_orders_no_voice(broken, monkeypatch):
    real = BAD.cover; seen = []
    def cover(*a, **k):
        before = len(broken.bought), [c[0] for c in broken.calls].count("voice"); got = real(*a, **k); seen.append((before, (len(broken.bought), [c[0] for c in broken.calls].count("voice")))); return got
    monkeypatch.setattr(BAD, "cover", cover)
    assert CF.run(NOW)["ok"] and seen and seen[0][0] == seen[0][1]


def test_the_sound_of_a_covered_film_is_the_same_to_the_sample(broken):
    assert CF.run(NOW)["ok"] and broken.sound
    for (samples, copied), (now_samples, now_copied) in broken.sound: assert samples == now_samples and copied == now_copied and len(samples) > 100000


def test_still_bad_after_the_look_gets_another_painting_and_no_second_look(broken):
    broken.look[0] = [0]; r = CF.run(NOW); assert r["ok"], r
    assert len(broken.looked) == 1 and [n[0][0] for n in broken.drawn_cover] == ["a", "b"] and broken.drawn_cover[0][1] != broken.drawn_cover[1][1] and red(finished(r["id"]), 13.0)


def test_a_dangerous_thing_that_cannot_be_covered_is_held(broken, monkeypatch):
    broken.verdicts[:] = [no(DANGER)] * 12
    monkeypatch.setattr(BAD, "draw", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no view of it")))
    r = CF.run(NOW); assert not r["ok"] and "said no" in r["why"] and broken.up == []


def test_a_dangerous_thing_that_can_be_covered_goes_out(broken):
    broken.verdicts[:] = [no(DANGER)] * 12; r = CF.run(NOW); assert r["ok"] and red(finished(r["id"]), 13.0)


def test_where_nobody_could_look_a_dangerous_thing_stays_held(broken):
    broken.verdicts[:] = [no(DANGER)] * 12; broken.look[0] = None; r = CF.run(NOW); assert not r["ok"] and "said no" in r["why"]


@pytest.mark.parametrize("fault", ["at 13 s: line 4 is not heard: its words are missing in the finished sound", "at 0 s: silent: there is no sound"])
def test_a_missing_voice_is_held(broken, fault):
    broken.verdicts[:] = [no(fault)] * 12; r = CF.run(NOW); assert not r["ok"] and broken.drawn_cover == []


def test_a_wrong_loudness_is_set_right_by_code_and_the_film_goes(broken, monkeypatch):
    from whatifs import shortab as AB
    got = []; monkeypatch.setattr(AB, "level", lambda path, keep=(): got.append(path) or core.S("SHORT_LUFS", float))
    broken.verdicts[:] = [no("at 0 s: loudness: -22 LUFS")] * 12; r = CF.run(NOW)
    assert r["ok"] and broken.drawn_cover == [] and set(got) == {finished(r["id"])} and not any("loudness" in x for x in lessons())      # mended, so nothing is left to note


def test_what_is_left_after_seven_tries_is_noted_and_the_film_goes(broken, monkeypatch):
    from whatifs import shortab as AB
    monkeypatch.setattr(AB, "level", lambda path, keep=(): -18.0); broken.verdicts[:] = [no("at 0 s: loudness: -22 LUFS")] * 12
    assert CF.run(NOW)["ok"] and any("loudness" in x for x in lessons())


@pytest.mark.parametrize("fault", ["at 0 s: length: 30 s, a comic film runs 420 to 600 s", "at 27 s: the ending is cut off in the middle of a word"])
def test_a_film_that_is_not_whole_is_joined_again_once_and_then_held(broken, monkeypatch, fault):
    monkeypatch.setattr(BAD, "whole", lambda path, seconds: "its sound ends at 30 s, its voice at 500 s"); broken.verdicts[:] = [no(fault)] * 12
    r = CF.run(NOW); p = CF.papers()[-1][1]; assert not r["ok"] and "said no" in r["why"] and p["whole_again"] is True and broken.drawn_cover == [] and broken.up == []


def test_a_file_is_whole_only_when_it_plays_to_the_end_of_its_voice(tmp_path):
    a = str(tmp_path / "a.mp4"); _ff("-f", "lavfi", "-i", "testsrc2=size=160x90:rate=24:d=6", "-f", "lavfi", "-i", "sine=d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", a)
    assert BAD.whole(a, 6.0) == "" and "voice at 9 s" in BAD.whole(a, 9.0)
    short = str(tmp_path / "s.mp4"); _ff("-i", a, "-t", "3", "-map", "0:v", "-c", "copy", short); assert "missing" in BAD.whole(short, 3.0)
    cut = str(tmp_path / "c.mp4"); data = open(a, "rb").read()
    with open(cut, "wb") as f: f.write(data[:len(data) * 2 // 3])
    assert BAD.whole(cut, 6.0) != ""


def test_a_cover_that_is_itself_black_is_taken_off_again(broken):
    broken.free[:] = ["at 13 s: black: the picture is black"]; r = CF.run(NOW)
    assert r["ok"] and not red(finished(r["id"]), 13.0) and any("its cover was no better" in x for x in lessons())
    broken.free[:] = []


def test_the_door_that_says_no_for_good_gets_its_seconds_covered(broken):
    from whatifs import publicdoor as DOOR
    broken.verdicts[:] = []; broken.door += [("fail", {"why": HAND, "faults": [HAND]})] * 12
    r = CF.run(NOW); assert r["ok"], r; assert red(finished(r["id"]), 13.0) and row(r["id"])["yt_id"] == "vidPUB"
    last = DOOR._rows(r["id"], DOOR.VERDICT)[-1]; assert last["status"] == DOOR.word(r["id"]) == "covered" and HAND in DOOR._ev(last)["no"]["faults"]      # never a pass the judge did not say
    assert DOOR.verdict(r["id"])[0] == "pass" and CF.passed_since(r["id"])      # the door opens for it all the same


def test_the_last_free_check_of_the_covered_file_still_holds_a_broken_one(broken, monkeypatch):
    broken.verdicts[:] = []; broken.door += [("fail", {"why": HAND, "faults": [HAND]})] * 12; real = BAD.file_faults
    monkeypatch.setattr(BAD, "file_faults", lambda path, rec, seconds, made=False: [(40.0, "at 40 s: silent: nothing is heard for 4.0 s")] if made else real(path, rec, seconds))
    r = CF.run(NOW); assert not r["ok"] and broken.up == []


def test_the_week_says_how_many_films_were_covered_and_what_it_was_most_often():
    from whatifs import publicdoor as DOOR
    now = core.now_utc(); assert BAD.week_line(now) == ""
    for fid, F in (("SC1", [HAND]), ("SC2", ["at 9 s: an arm is bent the wrong way", "at 0 s: loudness: -22 LUFS"]), ("SC2", [HAND])): DOOR._put(fid, BAD.ROW, "covered", {"faults": F})
    assert BAD.week_line(core.now_utc()).startswith("2 long films had a small fault covered or noted this week, most often a hand or an arm (2 of 2)")


def test_switched_off_the_film_is_held_as_before(broken, setting):
    setting("COVER_OVER_ON", "FALSE"); r = CF.run(NOW); assert not r["ok"] and "said no" in r["why"] and broken.drawn_cover == []


def test_it_ships_on():
    assert core.DEFAULTS["COVER_OVER_ON"][0] == "TRUE"


def test_the_look_at_the_covered_stretches_names_their_seconds(monkeypatch, tmp_path):
    from whatifs import comiccheck as CC, governor as G
    monkeypatch.setattr(G, "production_room_inr", lambda: 1e9)
    assert CC.covered_look("x", "a hand", "SC1", 6.0, again=lambda *a: {"broken": [{"second": 4, "what": "hand"}]}) == [4.0]
    assert CC.covered_look("x", "a hand", "SC1", 6.0, again=lambda *a: {"broken": []}) == [] and CC.covered_look("x", "a hand", "SC1", 6.0, again=lambda *a: "no idea") is None


def test_our_own_movement_really_draws_a_cover(tmp_path):
    import cv2
    pic = str(tmp_path / "pic.png"); rs = np.random.RandomState(1); cv2.imwrite(pic, cv2.GaussianBlur(rs.randint(40, 220, (360, 640, 3), np.uint8), (0, 0), 3))
    view = BAD.another_view(pic, str(tmp_path / "view.png")); assert cv2.imread(view).shape[:2] == (1080, 1920)
    out = BAD.draw({"id": "SC1"}, str(tmp_path), view, 1.5, "a0"); w, h, secs = BAD._probe(out); assert (w, h) == (1920, 1080) and secs >= 1.5


# ------------------------------------------------------------------ the Short
def two_scenes():
    """A film from which two scenes can be cut: a question and its answer in the kitchen and another in the garden."""
    script, voice = short_film(n=36, ask=(9, 10), answer=34, places=lambda i: "kitchen" if i < 16 else "garden" if i < 32 else "roof")
    script["lines"][25]["say"], script["lines"][26]["say"] = "So who will lift the lid now?", "The dog will, and he does it well."
    return script, voice


def _short(tmp_path, setting, monkeypatch, made=short_film):
    setting("COVER_OVER_ON", "TRUE"); _long(); _kept(tmp_path, *made())
    mixed = []; real = BAD.louder; monkeypatch.setattr(BAD, "louder", lambda *a: mixed.append(list(a[3])) or real(*a)); return mixed


def test_a_short_with_one_unheard_line_goes_out_after_the_second_mix(short_road, tmp_path, setting, monkeypatch):
    from whatifs import scenecut as SC
    mixed = _short(tmp_path, setting, monkeypatch); real = CF.missed; calls = []
    def missed(out, voices, units):
        calls.append(1); return [units[0]["line"]] if len(calls) == 1 else real(out, voices, units)
    monkeypatch.setattr(CF, "missed", missed)
    got = SC.run(LID, THEN); assert got["ok"], got
    assert len(mixed) == 1 and len(short_road) == 1 and next(r for r in core.store().rows("Specials") if r.get("id") == got["id"])["checks"] == "pass"


def test_a_held_short_gives_its_place_the_same_day_to_the_next_scene(short_road, tmp_path, setting, monkeypatch):
    from whatifs import scenecut as SC
    setting("SCENE_SHORTS", "2"); _short(tmp_path, setting, monkeypatch, two_scenes); first = []
    def missed(out, voices, units):
        first.append(os.path.basename(out)); return [units[0]["line"]] if os.path.basename(out) == first[0] else []
    monkeypatch.setattr(CF, "missed", missed)
    got = SC.run(LID, THEN); made = SC._state(LID)["made"]
    assert got["ok"], (got, made)
    assert [bool(x.get("failed")) for x in made] == [True, False] and made[0]["scene"] != made[1]["scene"] and got["id"] != made[0]["ep"]


def test_a_short_that_ends_dark_is_drawn_once_more_by_our_own_movement(short_road, tmp_path, setting, monkeypatch, drawn):
    from whatifs import scenecut as SC, storyrun as STR
    _short(tmp_path, setting, monkeypatch); real = STR.seen; calls = []
    monkeypatch.setattr(STR, "seen", lambda *a: calls.append(1) or (("it ends in a fade to dark, or its end could not be read", "") if len(calls) == 1 else real(*a)))
    got = SC.run(LID, THEN); assert got["ok"], got
    assert len(calls) == 2 and drawn and all(x[3] for x in drawn)


def test_the_redraw_of_a_dark_end_keeps_the_length_and_lights_the_end(tmp_path, drawn):
    silent = str(tmp_path / "silent.mp4"); _ff("-f", "lavfi", "-i", "testsrc2=size=108x192:rate=24:d=6", "-vf", "fade=t=out:st=4:d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", silent)
    BAD.redraw({"id": "SH1"}, str(tmp_path), silent, 6.0, "it ends in a fade to dark"); w, h, secs = BAD._probe(silent)
    assert (w, h) == (1080, 1920) and secs == pytest.approx(6.0, abs=0.15) and red(silent, 5.6) and not red(silent, 1.0)


def test_the_redraw_of_a_picture_that_does_not_move_draws_all_of_it(tmp_path, drawn):
    silent = str(tmp_path / "silent.mp4"); _ff("-f", "lavfi", "-i", "color=c=gray:s=192x108:r=24:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", silent)
    BAD.redraw({"id": "SH1"}, str(tmp_path), silent, 6.0, "its picture is 192,108, not upright"); w, h, secs = BAD._probe(silent)
    assert (w, h) == (1080, 1920) and secs == pytest.approx(6.0, abs=0.2) and len(drawn) == 3 and red(silent, 0.5) and red(silent, 5.5)


# ------------------------------------------------------------------ scenes that stand still
def test_a_film_with_still_scenes_draws_only_those_once_more_and_goes_on(film, cards):
    p, s, wd, desk = film(12); core.set_setting("COVER_OVER_ON", "TRUE")
    assert OF.step(p, s, None, wd, **_broken(desk, lambda n: n in (2, 5, 9)))
    assert len(desk.drawn) == 15 and not cards and "own_torn" not in p and not any(c.get("bare") for c in s["painted"]["alive"]["views"].values()) and not s["painted"]["alive"].get("brief")


def test_what_still_stands_after_that_holds_nothing(film, cards):
    p, s, wd, desk = film(12); core.set_setting("COVER_OVER_ON", "TRUE")
    assert OF.step(p, s, None, wd, **_broken(desk, lambda n: True)) and len(desk.drawn) == 24 and not cards
    assert len(s["painted"]["alive"]["brief"]) == 12 and "own_torn" not in p
    assert any("stood still" in x for x in lessons())


def test_a_still_view_keeps_the_least_time_and_the_moving_one_beside_it_takes_the_rest():
    still = {"layers": [{"pic": "a.png"}], "secs": 3.0}; moves = {"layers": [{"pic": "b.png"}], "secs": 2.0}
    PA.brief([[still, moves]], {PA.name_of(still)})
    assert still["secs"] == PA.VIEW_LEAST_S and moves["secs"] == pytest.approx(5.0 - PA.VIEW_LEAST_S)
    PA.lay([[still, moves]], {"pics": {}, "views": {}}, retime=False); assert (still["secs"], moves["secs"]) == (3.0, 2.0)      # laid again without it, the clock of before


def test_a_short_of_still_pictures_goes_out(film, cards):
    p, s, wd, desk = film(6); core.set_setting("COVER_OVER_ON", "TRUE"); up = [{**PA.bare(s["painted"]["plans"][k]), "w": 1080, "h": 1920, "at": k} for k in (2, 3)]; desk.store.rows.clear()
    sh = {"ep": "LOOKT", "tries": 1}
    assert OF.phone(sh, up, s, wd, lambda: None, lambda inr: True, None, **_broken(desk, lambda n: True)) >= PA.MOVING_LEAST and len(desk.drawn) == 4 and sh["own_covered"]


# ------------------------------------------------------------------ a painted film, as the real ones are
def test_a_painted_films_bad_second_is_covered_from_its_own_painting(flowing, setting, monkeypatch, drawn):      # noqa: F811
    from whatifs import comiccheck as CC, paintfilm as PF
    from tests.test_ownfilm_2jan import shot
    setting("COVER_OVER_ON", "TRUE"); monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_rows", lambda p: {})
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(CC, "covered_look", lambda *a, **k: [])
    p, s, wd = flowing([shot(k) for k in range(1, 4)]); p.setdefault("title", "t"); v = {"seconds": max(b for _a, b in PF.shot_times(s, None)), "clock": {}}; all_ = BAD.shots(s, v)
    assert len(all_) >= 3 and all_[-1]["b"] == pytest.approx(v["seconds"], abs=0.1)
    film_ = os.path.join(wd, "film.mp4"); _ff("-f", "lavfi", "-i", f"color=c=gray:s=160x90:r=24:d={v['seconds']:.3f}", "-f", "lavfi", "-i", f"sine=d={v['seconds']:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", film_)
    t = (all_[1]["a"] + all_[1]["b"]) / 2; before = pcm(film_)
    parts = BAD.cover(p, s, v, wd, {"faults": [f"at {t:.0f} s: a broken hand (a look)"]})
    assert parts and red(film_, t) and not red(film_, all_[0]["a"] + 0.3) and pcm(film_) == before
    assert os.path.basename(drawn[0][1]).startswith("a") and os.path.isfile(os.path.join(wd, BAD.DIR, f"pic{all_[1]['scene']}_{all_[1]['view']}.png")), "the view was cut from the shot's own painting"


def test_the_old_shows_name_under_a_set_film_leaves_the_words_and_the_film_goes(setting, monkeypatch, tmp_path):
    from whatifs import release as REL, setfilm as SF2, setplan as SPL, spinoff as SPO
    setting("COVER_OVER_ON", "TRUE"); went = []; name = "Reality on " + "Trial"; assert SPL.OLD_NAME.findall(name)
    monkeypatch.setattr(SF2, "WORK", str(tmp_path)); monkeypatch.setattr(REL, "master", lambda row: ("film.mp4", "x")); monkeypatch.setattr(SF2, "upload_words", lambda row: (f"From {name}. A kettle.", [name, "kettle"]))
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, kind="", tags=(), publish_at=None: went.append((desc, list(tags))) or {"yt_id": "v", "status": "PUBLIC"})
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "ST1", "kind": "setfilm", "title": "A Kettle", "status": "MADE"}])
    SF2.send(core.store().rows("Specials")[-1], NOW)
    assert went and went[0][1] == ["kettle"] and not SPL.OLD_NAME.findall(went[0][0])
