"""CROWD LAW (27 Dec 2026, revised): a crowd figure (simple, blocky, no ink line, made for far away) is never nearer to the camera
than the nearest figure of the cast in the picture (depth along the line of sight, at the shot's first, middle and last camera) and
never taller in the picture than CROWD_CAST_FACTOR = 1.0 times the tallest cast figure in it, his full height counted, soles to the
top of the head, even where an edge cuts him. In a picture without a figure of the cast: at most CROWD_NO_CAST_TALLEST = 0.55. Never
over CROWD_ABSOLUTE_TALLEST = 0.85. Too near or too tall: moved back along the camera's line of sight to the nearest free ground spot
within 6 m, else left out of that shot; one on a seat is never moved. The decision is once per shot; paper.js names moved/out by
shot. Node runs the stage's own sums."""
import json, math, pathlib, re, shutil, subprocess

import pytest

from whatifs import comicwrite as CW, stagerows as SR, stagewrite as ST

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
STUB = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
        "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")


def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = (STUB + f"const S=await import({json.dumps((S / 'shot.js').as_uri())}); const PC=await import({json.dumps((S / 'people_crowd.js').as_uri())});"
            f" const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=600, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


D0 = {"dir": str(S), "three": (S / "node_modules" / "three" / "build" / "three.module.js").as_uri()}

SNAP = r"""
const snapOf = (cr, cams) => cr.people.map((p, j) => { const was = p.hidden; p.hidden = false; const Q = PC.poseAt(p, 0);
  const J = PC.poseBones(cr.skin.mats[j], p.R, Q); const lo = Math.min(Q.fL?.y ?? 0, Q.fR?.y ?? 0);
  const m = {x: Q.x, z: Q.z, k: p.R.D.k, y: lo, h: J.head.y + 0.16 * p.R.D.k - lo}; p.hidden = was;
  return {...m, hidden: !!was, seat: p.seat ? {x: p.seat.x, z: p.seat.z} : null, shares: cams.map(c => S.crowdShare(c, m, 16/9)), depths: cams.map(c => S.crowdDepth(c, m))}; });
const shareOf = v => v === null ? Infinity : v;
"""

# ------------------------------------------------------------------ the measure itself (shot.js sums; recomputed here in plain sums)


def plain_share(c, x, z, k=1.0, h=1.82):
    f = [b - a for a, b in zip(c["p"], c["look"])]; n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]
    w = math.hypot(f[0], f[2]) or 1e-9; r = [-f[2] / w, f[0] / w]; u = [-r[1] * f[1], w, r[0] * f[1]]
    t = math.tan(math.radians(c["fov"] / 2))
    ys = []
    for yy in (0.0, h):
        d = [x - c["p"][0], yy - c["p"][1], z - c["p"][2]]; dep = sum(a * b for a, b in zip(d, f))
        ys.append(0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / dep / t / 2)
    return ys[1] - ys[0]


def plain_depth(c, x, z, k=1.0, h=1.82, y=0.0):
    f = [b - a for a, b in zip(c["p"], c["look"])]; n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]
    return sum(a * b for a, b in zip([x - c["p"][0], y + h / 2 - c["p"][1], z - c["p"][2]], f))


