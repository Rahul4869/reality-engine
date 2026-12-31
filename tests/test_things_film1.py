"""THE FILM THINGS: whatifs/stage/things_film1.js - sailboat, captaincap, alarmclock, notepad, clippers, fishplate.
Every new name is in the list a paper's row is checked against (stagerows.STAGE_THINGS, the names of things.js ALL), each maker
returns {root, grip} in metres at the size the job sets (within 5 per cent), the moving parts move (the sailboat rocks, the alarm
clock rings and its hammer swings, the clippers buzz, the fish's eye turns), a stand() point stands on the sailboat's bow deck
and a head point sits inside the captain cap, two builds of one thing are the same, and a row naming one is read by the stage as
that thing."""
import json, pathlib, shutil, subprocess
import pytest
from whatifs import comicstage as CG, stagerows as SR

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
NAMES = ("sailboat", "captaincap", "alarmclock", "notepad", "clippers", "fishplate")
SIZES = {"sailboat": ("x", 3.4), "captaincap": ("x", 0.348), "alarmclock": ("y", 0.16), "fishplate": ("x", 0.36)}
ALIAS = {"sail boat": "sailboat", "captain cap": "captaincap", "alarm clock": "alarmclock",
         "note pad": "notepad", "hair clippers": "clippers", "fish on a plate": "fishplate"}

def ready():
    if not shutil.which("node"): pytest.skip("node is not installed: the film things are NOT checked")
    if not (STAGE / "node_modules" / "three").is_dir(): pytest.skip("three.js is not installed (npm ci in whatifs/stage): the film things are NOT checked")

def js(code):
    ready()
    head = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    r = subprocess.run(["node", "--input-type=module", "-e", head + code], capture_output=True, text=True, timeout=180, cwd=STAGE)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout.strip().splitlines()[-1])

def things():
    return js(
        "const THREE=await import('three'); const T=await import('./things.js'); const S=await import('./things_film1.js');"
        "const snap=t=>{ const a=[]; t.root.updateMatrixWorld(true); t.root.traverse(o=>a.push(Math.round(o.position.x*1e4),Math.round(o.position.y*1e4),Math.round(o.position.z*1e4),Math.round(o.quaternion.x*1e4),Math.round(o.quaternion.y*1e4),Math.round(o.quaternion.z*1e4),Math.round(o.quaternion.w*1e4))); return a.join(','); };"
        "const boxOf=t=>{ t.root.updateMatrixWorld(true); const b=new THREE.Box3().setFromObject(t.root); return {size:b.getSize(new THREE.Vector3()).toArray(), min:b.min.toArray(), max:b.max.toArray()}; };"
        "const out={names:Object.keys(S.ALL_FILM1)};"
        "for (const n of " + json.dumps(list(NAMES)) + ") { const a=T.ALL[n]?.({text:'ABC'}), b=T.ALL[n]?.({text:'ABC'});"
        " out[n]=a ? {kids:a.root.children.length, grip:a.grip, box:boxOf(a), b2:boxOf(b), same:snap(a)===snap(b), named:T[n]===T.ALL[n],"
        " stand:(typeof a.stand==='function'?a.stand():null), head:(a.head||null)} : null; }"
        "const boat=T.ALL.sailboat({text:'ABC'}); const r0=snap(boat); boat.rock(1.7); const r1=snap(boat);"
        "const clk=T.ALL.alarmclock({}); const k0=snap(clk); clk.ring(0.37); const k1=snap(clk);"
        "const clip=T.ALL.clippers({}); const c0=snap(clip); clip.buzz(0.41); const c1=snap(clip);"
        "const fish=T.ALL.fishplate({}); const e0=snap(fish); fish.eye(-1); const eL=snap(fish); fish.eye(1); const eR=snap(fish);"
        "out.moves={rock:r0!==r1, ring:k0!==k1, buzz:c0!==c1, eye: eL!==eR && e0!==eL};"
        "console.log(JSON.stringify(out))")

def test_every_new_name_is_a_name_a_row_may_use():
    for n in NAMES:
        assert n in SR.STAGE_THINGS, n
        assert SR.thing_name(n) == n, n                    # its own name reads as itself, never as another thing
    for word, canon in ALIAS.items():
        assert SR.thing_name(word) == canon, word
    assert SR.thing_name("notepad") == "notepad"           # the thick block now owns its own name, not the thin pad

def test_each_film_thing_stands_at_its_size_with_a_grip_on_it():
    got = things()
    assert set(got["names"]) == set(NAMES), got["names"]
    for n in NAMES:
        t = got[n]
        assert t and t["kids"] > 0 and t["named"], (n, t)                 # root with children, and the named export is the ALL maker (as things_big)
        assert t["same"] and t["box"] == t["b2"], n                       # two builds are the same thing
        assert len(t["grip"]) == 3 and all(isinstance(v, (int, float)) for v in t["grip"]), (n, t)
        for v, lo, hi in zip(t["grip"], t["box"]["min"], t["box"]["max"]):  # the palm closes on the thing itself, inside its own box
            assert lo - 0.02 <= v <= hi + 0.02, (n, t)
        if n in SIZES:
            axis, want = SIZES[n]
            got_size = t["box"]["size"]["xyz".index(axis)]
            assert abs(got_size - want) <= want * 0.05, (n, got_size, want)
    # the sizes with no single axis above: the notepad block and the clippers' height
    nx, ny, nz = got["notepad"]["box"]["size"]
    assert abs(nx - 0.16) <= 0.16 * 0.05 and abs(nz - 0.16) <= 0.16 * 0.05 and abs(ny - 0.05) <= 0.05 * 0.05, got["notepad"]["box"]
    cy = got["clippers"]["box"]["size"][1]
    assert abs(cy - 0.17) <= 0.17 * 0.05, got["clippers"]["box"]
    # a point to stand on at the sailboat's bow, and a point for a head inside the cap
    st = got["sailboat"]["stand"]
    assert st and st[0] > 1.0 and all(lo - 0.02 <= v <= hi + 0.02 for v, lo, hi in zip(st, got["sailboat"]["box"]["min"], got["sailboat"]["box"]["max"])), st
    hd = got["captaincap"]["head"]
    assert hd and all(lo - 0.02 <= v <= hi + 0.02 for v, lo, hi in zip(hd, got["captaincap"]["box"]["min"], got["captaincap"]["box"]["max"])), hd

def test_the_moving_parts_move():
    m = things()["moves"]
    assert m["rock"], "rock(t) rolls the sailboat"
    assert m["ring"], "ring(t) shakes the alarm clock and its hammer"
    assert m["buzz"], "buzz(t) trembles the clippers' blade"
    assert m["eye"], "eye(x) turns the fish's pupil from one side to the other"

def test_a_row_naming_one_is_read_as_that_thing():
    clock = {"words": [{"w": "word", "t0": round(i * 0.5, 3), "t1": round(i * 0.5 + 0.5, 3)} for i in range(40)],
             "lines": [{"first": i * 4, "last": i * 4 + 3, "who": "hero" if i % 2 else ""} for i in range(10)]}
    rows = []
    for i, n in enumerate(NAMES):
        rows.append({"line": i, "word": 0, "kind": "scene", "place": "street", "light": "day",
                     "camera": {"view": "front", "on": "hero", "size": "whole", "move": "still"},
                     "who": [{"person": "hero", "spot": "c", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
                     "things": [{"what": n, "at": "c", "state": "", "text": ""}], "insert": None, "beats": [], "wants": "x", "sound": ""})
    p = CG.paper(rows, clock, 0)
    assert [s["things"][0]["what"] for s in p["shots"]] == list(NAMES)
