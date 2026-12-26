"""A FILM THAT STANDS STILL IS MENDED BEFORE IT IS REFUSED (25 Dec 2026, the help desk's ruling 1): who stands in a picture is loose from its ground, breathes and starts at a sound; then a push that has a cause; then the air of the scene,
each measured after it (storylife). Fake mode, no keys, no money, no cutter: its mask is drawn here."""
import copy, os
import numpy as np
import pytest
from whatifs import filmjudge as FJ, storycam as CAM, storyfx as FX, storylayer as LAY, storylife as LIFE, storymask as MASK, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_motion_25dec import FPS, H, W, _plan, scene, write
from tests.test_story_pics import first

BODY = (60, 90, 120, 290)      # where the drawn figure stands

def drawn():
    import cv2
    im, m = scene(), np.zeros((H, W), np.uint8); l, t, r, b = BODY; cv2.rectangle(im, (l, t), (r, b), (40, 60, 220), -1); cv2.circle(im, (90, 100), 26, (230, 230, 240), -1); cv2.rectangle(m, (l, t), (r, b), 255, -1); cv2.circle(m, (90, 100), 26, 255, -1)
    for i in range(6): cv2.line(im, (l + 4, 150 + 20 * i), (r - 4, 158 + 20 * i), (250, 250, 250), 3)
    return im, m

@pytest.fixture
def stood(tmp_path, monkeypatch):
    """A clip of a standing picture with a slow push, and the cutter's mask of it."""
    im, m = drawn(); monkeypatch.setattr(LAY, "W", W); monkeypatch.setattr(LAY, "H", H); LIFE._DONE.clear(); import cv2
    z = lambda i: 1 + 0.10 * i / (2 * FPS); pics = [cv2.warpAffine(im, np.float64([[z(i), 0, W / 2 * (1 - z(i))], [0, z(i), H / 2 * (1 - z(i))]]), (W, H), borderMode=cv2.BORDER_REPLICATE) for i in range(2 * FPS)]
    monkeypatch.setattr(MASK, "masked", lambda pic, out: (cv2.imwrite(out, m), out)[1]); return write(tmp_path / "c.mp4", pics), pics, m

def frames(p):
    import cv2
    cap = cv2.VideoCapture(p); out = []
    while (r := cap.read())[0]: out.append(r[1])
    return out

def test_who_stands_moves_by_himself_and_the_place_and_the_camera_stay(stood, tmp_path):
    clip, pics, m = stood; out = LIFE.made(clip, str(tmp_path / "o.mp4"), 1.0, 2.0, LIFE.loosened(clip, str(tmp_path), "life1"), [0.7]); got, was = frames(out), frames(LIFE.made(clip, str(tmp_path / "b.mp4"), 1.0, 2.0)); assert len(got) == len(was) == len(pics) and CAM.stands(clip) == 100.0 and CAM.stands(out) < 85.0
    d = lambda i: np.abs(got[i].astype(int) - was[i]).mean(2); far = np.ones((H, W), bool); far[60:, 30:150] = False; assert d(0).mean() < 3 and all(d(i)[far].mean() < 5 for i in (0, 20, 40)) and d(20)[90:290, 40:140].mean() > 8      # the first picture is the one it was; far from him nothing changed

def test_breath_camera_and_air_lie_in_one_writing_and_the_camera_is_storycams_own(stood, tmp_path):
    clip = stood[0]; keys = [{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}, {"t": 1.0, "at": [0.4, 0.4], "zoom": 1.2}]; a = frames(CAM._write(clip, keys, [0.5], 1.0, str(tmp_path / "a.mp4"))); b = frames(LIFE.made(clip, str(tmp_path / "b.mp4"), 1.0, 2.0, keys=keys, jolts=[0.5])); assert len(a) == len(b) and all(np.abs(x.astype(int) - y).max() == 0 for x, y in zip(a, b))
    air = frames(LIFE.made(clip, str(tmp_path / "c.mp4"), 1.0, 2.0, keys=keys, jolts=[0.5], air="snow")); assert np.abs(air[20].astype(int) - b[20]).mean() > 3

