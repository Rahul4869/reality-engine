"""THE STREET THINGS (27 Dec 2026): whatifs/stage/things_street.js - car, van, motorbike, bicycle, piano, televisions, television, pram, ladder, suitcase.
Every new name is in the list a paper's row is checked against (stagerows.STAGE_THINGS, the names of things.js ALL), each maker returns {root, grip} in metres at the size the job sets (within 0.1 m), the moving parts move (car wheels roll and lamps light, the van hatch and piano lid open, the ladder leans, the suitcase handle slides, a television shows a colour or a texture), and a row naming one is read by the stage as that thing."""
import json, pathlib, shutil, subprocess
import pytest
from whatifs import comicstage as CG, stagerows as SR

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
NAMES = ("car", "van", "motorbike", "bicycle", "piano", "televisions", "television", "pram", "ladder", "suitcase")
SIZES = {"car": ("x", 3.9), "van": ("x", 4.4), "motorbike": ("x", 2.1), "bicycle": ("x", 1.7),
         "piano": ("x", 1.5), "pram": ("x", 1.0), "ladder": ("y", 4.0), "suitcase": ("y", 0.7)}

def ready():
    if not shutil.which("node"): pytest.skip("node is not installed: the street things are NOT checked")
    if not (STAGE / "node_modules" / "three").is_dir(): pytest.skip("three.js is not installed (npm ci in whatifs/stage): the street things are NOT checked")

def js(code):
    ready()
    head = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    r = subprocess.run(["node", "--input-type=module", "-e", head + code], capture_output=True, text=True, timeout=180, cwd=STAGE)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout.strip().splitlines()[-1])

def things():
    return js(
        "const THREE=await import('three'); const T=await import('./things.js'); const S=await import('./things_street.js');"
        "const snap=t=>{ const a=[]; t.root.updateMatrixWorld(true); t.root.traverse(o=>a.push(Math.round(o.position.x*1e4),Math.round(o.position.y*1e4),Math.round(o.position.z*1e4),Math.round(o.quaternion.x*1e4),Math.round(o.quaternion.y*1e4),Math.round(o.quaternion.z*1e4),Math.round(o.quaternion.w*1e4))); return a.join(','); };"
        "const glow=t=>{ let m=0; t.root.traverse(o=>{ const u=o.material?.uniforms?.uGlow; if(u) m=Math.max(m,u.value); }); return m; };"
        "const out={cols:S.CAR_COLS, names:Object.keys(S.ALL_STREET)};"
        "for (const n of " + json.dumps(list(NAMES)) + ") { const t=T.ALL[n]?.({}); T[n]===T.ALL[n] && t.root.updateMatrixWorld(true); const b=t ? new THREE.Box3().setFromObject(t.root) : null, s=b ? b.getSize(new THREE.Vector3()) : null;"
        " out[n]=t ? {kids:t.root.children.length, grip:t.grip, size:s ? [s.x,s.y,s.z] : null, min:b.min.toArray(), max:b.max.toArray(), named:T[n]===T.ALL[n], seat:(typeof t.seat==='number'?t.seat:null)} : null; }"
        "const car=T.ALL.car({col:S.CAR_COLS[3], lamps:true}); const c0=snap(car), g0=glow(car); car.roll(1.1); const c1=snap(car); car.lamps(false); const g1=glow(car);"
        "const van=T.ALL.van({}); const v0=snap(van); van.open(0); const v1=snap(van);"
        "const pia=T.ALL.piano({}); const p0=snap(pia); pia.open(0); const p1=snap(pia);"
        "const lad0=T.ALL.ladder({lean:0}), lad1=T.ALL.ladder({lean:0.35});"
        "const cas=T.ALL.suitcase({}); const s0=[...cas.grip]; cas.open(0); const s1=[...cas.grip];"
        "const tv=T.ALL.television({show:'#7fb8d8'}); let scr=null; tv.root.traverse(o=>{ if(o.isMesh && o.geometry.type==='PlaneGeometry') scr=o; });"
        "const col0='#'+scr.material.uniforms.uColor.value.getHexString(); tv.show('#e88aa8'); const col1='#'+scr.material.uniforms.uColor.value.getHexString();"
        "const fakeTex={isTexture:true}; tv.show(fakeTex); const texOk=scr.material.uniforms.uMap.value===fakeTex && scr.material.uniforms.uMapMode.value===1;"
        "out.moves={carRoll:c0!==c1, carLampOn:g0, carLampOff:g1, vanOpen:v0!==v1, pianoOpen:p0!==p1, ladderGrip0:lad0.grip, ladderGrip1:lad1.grip, caseGripUp:s0, caseGripDown:s1, tvCol0:col0, tvCol1:col1, tvTex:texOk};"
        "console.log(JSON.stringify(out))")

def test_every_new_name_is_a_name_a_row_may_use():
    for n in NAMES:
        assert n in SR.STAGE_THINGS, n
        assert SR.thing_name(n) == n, n                    # its own name reads as itself, never as another thing
    assert SR.thing_name("ice cream van") == "van" and SR.thing_name("motorcycle") == "motorbike"
    assert SR.thing_name("bike") == "bicycle" and SR.thing_name("tv") == "television" and SR.thing_name("town car") == "car"

