"""DRAWN EFFECTS FOR EVERY DEED (27 Dec 2026): whatifs/stage/effects.js. A pool of flat drawn shapes, a pure
function of the film's time and the row's number, brought by code from the row's deeds at their hit moment
(actions.js eventOf), its rain, its things, a crowd's jump_back and the sounds that name an effect. At most
two kinds in one picture, none on a face (shot.js head boxes), none in a row that is read, none in a row
with "own". Off (STAGE_EFFECTS_ON FALSE) draws exactly as before. Sums only, no browser: node runs them."""
import json, math, pathlib, subprocess
import pytest
STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
ROOT = pathlib.Path(__file__).resolve().parents[1]

def js(code):
    head = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    r = subprocess.run(["node", "--input-type=module", "-e", head + code], capture_output=True, text=True, timeout=180, cwd=STAGE)
    assert r.returncode == 0, r.stderr[-1200:]
    return json.loads(r.stdout.strip().splitlines()[-1])

PRE = """
const FX = await import('./effects.js');
const P = (action, over = {}) => ({person: 'hero', action, t0: 0, d: 3, from: [0, 1, 0], to: null, target: null, holds: null, holdPos: null, k: 1, mood: 'calm', ...over});
const base = (over = {}) => ({fps: 25, row: 3, fromF: 0, toF: 75, light: 'day', sound: '', own: null, kind: 'scene', insert: null, wet: false, place: 'kitchen', things: [], who: [P('idle')], crowd: [], steamAt: [], deskAt: null, ...over});
const ev = d => FX.planShot(d).map(e => [e.kind, +(e.t0 || 0).toFixed(2), e.speed ? +e.speed.toFixed(1) : 0]);
const kinds = d => [...new Set(FX.planShot(d).map(e => e.kind))].sort();
"""

