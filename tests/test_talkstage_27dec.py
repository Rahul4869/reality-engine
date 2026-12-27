"""TALKING HEADS ENDED (27 Dec 2026): a row may say two stand beside each other ("near": {"nina": "hero"},
1.15 m, turned to each other) and the camera may look at one over the shoulder of the other
("camera": {"over": "nina"}). shot.js sums both, paper.js lays the near place once per run.
Node runs the sums; the boxes of heads are recomputed here in plain sums."""
import json, math, pathlib, shutil, subprocess
import pytest
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
VIEWS = {"front": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38}, "left": {"p": [-2.7, 1.6, 4.3], "look": [1.3, 1.05, 0.6], "fov": 42}, "right": {"p": [2.9, 1.6, 4.3], "look": [-1.2, 1.05, 0.6], "fov": 42}}
STUB = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
        "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")

def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = (STUB + f"const S=await import({json.dumps((S / 'shot.js').as_uri())}); const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-"], input=code, capture_output=True, text=True, timeout=300, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])

_rooms = {}
def rooms():
    if not _rooms:
        got = js("const PC=await import(D.pc); const out={}; for (const n of D.names) { const m=await import(D.dir+'/place_'+n+'.js'); const K=m.place();"
                 " out[n]={spots:Object.fromEntries(Object.entries(K.spots).map(([k,v])=>[k,{x:v.x,z:v.z,yaw:v.yaw}])),"
                 " views:Object.fromEntries(['front','left','right'].filter(v=>K.views[v]).map(v=>[v,K.views[v]])), inside:K.inside||null,"
                 " solids:PC.solidsOf(K.root).boxes.map(b=>({min:{x:b.min.x,z:b.min.z},max:{x:b.max.x,z:b.max.z}}))}; } return out;",
                 names=["office", "kitchen", "street", "bus", "airport", "coffee"], pc=(S / "people_crowd.js").as_uri(), dir=S.as_uri())
        _rooms.update(got)
    return _rooms

def seen(c, x, y, z):
    p, l = c["p"], c["look"]; f = [b - a for a, b in zip(p, l)]; n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]; r = [-f[2], 0, f[0]]; rn = math.hypot(r[0], r[2]); r = [v / rn for v in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]; d = [a - b for a, b in zip((x, y, z), p)]; dot = lambda a, b: sum(i * j for i, j in zip(a, b)); h = math.tan(math.radians(c["fov"] / 2)) * dot(d, f)
    return dot(d, r) / h / (16 / 9), dot(d, u) / h

def head(c, p):
    """The box of a head in the picture, 0 to 1 from the left and from below; None = behind the camera."""
    f = (c["look"][0] - c["p"][0], c["look"][2] - c["p"][2]); n = math.hypot(*f); r = (-f[1] / n, f[0] / n)
    if (p["x"] - c["p"][0]) * f[0] / n + (p["z"] - c["p"][2]) * f[1] / n < 0.2: return None
    q = [seen(c, p["x"] + s * 0.21 * r[0], y, p["z"] + s * 0.21 * r[1]) for s in (-1, 1) for y in (1.33, 1.88)]
    X, Y = [0.5 + v[0] / 2 for v in q], [0.5 + v[1] / 2 for v in q]
    return min(X), max(X), min(Y), max(Y)

def turn(a): return math.atan2(math.sin(a), math.cos(a))
def camdir(c, p): return math.atan2(c["p"][0] - p["x"], c["p"][2] - p["z"])

# ---------------------------------------------------------------- besidePlace: the sums, recomputed

def right_of(view):
    fx, fz = view["look"][0] - view["p"][0], view["look"][2] - view["p"][2]; n = math.hypot(fx, fz)
    return -fz / n, fx / n

def box_gap(x, z, b):
    dx = max(b["min"]["x"] - x, 0, x - b["max"]["x"]); dz = max(b["min"]["z"] - z, 0, z - b["max"]["z"])
    return math.hypot(dx, dz)

