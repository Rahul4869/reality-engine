"""QUICK MOTION (25 Dec 2026, S3, S4, L23): the camera over every finished shot (storycam), a cut-out that shoots in and lands (storylift), a film that may not stand still (storyrun.seen), and the main sound of a shot on the deed of its
bought clip wherever the clip's maker put it (storypics, storycut.sounds). Fake mode, no keys, no money."""
import copy, json, os, subprocess
import numpy as np
import pytest
from whatifs import filmjudge as FJ, storycam as CAM, storycut as CUT, storylayer as LAY, storylift as LIFT, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS
from tests.test_story_pics import first

W, H, FPS = 180, 320, 24

def write(path, pics, fps=FPS):
    h, w = pics[0].shape[:2]; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p", str(path)], input=b"".join(p.tobytes() for p in pics), check=True); return str(path)

def scene(seed=3):
    """A picture with enough in it for a camera to be followed."""
    import cv2
    im = np.full((H, W, 3), 150, np.uint8); r = np.random.default_rng(seed)
    for _ in range(90): x, y = int(r.integers(0, W)), int(r.integers(0, H)); cv2.rectangle(im, (x, y), (x + int(r.integers(5, 24)), y + int(r.integers(5, 24))), tuple(int(v) for v in r.integers(40, 230, 3)), -1)
    return im

def acts(secs, on, off, box=(100, 60)):
    """A clip in which a white square jumps about between two seconds, and nothing else moves."""
    base, out = scene(), []
    for i in range(round(secs * FPS)):
        im = base.copy(); j = min(max(i, round(on * FPS)), round(off * FPS)); x, y = box[0] + 14 * (j % 2), box[1] + 9 * (j % 3); im[y:y + 40, x:x + 30] = 250; out.append(im)
    return out

def shown(keys, t): return LAY._now(keys, t)


# ------------------------------------------------------------------ what moves by itself, and what only the camera moves
def test_a_picture_that_only_comes_nearer_stands_still_and_one_in_which_something_moves_does_not(tmp_path):
    import cv2
    im = cv2.resize(scene(), (W * 2, H * 2)); near = lambda z: cv2.resize(im[round(H - H / z):round(H + H / z), round(W - W / z):round(W + W / z)], (W, H), interpolation=cv2.INTER_AREA)
    push = write(tmp_path / "a.mp4", [near(1 + 0.004 * i) for i in range(48)]); assert CAM.stands(push) > 85 and FJ.still_time(push) < 40      # the old measure alone lets it through
    did = write(tmp_path / "b.mp4", acts(2.0, 0.0, 2.0)); assert CAM.stands(did) < 10
    assert CAM.travels(push) < CAM.TRAVEL and CAM.travels(did) < 0.05 and CAM.travels(write(tmp_path / "c.mp4", [near(1 + 0.015 * i) for i in range(48)])) > 0.3      # how far its own camera goes
    half = write(tmp_path / "c.mp4", acts(2.0, 1.0, 2.0)); assert 35 < CAM.stands(half) < 65 and CAM.stands(half, [(0.0, 1.0)]) < 15      # what stands on purpose does not count

def test_the_place_where_it_moves_is_named(tmp_path):
    m = CAM.moves(write(tmp_path / "a.mp4", acts(2.0, 0.5, 1.5))); on = [b for t, p, b in m if p >= CAM.NONE]; assert on and all(0.5 < (b[0] + b[2]) / 2 < 0.85 and 0.15 < (b[1] + b[3]) / 2 < 0.4 for b in on if b) and all(p < CAM.NONE for t, p, _b in m if t < 0.45 or t > 1.65)


# ------------------------------------------------------------------ each move has its cause
@pytest.mark.parametrize("what,kind", [("thud", "jolt"), ("door_slam", "jolt"), ("plate_break", "jolt"), ("splash", "deed"), ("rope_snap", "deed"), ("gasp_2", "face"), ("shriek", "face"), ("thud_soft", ""), ("office", ""), ("shoes_scuff", ""), ("icecream_fall", "deed")])
def test_a_sound_calls_the_move_that_answers_it(what, kind): assert CAM.kind(what) == kind

def _plan(st): t, rows = 0.0, []; [rows.append({"start": t, "end": (t := t + x["seconds"])}) for x in ST.shots(st)]; return {"shots": rows}