def test_what_he_holds_and_what_a_cut_went_through_go_with_him_and_no_smear_shows(tmp_path, monkeypatch):
    import cv2
    g = np.full((H, W, 3), (120, 60, 70), np.uint8); m = np.zeros((H, W), np.uint8); cv2.rectangle(g, (60, 60), (110, 200), (40, 60, 220), -1); cv2.rectangle(m, (60, 60), (110, 200), 255, -1)      # a hand that holds ...
    g[201:290, 40:130] = (210, 220, 230); g[[y for y in range(201, 290) if y % 12 < 6], 40:130] = (150, 160, 170); m[201:290, 40:86] = 255      # ... a striped cloth, of which the cut took the left half with it
    m = cv2.GaussianBlur(m, (0, 0), 1.2); pic = str(tmp_path / "p.png"); cv2.imwrite(pic, g); monkeypatch.setattr(MASK, "masked", lambda p, out: (cv2.imwrite(out, m), out)[1]); place, figs, held = LIFE.loose(pic, str(tmp_path), "p"); E, at = np.eye(3), 0.6
    wrong = lambda *h: (np.abs(LIFE.drawn(place, figs, E, 0.0, 2.0, [0.5], (W, H), *h)[205:285, 44:126].astype(int) - g[205:285, 44:126]).max(2) > 12).mean(); assert wrong(held) < 0.025 < wrong(), (wrong(held), wrong())      # at rest it is the drawn picture again, across the cut too
    one, two = LIFE.drawn(place, figs, E, at, 2.0, [0.5], (W, H)), LIFE.drawn(place, figs, E, at, 2.0, [0.5], (W, H), held); cut = lambda p: np.abs(p[212:260, 80].astype(int) - p[212:260, 92]).mean(); assert cut(two) < 0.5 * cut(one), (cut(one), cut(two))      # when he moves, a stripe goes on over the cut
    w, base, (x0, y0) = held[0]; k = lambda x, y: float(w[y - y0, x - x0]) if 0 <= y - y0 < w.shape[0] and 0 <= x - x0 < w.shape[1] else 0.0
    assert k(100, 204) > 0.8 > k(100, 215) > k(100, 221) and k(90, 250) > 0.6 and k(20, 100) == 0.0 == k(85, 30)      # close under his hand it goes with him, further down less; beside and over his head the place stays

def test_dust_lies_behind_him_and_never_on_a_face(stood, tmp_path, monkeypatch):
    clip = stood[0]; monkeypatch.setattr(FX, "DRAW", {**FX.DRAW, "dust": lambda f, u, t, secs: f * 0 + 255}); white = lambda p, y, x: p[y, x].min() > 245
    for life in (LIFE.loosened(clip, str(tmp_path), "l1"), LIFE.before(clip, str(tmp_path), "l2")):
        f = frames(LIFE.made(clip, str(tmp_path / "d.mp4"), 1.0, 2.0, life, air="dust"))[12]; assert white(f, 60, 20) and white(f, 300, 160) and not white(f, 100, 90) and not white(f, 200, 100)
    one, real, got = LIFE.loosened(clip, str(tmp_path), "l1"), LIFE.drawn, []; monkeypatch.setattr(LIFE, "drawn", lambda *a: got.append(a[7]) or real(*a)); LIFE.made(clip, str(tmp_path / "h.mp4"), 1.0, 2.0, one); assert got and all(h is one["held"] and len(h) == len(one["figures"]) for h in got)      # what they hold goes along in the film too

def test_he_is_cut_once_and_nobody_is_loosened_by_a_cut_that_is_not_clean(stood, tmp_path, monkeypatch):
    clip = stood[0]; one = LIFE.loosened(clip, str(tmp_path), "life1"); monkeypatch.setattr(MASK, "masked", lambda *a: 1 / 0); assert one and LIFE.loosened(clip, str(tmp_path), "life1") is one
    import cv2; fog = cv2.GaussianBlur(stood[2], (0, 0), 14)
    for m in (fog, np.zeros((H, W), np.uint8)): LIFE._DONE.clear(); monkeypatch.setattr(MASK, "masked", lambda pic, out: (cv2.imwrite(out, m), out)[1]); pytest.raises(ValueError, LIFE.loosened, clip, str(tmp_path), "life2"); assert LIFE.loosened(clip, str(tmp_path), "life2") is None      # it says why, once