def place_ok(place, anchor, view, room, others=()):
    """Every law of a beside place, in plain sums (None for the inside box = an open place)."""
    if place is None: return False
    x, z = place["x"], place["z"]; d = math.dist((x, z), (anchor["x"], anchor["z"]))
    if not any(abs(d - w) < 0.02 for w in (1.15, 1.0, 1.35)): return False
    r = right_of(view); v = (x - anchor["x"], z - anchor["z"]); ang = abs(math.degrees(math.atan2(abs(v[0] * r[1] - v[1] * r[0]), abs(v[0] * r[0] + v[1] * r[1]))))
    if ang > 25.01: return False
    ins = room.get("inside") if room else None
    if ins and not (ins[0] + 0.4 - 1e-9 <= x <= ins[1] - 0.4 + 1e-9 and ins[4] + 0.4 - 1e-9 <= z <= ins[5] - 0.4 + 1e-9): return False
    if room and any(box_gap(x, z, b) < 0.45 - 1e-9 for b in room.get("solids") or []): return False
    return all(math.dist((x, z), (o["x"], o["z"])) >= 0.7 - 1e-9 for o in others)

def any_candidate(anchor, view, room, others=()):
    """Is there a candidate at all under the laws? The honest null: besidePlace says None only when this is False."""
    r = right_of(view)
    for dist in (1.15, 1.0, 1.35):
        for deg in (0, 12, -12, 25, -25):
            for side in (1, -1):
                dx, dz = r[0] * side, r[1] * side; t = math.radians(deg)
                # yaw turn: (sin a, cos a) turned by t is (dx*cos t + dz*sin t, dz*cos t - dx*sin t)
                cand = {"x": anchor["x"] + (dx * math.cos(t) + dz * math.sin(t)) * dist, "z": anchor["z"] + (dz * math.cos(t) - dx * math.sin(t)) * dist}
                if place_ok(cand, anchor, view, room, others): return True
    return False

def test_beside_place_for_each_spot_of_each_room_or_an_honest_null():
    R = rooms()
    got = js("const out={}; for (const [rn,room] of Object.entries(D.rooms)) for (const view of ['front','left','right']) for (const [sn,sp] of Object.entries(room.spots))"
             " out[rn+'|'+view+'|'+sn]=S.besidePlace({x:sp.x,z:sp.z}, room.views[view], {inside:room.inside, solids:room.solids, others:[]}); return out;", rooms=R)
    found = 0
    for rn, room in R.items():
        for view in ("front", "left", "right"):
            for sn, sp in room["spots"].items():
                place = got[f"{rn}|{view}|{sn}"]
                if place is None:
                    assert not any_candidate(sp, room["views"][view], room), (rn, view, sn, "null, but a place fits")
                else:
                    found += 1
                    assert place_ok(place, sp, room["views"][view], room), (rn, view, sn, place)
    assert found > 60, found      # most spots of most views do have a beside place; the rest are honest nulls

def test_beside_place_keeps_clear_of_a_third_person_and_of_the_room_things():
    view = {"p": [0, 1.5, 5], "look": [0, 1.2, 0], "fov": 38}
    big = {"inside": [-5, 5, 0, 3, 0, 5], "solids": []}
    got = js("const V=D.view, A={x:0,z:0}; return {"
             " third: S.besidePlace(A, V, {...D.big, others:[{x:1.15,z:0}]}),"
             " blocked: S.besidePlace(A, V, {inside:D.big.inside, solids:[{min:{x:0.7,z:-0.5},max:{x:1.6,z:0.5}}], others:[]}),"
             " tiny: S.besidePlace(A, V, {inside:[-0.5,0.5,0,3,-0.5,0.5], solids:[], others:[]}),"
             " again: S.besidePlace(A, V, {...D.big, others:[{x:1.15,z:0}]}) };", view=view, big=big)
    assert got["again"] == got["third"]      # the same sums, the same place: a whole run stands still
    assert got["third"] is not None and got["third"]["x"] < 0 and place_ok(got["third"], {"x": 0, "z": 0}, view, {"inside": big["inside"], "solids": []}, [{"x": 1.15, "z": 0}])
    assert got["blocked"] is not None and place_ok(got["blocked"], {"x": 0, "z": 0}, view, {"inside": big["inside"], "solids": [{"min": {"x": 0.7, "z": -0.5}, "max": {"x": 1.6, "z": 0.5}}]})
    assert got["tiny"] is None      # no side with 0.4 m to spare: an honest null, never a place through the wall