def test_each_kind_comes_at_its_deed_and_only_there():
    got = js(PRE + """
const tgt = [0.8, 0.9, 1.0], tbl = [0.5, 0.95, 0.4];
const out = {
  dust_run: ev(base({who: [P('run', {to: [3, 1]})]})),
  dust_jump: ev(base({who: [P('jump')]})).filter(e => e[0] === 'dust'),
  dust_fall: ev(base({who: [P('fall')]})).filter(e => e[0] === 'dust'),
  dust_stop: ev(base({who: [P('stop')]})).filter(e => e[0] === 'dust'),
  dust_stop_short: ev(base({who: [P('stop_short', {target: tgt})]})).filter(e => e[0] === 'dust'),
  dust_idle: ev(base()),
  wet_fall: ev(base({wet: true, who: [P('fall')]})),
  impact_hit: ev(base({who: [P('hit', {target: tgt})]})).filter(e => e[0] === 'impact'),
  impact_stick: ev(base({who: [P('stick', {target: [1, 1.4, 0.2]})]})).filter(e => e[0] === 'impact'),
  impact_push: ev(base({who: [P('push', {target: tgt})]})).filter(e => e[0] === 'impact'),
  impact_put_down: ev(base({who: [P('put_down', {target: tbl})]})).filter(e => e[0] === 'impact'),
  impact_reach: ev(base({who: [P('reach', {target: tgt})]})),
  splash_walk_wet: ev(base({wet: true, who: [P('walk', {to: [2, 1]})]})).filter(e => e[0] === 'splash'),
  splash_walk_dry: ev(base({who: [P('walk', {to: [2, 1]})]})),
  speed_run_fast: ev(base({who: [P('run', {to: [4.5, 1], d: 1.2})]})).filter(e => e[0] === 'speed'),
  speed_walk: ev(base({who: [P('walk', {to: [4.5, 1], d: 3})]})),
  speed_run_slow: ev(base({who: [P('run', {to: [1, 1], d: 3})]})),
  scraps_throw_paper: ev(base({who: [P('throw', {target: tgt, holds: 'note'})]})).filter(e => e[0] === 'scraps'),
  scraps_throw_cup: ev(base({who: [P('throw', {target: tgt, holds: 'cup'})]})),
  scraps_crowd_desk: ev(base({crowd: [{deed: 'jump_back', t0: 1.0}], deskAt: [1, 1, 0.5]})).filter(e => e[0] === 'scraps'),
  scraps_crowd_no_desk: ev(base({crowd: [{deed: 'jump_back', t0: 1.0}]})).filter(e => e[0] === 'scraps'),
  steam_cup_thing: ev(base({things: [{what: 'cup', text: '', at: [0.4, 0.95, 0.4]}]})).filter(e => e[0] === 'steam'),
  steam_kettle_held: ev(base({who: [P('hold', {holds: 'kettle', holdPos: [0.3, 1.1, 0.4]})]})).filter(e => e[0] === 'steam'),
  steam_none: ev(base()).filter(e => e[0] === 'steam'),
  snd_table_bang: ev(base({sound: 'table_bang', things: [{what: 'table', text: '', at: tbl}]})).filter(e => e[0] === 'impact'),
  snd_metal: ev(base({sound: 'metal_clang'})).filter(e => e[0] === 'sparks'),
  snd_tyres: ev(base({sound: 'tyres', things: [{what: 'bus', text: '', at: [3, 0, 4]}]})).filter(e => e[0] === 'sparks'),
  snd_splat: ev(base({sound: 'splat', things: [{what: 'cup', text: '', at: [0.4, 0.95, 0.4]}]})).filter(e => e[0] === 'splash'),
  snd_umbrella_wet: ev(base({sound: 'umbrella_drop', wet: true})).filter(e => e[0] === 'splash' || e[0] === 'dust'),
  snd_umbrella_dry: ev(base({sound: 'umbrella_drop'})).filter(e => e[0] === 'splash' || e[0] === 'dust'),
  read_row: FX.planShot(base({who: [P('hit', {target: tgt})], things: [{what: 'note', text: '11 MINUTES', at: [1, 1, 0]}]})),
  insert_row: FX.planShot(base({kind: 'insert', who: [P('hit', {target: tgt})]})),
  own_row: FX.planShot(base({own: 'stop', who: [P('hit', {target: tgt})]})),
  serious_row: FX.planShot(base({effects: false, who: [P('hit', {target: tgt})]})),
};
console.log(JSON.stringify(out));
""")
    assert any(k == "dust" and t < 0.1 for k, t, _ in got["dust_run"]), got["dust_run"]          # somebody starts to run
    assert len(got["dust_jump"]) == 2 and got["dust_jump"][0][1] < got["dust_jump"][1][1], got["dust_jump"]   # jumps: take-off and lands
    assert len(got["dust_fall"]) == 1 and 0.3 < got["dust_fall"][0][1] < 0.7, got["dust_fall"]    # falls: at the hit (12 f)
    assert len(got["dust_stop"]) == 1 and 0.1 < got["dust_stop"][0][1] < 0.45, got["dust_stop"]  # stops short (the skid)
    assert len(got["dust_stop_short"]) == 1, got["dust_stop_short"]
    assert [k for k, _, _ in got["wet_fall"]] == ["splash"], got["wet_fall"]                      # wet ground raises no dust
    assert got["dust_idle"] == [], got["dust_idle"]                                               # and only there
    for name, lo, hi in (("impact_hit", 0.2, 0.5), ("impact_stick", 0.3, 0.6), ("impact_push", 0.2, 0.5), ("impact_put_down", 0.15, 0.45)):
        assert len(got[name]) == 1 and lo <= got[name][0][1] <= hi, (name, got[name])
    assert got["impact_reach"] == [], got["impact_reach"]                                         # a reach touches nothing
    assert 1 <= len(got["splash_walk_wet"]) <= 8, got["splash_walk_wet"]                          # a step on wet ground
    assert got["splash_walk_dry"] == [], got["splash_walk_dry"]
    assert len(got["speed_run_fast"]) == 1 and got["speed_run_fast"][0][2] > 2.5, got["speed_run_fast"]
    assert all(k != "speed" for k, _, _ in got["speed_walk"]), got["speed_walk"]                  # a walk is under 2.5 m/s
    assert all(k != "speed" for k, _, _ in got["speed_run_slow"]), got["speed_run_slow"]
    assert len(got["scraps_throw_paper"]) == 1, got["scraps_throw_paper"]
    assert all(k != "scraps" for k, _, _ in got["scraps_throw_cup"]), got["scraps_throw_cup"]
    assert len(got["scraps_crowd_desk"]) == 1 and abs(got["scraps_crowd_desk"][0][1] - 1.12) < 0.05, got["scraps_crowd_desk"]
    assert got["scraps_crowd_no_desk"] == [], got["scraps_crowd_no_desk"]
    assert len(got["steam_cup_thing"]) == 1 and got["steam_cup_thing"][0][1] == 0, got["steam_cup_thing"]
    assert len(got["steam_kettle_held"]) == 1, got["steam_kettle_held"]
    assert got["steam_none"] == [], got["steam_none"]
    assert len(got["snd_table_bang"]) == 1, got["snd_table_bang"]
    assert len(got["snd_metal"]) == 1, got["snd_metal"]
    assert len(got["snd_tyres"]) == 1, got["snd_tyres"]
    assert len(got["snd_splat"]) == 1, got["snd_splat"]
    assert [k for k, _, _ in got["snd_umbrella_wet"]] == ["splash"], got["snd_umbrella_wet"]      # wet ground splashes
    assert [k for k, _, _ in got["snd_umbrella_dry"]] == ["dust"], got["snd_umbrella_dry"]        # dry ground puffs
    assert got["serious_row"] == []                                                               # a row that says effects false (a serious moment)
    assert got["read_row"] == [] and got["insert_row"] == [] and got["own_row"] == []             # never where words are read, never in an own row

