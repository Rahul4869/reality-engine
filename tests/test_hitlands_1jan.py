"""ORDER 9 (1 Jan 2027): the blow is seen when it is heard, a scene with a blow is never slowed, one bought clip always belongs to the climax, and what opens the film keeps its bought movement. No key, no network, no machine."""
import copy

import numpy as np
import pytest

from whatifs import flowplan as FP, paintalive as PA

RATE = 24.0


def scene(n, t0, secs, *hits, **flow):
    return {"n": n, "lines": [n], "t0": t0, "t1": t0 + secs, "secs": secs, "flow": {"goes": [], "who": ["a rower"], **flow}, "hits": [{"t": t0 + t, "what": w} for t, w in hits]}


def film(*rows):
    """rows = (seconds, the clip's seconds or None, its contact, hits): the film's shots, plans and what is known, each scene one whole painting of the same shore."""
    shots, plans, known, t = [], [], {"pics": {}, "views": {}, "lands": True, "cut": True}, 0.0
    for n, (secs, clip, contact, *hits) in enumerate(rows, 1):
        shots.append(scene(n, t, secs, *hits)); x = {"secs": secs, "layers": [{"pic": f"fields/s{n}.png", "near": 0, "fields": [], "size": 1.0, "flow": True, "place": "shore"}], "flow": True, "place": "shore"}; plans.append(x)
        if clip: known["views"][PA.name_of(x)] = {"pic": f"fields/c{n}.mp4", "still": f"fields/c{n}.png", "secs": clip, "head": 0.2, **({"contact": contact} if contact else {})}
        t += secs
    return shots, plans, known


@pytest.fixture(autouse=True)
def fits(monkeypatch): monkeypatch.setattr(PA, "_fit", lambda a, b: True)      # the words of one scene fit its neighbour's picture


def seen(x, contact):
    """The second of the scene on which the clip's jump is on screen."""
    f = x["layers"][0]["film"]; return (contact - f["skip"] * f["speed"]) / f["speed"]


# ------------------------------------------------------------------ the hit lands
def test_the_jump_of_the_clip_falls_on_the_second_of_the_hit():
    shots, plans, known = film((3.0, 5.0, 2.1, (1.6, "wood_thud"))); PA._place(plans, known, shots); f = plans[0]["layers"][0]["film"]
    assert f["speed"] == 1.0 and seen(plans[0], 2.1) == pytest.approx(1.6, abs=.02) and shots[0]["hits"][0]["t"] == pytest.approx(1.6)      # by its start alone: the sound stays on its word
    again = copy.deepcopy((plans, shots)); PA._place(plans, known, shots); assert (plans, shots) == again      # laid once more it says the same


def test_where_the_start_cannot_reach_it_the_sound_moves_half_a_second_at_most():
    shots, plans, known = film((4.8, 5.0, 1.2, (1.6, "wood_thud"))); PA._place(plans, known, shots); PA._place(plans, known, shots); assert shots[0]["hits"][0]["t"] == pytest.approx(seen(plans[0], 1.2), abs=.02) and .1 < abs(shots[0]["hits"][0]["t"] - 1.6) <= .5 and shots[0]["hits"][0]["told"] == 1.6
    known["views"].clear(); PA._place(plans, known, shots); assert shots[0]["hits"] == [{"t": 1.6, "what": "wood_thud"}]      # its clip is gone: the sound is back on its word
    shots, plans, known = film((4.8, 5.0, .7, (3.6, "wood_thud"))); PA._place(plans, known, shots); assert shots[0]["hits"][0]["t"] == 3.6 and "told" not in shots[0]["hits"][0]      # too far apart: everything stays


@pytest.mark.parametrize("contact, what", [(None, "wood_thud"), (2.1, "bird_song")])
def test_no_clear_jump_or_no_blow_leaves_the_clip_as_it_was(contact, what):
    shots, plans, known = film((3.0, 5.0, contact, (1.6, what))); PA._place(plans, known, shots); assert plans[0]["layers"][0]["film"]["skip"] == pytest.approx(.2) and shots[0]["hits"] == [{"t": 1.6, "what": what}]


def test_a_film_begun_before_keeps_its_clips_as_they_lie():
    shots, plans, known = film((6.0, 5.0, 2.1, (1.6, "wood_thud"))); known.pop("lands"); PA._place(plans, known, shots); f = plans[0]["layers"][0]["film"]; assert f["speed"] < 1 and f["skip"] == pytest.approx(.2) and shots[0]["hits"][0]["t"] == 1.6


