"""K43b (31 Dec 2026): the breath is a few frames, only before a height and four a film at most; a finished figure is not left on screen; a still start is cut away. Offline, made-up material."""
import copy
import cv2, numpy as np, pytest, soundfile as sf
from whatifs import comicfilm as CF, paintalive as PA, paintfilm as PF, paintlive as PL, score as SC, storysound as SS

S, N = 4.4, 30


def _film(great=(24,), hit_at=None, mark="climax"):
    units = [{"line": i, "who": "", "start": i * S, "end": i * S + 4.0, "words": [{"w": f"w{k}", "s": round(i * S + k * .6, 3), "e": round(i * S + k * .6 + .4, 3)} for k in range(6)]} for i in range(N)]
    hits = {i: round(i * S + (1.8 if hit_at is None else hit_at), 3) for i in great}
    shots = [{"n": i + 1, "lines": [i + 1], "t0": i * S, "t1": (i + 1) * S, "secs": S, "layers": [{"place": "p"}], "flow": {"goes": [], "who": []}, "hits": [{"t": hits[i], "what": "slap"}] if i in hits else []} for i in range(N)]
    script = {"painted": {"shots": shots, "plans": [{"secs": S, "layers": []} for _ in shots]}, "rows": [{"line": i, "word": 0, "kind": "scene"} for i in range(N)], "paper": {},
              "lines": [{"say": "w0 w1 w2 w3 w4 w5", "who": "", **({mark: True} if i in great and mark else {})} for i in range(N)]}
    return script, {"clock": CF.clock_of(units), "seconds": N * S, "units": units}, hits


@pytest.fixture(autouse=True)
def scored(monkeypatch): monkeypatch.setattr(SC, "on", lambda s, total: True)


# ------------------------------------------------------------------ 1. the breath
def test_a_breath_is_three_frames_of_24_at_least_and_a_fifth_of_a_second_at_most():
    script, v, hits = _film(); got = PF.breaths(script, v)
    assert len(got) == 1 and got[0][1] == pytest.approx(hits[24], abs=1e-3) and 0.125 <= got[0][1] - got[0][0] <= 0.2 + 1e-9


def test_only_a_scene_marked_height_takes_a_breath():
    script, v, _h = _film(mark=""); assert PF.breaths(script, v) == []
    for mark in ("climax", "strike", "moment", "big", "send"):
        script, v, _h = _film(mark=mark); assert len(PF.breaths(script, v)) == 1, mark


def test_a_film_takes_four_breaths_at_most():
    script, v, hits = _film(great=(4, 8, 12, 16, 20, 24)); got = PF.breaths(script, v)
    assert len(got) == 4 and got == sorted(got) and any(b == pytest.approx(hits[24], abs=1e-3) for _a, b in got)


def test_the_picture_catches_up_at_most_1_35_times_as_fast_and_is_together_again():
    P = {"breath": [2.0, 2.2]}; t = np.arange(0, 4, 1 / 600); p = np.array([PL.breathed(P, x) for x in t]); speed = np.diff(p) * 600
    assert speed.max() <= 1.35 + 1e-6 and speed.min() >= -1e-9 and np.allclose(p[t >= 2.2 + 0.2 / 0.35 + .01], t[t >= 2.2 + 0.2 / 0.35 + .01])


def test_where_it_cannot_catch_up_the_breath_is_shorter_or_left_out():
    hold = lambda at: PF.breaths(*_film(hit_at=at, mark="big")[:2])
    a, b = hold(S - 0.4)[0]; assert b - a == pytest.approx(0.35 * 0.4, abs=0.02)      # 0.4 s to catch up in: a shorter breath
    assert hold(S - 0.2) == [] and hold(0.1) == []      # no room behind it, or before it


def test_every_segment_and_the_sound_hold_together(tmp_path, monkeypatch):
    script, v, hits = _film(great=(8, 24)); got = PF.breaths(script, v); segs = [s for s in PF.segments(script, v) if s["plan"].get("breath")]
    assert [s["shot"] for s in segs] == [8, 24] and all(s["plan"]["breath"] == pytest.approx([a - s["shot_from"] / s["fps"], b - s["shot_from"] / s["fps"]], abs=0.02) for s, (a, b) in zip(segs, got))
    monkeypatch.setattr(SC, "wave", lambda script, clock, total, fid, blow=None: (np.full(int(total * SS._SR), 0.1), []))
    CF.bed(script, v["clock"], v["seconds"], "F1", str(tmp_path / "bed.wav"), SS._SR); y = sf.read(str(tmp_path / "bed.wav"))[0]
    a, b = got[0]; level = lambda t: 20 * np.log10(abs(y[int(t * SS._SR)]) / 0.1 + 1e-12)
    assert level((a + b) / 2) == pytest.approx(-15, abs=0.2) and level(a - 0.3) == pytest.approx(0, abs=0.1) and level(b + 0.2) == pytest.approx(0, abs=0.1)


def _room(shift=0, light=1.0, disc=100):
    g = np.random.default_rng(4).integers(0, 255, (60, 104), np.uint8); f = cv2.resize(g, (416, 240), interpolation=cv2.INTER_CUBIC)
    f = np.roll(cv2.cvtColor(f, cv2.COLOR_GRAY2BGR), shift, axis=1); cv2.circle(f, (disc, 120), 35, (30, 200, 250), -1)
    return np.clip(f.astype(np.float32) * light, 0, 255).astype(np.uint8)


