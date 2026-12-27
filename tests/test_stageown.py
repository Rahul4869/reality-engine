"""A MOMENT TYPED BY HAND (26 Dec 2026): a row that names "own" is drawn by whatifs/stage/own_<name>.js with the same people in the same place; without a sound file it is its plain row. Sums only, no browser."""
import json, pathlib, shutil, subprocess
import pytest
from whatifs import comicstage as CG, stagerows as SR, stagewrite as SW
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"

def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = f"import * as O from {json.dumps((S / 'own.js').as_uri())}; const D = {json.dumps(data)}; const out = await (async () => {{ {body} }})(); console.log(JSON.stringify(out))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)

def shot(a, b, own=None, **k): return {"from": a, "to": b, "who": [{"person": "hero"}], **({"own": own} if own else {}), **k}

def test_rows_of_one_name_are_one_moment_and_its_clock_runs_on():
    got = js("return O.moments(D.shots, 25)", shots=[shot(0, 50), shot(50, 100, "tow"), shot(100, 125), shot(125, 200, "tow"), shot(200, 250, "slide")])
    assert got == {"tow": {"name": "tow", "t0": 2.0, "dur": 6.0, "rows": [1, 3]}, "slide": {"name": "slide", "t0": 8.0, "dur": 2.0, "rows": [4]}}

def test_what_a_moment_gives_back_is_read_strictly():
    ok = {"people": {"hero": {"x": 1, "hR": [{"w": 1, "p": [0, 1, 0]}], "face": "scared"}}, "things": {"strap": {"set": [[0, 1, 0], [1, 1, 0]]}, "bus": {"at": [1, 0, 2], "turn": [0, 1, 0]}}, "camera": {"p": [0, 1, 5], "look": [0, 1, 0], "fov": 30}}
    assert js("return O.read(D.r)", r=ok) == ok and js("return O.read({})") == {"people": {}, "things": {}}
    why = lambda r: js(f"try {{ O.read({r}); return ''; }} catch (e) {{ return e.message; }}")
    assert "nothing" in why("undefined") and "people.hero.x" in why("{people: {hero: {x: NaN}}}") and "people.hero.hR.0.p.1" in why("{people: {hero: {hR: [{w: 1, p: [0, 1 / 0, 0]}]}}}")
    assert "camera" in why("{camera: {p: [0, 1, 5]}}") and "fov" in why("{camera: {p: [0, 1, 5], look: [0, 1, 0], fov: 170}}") and "things.bus.at" in why("{things: {bus: {at: [1, 2]}}}")

def test_a_body_is_carried_with_its_feet_and_the_hands_that_hold_the_world():
    p = {"x": 1, "z": 2, "yaw": 0, "fL": {"p": [1.1, 0, 2], "yaw": 0.2}, "fR": {"p": [0.9, 0, 2], "yaw": -0.2}, "hL": [{"w": 1, "p": [1, 1, 2.4]}], "hR": [{"w": 1, "rel": "hip", "p": [0, 0, 0.2]}], "lean": 0.3}
    q = js("return O.carry(D.p, {x: 3, z: 2, y: 0.5, yaw: Math.PI / 2})", p=p); near = lambda a, b: all(abs(x - y) < 1e-6 for x, y in zip(a, b))
    assert (q["x"], q["z"], q["y"], q["lean"]) == (3, 2, 0.5, 0.3) and near(q["fL"]["p"], [3, 0.5, 1.9]) and near(q["hL"][0]["p"], [3.4, 1.5, 2]) and q["hR"] == p["hR"] and abs(q["fL"]["yaw"] - 1.7708) < 1e-3

def test_a_moment_that_fails_anywhere_is_off_for_the_whole_film():
    """Two browsers draw parts of one scene: a fault in second 3 must not leave seconds 0 to 3 by hand and the rest by the row."""
    run = "return O.trial({name: 'tow', t0: 2, dur: 4}, D.rows.length ? [{from: 50, to: 150}] : [], 25, t => { seen.push(t); if (t > 5 && D.bad) throw new Error('no strap'); });"
    assert js("const seen = []; " + run, rows=[1], bad=True) == "no strap" and js("const seen = []; " + run, rows=[1], bad=False) == ""
    assert js("const seen = []; " + run.replace("return", "const r =", 1) + " return [seen.length, seen[0], seen.at(-1)]", rows=[1], bad=False) == [100, 2, 5.96]