def test_the_same_second_twice_and_a_part_drawn_alone_give_the_same_picture():
    got = js(PRE + """
const THREE = await import('three');
const descs = [base({row: 1, who: [P('run', {to: [3, 1], target: [1, 0.9, 1]})]}), base({row: 2, fromF: 75, toF: 150, who: [P('hit', {t0: 3, target: [0.8, 0.9, 1]})], things: [{what: 'cup', text: '', at: [0.4, 0.95, 0.4]}]})];
const plans = descs.map(FX.planShot);
const again = FX.planShot(descs[0]);
const cam = {p: [0, 1.4, 5], look: [0.5, 1.1, 0.5], fov: 38};
const snap = pool => { const o = []; pool.root.traverse(m => { o.push([m.isMesh ? 'm' : 'g', m.visible ? 1 : 0, ...m.position.toArray().map(v => +v.toFixed(5)), ...m.scale.toArray().map(v => +v.toFixed(5)), ...m.quaternion.toArray().map(v => +v.toFixed(5))]); }); return JSON.stringify(o); };
const pool = FX.makePool(), pool2 = FX.makePool(), shots = {};
for (const t of [0.15, 0.4, 1.0, 3.4, 3.05, 0.15]) { FX.update(pool, plans.flat(), t, cam, 16 / 9, [], {}); shots[t] = snap(pool); }
FX.update(pool2, plans.flat(), 0.4, cam, 16 / 9, [], {});           // a part of the scene drawn alone, from its first frame on
const meshes = pool.root; let n = 0; pool.root.traverse(m => { if (m.isMesh) n++; });
console.log(JSON.stringify({sameTwice: shots[0.15] === snap(pool), planAgain: JSON.stringify(again) === JSON.stringify(plans[0]), alone: snap(pool2) === shots[0.4], meshes: n, kinds: FX.update(pool, plans.flat(), 0.4, cam, 16 / 9, [], {})}));
""")
    assert got["planAgain"] and got["alone"] and got["sameTwice"], got            # drawn alone (another browser, another part) the picture fits
    assert got["meshes"] <= 60, got["meshes"]                # one pool, made once a scene
    assert len(got["kinds"]) <= 2, got["kinds"]

