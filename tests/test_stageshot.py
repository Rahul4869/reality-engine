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
    assert abs(seen(eyes, HERO["x"], 1.2, HERO["z"])[1]) > 1 and abs(seen(face, HERO["x"], 0.9, HERO["z"])[1]) > 1 and abs(seen(waist, HERO["x"], 0.3, HERO["z"])[1]) > 1
    assert cam("room")["p"] == VIEWS["front"]["p"]

def test_the_whole_room_never_cuts_the_one_it_is_about():
    """The upright camera of the airport cut the hero in half at its edge (26 Dec 2026): a picture of the whole room turns until the head it is about is well inside; where it is inside already nothing moves."""
    up = lambda x: js("(() => { const p = {hero: {x: D.x, z: 0}}, c = S.camera({view: 'front', on: 'hero', size: 'room', move: 'still'}, D.views, p, {}, 9/16); return [c, S.headBox(c, p.hero, 9/16)]; })()", x=x, views=VIEWS)
    for x in (1.25, -0.9, 1.9): c, b = up(x); assert b[0] > 0.05 and b[1] < 0.95 and c["p"] == VIEWS["front"]["p"], (x, b)
    assert up(0.3)[0]["look"] == VIEWS["front"]["look"]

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

def test_the_lips_follow_the_measured_words_letter_by_letter():
    """The words as the voice's clock has them become sentences for the lips: each letter inside its own word's time, shut in a pause, and nobody moves his mouth for another one's word."""
    said = [{"who": "hero", "w": "Stop", "t0": 1.0, "t1": 1.4}, {"who": "hero", "w": "papa.", "t0": 1.45, "t1": 1.9}, {"who": "nina", "w": "No", "t0": 2.2, "t1": 2.5}, {"who": "hero", "w": "Moment", "t0": 3.0, "t1": 3.6}]
    got = js("S.sentences(D.said)", said=said); assert set(got) == {"hero", "nina"} and [(s["t0"], s["end"]) for s in got["hero"]] == [(1.0, 1.9), (3.0, 3.6)] and [w["w"] for w in got["hero"][0]["words"]] == ["Stop", "papa"]
    for s in got["hero"] + got["nina"]:
        ts = [t for t, _ in s["list"]]; assert ts == sorted(ts) and ts[0] >= s["t0"] - 0.06 and s["list"][-1] == [s["end"], "M"] and max(ts) <= s["end"] and any(x != "M" for _, x in s["list"]) and sum(w["stress"] for w in s["words"]) >= 1
    lips = {round(t, 2): x for t, x in got["hero"][0]["list"]}; assert lips.get(1.45) == "M", lips      # the lips shut on a p
    assert js("S.sentences([{who: 'hero', t0: 1, t1: 1.3}, {who: 'hero', w: '1,200', t0: 1.4, t1: 2}]).hero[0].list.length") > 3      # a word without letters still moves the lips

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

# THE FIVE RULES OF THE CAMERA (help desk 4, 26 Dec 2026, on the first scene drawn from words)
CHIN, EYE, HAIR, WIDE = 1.33, 1.5, 1.88, 0.21      # a standing figure's head, metres
TWOS = {n: dict(zip(("hero", "nina"), ({"x": a[0], "z": a[1]}, {"x": b[0], "z": b[1]}))) for n, (a, b) in enumerate([((-0.1, 1.0), (0.2, 2.9)), ((-0.1, 1.0), (-2.3, 2.4)), ((-2.3, 1.0), (-2.3, 2.4)), ((-0.1, 1.0), (2.4, 2.5)), ((2.45, 1.55), (2.4, 2.5)), ((-2.3, 2.4), (2.4, 2.5))])}

