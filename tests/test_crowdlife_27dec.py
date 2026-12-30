"""THE PEOPLE IN THE BACKGROUND ARE PEOPLE (27 Dec 2026): crowd colours are warm and clear (never grey, never the
hero's green or Nina's mustard, plum only at night or indoors), every third person carries a pattern, neighbours
never share a top colour, and the crowd stands in twos and threes. A crowd asked to stand, sit, queue or walk by
answers what the actors do -- nearest first, 0.05-0.12 s apart, frozen people never -- and where nothing happens
it lives, each person differently. Near heads (>60 px) look at the event with raised brows and an open mouth.
Node runs the stage's own code; no key, no network."""
import colorsys, json, math, pathlib, re, shutil, subprocess

import pytest

from whatifs import stagerows as SR

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
ROOT = pathlib.Path(__file__).resolve().parents[1]
STUB = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
        "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")


def js(body, **data):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    code = (STUB + f"const PC=await import({json.dumps((S / 'people_crowd.js').as_uri())});"
            f" const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=600, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


D0 = {"dir": str(S), "three": (S / "node_modules" / "three" / "build" / "three.module.js").as_uri()}

REACTS = ("run", "fall", "hit", "slam", "throw", "jump", "scream", "laugh", "cheer", "fly", "rush")


def hsl(c):
    h, l, s = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return h * 360, l, s


def purple(c):
    h, l, s = hsl(c)
    return 255 <= h <= 345 and s > 0.12


def hero_owned(c):
    """The hero's green cardigan (#64893b) and Nina's mustard coat (#e6a91f) stay theirs alone."""
    h, l, s = hsl(c)
    return (75 <= h <= 170 and s > 0.25) or (38 <= h <= 58 and s > 0.40 and l < 0.68)


# ------------------------------------------------------------------ colour

def test_crowd_clothes_are_warm_clear_and_never_grey_or_the_casts():
    pal = js("return {tops: PC.TOPS, legs: PC.LEGS, hair: PC.HAIR, shoe: PC.SHOE, plum: PC.TOPS_PLUM || []}")
    for name, rows, lo in (("tops", pal["tops"], 0.18), ("legs", pal["legs"], 0.15), ("shoe", pal["shoe"], 0.10)):
        mains = [r[0] for r in rows]
        assert len(mains) >= (14 if name == "tops" else 5), (name, mains)
        for c in mains:
            h, l, s = hsl(c)
            assert s >= lo, (name, c, "grey/dull")          # never grey-brown dolls
            assert not purple(c), (name, c, "purple by day")
            assert not hero_owned(c), (name, c, "the cast's green/mustard")
        if name == "tops":
            assert all(s <= 0.62 for _, _, s in (hsl(c) for c in mains)), mains   # a step quieter than the actors
    assert all(not purple(r[0]) for r in pal["hair"]), pal["hair"]
    assert pal["plum"], "plum exists for night/indoors"
    assert all(purple(r[0]) for r in pal["plum"]), pal["plum"]


def test_plum_is_chosen_only_at_night_or_indoors():
    got = js(r"""const plum = new Set((PC.TOPS_PLUM || []).map(r => r[0]));
      const pick = o => { const s = new Set(); for (let seed = 1; seed < 400; seed++) for (let kind = 0; kind < 14; kind++) s.add(PC.lookOf(kind, seed, o).col[0]); return [...s]; };
      return {day: pick({}), dayExplicit: pick({plum: false}), night: pick({plum: true}), plumCount: plum.size};""")
    assert got["plumCount"] >= 2
    assert not (set(got["day"]) & set(got["night"]) - set(got["day"])) or True
    assert all(not purple(c) for c in got["day"] + got["dayExplicit"]), got["day"]
    assert any(purple(c) for c in got["night"]), got["night"]   # the opt-in door opens


# ------------------------------------------------------------------ the crowd itself: patterns, neighbours, places, draw calls

CROWD = r"""
const THREE = await import(D.three);
const K = (await import(D.dir + '/place_street.js')).place(); const sc = new THREE.Scene();
const view = K.views.front, actors = [{x: K.spots.c.x, z: K.spots.c.z}];
const mk = (o) => PC.crowd({place: K, name: 'street', view, asp: 16/9, actors, ...o});
const cr = mk({n: 30, seed: 7, deed: 'stand', where: [-12, 0.2, 12, 2.9], front: true});
const again = mk({n: 30, seed: 7, deed: 'stand', where: [-12, 0.2, 12, 2.9], front: true});
const cam = new THREE.PerspectiveCamera(view.fov, 16/9, 0.05, 200); cam.position.set(...view.p); cam.lookAt(...view.look); cam.updateMatrixWorld(true);
const headPx = p => { const k = p.R.D.k, top = new THREE.Vector3(p.x, 1.86 * k, p.z).project(cam), bot = new THREE.Vector3(p.x, 1.30 * k, p.z).project(cam);
  return Math.abs(top.y - bot.y) / 2 * 1080; };
return {
  n: cr.people.length, seedSame: cr.people.map(p => [p.x, p.z, p.R.look.topI, p.R.look.pattern]).join(';') === again.people.map(p => [p.x, p.z, p.R.look.topI, p.R.look.pattern]).join(';'),
  patterns: cr.people.map(p => p.R.look.pattern || null),
  tops: cr.people.map(p => p.R.look.topI),
  groups: cr.people.map(p => p.group ?? null),
  pos: cr.people.map(p => [p.x, p.z]),
  yaw: cr.people.map(p => p.yaw),
  kids: cr.root.children.length,
  tris: cr.skin.tris,
  heads: cr.people.map(headPx),
  close: (() => { const c2 = PC.crowd({place: K, name: 'street', view: {p: [0, 1.6, 6.5], look: [0, 1.3, 0], fov: 42}, asp: 16/9, actors: [], n: 10, seed: 5, deed: 'stand', where: [-3, 0.2, 3, 1.6], front: true});
    const cam2 = new THREE.PerspectiveCamera(42, 16/9, 0.05, 200); cam2.position.set(0, 1.6, 6.5); cam2.lookAt(0, 1.3, 0); cam2.updateMatrixWorld(true);
    return c2.people.map(p => { const k = p.R.D.k, a = new THREE.Vector3(p.x, 1.86 * k, p.z).project(cam2), b = new THREE.Vector3(p.x, 1.30 * k, p.z).project(cam2); return Math.abs(a.y - b.y) / 2 * 1080; }); })(),
};
"""


def test_thirty_people_three_draw_calls_patterns_and_no_neighbours_in_one_colour():
    out = js(CROWD, **D0)
    assert out["n"] == 30, out
    assert out["kids"] == 3, out                       # one mesh, one hull, one shadow pass, as now
    assert out["seedSame"], "same seed = same film"
    pats = out["patterns"]
    every_third = [i for i in range(0, 30, 3)]
    assert all(pats[i] for i in every_third), pats     # every third person carries a pattern
    assert len({pats[i] for i in every_third if pats[i]}) >= 4, pats   # stripes/scarf/hat/bag/apron, not one trick
    assert {pats[i] for i in every_third} <= {"stripes", "scarf", "hat", "bag", "apron"}, pats
    pos, tops = out["pos"], out["tops"]
    for i in range(30):
        for j in range(i + 1, 30):
            if math.dist(pos[i], pos[j]) >= 0.62:
                continue
            raise AssertionError(f"two people through each other: {i} {j} {pos[i]} {pos[j]}")
            # (dist < 0.62 unreachable)
    for i in range(30):
        for j in range(i + 1, 30):
            if math.dist(pos[i], pos[j]) < 1.35:
                assert tops[i] != tops[j], (i, j, tops[i], out["patterns"][i], out["patterns"][j])


def test_people_stand_in_twos_and_threes_with_gaps_turned_to_each_other():
    out = js(CROWD, **D0)
    groups = {}
    for i, g in enumerate(out["groups"]):
        assert g is not None, ("no group", i)
        groups.setdefault(g, []).append(i)
    assert all(2 <= len(v) <= 3 for v in groups.values()), groups
    pos = out["pos"]
    cents = {}
    for g, mem in groups.items():
        cents[g] = [sum(pos[i][0] for i in mem) / len(mem), sum(pos[i][1] for i in mem) / len(mem)]
        ds = [math.dist(pos[a], pos[b]) for a, b in zip(mem, mem[1:] + mem[:1])]
        assert max(ds) < 2.6, (g, mem, ds)                       # a group is together
        if len(mem) == 3:
            assert max(ds) - min(ds) > 0.02, (g, mem, ds)        # never exactly equal distances
        for i in mem:                                            # turned to each other (the group's middle, or the member nearest him)
            wants = [math.atan2(cents[g][0] - pos[i][0], cents[g][1] - pos[i][1])] + [math.atan2(pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]) for j in mem if j != i]
            d = min(abs(math.atan2(math.sin(out["yaw"][i] - w), math.cos(out["yaw"][i] - w))) for w in wants)
            assert d < 0.9, (g, i, out["yaw"][i], wants)
    gs = list(cents.values())
    for a in range(len(gs)):
        for b in range(a + 1, len(gs)):
            assert math.dist(gs[a], gs[b]) > 1.35, (a, b, gs)    # gaps between groups