def test_no_face_is_covered_and_counts_and_sizes_hold():
    got = js(PRE + """
const S = await import('./shot.js');
const cam = {p: [0, 1.4, 5.2], look: [0, 1.2, 0.6], fov: 38};
const head = {x: 0, z: 0.6, k: 1, eye: 1.493}, asp = 16 / 9;
const pool = FX.makePool();
const count = list => list.filter(m => m.visible).length;   // the slot root's own visibility (an inked group's hull mesh keeps its own flag)
const visAt = (events, t) => { FX.update(pool, events, t, cam, asp, [head], {}); return {dust: count(pool.dust), impact: count(pool.impact), splash: count(pool.drops), speed: count(pool.speed), scraps: count(pool.scraps), steam: count(pool.steam)}; };
const onFace = FX.planShot(base({who: [P('hit', {target: [0, 1.6, 0.6]})]}));
const onChest = FX.planShot(base({who: [P('hit', {target: [0, 0.9, 0.6]})]}));
const many = FX.planShot(base({wet: true, who: [P('run', {to: [4, 1], d: 1.2, target: [0, 0.9, 1]}), P('hit', {person: 'nina', from: [1, 1], target: [0.5, 0.9, 1]})], things: [{what: 'cup', text: '', at: [0.4, 0.95, 0.4]}]}));
const face = visAt(onFace, 0.4), chest = visAt(onChest, 0.4), mid = visAt(many, 0.4);
const dust = visAt(FX.planShot(base({who: [P('run', {to: [3, 1]})]})), 0.2);
const box = S.pointBox(cam, [0, 0.9, 0.6], asp, 0.13), headBox = S.headBox(cam, head, asp);
const picked = FX.update(pool, many, 0.4, cam, asp, [head], {});
console.log(JSON.stringify({face, chest, mid, dust, picked, boxH: box ? box[3] - box[2] : 0, chestY: box ? (box[2] + box[3]) / 2 : null, headBox}));
""")
    assert got["face"]["impact"] == 0, got["face"]                       # none on a face (shot.js head boxes)
    assert 5 <= got["chest"]["impact"] <= 7, got["chest"]                # impact: 5 to 7 tapering strokes
    assert 3 <= got["dust"]["dust"] <= 6, got["dust"]                    # dust: 3 to 6 puffs
    assert got["mid"]["speed"] == 0 or 3 <= got["mid"]["speed"] <= 5, got["mid"]
    assert len(got["picked"]) <= 2, got["picked"]                        # at most two kinds in one picture
    assert got["headBox"] and 0.03 <= got["boxH"] <= 0.14, got           # an effect is 3 to 14 % of the picture's height here
    b, h = got["boxH"], got["headBox"]
    assert not h[2] < got["chestY"] < h[3], got                             # (the chest point itself is plainly below the head box)

def test_the_depth_veil_clouds_and_the_switch():
    got = js(PRE + """
const INK = await import('./ink.js');
const K = {kind: 'outside', root: null, views: {front: {p: [0, 1.6, 9], look: [0, 1.4, 0], fov: 42}}};
const THREE = await import('three'); K.root = new THREE.Group();
const bx = new THREE.Mesh(new THREE.BoxGeometry(30, 6, 2), new THREE.MeshBasicMaterial()); bx.position.set(0, 3, -1); K.root.add(bx);
const room = {root: new THREE.Group(), views: K.views};
const pool = FX.makePool(), cam = {p: [0, 1.6, 9], look: [0, 1.4, 0], fov: 42};
const cloudAt = t => { FX.update(pool, [], t, cam, 16 / 9, [], {outdoor: true, sky: '#9fd0f2'}); return pool.clouds.map(m => m.visible ? +m.position.x.toFixed(3) : null); };
const a = cloudAt(2), b = cloudAt(12);
console.log(JSON.stringify({veilOn: INK.U.uVeilOn.value, f0: FX.veilFactor(3, 30), f6: FX.veilFactor(6, 30), fmid: FX.veilFactor(18, 30), ffar: FX.veilFactor(80, 30), farOut: FX.veilFarFor('street', K), farIn: FX.veilFarFor('kitchen', room), farAirport: FX.veilFarFor('airport', K), a, b}));
""")
    assert got["veilOn"] == 0, got                                       # the shader's veil is off unless a frame turns it on
    assert got["f0"] == 0 and got["f6"] == 0 and 0 < got["fmid"] < 0.22 and got["ffar"] == 0.22, got   # 0 % at 6 m, at most 22 %
    assert 12 <= got["farOut"] <= 40 and got["farAirport"] > 6, got     # outdoor sets and the airport hall; a room has none
    assert got["farIn"] == 0, got
    assert all(x is not None for x in got["a"]), got                     # clouds over an outdoor sky
    moved = [round((y - x), 2) for x, y in zip(got["a"], got["b"])]
    assert any(abs(m) > 1 for m in moved), got                           # and they drift (0.02 of the width a second)