def test_the_share_is_soles_to_crown_even_when_an_edge_cuts_him():
    assert SR.CROWD_CAST_FACTOR == 1.0 and SR.CROWD_NO_CAST_TALLEST == 0.55 and SR.CROWD_ABSOLUTE_TALLEST == 0.85
    assert not hasattr(SR, "CROWD_TALLEST")                       # the old constant is renamed for what the numbers now are
    src = (S / "shot.js").read_text(encoding="utf-8")
    for name, want in (("CROWD_CAST_FACTOR", SR.CROWD_CAST_FACTOR), ("CROWD_NO_CAST_TALLEST", SR.CROWD_NO_CAST_TALLEST), ("CROWD_ABSOLUTE_TALLEST", SR.CROWD_ABSOLUTE_TALLEST)):
        assert float(re.search(rf"{name} = ([0-9.]+)", src).group(1)) == want, name
    cam = {"p": [0, 1.5, 4], "look": [0, 1.4, 0], "fov": 35}
    got = js(r"""
      const c = D.cam;
      const at = (x, z, k=1, h) => S.crowdShare(c, {x, z, k, y: 0, ...(h ? {h} : {})}, 16/9);
      return {near: at(0, 0), far: at(0, -6), cut: at(0, 2.5), behind: at(0, 5), beside: at(8, 0), lens: at(0, 3.95),
              cast: S.CROWD_CAST_FACTOR, noCast: S.CROWD_NO_CAST_TALLEST, absolute: S.CROWD_ABSOLUTE_TALLEST,
              depthNear: S.crowdDepth(c, {x: 0, z: 0, k: 1, y: 0}), depthFar: S.crowdDepth(c, {x: 0, z: -6, k: 1, y: 0})};
    """, cam=cam)
    assert (got["cast"], got["noCast"], got["absolute"]) == (SR.CROWD_CAST_FACTOR, SR.CROWD_NO_CAST_TALLEST, SR.CROWD_ABSOLUTE_TALLEST), got
    assert got["near"] > SR.CROWD_NO_CAST_TALLEST and abs(got["near"] - plain_share(cam, 0, 0)) < 1e-9, got
    assert 0 < got["far"] <= SR.CROWD_NO_CAST_TALLEST and abs(got["far"] - plain_share(cam, 0, -6)) < 1e-9, got
    assert got["cut"] > 1.0 and abs(got["cut"] - plain_share(cam, 0, 2.5)) < 1e-9, got   # past both edges: the full height still counts
    assert abs(got["depthNear"] - plain_depth(cam, 0, 0)) < 1e-9 and abs(got["depthFar"] - plain_depth(cam, 0, -6)) < 1e-9, got
    assert got["depthFar"] > got["depthNear"], got               # along the line of sight, not across the ground
    assert got["behind"] == 0 and got["beside"] == 0 and got["lens"] == float("inf") if got["lens"] is not None else got["lens"] is None, got


# ------------------------------------------------------------------ the street: twelve behind the hero, and three in front of him