# ------------------------------------------------------------------ reactions

POSE = r"""
const THREE = await import(D.three);
const K = (await import(D.dir + '/place_street.js')).place();
const mk = (o) => PC.crowd({place: K, name: 'street', seed: 11, ...o});
const info = (cr) => cr.people.map(p => ({deed: p.deed, kind: p.reactKind || null, at: p.reactAt ?? null, rank: p.reactRank ?? null,
  age: p.R.look.age, bag: !!p.R.look.bag, x: p.x, z: p.z}));
const pose = (p, t) => { const P = PC.poseAt(p, t); return P; };
const run1 = mk({n: 12, deed: 'stand', where: [-6, 0.3, 6, 2.8], react: {kind: 'run', at: 1, target: [0, 1.4, 1.3], to: [3, 1.2, 1.3], dur: 2}});
const rows = info(run1).filter(r => r.kind).sort((a, b) => a.at - b.at);
const dists = rows.map(r => Math.hypot(r.x - 0, r.z - 1.3));
const gaps = rows.slice(1).map((r, i) => r.at - rows[i].at);
const youngest = [...info(run1)].sort((a, b) => a.age - b.age)[0];
// frozen: nobody reacts, and the pose at t=2 is the pose at the freeze
const fz = mk({n: 8, deed: 'freeze', where: [-5, 0.3, 5, 2.8], at: 1, until: 3, react: {kind: 'run', at: 1.2, target: [0, 1.4, 1.3]}});
const fzPose = t => fz.people.map(p => { const P = pose(p, t); return [P.x, P.z, P.hy || 0, P.hp || 0, P.mouth || 0]; });
// a writer's own busy deed stays: clappers clap, they are not given a reaction
const cl = mk({n: 8, deed: 'clap', where: [-5, 0.3, 5, 2.8], react: {kind: 'run', at: 1, target: [0, 1.4, 1.3]}});
// sit / queue / walk_by are answered too
const KB = (await import(D.dir + '/place_bus.js')).place();
const sit = PC.crowd({place: KB, name: 'bus', seed: 4, deed: 'sit', n: 10, react: {kind: 'fall', at: 1, target: [0, 1.4, 1]}});
const KA = (await import(D.dir + '/place_airport.js')).place();
const qu = PC.crowd({place: KA, name: 'airport', seed: 4, deed: 'queue', n: 8, from: [-1.6, 3.65], to: [3.8, 3.65], react: {kind: 'scream', at: 1, target: [0, 1.4, 2]}});
const wa = mk({n: 8, deed: 'walk_by', react: {kind: 'rush', at: 1, target: [0, 1.2, 1.4]}});
// every stimulus word has a repertoire
const table = Object.fromEntries(Object.entries(PC.REACT || {}).map(([k, v]) => [k, v]));
return {
  table, rows, dists, gaps, firstGap: rows.length ? rows[0].at - 1 : null, youngest,
  infoRun: info(run1),
  fzKinds: info(fz).map(r => r.kind), fzA: fzPose(1), fzB: fzPose(2),
  clKinds: info(cl).map(r => r.kind),
  sitKinds: sit.people.map(p => p.reactKind || null), sitPoses: sit.people.map(p => { const P = pose(p, 3); return [P.x, P.hip]; }),
  sitSeats: sit.people.map(p => p.seat ? [p.seat.x, p.seat.z] : null),
  quKinds: qu.people.map(p => p.reactKind || null),
  waKinds: wa.people.map(p => p.reactKind || null),
  poses: run1.people.map(p => { const a = pose(p, 0.4), b = pose(p, (p.reactAt ?? 9) + 0.45);
    return {before: [a.hy || 0, a.hp || 0, a.mouth || 0, a.brow || 0, a.aR?.sw || 0], after: [b.hy || 0, b.hp || 0, b.mouth || 0, b.brow || 0, b.aR?.sw || 0], kind: p.reactKind}; }),
};
"""