def test_one_run_one_place_and_who_walks_walks_as_today():
    """nearPlan (shot.js, laid on the rows by paper.js): one place for a whole run of the same near pair;
    the row where the near one has a to_spot is drawn as today, and from the next row he stands beside."""
    spots = {"back": {"x": -0.1, "z": 1.0, "yaw": 0}, "left": {"x": -2.3, "z": 2.4, "yaw": 0.9}, "right": {"x": 2.4, "z": 2.5, "yaw": -0.9}}
    def shot(near=None, nina=None):
        who = [{"person": "hero", "spot": "back"}]
        if nina: who.append({"person": "nina", **nina})
        return {"camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"}, "who": who, **({"near": near} if near else {})}
    shots = [shot({"nina": "hero"}, {"spot": "left"}),
             shot({"nina": "hero"}, {"spot": "left", "to_spot": "right"}),      # she walks in this row: as today
             shot({"nina": "hero"}, {"spot": "left"}),
             shot(None, {"spot": "left"}),                                     # no near: the run is over
             shot({"hero": "nina"}, {"spot": "left"})]
    got = js("return S.nearPlan(D.shots, D.spots, D.views, {inside:[-3.15,3.4,0,3.15,0,4.9], solids:[]});", shots=shots, spots=spots, views=VIEWS)
    at = got["at"]
    assert at[0]["nina"]["x"] == at[2]["nina"]["x"] and at[0]["nina"]["z"] == at[2]["nina"]["z"]      # one place, no jump
    assert "nina" not in (at[1] or {})                                                                 # the walk row: no beside place laid on her
    assert at[3] is None
    assert at[4]["hero"] and abs(math.dist((at[4]["hero"]["x"], at[4]["hero"]["z"]), (spots["left"]["x"], spots["left"]["z"])) - 1.15) < 0.02
    assert math.dist((at[0]["nina"]["x"], at[0]["nina"]["z"]), (spots["back"]["x"], spots["back"]["z"])) >= 1.0 - 0.02
    assert abs(turn(at[0]["nina"]["yaw"] - math.atan2(spots["back"]["x"] - at[0]["nina"]["x"], spots["back"]["z"] - at[0]["nina"]["z"]))) < 0.01      # turned to him
    assert abs(turn(at[0]["hero"]["yaw"] - math.atan2(at[0]["nina"]["x"] - spots["back"]["x"], at[0]["nina"]["z"] - spots["back"]["z"]))) < 0.01        # and he to her

# ---------------------------------------------------------------- over: the shoulder shot

OVER_CASES = [      # (room, the speaker's spot, which side the listener stands on, the view word): both sides, both ways of seeing
    ("office", "aisle", 1, "front"), ("office", "aisle", -1, "front"), ("office", "aisle", 1, "right"), ("office", "aisle", -1, "left"),
    ("kitchen", "front", 1, "front"), ("kitchen", "front", -1, "front"), ("kitchen", "front", 1, "right"), ("kitchen", "front", -1, "left"),
    ("coffee", "middle", 1, "front"), ("coffee", "middle", -1, "front"), ("coffee", "middle", 1, "right"), ("coffee", "middle", -1, "left")]

