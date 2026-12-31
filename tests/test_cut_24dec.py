"""THE DIRECTOR'S CUT of the shoe film (24 Dec 2026): the ways to a key, a bought clip cut by its deed (storycut), the colour of a pale film (storygrade), and what the laid shots of SHOES must show."""
import hashlib, json, math, os, subprocess
import numpy as np
import pytest
from tests.test_story_voice import seller      # the voice maker that costs nothing
from whatifs import core, filmjudge as FJ, storycut as CUT, storygrade as GRADE, storylayer as LAY, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS, storyvoice as SV

def tale(): return ST.read(json.loads(ST._file(os.path.join("first", "shoes.json"))))
def shot(st, k): return LAY.whole(ST.laid(st, k))
def picture(st, k, t): lay = ST.laid(st, k); return LAY.frame(lay, LAY.ground(LAY.file(lay["ground"])), t)
def now(st, k, name, t): return LAY._now(next(p for p in shot(st, k)["pieces"] if p["file"] == f"shoes/{name}.png")["keys"], t)
def orange(im): b, g, r = (im[..., i].astype(int) for i in range(3)); return (r > 190) & (g > 50) & (g < 150) & (b < 80) & (r - g > 85)
def write(path, pics, fps=24):
    h, w = pics[0].shape[:2]; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p", str(path)], input=b"".join(p.tobytes() for p in pics), check=True); return str(path)
def seen(path):
    import cv2
    c = cv2.VideoCapture(str(path)); out = []
    while (got := c.read())[0]: out.append(got[1])
    return out


# ------------------------------------------------------------------ the ways to a key, a stretched and a lifted piece
@pytest.mark.parametrize("how", sorted(LAY.HOW))
def test_every_way_begins_at_the_key_before_and_ends_on_this_one(how):
    f = LAY.HOW[how]; assert f(0.0) == pytest.approx(0) and f(1.0) == pytest.approx(1)

def test_the_ways_differ_as_their_names_say():
    q = {k: f(0.3) for k, f in LAY.HOW.items()}; assert q["land"] > 0.7 > q["even"] > q["soft"] > q["leave"] and max(LAY.HOW["over"](i / 50) for i in range(51)) == pytest.approx(1.1, abs=0.02) and max(LAY.HOW["soft"](i / 50) for i in range(51)) <= 1
    k = [{"t": 0, "turn": 0.0}, {"t": 1, "turn": 10.0, "how": "land"}, {"t": 2, "turn": 0.0}]; assert LAY._now(k, 0.3)["turn"] == pytest.approx(10 * q["land"]) and LAY._now(k, 1.3)["turn"] == pytest.approx(10 * (1 - q["soft"])) and "how" not in LAY._now(k, 0.3)

def test_a_way_that_is_no_way_stops_the_reading():
    with pytest.raises(ST.Unread, match="no way to come to a key"): LAY.read({"pieces": [{"file": "shoes/sock.png", "keys": [{"t": 0, "at": [0.5, 0.5], "w": 0.1}, {"t": 1, "turn": 3, "how": "fast"}]}]}, "beat 1")