def test_the_way_of_a_pan_that_stops_is_followed_and_a_shaking_camera_is_noticed(tmp_path):
    import cv2
    big = cv2.resize(scene(5), (W, 2 * H), interpolation=cv2.INTER_CUBIC); film = lambda name, ys: write(tmp_path / name, [cv2.warpAffine(big, np.float64([[1, 0, 0], [0, 1, -y]]), (W, H)) for y in ys])
    w = LIFE._way(film("stops.mp4", [min(120.0, 4.0 * i) for i in range(60)]))[1]; assert w and w[-1][1, 2] == pytest.approx(-120, abs=2.5) and w[-6][1, 2] == pytest.approx(w[-1][1, 2], abs=1.0); assert LIFE._way(film("shakes.mp4", [40 + 5 * (-1) ** (i // 2) for i in range(48)])) == (None, None)

def test_he_never_sinks_under_his_drawn_size_and_a_start_is_quick_and_settles():
    box = (0.3, 0.3, 0.7, 0.9); p = [LIFE.pose(0, box, i / 30, 3.0, [1.0]) for i in range(90)]; assert LIFE.pose(0, box, 0.0, 3.0, [1.0]) == (0.0, 0.0, 0.0, 0.0)
    assert max(q[0] for q in p[30:35]) > 0.03 and max(range(90), key=lambda i: p[i][0]) - 30 in (2, 3, 4) and abs(p[60][0] - LIFE.pose(0, box, 2.0, 3.0, [])[0]) < 0.002; assert min((1 + q[3]) * (1 + q[0]) for q in p) > 0.99
    assert all(LIFE.pose(0, (0.0, 0.3, 1.0, 0.7), i / 30, 3.0, [1.0])[2] == 0.0 for i in range(90))      # people round a table do not tip with it

def test_the_whole_picture_behind_a_pan_is_put_together_again(tmp_path):
    import cv2
    big = cv2.resize(scene(5), (W, 2 * H), interpolation=cv2.INTER_CUBIC); pics = [cv2.warpAffine(big, np.float64([[1, 0, 0], [0, 1, -y]]), (W, H)) for y in np.linspace(0, 0.5 * H, 48)]; clip = write(tmp_path / "pan.mp4", pics)
    whole, T = LIFE._picture(clip, LIFE._way(clip)[0]); assert abs(whole.shape[0] - 1.5 * H) < 8 and abs(whole.shape[1] - W) < 8; y = int(-T[1, 2]); n = min(whole.shape[0], int(1.5 * H)) - 8; x = min(W, whole.shape[1]) - 8
    assert y == 0 and np.abs(whole[8:n, 8:x].astype(int) - big[8:n, 8:x]).mean() < 9


# ------------------------------------------------------------------ the order of a whole film's mending
@pytest.fixture
def desk(monkeypatch, tmp_path):
    """A film whose shots stand by `v`: shot -> (nothing moves, nothing moves by itself), and what each step makes of it. Everything that costs time is a stand-in."""
    st = copy.deepcopy(first()); xs = ST.shots(st)
    for x in xs: x.update(move="", figures=["YOU"], seconds=3.0, act="", end="", take="picture", start="A room."); x.pop("layers", None); x.pop("effect", None); x.pop("stage", None)
    pl = _plan(st); n = len(xs); v = {str(k): (0.0, 100.0) for k in range(1, n + 1)}; steps = {"breath": 25.0, "push": 0.0, "air": 60.0}; did = []; had = {}; held = {}; pl["was held"] = held
    def made(clip, out, slow, secs, life=None, starts=(), keys=(), jolts=(), air="", hold=None, up=0.0):
        held[int(clip)] = (hold, list(starts)); now = {"breath": "place" in (life or {}), "push": len(keys) > 1, "air": air}; new = [h for h, w in now.items() if w and not had.get(clip, {}).get(h)]; had[clip] = now; did.extend((h, int(clip), air) for h in new); a, b = v[clip]
        v[out] = (0.0 if now["push"] else a, max(0.0, b - sum(steps[h] for h, w in now.items() if w))); return out
    monkeypatch.setattr(FJ, "still_time", lambda p, o=(): v[p][0]); monkeypatch.setattr(CAM, "stands", lambda p, o=(): v[p][1]); monkeypatch.setattr(CAM, "travels", lambda c: 0.0); monkeypatch.setattr(CAM, "_faces", lambda *a: [])
    monkeypatch.setattr(SP, "_print", str); monkeypatch.setattr(LIFE, "loosened", lambda clip, wd, name: {"place": 1}); monkeypatch.setattr(LIFE, "before", lambda clip, wd, name: {"who": 1}); monkeypatch.setattr(LIFE, "made", made); monkeypatch.setattr(CAM, "way", lambda why, *a: ([{"t": 0.0, "at": [0.5, 0.5], "zoom": 1.0}, {"t": why[0][0], "at": [0.5, 0.5], "zoom": 1.1, "how": "over"}], []))
    clips = [str(k) for k in range(1, n + 1)]; return st, pl, clips, v, steps, did, lambda hits=(), units=(), silences=(): LIFE.mended(st, pl, clips, list(clips), list(hits), list(units), str(tmp_path), "S1", list(silences))

def test_people_live_in_every_standing_shot_of_a_film_under_the_limits_too_and_nothing_more_is_done(desk):
    st, pl, clips, v, _s, did, run = desk; v.update({k: (0.0, 100.0 if int(k) % 2 else 0.0) for k in clips}); ST.shots(st)[2]["take"] = "held"; out = run(); odd = [k for k in range(1, len(clips) + 1) if k % 2]      # half of it stands: neither limit is passed
    assert did == [("breath", k, "") for k in odd if k != 3] and [k for k, (a, b) in enumerate(zip(out, clips), 1) if a != b] == [k for k in odd if k != 3] and "life" not in pl["shots"][2]      # the shot that is held on purpose stays held, a shot that moves is not touched

def test_in_the_silence_before_a_punch_they_hold_their_breath(desk, tmp_path, monkeypatch):
    _st, pl, clips, _v, _s, _did, run = desk; s = pl["shots"][3]; e = s["end"]; run(hits=[(s["start"] + 1.0, "splash"), (e - 0.3, "splash")], silences=[(e - 0.5, e)]); held = pl["was held"]; assert held[4] == (pytest.approx(e - 0.5 - s["start"], abs=0.002), [1.0]) and all(h is None for k, (h, _t) in held.items() if k != 4)
    monkeypatch.undo(); monkeypatch.setattr(LAY, "W", W); monkeypatch.setattr(LAY, "H", H); LIFE._DONE.clear(); im, m = drawn(); import cv2
    monkeypatch.setattr(MASK, "masked", lambda pic, out: (cv2.imwrite(out, m), out)[1]); clip = write(tmp_path / "s.mp4", [im] * (2 * FPS)); life = LIFE.loosened(clip, str(tmp_path), "s"); go = lambda name, hold: frames(LIFE.made(clip, str(tmp_path / name), 1.0, 2.0, life, [0.7], hold=hold)); d = lambda f, a, b: np.abs(f[a].astype(int) - f[b]).mean()
    n = FPS; free, still_ = go("a.mp4", None), go("b.mp4", 1.0); assert d(still_, 0, n) > 1.0 and d(still_, n + 2, 2 * n - 1) < 0.4 < d(free, n + 2, 2 * n - 1)      # he moves up to the silence, and in it nothing does

def test_a_cutter_that_cannot_work_is_not_asked_shot_after_shot(desk, monkeypatch):
    n = []; monkeypatch.setattr(LIFE, "loosened", lambda clip, *a: n.append(clip) or 1 / 0); desk[-1](); assert len(n) == 2

def test_breath_comes_first_in_every_standing_shot_and_nothing_more_when_that_is_enough(desk):
    st, pl, clips, v, steps, did, run = desk; steps["breath"] = 45.0; out = run(); assert [h for h, _k, _a in did] == ["breath"] * len(clips) and [k for _h, k, _a in did] == list(range(1, len(clips) + 1)) and not set(out) & set(clips) and pl["shots"][0]["life"] == ["breath"]

def test_then_a_push_only_where_something_calls_it_and_then_the_air_longest_first_until_it_is_enough(desk):
    st, pl, clips, v, steps, did, run = desk; s = pl["shots"][3]; out = run(hits=[(s["start"] + 1.0, "splash")]); assert [k for h, k, _a in did if h == "push"] == [4] and pl["shots"][3]["cam"]["keys"][-1]["t"] == 1.0
    air = [k for h, k, _a in did if h == "air"]; assert 0 < len(air) < len(clips) and [h for h, _k, _a in did] == sorted((h for h, _k, _a in did), key=["breath", "push", "air"].index); share = sum(v[o][1] for o in out) / len(out); assert share <= STR.STANDS_MOST and share + 60.0 / len(out) > STR.STANDS_MOST
    assert {a for h, _k, a in did if h == "air"} == {"dust"} and pl["shots"][3]["life"][:2] == ["breath", "a push"]

def test_the_longest_standing_shot_gets_the_air_first(desk):
    _st, pl, _clips, _v, steps, did, run = desk; steps["breath"] = 0.0; pl["shots"][5]["end"] += 40.0; run(); assert [k for h, k, _a in did if h == "air"][0] == 6

def test_a_picture_that_stands_dead_is_pushed_without_a_sound_too_but_never_three_in_a_row(desk):
    _st, _pl, clips, v, steps, did, run = desk; v.update({k: (100.0, 55.0) for k in clips}); steps["air"] = 0.0; run(); near = [k for h, k, _a in did if h == "push"]; assert near and 1 not in near and not any({k, k + 1, k + 2} <= set(near) for k in near)

def test_snow_and_rain_only_where_the_scene_has_them_and_no_second_effect_over_a_first(desk):
    st, _pl, clips, _v, steps, did, run = desk; xs = ST.shots(st); xs[0]["start"] = "A street in heavy rain."; xs[1]["start"] = "Deep snow in the yard."; xs[2]["effect"] = "pink"; steps["breath"] = steps["air"] = 0.0; run(); air = {k: a for h, k, a in did if h == "air"}; assert air[1] == "rain" and air[2] == "snow" and 3 not in air and air[4] == "dust" and ("breath", 3, "") not in did

def test_what_stands_on_purpose_what_moves_and_what_the_stage_moves_is_left_alone(desk, setting):
    setting("STORY_STAGE_ON", "TRUE"); setting("STORY_DIRECT_ON", "TRUE"); st, _pl, clips, v, _s, did, run = desk; xs = ST.shots(st); xs[1]["act"] = "He stands motionless."; xs[2]["stage"] = {"pieces": [{"id": "YOU"}]}; xs[6].update(stage={"pieces": [{"id": "YOU"}]}, unstaged={"why": "no drawing"}); v["4"] = (0.0, 20.0); v["5"] = (0.0, 80.0); run(); assert not {2, 3, 4} & {k for _h, k, _a in did} and ("breath", 5, "") not in did and ("breath", 6, "") in did and ("breath", 7, "") in did      # 7: its stage fell, so it is a picture that stands like any other

def test_a_figure_starts_at_a_sound_and_at_its_own_word_never_at_a_strangers_nor_at_steps():
    x = {"figures": ["YOU"]}; s = {"start": 10.0, "end": 14.0}; hits = [(10.5, "thud_soft"), (11.6, "steps_stone"), (15.0, "splash")]; units = [{"speaker": "YOU", "start": 12.0}, {"speaker": "YOU", "start": 12.3}, {"speaker": "NARRATOR", "start": 13.0}]; assert LIFE._starts(x, s, hits, units) == [0.5, 2.0]

def test_the_same_shot_is_written_once_however_often_the_film_is_put_together(desk, monkeypatch):
    _st, _pl, _clips, _v, steps, did, run = desk; steps["breath"] = 45.0; real, n = LIFE.made, []; monkeypatch.setattr(LIFE, "made", lambda clip, out, *a: n.append(out) or open(out, "w").close() or real(clip, out, *a)); one = run(); had = len(n); assert had and run() == one and len(n) == had

def test_in_a_stopped_world_nobody_breathes_and_nobody_starts_at_a_cricket(desk):
    _st, pl, _clips, _v, _s, did, run = desk; rows = pl["shots"]; run(hits=[(rows[2]["start"] + 1.0, "stop"), (rows[4]["start"] + 0.5, "go")]); assert did and not {3, 4, 5} & {k for _h, k, _a in did}; assert LIFE._halted(rows, [(rows[-2]["start"], "stop")]) == {len(rows) - 1, len(rows)}
    assert LIFE._starts({"figures": []}, {"start": 0.0, "end": 9.0}, [(1.0, "cricket"), (2.0, "wind_whistle"), (3.0, "stop"), (4.0, "chair_creak")], []) == [4.0]

def test_nothing_of_it_ever_stops_a_film(desk, monkeypatch):
    _st, _pl, clips, _v, _s, did, run = desk; monkeypatch.setattr(LIFE, "loosened", lambda *a: 1 / 0); out = run(); assert out != clips and "breath" not in {h for h, _k, _a in did}; monkeypatch.setattr(CAM, "stands", lambda p, o=(): 1 / 0); assert run() == clips

def test_the_film_is_put_together_from_the_mended_shots_and_the_writer_is_not_offered_the_dust(monkeypatch):
    import inspect
    assert "LIFE.mended(st, pl, got[\"clips\"], CAM.over(" in inspect.getsource(STR.film) and 'units, wd, ep, t["score"].get("silences") or [])' in inspect.getsource(STR.film) and "dust" in FX.DRAW and "dust" not in FX.EFFECTS and "dust" not in str(ST.form()).split('"effect"')[1][:400]