def test_the_camera_and_the_light_go_on_during_the_breath_only_where_the_clip_has_them():
    diff = lambda a, b: float(np.abs(a[30:-30, 40:-40].astype(float) - b[30:-30, 40:-40]).mean())
    held = _room()
    assert np.array_equal(PL.goes_on(held, _room(disc=180)), held)      # only a figure moved: the picture stands
    assert diff(PL.goes_on(held, _room(shift=6, disc=106)), _room(shift=6, disc=106)) < 0.3 * diff(held, _room(shift=6, disc=106))      # the camera
    assert PL.goes_on(held, _room(light=1.12)).mean() == pytest.approx(held.mean() * 1.12, rel=0.03)      # the light


# ------------------------------------------------------------------ 2. the cuts
def _two(end=3.3, head=0.4, secs=S):
    views = [{"w": 1280, "h": 720, "secs": secs, "layers": [{"pic": f"p{k}.png", "flow": f"s{k}"}]} for k in (0, 1)]
    clips = [{"pic": "a.mp4", "still": "p0.png", "secs": 4.875, "head": head, **({"end": end} if end else {})}, {"pic": "b.mp4", "still": "p1.png", "secs": 4.875, "head": 0.4}]
    return views, {"views": {PA.name_of(v): c for v, c in zip(views, clips)}, "pics": {}}


def test_a_long_settled_tail_is_given_to_the_next_scene_and_nobody_stands_done_for_half_a_second():
    plans, known = _two(); PA.lay(plans, known); a, b = plans; film = a["layers"][0]["film"]
    on_screen = S - a["early"]; stands = on_screen - (3.3 - film["skip"]) / film["speed"]
    assert 0 < a["early"] <= PA.EARLY_MOST and film["speed"] >= 0.85 and stands <= 0.5 + 0.02 and 0.85 <= b["layers"][0]["film"]["speed"] <= S / (S + a["early"]) + 1e-3 and b["lead"] == a["early"]
    again = copy.deepcopy(plans); PA.lay(again, known); assert again == plans      # laid again it says the same
    plans, known = _two(end=4.4); PA.lay(plans, known); assert "early" not in plans[0] and 0.85 <= plans[0]["layers"][0]["film"]["speed"] < 1


def test_the_cut_moves_with_it_and_the_film_stays_as_long():
    plans, known = _two(); PA.lay(plans, known); units = [{"line": i, "who": "", "start": i * S, "end": i * S + 4, "words": [{"w": "w", "s": i * S, "e": i * S + 4}]} for i in (0, 1)]
    shots = [{"n": i + 1, "lines": [i + 1], "t0": i * S, "t1": (i + 1) * S, "layers": [{"place": "p"}]} for i in (0, 1)]
    a, b = PF.segments({"painted": {"shots": shots, "plans": plans}, "lines": [{}, {}]}, {"clock": CF.clock_of(units), "seconds": 2 * S})
    assert a["to"] == b["from"] == b["shot_from"] == round((S - plans[0]["early"]) * a["fps"]) and b["to"] == round(2 * S * a["fps"]) and a["plan"]["secs"] == pytest.approx(a["frames"] / a["fps"], abs=1e-3)


def _clip(path, starts):
    wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, (832, 480)); x = 100.0
    for k in range(116):
        x += 6 if k / 24 >= starts else 0; f = np.full((480, 832, 3), 40, np.uint8); cv2.circle(f, (int(x), 240), 90, (60, 200, 250), -1); wr.write(f)
    wr.release(); return path


def test_a_start_in_which_nothing_moves_for_04_s_is_cut_away_whole(tmp_path):
    a = _clip(str(tmp_path / "a.mp4"), 1.0); head = PA.read(a, PA.FLOW_PICS)[2]
    assert 0.9 <= PA._head(a, head, scene=True) <= 1.05
    b = _clip(str(tmp_path / "b.mp4"), 0.2); head = PA.read(b, PA.FLOW_PICS)[2]
    assert PA._head(b, head, scene=True) <= PA.BREATH_S


def test_what_neither_way_reaches_is_the_deeds_end_seen_again_closer_and_nobody_stands_done():
    plans, known = _two(end=2.6); PA.lay(plans, known); a = plans[0]; first, again = PA.covered(a, S - a["early"])
    done = (2.6 - 0.4) / a["layers"][0]["film"]["speed"]; f = again["layers"][0]["film"]
    assert first["secs"] - done <= PA.STAND_DONE_S + 0.01 and again["cam"] == PA.CLOSER and f["speed"] >= 0.85
    assert again["secs"] - (2.6 - f["skip"]) / f["speed"] <= PA.STAND_DONE_S and first["secs"] + again["secs"] == pytest.approx(S - a["early"], abs=0.01)


def test_a_figure_before_an_even_wall_is_no_camera_and_holds():
    wall = lambda x: cv2.circle(np.full((480, 832, 3), 40, np.uint8), (x, 240), 90, (60, 200, 250), -1, cv2.LINE_AA)
    assert np.array_equal(PL.goes_on(wall(300), wall(370)), wall(300))