def test_a_squashed_piece_is_lower_and_a_lifted_one_leaves_its_shadow_on_the_floor():
    base = np.full((2 * LAY.H, 2 * LAY.W, 3), 235, np.uint8); one = lambda **k: LAY.frame({"view": [], "pieces": [{"file": "shoes/wool.png", "pivot": [0.5, 0.5], "shadow": 0.6, "keys": [{"t": 0.0, "at": [0.5, 0.5], "w": 0.3, "turn": 0.0, "show": True, **k}]}]}, base, 0)
    box = lambda im: [f(np.where(orange(im))[a]) for a in (0, 1) for f in (np.min, np.max)]; a, b, c = box(one()), box(one(h=0.5, lift=0.0)), box(one(h=1.0, lift=0.1)); tall = lambda x: x[1] - x[0]
    assert tall(b) == pytest.approx(tall(a) / 2, rel=0.04) and b[2:] == a[2:] and c[0] == pytest.approx(a[0] - 0.1 * LAY.H, abs=2) and c[2:] == a[2:]
    up = one(h=1.0, lift=0.1).astype(int); assert up[(a[0] + a[1]) // 2 + 60, LAY.W // 2].max() < 215      # where it stood before, the floor is still dark

def test_a_shot_may_name_its_moves_in_the_films_own_file_and_nothing_else():
    st = tale(); assert ST.laid(st, 12) == {"ground": "shoes/floor.jpg", "moves": "shoes/12"} and len(shot(st, 12)["pieces"]) == 12 and LAY.read({"moves": "shoes/99"}, "x") is None and LAY.read({"moves": "nobody/1"}, "x") is None
    with pytest.raises(ST.Unread): LAY.read({"moves": "../shoes/1"}, "x")


# ------------------------------------------------------------------ a bought clip, cut by its deed
def test_a_cut_shows_every_second_of_the_clip_where_it_says_backwards_too(tmp_path, monkeypatch):
    """The clip gets lighter by one step a picture; the cut runs quick, then back."""
    monkeypatch.setattr(LAY, "W", 216); monkeypatch.setattr(LAY, "H", 384); clip = write(tmp_path / "a.mp4", [np.full((384, 240, 3), 20 + 2 * i, np.uint8) for i in range(96)]); cut = CUT.read({"clip": ["x"], "play": [[0, 0.5], [0.5, 2.5], [1.5, 1.5]]}, "x")
    out = seen(CUT.film(cut, clip, 1.5, 1.5, str(tmp_path / "b.mp4"))); at = lambda t: (float(out[round(t * 30)].mean()) - 20) / 48; assert len(out) == 45 and out[0].shape == (384, 216, 3) and at(0) == pytest.approx(0.5, abs=0.2) and at(0.5) == pytest.approx(2.5, abs=0.2) and at(1.0) == pytest.approx(2.0, abs=0.2) and at(0.25) == pytest.approx(1.5, abs=0.2)
    slow = seen(CUT.film(cut, clip, 3.0, 1.5, str(tmp_path / "c.mp4"))); assert len(slow) == 90 and (float(slow[30].mean()) - 20) / 48 == pytest.approx(2.5, abs=0.2)      # the shot became twice as long: its seconds stretch with it

@pytest.mark.parametrize("play,why", [([[0.2, 0], [1, 1]], "does not begin"), ([[0, 0], [0, 1]], "does not come after"), ([[0, 0]], "play")])
def test_a_cut_with_a_wrong_pair_is_not_read(play, why):
    with pytest.raises(ST.Unread, match=why): CUT.read({"clip": ["x"], "play": play}, "x")

def test_another_clip_than_the_one_that_was_looked_at_is_shown_whole_and_the_log_says_so(tmp_path, monkeypatch):
    said, fitted = [], []; monkeypatch.setattr(CUT, "log", lambda m, *a: said.append(m)); monkeypatch.setattr(SP, "_fit", lambda src, out, secs, *_most: fitted.append((src, secs)) or out); p = tmp_path / "new.mp4"; p.write_bytes(b"another clip"); st = tale()
    assert CUT.shown(st, 5, str(p), 2.6, 2.6, "o.mp4") == "o.mp4" and fitted == [(str(p), 2.6)] and "another clip" in said[0]
    assert CUT.shown(st, 4, str(p), 3.2, 3.2, "o.mp4") == "o.mp4" and len(fitted) == 2 and len(said) == 1      # no cut of it: nothing to tell
    monkeypatch.setattr(CUT, "print_of", lambda path: CUT.read(json.load(open(LAY.cuts("shoes"), encoding="utf-8"))["5"], "x")["clip"][0]); assert CUT.shown(st, 5, str(p), 2.6, 2.6, "o.mp4") == "o.mp4" and len(fitted) == 3 and "is not cut by its deed" in said[1]      # a clip that cannot be read never stops a film

def test_the_road_cuts_a_bought_clip_by_its_deed():
    import inspect
    s = inspect.getsource(SP.make); assert "CUT.shown(st, k, done[k][0], secs[k - 1], shots[k - 1][\"seconds\"], p, _needs(st, k, secs)" in s and s.index("CUT.shown") < s.index("GRADE.film(") and "_fit(" not in s

def test_every_cut_of_shoes_fits_its_clip_and_its_shot():
    st = tale(); raw = json.load(open(LAY.cuts("shoes"), encoding="utf-8")); mine = [int(k) for k, x in raw.items() if "clip" in x]; assert mine == [2, 5, 6, 11, 13, 14] and set(mine) < set(ST.filmed(st)) and {int(k) for k in raw} - set(mine) == {k for k in range(1, 17) if "moves" in (ST.laid(st, k) or {})}
    for k in mine: c = CUT.read(raw[str(k)], str(k)); assert c["play"][-1][0] == ST.shots(st)[k - 1]["seconds"] and all(0 <= b <= 5.1 for _a, b in c["play"])      # a bought clip is 5.17 s long
    laugh = CUT.read(raw["14"], "14")["play"]; assert max(b for _a, b in laugh) < 2.3 and laugh[-1][1] < 0.5      # her look turns to worry at 2.4: the shot ends on the smile she holds back

WORDS = {2: "a51d31669c5b", 4: "3411384d1d97", 5: "b98eca1b8bc5", 6: "8dd0c028f782", 7: "c7a345bcd565", 11: "654cab468749", 13: "7204eeba6508", 14: "cfa165dc6058"}
def test_the_words_of_what_is_paid_do_not_change():
    """A paid picture or clip is found again by the very words it was made from (storypics.paid): one letter more and it is bought twice."""
    st = tale(); old = lambda w: w.replace("Warm stylised cartoon 3D look of our own", "Warm stylised 3D animated-feature look")      # MOVED 25 Dec 2026 (L94): the maker declined people beside the old name of the look. That name alone changed ...
    assert {k: hashlib.sha256((old(SP.picture_words(st, k)) + SP.clip_words(st, k)).encode()).hexdigest()[:12] for k in WORDS} == WORDS
    for k in WORDS: w = SP.picture_words(st, k); assert w != old(w) and SP._drawn_is(w) == SP._drawn_is(old(w))      # ... and what was paid under it is still found


# ------------------------------------------------------------------ the colour
def flat(rgb): return np.full((1, 1, 3), rgb, np.float32)
def test_pale_things_get_stronger_colours_skin_and_what_is_strong_already_hardly():
    s = lambda c, g: GRADE.strength(GRADE.colour(flat(c), g)) / GRADE.strength(flat(c)); wall, coat, face, sock = (0.86, 0.80, 0.72), (0.16, 0.26, 0.42), (0.80, 0.56, 0.42), (0.95, 0.36, 0.05)
    assert s(wall, 1.5) > 1.35 and s(coat, 1.5) > 1.1 and 1.0 <= s(face, 1.5) < 1.13 and s(sock, 1.5) < 1.08 and all(s(c, 1.0) == pytest.approx(1, abs=1e-4) for c in (wall, coat, face, sock))
    y = lambda c: float(c @ np.float32([0.299, 0.587, 0.114])); assert y(GRADE.colour(flat(wall), 1.5)[0, 0]) == pytest.approx(y(np.float32(wall)), abs=0.01) and np.allclose(GRADE.colour(flat((0.5, 0.5, 0.5)), 1.5), 0.5, atol=1e-4)      # no lighter, no darker; grey stays grey

def _office(strong=False):
    im = np.zeros((384, 216, 3), np.uint8); im[:] = (30, 90, 215) if strong else (184, 204, 219); im[120:384, 60:150] = (60, 110, 40); return im      # BGR: a cream wall, a man in green

def test_a_pale_film_is_graded_whole_a_strong_one_not_at_all(tmp_path, monkeypatch):
    import cv2
    monkeypatch.setattr(core, "log", lambda *a, **k: None); a = write(tmp_path / "c0.mp4", [_office()] * 12); pic = str(tmp_path / "f0.png"); cv2.imwrite(pic, _office()); g = GRADE.film([a], [pic], str(tmp_path)); assert g == pytest.approx(min(1.5, GRADE.STRONG / GRADE.strength(_office()[None, :, :, ::-1] / 255.0)), abs=0.06)
    clip, still, was = seen(a)[5].astype(int), cv2.imread(pic).astype(int), _office().astype(int); assert len(seen(a)) == 12 and np.abs(clip - still).mean() < 4      # picture and clip match
    corner = lambda x: x[10:60, 5:35].mean((0, 1)); assert 0.74 < corner(still).max() / corner(was).max() < 0.9 and still[250, 105].max() >= was[250, 105].max() - 3      # the room is darker where nobody is, the man is not
    d = np.abs(np.diff(still[60].sum(1))); assert d.max() <= 9      # no ring: beside him the shade has no edge
    b = write(tmp_path / "c1.mp4", [_office(True)] * 12); raw = open(b, "rb").read(); assert GRADE.film([b], [], str(tmp_path)) == 1.0 and open(b, "rb").read() == raw
    monkeypatch.setattr(GRADE, "S", lambda k, _t=str: 1.0); c = write(tmp_path / "c2.mp4", [_office()] * 12); raw = open(c, "rb").read(); assert GRADE.film([c], [], str(tmp_path)) == 1.0 and open(c, "rb").read() == raw

def test_the_right_edge_of_a_shot_as_wide_as_the_film_is_not_black(tmp_path, monkeypatch):
    """24 Dec 2026, seen on GitHub's machine (ffmpeg 8.0.1) and not on the PC (9.0.2): 8 bits before the table painted the columns 1072 to 1079 black at 1080 wide."""
    import cv2
    monkeypatch.setattr(core, "log", lambda *a, **k: None); pic = str(tmp_path / "f0.png"); cv2.imwrite(pic, cv2.resize(_office(), (1080, 1920))); assert GRADE.film([], [pic], str(tmp_path)) > 1; x = cv2.imread(pic).astype(int)
    assert x.shape == (1920, 1080, 3) and np.abs(x[:, 1072:].mean((0, 2)) - x[:, 1060:1068].mean()).max() < 12

def test_a_shot_that_cannot_be_graded_stays_and_is_told(tmp_path, monkeypatch):
    said = []; monkeypatch.setattr(GRADE, "log", lambda m, *a: said.append((m, a))); a = write(tmp_path / "c0.mp4", [_office()] * 6); bad = tmp_path / "f1.png"; bad.write_bytes(b"no picture"); assert GRADE.film([a], [str(bad)], str(tmp_path)) > 1 and "not done for f1.png" in said[0][0] and said[0][1] == ("WARN",) and bad.read_bytes() == b"no picture"

def test_what_lies_on_the_desks_own_ground_is_not_graded_again():
    import inspect
    st = tale(); assert 'ours = [k for k in range(1, n + 1) if not (ST.laid(st, k) or {}).get("ground")]' in inspect.getsource(SP.make) and [k for k in range(1, 17) if not (ST.laid(st, k) or {}).get("ground")] == [1, 2, 3, 4, 5, 6, 7, 11, 13, 14]


# ------------------------------------------------------------------ what the laid shots of SHOES show
def test_a_hair_of_the_orange_sock_looks_out_behind_tom_from_the_first_second():
    st = tale()
    for k, t in ((8, 0.3), (8, 3.1), (9, 0.0)): im = orange(picture(st, k, t)[900:1200]); wide = im.sum(1).max(); assert 6 <= wide <= 18 and im.sum() > 60, (k, t, wide)
    assert orange(picture(st, 9, 1.29)[900:1200]).sum(1).max() > 100      # and then the whole of it

def test_a_foot_of_tom_that_stands_does_not_slide():
    st = tale(); left = [now(st, 9, "tom_shoe_left", t)["at"] for t in (0.0, 0.05, 0.1)]; assert max(abs(a[0] - left[0][0]) * LAY.W for a in left) < 2
    b = [p for p in shot(st, 9)["pieces"] if p["file"] == "shoes/tom_shoe_right.png"][1]["keys"]; stood = [LAY._now(b, t)["at"][0] for t in (0.37, 0.45, 0.53, 0.62)]; assert (max(stood) - min(stood)) * LAY.W < 6

def test_tom_goes_in_three_steps_that_one_sees_and_hears_and_nobody_says_so():
    """A cold viewer did not see him go in half a second and took the hero for Tom."""
    st = tale(); b = st["beats"][4]; lands = [h["at"] for h in b["sound"]["hits"] if h["what"] == "dress_step" and h["shot"] == 2]; assert len(lands) == 3 and "steps_back" not in [h["what"] for h in b["sound"]["hits"]]
    feet = [[p["keys"] for p in shot(st, 9)["pieces"] if p["file"] == f"shoes/tom_shoe_{n}.png"][-1] for n in ("right", "left", "right")]; high = lambda keys, t: LAY._now(keys, 0.0)["at"][1] - LAY._now(keys, t)["at"][1]
    for foot, t in zip(feet, lands): f = round(t * 30) / 30; assert high(foot, f - 0.1) > 0.02 and high(foot, f + 0.001) < 0.001      # in the air just before, down on the frame of its sound
    alone = picture(st, 9, 1.29).astype(int); there = lambda t: (np.abs(picture(st, 9, t) - alone).max(2) > 24).mean(); assert there(0.93) > 0.02 and there(1.07) < 0.001      # begun at 0.14, gone after about 0.9 s
    cam = ST.laid(st, 10); up = next(k["t"] for k in shot(st, 10)["view"] if k["t"] > 0); assert cam and 0.6 < 1.3 - 1.05 + up < 0.8      # then the sock stands alone for about 0.7 s
    rows = [(k, l["who"], 0.87, l.get("shot", 1)) for k, x in enumerate(st["beats"], 1) for l in x["lines"]]; at, clock, _t = SV.lay(st, rows); assert "Tom leaves." not in [l["say"] for l in ST.spoken(st)] and not [t for t in at if clock[8]["start"] - 0.1 < t < clock[8]["end"]]      # 25 Dec: the picture says it, his half second is his

def test_in_the_dance_her_boots_point_at_him_after_every_step_one_later_than_the_other():
    """Measured in dots from the drawing, never typed: the heel, the toe, and the place between his two feet."""
    st = tale()
    for t in (1.1, 2.6):
        him = [(now(st, 12, a, t)["at"][0] + now(st, 12, b, t)["at"][0]) / 2 for a, b in (("shoe", "sock"),)][0]
        for boot in ("boot_left", "boot_right"): n = now(st, 12, boot, t); want = math.degrees(math.atan2(LAY.W * (him - n["at"][0]), -LAY.H * (0.30 - n["at"][1]))); assert abs(n["turn"] - want) < 5, (t, boot, n["turn"], want)
    first = lambda boot, a, z: next(t / 100 for t in range(int(a * 100), int(z * 100)) if abs(now(st, 12, boot, t / 100)["turn"] - now(st, 12, boot, a)["turn"]) > 8); assert first("boot_right", 0.6, 1.2) < first("boot_left", 0.6, 1.2) and first("boot_left", 1.6, 2.6) < first("boot_right", 1.6, 2.6) - 0.4
    wild = [now(st, 12, "boot_right", t / 100)["turn"] for t in range(188, 222)]; assert 3 < max(wild) - min(wild) < 9      # it tries to stand still, and trembles

def test_the_end_is_quite_still_then_two_toes_touch():
    st = tale(); a, b = picture(st, 15, 0.0), picture(st, 16, 0.0); assert np.array_equal(a, picture(st, 15, 0.69)) and np.array_equal(a, b) and np.array_equal(b, picture(st, 16, 0.7))      # nobody sees the cut between them
    for a, b in ((picture(st, 8, 3.29), picture(st, 9, 0.0)), (picture(st, 9, 1.35), picture(st, 10, 0.0))): d = np.abs(a.astype(int) - b).max(2); assert d.mean() < 0.2 and (d > 16).mean() < 0.0005; a = picture(st, 15, 0.0)
    def gap(im):      # the light floor between the lowest dot of the sock and the first of the boot under it
        o = orange(im); x = int(np.median(np.where(o)[1])); y = np.where(o[:, x])[0].max(); return int(np.argmax(im[y + 1:, x].max(1) < 90))
    assert gap(a) > 200 and gap(picture(st, 16, 1.32)) < 12 and gap(picture(st, 16, 2.08)) < 14

def test_she_has_the_last_word_and_it_comes_after_a_still_moment():
    st = tale(); b = st["beats"][-1]; assert [(l["who"], l["say"], l.get("shot", 1), l.get("heard", "")) for l in b["lines"]] == [("MAYA", "Don't move.", 1, ""), ("MAYA", "My turn.", 3, "unseen")] and b["sound"]["silence"] == 0 and b["sound"]["music"] == "out"
    rows = [(k, l["who"], 0.7, l.get("shot", 1)) for k, x in enumerate(st["beats"], 1) for l in x["lines"]]; at, clock, _t = SV.lay(st, rows); assert clock[-2]["start"] + 0.35 < at[len(rows) - 1] < clock[-1]["start"] + 0.2 and at[len(rows) - 2] + 0.7 < clock[-2]["start"]

# ------------------------------------------------------------------ a film of half a minute is let out
def test_a_story_of_35_seconds_passes_the_paper_the_voice_and_both_gates_of_the_finished_film(seller, tmp_path, monkeypatch):
    """It was made, paid and then held: the least was 42 s on paper and 40 s for the finished file, and rested on nothing (in 6 of 7 counted channels the film that went far was the shorter one)."""
    from tests.test_story_run import GOODM, _judged
    st = tale(); st["beats"][5]["shots"][0]["seconds"] -= 0.4; st["beats"][6]["shots"][0]["seconds"] -= 0.6; assert ST.seconds(st) == 31.6 and [c for c, _say in ST.faults(st) if c in ("length", "long")] == [] and ST.broken(ST.faults(st)) == []
    v = SV.speak(st, "SHCUT", str(tmp_path)); assert v["left_out"] == [] and v["pace"] == 1.0 and 31.0 <= v["seconds"] <= 38.0 and len(v["timeline"]["units"]) == len(ST.spoken(st))
    monkeypatch.setattr(FJ, "still_time", lambda p: 10.0)
    for sec in (34.6, v["seconds"]): monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(GOODM, length_s=sec)); assert STR.seen({"path": "x"}, "a b", "SHCUT")[0] == ""
    assert _judged(monkeypatch, tmp_path, {"length_s": 34.6})[0][0] == "pass" and _judged(monkeypatch, tmp_path, {"length_s": 25.0})[0][0] == "fail"