def head(c, p):
    """The box of a head in the picture, 0 to 1 from the left and from below; None = behind the camera."""
    f = (c["look"][0] - c["p"][0], c["look"][2] - c["p"][2]); n = math.hypot(*f); r = (-f[1] / n, f[0] / n)
    if (p["x"] - c["p"][0]) * f[0] / n + (p["z"] - c["p"][2]) * f[1] / n < 0.2: return None
    q = [seen(c, p["x"] + s * WIDE * r[0], y, p["z"] + s * WIDE * r[1]) for s in (-1, 1) for y in (CHIN, HAIR)]; X, Y = [0.5 + v[0] / 2 for v in q], [0.5 + v[1] / 2 for v in q]
    return min(X), max(X), min(Y), max(Y)

def test_rule_2_two_people_are_both_whole_or_one_is_not_there():
    """No head is cut by the edge and none stands before another, also when the camera is on one of them and the other only listens."""
    for n, two in TWOS.items():
        for view in VIEWS:
            for size, on in (("waist", "all"), ("whole", "all"), ("waist", "nina"), ("waist", "hero"), ("face", "nina"), ("face", "hero")):
                c = cam(size, on=on, view=view, people=two); B = {k: head(c, p) for k, p in two.items()}; there = {k: b for k, b in B.items() if b and b[1] > 0 and b[0] < 1 and b[3] > 0 and b[2] < 1}; at = (n, view, size, on, B)
                assert set(two if on == "all" else [on]) <= set(there), at
                for b in there.values(): assert b[0] >= 0.039 and b[1] <= 0.961 and b[3] <= 0.965, at
                if len(there) == 2: a, b = there.values(); assert min(a[1], b[1]) - max(a[0], b[0]) <= 0.101 * min(a[1] - a[0], b[1] - b[0]), at

def test_rule_3_a_close_picture_holds_chin_and_hair_with_air_above():
    c = cam("face"); b = head(c, HERO); eye = 0.5 + seen(c, HERO["x"], EYE, HERO["z"])[1] / 2
    assert b[2] > 0.1 and 0.94 <= b[3] <= 0.965 and 0.5 < eye < 0.7 and b[3] - b[2] > 0.55
    for size in ("waist", "whole"): assert head(cam(size), HERO)[3] <= 0.965, size

def plan(*shots, two=None):
    """The cameras of shots in a row: (camera words, people)."""
    L = [None if s is None else {"cam": dict({"view": "front", "on": "hero", "size": "waist", "move": "still"}, **s[0]), "people": s[1], "things": {}, "say": s[2] if len(s) > 2 else []} for s in shots]
    return js("(() => { const P = S.picks(D.L, D.views, 16/9); return D.L.map((s, i) => s && S.camera(s.cam, D.views, s.people, s.things, 16/9, 0, null, P[i])); })()", L=L, views=VIEWS)

def angle(c, p): return math.atan2(c["p"][0] - p["x"], c["p"][2] - p["z"])
def tall(c, p): return 2 * math.tan(math.radians(c["fov"] / 2)) * math.hypot(c["p"][0] - p["x"], c["p"][2] - p["z"])

def test_rule_4_a_cut_changes_the_size_or_the_side():
    for a, b in (({"size": "waist"}, {"size": "waist"}), ({"size": "face"}, {"size": "waist"}), ({"size": "face"}, {"size": "face", "view": "front"})):
        x, y = plan((a, {"hero": HERO}), (b, {"hero": HERO})); r = tall(y, HERO) / tall(x, HERO); d = abs(math.remainder(angle(x, HERO) - angle(y, HERO), 2 * math.pi))
        assert r >= 1.32 or r <= 0.76 or d >= math.radians(29.9), (a, b, r, math.degrees(d))

def test_rule_4_both_people_stay_on_their_side():
    for n, two in TWOS.items():
        side = lambda c: ((two["nina"]["x"] - two["hero"]["x"]) * (c["p"][2] - two["hero"]["z"]) - (two["nina"]["z"] - two["hero"]["z"]) * (c["p"][0] - two["hero"]["x"])) > 0
        for order in (("left", "right", "front"), ("right", "left", "right"), ("front", "right", "left")):
            got = plan(({"on": "all", "size": "whole", "view": order[0]}, two), ({"on": "nina", "view": order[1]}, two), None, ({"on": "hero", "view": order[2]}, two)); s = {side(c) for c in got if c}; assert len(s) == 1, (n, order)

