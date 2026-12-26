"""THE STAGE'S CAMERA AND PEOPLE (26 Dec 2026): whatifs/stage/shot.js turns the words of a row into where the camera stands and which way a person turns. Sums only, no browser: node runs them."""
import json, math, pathlib, subprocess
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
VIEWS = {"front": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38}, "left": {"p": [-2.7, 1.6, 4.3], "look": [1.3, 1.05, 0.6], "fov": 42}, "right": {"p": [2.9, 1.6, 4.3], "look": [-1.2, 1.05, 0.6], "fov": 42}}
HERO, NINA = {"x": -0.1, "z": 1.0}, {"x": 2.4, "z": 2.5}

def js(expr, **data):
    code = f"import * as S from {json.dumps((S / 'shot.js').as_uri())}; const D = {json.dumps(data)}; console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)

def cam(size, on="hero", view="front", move="still", people=None, things=None, k=0.0, now=None):
    return js("S.camera(D.cam, D.views, D.people, D.things, 16/9, D.k, D.now)", cam={"view": view, "on": on, "size": size, "move": move}, views=VIEWS, people=people or {"hero": HERO}, things=things or {}, k=k, now=now)

def seen(c, x, y, z):
    """Where a point of the room lies in the picture: (-1..1 across, -1..1 up)."""
    p, l = c["p"], c["look"]; f = [b - a for a, b in zip(p, l)]; n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]; r = [-f[2], 0, f[0]]; rn = math.hypot(r[0], r[2]); r = [v / rn for v in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]; d = [a - b for a, b in zip((x, y, z), p)]; dot = lambda a, b: sum(i * j for i, j in zip(a, b)); h = math.tan(math.radians(c["fov"] / 2)) * dot(d, f)
    return dot(d, r) / h / (16 / 9), dot(d, u) / h

def test_each_size_shows_what_its_name_says():
    eyes, face, waist, whole = (cam(s) for s in ("eyes", "face", "waist", "whole"))
    for c, low, high in ((eyes, 1.42, 1.6), (face, 1.25, 1.72), (waist, 0.85, 1.72), (whole, 0.02, 1.78)):
        for y in (low, high): x, v = seen(c, HERO["x"], y, HERO["z"]); assert abs(x) < 0.5 and abs(v) < 0.99, (c, y, v)
    assert abs(seen(eyes, HERO["x"], 1.2, HERO["z"])[1]) > 1 and abs(seen(face, HERO["x"], 1.0, HERO["z"])[1]) > 1 and abs(seen(waist, HERO["x"], 0.3, HERO["z"])[1]) > 1
    assert cam("room")["p"] == VIEWS["front"]["p"]

def test_the_view_is_the_side_the_camera_stands_on():
    assert cam("waist", view="left")["p"][0] < HERO["x"] - 0.5 < HERO["x"] + 0.5 < cam("waist", view="right")["p"][0]

def test_all_and_a_walk_fit_into_the_picture():
    two = {"hero": HERO, "nina": NINA}; c = cam("waist", on="all", people=two)
    for p in two.values(): assert abs(seen(c, p["x"], 1.5, p["z"])[0]) < 0.95
    c = cam("whole", people={"hero": dict(HERO, to={"x": -2.3, "z": 2.4})})
    for x, z in ((HERO["x"], HERO["z"]), (-2.3, 2.4)): assert abs(seen(c, x, 0.9, z)[0]) < 0.95

def test_nobody_stands_before_the_lens():
    """Nina stands between the front view and the hero: the camera goes round her."""
    for size in ("face", "waist", "whole"):
        c = cam(size, people={"hero": HERO, "nina": {"x": -0.08, "z": 1.9}}); a, b = (HERO["x"], HERO["z"]), (c["p"][0], c["p"][2]); L = math.dist(a, b)
        k = max(0, min(1, ((-0.08 - a[0]) * (b[0] - a[0]) + (1.9 - a[1]) * (b[1] - a[1])) / L ** 2)); assert math.dist((-0.08, 1.9), (a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1]))) > 0.3, size

def test_the_camera_stays_in_the_room_and_keeps_its_picture():
    c = cam("whole", people={"hero": {"x": 0.2, "z": 2.9}}); assert c["p"][2] <= 5.7 and abs(seen(c, 0.2, 0.02, 2.9)[1]) < 0.99 and abs(seen(c, 0.2, 1.78, 2.9)[1]) < 0.99

def test_still_stands_still_and_each_move_does_its_own():
    a = lambda m, k, now=None: cam("waist", move=m, k=k, now=now); d = lambda c: math.dist(c["p"], [HERO["x"], 1.2, HERO["z"]]); assert a("still", 0) == a("still", 1)
    assert d(a("push_in", 1)) < 0.85 * d(a("push_in", 0)) and d(a("pull_back", 1)) > 1.15 * d(a("pull_back", 0)); r0, r1 = a("round", 0), a("round", 1); assert math.dist(r0["p"], r1["p"]) > 0.5
    f = a("follow", 0.5, {"x": 0.9, "z": 1.0}); assert abs(seen(f, 0.9, 1.4, 1.0)[0]) < 0.4 and f["p"][0] > a("follow", 0)["p"][0]