def test_no_more_than_three_jolts_in_a_film_and_none_close_to_another():
    st = first(); pl = _plan(st); ks = [k for k, x in enumerate(ST.shots(st), 1) if not x.get("layers") and not CAM._on_purpose(x)]; end = pl["shots"][-1]["end"]
    hits = [(t / 2, "thud") for t in range(0, int(end * 2))]; got = [pl["shots"][k - 1]["start"] + t for k, x in CAM.causes(st, pl, hits).items() for t, w in x if w == "jolt"]; assert ks and 1 <= len(got) <= CAM.JOLTS and all(b - a >= CAM.APART_S for a, b in zip(got, got[1:]))

def test_a_shot_that_has_its_own_camera_or_stands_on_purpose_is_left_alone(monkeypatch):
    st = copy.deepcopy(first()); pl = _plan(st); xs = ST.shots(st); hits = [(s["start"] + 0.3, "splash") for s in pl["shots"]]; full = set(CAM.causes(st, pl, hits)); assert 2 in full and 3 in full
    xs[1]["act"] = "He stands motionless."; monkeypatch.setattr(CAM, "_own_camera", lambda st: {3}); xs[3]["layers"] = {"view": []}; assert not {2, 3, 4} & set(CAM.causes(st, pl, hits))

MOVED = [(i / 12, 6.0 if 0.9 <= i / 12 <= 1.6 else 0.0, (0.6, 0.55, 0.8, 0.7) if 0.9 <= i / 12 <= 1.6 else None) for i in range(1, 37)]
none = lambda a, b: []

def test_the_camera_goes_quickly_to_the_deed_on_its_second_leans_towards_it_first_and_stays_there():
    keys, jolts = CAM.way([(1.0, "deed")], MOVED, none, 3.0); at = lambda t: shown(keys, t); assert jolts == [] and at(0)["zoom"] == 1.0
    assert 1.02 < at(1.0)["zoom"] < 1.07 and at(1.0 + CAM.IN_S)["zoom"] >= 1.2 and max(at(1.0 + i / 100)["zoom"] for i in range(18)) > at(1.0 + CAM.IN_S)["zoom"]      # it creeps, shoots in, goes a little past it and back
    assert at(1.3)["at"][0] > 0.55 and at(2.9)["zoom"] >= at(1.3)["zoom"]

def test_a_jolt_goes_down_first_and_is_gone_in_a_third_of_a_second():
    assert CAM.jolt(0.9, [1.0]) == (0.0, 0.0) and CAM.jolt(1.0, [1.0])[1] > 0.015 and max(abs(v) for v in CAM.jolt(1.3, [1.0])) < 0.002 and CAM.jolt(1.36, [1.0]) == (0.0, 0.0)
    keys, jolts = CAM.way([(1.0, "jolt")], MOVED, none, 3.0); assert jolts == [1.0] and len(keys) == 1      # it only shakes: a push would make the fall before it small

def test_the_whole_deed_and_every_whole_head_stay_in_the_picture():
    face = (0.1, 0.06, 0.4, 0.3); keys, _j = CAM.way([(1.0, "deed")], MOVED, lambda a, b: [face], 3.0, named=1); v = shown(keys, 1.3); r = 0.5 / v["zoom"]; assert v["zoom"] > 1.07
    for x0, y0, x1, y1 in (face, (0.6, 0.55, 0.8, 0.7)): assert v["at"][0] - r <= x0 and v["at"][0] + r >= x1 and v["at"][1] - r <= y0 and v["at"][1] + r >= y1
    wide = [(t, p, (0.03, 0.05, 0.97, 0.95) if b else None) for t, p, b in MOVED]; assert len(CAM.way([(1.0, "deed")], wide, none, 3.0)[0]) == 1      # a deed as large as the picture: no push at all

def test_a_near_face_the_first_picture_and_a_figure_nobody_sees_hold_the_camera_back():
    big = lambda a, b: [(0.1, 0.05, 0.9, 0.7)]; assert len(CAM.way([(1.0, "face")], MOVED, big, 3.0)[0]) == 1 and len(CAM.way([(1.0, "deed")], MOVED, none, 3.0, calm=True)[0]) == 1
    way = lambda n: CAM.way([(1.0, "deed")], MOVED, none, 3.0, named=n)[0]; assert len(way(1)) == 1 and len(way(0)) > 1
    seen = lambda n: next(k["zoom"] for k in CAM.way([(1.0, "deed")], MOVED, lambda a, b: [(0.5, 0.45, 0.7, 0.6)], 3.0, named=n)[0] if k.get("how") == "over"); assert seen(1) <= CAM.FEW < seen(0)      # gently with a figure in it
    him, her = (0.1, 0.05, 0.4, 0.3), (0.75, 0.3, 0.95, 0.5); looks = lambda a, b: [her] if b - a < 1 else [her, him]; keys, _j = CAM.way([(1.0, "deed")], MOVED, looks, 3.0, named=2); v = keys[-1]; assert len(keys) > 1 and v["at"][1] - 0.5 / v["zoom"] <= him[1] and v["at"][0] - 0.5 / v["zoom"] <= him[0]      # who is not found just then is kept whole too