def test_a_street_of_twelve_behind_the_hero_keeps_everybody():
    out = js(SNAP + r"""
      const THREE = await import(D.three);
      const shot = {kind:'scene', light:'day', from:0, to:100, camera:{view:'front',on:'hero',size:'whole',move:'still'},
                    who:[{person:'hero',spot:'c',to_spot:null,action:'talk',target:null,faces:'you',face:'calm',holds:null}], things:[], beats:[]};
      const P = {fps:25, place:'street', shots:[shot], crowd:[{n:12, deed:'stand', seed:7}], said:[]};
      async function setup() { const K = (await import(D.dir + '/place_street.js')).place(); const sc = new THREE.Scene();
        return {K, EX: await PC.stageExtras(P, K, sc)}; }
      // from far the crowd is made and nobody stands elsewhere: that ground is where without this law they stand
      let {K, EX} = await setup();
      const far = {p:[0,1.6,16], look:[0,1.3,0], fov:42};
      EX.frame(shot, 0, 0, far, {}, () => far, 16/9);
      const H = K.spots.c, hero = {x: H.x, z: H.z, k: 1, y: 0};
      // the same street from just south of the hero, nearer still at the shot's last moment: every crowd figure is behind him
      const cams = [3.8, 3.5, 3.2].map(d => ({p:[H.x,1.5,H.z+d], look:[H.x,1.35,H.z], fov:42}));
      const before = snapOf(EX.made['scene-crowd'][0], cams);
      const heroShares = cams.map(c => S.crowdShare(c, hero, 16/9)), heroDepths = cams.map(c => S.crowdDepth(c, hero));
      ({EX} = await setup());
      EX.frame(shot, 0, 0, cams[0], {}, u => cams[u === 0 ? 0 : u === 1 ? 1 : 2], 16/9);
      const cr = EX.made['scene-crowd'][0];
      const atFirst = snapOf(cr, cams);
      EX.frame(shot, 0, 3.9, cams[1], {}, u => cams[u === 0 ? 0 : u === 1 ? 1 : 2], 16/9);
      const atLast = snapOf(cr, cams);
      const pick = m => ({x: m.x, z: m.z, hidden: m.hidden, shares: m.shares, depths: m.depths});
      return {base: before.map(m => ({x: m.x, z: m.z})), before: before.map(pick), heroShares, heroDepths,
              tallClose: JSON.parse(JSON.stringify(EX.tall)), atFirst: atFirst.map(pick), atLast: atLast.map(pick)};
    """, **D0)
    hs, hd = out["heroShares"], out["heroDepths"]
    tall_in_picture = [m for m in out["before"] if any(s and s > 0.36 for s in m["shares"])]
    assert len(tall_in_picture) >= 3, out["before"]           # the old 0.36 law would have emptied this street
    for m in out["before"]:
        for s, d, hsh, hdep in zip(m["shares"], m["depths"], hs, hd):
            if s:
                assert d >= hdep - 1e-9 and s <= SR.CROWD_CAST_FACTOR * hsh + 1e-9 and s <= SR.CROWD_ABSOLUTE_TALLEST + 1e-9, (m, hs, hd)
    assert out["tallClose"] == {"0": {"moved": 0, "out": 0}}, out["tallClose"]   # all twelve stay
    assert [(m["x"], m["z"]) for m in out["atFirst"]] == [(m["x"], m["z"]) for m in out["base"]]   # the same ground as without this law
    assert [m["shares"] for m in out["atFirst"]] == [m["shares"] for m in out["before"]]           # the same picture
    assert all(not m["hidden"] for m in out["atFirst"]), out["atFirst"]
    assert out["atFirst"] == out["atLast"]                    # one decision for the whole shot: first frame and last agree
    paper = (S / "paper.js").read_text(encoding="utf-8")
    assert "crowd_tall shot" in paper and "crowd_moved" in paper and "crowd_out" in paper   # the runner's report names both counts by shot


def test_three_between_the_camera_and_the_hero_are_moved_or_left_out():
    out = js(SNAP + r"""
      const THREE = await import(D.three);
      const shot = {kind:'scene', light:'day', from:0, to:100, camera:{view:'front',on:'hero',size:'whole',move:'still'},
                    who:[{person:'hero',spot:'c',to_spot:null,action:'talk',target:null,faces:'you',face:'calm',holds:null}], things:[], beats:[]};
      const P = {fps:25, place:'street', shots:[shot], crowd:[{n:3, deed:'stand', seed:23}], said:[]};      // seed 23 (27 Dec 2026): with grouped spots (people_crowd.js) this seed's three stand in the cone between the north camera and the hero
      async function setup() { const K = (await import(D.dir + '/place_street.js')).place(); const sc = new THREE.Scene();
        return {K, EX: await PC.stageExtras(P, K, sc)}; }
      let {K, EX} = await setup();
      const far = {p:[0,1.6,16], look:[0,1.3,0], fov:42};
      EX.frame(shot, 0, 0, far, {}, () => far, 16/9);
      const H = K.spots.c, hero = {x: H.x, z: H.z, k: 1, y: 0};
      const cams = [3.8, 3.5, 3.2].map(d => ({p:[H.x,1.5,H.z-d], look:[H.x,1.35,H.z], fov:42}));   // north of the hero, looking south at him
      const before = snapOf(EX.made['scene-crowd'][0], cams);
      const heroShares = cams.map(c => S.crowdShare(c, hero, 16/9)), heroDepths = cams.map(c => S.crowdDepth(c, hero));
      ({EX} = await setup());
      EX.frame(shot, 0, 0, cams[0], {}, u => cams[u === 0 ? 0 : u === 1 ? 1 : 2], 16/9);
      const atFirst = snapOf(EX.made['scene-crowd'][0], cams);
      EX.frame(shot, 0, 3.9, cams[1], {}, u => cams[u === 0 ? 0 : u === 1 ? 1 : 2], 16/9);
      const atLast = snapOf(EX.made['scene-crowd'][0], cams);
      const pick = m => ({x: m.x, z: m.z, hidden: m.hidden, shares: m.shares, depths: m.depths});
      return {base: before.map(m => ({x: m.x, z: m.z})), before: before.map(pick), heroShares, heroDepths,
              tall: JSON.parse(JSON.stringify(EX.tall)), atFirst: atFirst.map(pick), atLast: atLast.map(pick)};
    """, **D0)
    hs, hd = out["heroShares"], out["heroDepths"]
    assert len(out["before"]) == 3, out["before"]
    for m in out["before"]:                                   # all three start in the picture, between camera and hero, at every moment
        assert all(s for s in m["shares"]) and all(d < hdep for d, hdep in zip(m["depths"], hd)), (m, hd)
    tall = out["tall"]["0"]
    assert tall["moved"] + tall["out"] == 3, tall             # the law accounts for all three
    for m, b in zip(out["atFirst"], out["base"]):
        moved = math.dist((m["x"], m["z"]), (b["x"], b["z"])) > 0.1
        assert moved or m["hidden"], (m, b)                   # moved back, or left out
        if not m["hidden"]:
            assert all((not s) or (d >= hdep - 1e-9 and s <= SR.CROWD_CAST_FACTOR * hsh + 1e-9 and s <= SR.CROWD_ABSOLUTE_TALLEST + 1e-9)
                       for s, d, hsh, hdep in zip(m["shares"], m["depths"], hs, hd)), m
    assert out["atFirst"] == out["atLast"]                    # one decision for the whole shot


