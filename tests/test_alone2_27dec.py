"""27 Dec 2026 (alone2): reach, seat, walking out, two pictures alike. Laws by code: stagerows.touch_law (reach/seat, applied at the drawer in comicstage.paper and, for the end spot and the seat, in stagewrite.settle), stagewrite.settle (two alike), shot.js choose (walking out of an over/past picture)."""
import copy, json, math, pathlib, subprocess
import pytest
from whatifs import comicstage as CG, comicwrite as CW, stagerows as SR, stagewrite as ST

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
VIEWS = {
    "front": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38},
    "left": {"p": [-2.7, 1.6, 4.3], "look": [1.3, 1.05, 0.6], "fov": 42},
    "right": {"p": [2.9, 1.6, 4.3], "look": [-1.2, 1.05, 0.6], "fov": 42},
}


def js(expr, **data):
    code = f"import * as S from {json.dumps((S / 'shot.js').as_uri())}; const D = {json.dumps(data)}; console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


def person(name, spot, action="idle", target=None, face="calm", to_spot=None, holds=None, faces=None):
    return {"person": name, "spot": spot, "to_spot": to_spot, "action": action, "target": target, "faces": faces, "face": face, "holds": holds}


def row(place="kitchen", who=(), things=(), line=0, word=0, cam=None, wants="he wants his kettle", beats=()):
    return {"line": line, "word": word, "kind": "scene", "place": place, "set": place, "light": "day",
            "camera": cam or {"view": "front", "on": "hero", "size": "waist", "move": "still"},
            "who": list(who), "things": [dict(t) for t in things], "insert": None, "beats": list(beats), "wants": wants, "sound": ""}


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def end_xy(r, p):
    e = SR.catalogue()[r["set"]]["xy"]
    return e[p["to_spot"] or p["spot"]]


# ------------------------------------------------------------------ a. REACH
def test_a_far_kettle_moves_figure_to_nearest_free_spot():
    r = row(who=[person("hero", "front", "reach", "kettle")], things=[{"what": "kettle", "at": "back_right", "state": "", "text": ""}])
    xy = SR.catalogue()["kitchen"]["xy"]
    assert dist(xy["front"], xy["back_right"]) > SR.REACH_M          # the fault: hand in empty air
    got = SR.touch_law(r)
    hero = got["who"][0]
    assert hero["action"] == "reach" and hero["target"] == "kettle"
    assert dist(end_xy(got, hero), xy["back_right"]) <= SR.REACH_M  # at the kettle's spot


def test_a_puttable_thing_goes_to_surface_nearest_figure_when_no_spot_is_free():
    r = row(who=[person("hero", "back", "reach", "kettle"), person("nina", "back_right", "idle"), person("boss", "right", "idle")],
            things=[{"what": "kettle", "at": "back_right", "state": "", "text": ""}])
    cat = SR.catalogue()["kitchen"]; xy, put = cat["xy"], cat["put_xy"]
    taken = {"back_right", "right"}
    assert all(dist(xy[s], xy["back_right"]) > SR.REACH_M for s in xy if s not in taken | {"back"})
    assert dist(xy["back"], [put["counter"][0], put["counter"][2]]) <= SR.REACH_M
    got = SR.touch_law(r)
    assert got["who"][0]["spot"] == "back" and got["who"][0]["action"] == "reach"
    assert got["things"][0]["at"] == "counter"                      # laid on the surface nearest him


def test_a_person_target_with_no_free_spot_becomes_a_deed_without_touch():
    r = row(who=[person("hero", "front", "hit", "nina"), person("nina", "back_right", "idle"), person("boss", "right", "idle")])
    got = SR.touch_law(r)
    assert got["who"][0]["action"] == "idle" and got["who"][0]["target"] is None   # never a hand in empty air


def test_a_within_reach_is_left_alone():
    r = row(who=[person("hero", "right", "reach", "kettle")], things=[{"what": "kettle", "at": "back_right", "state": "", "text": ""}])
    assert SR.touch_law(r) == r