def test_an_upright_picture_of_its_camera_is_its_own_or_wider():
    c = {"p": [0, 1, 5], "look": [0, 1, 0], "fov": 30}; u = {"p": [0, 1, 7], "look": [0, 1, 0], "fov": 40}
    assert js("return O.eye(D.r, 16 / 9, {fov: 1, extra: 1})", r={"camera": c}) == {**c, "extra": 1} and js("return O.eye(D.r, 9 / 16, {fov: 1})", r={"camera": c, "upright": u}) == u
    assert js("return O.eye(D.r, 9 / 16, {fov: 1})", r={"camera": c})["fov"] > 40 and js("return O.eye(D.r, 9 / 16, {fov: 1}, 'hero')", r={"camera": c, "people": {"hero": {"x": -2, "z": 0.5}}})["look"] == [-2, 1, 0.5] and js("return O.eye({}, 1, {fov: 1})") == {"fov": 1} and js("return O.eye(null, 1, {fov: 1})") == {"fov": 1}

# ------------------------------------------------------------------ the rows
def row(line, own=None, **k):
    r = {"line": line, "word": 0, "kind": "scene", "place": "street", "set": "street", "light": "day", "camera": {"view": "front", "on": "hero", "size": "whole", "move": "still"}, "who": [{"person": "hero", "spot": "c", "to_spot": None, "action": "idle", "target": None, "faces": None, "face": "calm", "holds": None}],
         "things": [], "insert": None, "beats": [], "wants": "x", "sound": "", **k}
    return {**r, **({"own": own} if own is not None else {})}

def test_a_name_is_a_plain_word_or_it_is_left_out():
    assert SR.clean(row(0, "tow_2"))["own"] == "tow_2"
    for bad in ("../x", "Tow", "", 7, None, "a" * 30, ["tow"]): assert "own" not in SR.clean({**row(0), "own": bad}), bad
    assert SR.own_names([row(0, "tow"), row(1), row(2, "slide"), row(3, "tow")]) == ["slide", "tow"]

def test_the_shot_table_keeps_it_and_no_card_is_made_for_it():
    lines = [{"say": "one two three four five six seven", "who": "hero", "place": "street"}, {"say": "it cost 40 dollars and nobody was there to pay a thing for him or for her that night", "who": None, "place": "street"}]
    lines += [dict(lines[1]) for _ in range(5)]; rows = [row(i, "tow") for i in range(len(lines))]
    assert [r["kind"] for r in SW.plates(rows, lines)] == ["scene"] * len(rows) and SW.plates([row(i) for i in range(len(lines))], lines) == [row(i) for i in range(len(lines))], "code makes no card, and no plate, of its own"
    assert all(r["own"] == "tow" for r in SW.fill(rows, lines, []) if r["kind"] == "scene" and r["who"][0]["person"] == "hero")