def over_people(spot, side):
    sp, li = {"x": spot["x"], "z": spot["z"]}, {"x": spot["x"] + side * 1.15, "z": spot["z"]}
    sp["look"] = math.atan2(li["x"] - sp["x"], li["z"] - sp["z"]); li["look"] = math.atan2(sp["x"] - li["x"], sp["z"] - li["z"])
    return {"hero": sp, "nina": li}, sp, li

def test_over_the_shoulder_obeys_every_number_from_both_sides():
    R = rooms()
    cases = [{"room": rn, "view": view, "people": over_people(R[rn]["spots"][sn], side)[0]} for rn, sn, side, view in OVER_CASES]
    got = js("return D.cases.map(k=>{ const room=D.rooms[k.room], cam={view:k.view,on:'hero',size:'waist',move:'still',over:'nina'};"
             " const pick=S.picks([{cam,people:k.people,things:{},say:['hero']}], room.views, 16/9, null, room.inside)[0];"
             " const c=S.camera(cam, room.views, k.people, {}, 16/9, 0, null, pick, room.inside); return {cam, c, pick}; });", cases=cases, rooms=R)
    for (rn, sn, side, view), k, g in zip(OVER_CASES, cases, got):
        at = (rn, sn, side, view, g)
        assert g["cam"].get("over") == "nina" and g["cam"]["on"] == "hero", ("fell back though a shoulder shot stands", at)
        c, sp, li = g["c"], k["people"]["hero"], k["people"]["nina"]
        bs, bl = head(c, sp), head(c, li)
        assert bs and bs[0] >= 0.039 and bs[1] <= 0.961 and bs[2] >= 0 and bs[3] <= 0.965, ("the speaker's head is cut", at, bs)
        assert abs(turn(camdir(c, sp) - sp["look"])) <= 0.65 + 1e-6, ("the speaker's face is not three quarters front", at)
        assert bl and bl[1] > 0 and bl[0] < 1 and bl[3] > 0, ("the listener is not in the picture", at, bl)
        mid = (bl[0] + bl[1]) / 2; assert mid < 0.33 or mid > 0.67, ("the listener is not in the outer third", at, bl)
        assert bl[3] - bl[2] >= 1.25 * (bs[3] - bs[2]) - 1e-9, ("the listener does not look bigger", at, bs, bl)
        assert min(bs[1], bl[1]) - max(bs[0], bl[0]) <= 0 or min(bs[3], bl[3]) - max(bs[2], bl[2]) <= 0, ("the listener covers the speaker's head", at, bs, bl)
        assert math.cos(turn(camdir(c, li) - li["look"])) <= 1e-9, ("the camera is not behind the listener's shoulders", at)

def test_over_never_crosses_the_line_between_the_two_in_a_run():
    R = rooms()
    def run(views, rn="office", sn="aisle", side=1):
        people, _, _ = over_people(R[rn]["spots"][sn], side); room = R[rn]
        shots = [{"cam": {"view": v, "on": "hero", "size": "waist", "move": "still", "over": "nina"}, "people": people, "things": {}, "say": ["hero"]} for v in views]
        got = js("const P=S.picks(D.shots, D.views, 16/9, null, D.inside); return D.shots.map((s,i)=>({cam:s.cam, c:S.camera(s.cam, D.views, s.people, {}, 16/9, 0, null, P[i], D.inside)}));",
                 shots=shots, views=room["views"], inside=room["inside"])
        sp, li = people["hero"], people["nina"]
        signs = {((li["x"] - sp["x"]) * (g["c"]["p"][2] - sp["z"]) - (li["z"] - sp["z"]) * (g["c"]["p"][0] - sp["x"])) > 0 for g in got}
        return got, signs
    for views in (("front", "right"), ("right", "front"), ("front", "left")):
        if views == ("front", "left"):
            got, signs = run(views, side=-1)
        else:
            got, signs = run(views)
        assert all(g["cam"].get("over") == "nina" for g in got), (views, got)
        assert len(signs) == 1, ("the camera crossed the line between the two", views, signs)