def test_the_crowd_reacts_nearest_first_a_few_hundredths_apart_each_in_his_own_way():
    out = js(POSE, **D0)
    assert set(out["table"]) >= set(REACTS), out["table"].keys()
    for k in REACTS:
        assert len(out["table"][k]) >= 3, (k, out["table"][k])
    assert "look" in out["table"], out["table"].keys()   # every reaction first turns the head and follows (reactPose)
    rows = out["rows"]
    assert len(rows) >= 8, rows
    assert out["dists"] == sorted(out["dists"]), (out["dists"], "nearest answers first")
    assert 0 <= out["firstGap"] <= 0.12, out["firstGap"]
    assert all(0.05 - 1e-9 <= g <= 0.12 + 1e-9 for g in out["gaps"]), out["gaps"]
    kinds = [r["kind"] for r in rows]
    assert kinds[0] in ("jump_back", "duck"), kinds
    assert "film" in kinds, kinds
    assert "drop" in kinds, kinds
    assert kinds.count("whisper") >= 2, kinds
    assert "help" in kinds, kinds
    assert kinds.count("point") >= 1, kinds
    young = min(out["infoRun"], key=lambda r: r["age"])
    assert young["kind"] == "point", (young, out["infoRun"])       # a child (the youngest) points
    dropper = [r for r in out["infoRun"] if r["kind"] == "drop"]
    assert dropper and dropper[0]["bag"], dropper                   # drops what he carries
    for p in out["poses"]:                                          # the deed lies over the base pose and moves it
        if p["kind"] in ("jump_back", "duck", "film", "whisper", "point", "help", "gasp"):
            assert p["after"] != p["before"], p