def test_never_over_085_even_behind_a_taller_hero():
    out = js(SNAP + r"""
      const THREE = await import(D.three);
      const shot = {kind:'scene', light:'day', from:0, to:100, camera:{view:'front',on:'hero',size:'whole',move:'still'},
                    who:[{person:'hero',spot:'c',to_spot:null,action:'talk',target:null,faces:'you',face:'calm',holds:null}], things:[], beats:[]};
      const P = {fps:25, place:'street', shots:[shot], crowd:[{n:12, deed:'stand', seed:16}], said:[]};      // seed 16 (27 Dec 2026): with grouped spots this seed's crowd has three over the cap at the close camera, as seed 7 did before
      async function setup() { const K = (await import(D.dir + '/place_street.js')).place(); const sc = new THREE.Scene();
        return {K, EX: await PC.stageExtras(P, K, sc)}; }
      let {K, EX} = await setup();
      const far = {p:[0,1.6,16], look:[0,1.3,0], fov:42};
      EX.frame(shot, 0, 0, far, {}, () => far, 16/9);
      const H = K.spots.c, hero = {x: H.x, z: H.z, k: 1, y: 0};
      const cams = [{p:[H.x,1.5,H.z+2.0], look:[H.x,1.35,H.z], fov:35}];
      const before = snapOf(EX.made['scene-crowd'][0], cams);
      const heroShares = cams.map(c => S.crowdShare(c, hero, 16/9)), heroDepths = cams.map(c => S.crowdDepth(c, hero));
      ({EX} = await setup());
      EX.frame(shot, 0, 0, cams[0], {}, () => cams[0], 16/9);
      const after = snapOf(EX.made['scene-crowd'][0], cams);
      const pick = m => ({x: m.x, z: m.z, hidden: m.hidden, shares: m.shares, depths: m.depths});
      return {before: before.map(pick), after: after.map(pick), heroShares, heroDepths, tall: JSON.parse(JSON.stringify(EX.tall))};
    """, **D0)
    hs, hd = out["heroShares"], out["heroDepths"]
    over = [i for i, m in enumerate(out["before"]) if any(s and s > SR.CROWD_ABSOLUTE_TALLEST for s in m["shares"])]
    assert len(over) >= 3, out["before"]
    assert all((not s) or s < hsh for m in out["before"] for s, hsh in zip(m["shares"], hs)), out["before"]   # the hero is taller than all of them: only the absolute cap binds
    tall = out["tall"]["0"]
    assert tall["moved"] + tall["out"] == len(over), tall
    for i in over:
        b, m = out["before"][i], out["after"][i]
        assert m["hidden"] or math.dist((m["x"], m["z"]), (b["x"], b["z"])) > 0.1, (i, b, m)
    for m in out["after"]:
        if not m["hidden"]:
            assert all(s is None or s <= SR.CROWD_ABSOLUTE_TALLEST + 1e-9 for s in m["shares"]), m