def test_an_over_shot_that_cannot_stand_falls_back_to_the_two_together():
    """The speaker looks away from every camera there is: no candidate fulfils the shoulder rules, so the shot
    becomes on "all", size waist, without over, and the note on the camera says so (paper.js lacks it)."""
    people = {"hero": {"x": 0.2, "z": 2.9, "look": math.pi}, "nina": {"x": 1.35, "z": 2.9, "look": -math.pi / 2}}
    got = js("const cam={view:'front',on:'hero',size:'waist',move:'still',over:'nina'};"
             " const p=S.picks([{cam,people:D.people,things:{},say:['hero']}], D.views, 16/9)[0];"
             " const c=S.camera(cam, D.views, D.people, {}, 16/9, 0, null, p); return {cam, c, p};", people=people, views=VIEWS)
    assert got["cam"]["on"] == "all" and got["cam"]["size"] == "waist" and "over" not in got["cam"] and got["cam"].get("overNote"), got["cam"]
    for m in people.values():
        b = head(got["c"], m); assert b and b[0] >= 0.039 and b[1] <= 0.961 and b[3] <= 0.99, (m, b)

# ---------------------------------------------------------------- two together, waist

def test_two_beside_each_other_fill_the_waist_picture():
    R = rooms()
    def pair(a, b):
        return {"hero": {"x": a[0], "z": a[1]}, "nina": {"x": b[0], "z": b[1]}}
    cases = []
    for view in ("front", "left", "right"):
        cases.append({"views": VIEWS, "inside": None, "view": view, "people": pair((0, 1.5), (1.15, 1.5))})
        cases.append({"views": VIEWS, "inside": None, "view": view, "people": pair((0, 1.5), (-1.15, 1.5))})
    for rn, sn in (("office", "aisle"), ("kitchen", "front"), ("coffee", "middle")):
        sp = R[rn]["spots"][sn]
        cases.append({"views": R[rn]["views"], "inside": R[rn]["inside"], "view": "front", "people": pair((sp["x"], sp["z"]), (sp["x"] + 1.15, sp["z"]))})
    got = js("return D.cases.map(k=>{ const cam={view:k.view,on:'all',size:'waist',move:'still'};"
             " const p=S.picks([{cam,people:k.people,things:{},say:[]}], k.views, 16/9, null, k.inside)[0];"
             " return S.camera(cam, k.views, k.people, {}, 16/9, 0, null, p, k.inside); });", cases=cases)
    for k, c in zip(cases, got):
        boxes = [head(c, m) for m in k["people"].values()]; at = (k["view"], k["people"], boxes)
        assert all(b and b[0] >= 0.039 and b[1] <= 0.961 and b[2] >= 0 and b[3] <= 0.965 for b in boxes), ("a head is cut", at)
        mids = sorted((b[0] + b[1]) / 2 for b in boxes)
        assert 0.30 <= mids[0] <= 0.40 and 0.60 <= mids[1] <= 0.70, ("the two do not stand at a third and two thirds", at)
        assert mids[0] < 0.5 < mids[1], ("a half of the picture is empty", at)

# ---------------------------------------------------------------- nothing without the new keys changes