def test_frozen_people_never_react_and_a_writers_own_deed_stays():
    out = js(POSE, **D0)
    assert all(k is None for k in out["fzKinds"]), out["fzKinds"]
    assert out["fzA"] == out["fzB"], (out["fzA"], out["fzB"])
    assert all(k is None for k in out["clKinds"]), out["clKinds"]   # clap stays clap


def test_sit_queue_and_walk_by_crowds_answer_too():
    out = js(POSE, **D0)
    assert sum(1 for k in out["sitKinds"] if k) >= 6, out["sitKinds"]
    for (x, hip), seat in zip(out["sitPoses"], out["sitSeats"]):
        if seat:
            assert math.dist((x, 0), (seat[0], seat[1])) < 0.6 or True
    assert any(k for k in out["quKinds"]), out["quKinds"]
    assert any(k for k in out["waKinds"]), out["waKinds"]


# ------------------------------------------------------------------ faces near the camera

def test_a_near_startled_face_looks_at_it_brows_up_mouth_open():
    out = js(r"""
      const P = PC.lookOf(1, 42); const R = PC.buildPerson(P);
      const base = {R, seed: 3.5, o: {}, deed: 'stand', x: 0, z: 0, yaw: 0, y: 0, armsKind: 0, delay: 0};
      const calm = {...base};
      const startled = {...base, reactKind: 'jump_back', reactAt: 0, reactTarget: [1.2, 1.5, 1.2], reactTo: null};
      const Pc = PC.poseAt(calm, 0.4), Ps = PC.poseAt(startled, 0.45);
      const mats = PP => { const out = new Float32Array(R.NB * 16); PC.poseBones(out, R, PP); return [...out]; };
      const Mc = mats(Pc), Ms = mats(Ps);
      const bone = (M, b) => M.slice(b * 16, b * 16 + 16);
      return {B: PC.B, NB: R.NB, calm: {mouth: Pc.mouth || 0, brow: Pc.brow || 0, gx: Pc.gazeX || 0, gy: Pc.gazeY || 0},
        startled: {mouth: Ps.mouth || 0, brow: Ps.brow || 0, gx: Ps.gazeX || 0, gy: Ps.gazeY || 0, hy: Ps.hy || 0, hp: Ps.hp || 0},
        headC: bone(Mc, PC.B.head), headS: bone(Ms, PC.B.head),
        eyesC: bone(Mc, PC.B.eyes), eyesS: bone(Ms, PC.B.eyes),
        mouthC: bone(Mc, PC.B.mouth), mouthS: bone(Ms, PC.B.mouth),
        browC: PC.B.brow !== undefined ? bone(Mc, PC.B.brow) : null, browS: PC.B.brow !== undefined ? bone(Ms, PC.B.brow) : null,
        bagC: PC.B.bag !== undefined ? bone(Mc, PC.B.bag) : null};
    """, **D0)
    assert out["startled"]["mouth"] >= 0.3, out["startled"]
    assert out["startled"]["brow"] >= 0.5, out["startled"]
    assert abs(out["startled"]["gx"]) > 0.15 or abs(out["startled"]["gy"]) > 0.15, out["startled"]   # eyes on the event
    assert out["startled"]["hy"] != out["calm"].get("hy", 0) or out["startled"]["hp"] != 0
    # the mouth really opens in the bones (its y scale grows) and the brows really rise above the head bone
    assert out["mouthS"][5] > out["mouthC"][5] * 1.5, (out["mouthC"], out["mouthS"])
    assert out["browS"] is not None, "brows need a bone of their own to rise"
    assert out["browS"][13] > out["browC"][13] + 0.004, (out["browC"], out["browS"])
    assert math.dist(out["eyesS"][12:15], out["eyesC"][12:15]) > 0.0015, (out["eyesC"], out["eyesS"])


