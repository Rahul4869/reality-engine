"""K87: the rules laid over a planned scene. Each one acts where its fault can be seen and leaves every other movement as it is (1 January 2027)."""
import copy
import math

from whatifs import moverules as MR

A = 9 / 16


def plan(**shot):
    return {"tall": False, "recipe": "blow", "secs": 3.0, "heads": [{"at": [.4, .4], "r": .05}, {"at": [.52, .4], "r": .05}],
            "shots": [{"at": 0.0, "cam": [[0, .5, .5, 1.5], [1, .5, .5, 1.5]], "acts": [], "fx": [], "hits": [], **shot}]}


BODY = {"k": "pull", "at": [.4, .55], "r": [.2, .3], "core": .6, "d": [.03, 0], "w": ["go", 0, 1, "io"], "head": [.4, .4, .05]}


def test_a_body_does_not_take_its_neighbours_head_along():
    p = plan(acts=[copy.deepcopy(BODY)]); at = lambda a: MR._shift(a, .52, .4 * A, A) * 1.5 * 1920
    assert at(p["shots"][0]["acts"][0]) > MR.NEIGHBOUR_PX      # the fault is there before
    assert MR.spare_neighbours(p) == 1
    a = p["shots"][0]["acts"][0]; assert at(a) <= MR.NEIGHBOUR_PX + .1 and abs(a["d"][0]) > 0


def test_alone_or_pressed_by_a_great_thing_it_stays_as_it_is():
    p = plan(acts=[copy.deepcopy(BODY)]); p["heads"] = p["heads"][:1]; before = copy.deepcopy(p["shots"]); MR.spare_neighbours(p); assert p["shots"] == before
    p = plan(acts=[{**copy.deepcopy(BODY), "great": 1}]); before = copy.deepcopy(p["shots"]); MR.spare_neighbours(p); assert p["shots"] == before


WAVE = {"k": "wave", "at": [.5, .8], "r": [.5, .2], "core": .4, "amp": .004, "f": .6, "len": .1, "dir": 0.0}


def test_a_horizon_stays_straight_beside_the_sea_and_its_own_ripples_go_on():
    y = .66 * A; p = plan(acts=[dict(WAVE)]); MR.bound_waves(p, [[.1, y, .9, y]]); a = p["shots"][0]["acts"][0]
    assert max(a["amp"] * MR._weight(a, .1 + .8 * i / 40, y, A) for i in range(41)) * 1.5 * 1920 <= MR.LINE_PX + .05 and a["amp"] == WAVE["amp"] and a["at"][1] - a["r"][1] / A > .65      # the sea begins under it, as lively as before
    p = plan(acts=[dict(WAVE)]); MR.bound_waves(p, [[.45, .8 * A, .55, .8 * A]]); assert p["shots"][0]["acts"][0] == WAVE      # a short line is the water itself


def test_only_a_glow_on_water_is_weak_and_never_a_light_the_reader_saw():
    fx = [{"k": "glow", "at": [.5, .8], "r": .1, "a": .6}, {"k": "ring", "at": [.5, .8], "a": .9}, {"k": "bolt", "a0": [.5, 0], "b0": [.5, .8]}, {"k": "glow", "at": [.2, .2], "r": .1, "a": .6}]
    p = plan(fx=copy.deepcopy(fx)); MR.cap_glows(p, [[.5, .8, .3, .1]]); assert p["shots"][0]["fx"][0]["a"] == MR.WATER_GLOW and p["shots"][0]["fx"][1:] == fx[1:]
    p = plan(fx=copy.deepcopy(fx)); MR.cap_glows(p, [[.5, .8, .3, .1]], [[.5, .8, .05]]); assert p["shots"][0]["fx"] == fx