GOLDEN = """n1|front|waist|all=2:1 n1|front|whole|all=2:1 n1|front|waist|nina=-1:1 n1|front|waist|hero=-2:1 n1|front|face|nina=-1:1 n1|front|face|hero=-1:1 n1|left|waist|all=0:1 n1|left|whole|all=0:1 n1|left|waist|nina=-1:1 n1|left|waist|hero=0:1 n1|left|face|nina=0:1 n1|left|face|hero=0:1 n1|right|waist|all=0:1 n1|right|whole|all=0:1 n1|right|waist|nina=-1:1 n1|right|waist|hero=0:1 n1|right|face|nina=1:1 n1|right|face|hero=0:1
n2|front|waist|all=0:1 n2|front|whole|all=0:1 n2|front|waist|nina=0:1 n2|front|waist|hero=0:1 n2|front|face|nina=0:1 n2|front|face|hero=0:1 n2|left|waist|all=0:1 n2|left|whole|all=0:1 n2|left|waist|nina=2:1 n2|left|waist|hero=0:1 n2|left|face|nina=1:1 n2|left|face|hero=0:1 n2|right|waist|all=0:1 n2|right|whole|all=0:1 n2|right|waist|nina=0:1 n2|right|waist|hero=0:1 n2|right|face|nina=0:1 n2|right|face|hero=0:1
n3|front|waist|all=0:1 n3|front|whole|all=0:1 n3|front|waist|nina=0:1 n3|front|waist|hero=3:1.15 n3|front|face|nina=0:1 n3|front|face|hero=1:1 n3|left|waist|all=3:1 n3|left|whole|all=3:1 n3|left|waist|nina=3:1 n3|left|waist|hero=5:1.15 n3|left|face|nina=-1:1 n3|left|face|hero=-2:1 n3|right|waist|all=0:1 n3|right|whole|all=0:1 n3|right|waist|nina=-2:1 n3|right|waist|hero=1:1.15 n3|right|face|nina=1:1 n3|right|face|hero=0:1
n4|front|waist|all=0:1 n4|front|whole|all=0:1 n4|front|waist|nina=0:1 n4|front|waist|hero=0:1 n4|front|face|nina=0:1 n4|front|face|hero=0:1 n4|left|waist|all=0:1 n4|left|whole|all=0:1 n4|left|waist|nina=0:1 n4|left|waist|hero=0:1 n4|left|face|nina=0:1 n4|left|face|hero=0:1 n4|right|waist|all=0:1 n4|right|whole|all=0:1 n4|right|waist|nina=-1:1 n4|right|waist|hero=0:1 n4|right|face|nina=1:1 n4|right|face|hero=0:1
n5|front|waist|all=-2:1 n5|front|whole|all=-2:1 n5|front|waist|nina=0:1 n5|front|waist|hero=-2:1.15 n5|front|face|nina=0:1 n5|front|face|hero=5:1 n5|left|waist|all=0:1 n5|left|whole|all=0:1 n5|left|waist|nina=1:1 n5|left|waist|hero=0:1.15 n5|left|face|nina=2:1 n5|left|face|hero=7:1 n5|right|waist|all=-5:1 n5|right|whole|all=-5:1 n5|right|waist|nina=-4:1 n5|right|waist|hero=-5:1.15 n5|right|face|nina=1:1 n5|right|face|hero=-3:1.35
n6|front|waist|all=-3:1 n6|front|whole|all=-3:1 n6|front|waist|nina=0:1 n6|front|waist|hero=0:1 n6|front|face|nina=0:1 n6|front|face|hero=0:1 n6|left|waist|all=1:1 n6|left|whole|all=1:1 n6|left|waist|nina=0:1 n6|left|waist|hero=0:1 n6|left|face|nina=0:1 n6|left|face|hero=0:1 n6|right|waist|all=-1:1 n6|right|whole|all=-1:1 n6|right|waist|nina=0:1 n6|right|waist|hero=0:1 n6|right|face|nina=0:1 n6|right|face|hero=0:1
solo|front|eyes|hero=0:1 solo|front|face|hero=0:1 solo|front|waist|hero=0:1 solo|front|whole|hero=0:1 solo|left|eyes|hero=0:1 solo|left|face|hero=0:1 solo|left|waist|hero=0:1 solo|left|whole|hero=0:1 solo|right|eyes|hero=0:1 solo|right|face|hero=0:1 solo|right|waist|hero=0:1 solo|right|whole|hero=0:1"""