def test_off_is_as_before_and_the_cell_defaults_true(setting):
    from whatifs.core import DEFAULTS, S
    assert DEFAULTS["STAGE_EFFECTS_ON"][0] == "TRUE" and S("STAGE_EFFECTS_ON", bool) is True
    from whatifs import comicstage as CG
    rows = [dict({"line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "night", "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                  "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": "run", "target": None, "faces": "you", "face": "calm", "holds": None}],
                  "things": [], "insert": None, "beats": [], "wants": "", "sound": ""})]
    clock = {"words": [{"w": "word", "t0": i * 0.5, "t1": i * 0.5 + 0.5} for i in range(4)], "lines": [{"first": 0, "last": 3, "who": ""}]}
    assert CG.paper(rows, clock, 0)["effects"] == 1
    setting("STAGE_EFFECTS_ON", "FALSE")
    assert CG.paper(rows, clock, 0)["effects"] == 0
    src = (STAGE / "paper.js").read_text(encoding="utf-8")
    assert "P.effects" in src and "FX.makePool" in src and "FX.planShot" in src, "paper.js must gate the pool on the paper's effects flag"
    assert src.count("FX.planShot") == 1, "the plan is made once a shot, never a frame"   # drawn time stays the scene's own

def test_drawing_time_grows_by_almost_nothing():
    got = js(PRE + """
const pool = FX.makePool();
const events = FX.planShot(base({wet: true, who: [P('run', {to: [4, 1], d: 1.2, target: [0, 0.9, 1]}), P('hit', {person: 'nina', from: [1, 1], target: [0.5, 0.9, 1]})], things: [{what: 'cup', text: '', at: [0.4, 0.95, 0.4]}]}));
const cam = {p: [0, 1.4, 5.2], look: [0, 1.2, 0.6], fov: 38};
const t0 = performance.now(); let nk = 0;
for (let i = 0; i < 2000; i++) nk += FX.update(pool, events, (i % 250) / 25, cam, 16 / 9, [], {outdoor: true, sky: '#9fd0f2', far: 30}).length;
console.log(JSON.stringify({ms: performance.now() - t0, kinds: nk}));
""")
    assert got["kinds"] > 0, got
    assert got["ms"] < 600, got        # 2000 pure updates (no render): the per-frame work is a few transforms, not a plan

# ---- drawn again (27 Dec 2026): the burst, the dust and the quiet scene, seen in real pictures ----

def _browser():
    import os, shutil
    exe = os.environ.get("CHROME") or next((p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
        "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe") if os.path.exists(p)), None)
    if not shutil.which("node") or not (STAGE / "node_modules" / "three").is_dir() or not exe:
        pytest.skip("no browser: the drawn pictures are not checked here")
    return exe

def _draw_paper(paper, tmp_path, name, frames, w=960, h=540):
    import os, subprocess
    exe = _browser()
    sheet = tmp_path / f"{name}.json"; sheet.write_text(json.dumps(paper), encoding="utf-8")
    out = tmp_path / name
    r = subprocess.run(["node", "draw.mjs", f"paper={sheet}", f"out={out}", "procs=1", "gl=swift", "limit=600",
                        "at=" + ",".join(str(f) for f in frames), f"w={w}", f"h={h}"],
                       capture_output=True, text=True, timeout=700, cwd=str(STAGE), env=dict(os.environ, CHROME=exe))
    assert r.returncode == 0, (r.stdout + r.stderr)[-1500:]
    return out

def _clock(sec=4.0):
    words, t = [], 0.0
    while t < sec - 1e-9:
        words.append({"w": "word", "t0": round(t, 3), "t1": round(min(t + 0.5, sec), 3)}); t += 0.5
    return {"words": words, "lines": [{"first": 0, "last": len(words) - 1, "who": ""}]}