def test_each_street_thing_stands_at_its_size_with_a_grip_on_it():
    got = things()
    assert set(got["names"]) == set(NAMES), got["names"]
    assert len(got["cols"]) == 5 and all(c.startswith("#") and len(c) == 7 for c in got["cols"])
    for n in NAMES:
        t = got[n]
        assert t and t["kids"] > 0 and t["named"], (n, t)                 # root with children, and the named export is the ALL maker (as things_big)
        assert len(t["grip"]) == 3 and all(isinstance(v, (int, float)) for v in t["grip"]), (n, t)
        for v, lo, hi in zip(t["grip"], t["min"], t["max"]):              # the palm closes on the thing itself, inside its own box
            assert lo - 0.06 <= v <= hi + 0.06, (n, t)
        if n in SIZES:
            axis, want = SIZES[n]
            got_size = t["size"]["xyz".index(axis)]
            assert abs(got_size - want) <= 0.1, (n, got_size, want)
    assert 1.0 < got["televisions"]["size"][1] < 1.6 and got["televisions"]["size"][0] < 1.3     # a carried stack, three sets high
    assert 0.9 < got["television"]["size"][0] < 1.2 and got["television"]["size"][1] < 1.1
    assert got["motorbike"]["seat"] == 0.82 and got["bicycle"]["seat"] == 0.98    # seat height, as a number returned

def test_the_moving_parts_move_and_the_screen_shows():
    m = things()["moves"]
    assert m["carRoll"] and m["carLampOn"] > 0.5 and m["carLampOff"] == 0     # wheels rolled by radians, lamps on and off
    assert m["vanOpen"] and m["pianoOpen"]                                     # hatch and lid fold
    assert m["ladderGrip1"][2] < m["ladderGrip0"][2] - 0.2 and m["ladderGrip1"][1] < m["ladderGrip0"][1]   # leaning carries the rung grip back and down
    assert m["caseGripUp"][1] > m["caseGripDown"][1] + 0.05                   # the pull-out handle slides up
    assert m["tvCol0"].lower() == "#7fb8d8" and m["tvCol1"].lower() == "#e88aa8" and m["tvTex"]   # a colour, then a texture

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

def test_no_point_of_the_car_glass_lies_outside_the_body_by_more_than_5mm():
    # the side opening, from the body itself: the waistline along the top of the lower body (y about 0.93), the
    # underside of the roof prism (y about 1.21), the rear edge of the A-pillar and the front edge of the C-pillar
    side_opening = [(-1.08, 0.93), (0.836, 0.93), (0.716, 1.21), (-0.933, 1.21)]
    # the windshield and the rear window stand in the plane of their pillars: the A-pillar axis (0.80, 1.14) tilted
    # 0.38 rad and the C-pillar axis (-1.04, 1.13) tilted -0.45 rad, each between the body top and the roof
    front_axis = ((0.8964, 0.8986), (0.7036, 1.3815))   # half width 0.045 (the post is 0.09 wide)
    rear_axis = ((-1.1444, 0.9139), (-0.9356, 1.3461))  # half width 0.05 (the post is 0.10 wide)
    got = js(
        "const THREE=await import('three'); const S=await import('./things_street.js');"
        "const car=S.car({}); car.root.updateMatrixWorld(true); const out={side:[], front:[], rear:[]};"
        "car.root.traverse(o=>{ if(!o.isMesh || !o.material?.isMeshBasicMaterial || !o.material.transparent || o.material.color.getHexString()!=='a8cede') return;"
        " const n=new THREE.Vector3(0,0,1).transformDirection(o.matrixWorld), c=o.getWorldPosition(new THREE.Vector3()), kind=Math.abs(n.z)>0.8?'side':c.x>0?'front':'rear', p=o.geometry.getAttribute('position'), v=new THREE.Vector3();"
        " for(let i=0;i<p.count;i++){ v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld); out[kind].push([v.x,v.y,v.z]); } });"
        "console.log(JSON.stringify(out))")
    assert len(got["side"]) >= 8 and len(got["front"]) >= 4 and len(got["rear"]) >= 4, got   # glass is there to be measured, on every opening
    def seg_dist(p, a, b):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]
        t = max(0.0, min(1.0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        return ((p[0] - (ax + t * (bx - ax))) ** 2 + (p[1] - (ay + t * (by - ay))) ** 2) ** 0.5
    def outside(p, poly):
        inside = False
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            if (y1 > p[1]) != (y2 > p[1]) and p[0] < x1 + (p[1] - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
        return 0.0 if inside else min(seg_dist(p, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
    for x, y, z in got["side"]:
        assert abs(z) <= 0.73 + 0.005, (x, y, z)               # the roof side stands at |z| = 0.73; glass inset from the pillars must stay within it
        assert outside((x, y), side_opening) <= 0.005, (x, y, z)
    for kind, axis, half in (("front", front_axis, 0.045), ("rear", rear_axis, 0.05)):
        (ax, ay), (bx, by) = axis
        dx, dy = bx - ax, by - ay
        length = (dx * dx + dy * dy) ** 0.5
        dx, dy = dx / length, dy / length
        for x, y, z in got[kind]:
            assert abs(z) <= 0.655 + 0.005, (kind, x, y, z)    # the inner faces of the pillars stand at |z| = 0.655
            along = (x - ax) * dx + (y - ay) * dy               # where along the post's own line the point stands
            perp = abs((x - ax) * dy - (y - ay) * dx)           # and how far off that line it lies
            assert -0.005 <= along <= length + 0.005 and perp <= half + 0.005, (kind, x, y, z)
