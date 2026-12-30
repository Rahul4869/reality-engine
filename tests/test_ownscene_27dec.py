"""THE SAME SCENE, MENDED (27 Dec 2026): the passers-by the place put there stand out of the hero's shot, the writers'
"key" and "mug" are the stage's "keys" and "cup", no number card stands for no number, and no camera leaves the room.
Node runs the stage's own sums. The laws for passers-by and for rooms are recomputed here in plain sums."""
import json, math, pathlib, random, shutil, subprocess
import pytest
from whatifs import comicstage as CG, stagerows as SR, stagewrite as SW, comicwrite as CW
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
CAT = json.loads((S / "places.json").read_text(encoding="utf-8"))
INSIDE = sorted(n for n, e in CAT.items() if e["kind"] == "inside")
ALL_PLACES = sorted(CAT)

STUB = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
        "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")

def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = (STUB + f"const S=await import({json.dumps((S / 'shot.js').as_uri())}); const PC=await import({json.dumps((S / 'people_crowd.js').as_uri())});"
            f" const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=600, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])

def stage_all():
    return js("const T=await import(D.things); return Object.keys(T.ALL)", things=(S / "things.js").as_uri())

_places = {}
def places_js():
    if not _places:
        names = ALL_PLACES
        got = js(r"""
          const _places = {};
          for (const n of D.names) { const m = await import(D.dir + '/place_' + n + '.js'); const K = m.place();
            _places[n] = {spots: K.spots, views: Object.fromEntries(['front','left','right'].filter(v => K.views[v]).map(v => [v, K.views[v]]))}; }
          return _places;""", names=names, dir=str(S))
        _places.update(got)
    return _places

# ------------------------------------------------------------------ sums of the laws, in plain Python
def basis(c):
    f = [b - a for a, b in zip(c["p"], c["look"])]; n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]
    w = math.hypot(f[0], f[2]) or 1e-9; r = [-f[2] / w, f[0] / w]; u = [-r[1] * f[1], w, r[0] * f[1]]
    return f, r, u, math.tan(math.radians(c["fov"] / 2))

def proj(c, asp, p):
    f, r, u, t = basis(c); d = [a - b for a, b in zip(p, c["p"])]; z = sum(a * b for a, b in zip(d, f))
    if z < 0.05: z = 0.05
    X = 0.5 + (d[0] * r[0] + d[2] * r[1]) / z / t / asp / 2
    Y = 0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / t / 2
    return X, Y

def person_box(c, asp, m, part="body"):
    f, r, u, t = basis(c); k = m.get("k", 1.0); y = m.get("y", 0.0)
    centre = [m["x"] - c["p"][0], y + 1.2 * k - c["p"][1], m["z"] - c["p"][2]]
    if sum(a * b for a, b in zip(centre, f)) < 0.2: return None
    if part == "head": ys, hw, hd = (y + 1.30 * k, y + 1.86 * k), 0.14 * k, 0.12 * k
    else: ys, hw, hd = (y, y + 1.82 * k), 0.26 * k, 0.18 * k
    fh = [f[0] / (math.hypot(f[0], f[2]) or 1e-9), f[2] / (math.hypot(f[0], f[2]) or 1e-9)]
    pts = []
    for yy in ys:
        for sr in (-1, 1):
            for sf in (-1, 1):
                pts.append([m["x"] + r[0] * sr * hw + fh[0] * sf * hd, yy, m["z"] + r[1] * sr * hw + fh[1] * sf * hd])
    q = [proj(c, asp, p) for p in pts]
    return [min(x for x, _ in q), max(x for x, _ in q), min(y for _, y in q), max(y for _, y in q)]

def point_box(c, asp, pt, half=0.14):
    f, r, u, t = basis(c); r3 = [r[0], 0, r[1]]
    if sum((a - b) * v for a, b, v in zip(pt, c["p"], f)) < 0.2: return None
    pts = [[pt[i] + r3[i] * a + u[i] * b for i in range(3)] for a in (-half, half) for b in (-half, half)]
    q = [proj(c, asp, p) for p in pts]
    return [min(x for x, _ in q), max(x for x, _ in q), min(y for _, y in q), max(y for _, y in q)]

def dist(c, m):
    return math.dist(c["p"], [m["x"], m.get("y", 0.0) + 1.2 * m.get("k", 1.0), m["z"]])

def overlaps(a, b):
    return a and b and a[0] <= b[1] and b[0] <= a[1] and a[2] <= b[3] and b[2] <= a[3]