def test_a_hit_burst_covers_at_least_two_percent_at_its_height(tmp_path):
    """A hit on a person (livingroom, waist shot), drawn frames: one frame after contact the burst changes at least 2 % of the
    picture's pixels, and a few frames later the same frame drawn without effects is pixel-identical (the burst is gone)."""
    import numpy as np
    from PIL import Image
    from whatifs import comicstage as CG
    row = {"line": 0, "word": 0, "kind": "scene", "place": "livingroom", "light": "day",
           "camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
           "who": [{"person": "hero", "spot": "talk_l", "to_spot": None, "action": "hit", "target": "father", "faces": "father", "face": "calm", "holds": None},
                   {"person": "father", "spot": "talk_r", "to_spot": None, "action": "listen", "target": None, "faces": "hero", "face": "calm", "holds": None}],
           "things": [], "insert": None, "beats": [], "wants": "", "sound": ""}
    outs = {}
    for eff in (0, 1):
        p = CG.paper([row], _clock(), 0); p["effects"] = eff
        outs[eff] = _draw_paper(p, tmp_path, f"hit{eff}", [9, 14])
    def diff(f):
        a = np.asarray(Image.open(outs[0] / f"f{f:05d}.jpg").convert("RGB"), int)
        b = np.asarray(Image.open(outs[1] / f"f{f:05d}.jpg").convert("RGB"), int)
        return (np.abs(a - b).sum(axis=2) > 24)
    at_its_height = diff(9)
    rows = np.where(at_its_height.any(axis=1))[0]
    assert len(rows) > 0, "no burst at all one frame after contact"
    band = at_its_height.sum() / float((rows.max() - rows.min() + 1) * at_its_height.shape[1])
    assert at_its_height.mean() >= 0.02 and band >= 0.02, (at_its_height.mean(), band)   # at least 2 % of the picture, in its band too
    assert not diff(14).any(), "four frames on the burst must be gone and the frame exactly as without effects"

def test_dust_is_not_white():
    got = js(PRE + """
const pool = FX.makePool();
const evd = FX.planShot(base({who: [P('run', {to: [3, 1]})]}));
FX.update(pool, evd, 0.2, {p: [0, 1.4, 5.2], look: [0, 1.2, 0.6], fov: 38}, 16 / 9, [], {});
console.log(JSON.stringify({cols: FX.FX_COLS, n: pool.dust.filter(m => m.visible).length}));
""")
    assert got["n"] >= 4, got                                        # 4 to 7 puffs (six are drawn)
    for key in ("dustLight", "dustShade", "dustRim"):
        hx = got["cols"][key]; rgb = [int(hx[i:i + 2], 16) for i in (1, 3, 5)]
        lum = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / 255
        assert max(rgb) <= 215 and lum < 0.82, (key, hx, rgb)      # the ground's own warm colours, never white
    assert got["cols"]["dustLight"].lower() not in ("#ffffff", "#fff", "#fefefe")

def _family():
    """Six places of people who only talk, listen, laugh or stand: rows as the drawer takes them, their lines and an estimated clock (made here: no file outside the repository)."""
    from whatifs import comicwrite as CW
    shots = [("livingroom", "evening", "waist", "talk", "listen"), ("bathroom", "night", "waist", "talk", "listen"), ("classroom", "day", "waist", "talk", "listen"), ("hospital", "night", "waist", "talk", None),
             ("restaurant", "evening", "waist", "laugh", "listen"), ("livingroom", "evening", "face", "talk", "listen"), ("rooftop", "night", "whole", "idle", None)]
    lines = [CW.read_line({"say": "One of them says something and the other one waits for a while.", "who": "hero", "place": s[0], "face": "calm"}) for s in shots]
    man = lambda name, spot, act, to: {"person": name, "spot": spot, "to_spot": None, "action": act, "target": None, "faces": to, "face": "calm", "holds": None}
    rows = [{"line": i, "word": 0, "kind": "scene", "place": p, "set": p, "light": light, "camera": {"view": "front", "on": "all", "size": size, "move": "push"},
             "who": [man("hero", "talk_l", a, "father")] + ([man("father", "talk_r", b, "hero")] if b else []), "things": [], "insert": None, "beats": [], "wants": "x", "sound": ""} for i, (p, light, size, a, b) in enumerate(shots)]
    return {"rows": rows, "lines": lines, "clock": CW.estimate(lines)}