def test_a_push_never_goes_over_the_crown_of_somebody_the_finder_of_faces_missed(monkeypatch, tmp_path):
    lily = lambda a, b: [(0.40, 0.70, 0.60, 0.88)]; go = lambda crowns: max(CAM.way([(1.0, "face")], MOVED, lily, 3.0, named=1, crowns=crowns)[0], key=lambda k: k["zoom"]); top = lambda k: k["at"][1] - 0.5 / k["zoom"]
    bare, kept = go(None), go(lambda t: [(0.45, 0.03, 0.51, 0.07)]); assert top(bare) > 0.05 and (top(kept) <= 0.03 or kept["zoom"] == 1.0)
    import cv2; from whatifs import storymask as MASK, storyplace as WORDS; m = np.zeros((640, 360), np.uint8); cv2.circle(m, (200, 100), 60, 255, -1); cv2.rectangle(m, (0, 0), (60, 300), 255, -1); monkeypatch.setattr(WORDS, "_frames", lambda *a: [np.zeros((640, 360, 3), np.uint8)]); monkeypatch.setattr(MASK, "masked", lambda pic, out: (cv2.imwrite(out, m), out)[1])
    (c,) = CAM._crowns("x", 1.0, str(tmp_path)); assert c[0] < 200 / 360 < c[2] and c[1] == pytest.approx(40 / 640, abs=0.005)      # who is cut off by the edge already has no crown to keep
    monkeypatch.setattr(MASK, "masked", lambda *a: 1 / 0); assert CAM._crowns("x", 1.0, str(tmp_path)) is None

def test_a_soft_sound_calls_the_camera_only_when_the_picture_moves_with_it():
    assert len(CAM.way([(1.1, "")], MOVED, none, 3.0)[0]) > 1 and len(CAM.way([(2.5, "")], MOVED, none, 3.0)[0]) == 1 and len(CAM.way([], MOVED, none, 3.0)[0]) == 1

def test_a_blow_throws_the_picture_nearer_shows_no_empty_edge_and_leaves_the_rest_as_it_was(tmp_path, monkeypatch):
    import cv2, numpy as np
    monkeypatch.setattr(LAY, "W", W); monkeypatch.setattr(LAY, "H", H); white = write(tmp_path / "a.mp4", [np.full((H, W, 3), 235, np.uint8)] * 60); pic = write(tmp_path / "b.mp4", [scene()] * 60)
    read = lambda p: list(np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout, np.uint8).reshape(-1, H, W, 3).astype(int))
    keys = [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}]; w = read(CAM._write(white, keys, [1.0], 1.0, str(tmp_path / "wa.mp4"))); assert len(w) == 60 and min(f.min() for f in w) > 200
    bare, got = read(pic), read(CAM._write(pic, keys, [1.0], 1.0, str(tmp_path / "wb.mp4"))); d = [np.abs(a - b).mean() for a, b in zip(bare, got)]; hit = round(FPS); assert max(d[:hit - 1]) < 3 and max(d[hit:hit + 3]) > 2.5 * max(d[:hit - 1]) and d[-1] < 3

def test_the_film_is_put_together_from_the_moved_shots_and_the_bare_ones_stay(tmp_path, monkeypatch):
    monkeypatch.setattr(LAY, "W", W); monkeypatch.setattr(LAY, "H", H); st = first(); pl = _plan(st); n = len(pl["shots"]); k = next(k for k in ST.filmed(st) if k > 1 and k in CAM.causes(st, pl, [])); s = pl["shots"][k - 1]; ST.shots(st)[k - 1]["figures"] = []; monkeypatch.setattr(CAM, "_faces", lambda *a: [])
    clips = [str(tmp_path / f"c{i}.mp4") for i in range(n)]; write(clips[k - 1], acts(s["end"] - s["start"], 0.6, 1.2)); bare = open(clips[k - 1], "rb").read()
    out = CAM.over(st, pl, clips, [(s["start"] + 0.7, "splash")], str(tmp_path)); assert [i for i in range(n) if out[i] != clips[i]] == [k - 1] and open(clips[k - 1], "rb").read() == bare and STR._long(out[k - 1]) == pytest.approx(STR._long(clips[k - 1]), abs=0.05)
    clips[k - 1] = str(tmp_path / "none.mp4"); assert CAM.over(st, pl, clips, [(s["start"] + 0.7, "splash")], str(tmp_path)) == clips      # never a reason to stop a film