def test_no_camera_looks_out_of_the_open_front_of_the_room():
    for n, two in TWOS.items():
        for view in VIEWS:
            for size, on in (("waist", "all"), ("waist", "nina"), ("face", "hero")): c = cam(size, on=on, view=view, people=two); assert c["p"][2] > c["look"][2], (n, view, size, on)

def test_rule_1_who_speaks_shows_the_face():
    """Three quarters front at the least, in every size but the whole room; who only listens may look away further."""
    for size in ("eyes", "face", "waist", "whole"):
        for z in (1.0, 5.0, 2.4):
            t = js("S.turned({x: 0.2, z: 2.9, yaw: Math.PI}, D.f, D.t, {p: [2.2, 1.4, 4.6]}, D.s, true)", f="hero", t=[-0.1, 1.5, z], s=size); to = math.atan2(2.0, 1.7); assert abs(math.remainder(t["body"] + t["head"] - to, 2 * math.pi)) <= 0.66 and abs(math.remainder(t["body"] - to, 2 * math.pi)) <= 0.66, (size, z, t)
    far = js("S.turned({x: 0.2, z: 2.9, yaw: Math.PI}, D.f, D.t, {p: [2.2, 1.4, 4.6]}, 'whole')", f="hero", t=[-0.1, 1.5, 1.0]); assert abs(math.remainder(far["body"] - math.atan2(2.0, 1.7), 2 * math.pi)) > 1.2

def test_rule_1_the_camera_goes_where_the_speakers_face_is():
    """She speaks to him: the camera stands before her, not behind her ear."""
    for n, two in TWOS.items():
        h, m = two["hero"], two["nina"]; look = math.atan2(h["x"] - m["x"], h["z"] - m["z"]); c = plan(({"on": "nina"}, {"hero": h, "nina": dict(m, look=look)}, ["nina"]))[0]
        off = abs(math.degrees(math.remainder(angle(c, m) - look, 2 * math.pi))); back = abs(math.degrees(look)) > 130      # he stands nearer the back wall than she: no camera of an open room sees her front, so she turns to us (the test before)
        assert off < (130 if back else 100), (n, off)

def ins(expr, **data):
    code = f"import * as S from {json.dumps((S / 'insert.js').as_uri())}; const D = {json.dumps(data)}; console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)

def test_rule_5_a_number_stands_beside_the_thing_it_belongs_to():
    T = {"11 minutes": "clock", "3 hours": "clock", "40 seconds": "clock", "$ 900": "money", "12,000 dollars": "money", "14 days": "calendar", "2 years": "calendar", "87%": "dial", "87 per cent": "dial", "No. 7": "plate", "41": "plate"}
    assert ins("D.t.map(x => S.beside(x))", t=list(T)) == list(T.values()) and ins("S.beside('41', 'clock')") == "clock" and ins("S.beside('41', 'nonsense')") == "plate"
    for x in ("11 minutes", "$ 900", "14 days", "87%"):
        l = ins("S.halves(D.x)", x=x); a, b = l["thing"], l["number"]; assert a[1] - a[0] >= 0.42 and b[1] - b[0] >= 0.4 and a[1] <= b[0] and a[0] >= 0.03 and b[1] <= 0.97, (x, l)

def test_the_wall_that_opens_is_the_one_the_camera_looks_through():
    """Seen in the third drawn scene: the camera had gone round to the other side, the row's word still opened the left wall, and two people stood before nothing."""
    for want, x in (("left", -2.5), ("right", 2.6), ("front", 0.3)): assert js("S.side(D.c, D.v)", c={"p": [x, 1.4, 4.0 if want != "front" else 5.6], "look": [0.1, 1.2, 1.5]}, v=VIEWS) == want