def test_with_no_cast_in_the_picture_none_over_055_and_somebody_is_moved_back():
    out = js(SNAP + r"""
      const THREE = await import(D.three);
      const shot = {kind:'scene', light:'day', from:0, to:100, camera:{view:'front',on:'hero',size:'whole',move:'still'}, who:[], things:[], beats:[]};
      const P = {fps:25, place:'park', shots:[shot], crowd:[{n:12, deed:'stand', seed:3}], said:[]};
      async function setup() { const K = (await import(D.dir + '/place_park.js')).place(); const sc = new THREE.Scene();
        return await PC.stageExtras(P, K, sc); }
      let EX = await setup();
      const far = {p:[0,1.6,18], look:[0,1.2,0], fov:42};
      EX.frame(shot, 0, 0, far, {}, () => far, 16/9);
      const base = snapOf(EX.made['scene-crowd'][0], [far]).map(m => ({x: m.x, z: m.z}));
      const f = base[0];
      const close = {p:[f.x,1.5,f.z+2.6], look:[f.x,1.35,f.z], fov:35};
      const before = snapOf(EX.made['scene-crowd'][0], [close]).map(m => m.shares);
      EX = await setup();
      EX.frame(shot, 0, 0, close, {}, () => close, 16/9);
      return {base, cam: close, before, tall: JSON.parse(JSON.stringify(EX.tall)), people: snapOf(EX.made['scene-crowd'][0], [close])};
    """, **D0)
    tall = out["tall"]["0"]; base, cam, people = out["base"], out["cam"], out["people"]
    assert any(s and s > SR.CROWD_NO_CAST_TALLEST for shares in out["before"] for s in shares), out["before"]   # somebody starts over the no-cast cap
    moved = [i for i, m in enumerate(people) if math.dist((m["x"], m["z"]), (base[i]["x"], base[i]["z"])) > 0.1]
    assert tall["moved"] >= 1 and moved, (tall, moved)
    for i in moved:                                            # back along the line of sight, away from the camera, still on the ground of the park
        m, b = people[i], base[i]
        assert (m["x"] - b["x"]) * (b["x"] - cam["p"][0]) + (m["z"] - b["z"]) * (b["z"] - cam["p"][2]) > 0, (i, b, m)
        assert math.dist((m["x"], m["z"]), (b["x"], b["z"])) <= 6.0 + 1e-9, (i, b, m)
    for m in people:
        if not m["hidden"]:
            assert all((s is None or s <= SR.CROWD_NO_CAST_TALLEST + 1e-9) for s in m["shares"]), m