def head_cut(c, asp, m):
    b = person_box(c, asp, m, "head")
    return bool(b and b[1] > 0 and b[0] < 1 and b[3] > 0 and b[2] < 1 and (b[0] < 0 or b[1] > 1 or b[2] < 0 or b[3] > 1))

def breach_all(c, asp, size, m, part, boxes, on_dist):
    """One passer-by (m) against one instant, under the unasked crowd's law (a), (b), (c)."""
    d = dist(c, m); box = person_box(c, asp, m)
    far = max((dist(c, p) for p in part), default=None)
    if box and far is not None and d < far:
        grown = [box[0] - 0.04, box[1] + 0.04, box[2] - 0.04, box[3] + 0.04]
        prot = [person_box(c, asp, p) for p in part] + boxes
        if any(overlaps(grown, b) for b in prot if b): return True
    if on_dist is not None and d < 1.3 * on_dist and head_cut(c, asp, m): return True
    if size in ("face", "eyes", "waist") and on_dist is not None and d < on_dist: return True
    return False

def corner_ok(c, asp, box):
    """Does every corner ray of camera c meet a wall, the floor or the ceiling of the inside box (the open front is z-max)?"""
    x0, x1, y0, y1, z0, z1 = box; f, r, u, t = basis(c); r3 = [r[0], 0, r[1]]; p = c["p"]
    faces = [(0, x0, (1, 2), [(y0, y1), (z0, z1)]), (0, x1, (1, 2), [(y0, y1), (z0, z1)]),
             (1, y0, (0, 2), [(x0, x1), (z0, z1)]), (1, y1, (0, 2), [(x0, x1), (z0, z1)]),
             (2, z0, (0, 1), [(x0, x1), (y0, y1)])]
    for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)):
        if True:
            d = [f[i] + r3[i] * sx * t * asp + u[i] * sy * t for i in range(3)]; ok = False
            for ax, val, others, ranges in faces:
                if abs(d[ax]) < 1e-12: continue
                tt = (val - p[ax]) / d[ax]
                if tt <= 1e-6: continue
                hit = [p[i] + d[i] * tt for i in range(3)]
                if all(lo - 1e-9 <= hit[o] <= hi + 1e-9 for o, (lo, hi) in zip(others, ranges)): ok = True; break
            if not ok: return False
    return True

def lerp_m(m, f):
    to = m.get("to") or m
    return {"x": m["x"] + (to["x"] - m["x"]) * f, "z": m["z"] + (to["z"] - m["z"]) * f, "k": m.get("k", 1.0), "y": m.get("y", 0.0)}

ASP = 16 / 9
def on_dist_for(spec, c, f):
    part = [lerp_m(spec["people"][n], f) for n in spec["people"]]
    on = spec["cam"]["on"]
    if spec.get("on_pt") and on not in spec["people"] and on != "all": return math.dist(c["p"], spec["on_pt"])
    if on == "all": return max((dist(c, p) for p in part), default=None)
    if on in spec["people"]: return dist(c, lerp_m(spec["people"][on], f))
    return None

def inst_boxes(spec, c, f):
    boxes = []
    if spec.get("on_pt") and spec["cam"]["on"] not in spec["people"] and spec["cam"]["on"] != "all": boxes.append(point_box(c, ASP, spec["on_pt"]))
    if spec.get("target_pt"): boxes.append(point_box(c, ASP, spec["target_pt"]))
    return [b for b in boxes if b]

# ------------------------------------------------------------------ 2. things under another name
def _norm_row(**kw):
    lines = [CW.read_line({"say": "he opens the door and waits here a while", "who": "hero", "place": "office"})]
    rooms = [{"place": "office", "set": "office"}]
    row = {"line": 0, "word": 0, "kind": "scene", "place": "office", "light": "day",
           "camera": {"view": "front", "on": "key", "size": "whole", "move": "still"},
           "who": [{"person": "hero", "spot": "desks", "to_spot": None, "action": "hold", "target": "mug", "faces": "you", "face": "calm", "holds": "coffee cup"}],
           "things": [{"what": "key", "at": "desk", "state": "", "text": "my key"}, {"what": "mug", "at": "desk", "state": "", "text": ""},
                      {"what": "cell phone", "at": "desk", "state": "", "text": ""}, {"what": "backpack", "at": "desk", "state": "", "text": ""}],
           "insert": None, "beats": [{"at": 0.5, "who": 0, "action": None, "face": None, "faces": "mug"}], "wants": "x", "sound": ""}
    row.update(kw)
    return SW.norm(row, lines, rooms, {"hero"})