def test_the_family_scene_without_deeds_draws_no_effect_at_all():
    """_family() (talk/listen/laugh/idle only): no row plans an effect, and with the options paper.js
    passes (no clouds asked, a far veil) an update draws nothing and leaves the veil off, so every frame is as before."""
    fam = _family()
    for r in fam["rows"]:
        for p in r["who"]:
            assert p["action"] in ("talk", "listen", "laugh", "idle", "sit"), r
        assert not r.get("things") and not r.get("sound"), r
    src = (STAGE / "paper.js").read_text(encoding="utf-8")
    assert "outdoor: FX.isOutdoor" not in src and "clouds:" not in src, "paper.js must not ask for clouds on any scene"
    descs = [{"fps": 25, "row": r["line"], "fromF": 0, "toF": 75, "light": r["light"], "sound": r.get("sound", ""), "own": None, "kind": "scene", "insert": None,
              "wet": r["light"] == "rain", "place": r["place"], "things": [],
              "who": [{"person": p["person"], "action": p["action"], "t0": 0, "d": 3, "from": [0, 0, 0], "to": None, "target": None, "holds": None, "holdPos": None, "k": 1, "mood": "calm"} for p in r["who"]],
              "crowd": [], "steamAt": [], "deskAt": None} for r in fam["rows"]]
    got = js(PRE + "const descs = " + json.dumps(descs) + """; const INK = await import('./ink.js');
const pool = FX.makePool(); const cam = {p: [0, 1.6, 9], look: [0, 1.4, 0], fov: 42};
const plans = descs.map(FX.planShot);
const picked = FX.update(pool, plans.flat(), 1.0, cam, 16 / 9, [], {sky: '#101a30', far: 30});
const vis = pool.root; let n = 0; vis.traverse(m => { if (m.isMesh && m.visible) n++; });
console.log(JSON.stringify({plans: plans.map(p => p.length), picked, veil: INK.U.uVeilOn.value,
  shown: [pool.dust, pool.impact, pool.drops, pool.speed, pool.steam, pool.clouds].map(l => l.filter(m => m.visible).length), ring: pool.ring.visible ? 1 : 0, meshesShown: n}));
""")
    assert got["plans"] == [0] * len(descs), got
    assert got["picked"] == [] and got["veil"] == 0 and got["shown"] == [0] * 6 and got["ring"] == 0 and got["meshesShown"] == 0, got

def test_the_family_scene_without_deeds_is_pixel_identical_without_effects(tmp_path):
    """The same family scenes drawn by the real drawer, with and without effects: at a drawn frame of every shot the pictures
    are pixel-identical (no cloud on a roof, no veil, no stray puff)."""
    import numpy as np
    from PIL import Image
    from whatifs import comicstage as CG
    fam = _family()
    clock = dict(fam["clock"], said=fam["lines"])
    for k in range(len(CG.scenes(fam["rows"]))):
        p0 = CG.paper(fam["rows"], clock, k)
        frames = sorted({(s["from"] + s["to"]) // 2 for s in p0["shots"]})
        pics = []
        for eff in (0, 1):
            p = dict(p0); p["effects"] = eff
            pics.append(_draw_paper(p, tmp_path, f"fam{k}_{eff}", frames, w=640, h=360))
        for f in frames:
            a = np.asarray(Image.open(pics[0] / f"f{f:05d}.jpg").convert("RGB"), int)
            b = np.asarray(Image.open(pics[1] / f"f{f:05d}.jpg").convert("RGB"), int)
            assert np.array_equal(a, b), (k, f, int(np.abs(a - b).max()))

def test_a_row_may_say_effects_false_and_the_writer_is_told():
    from whatifs import stagerows as SR, stagewrite as SW
    assert SR.clean({"effects": False})["effects"] is False and "effects" not in SR.clean({"effects": True}) and "effects" not in SR.clean({"effects": "no"})
    assert '"effects": false' in SW.SHOTS
