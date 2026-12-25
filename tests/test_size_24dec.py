"""24 Dec 2026, THE STEADY RECIPE, rule 2: 8 new pictures and 7 clips are the price a story is planned with; every other shot stands on them, taken again by code (storytake). More of them is a note and holds nothing (RULES_CHECK_FILMS, row 2): the
money of one film is the wall. No key, no network, no money."""
import copy, os, subprocess
import pytest
from whatifs import core, models as M, storypics as SP, storyrun as STR, storyshort as ST, storytake as TK
from whatifs.storyshort import first_list as shipped
from tests import test_story_pics as TP
from tests.test_story_pics import bad, eye, first, road      # noqa: F401 - fixture
from tests.test_story_write import asked, codes, raw      # noqa: F401 - fixture

def big(n=3):
    """The sample story with n more new pictures than it may have: its last shots start from none of the earlier ones."""
    r = raw(); xs = [x for b in r["beats"] for x in b["shots"] if x.get("same")]
    for x in xs[:n]: x.pop("same"); x.pop("take", None); x.pop("reverse", None)
    return r

# ------------------------------------------------------------------ the count
def test_the_price_is_eight_pictures_and_seven_clips_and_no_cell_makes_it_more(setting):
    assert ST.PICTURES == 8 and ST.CLIPS == 7 and STR.MEAN["pictures"] == 8 and STR.MEAN["clips"] == 7
    setting("STORY_CLIPS", "20"); assert ST.most_clips() == 7; f = ST.form(); assert "8 NEW PICTURES AND 7 CLIPS" in f and "It is a price and no rule" in f and "AT MOST" not in f and "100 to 110" not in f; setting("STORY_CLIPS", "5"); assert ST.most_clips() == 5      # a Sheet that learned the older 20 keeps no film big

def test_the_sample_story_and_the_first_film_have_the_size():
    st = ST.read(raw()); assert len(ST.pictures(st)) <= 8 and len(ST.filmed(st)) <= 7 and not {"pictures", "clips", "take", "lifted"} & set(codes(st))
    st = next(x for x in shipped() if x["id"] == "shoes"); assert (len(ST.pictures(st)), len(ST.filmed(st))) == (11, 10) and not {"take", "lifted"} & set(codes(st)) and not ST.broken(ST.faults(st))      # two of its top views became faces: a price, and it holds nothing

def test_more_new_pictures_than_planned_are_said_once_to_the_rewrite_with_their_price(asked):
    asked.say["story_writer"] = [big(), raw()]; st, _notes = ST.write("SHW"); assert [r for r, _s, _p in asked.log][:3] == ["story_writer", "jury", "story_writer"]      # no call of its own for it
    assert "new pictures; 8 are planned for (one more costs about Rs " in asked.log[2][2] and len(ST.pictures(st)) <= 8

def test_one_that_stays_big_is_filmed_with_a_note(asked):
    r = big(9); asked.say["story_writer"] = [r]; n = len(ST.pictures(ST.read(r))); assert n > 10 and "size" not in ST.BROKEN
    st, notes = ST.write("SHW"); assert len(ST.pictures(st)) == n and any(x.startswith(f"pictures: {n} new pictures") for x in notes)

def test_many_words_are_no_fault_only_a_beat_that_is_spoken_too_fast_is():
    r = raw(); assert "words" not in codes(ST.read(r))
    for b in r["beats"]:
        for l in b["lines"]: l["say"] += " and so it goes on and on for you tonight"
    c = codes(ST.read(r)); assert "wordy" not in c and "words" in c and ST.PACE == (2.8, 3.2)

# ------------------------------------------------------------------ a shot that stands on an earlier one
def two(**k):
    """The sample story whose last shot stands on its first one, with these fields."""
    r = raw(); x = r["beats"][-1]["shots"][-1]; [x.pop(c, None) for c in ("same", "like", "reverse", "take", "near", "flip", "light")]; x.update({"same": 1, **k}); return r

def test_a_shot_may_take_an_earlier_clip_on_again_back_or_held_and_is_then_no_clip_of_its_own():
    n = len(ST.shots(ST.read(raw())))
    for t in ("on", "again", "held", "picture"): st = ST.read(two(take=t)); assert ST.shots(st)[n - 1]["take"] == t and n not in ST.filmed(st) and n not in ST.pictures(st)
    st = ST.read(two(take="back")); assert ST.shots(st)[n - 1]["reverse"] is True and "take" not in ST.shots(st)[n - 1] and ST.turned(st, n) == 1
    r = two(); r["beats"][-1]["shots"][-1]["seconds"] = 3.0; r["beats"][-1]["shots"][-1]["figures"] = r["beats"][-1]["figures"][:1] or [r["figures"][0]["id"]]; assert n in ST.filmed(ST.read(r))      # without one it is a clip of its own, as before

def test_what_is_no_take_is_refused_with_its_reason():
    with pytest.raises(ST.Unread, match="take is 'twice'"): ST.read(two(take="twice"))
    r = two(take="on"); r["beats"][-1]["shots"][-1].pop("same")
    with pytest.raises(ST.Unread, match="stands on no earlier shot"): ST.read(r)
    r["beats"][-1]["shots"][-1]["take"] = "picture"; assert len(ST.shots(ST.read(r))) not in ST.filmed(ST.read(r))      # a new picture that only the camera moves