def test_the_writers_own_camera_words_are_laid_over_a_filmed_shot_and_a_third_push_in_a_row_is_left_out(monkeypatch, tmp_path):
    st = copy.deepcopy(first()); pl = _plan(st); n = len(pl["shots"]); laid = {}; monkeypatch.setattr(CAM, "moves", lambda c: MOVED); monkeypatch.setattr(CAM, "travels", lambda c: 0.0); monkeypatch.setattr(CAM, "_faces", lambda *a: []); n_ = iter(range(9999)); monkeypatch.setattr(SP, "_print", lambda c: str(next(n_))); monkeypatch.setattr(CAM, "_write", lambda c, keys, jolts, slow, out: laid.update({int(c): keys}) or out)
    for x in ST.shots(st): x["move"] = ""; x["figures"] = []; x["seconds"] = 3.0
    pl = _plan(st); k = next(k for k in range(2, n) if k in CAM.causes(st, pl, [])); monkeypatch.setattr(ST, "filmed", lambda st: [k]); ST.shots(st)[k - 1]["move"] = "a slow push in"; clips = [str(i) for i in range(1, n + 1)]
    CAM.over(st, pl, clips, [], str(tmp_path)); assert list(laid) == [k] and laid[k][0]["zoom"] == 1.0 and laid[k][-1]["zoom"] > 1.1 and CAM.over(st, pl, clips, [], str(tmp_path))[k - 1].endswith(f"cam{k - 1}.mp4")
    laid.clear(); ST.shots(st)[k - 1]["move"] = ""; CAM.over(st, pl, clips, [(s["start"] + 1.0, "splash") for s in pl["shots"]], str(tmp_path)); on = [i in laid for i in range(2, n + 1)]; assert any(on) and True not in [a and b and c for a, b, c in zip(on, on[1:], on[2:])] and any(a and b for a, b in zip(on, on[1:]))
    laid.clear(); monkeypatch.setattr(CAM, "travels", lambda c: 0.3); CAM.over(st, pl, clips, [(s["start"] + 1.0, "splash") for s in pl["shots"]], str(tmp_path)); assert not laid      # their own camera travels already

def test_a_shot_staged_by_code_gets_this_camera_these_seconds_and_this_measure(monkeypatch, tmp_path, setting):
    n_ = iter(range(9999)); monkeypatch.setattr(SP, "_print", lambda c: str(next(n_))); st = copy.deepcopy(first()); laid = {}; monkeypatch.setattr(CAM, "moves", lambda c: MOVED); monkeypatch.setattr(CAM, "travels", lambda c: 0.0); monkeypatch.setattr(CAM, "_faces", lambda *a: []); monkeypatch.setattr(CAM, "_write", lambda c, keys, jolts, slow, out: laid.update({int(c): keys}) or out); monkeypatch.setattr(ST, "filmed", lambda st: [])
    for i, x in enumerate(ST.shots(st)): x.update(move="", figures=[], seconds=3.0)
    pl = _plan(st); k = next(k for k in range(2, len(pl["shots"])) if k in CAM.causes(st, pl, [])); x, s = ST.shots(st)[k - 1], pl["shots"][k - 1]; clips = [str(i) for i in range(1, len(pl["shots"]) + 1)]; x["move"] = "a slow push in"; CAM.over(st, pl, clips, [], str(tmp_path)); assert not laid      # a picture has its slow move already
    x["stage"] = {"pieces": []}; s.pop("cam", None); setting("STORY_STAGE_ON", "TRUE"); setting("STORY_DIRECT_ON", "TRUE"); CAM.over(st, pl, clips, [], str(tmp_path)); assert list(laid) == [k] and laid[k][-1]["zoom"] > 1.1      # its written move is laid here and nowhere else
    laid.clear(); x["move"] = ""; s.pop("cam", None); CAM.over(st, pl, clips, [(s["start"] + 1.0, "splash")], str(tmp_path)); assert list(laid) == [k] and any(q.get("how") == "over" for q in laid[k]) and float(s["start"]) not in [a for a, _b in CAM.still(st, pl)]
    b, i = next((b, i) for b in st["beats"] for i, y in enumerate(b["shots"], 1) if y is x); b["sound"]["hits"] = [{"shot": i, "at": 0.4, "what": "splash"}]; s["deed"] = 1.7; assert next(y["at"] for c in CUT.sounds(st, pl)["beats"] for y in c["sound"]["hits"] if y["what"] == "splash" and y["shot"] == i and c["shots"][i - 1].get("stage")) == pytest.approx(1.7)