def test_cast_in_the_shot_but_not_in_the_picture_is_still_no_cast_in_the_picture():
    out = js(SNAP + r"""
      const THREE = await import(D.three);
      const shot = {kind:'scene', light:'day', from:0, to:100, camera:{view:'front',on:'hero',size:'whole',move:'still'},
                    who:[{person:'hero',spot:'c',to_spot:null,action:'talk',target:null,faces:'you',face:'calm',holds:null}], things:[], beats:[]};
      const P = {fps:25, place:'street', shots:[shot], crowd:[{n:12, deed:'stand', seed:7}], said:[]};
      async function setup() { const K = (await import(D.dir + '/place_street.js')).place(); const sc = new THREE.Scene();
        return {K, EX: await PC.stageExtras(P, K, sc)}; }
      let {K, EX} = await setup();
      const far = {p:[0,1.6,16], look:[0,1.3,0], fov:42};
      EX.frame(shot, 0, 0, far, {}, () => far, 16/9);
      const base = snapOf(EX.made['scene-crowd'][0], [far]);
      const f = [...base].sort((a, b) => Math.hypot(b.x - K.spots.c.x, b.z - K.spots.c.z) - Math.hypot(a.x - K.spots.c.x, a.z - K.spots.c.z))[0];      // the figure farthest from the hero (27 Dec 2026: grouped spots put the first elsewhere; the law is the same)
      const close = {p:[f.x,1.5,f.z+2.6], look:[f.x,1.35,f.z], fov:35};
      const heroShare = S.crowdShare(close, {x: K.spots.c.x, z: K.spots.c.z, k: 1, y: 0}, 16/9);
      const before = snapOf(EX.made['scene-crowd'][0], [close]);
      ({EX} = await setup());
      EX.frame(shot, 0, 0, close, {}, () => close, 16/9);
      const after = snapOf(EX.made['scene-crowd'][0], [close]);
      const pick = m => ({x: m.x, z: m.z, hidden: m.hidden, shares: m.shares});
      return {heroShare, before: before.map(pick), after: after.map(pick), tall: JSON.parse(JSON.stringify(EX.tall))};
    """, **D0)
    assert out["heroShare"] == 0, out                         # the hero is in the shot, but not in this picture
    over = [i for i, m in enumerate(out["before"]) if any(s and s > SR.CROWD_NO_CAST_TALLEST for s in m["shares"])]
    assert over, out["before"]
    tall = out["tall"]["0"]
    assert tall["moved"] + tall["out"] == len(over), tall
    for i in over:
        b, m = out["before"][i], out["after"][i]
        assert m["hidden"] or math.dist((m["x"], m["z"]), (b["x"], b["z"])) > 0.1, (i, b, m)
    for m in out["after"]:
        if not m["hidden"]:
            assert all(s is None or s <= SR.CROWD_NO_CAST_TALLEST + 1e-9 for s in m["shares"]), m


def test_a_sitter_is_never_moved_only_left_out_or_kept():
    out = js(SNAP + r"""
      const THREE = await import(D.three);
      async function run(mode) {
        const K = (await import(D.dir + '/place_bus.js')).place(); const sc = new THREE.Scene();
        const shot = {kind:'scene', light:'day', from:0, to:100, camera:{view:'front',on:'hero',size:'whole',move:'still'},
                      who:[{person:'hero',spot:'aisle1',to_spot:null,action:'talk',target:null,faces:'you',face:'calm',holds:null}], things:[], beats:[]};
        const P = {fps:25, place:'bus', shots:[shot], said:[]};
        if (mode === 'life') P.crowd = [{n:12, deed:'sit'}]; else shot.crowd = [{n:12, deed:'sit'}];
        const EX = await PC.stageExtras(P, K, sc);
        const hero = {x: K.spots.aisle1.x, z: K.spots.aisle1.z, k: 1, y: 0};
        const people0 = {hero:{x:K.spots.aisle1.x, z:K.spots.aisle1.z}};
        const pick = S.picks([{cam:{...shot.camera}, people:people0, things:{}, say:[]}], K.views, 16/9)[0];
        const c = S.camera({...shot.camera}, K.views, people0, {}, 16/9, 0, null, pick);
        EX.frame(shot, 0, 0, c, {}, () => c, 16/9);
        const key = mode === 'life' ? 'scene-crowd' : 'crowd-0';
        return {heroShare: S.crowdShare(c, hero, 16/9), heroDepth: S.crowdDepth(c, hero),
                tall: JSON.parse(JSON.stringify(EX.tall)), people: snapOf(EX.made[key][0], [c])};
      }
      return {life: await run('life'), asked: await run('asked')};
    """, **D0)
    for mode in ("life", "asked"):                            # seat sitters follow the same law, asked for or put there by the place
        one, hs, hd = out[mode], out[mode]["heroShare"], out[mode]["heroDepth"]
        def violates(m):
            s, d = m["shares"][0], m["depths"][0]
            return bool(s) and (s > SR.CROWD_ABSOLUTE_TALLEST or s > SR.CROWD_CAST_FACTOR * hs or d < hd)
        bad = [i for i, m in enumerate(one["people"]) if violates(m)]
        tall = one["tall"]["0"]
        assert bad, (mode, one)                               # somebody on a seat does break the law here
        assert tall["moved"] == 0 and tall["out"] == len(bad), (mode, tall, bad)
        for i, m in enumerate(one["people"]):
            assert m["seat"] and math.dist((m["x"], m["z"]), (m["seat"]["x"], m["seat"]["z"])) < 0.05, m   # still on his seat
            if i in bad: assert m["hidden"], (mode, i, m)     # a sitter who breaks the law is left out, never moved
            if not m["hidden"]: assert not violates(m), (mode, i, m)
            if mode == "asked": assert m["hidden"] == violates(m), (i, m)   # asked-for sitters: no other sieve hides them here
        if mode == "asked":
            assert any(not m["hidden"] and m["shares"][0] and m["shares"][0] > 0.36 for m in one["people"]), one["people"]   # behind the hero, a sitter taller than the old 0.36 stays