def test_nobody_leaves_a_sleeve_at_the_edge():
    """A listener is in the picture with his head or not at all: his shoulder is wider than his head."""
    for n, two in TWOS.items():
        for on, other in (("nina", "hero"), ("hero", "nina")):
            for view in VIEWS:
                b = head(cam("waist", on=on, view=view, people=two), two[other])
                if b and (b[0] >= 1 or b[1] <= 0): w = b[1] - b[0]; assert b[0] > 1 + 0.55 * w or b[1] < -0.55 * w, (n, on, view, b)

def test_who_walks_is_seen_from_before_him():
    walk = {"hero": {"x": -0.1, "z": 1.0, "to": {"x": -2.3, "z": 1.0}, "look": -math.pi / 2}}; c = plan(({"size": "whole", "move": "follow", "view": "right"}, walk))[0]
    assert abs(math.remainder(angle(c, walk["hero"]) + math.pi / 2, 2 * math.pi)) < 1.5

def test_a_number_with_a_word_before_it_stays_whole():
    assert ins("['No. 7', '$ 900', '11 minutes', '87%'].map(S.parts)") == [["No. 7", ""], ["$ 900", ""], ["11", "minutes"], ["87%", ""]]

def test_two_people_fill_the_picture_and_leave_no_empty_third():
    """The camera is on Nina and the hero stands beside her: the pair stands in the middle, not at one edge; she herself stays in the middle third or near it."""
    for size in ("waist", "whole"):
        people = {"nina": {"x": 0.2, "z": 2.9, "look": -2.98}, "hero": {"x": -0.1, "z": 1.0, "look": 0.15}}
        c = js("S.camera(D.cam, D.views, D.people, {}, 16/9, 0, null, S.picks([{cam: D.cam, people: D.people, things: {}, say: ['nina']}], D.views, 16/9)[0])", cam={"view": "right", "on": "nina", "size": size, "move": "still"}, views=VIEWS, people=people)
        a, b = (js("S.headBox(D.c, D.m, 16/9)", c=c, m=m) for m in people.values())
        if b is None or b[1] <= 0 or b[0] >= 1: continue
        mid = (min(a[0], b[0]) + max(a[1], b[1])) / 2; own = (a[0] + a[1]) / 2; assert 0.28 < own < 0.72 and (abs(mid - 0.5) < 0.06 or own < 0.32 or own > 0.68), (size, a, b)
        assert min(a[0], b[0]) > 0.04 and max(a[1], b[1]) < 0.96

def test_the_light_falls_on_the_face_that_is_looked_at():
    """The key light comes from the side the face looks to, at most 35 degrees off, never from behind the back wall, and as high as the room's own."""
    az = lambda k: math.atan2(k[0], k[2]); turn = lambda a: math.atan2(math.sin(a), math.cos(a)); own = [0.7, 0.55, 0.5]
    for want in (-1.2, -0.6, 0.0, 0.5, 0.95, 1.25):
        k = js("S.keyTo(D.k, D.w)", k=own, w=want); assert abs(turn(az(k) - want)) < 0.62 and k[1] == own[1] and abs(math.hypot(k[0], k[2]) - math.hypot(own[0], own[2])) < 1e-6
    assert js("S.keyTo(D.k, 0.9)", k=own) == own      # where the light is right it stays as the room has it
    for want in (3.0, -2.6): assert abs(az(js("S.keyTo(D.k, D.w)", k=own, w=want))) <= 1.31

def test_a_move_never_cuts_the_hair():
    """A camera that comes nearer ends on the size its row names, and one that goes back begins there: chin and hair stay inside from the first frame to the last."""
    for size in ("face", "waist", "whole"):
        for move in ("push_in", "pull_back"):
            for k in (0.0, 0.5, 1.0): h = head(cam(size, move=move, k=k), HERO); assert h[3] <= 0.965 and h[2] > 0, (size, move, k, h)
    a, b = (head(cam("face", move="push_in", k=k), HERO) for k in (0.0, 1.0)); assert b[3] - b[2] > 1.3 * (a[3] - a[2])