def test_near_flip_and_light_are_read_and_a_near_alone_means_the_picture():
    x = ST.shots(ST.read(two(near="her face", flip=True, light="night")))[-1]; assert (x["take"], x["near"], x["flip"], x["light"]) == ("picture", "her face", True, "night")
    with pytest.raises(ST.Unread, match="light is"): ST.read(two(light="disco"))

def test_a_clip_is_not_asked_for_more_than_its_five_seconds_and_nobody_stands_frozen_for_long():
    r = two(take="on"); r["beats"][0]["shots"][0]["seconds"] = 3.0; r["beats"][-1]["shots"][-1]["seconds"] = 4.5; assert "take" in codes(ST.read(r))
    r = two(take="held"); x = r["beats"][-1]["shots"][-1]; x.update(seconds=5.0, figures=[r["figures"][0]["id"]]); assert "frozen" in codes(ST.read(r)); x["seconds"] = 3.0; assert "frozen" not in codes(ST.read(r))

# ------------------------------------------------------------------ the taking itself, on real files
W, H = 270, 480
def grey(path, secs=5.0):
    """A clip whose light says its second: 20 at the start, 30 more each second; its left half is darker by 15."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=black:s={W}x{H}:r=24:d={secs}", "-vf", f"geq=lum='20+30*T+if(gt(X,{W // 2}),15,0)':cb=128:cr=128", "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p", str(path)], check=True); return str(path)

def light(path, at, right=False):
    import cv2
    cap = cv2.VideoCapture(path); v = []
    while (f := cap.read())[0]: v.append(f[1])
    f = v[min(len(v) - 1, round(at * len(v)))]; w = f.shape[1]; return float(f[:, (3 * w // 4 if right else 0):(w if right else w // 4)].mean()), len(v) / 30.0

def whole(path):
    import cv2
    c = cv2.VideoCapture(path); f = c.read()[1]; c.release(); return float(f.mean())

def test_on_goes_on_where_the_shot_before_stopped_and_again_begins_anew(tmp_path):
    c = grey(tmp_path / "c.mp4"); out = str(tmp_path / "o.mp4")
    TK.taken({"take": "on"}, c, None, out, 1.5, end=2.5); a, s = light(out, 0); assert s == pytest.approx(1.6, abs=0.1); b = light(out, 1)[0]
    TK.taken({"take": "again"}, c, None, out, 1.5, end=2.5); z = light(out, 0)[0]; assert z < a - 40 and b > a + 20
    TK.taken({"take": "on"}, c, None, out, 3.0, end=4.6); a2, s = light(out, 0); assert a2 < light(c, 0.75)[0] and s >= 3.0 / 1.35      # little of it is left: it goes a step back, never into slow motion

def test_held_is_the_last_frame_that_was_seen_and_the_camera_alone_moves(tmp_path):
    c = grey(tmp_path / "c.mp4"); out = str(tmp_path / "o.mp4"); TK.taken({"take": "held"}, c, None, out, 1.5, end=2.5); a, b = light(out, 0)[0], light(out, 1)[0]; assert abs(a - b) < 6 and a > light(c, 0)[0] + 50

def test_flip_is_the_mirror_and_night_is_darker(tmp_path):
    c = grey(tmp_path / "c.mp4"); out = str(tmp_path / "o.mp4"); TK.taken({"take": "again"}, c, None, out, 1.0); assert light(out, 0, True)[0] > light(out, 0)[0] + 8
    TK.taken({"take": "again", "flip": True}, c, None, out, 1.0); assert light(out, 0, True)[0] < light(out, 0)[0] - 8; a = light(out, 1)[0]
    TK.taken({"take": "again", "flip": True, "light": "night"}, c, None, out, 1.0); assert light(out, 1)[0] < a - 5

def test_near_goes_to_the_thing_a_look_finds_and_to_the_middle_when_it_finds_none(tmp_path, monkeypatch):
    from PIL import Image
    p = str(tmp_path / "p.png"); im = Image.new("RGB", (768, 1376), (20, 20, 20)); im.paste((230, 230, 230), (520, 200, 700, 420)); im.save(p); out = str(tmp_path / "o.mp4"); said = [{"box": [145, 677, 305, 911]}, None]
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: said.pop(0)); mean = lambda: whole(out)
    TK.taken({"take": "picture", "near": "the white card"}, None, p, out, 1.0, ep="SHT"); near = mean(); TK.taken({"take": "picture", "near": "the white card"}, None, p, out, 1.0, ep="SHT"); assert near > mean() + 12

# ------------------------------------------------------------------ in the film
def test_the_film_buys_the_eight_and_the_seven_and_takes_the_rest_by_code(road, eye, monkeypatch):
    r = raw(); st = ST.read(two(take="on")); n = len(ST.shots(st)); did = []
    monkeypatch.setattr(TK, "taken", lambda x, clip, pic, out, secs, end=0.0, k=1, ep=None: did.append((x.get("take"), os.path.basename(clip or ""), end)) or open(out, "wb").write(b"take") and out)
    by, go = road(st, machine=False); got = go(); clips = [k for what, w in by[0].asked if what == "clips" for k in w]; assert sorted(k if isinstance(k, int) else k[0] for k in clips) == ST.filmed(st) and n in got["by_code"]
    assert ("on", "c0.mp4", 2.0) in did and len(got["clips"]) == n
    first_ = next(w for what, w in by[0].asked if what == "clips"); assert next(x for x in first_ if x[0] == 1)[2] >= 4.0      # the clip of shot 1 is ordered long enough for both