def test_a_moment_moves_turns_and_opens_each_named_thing():
    """A moment typed by hand moves things by {things: {name: {at, turn, open}}} (paper.js lays it on the thing's root): for each named
    thing the moment at t=0 puts it shut at one spot turned one way, at t=2 open at another spot turned another way, and it is found
    there (its root stands on the spot, turned as told, its middle where the turn carries it) with its insides moved by open.
    The moment is written here in the test, so no own_ file is left in the stage folder. The fridge and the mirror's counter are the
    things a place holds itself (kitchen K.things.fridge, airport K.things.counter2): they need root beside at, or laid() cannot move them."""
    if not shutil.which("node"): pytest.skip("node is not installed")
    stub = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    code = (stub + f"const THREE=await import('three'); const OWN=await import({json.dumps((S / 'own.js').as_uri())}); const T=await import({json.dumps((S / 'things.js').as_uri())});"
            f" const {{place:kitchen}}=await import({json.dumps((S / 'place_kitchen.js').as_uri())}); const {{place:airport}}=await import({json.dumps((S / 'place_airport.js').as_uri())});"
            "const A=[-1.4,0,2.2], B=[1.7,0,-0.9], YA=0.4, YB=-0.7;"
            "const scene=c=>({things:{it: c.t<1 ? {at:A, turn:[0,YA,0], open:0} : {at:B, turn:[0,YB,0], open:1}}});"
            "const apply=(o,v)=>{ if(v.open!==undefined) o.open?.(v.open); if(v.at) o.root.position.set(...v.at); if(v.turn) o.root.rotation.set(...v.turn,'YXZ'); o.root.updateMatrixWorld(true); };"
            "const snap=o=>{ const a=[]; o.root.updateMatrixWorld(true); o.root.traverse(x=>{ a.push(Math.round(x.position.x*1e4),Math.round(x.position.y*1e4),Math.round(x.position.z*1e4),Math.round(x.quaternion.x*1e4),Math.round(x.quaternion.y*1e4),Math.round(x.quaternion.z*1e4),Math.round(x.quaternion.w*1e4)); const p=x.geometry?.getAttribute?.('position'); if(p){ let s=0; for(let i=0;i<p.array.length;i+=7) s+=p.array[i]*(i%13+1); a.push(Math.round(s*1e4),p.count); } }); return a.join(','); };"
            "const centre=o=>{ o.root.updateMatrixWorld(true); const c=new THREE.Box3().setFromObject(o.root).getCenter(new THREE.Vector3()); return [c.x,c.y,c.z]; };"
            "const trial=o=>{ apply(o, OWN.read(scene({t:0})).things.it); const pA=o.root.position.toArray(), sA=snap(o); apply(o,{at:A, turn:[0,YA,0], open:1}); const sOpen=snap(o), cenOpen=centre(o);"
            " apply(o, OWN.read(scene({t:2})).things.it); const off=new THREE.Vector3(...cenOpen).sub(new THREE.Vector3(...A)).applyEuler(new THREE.Euler(0,YB-YA,0,'YXZ')).add(new THREE.Vector3(...B));"
            " return { hasRoot: !!o.root, hasOpen: typeof o.open==='function', pA, p2:o.root.position.toArray(), rotY:o.root.rotation.y, cen2:centre(o), exp:off.toArray(), movedOpen: sOpen!==sA }; };"
            "const out={}; for(const n of ['canoe','trolley_caserow','kettle','toyplane','briefcase','foldingchair','stopsign']) out[n]=trial(T.ALL[n]());"
            " out.fridge=trial(kitchen().things.fridge); out.fridge_lib=trial(T.ALL.fridge()); out.counter2=trial(airport().things.counter2);"
            " console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120, cwd=str(S)); assert r.returncode == 0, (r.stderr + r.stdout)[-1200:]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    A, B, YB = [-1.4, 0, 2.2], [1.7, 0, -0.9], -0.7
    for n in ("fridge", "fridge_lib", "canoe", "trolley_caserow", "kettle", "toyplane", "briefcase", "foldingchair", "stopsign", "counter2"):
        e = got[n]; assert e["hasRoot"] and e["hasOpen"] and e["movedOpen"], (n, e)
        assert all(abs(a - b) < 1e-6 for a, b in zip(e["pA"], A)), (n, e)      # at t=0 it stands at the first spot
        assert all(abs(a - b) < 1e-6 for a, b in zip(e["p2"], B)) and abs(e["rotY"] - YB) < 1e-6, (n, e)      # at t=2 it stands at the second spot, turned as told
        assert all(abs(a - b) < 0.3 for a, b in zip(e["cen2"], e["exp"])), (n, e)      # and its middle is where that spot and turn carry it

def test_a_changed_moment_draws_its_own_scenes_anew_and_no_other(tmp_path, monkeypatch):
    for n in ("paper.js", "own_tow.js", "own_slide.js"): (tmp_path / n).write_text(n)
    monkeypatch.setattr(CG, "STAGE", str(tmp_path)); words = [{"w": "a", "t0": 0.0, "t1": 1.0}, {"w": "b", "t0": 2.0, "t1": 4.0}]
    clock = {"lines": [{"say": "a", "who": None}, {"say": "b", "who": None}], "words": words, "said": [{"say": "a"}, {"say": "b"}]}
    monkeypatch.setattr(CG, "paper", lambda rows, clock, k, fps, **kw: {"place": rows[k]["place"], "shots": [rows[k]]}); monkeypatch.setattr(CG, "scenes", lambda rows: [[i] for i in range(len(rows))])
    rows = [row(0, "tow"), row(1)]; a = CG.files(rows, clock); (tmp_path / "own_slide.js").write_text("new"); assert CG.files(rows, clock) == a
    (tmp_path / "own_tow.js").write_text("new"); b = CG.files(rows, clock); assert b[0] != a[0] and b[1] == a[1]
    (tmp_path / "own_slide.js").write_text("export { make, scene } from './own_tow.js';"); rows = [row(0, "slide"), row(1)]; c = CG.files(rows, clock)      # a moment come back to later: its file only takes from the first one's
    (tmp_path / "own_tow.js").write_text("newer"); d = CG.files(rows, clock); assert d[0] != c[0] and d[1] == c[1]
    (tmp_path / "own_tow.js").unlink(); c = CG.files(rows, clock); assert c[0] not in (a[0], b[0]) and c[1] == a[1]