def test_the_sound_made_anew_leaves_every_shot_its_camera_and_a_new_clip_gets_a_new_one(monkeypatch, tmp_path):
    st = copy.deepcopy(first()); [x.update(move="") for x in ST.shots(st)]; pl = _plan(st); k = next(k for k in ST.filmed(st) if k > 1 and k in CAM.causes(st, pl, [])); ST.shots(st)[k - 1]["figures"] = []; laid = []; monkeypatch.setattr(CAM, "moves", lambda c: MOVED); monkeypatch.setattr(CAM, "travels", lambda c: 0.0)
    monkeypatch.setattr(CAM, "_faces", lambda *a: []); monkeypatch.setattr(CAM, "_write", lambda c, keys, jolts, slow, out: laid.append((c, keys)) or out); clips = [str(tmp_path / f"c{i}.mp4") for i in range(len(pl["shots"]))]; [open(c, "wb").write(c.encode()) for c in clips]; s = pl["shots"][k - 1]; s["end"] = s["start"] + 3.0
    CAM.over(st, pl, clips, [(s["start"] + 1.0, "splash")], str(tmp_path)); a = list(laid); assert [c for c, _k in a] == [clips[k - 1]]; laid.clear(); pl = json.loads(json.dumps(pl))      # as the archive keeps it
    CAM.over(st, pl, clips, [], str(tmp_path)); assert laid == a; laid.clear(); open(clips[k - 1], "wb").write(b"another"); CAM.over(st, pl, clips, [], str(tmp_path)); assert laid == []



# ------------------------------------------------------------------ a cut-out shoots in and lands
def test_a_cut_out_is_there_in_under_half_a_second_goes_past_its_place_and_back():
    keys = LIFT.way({"size": "half", "how": "slides", "from": "right", "to": "right"}, 900, 900, [], 2.0); at = lambda t: LAY._now(keys, t)["at"][0]; end = at(2.0); start = at(0.0)
    assert start > 1.1 and at(0.12) - end < 0.45 * (start - end) and min(at(i / 50) for i in range(100)) < end - 0.03 and at(0.7) == pytest.approx(end, abs=0.004)


# ------------------------------------------------------------------ a film may not stand still
GOOD = {"length_s": 40.0, "words_per_s": 2.4, "cuts": 12, "median_shot_s": 2.6, "longest_shot_s": 4.0, "third_rate_per_10s": [3, 3, 3], "frame0_light": 120.0, "frame0_sat": 90.0, "fade": False}
def test_a_film_of_standing_pictures_is_refused_and_a_still_one_too(monkeypatch):
    say = lambda still, own, calm=(): (monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(GOOD)), monkeypatch.setattr(FJ, "still_time", lambda p, o=(): still), monkeypatch.setattr(CAM, "stands", lambda p, o=(): own), STR.seen({"path": "x", "still": list(calm)}, "a b", "SHM2"))[3]
    assert say(8.0, 20.0)[0] == "" and say(18.0, 96.0)[0] == "" and say(40.0, 45.0)[0] == "" and say(21.7, 24.9)[0] == ""      # STOPS 2 Jan row 7: standing still is a note and holds nothing
    monkeypatch.setattr(CAM, "stands", lambda p, o=(): 1 / 0); assert "NOT CHECKED" in STR.seen({"path": "x"}, "a b", "SHM2")[1]

def test_only_a_shot_that_holds_still_in_its_scene_is_left_out_of_the_count(tmp_path):
    st = copy.deepcopy(first()); pl = _plan(st); ST.shots(st)[2]["act"] = "Nothing moves at all."; assert (pl["shots"][2]["start"], pl["shots"][2]["end"]) in CAM.still(st, pl)
    p = write(tmp_path / "a.mp4", acts(2.0, 1.0, 2.0)); assert FJ.still_time(p) > 30 and FJ.still_time(p, [(0.0, 1.0)]) < FJ.still_time(p) - 15


