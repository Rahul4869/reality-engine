"""24 Dec 2026, what the films cut by hand did and the code did not (the rows of the ruling "hand steps beside the code"): the first picture keeps the act it was written for, a line is not spoken before its silence, the last word is heard,
a voice from far stays far, the last picture is no crop. Stand-in makers, eyes and voices only: no key, no network, no money."""
import copy, os
import pytest
from whatifs import storypics as SP, storyshort as ST
from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests the five stories and two people they were written for
from tests.test_stage1_frame0 import DARK, pics, story, stranger      # noqa: F401 - fixtures
from tests.test_story_pics import bad, eye, first, road, scene      # noqa: F401 - fixtures

SEES = {"can": "she can feel it", "odd": ""}

@pytest.fixture
def shipped(monkeypatch):
    """shipped(id): a story of the first list as it ships."""
    monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list); return lambda n: next(x for x in ST.first_list() if x["id"] == n)

def drawn(by): return [(k, w) for m in by for what, v in m.asked if what == "pictures" for k, w, *_ in v if k == 1]


# ------------------------------------------------------------------ row 1: the first picture and the act that was written for it
@pytest.mark.parametrize("name", ["shoes", "float"])
def test_a_first_picture_of_the_list_that_is_missed_is_drawn_again_with_what_was_missed_in_front_and_never_swapped(shipped, pics, stranger, tmp_path, name):
    st = shipped(name); keep = copy.deepcopy(st); by, _make = pics(st); got, said = SP.frame_zero(st, "SHST", str(tmp_path / "wd")); one, two = drawn(by)
    assert got is st and st == keep and said["status"] == "missed" and len(stranger.asked) == 2 and "the better one is used" in said["why"]      # its picture, line, act, camera, hits and layers are its own still
    assert st["power"].rstrip(".")[:60] in two[1][:200] and two[1].endswith(one[1]) and st["power"].rstrip(".")[:60] not in one[1][:200]

def test_a_story_of_the_list_that_is_understood_the_second_time_goes_on_as_named(shipped, pics, stranger, tmp_path):
    st = shipped("shoes"); stranger.say = [DARK, {"can": "their shoes turn to the one they love", "odd": ""}]; by, _make = pics(st); got, said = SP.frame_zero(st, "SHST", str(tmp_path / "wd")); assert got is st and said["status"] == "named" and len(drawn(by)) == 2
    assert SP._waits(st, str(tmp_path / "wd"))[0].endswith("first.png")      # and make takes that picture

def test_a_directed_story_is_no_other_and_one_whose_picture_stays_faulty_is_drawn_once_more_before_it_is_held(pics, stranger, monkeypatch, tmp_path):
    st = dict(story(), id="somebody-elses", directed="by hand"); by, _make = pics(st); got, _said = SP.frame_zero(st, "SHST", str(tmp_path / "a")); assert got is st and [st["openings"][0]["picture"][:40] in w for _k, w in drawn(by)] == [True, True]
    monkeypatch.setattr(SP, "look", lambda *a: {"faults": [("hand", "six")], "appeal": 1.0, "draw": ""}); by, _make = pics(st)
    with pytest.raises(SP.Held, match="shot 1"): SP.frame_zero(st, "SHSU", str(tmp_path / "b"))
    assert len(drawn(by)) == 2 * 2 * SP.ROUNDS

def test_what_an_earlier_try_brought_is_not_drawn_a_third_time(shipped, pics, stranger, tmp_path):
    st = shipped("shoes"); wd = str(tmp_path / "wd"); pics(st); SP.frame_zero(st, "SHST", wd); open(os.path.join(wd, SP.BACK), "w").write("{}"); by, _make = pics(st); stranger.asked.clear()
    got, said = SP.frame_zero(st, "SHS2", wd); assert got is st and said["status"] == "missed" and drawn(by) == [] and len(stranger.asked) == 1

def _invented(picture):
    st = dict(story(), id="invented-1"); x = ST.shots(st)[0]; x.update(start="The young woman holds a cup beside the red bag.", act="She lifts the cup.", end="The cup is at her mouth.", camera="close, still"); st["beats"][0]["sound"]["hits"] = []
    st["openings"] = [{"say": "a", "screen": "", "picture": x["start"]}, {"say": ST.spoken(st)[0]["say"], "screen": "", "picture": picture}]; return st

def test_an_invented_story_opens_the_other_way_only_with_a_picture_its_act_belongs_to(pics, stranger, tmp_path):
    st = _invented("In the rain the young woman lifts a cup to the sky."); stranger.say = [DARK, SEES]; pics(st); got, _said = SP.frame_zero(st, "SHST", str(tmp_path / "a")); assert got["opened"].startswith("opening 2")
    st = _invented("The young woman runs through the rain."); stranger.say = [DARK, SEES]; by, _make = pics(st); got, _said = SP.frame_zero(st, "SHSU", str(tmp_path / "b")); assert got is st and len(drawn(by)) == 2      # there is no cup to lift in it