def test_things_under_another_name_are_the_stages_things():
    got = _norm_row(); whats = {t["what"] for t in got["things"]}
    assert "keys" in whats and "key" not in whats                      # the key the scene is about is drawn
    assert "cup" in whats and "mug" not in whats
    assert "phone" in whats and "cell phone" not in whats
    assert "backpack" in whats                                        # NOT a suitcase: no wrong picture
    assert got["who"][0]["holds"] == "cup" and got["who"][0]["target"] == "cup"
    assert got["camera"]["on"] == "keys"
    assert got["beats"][0]["faces"] == "cup"
    texts = {t["what"]: t["text"] for t in got["things"]}
    assert texts["keys"] == "my key"                                  # the word the line says stays for texts

def test_every_stage_thing_has_its_everyday_names_and_no_wrong_ones():
    all_js = stage_all()
    assert set(SR.STAGE_THINGS) == set(all_js), (set(all_js) - set(SR.STAGE_THINGS), set(SR.STAGE_THINGS) - set(all_js))
    by = {}
    for alias, canon in SR.THING_ALIASES.items(): by.setdefault(canon, []).append(alias)
    assert set(by) == set(all_js), [c for c in all_js if c not in by]
    for canon, aliases in by.items():
        assert 2 <= len(aliases) <= 5, (canon, aliases)
        assert SR.thing_name(canon) == canon
        assert "backpack" not in aliases and canon != "suitcase" or "backpack" not in aliases
    for alias, canon in [("key", "keys"), ("mug", "cup"), ("coffee cup", "cup"), ("cell phone", "phone"), ("mobile", "phone"),
                         ("smartphone", "phone"), ("letter", "envelope"), ("notepad", "notepad")]:
        assert SR.thing_name(alias) == canon, alias
    assert SR.thing_name("backpack") == "backpack"                    # never read as a suitcase

def test_the_order_names_the_stages_things_in_one_line_from_the_code(monkeypatch):
    s = SW.shots_system({"hero"})
    line = [x for x in s.splitlines() if "must be one of them" in x]
    assert len(line) == 1 and all(n in line[0] for n in SR.STAGE_THINGS) and "word on a note" in line[0]
    monkeypatch.setattr(SR, "STAGE_THINGS", SR.STAGE_THINGS + ("moonrock",))
    assert "moonrock" in [x for x in SW.shots_system({"hero"}).splitlines() if "must be one of them" in x][0]

# ------------------------------------------------------------------ 3. a number card for no number
def test_only_a_count_money_time_age_or_distance_in_units_gets_a_number_card():
    ok = getattr(SR, "number_card_ok", None); assert ok, "stagerows has no number_card_ok"
    for t in ("1 HAND", "1 HAND AWAY", "1", "1 boss", "one hand", "1%", "0 spoons"):
        assert not ok(t), t
    for t in ("2 HANDS", "7", "300 spoons", "11 minutes", "1 hour", "$400 a month", "$1", "87 %", "3 days",
              "2 years old", "1 year old", "100 metres", "1 metre", "5 km", "12:30", "9 pm"):
        assert ok(t), t

def _quiet_lines(n=40):
    lines = []
    for i in range(n):
        lines.append(CW.read_line({"say": f"the hero counts his spoons again and line {('one two three four five six seven eight nine ten').split()[i % 10]} goes by",
                                   "who": "hero" if i % 8 == 1 else "", "place": "kitchen", "face": "calm"}))
    return lines

def _plain_row(line, lines, rooms, **kw):
    r = {"line": line, "word": 0, "kind": "scene", "place": "kitchen", "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
         "who": [{"person": "hero", "spot": "left", "action": "talk", "faces": "you", "face": "calm"}], "beats": [{"at": 0.5, "who": 0, "face": "surprised"}], "wants": "x"}
    r.update(kw); return SW.norm(r, lines, rooms, {"hero"})

def test_code_makes_no_number_plate_for_no_number_and_the_shot_goes_on():
    lines = _quiet_lines(); rooms = [{"place": "kitchen", "set": "kitchen"}]
    lines[20]["say"] = "he owes 1 hand to the whole street by friday night now"
    lines[30]["say"] = "he owes 300 spoons to the whole street by friday night now"
    rows = SW.fill([_plain_row(i, lines, rooms, things=[{"what": "note", "at": "counter", "state": "", "text": ""}] if i < 20 else []) for i in range(40)], lines, rooms)   # a thing before: a bare number could stand beside it
    got = SW.plates(rows, lines)
    assert [p["text"] for r in got for p in SR.plates_of(r)] == [], "code makes no plate of its own, for 1 hand or for 300"
    ins = lambda line, text: dict(_plain_row(line, lines, rooms), kind="insert", who=[], camera={"view": "front", "on": "all", "size": "thing", "move": "still"}, insert={"what": "number", "text": text, "with": ""})
    got2 = SW.plates([rows[0], ins(20, "1 HAND"), rows[1], ins(30, "300 spoons"), rows[2]], lines)
    texts = [p["text"] for r in got2 for p in SR.plates_of(r)]
    assert texts == ["300 spoons"], texts      # a writer's number for no number makes no plate; a real one does
    assert got[0]["kind"] == "scene" and SW.hard_faults(got, lines, {"hero"}, rooms) == []