def test_a_row_without_near_and_over_gets_the_same_pick_as_before():
    """The pick (15-degree steps o, distance wide) of tests/test_stageshot.py's rows, pinned before this change."""
    want = dict(t.split("=") for t in GOLDEN.split())
    want.update({"n3|left|face|hero": "4:1", "n5|right|face|hero": "2:1"})      # re-pinned on purpose: a person in front never covers the filmed face (L292, the lone film's camera) -- the new face law of join step 23; do not turn these two back
    got = js("const TWOS=[[[-0.1,1.0],[0.2,2.9]],[[-0.1,1.0],[-2.3,2.4]],[[-2.3,1.0],[-2.3,2.4]],[[-0.1,1.0],[2.4,2.5]],[[2.45,1.55],[2.4,2.5]],[[-2.3,2.4],[2.4,2.5]]],"
             " enc=p=>Math.round(p[0]/(Math.PI/12))+':'+p[1], out={};"
             " TWOS.forEach((sp,i)=>{ const two={hero:{x:sp[0][0],z:sp[0][1]},nina:{x:sp[1][0],z:sp[1][1]}};"
             " for (const view of ['front','left','right']) for (const [size,on] of [['waist','all'],['whole','all'],['waist','nina'],['waist','hero'],['face','nina'],['face','hero']]) {"
             " const cam={view,on,size,move:'still'}; out[`n${i+1}|${view}|${size}|${on}`]=enc(S.picks([{cam,people:two,things:{},say:[]}],D.views,16/9)[0]); } });"
             " for (const view of ['front','left','right']) for (const size of ['eyes','face','waist','whole']) { const cam={view,on:'hero',size,move:'still'};"
             " out[`solo|${view}|${size}|hero`]=enc(S.picks([{cam,people:{hero:{x:-0.1,z:1.0}},things:{},say:[]}],D.views,16/9)[0]); } return out;", views=VIEWS)
    assert got == want

def test_paper_lays_the_near_place_once_and_lacks_what_cannot_stand():
    src = (S / "paper.js").read_text(encoding="utf-8")
    assert "nearPlan" in src and "solidsOf" in src
    assert "lack('near'" in src and "lack('over'" in src


def test_passers_by_leave_the_two_who_talk_their_floor_and_nobody_faces_a_wall():
    """27 Dec 2026, seen in a drawn scene: a man in grey stood on the spot the hero had moved to; another stood with his face to the wall."""
    got = js("const PC=await import(D.pc); const out={}; for (const n of ['office','coffee']) { const m=await import(D.dir+'/place_'+n+'.js'); const K=m.place(), s=Object.values(K.spots)[0], I=K.inside; out[n]=[];"
             " for (let seed=1; seed<9; seed++) { const c=PC.crowd({place:K,name:n,n:4,seed,deed:'stand',view:K.views.front,asp:16/9,actors:[{x:s.x,z:s.z,room:1.4}]});"
             " for (const p of c.people) if (!p.out) out[n].push([Math.hypot(p.x-s.x,p.z-s.z), p.x+Math.sin(p.yaw)*0.9>=I[0]-0.01 && p.x+Math.sin(p.yaw)*0.9<=I[1]+0.01 && p.z+Math.cos(p.yaw)*0.9>=I[4]-0.01 || !!p.pair]); } } return out;",
             pc=(S / "people_crowd.js").as_uri(), dir=S.as_uri())
    assert all(len(v) >= 8 for v in got.values()), {k: len(v) for k, v in got.items()}
    assert all(d >= 1.39 and ok for v in got.values() for d, ok in v), got


def test_what_the_stage_lays_for_a_talking_pair_and_two_things_is_wired():
    src = (S / "paper.js").read_text(encoding="utf-8")
    assert "EX.clear(NEAR.at" in src and "SLOT[a + '|' + w]" in src and (S / "things.js").read_text(encoding="utf-8").count("paper: 1") == 1