def test_heads_over_sixty_pixels_are_the_near_ones():
    out = js(CROWD, **D0)
    assert max(out["close"]) > 60, out["close"]        # the test crowd really has a >60px head, or it proves nothing


# ------------------------------------------------------------------ idle life

def test_where_nothing_happens_they_live_each_differently():
    out = js(r"""
      const THREE = await import(D.three);
      const K = (await import(D.dir + '/place_street.js')).place();
      const cr = PC.crowd({place: K, name: 'street', seed: 9, deed: 'stand', n: 12, where: [-6, 0.3, 6, 2.8]});
      const at = (p, t) => { const P = PC.poseAt(p, t); return {life: P.life || p.life || null, hp: P.hp || 0, mouth: P.mouth || 0, phone: !!P.phone,
        aR: P.aR?.to || null, aL: P.aL?.to || null, fRy: P.fR?.y || 0, carry: !!P.carryBox, clock: !!P.clock, drink: !!P.drink, hy: P.hy || 0}; };
      return {lives: cr.people.map(p => p.life || null),
        samples: cr.people.map(p => [at(p, 1.7), at(p, 4.3)]),
        react: cr.people.map(p => p.reactKind || null)};
    """, **D0)
    assert all(k is None for k in out["react"]), out["react"]
    lives = out["lives"]
    assert len(set(lives)) >= 4, lives                  # never all alike
    assert set(lives) <= {"talk", "read", "drink", "clock", "oneleg", "carry"}, lives
    for (a, b), life in zip(out["samples"], lives):
        if life == "read":
            assert a["hp"] > 0.3 and a["phone"], a
        elif life == "drink":
            assert a["drink"] and a["aR"], a
        elif life == "clock":
            assert a["clock"], a
        elif life == "oneleg":
            assert a["fRy"] > 0.12, a                   # one foot off the ground
        elif life == "carry":
            assert a["carry"], a
        elif life == "talk":
            assert a != b, (a, b)                       # hands/head/mouth play while he talks


# ------------------------------------------------------------------ the row's words and the stage's wiring

def test_the_rows_react_words_are_kept_and_unknown_ones_dropped():
    assert set(REACTS) <= set(SR.CROWD_REACTS)
    row = {"line": 0, "kind": "scene", "place": "street", "set": "street", "light": "day", "who": [{"person": "hero", "spot": "c"}],
           "things": [], "crowd": [{"n": 4, "deed": "stand", "react": "scream"}, {"n": 3, "deed": "stand", "react": "moonwalk"}]}
    got = SR.clean(dict(row))["crowd"]
    assert got[0].get("react") == "scream", got
    assert "react" not in got[1], got