def test_a_thing_is_shown_large_and_from_a_little_above():
    c = cam("thing", on="note", things={"note": [2.46, 1.42, 0.894]}); x, v = seen(c, 2.46, 1.42, 0.894); assert abs(x) < 0.1 and abs(v) < 0.1 and c["p"][1] > 1.42 and math.tan(math.radians(c["fov"] / 2)) * math.dist(c["p"], c["look"]) * 2 < 0.7

def test_in_a_near_shot_the_face_is_seen():
    """He reads a note on the wall behind him: in a face shot his body turns towards the camera, as on a stage; seen from afar he may show his back."""
    turn = lambda size, faces, target=None: js("S.turned({x: -0.1, z: 1, yaw: Math.PI}, D.faces, D.target, {p: [-0.1, 1.5, 3]}, D.size)", faces=faces, target=target, size=size)
    near = turn("face", "note", [-0.1, 1.4, 0]); far = turn("room", "note", [-0.1, 1.4, 0]); you = turn("waist", "you"); side = turn("waist", "nina", [2.4, 1.5, 1.0]); yaw = lambda t: abs(math.remainder(t["body"], 2 * math.pi))
    assert yaw(near) < 1.0 and yaw(far) > 2.5 and yaw(you) < 0.6 and abs(math.remainder(you["body"] + you["head"], 2 * math.pi)) < 0.1 and 0.8 < math.remainder(side["body"] + side["head"], 2 * math.pi) < 1.8 and abs(side["head"]) <= 1.1

def test_what_a_person_does_goes_on_over_a_cut_and_beats_change_it():
    shots = [{"from": 0, "to": 50, "who": [{"person": "hero", "spot": "back", "to_spot": "left", "action": "walk", "face": "calm"}], "beats": []},
             {"from": 50, "to": 100, "who": [{"person": "hero", "spot": "back", "to_spot": "left", "action": "walk", "face": "sly"}], "beats": [{"at": 0.5, "who": 0, "action": "point", "face": "surprised", "faces": "you"}]}]
    got = js("S.deeds(D.shots, 25).map(s => s[0])", shots=shots); walk = got[0][0]
    assert (walk["t0"], walk["d"]) == (0, 3.0) and got[1][0]["t0"] == 0 and [p["action"] for p in got[1]] == ["walk", "point"] and got[1][1]["t0"] == 3.0 and got[1][1]["face"] == "surprised" and got[1][1]["faces"] == "you"
    assert got[1][1]["spot"] == "left"      # the walk is over: he is where he went

def test_a_mouth_moves_only_while_its_own_word_is_said():
    said = [{"who": "hero", "t0": 1.0, "t1": 1.4}, {"who": "nina", "t0": 1.6, "t1": 2.0}]
    got = js("D.t.map(t => S.word(D.said, 'hero', t))", said=said, t=[0.5, 1.1, 1.5, 1.8]); assert got[0] is None and 0.2 < got[1] < 0.3 and got[2] is None and got[3] is None

def test_the_face_itself_never_turns_away_in_a_near_shot():
    """Seen in the first drawn scene: Nina's body stood right and her head looked past it, so a talking woman showed her hair."""
    for size, most in (("face", 0.95), ("waist", 1.3)):
        t = js("S.turned({x: 0.2, z: 2.9, yaw: Math.PI}, D.f, D.t, {p: [2.2, 1.4, 4.6]}, D.s)", f="hero", t=[-0.1, 1.5, 1.0], s=size); to = math.atan2(2.0, 1.7); assert abs(math.remainder(t["body"] + t["head"] - to, 2 * math.pi)) <= most + 0.01, (size, t)

def test_two_people_in_one_picture_stand_beside_each_other():
    """From the left view one stood behind the other: the camera goes round until both are seen."""
    two = {"nina": {"x": -2.3, "z": 2.4}, "hero": {"x": -2.3, "z": 1.0}}
    for view in VIEWS:
        c = cam("waist", on="all", view=view, people=two); a, b = (seen(c, p["x"], 1.4, p["z"])[0] for p in two.values()); assert abs(a - b) > 0.4 and max(abs(a), abs(b)) < 0.95, (view, a, b)

def test_no_head_is_cut_in_a_shot_of_two():
    """Seen in the second drawn scene: the nearer of two people had the top of her head outside the picture."""
    for spots in (((-0.1, 1.0), (-2.3, 2.4)), ((-2.3, 2.4), (-2.3, 1.0)), ((-0.1, 1.0), (2.4, 2.5))):
        two = {n: {"x": x, "z": z} for n, (x, z) in zip(("hero", "nina"), spots)}
        for view in VIEWS:
            for size in ("waist", "whole"):
                c = cam(size, on="all", view=view, people=two)
                for p in two.values(): x, y = seen(c, p["x"], 1.88, p["z"]); assert y < 0.99 and abs(x) < 0.95, (spots, view, size, x, y)