def test_a_first_picture_that_make_cannot_get_whole_is_the_same_one_too(road, eye, monkeypatch):
    st = first(); st["openings"] = [{"say": "b", "screen": "", "picture": "A red kettle stands alone on a table in the morning"}]; was = ST.shots(st)[0]["start"]; real = SP.look
    monkeypatch.setattr(SP, "look", lambda p, s, k, sh, ep: {"faults": [("arm", "a third arm")], "appeal": 1.0, "draw": ""} if k == 1 and p.endswith("png") and not SP._count(ep).get("wrong") else real(p, s, k, sh, ep))
    by, go = road(st); r = go(); assert ST.shots(st)[0]["start"] == was and r["stood_in"] == [] and len(drawn(by)) == 2 * SP.ROUNDS + 1 and len([w for _k, w in drawn(by) if w.startswith("Seen at the first look")]) == 1


# ------------------------------------------------------------------ row 3: a line that names its shot is spoken in it, never before the silence in front of it
def _beat(st, n, wps=2.9, long=None):
    """({its line's number in the beat: (from, to)}, its shots' (from, to)) of beat n of a whole story, spoken at a usual pace or in `long` seconds a line."""
    from whatifs import storyvoice as SV
    rows = [(k, l["who"], long or len(l["say"].split()) / wps, l.get("shot", 1)) for k, b in enumerate(st["beats"], 1) for l in b["lines"]]; at, clock, _t = SV.lay(st, rows)
    mine = [i for i, r in enumerate(rows) if r[0] == n]; return [(at[i], at[i] + rows[i][2]) for i in mine], [(c["start"], c["end"]) for c in clock if c["beat"] == n]

def test_happy_birthday_is_said_when_the_door_is_open_and_the_shot_before_is_not_stretched(shipped):
    st = shipped("take-back"); assert st["beats"][5]["sound"]["silence"] == 2 and "Happy birthday" in st["beats"][5]["lines"][1]["say"]; said, cut = _beat(st, 6)
    assert said[0][1] <= cut[0][1] - 0.5 and said[1][0] >= cut[1][0] and said[2][0] >= said[1][1] and cut[0][1] - cut[0][0] < st["beats"][5]["shots"][0]["seconds"] + 0.2      # it was stretched from 1.6 to 3.0 s for two lines

@pytest.mark.parametrize("long", [0.3, 0.6, 1.2])
def test_hello_comes_after_the_socks_answer_however_short_it_is_spoken(shipped, long):
    st = shipped("invisible"); assert st["beats"][7]["sound"]["silence"] == 2 and st["beats"][7]["lines"][0]["shot"] == 2; said, cut = _beat(st, 8, long=long); assert said[0][0] >= cut[1][0]

def test_every_line_of_the_list_that_names_its_shot_begins_in_it_and_nobody_speaks_in_the_silence(shipped):
    for st in ST.first_list():
        for n, b in enumerate(st["beats"], 1):
            said, cut = _beat(st, n); q = b["sound"]["silence"]; named = [l.get("shot", 1) for l in b["lines"]]
            if q > 1:
                for (a, _e), k in zip(said, named): assert k == 1 or a >= cut[k - 1][0] - 1e-6, (st["id"], n, k)
                assert not [1 for a, e in said if a < cut[q - 1][0] - 1e-6 and e > cut[q - 1][0] - 0.5 + 1e-6], (st["id"], n)

def test_a_line_two_shots_after_the_silence_waits_for_its_own_and_lines_without_a_shot_are_shared_out_as_ever():
    from whatifs import storyvoice as SV
    st = first(); b = st["beats"][0]; b["shots"] = [dict(b["shots"][0], seconds=1.0) for _ in range(4)]; b["sound"]["silence"] = 2; st["beats"] = [b]
    at, clock, _t = SV.lay(st, [(1, "SHE", 0.3, 4)]); assert clock[3]["start"] == pytest.approx(3.0, abs=0.04) and at[0] >= clock[3]["start"]
    at, clock, _t = SV.lay(st, [(1, "SHE", 0.3, 1), (1, "SHE", 0.3, 1)]); assert at[0] + 0.3 <= clock[1]["start"] - 0.5 and at[1] >= clock[1]["start"]