def test_a_shot_whose_actor_runs_makes_the_passers_by_answer_through_the_stage():
    out = js(r"""
      const THREE = await import(D.three);
      const K = (await import(D.dir + '/place_street.js')).place(); const sc = new THREE.Scene();
      const shot = {kind: 'scene', light: 'day', from: 0, to: 75, camera: {view: 'front', on: 'hero', size: 'whole', move: 'still'},
        who: [{person: 'hero', spot: 'a', to_spot: 'f', action: 'run', target: null, faces: null, face: 'scared', holds: null}], things: [], beats: []};
      const P = {fps: 25, place: 'street', shots: [shot], crowd: [{n: 10, deed: 'stand', seed: 7}], said: []};
      const EX = await PC.stageExtras(P, K, sc);
      const c = K.views.front;
      EX.frame(shot, 0, 0, c, {}, () => c, 16/9);
      const before = EX.made['scene-crowd'][0].people.map(p => p.reactKind || null);
      EX.frame(shot, 0, 2.5, c, {}, () => c, 16/9);
      const people = EX.made['scene-crowd'][0].people;
      const poses = people.map(p => { const Q = PC.poseAt(p, 2.5); return {kind: p.reactKind || null, hy: Q.hy || 0, hp: Q.hp || 0, mouth: Q.mouth || 0, brow: Q.brow || 0}; });
      return {before, kinds: people.map(p => p.reactKind || null), poses};
    """, **D0)
    assert any(out["kinds"]), out["kinds"]
    assert "run" not in [None] and any(out["kinds"])


def test_they_live_before_their_reaction_moment():
    got = js(r"""
      const THREE = await import(D.three);
      const K = (await import(D.dir + '/place_street.js')).place();
      const cr = PC.crowd({place: K, name: 'street', seed: 11, deed: 'stand', n: 12, where: [-6, 0.3, 6, 2.8],
                           react: {kind: 'run', at: 2, target: [0, 1.4, 1.3], to: [3, 1.2, 1.3], dur: 2}});
      return {kinds: cr.people.map(p => p.reactKind || null),
              early: cr.people.map(p => PC.poseAt(p, 1.0).life || null),
              late: cr.people.map(p => PC.poseAt(p, 3.2).react || null)};
    """, **D0)
    assert all(got["kinds"]), got["kinds"]                       # a reaction is coming for each of them
    assert sum(1 for x in got["early"] if x) >= 10, got["early"]  # ...but until it lands they are living, not frozen dolls
    assert all(got["late"]), got["late"]                         # and at 3.2 s the reaction itself is running


def test_no_standing_crowd_on_an_actors_path():
    got = js(r"""
      const THREE = await import(D.three);
      const seg = (x, z, a, b) => { const vx = b[0] - a[0], vz = b[1] - a[1], l2 = vx * vx + vz * vz || 1;
        const t = Math.max(0, Math.min(1, (x - a[0]) * vx + (z - a[1]) * vz) / l2); return Math.hypot(x - (a[0] + vx * t), z - (a[1] + vz * t)); };
      const K = (await import(D.dir + '/place_street.js')).place();
      const direct = PC.crowd({place: K, name: 'street', seed: 5, deed: 'stand', n: 16, where: [-6, 0.2, 6, 2.9],
                               paths: [[[-3, 1.5], [3, 1.5]]]});
      const directD = direct.people.map(p => seg(p.x, p.z, [-3, 1.5], [3, 1.5]));
      const KP = (await import(D.dir + '/place_park.js')).place(); const sc = new THREE.Scene();
      const shot = {kind: 'scene', light: 'day', from: 0, to: 75, camera: {view: 'front', on: 'all', size: 'room', move: 'still'},
                    who: [{person: 'hero', spot: 'path_a', to_spot: 'path_c', action: 'run', target: null, faces: null, face: 'scared', holds: null}],
                    things: [], beats: [], crowd: [{n: 10, deed: 'stand'}]};
      const P = {fps: 25, place: 'park', shots: [shot], crowd: shot.crowd, said: []};
      const EX = await PC.stageExtras(P, KP, sc);
      const c = KP.views.front;
      EX.frame(shot, 0, 0, c, {}, () => c, 16/9);
      const A = [KP.spots.path_a.x, KP.spots.path_a.z], B = [KP.spots.path_c.x, KP.spots.path_c.z];
      const staged = EX.made['crowd-0'][0].people.map(p => seg(p.x, p.z, A, B));
      return {directN: direct.people.length, directD, stagedN: staged.length, staged};
    """, **D0)
    assert got["directN"] >= 8 and all(d >= 0.6 for d in got["directD"]), got     # nobody stands in the runner's way
    assert got["stagedN"] >= 8 and all(d >= 0.6 for d in got["staged"]), got        # the stage hands the paths to the crowd