def test_a_writers_number_card_for_no_number_is_left_out_in_the_paper():
    def clock():
        words, ls = [], []
        for i in range(4):
            ls.append({"first": len(words), "last": len(words) + 1, "who": "hero"})
            words += [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 1.0}, {"w": "b", "t0": i * 2.0 + 1.0, "t1": (i + 1) * 2.0}]
        return {"words": words, "lines": ls}
    base = {"line": 0, "word": 0, "kind": "scene", "place": "office", "set": "office", "light": "day",
            "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
            "who": [{"person": "hero", "spot": "desks", "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}],
            "things": [], "insert": None, "beats": [], "wants": "x", "sound": ""}
    ins = dict(base, line=1, kind="insert", who=[], camera={"view": "front", "on": "all", "size": "waist", "move": "still"},
               insert={"what": "number", "text": "1 HAND", "with": ""})
    nxt = dict(base, line=2)
    p = CG.paper([base, ins, nxt], clock(), 0)
    assert all(not (s["kind"] == "insert" and (s.get("insert") or {}).get("text") == "1 HAND") for s in p["shots"])
    assert p["shots"][0]["to"] == p["shots"][1]["from"]               # the shot before goes on over the card's seconds
    assert p["shots"][-1]["to"] == p["frames"]

def test_rule_4_says_what_a_plate_number_is_for():
    s = SW.shots_system({"hero"})
    assert "only two or more, money, a time, an age, or a distance in units" in s

# ------------------------------------------------------------------ 1. passers-by, in sums (pure decision)
CAM0 = {"p": [0, 1.4, 5], "look": [0, 1.4, 0], "fov": 40}
def _inst(crowd, part, size="waist", cam=None, on_dist=None, boxes=(), faces=()):
    cam = cam or CAM0
    return {"cam": cam, "asp": ASP, "size": size, "crowd": crowd, "part": part, "boxes": list(boxes), "faces": list(faces), "onDist": on_dist}

def test_a_passer_by_in_front_of_the_hero_is_not_shown_and_the_others_stay():
    hero = {"x": 0, "z": 0, "k": 1}
    near = {"x": 0.1, "z": 2.5, "k": 1}       # between the lens and the hero, over him
    far_side = {"x": 3.5, "z": 2.5, "k": 1}   # nearer, but clear of him and whole
    behind = {"x": 0.1, "z": -1.5, "k": 1}    # behind the hero
    out = js(r"""
      const hero = {x: 0, z: 0, k: 1};
      const crowd = D.crowd;
      const at = (size, onDist, extra=[]) => S.passersHidden([{cam: D.cam, asp: 16/9, size, crowd, part: [hero], boxes: extra, faces: [], onDist}], false);
      return {nearWaist: at('waist', 5), nearWhole: at('whole', 5), boxes: crowd.map(m => S.personBox(D.cam, m, 16/9))};
    """, cam=CAM0, crowd=[near, far_side, behind])
    # waist: (c) takes everyone nearer than the hero, clear or not; behind stays
    assert out["nearWaist"] == [True, True, False], out
    # whole: (c) does not apply; (a) still takes the one over him, the others stay
    assert out["nearWhole"] == [True, False, False], out

def test_the_margin_and_the_cut_head_and_the_near_sizes():
    out = js(r"""
      const hero = {x: 0, z: 0, k: 1};
      const run = (m, size, onDist) => S.passersHidden([{cam: D.cam, asp: 16/9, size, crowd: [m], part: [hero], boxes: [], faces: [], onDist}], false)[0];
      const near = x => ({x, z: 2.5, k: 1});
      const hb = S.personBox(D.cam, hero, 16/9), gap = x => hb[0] - S.personBox(D.cam, near(x), 16/9)[1];      // passer to the hero's left: hero's left edge minus passer's right edge
      let lo = -3, hi = 0; for (let n = 0; n < 40; n++) { const mid = (lo + hi) / 2; (gap(mid) > 0.04 ? lo = mid : hi = mid); }
      const atMargin = hi, clear = lo - 0.35;
      const edge = {x: 1.25, z: 3.0, k: 1}, edgeBox = S.personBox(D.cam, edge, 16/9, 'head');
      return {hb, atMargin, clear,
        margin: run(near(atMargin), 'whole', 5), cleared: run(near(clear), 'whole', 5),
        edgeBox, edgeCut: S.headCutBox(edgeBox), edgeHidden: run(edge, 'whole', 5), edgeFar: run(edge, 'whole', 1.5),
        waistNear: run({x: 3.2, z: 3.2, k: 1}, 'waist', 5), wholeNear: run({x: 3.2, z: 3.2, k: 1}, 'whole', 5)};
    """, cam=CAM0)
    assert out["hb"] and out["margin"] is True, out                    # 0.04 of the width touching still counts as touching
    assert out["cleared"] is False, out
    assert out["edgeCut"] is True and out["edgeHidden"] is True, out   # head cut by the frame, nearer than 1.3x the hero's distance
    assert out["edgeFar"] is False, out                                # the same head, beyond 1.3x, stays
    assert out["waistNear"] is True and out["wholeNear"] is False, out # (c) is for face, eyes and waist only

def test_a_crowd_a_row_asked_for_obeys_a_only_for_the_speakers_face():
    out = js(r"""
      const hero = {x: 0, z: 0, k: 1}, nina = {x: 2.2, z: 0, k: 1};
      const onHero = {x: 0.05, z: 2.5, k: 1}, onNina = {x: 2.25, z: 2.5, k: 1};
      const face = S.personBox(D.cam, hero, 16/9, 'head'), body = S.personBox(D.cam, nina, 16/9);
      const ask = m => S.passersHidden([{cam: D.cam, asp: 16/9, size: 'whole', crowd: [m], part: [hero, nina], boxes: [body], faces: [face], onDist: 5}], true)[0];
      const free = m => S.passersHidden([{cam: D.cam, asp: 16/9, size: 'whole', crowd: [m], part: [hero, nina], boxes: [body], faces: [], onDist: 5}], false)[0];
      return {askHero: ask(onHero), askNina: ask(onNina), freeHero: free(onHero)};
    """, cam=CAM0)
    assert out["askHero"] is True and out["askNina"] is False and out["freeHero"] is True, out

def _random_specs(places, n, seed):
    rng = random.Random(seed); P = places_js(); specs = []
    sizes = list(SR.WORDS["size"]); views = ["front", "left", "right"]; moves = list(SR.WORDS["move"])
    for i in range(n):
        place = places[i % len(places)]; spots = [v for v in P[place]["spots"].values()]
        names = ["hero", "nina", "grubb"][:rng.randint(1, 3)]; people = {}
        for nm in names:
            s = rng.choice(spots); m = {"x": s["x"] + rng.uniform(-0.3, 0.3), "z": s["z"] + rng.uniform(-0.3, 0.3), "k": rng.uniform(0.9, 1.1)}
            if rng.random() < 0.3:
                t = rng.choice(spots); m["to"] = {"x": t["x"], "z": t["z"]}
            people[nm] = m
        xs = [s["x"] for s in spots]; zs = [s["z"] for s in spots]
        crowd = [{"x": rng.uniform(min(xs) - 3, max(xs) + 3), "z": rng.uniform(max(0.2, min(zs) - 1), max(zs) + 2),
                  "k": rng.uniform(0.9, 1.1)} for _ in range(rng.randint(4, 10))]
        on = rng.choice(["all"] + names + (["note"] if rng.random() < 0.3 else []))
        on_pt = None
        if on == "note":
            s = rng.choice(spots); on_pt = [s["x"] + 0.5, 1.0, s["z"]]
        target_pt = None
        if rng.random() < 0.4:
            s = rng.choice(spots); target_pt = [s["x"] + 0.4, 1.1, s["z"]]
        specs.append({"place": place, "cam": {"view": views[i % 3], "on": on, "size": sizes[i % len(sizes)], "move": moves[i % len(moves)]},
                      "people": people, "crowd": crowd, "on_pt": on_pt, "target_pt": target_pt,
                      "views": P[place]["views"], "lead": names[0]})
    return specs

BATCH = r"""
  const fs = await import('node:fs'); const specs = JSON.parse(fs.readFileSync(D.file, 'utf8'));
  const lerp = (m, f) => ({x: m.x + (((m.to||m).x)-m.x)*f, z: m.z + (((m.to||m).z)-m.z)*f, k: m.k||1, y: m.y||0});
  const out = [];
  for (const spec of specs) {
    const views = spec.views, inside = spec.inside || null;
    const item = {cam: {...spec.cam}, people: spec.people, things: spec.on_pt ? {note: spec.on_pt} : {}, say: [], lead: spec.lead};
    const pick = S.picks([item], views, 16/9, null, inside)[0];
    const cams = [0, 0.5, 1].map(f => {
      const on = spec.people[item.cam.on], now = on ? {x: on.x + (((on.to||on).x)-on.x)*f, z: on.z + (((on.to||on).z)-on.z)*f} : null;
      return S.camera(item.cam, views, spec.people, item.things, 16/9, f, item.cam.move === 'follow' ? now : null, pick, inside);
    });
    const row = {cams, cam: item.cam};
    if (spec.crowd) {
      const inst = (f, ci) => {
        const c = cams[ci], part = Object.values(spec.people).map(m => lerp(m, f));
        const boxes = [];
        if (spec.on_pt && !spec.people[item.cam.on] && item.cam.on !== 'all') boxes.push(S.pointBox(c, spec.on_pt, 16/9, 0.14));
        if (spec.target_pt) boxes.push(S.pointBox(c, spec.target_pt, 16/9, 0.14));
        let onDist = null;
        if (spec.on_pt && !spec.people[item.cam.on] && item.cam.on !== 'all') onDist = Math.hypot(spec.on_pt[0]-c.p[0], spec.on_pt[1]-c.p[1], spec.on_pt[2]-c.p[2]);
        else if (item.cam.on === 'all') onDist = Math.max(...part.map(m => Math.hypot(m.x-c.p[0], 1.2*m.k-c.p[1], m.z-c.p[2])));
        else if (spec.people[item.cam.on]) { const m = part[Object.keys(spec.people).indexOf(item.cam.on)]; onDist = Math.hypot(m.x-c.p[0], 1.2*m.k-c.p[1], m.z-c.p[2]); }
        return {cam: c, asp: 16/9, size: item.cam.size, crowd: spec.crowd, part, boxes, faces: [], onDist};
      };
      row.hidden = S.passersHidden([inst(0,0), inst(0.5,1), inst(1,2)], false);
    }
    out.push(row);
  }
  return out;
"""

def _batch(specs):
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(specs, f); path = f.name
    return js(BATCH, file=path)

def test_no_passer_by_breaks_the_law_in_240_made_up_shots():
    specs = _random_specs(["street", "office", "kitchen", "square", "park", "canteen", "hall"], 240, 27)
    assert len(specs) >= 200 and {s["cam"]["size"] for s in specs} == set(SR.WORDS["size"]) and {s["cam"]["view"] for s in specs} == {"front", "left", "right"}
    got = _batch(specs)
    for spec, row in zip(specs, got):
        hidden = row["hidden"]; assert len(hidden) == len(spec["crowd"])
        for j, m in enumerate(spec["crowd"]):
            broken = any(breach_all(row["cams"][ci], ASP, row["cam"]["size"], m,
                                     [lerp_m(spec["people"][n], f) for n in spec["people"]],
                                     inst_boxes(spec, row["cams"][ci], f), on_dist_for(spec, row["cams"][ci], f))
                         for ci, f in enumerate((0, 0.5, 1)))
            assert broken == hidden[j], (spec["place"], spec["cam"], j, m, broken, hidden[j], row["cams"])

def test_a_street_with_twelve_passers_by_keeps_at_least_five_in_a_whole_shot():
    out = js(r"""
      const mod = await import(D.place); const K = mod.place();
      const hero = {x: K.spots.c.x, z: K.spots.c.z};
      const cr = PC.crowd({place: K, name: 'street', n: 12, seed: 7, deed: 'walk_by', view: K.views.front, asp: 16/9, actors: [hero]});
      const cam = {view: 'front', on: 'hero', size: 'whole', move: 'still'};
      const pick = S.picks([{cam, people: {hero}, things: {}, say: []}], K.views, 16/9)[0];
      const c = S.camera(cam, K.views, {hero}, {}, 16/9, 0, null, pick);
      const at = t => cr.people.map(p => { const P = PC.poseAt(p, t); return {x: P.x, z: P.z, k: p.R.D.k, y: p.y || 0}; });
      const inst = t => ({cam: c, asp: 16/9, size: 'whole', crowd: at(t), part: [{...hero, k: 1}], boxes: [], faces: [],
                          onDist: Math.hypot(hero.x-c.p[0], 1.2-c.p[1], hero.z-c.p[2])});
      const hidden = S.passersHidden([inst(0), inst(1), inst(2)], false);
      return {n: cr.people.length, kept: hidden.filter(h => !h).length, hidden};
    """, place=(S / "place_street.js").as_uri())
    assert out["n"] == 12 and out["kept"] >= 5, out

def test_the_life_crowd_is_sieved_once_a_shot_too():
    out = js(r"""
      const THREE = await import(D.three);
      const mod = await import(D.place); const K = mod.place();
      const shot = {kind: 'scene', light: 'evening', from: 0, to: 75, camera: {view: 'front', on: 'hero', size: 'waist', move: 'still'},
                    who: [{person: 'hero', spot: 'desks', to_spot: null, action: 'talk', target: null, faces: 'you', face: 'calm', holds: null}],
                    things: [], beats: []};
      const P = {fps: 25, place: 'office', shots: [shot], crowd: [{n: 3, deed: 'stand', seed: 3}], said: []};      // seed 3 (27 Dec 2026): with grouped spots the default seed's middle man stands at the lens plane and the tall law leaves him out; the sieve law itself is unchanged
      const sc = new THREE.Scene();
      const EX = await PC.stageExtras(P, K, sc);
      const people0 = {hero: {x: K.spots.desks.x, z: K.spots.desks.z}};
      const cam0 = {view: 'front', on: 'hero', size: 'waist', move: 'still'};
      const pick = S.picks([{cam: cam0, people: people0, things: {}, say: []}], K.views, 16/9)[0];
      const c = S.camera(cam0, K.views, people0, {}, 16/9, 0, null, pick);
      EX.frame(shot, 0, 0, c, {}, () => c, 16/9);
      const cr = EX.made['scene-crowd'][0];
      const flags = cr.people.map(p => !!p.hidden);
      const matsZero = cr.people.map((p, k) => cr.skin.mats[k].every(v => v === 0));
      const saved = cr.people.map(p => { p.hidden = false; return {...PC.poseAt(p, 0), k: p.R.D.k, y: p.y || 0}; });
      const entryAt = (p, j, tt) => { const Q = PC.poseAt(p, tt), k = p.R.D.k; if (Q.hidden) return {x: Q.x, z: Q.z, k, y: p.y || 0, h: 1.82 * k, hidden: 1};
        const J = PC.poseBones(cr.skin.mats[j], p.R, Q), lo = Math.min(Q.fL?.y ?? p.y ?? 0, Q.fR?.y ?? 0); return {x: Q.x, z: Q.z, k, y: lo, h: Math.max(J.head.y + 0.16 * k - lo, 0.1)}; };      // the sieve's own entry (people_crowd.js), at the shot's three instants: the crowd now lives, so t=0 alone is not the shot
      const expect = S.passersHidden([0, 0.5, 1].map(f2 => ({cam: c, asp: 16/9, size: 'waist', crowd: cr.people.map((p, j) => entryAt(p, j, f2 * 3)), part: [{...people0.hero, k: 1}], boxes: [], faces: [],
                                       onDist: Math.hypot(people0.hero.x-c.p[0], 1.2-c.p[1], people0.hero.z-c.p[2])})), false);
      const heroM = {...people0.hero, k: 1, y: 0};      // the sieve also hides whoever stands before the hero taller than he (people_crowd.js tooNear): grouped spots can put a man there
      const expectAll = expect.map((v, j) => v || [0, 0.5, 1].some(f2 => PC.tooNear(c, entryAt(cr.people[j], j, f2 * 3), heroM, 16/9)));
      return {flags, matsZero, expect: expectAll, n: cr.people.length, at0: saved.map(({x,z}) => ({x,z}))};
    """, place=(S / "place_office.js").as_uri(), three=(S / "node_modules" / "three" / "build" / "three.module.js").as_uri())
    assert out["n"] >= 1 and out["flags"] == out["expect"], out
    assert all(z == f for z, f in zip(out["matsZero"], out["flags"])), out   # the hidden ones are collapsed in the one mesh

# ------------------------------------------------------------------ 4. the camera leaves the room
def test_every_inside_place_says_its_inside_box_measured_from_its_walls():
    for n in INSIDE:
        box = CAT[n].get("inside"); assert box and len(box) == 6 and all(isinstance(v, (int, float)) for v in box), n
        x0, x1, y0, y1, z0, z1 = box; assert x0 < x1 and y0 < y1 and z0 < z1, (n, box)
    for n, e in CAT.items():
        if e["kind"] != "inside": assert "inside" not in e, n

def test_no_camera_leaves_the_room_in_240_made_up_shots_over_every_inside_place():
    specs = _random_specs(INSIDE, 240, 41)
    for s in specs:
        s["inside"] = CAT[s["place"]].get("inside")
        s["crowd"] = None
    assert len(specs) >= 200 and {s["place"] for s in specs} == set(INSIDE)
    assert {s["cam"]["size"] for s in specs} == set(SR.WORDS["size"]) and {s["cam"]["view"] for s in specs} == {"front", "left", "right"}
    got = _batch(specs)
    for spec, row in zip(specs, got):
        box = spec["inside"]
        for ci, c in enumerate(row["cams"]):
            assert c["fov"] <= 62 + 1e-9, (spec["place"], spec["cam"], ci, c)
            assert corner_ok(c, ASP, box), (spec["place"], spec["cam"], ci, c, row["cam"])

def test_a_paper_without_crowd_keeps_its_cameras_where_they_broke_no_law():
    specs = _random_specs(INSIDE, 120, 99)
    for s in specs: s["crowd"] = None; s["inside"] = CAT[s["place"]].get("inside")
    with_ = _batch(specs)
    plain_specs = [dict(s, inside=None) for s in specs]
    without = _batch(plain_specs)
    kept = 0
    for spec, a, b in zip(specs, with_, without):
        box = spec["inside"]
        if all(c["fov"] <= 62 + 1e-9 and corner_ok(c, ASP, box) for c in b["cams"]):
            kept += 1
            assert a["cams"] == b["cams"], (spec["place"], spec["cam"])
    assert kept >= 40, kept


def test_nobody_stands_before_the_thing_the_camera_is_on():
    """The cup on the desk was hidden behind the back of the man who reaches for it, and behind a stranger who stood farther than he and nearer than the cup."""
    got = js(r"""
      const K = D.K, cup = [0.7, 0.78, 2.6], m = {x: K.spots.aisle.x, z: K.spots.aisle.z, k: 1, y: 0, look: Math.PI};      // the desk he leans over
      const cam = {view: 'front', on: 'cup', size: 'thing', move: 'still'}, g = S.choose(cam, K.views, {Grubb: m}, {cup}, 16/9), c = g.ends[0];
      const over = {...m, z: 3.1}, body = q => { const b = S.personBox(c, q, 16/9), t = S.pointBox(c, cup, 16/9, 0.05), d = v => Math.hypot(v[0]-c.p[0], v[1]-c.p[1], v[2]-c.p[2]); return Math.hypot(q.x-c.p[0], q.z-c.p[2]) < 0.6 || !!(b && b[0] < t[1] && t[0] < b[1] && b[2] < t[3] && t[2] < b[3] && d([q.x, 1.2, q.z]) < d(cup) - 0.05); };
      const hides = body(m) || body(over);
      const cam2 = {p: [0, 1.4, 6], look: [0, 0.8, 0], fov: 30}, box = Object.assign(S.pointBox(cam2, [0, 0.8, 0], 16/9, 0.14), {dist: Math.hypot(0.6, 6)});
      const lone = z => S.passersHidden([{cam: cam2, asp: 16/9, size: 'thing', crowd: [{x: 0, z, k: 1, y: 0}], part: [{x: 1.5, z: 3, k: 1, y: 0}], boxes: [box], faces: [], onDist: 0.1}], false)[0];
      return {hides: !!hides, before: lone(1.5), behind: lone(-1.5)};""", K=places_js()["office"])
    assert got == {"hides": False, "before": True, "behind": False}


def test_nobody_of_the_street_walks_through_a_moment_typed_by_hand():
    """The opening stops the whole street, and passers-by walked on between the lens and the hero."""
    out = js(r"""
      const THREE = await import(D.three), K = (await import(D.place)).place(), sc = new THREE.Scene();
      const shot = {kind: 'scene', light: 'night', from: 0, to: 75, camera: {view: 'front', on: 'hero', size: 'whole', move: 'still'}, who: [], things: [], beats: []};
      const EX = await PC.stageExtras({fps: 25, place: 'street', shots: [shot], crowd: [{n: 3, deed: 'walk'}], said: []}, K, sc), c = K.views.front, seen = () => [].concat(EX.made['scene-crowd'] || []).some(x => x.root.visible);
      EX.frame(shot, 0, 0, c, {}, () => c, 16/9, true); const own = seen(); EX.frame(shot, 0, 0, c, {}, () => c, 16/9); const row = seen(); EX.frame(shot, 0, 0, c, {}, () => c, 16/9, true);
      return {own, row, again: seen(), door: !!K.kitchenDoor.root.isObject3D};
    """, place=(S / "place_street.js").as_uri(), three=(S / "node_modules" / "three" / "build" / "three.module.js").as_uri())
    assert out == {"own": False, "row": True, "again": False, "door": True}      # the door is what own_stop leaves out (hide)