# ------------------------------------------------------------------ row 6: the last line and every line of up to three words must be heard, as the first one must
def _heard(tmp_path, texts, quiet=(), gone=()):
    """What STR.heard says of a film with these lines, one a second; those in `quiet` lie under the bed, those in `gone` are in the voices alone and not in the finished file."""
    import numpy as np, soundfile as sf
    from whatifs import storyrun as STR
    r = 8000; n = r * (len(texts) + 1); t = np.arange(n) / r; rng = np.random.default_rng(4); v, m = np.zeros(n), np.zeros(n); units = []; noise = rng.standard_normal(n)
    for i, x in enumerate(texts):
        on = (t >= i + 0.2) & (t < i + 0.8); line = 0.2 * noise * on * (0.02 if i in quiet else 1.0); v += line; m += 0 if i in gone else line; units.append({"text": x, "start": i + 0.2, "end": i + 0.8})
    b = 0.03 * np.sin(2 * np.pi * 300 * t) * (1 + 0.3 * np.sin(2 * np.pi * 0.7 * t)); p = lambda k: str(tmp_path / k)
    for k, x in (("v.wav", v), ("b.wav", b), ("m.wav", m + b)): sf.write(p(k), np.stack([x, x], 1), r)
    return STR.heard({"path": p("m.wav"), "stems": {"voice": p("v.wav"), "bed": p("b.wav")}, "score": {"silences": []}}, units)[0]

LONG = [f"This is line number {i} of it." for i in range(12)]

@pytest.mark.parametrize("at, text", [(11, "And she took the shoes home with her."), (6, "Hers."), (6, "Not my dog.")])
def test_one_lost_line_that_carries_the_film_holds_it(tmp_path, at, text):
    lines = [*LONG[:at], text, *LONG[at + 1:]]; assert _heard(tmp_path, lines) == ""
    assert f"1 of its 12 lines are drowned: '{text}'" in _heard(tmp_path, lines, quiet=(at,)) and f"1 of its 12 lines are missing from the finished file: '{text}'" in _heard(tmp_path, lines, gone=(at,))

def test_one_lost_line_of_four_words_in_the_middle_passes_as_ever_and_a_short_one_is_named_before_it(tmp_path):
    lines = [*LONG[:6], "One of four words", *LONG[7:]]; assert _heard(tmp_path, lines, quiet=(6,)) == "" and _heard(tmp_path, lines, gone=(6,)) == ""
    lines[8] = "No."; assert "2 of its 12 lines are drowned: 'No.'" in _heard(tmp_path, lines, quiet=(6, 8))


# ------------------------------------------------------------------ row 11: a line from far or from somebody unseen stays so when it gets better words
from tests.test_words_24dec import asked, fresh, other      # noqa: E402,F401 - fixture

@pytest.mark.parametrize("how", ["unseen", "far"])
def test_a_reworded_line_keeps_from_where_it_is_heard(asked, setting, how):
    from whatifs import storywords as SW
    setting("STORY_SECOND_WORDS_ON", "TRUE"); st = fresh(); ST.spoken(st)[2]["heard"] = how; l = ST.spoken(SW.better(st, "S1"))[2]; assert l["say"] == other(3) and l["heard"] == how


# ------------------------------------------------------------------ row 10: the last shot and a hero shot are never the shot before, nearer
def _spoilt(st, eye, k): eye.says(f'The scene: "{scene(st, ST.base(st, k))}"\n', bad("arm", "a third arm"))

def _three():
    """(a story, a shot in its middle, one marked hero, the last one): each has a picture of its own that no other shot stands on."""
    st = first(); xs = ST.shots(st); n = len(xs); xs[-1].update(seconds=3.0, figures=xs[-1]["figures"] or ["SHE"]); own = [k for k in ST.pictures(st) if [ST.base(st, j) for j in range(1, n + 1)].count(k) == 1 and k in ST.filmed(st)]
    hero = next(k for k in own if xs[k - 1]["hero"] and 2 < k < n); mid = next(k for k in own if not xs[k - 1]["hero"] and 2 < k < n); assert n in own; return st, mid, hero, n

@pytest.mark.parametrize("which", ["hero", "last"])
def test_a_key_shot_without_a_whole_picture_holds_the_film_before_a_clip_is_paid(road, eye, which):
    st, _mid, hero, last = _three(); k = hero if which == "hero" else last; _spoilt(st, eye, k); by, go = road(st)
    with pytest.raises(SP.Spoilt, match=f"picture of shot {k} "): go()
    assert not [a for m in by for a in m.asked if a[0] == "clips"] and len(SP._count("SHST")["picture"]) == len(ST.pictures(st)) - 1      # and all the others are kept for its next try

def test_any_other_shot_is_mended_as_ever(road, eye): st, mid, _hero, _last = _three(); _spoilt(st, eye, mid); _by, go = road(st); assert go()["stood_in"] == [mid]

def test_a_last_shot_without_a_whole_clip_keeps_its_own_whole_picture_moved_by_code(road, eye):
    from PIL import Image
    st, _mid, _hero, k = _three(); x = ST.shots(st)[k - 1]; eye.says(f'{x["start"]} -> {x["end"]}'.replace('"', "'"), bad("hand", "a third hand")); _by, go = road(st); r = go()
    assert r["stood_in"] == [k] and k in r["by_code"] and Image.open(r["pictures"][k - 1]).size == (48, 85)      # whole, no crop: the film is not lost for it