# ------------------------------------------------------------------ a bought clip: its dead beginning, and its main sound on its deed
def test_what_a_clip_stands_before_it_moves_is_left_out(tmp_path):
    src = write(tmp_path / "a.mp4", acts(5.2, 0.6, 5.2)); assert SP._wakes(src) == pytest.approx(0.5, abs=0.1); on = lambda p: next(t for t, x, _b in CAM.moves(p) if x >= CAM.NONE)
    out = SP._fit(src, str(tmp_path / "b.mp4"), 4.0); assert on(out) < 0.25 and STR._long(out) == pytest.approx(4.1, abs=0.1)

def test_the_hit_is_heard_on_the_frame_of_the_deed_wherever_the_clips_maker_put_it(tmp_path, monkeypatch):
    """The deed lies at 3.0 s of a clip of 5 s; the paper of its shot planned it at another second. The look names the moment (a quarter of a second apart), the code finds the frame."""
    monkeypatch.setattr(SP, "_DEEDS", {}); monkeypatch.setattr(SP, "_HEARD", {}); base = scene(); pics = [base.copy() for _ in range(5 * FPS)]
    for i in range(3 * FPS, 5 * FPS): pics[i][200:290, 40:150] = 250      # something large lands
    src = write(tmp_path / "a.mp4", pics); SP._keep_deed(src, {"begins": 11, "ends": 16, "heard": 13}, 20); assert SP._HEARD[SP._print(src)] == pytest.approx(3.0, abs=0.09)
    secs = 3.0; out = SP._fit(src, str(tmp_path / "b.mp4"), secs); d = SP._HEARD[SP._print(out)]; f = CAM.small(out, 24).astype(int); lands = (1 + int(np.argmax(np.abs(np.diff(f, axis=0)).mean((1, 2))))) / 24; assert d == pytest.approx(lands, abs=0.09)
    st = copy.deepcopy(first()); pl = _plan(st); k = next(k for k in ST.filmed(st) if k > 1); j = 0
    for b in st["beats"]:
        for i, x in enumerate(b["shots"], 1):
            j += 1
            if j == k: x["seconds"] = secs; b["sound"]["hits"] = [h for h in b["sound"]["hits"] if h["shot"] != i] + [{"shot": i, "at": 0.4, "what": "cup_rattle"}, {"shot": i, "at": 0.9, "what": "thud"}]
    t = 0.0
    for x, s in zip(ST.shots(st), pl["shots"]): s["start"], s["end"] = t, t + x["seconds"]; t += x["seconds"]
    clock = [{"beat": bi + 1, "start": s["start"], "end": s["end"]} for (bi, _x), s in zip([(bi, x) for bi, b in enumerate(st["beats"]) for x in b["shots"]], pl["shots"])]
    hits = lambda pl: {w: t - pl["shots"][k - 1]["start"] for t, w in SS.score(CUT.sounds(st, pl), clock, t_end)["hits"] if pl["shots"][k - 1]["start"] <= t < pl["shots"][k - 1]["end"]}; t_end = pl["shots"][-1]["end"]
    assert hits(pl)["thud"] == pytest.approx(0.9, abs=0.05); pl["shots"][k - 1]["deed"] = d; got = hits(pl); assert got["thud"] == pytest.approx(lands, abs=0.1) and 0.0 < got["cup_rattle"] < got["thud"]

def test_a_look_that_heard_nothing_leaves_the_planned_second(tmp_path, monkeypatch):
    monkeypatch.setattr(SP, "_DEEDS", {}); monkeypatch.setattr(SP, "_HEARD", {}); src = write(tmp_path / "a.mp4", acts(2.0, 0.5, 1.5))
    for said in ({"begins": 2, "ends": 5, "heard": 0}, {"begins": 2, "ends": 5}, {"begins": 2, "ends": 5, "heard": 8}): SP._keep_deed(src, said, 8); assert SP._DEEDS and not SP._HEARD

def test_the_run_hands_the_deed_to_the_plan_before_the_rests_are_cut(monkeypatch):
    seen = []; monkeypatch.setattr(CUT, "tight", lambda st, v, pl, got, ep, wd: seen.append([s.get("deed") for s in pl["shots"]]) or False); pl = {"shots": [{"start": 0.0, "end": 2.0, "deed": 1.0}, {"start": 2.0, "end": 4.0}, {"start": 4.0, "end": 5.0}]}
    STR._tight({}, {}, pl, {"heard": {2: 1.4, 3: 1.7}}, {}, "X", "."); assert seen == [[None, 1.4, None]]      # an older clip's second goes; one past the shot's end is none