def test_a_flash_begins_two_pictures_before_its_change():
    p = plan(fx=[{"k": "flash", "t": 1.0, "dur": .3, "a": .3}, {"k": "flash", "t": 2.2, "dur": .3, "a": .3}], hits=[[1.0, .5]]); MR.place_flashes(p)
    assert abs(p["shots"][0]["fx"][0]["t"] - (1 - 2 / 24)) < .001 and p["shots"][0]["fx"][1]["t"] == 2.2 and p["shots"][0]["fx"][0]["dur"] == .3


def test_a_quiet_telling_begins_coming_nearer_through_views_already_looked_at():
    p = plan(cam=[[0.0, .4, .4, 2.6, 0, "io"], [1.0, .45, .42, 2.2, 0, "lin"]]); p["recipe"] = "quiet_talk"; assert MR.quiet_opening(p) == 1
    a, b = p["shots"][0]["cam"]; assert a[:4] == [0.0, .45, .42, 2.2] and b[:4] == [1.0, .4, .4, 2.6]
    p = plan(); p["recipe"] = "quiet_talk"; MR.quiet_opening(p); a, b = p["shots"][0]["cam"]; assert b[3] >= a[3] * 1.07 and a[3] >= 1 and .5 / a[3] <= a[1] <= 1 - .5 / a[3]
    p = plan(); before = copy.deepcopy(p["shots"]); MR.quiet_opening(p); assert p["shots"] == before      # a loud one keeps its way


def test_who_was_struck_stays_bent_and_no_light_is_left_standing():
    pop = {"k": "turn", "at": [.4, .4], "r": [.07, .07], "deg": 7, "pin": [.4, .5], "w": ["pop", .5, .36]}; p = plan(acts=[dict(pop), dict(pop)], hits=[[.5, .6]], fx=[{"k": "glow", "at": [.4, .4], "a": .1, "t0": .5, "t1": .9}]); fx = copy.deepcopy(p["shots"][0]["fx"])
    assert MR.persist_after_blow(p) == 1 and p["shots"][0]["acts"][0]["w"][0] == "go" and p["shots"][0]["acts"][1]["w"][0] == "pop" and p["shots"][0]["fx"] == fx
    from whatifs import wholedraw as WD
    assert WD.k_of(p["shots"][0]["acts"][0]["w"], 2.9) > .99
    for other in ({"hits": [[.5, .3]]}, {"hits": [[.5, .6]], "to": {"pic": "b.png", "t": .5}}):      # the camera's own beat; a second painting that shows it
        p = plan(acts=[dict(pop)], **other); assert MR.persist_after_blow(p) == 0


def test_the_rules_are_laid_over_every_scene():
    import inspect
    from whatifs import ownmove as OM
    assert "MR.apply_all(plan, j.get(\"eye\"), _L)" in inspect.getsource(OM.planned) and math.isfinite(MR.NEIGHBOUR_PX)


def test_who_rises_does_not_push_the_crown_out_of_the_picture():
    from whatifs import recipes as R
    act = {"k": "pull", "at": [.5, .42], "r": [.27, .32], "d": [.01, -.045], "w": ["go", 0, 1, "back"], "head": [.5, .24, .115]}; cam = [[0, .5, .47, 1.06, 0, "io"], [1, .5, .47, 1.06, 0, "io"]]
    for top, most in ((0.0, .004), (.1, .1), (None, .1)):
        s = [{"cam": cam, "acts": [copy.deepcopy(act)]}]; R._crown_room(s, [{"at": [.5, .24], "r": .115, "top": top}]); d = s[0]["acts"][0]["d"]; assert d[0] == .01 and -d[1] == (most if most < .045 else .045)