def test_a_moving_figure_end_spot_is_the_spot_nearest_the_thing():
    r = row(who=[person("hero", "front", "push", "kettle", to_spot="left")], things=[{"what": "kettle", "at": "back_right", "state": "", "text": ""}])
    got = SR.touch_law(r)
    assert got["who"][0]["to_spot"] == "back_right"                  # end spot, not the start spot


def test_a_paper_applies_the_law_to_rows_drawn_straight():
    r = row(line=0, who=[person("hero", "front", "reach", "kettle")], things=[{"what": "kettle", "at": "back_right", "state": "", "text": ""}])
    lines = [{"i": 0, "say": "the kettle is far away from him", "who": "hero", "place": "kitchen", "face": "calm"}]
    clock = CW.estimate(lines)
    got = CG.paper([r], clock, 0)
    who = got["shots"][0]["who"]
    assert who[0]["spot"] == "back_right", who


# ------------------------------------------------------------------ b. SEAT
def test_b_sit_without_a_seat_stands():
    r = row(who=[person("hero", "front", "sit")], wants="he waits")
    assert "front" not in SR.catalogue()["kitchen"]["seat"]
    assert SR.touch_law(r)["who"][0]["action"] == "idle"


def test_b_sit_on_a_seat_stays_sitting():
    r = row(place="livingroom", who=[person("hero", "sofa_l", "sit")], wants="he waits")
    assert "sofa_l" in SR.catalogue()["livingroom"]["seat"]
    assert SR.touch_law(r)["who"][0]["action"] == "sit"


def test_b_tired_figure_sinks_to_the_floor_where_that_deed_exists():
    r = row(who=[person("hero", "front", "sit", face="sad")], wants="tired and beaten, he sinks down")
    assert "fall" in SR.ACTIONS
    assert SR.touch_law(r)["who"][0]["action"] == "fall"


def test_b_beat_sit_without_a_seat_stands_too():
    r = row(who=[person("hero", "front", "idle")], beats=[{"at": 0.5, "who": 0, "action": "sit", "face": None, "faces": None}])
    assert SR.touch_law(r)["beats"][0]["action"] == "idle"


def test_b_settle_also_refuses_the_invisible_chair():
    r = row(line=0, who=[person("hero", "front", "sit")], wants="he waits")
    got = ST.settle([r])
    assert got[0]["who"][0]["action"] == "idle"


# ------------------------------------------------------------------ catalogue fields
def test_catalogue_carries_seat_and_surface_coordinates_from_the_places_code():
    cat = SR.catalogue()
    for n, e in cat.items():
        assert set(e["seat"]) <= set(e["spots"]), n
        assert set(e["put_xy"]) == set(e["put"]), n
        assert set(e["walls_xy"]) == set(e["walls"]), n
        assert all(len(v) == 3 for v in e["seat"].values()) and all(len(v) == 3 for v in e["put_xy"].values()), n
    assert cat["livingroom"]["seat"]["sofa_l"] == [0.04, 0.56, 1.26]
    assert cat["kitchen"]["put_xy"]["counter"] == [0.9, 0.95, 0.4]


# ------------------------------------------------------------------ d. TWO ALIKE
def two_rows():
    cam1 = {"view": "front", "on": "hero", "size": "waist", "move": "still"}
    cam2 = {"view": "front", "on": "hero", "size": "waist", "move": "still"}
    a = row(line=3, word=0, who=[person("hero", "left", "talk", faces="nina"), person("nina", "right", "listen", faces="hero")], cam=cam1)
    b = row(line=3, word=5, who=[person("hero", "left", "talk", faces="nina"), person("nina", "right", "listen", faces="hero")], cam=cam2)
    return [a, b]


def test_d_second_half_of_a_split_line_never_looks_like_the_first():
    got = ST.settle(two_rows())
    a, b = got[0]["camera"], got[1]["camera"]
    assert not (a["size"] == b["size"] and a["view"] == b["view"] and a["on"] == b["on"]), (a, b)   # size step or a new whom


def test_d_listener_is_the_usual_second_look():
    got = ST.settle(two_rows())
    b = got[1]["camera"]
    assert b["on"] == "nina" and b["size"] in ("face", "waist") and b["view"] == "front"