def test_who_arrives_does_not_stop_before_the_other():
    """Seen with the new actors: she walked in and ended right before him, her back over his face. Where a walk ends counts like where it starts."""
    ends = {"front": {"x": 0.2, "z": 2.9}, "right": {"x": 2.4, "z": 2.5}, "back_right": {"x": 2.45, "z": 1.55}}
    for name, to in ends.items():
        for view in VIEWS:
            c = cam("whole", on="all", view=view, people={"hero": HERO, "nina": {"x": -2.3, "z": 2.4, "to": to}}); a, b = head(c, HERO), head(c, to)
            assert min(a[1], b[1]) - max(a[0], b[0]) <= 0.1 * min(a[1] - a[0], b[1] - b[0]) + 1e-6 and min(a[0], b[0]) > 0.03 and max(a[1], b[1]) < 0.97, (name, view, a, b)

def test_the_kitchen_keeps_its_side_walls():
    """The camera stops inside of them, so nothing ever has to be opened: a hidden wall was a black hole beside his face for a few frames."""
    src = (S / "place_kitchen.js").read_text(encoding="utf-8"); see = src.split("K.see = ")[1].split("};")[0]; assert "R.near.visible = false" in see and "left" not in see and "right" not in see, see

def test_a_hand_before_a_speaking_mouth_is_seen():
    """Help desk 4's rule: no hand between the camera and the mouth of somebody who speaks. Sums over what the figure tells: where the mouth is, where the hands are, whose they are does not matter."""
    c = {"p": [0, 1.4, 4], "look": [0, 1.4, 0], "fov": 30}; m = [0, 1.4, 0.1]
    got = js("D.h.map(h => S.covers(D.c, D.m, [h]))", c=c, m=m, h=[[0, 1.4, 0.5], [0.05, 1.36, 0.4], [0, 1.4, -0.4], [0.3, 1.4, 0.5], [0, 1.1, 0.5]]); assert got == [True, True, False, False, False]

def test_the_camera_goes_by_the_height_of_the_one_it_is_on():
    """The old lady's eyes are at 1.08 m, the boss's at 1.59: with one height for all her face lay at the lower edge and her body was never seen. The same size of shot shows each face at the same place of the picture."""
    for size in ("eyes", "face", "waist"):
        his = seen(cam(size), HERO["x"], 1.493, HERO["z"])[1]
        for eye in (1.077, 1.431, 1.589): assert abs(seen(cam(size, people={"hero": dict(HERO, eye=eye)}), HERO["x"], eye, HERO["z"])[1] - his) < 0.06, (size, eye)
    two = {"hero": dict(HERO, eye=1.589), "nina": {"x": -2.3, "z": 2.4, "eye": 1.077}}; c = cam("waist", on="all", people=two)
    for m in two.values(): x, v = seen(c, m["x"], m["eye"] + 0.38, m["z"]); assert v < 0.99, (m, v)

def test_hair_that_stands_high_is_not_cut_in_a_near_shot():
    c = cam("face", people={"hero": dict(HERO, eye=1.431, hair=0.16)}); assert seen(c, HERO["x"], 1.431 + 0.387 + 0.16, HERO["z"])[1] < 0.99 and seen(c, HERO["x"], 1.431 - 0.16, HERO["z"])[1] > -0.99

def test_large_surfaces_are_cut_into_small_ones():
    """Picture 422 of the test scene had a black hole for a 25th of a second: a wall of two triangles, one corner of it just in the plane of the camera, and the renderer on the processor left the whole triangle out. Cut small, nothing seen has a corner behind the lens."""
    code = f"import {{ cut }} from {json.dumps((S / 'split.js').as_uri())}; const o = cut({{ position: {{ array: [0,0,0, 7,0,0, 7,3,0, 0,0,0, 7,3,0, 0,3,0, 9,0,0, 9.2,0,0, 9,0.2,0], size: 3 }}, uv: {{ array: [0,0, 1,0, 1,1, 0,0, 1,1, 0,1, 0,0, 1,0, 0,1], size: 2 }} }}, 1.2); console.log(JSON.stringify(o))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-600:]
    o = json.loads(r.stdout); p, uv = o["position"], o["uv"]; v = [p[i:i + 3] for i in range(0, len(p), 3)]; T = [v[i:i + 3] for i in range(0, len(v), 3)]; area = 0
    for a, b, c in T: assert max(math.dist(a, b), math.dist(b, c), math.dist(c, a)) <= 1.6; k = ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2; assert k > 0; area += k
    assert abs(area - 21.02) < 1e-4 and len(T) < 200 and all(abs(uv[2 * i] - q[0] / 7) < 1e-5 and abs(uv[2 * i + 1] - q[1] / 3) < 1e-5 for i, q in enumerate(v) if q[0] <= 7)      # the same wall, turned the same way, its picture where it was