def test_upright_the_hand_that_acts_stands_in_the_picture_with_its_owners_face():
    """The outstretched hand IS the deed (1 January 2027: a god's hand was cut at the left edge of a phone view)."""
    from whatifs import recipes as R
    asp = 9 / 16; h = {"who": "G", "at": [.68, .17], "r": .09}; d = {"who": "G", "how": "raise", "hand": [.34, .2, .07], "joint": [.5, .25]}
    shot = lambda *c: {"at": 0.0, "cam": [[float(n), *k, 0.0, "io"] for n, k in enumerate(c)], "fx": []}; places = {"heads": [h], "does": [d], "lights": []}
    s = [shot((.68, .3, 1.66), (.68, .3, 1.8))]; assert not R._in_view(s[0]["cam"][0], d["hand"], .056, asp)      # the fault is there before
    R._hands_in(s, places, asp, 2.9, True)
    for k in s[0]["cam"]: assert R._in_view(k, d["hand"], .056, asp) and R._head_state(k[1], k[2], k[3], h, asp)[0] == "whole" and k[3] > 1.2      # no wider than it needs
    far = {"heads": [h], "does": [{**d, "hand": [.08, .2, .07]}], "lights": []}; s = [shot((.68, .3, 1.66), (.68, .3, 1.8))]; R._hands_in(s, far, asp, 2.9, True); assert all(R._in_view(k, [.08, .2], .05, asp) and R._head_state(k[1], k[2], k[3], h, asp)[0] == "whole" for k in s[0]["cam"])      # both do not fit: wider
    near = [shot((.68, .17, 2.9), (.68, .17, 2.7))]; was = copy.deepcopy(near); R._hands_in(near, places, asp, 2.9, True); assert near == was      # a close face is a face
    wide = [shot((.3, .5, 2.0), (.3, .5, 2.0))]; was = copy.deepcopy(wide); R._hands_in(wide, {"heads": [{"who": "G", "at": [.3, .5], "r": .05}], "does": [{**d, "hand": [.8, .5, .04]}], "lights": []}, 16 / 9, 2.9, False); assert wide == was      # on the wide picture a hand far outside is another shot's


def test_what_the_hand_reaches_for_is_kept_too_where_it_fits():
    from whatifs import ownfilm as OF, recipes as R
    d = {"who": "G", "how": "raise", "hand": [.5, .3, .03], "joint": [.6, .3]}; assert R.reach(d, [[.4, .3, .02], [.7, .3, .02]], 16 / 9) == [.4, .3, .02] and R.reach(d, [[.7, .3, .02]], 16 / 9) is None and R.reach({**d, "joint": None}, [[.4, .3, .02]], 16 / 9) is None
    eye = {"heads": [{"who": "G", "at": [.64, .2], "r": .03}], "does": [d], "lights": [[.4, .3, .02]]}; x = OF._cuts(eye, .316, 2.0)[0][0]; assert x <= .38 + 1e-6 and x + .316 >= .67 - 1e-6


def test_what_somebody_in_the_picture_holds_is_not_cut_in_half():
    from whatifs import recipes as R
    asp = 16 / 9; h = {"who": "G", "at": [.5, .4], "r": .05}; box = [.66, .6, .06]; places = {"heads": [h], "does": [], "hands": [box], "lights": []}
    shot = lambda x, z: [{"at": 0.0, "cam": [[0.0, x, .5, z, 0.0, "io"], [1.0, x, .5, z * 1.05, 0.0, "io"]], "fx": []}]
    s = shot(.45, 2.2); assert not R._in_view(s[0]["cam"][0], box, .048, asp); R._hands_in(s, places, asp, 2.9, False)
    assert all(R._in_view(k, box, .048, asp) and R._head_state(k[1], k[2], k[3], h, asp)[0] == "whole" and k[3] >= 1.85 for k in s[0]["cam"])
    for other in (shot(.3, 2.2), shot(.5, 2.9)):      # far outside, or a near face that the box does not fit beside: as it was
        was = copy.deepcopy(other); R._hands_in(other, {**places, "hands": [[.9, .9, .06]]}, asp, 2.9, False); assert other == was