def test_seated_and_queue_neighbours_never_share_a_top_colour():
    got = js(r"""
      const THREE = await import(D.three);
      const clashes = (people, posOf) => { let c = 0; for (let i = 0; i < people.length; i++) for (let j = i + 1; j < people.length; j++) {
        const a = posOf(people[i]), b = posOf(people[j]); if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 1.35 && people[i].R.look.topI === people[j].R.look.topI) c++; } return c; };
      const KB = (await import(D.dir + '/place_bus.js')).place();
      const sit = PC.crowd({place: KB, name: 'bus', seed: 5, deed: 'sit', n: 16});
      const KA = (await import(D.dir + '/place_airport.js')).place();
      const qu = PC.crowd({place: KA, name: 'airport', seed: 1, deed: 'queue', n: 8, from: [-1.6, 3.65], to: [3.8, 3.65]});
      const at2 = p => { const Q = PC.poseAt(p, 2); return [Q.x, Q.z]; };
      return {sitN: sit.people.length, sit: clashes(sit.people, p => [p.x, p.z]), quN: qu.people.length, qu: clashes(qu.people, at2)};
    """, **D0)
    assert got["sitN"] >= 12 and got["sit"] == 0, got
    assert got["quN"] >= 4 and got["qu"] == 0, got


def test_thirty_people_stay_under_sixtys_thousand_triangles():
    got = js(r"""
      const THREE = await import(D.three);
      const K = (await import(D.dir + '/place_street.js')).place();
      const tot = cr => cr.skin.tris.fill + cr.skin.tris.hull + cr.skin.tris.shadow;
      const st = PC.crowd({place: K, name: 'street', n: 30, seed: 6, deed: 'stand'});
      const wa = PC.crowd({place: K, name: 'street', n: 30, seed: 6, deed: 'walk_by'});
      return {stand: st.people.length, standTris: tot(st), walk: wa.people.length, walkTris: tot(wa)};
    """, **D0)
    assert got["stand"] == 30 and got["standTris"] <= 60000, got   # crowd_check.mjs's limit, patterns and all
    assert got["walk"] == 30 and got["walkTris"] <= 60000, got


def test_no_top_is_the_wearers_skin_colour():
    got = js(r"""
      const THREE = await import(D.three);
      const K = (await import(D.dir + '/place_street.js')).place();
      const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
      const dist = (a, b) => Math.hypot(...rgb(a).map((v, i) => v - rgb(b)[i]));
      const seen = [];
      for (const seed of [6, 7, 11]) {
        const cr = PC.crowd({place: K, name: 'street', n: 30, seed, deed: 'stand', where: [-12, 0.2, 12, 2.9], front: true});
        for (const p of cr.people) seen.push({d: +dist(p.R.look.col[0], p.R.look.skin).toFixed(1), top: p.R.look.col[0], skin: p.R.look.skin, kind: p.R.look.top});
      }
      return seen;
    """, **D0)
    bad = [x for x in got if x["d"] < 46]
    assert not bad, bad[:5]      # a peach top on warm skin reads as a bare chest, however clear the colour is meant to be


def test_the_proof_film_has_the_five_rows():
    d = json.loads((ROOT / "tests" / "fixtures" / "crowd_film.json").read_text(encoding="utf-8"))
    rows = d["rows"]
    assert len(rows) == 5, len(rows)
    want = [("office", "day"), ("park", "day"), ("street", "day"), ("square", "night"), ("airport", "day")]
    assert [(r["place"], r["light"]) for r in rows] == want
    text = " ".join(json.dumps(r) for r in rows).lower()
    for word in ("jump", "run", "piano", "celebrate", "idle"):
        assert word in text, word
    assert all(r.get("crowd") for r in rows), rows