def test_a_scene_without_a_crowd_is_untouched():
    out = js(r"""
      const THREE = await import(D.three);
      const K = (await import(D.dir + '/place_street.js')).place(); const sc = new THREE.Scene();
      const shot = {kind:'scene', light:'day', from:0, to:100, camera:{view:'front',on:'hero',size:'whole',move:'still'},
                    who:[{person:'hero',spot:'c',to_spot:null,action:'talk',target:null,faces:'you',face:'calm',holds:null}], things:[], beats:[]};
      const EX = await PC.stageExtras({fps:25, place:'street', shots:[shot], said:[]}, K, sc);
      const c = K.views.front;
      EX.frame(shot, 0, 0, c, {}, () => c, 16/9);
      return {made: Object.keys(EX.made), tall: EX.tall};
    """, **D0)
    assert out["made"] == [] and out["tall"] == {}, out


# ------------------------------------------------------------------ the writer's line and the fault before drawing


def _row(size="waist", where="near"):
    lines = [CW.read_line({"say": "hero waits here a while", "who": "hero", "place": "street"})]
    rooms = [{"place": "street", "set": "street"}]
    crowd = {"n": 3, "deed": "stand"}
    if where: crowd["where"] = where
    row = {"line": 0, "word": 0, "kind": "scene", "place": "street", "set": "street", "light": "day",
           "camera": {"view": "front", "on": "hero", "size": size, "move": "still"},
           "who": [{"person": "hero", "spot": SR.spots_of("street")[0], "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}],
           "things": [], "insert": None, "beats": [], "wants": "x", "sound": "", "crowd": [crowd]}
    return ST.norm(row, lines, rooms, {"hero", "nina"}), lines, rooms


def test_the_writer_is_told_that_a_crowd_is_always_behind_the_cast():
    assert SR.CROWD_LINE in ST.shots_system({"hero"})
    assert "named figures of the cast" in SR.CROWD_LINE and "a crowd is always behind them" in SR.CROWD_LINE


def test_a_near_crowd_in_a_close_or_waist_shot_is_a_fault():
    sentence = "a crowd placed near the camera in a waist shot: people near the camera are named figures of the cast, a crowd is always behind them"
    r, lines, rooms = _row("waist")
    assert r["crowd"] == [{"n": 3, "deed": "stand", "where": "near"}]          # clean keeps the placement, so the fault can see it
    assert ST.row_faults(r, lines, {"hero", "nina"}, rooms) == [sentence]
    for size in ("close", "face"):
        r, lines, rooms = _row(size)
        assert any("a crowd placed near the camera" in f and "figures of the cast" in f for f in ST.row_faults(r, lines, {"hero", "nina"}, rooms)), size
    r, lines, rooms = _row("whole")
    assert ST.row_faults(r, lines, {"hero", "nina"}, rooms) == []
    r, lines, rooms = _row("waist", where=None)
    assert ST.row_faults(r, lines, {"hero", "nina"}, rooms) == []              # the same crowd, not placed near: no fault