def test_the_one_strong_jump_is_found_and_an_even_movement_has_none():
    even = [1.0 + .1 * (k % 3) for k in range(100)]; assert PA.contact(even, 0, 4.2, RATE) is None
    one = list(even); one[50] = 6.0; assert PA.contact(one, 0, 4.2, RATE) == pytest.approx(51 / RATE, abs=.01)
    two = list(one); two[80] = 5.5; assert PA.contact(two, 0, 4.2, RATE) is None and PA.contact(one[:4], 0, .1, RATE) is None


def test_a_clip_is_read_with_its_jump(tmp_path):
    import cv2
    path = str(tmp_path / "c.mp4"); out = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 180)); base = np.random.default_rng(3).integers(60, 200, (180, 320, 3), np.uint8); base = cv2.GaussianBlur(base, (0, 0), 9); base = cv2.normalize(base, None, 20, 235, cv2.NORM_MINMAX)
    for k in range(96): out.write(np.roll(base, 2 * k + (24 if k >= 50 else 0), axis=1))
    out.release(); why, secs, _head, _pics = PA.read(path); assert not why and PA.CONTACTS[path] == pytest.approx(50 / 24, abs=.1)


# ------------------------------------------------------------------ a blow is never slowed
def test_a_scene_with_a_blow_plays_at_its_own_speed_and_its_neighbour_lends_the_time():
    shots, plans, known = film((3.0, 5.4, None), (6.0, 5.0, 2.1, (1.6, "wood_thud")), (3.0, 5.4, None)); PA._place(plans, known, shots); f = plans[1]["layers"][0]["film"]
    assert f["speed"] == 1.0 and shots[1]["hits"][0]["t"] - 3.0 == pytest.approx(seen(plans[1], 2.1), abs=.02) and plans[1]["cover"]["parts"] and not plans[1]["cover"]["lead"] and sum(q["secs"] for q in PA.covered(plans[1])) == pytest.approx(6.0, abs=.02)
    quiet, plans_, known_ = film((3.0, 5.4, None), (6.0, 5.0, 2.1, (1.6, "bird_song")), (3.0, 5.4, None)); PA._place(plans_, known_, quiet); assert plans_[1]["layers"][0]["film"]["speed"] < 1


def test_a_scene_nobody_tells_is_lent_by_the_view_that_has_no_blow():
    shots, plans, known = film((3.0, 5.4, None), (2.0, None, None), (3.0, 5.4, 2.1, (1.6, "wood_thud"))); PA._place(plans, known, shots); assert seen(plans[2], 2.1) == pytest.approx(1.6, abs=.02) and all(after for _q, after in [(q, True) for q in plans[1]["cover"]["parts"]]) and "fields/c1.mp4" in str(plans[1]["cover"]) and "fields/c3.mp4" not in str(plans[1]["cover"])


def test_where_nobody_can_lend_a_blow_is_slowed_rather_than_a_picture_stands():
    shots, plans, known = film((6.0, 5.0, 2.1, (1.6, "wood_thud"))); PA._place(plans, known, shots); assert plans[0]["layers"][0]["film"]["speed"] < 1 and PA.cover(copy.deepcopy(plans), known) == 0


# ------------------------------------------------------------------ who gets the bought clips
def rows(shots): return [("view", f"v{s['n']}", s["secs"], (k, 0, {"secs": s["secs"]})) for k, s in enumerate(shots)]


def test_one_bought_clip_belongs_to_the_climax_also_when_nobody_named_the_strongest_scene():
    shots = [scene(n, (n - 1) * 5.0, 5.0, close=3 < n < 8) for n in range(1, 13)]; lines = [{"climax": True} if n == 11 else {"strike": True} if n == 9 else {} for n in range(1, 13)]
    got = PA.dearest({"shots": shots}, lines, rows(shots), most=4); assert got[:4] == ["v1", "v2", "v3", "v11"] and sorted(got) == sorted(f"v{n}" for n in range(1, 13))
    assert PA.dearest({"shots": shots}, lines, rows(shots), most=1)[0] == "v11" and PA.dearest({"shots": shots}, lines, rows(shots), up=True, most=1) == ["v1"]


def test_a_climax_that_has_its_clip_takes_no_second_place():
    shots = [scene(n, (n - 1) * 5.0, 5.0) for n in range(1, 13)]; lines = [{"climax": True} if n == 11 else {} for n in range(1, 13)]; left = [r for r in rows(shots) if r[1] != "v11"]; assert PA.dearest({"shots": shots}, lines, left, most=4)[:3] == ["v1", "v2", "v3"] and "v11" not in PA.dearest({"shots": shots}, lines, left, most=4)


def test_two_scenes_open_the_film_long(): assert FP.OPEN_MOST == 2