def test_d_first_two_pictures_never_look_alike():
    rows = two_rows(); rows[1]["line"] = 4
    got = ST.settle(rows)
    a, b = got[0]["camera"], got[1]["camera"]
    assert not (a["size"] == b["size"] and a["view"] == b["view"] and a["on"] == b["on"]), (a, b)


def test_d_a_new_place_may_look_like_the_last_of_the_old_one():
    rows = two_rows()
    rows[1]["place"] = rows[1]["set"] = "street"
    rows[1]["who"] = [person("hero", "c", "talk"), person("nina", "f", "listen")]
    rows[1]["line"] = 4
    got = ST.settle(rows)
    assert got[1]["camera"] == rows[1]["camera"]


def test_d_already_different_pictures_are_left_alone():
    rows = two_rows(); rows[1]["camera"] = {"view": "left", "on": "hero", "size": "face", "move": "still"}
    got = ST.settle(rows)
    assert got[1]["camera"] == rows[1]["camera"]


def test_d_a_listener_with_hands_is_not_shown_face_only():
    rows = two_rows()
    rows[1]["who"][1] = person("nina", "right", "reach", "kettle")
    rows[1]["things"] = [{"what": "kettle", "at": "right", "state": "", "text": ""}]
    got = ST.settle(rows)
    b = got[1]["camera"]
    assert not (b["on"] == "nina" and b["size"] == "face"), b


def test_d_a_hand_typed_picture_is_left_as_written():
    rows = two_rows(); rows[1]["own"] = "alone_example"
    got = ST.settle(rows)
    assert got[1]["camera"] == rows[1]["camera"]


# ------------------------------------------------------------------ c. WALKING OUT
def _walk_case(cam, people):
    return js("""(() => { const cam = { ...D.cam }, g = S.choose(cam, D.views, D.people, {}, 16 / 9, {}, [], null, null);
      const c = S.camera(cam, D.views, D.people, {}, 16 / 9, 0, null, g.pick, null);
      const P = D.people.hero, at = f => S.headBox(c, { x: P.x + ((P.to?.x ?? P.x) - P.x) * f, z: P.z + ((P.to?.z ?? P.z) - P.z) * f }, 16 / 9);
      const inside = b => !!(b && b[0] >= 0.04 && b[1] <= 0.96 && b[2] >= 0 && b[3] <= 0.964);
      return { cam, bad: g.bad, thirds: [0, 0.5, 1].map(f => inside(at(f))), boxes: [0, 0.5, 1].map(f => at(f)) }; })()""",
               views=VIEWS, cam=cam, people=people)


def test_c_past_a_person_the_far_walk_stays_in_or_the_shot_is_ordinary():
    people = {"nina": {"x": 0.2, "z": 3.0, "look": 3.14}, "hero": {"x": 0.2, "z": 1.0, "look": 0.0, "to": {"x": 2.0, "z": 1.0}}}
    cam = {"view": "front", "on": "hero", "size": "waist", "move": "still", "from": "past", "past": "nina"}
    got = _walk_case(cam, people)
    assert got["cam"].get("from") != "past" or all(got["thirds"]), got     # widened to hold him, or ordinary


def test_c_over_a_shoulder_a_walk_out_at_the_end_falls_back():
    people = {"nina": {"x": 1.2, "z": 3.0, "look": 3.14}, "hero": {"x": 0.2, "z": 1.0, "look": 0.0, "to": {"x": -6.0, "z": 1.0}}}
    cam = {"view": "front", "on": "hero", "over": "nina", "size": "waist", "move": "still"}
    got = _walk_case(cam, people)
    assert got["cam"].get("over") is None or all(got["thirds"]), got


def test_c_a_walk_that_stays_in_keeps_its_past_shot():
    people = {"nina": {"x": 0.2, "z": 3.0, "look": 3.14}, "hero": {"x": 0.2, "z": 1.0, "look": 0.0}}
    cam = {"view": "front", "on": "hero", "size": "waist", "move": "still", "from": "past", "past": "nina"}
    got = _walk_case(cam, people)
    assert got["cam"].get("from") == "past" and all(got["thirds"]), got