def test_a_blow_makes_a_face_white_for_one_picture_only(tmp_path):
    import cv2, numpy as np
    from whatifs import wholedraw as WD
    cv2.imwrite(str(tmp_path / "a.png"), np.full((180, 320, 3), 150, np.uint8)); D = WD.Drawing(str(tmp_path), "a.png", [(.5, .5, .12)], 320, 180, 24, str(tmp_path))
    s = {"at": 0.0, "cam": [[0, .5, .5, 1.0, 0, "io"], [1, .5, .5, 1.0, 0, "io"]], "acts": [], "hits": [], "rumble": [], "drift": 0, "hand": 0, "par": 0, "fx": [{"k": "flash", "t": 0.0, "dur": .5, "a": .6, "col": [255, 255, 255], "screen": 1}]}
    P = [D.frame(s, n, 24).astype(int) for n in (0, 2, 20)]; face, sky = (lambda o: o[80:100, 150:170].mean()), (lambda o: o[80:100, 20:40].mean())
    assert face(P[0]) > 1.3 * face(P[2]) and face(P[1]) < 1.25 * face(P[2]) and sky(P[1]) > 1.3 * sky(P[2])


def test_a_near_face_keeps_its_margin_and_the_room_is_where_he_looks():
    from whatifs import recipes as R
    king = {"who": "K", "at": [.548, .33], "r": .278, "mouth": [.7, .405, .05]}; hand = [.8166, .58, .158]; asp = 9 / 16
    places = {"heads": [king], "does": [{"who": "K", "how": "push", "hand": hand, "joint": [.55, .62]}], "hands": [], "lights": []}
    make = lambda: [{"at": 0.0, "cam": [[0.0, .5, .5, 1.0, 0.0, "io"], [1.0, .537, .463, 1.1241, 0.0, "lin"]], "acts": [], "fx": []},
                    {"at": 1.5, "cam": [[0.0, .548, .3467, 1.5782, 0.0, "io"], [1.0, .548, .3305, 1.7811, 0.0, "lin"]], "fx": [], "acts": [{"k": "pull", "at": [.548, .6741], "r": [1.168, 1.5295], "d": [.0445, .0219], "core": .45, "w": ["pop", .373, 1.1]}]}]
    inside = lambda k: ((.548 - .278 - k[1]) * k[3] + .5, 1 - ((.548 + .278 + .0445 - k[1]) * k[3] + .5))
    s = make(); R._close_face(s, places, asp, 2.9, "quiet_talk"); assert R._differs(s[0]["cam"][-1], s[1]["cam"][0]) and all(inside(k)[0] >= .039 and inside(k)[1] >= .099 for k in s[1]["cam"])
    s = make(); R._close_face(s, places, asp, 2.9, "begging"); assert all(R._in_view(k, hand, .126, asp) for k in s[1]["cam"]) and R._differs(s[0]["cam"][-1], s[1]["cam"][0])
    assert all(min(inside(k)) >= .039 for q in s for k in q["cam"]) and max(k[3] for k in s[0]["cam"]) > 1.3      # the face first, its hands last


def test_the_light_of_a_throw_starts_at_the_hand():
    from whatifs import recipes as R
    places = {"heads": [{"who": "G", "at": [.7, .17], "r": .09}], "does": [{"who": "G", "how": "push", "hand": [.4, .18, .07], "joint": [.55, .2]}]}
    fx = [{"k": "ring", "at": [.7, .17], "t": [0]}, {"k": "burst", "at": [.7, .17], "t": 0}, {"k": "glow", "at": [.7, .17]}]; s = [{"cam": [[0, .5, .5, 1, 0, "io"]] * 2, "fx": copy.deepcopy(fx)}]
    R._throws(s, places, 9 / 16); assert [f["at"] for f in s[0]["fx"]] == [[.4, .18], [.4, .18], [.7, .17]]
    places["does"][0].update(how="raise", joint=[.41, .5]); s[0]["fx"] = copy.deepcopy(fx); R._throws(s, places, 9 / 16); assert s[0]["fx"] == fx