def _posted(people, post, on="all", view="front", size="waist"):
    """The camera of a shot in a room with one round post (x, z, radius) that stands from the floor to the ceiling, and the number of heads the post hides; how often the room was asked."""
    return js("(() => { const [x, z, r] = D.post, hit = (a, b) => { const dx = b[0] - a[0], dz = b[2] - a[2], k = Math.min(1, Math.max(0, ((x - a[0]) * dx + (z - a[2]) * dz) / (dx * dx + dz * dz))); return Math.hypot(x - a[0] - k * dx, z - a[2] - k * dz) < r; }; let n = 0;"
              " const cam = D.cam, p = S.picks([{ cam, people: D.people, things: {}, say: [] }], D.views, 16/9, D.told ? (c, a, b) => (n++, hit(a, b)) : null)[0], c = S.camera(cam, D.views, D.people, {}, 16/9, 0, null, p);"
              " return { c, n, hidden: Object.values(D.people).filter(m => hit(c.p, [m.x, 1.5, m.z])).length }; })()", cam={"view": view, "on": on, "size": size, "move": "still"}, views=VIEWS, people=people, post=post, told=True)

def test_the_camera_steps_aside_when_a_post_stands_before_a_face():
    people = {"hero": {"x": 1.2, "z": 0.8, "look": -1.57}, "nina": {"x": -1.0, "z": 0.8, "look": 1.57}}
    free = _posted(people, [9, 9, 0.1])["c"]; mid = [(free["p"][0] + people["nina"]["x"]) / 2, (free["p"][2] + 0.8) / 2, 0.1]
    r = _posted(people, mid); assert r["hidden"] == 0 and r["c"]["p"] != free["p"]

def test_a_free_view_stays_as_it_was_and_the_room_is_asked_little():
    people = {"hero": {"x": 0.4, "z": 1.0}}; r = _posted(people, [9, 9, 0.1], on="hero", size="face")
    assert r["c"] == js("S.camera(D.cam, D.views, D.people, {}, 16/9, 0, null, S.picks([{cam: D.cam, people: D.people, things: {}, say: []}], D.views, 16/9)[0])", cam={"view": "front", "on": "hero", "size": "face", "move": "still"}, views=VIEWS, people=people) and r["n"] <= 8


def test_inside_a_held_stretch_every_picture_is_that_of_its_beginning():
    assert js("[24, 25, 26, 40, 54, 55].map(n => S.held({ held: [[25, 55]] }, n))") == [24, 25, 25, 25, 25, 55] and js("S.held({}, 7)") == 7


def test_a_held_picture_is_drawn_once_and_sent_for_every_frame_of_its_stretch():
    """The drawing engine lays the ink's edges a little differently each time it draws one and the same second (seen 26 Dec 2026), so a held picture drawn anew would tremble."""
    assert js("(() => { const shots = [{ from: 0, to: 20 }, { from: 20, to: 60, held: [[25, 28], [40, 42]] }], O = S.once(shots), got = []; for (const n of [19, 24, 25, 26, 27, 28, 40, 41]) { const k = O.get(n); got.push(k); if (!k) O.set(n, 'p' + n); } return got; })()") == [None, None, None, "p25", "p25", None, None, "p40"]
