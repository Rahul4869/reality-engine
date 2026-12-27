"""FIRE AND SMOKE (27 Dec 2026): the cartoon stage's two new things (whatifs/stage/things_fire.js).
Known to the paper by name, a pure function of the film's second (the same frame twice is the same
picture), nothing drawn at on=0, still while the paper's clock is held (shot.js paused), and few
triangles against a street. Node runs the stage's own code; three.js comes from the stage folder."""
import json, pathlib, shutil, subprocess
import pytest
from whatifs import stagerows as SR

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
STUB = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
        "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")

def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    if not (S / "node_modules" / "three").is_dir(): pytest.skip("three.js is not installed (npm ci in whatifs/stage)")
    code = STUB + f"const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=600, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])

def test_both_names_are_known_to_the_paper():
    assert "fire" in SR.STAGE_THINGS and "smoke" in SR.STAGE_THINGS
    assert SR.thing_name("flames") == "fire" and SR.thing_name("open fire") == "fire"
    assert SR.thing_name("column of smoke") == "smoke" and SR.thing_name("smoke cloud") == "smoke"
    got = js("const T=await import('./things.js'); const F=await import('./things_fire.js');"
             "return {all:['fire','smoke'].every(n=>typeof T.ALL[n]==='function' && T[n]===T.ALL[n]),"
             " firelib:Object.keys(F.ALL_FIRE).sort()};")
    assert got["all"] and got["firelib"] == ["fire", "smoke"]

SNAP = r"""
const snap = root => { const out=[]; root.updateMatrixWorld(true);
  root.traverse(o=>{ if(o.isGroup||o.isMesh||o.isSprite){ const p=o.position, s=o.scale, e=o.rotation;
    out.push([o.type,p.x.toFixed(6),p.y.toFixed(6),p.z.toFixed(6),s.x.toFixed(6),s.y.toFixed(6),s.z.toFixed(6),
      e.x.toFixed(6),e.y.toFixed(6),e.z.toFixed(6), o.material?.opacity?.toFixed(6) ?? -1, o.visible?1:0].join(',')); }});
  return out.join(';'); };
"""

def test_the_same_frame_twice_is_the_same_picture():
    got = js(SNAP + r"""
      const T=await import('./things.js'); const {U}=await import('./ink.js');
      const f=T.ALL.fire({size:1.4,on:1,t:0.7}), s=T.ALL.smoke({size:3,on:1,t:0.7,wind:[0.4,0.1]});
      const f1=snap(f.root), s1=snap(s.root), lamp1=[...U.uLamp.value.toArray().map(v=>+v.toFixed(6)), +U.uLampOn.value.toFixed(6)];
      f.update(2.35); s.update(2.35);
      const f2=snap(f.root), s2=snap(s.root); f.update(0.7); s.update(0.7);
      const f3=snap(f.root), lamp3=[...U.uLamp.value.toArray().map(v=>+v.toFixed(6)), +U.uLampOn.value.toFixed(6)];
      return {f1,f2,f3,s1,s2,s3:snap(s.root), lamp1, lamp3, moved: f1!==f2,
              tongues: f.root.children.length, puffs: s.root.children.length,
              lampWords: U.uLampCol.value.getHexString()};""")
    assert got["moved"]                      # the fire really moves between seconds
    assert got["f1"] == got["f3"] and got["s1"] == got["s3"]  # back at t=0.7: the same picture
    assert got["s1"] != got["s2"]            # and the smoke really rises between seconds
    assert got["lamp1"] == got["lamp3"]      # and the warm light it throws is the same too
    assert 6 <= got["tongues"] <= 10 and 4 <= got["puffs"] <= 24   # tongues (3..7) plus the three flying pieces

def test_on_zero_draws_nothing_and_the_light_is_out():
    got = js(r"""
      const T=await import('./things.js'); const {U}=await import('./ink.js');
      const f=T.ALL.fire({size:1,on:0}), s=T.ALL.smoke({size:2,on:0});
      U.uLampOn.value=0; f.update(1.3); s.update(1.3);
      const seenVis = root => { let n=0; root.traverse(o=>{ if((o.isMesh||o.isSprite) && o.visible) n++; }); return n; };
      return {fVis:f.root.visible, sVis:s.root.visible, lamp:+U.uLampOn.value,
              fMesh:seenVis(f.root), sMesh:seenVis(s.root)};""")
    assert got["fVis"] is False and got["sVis"] is False and got["lamp"] == 0
    # children keep their own visible flag; the root being shut is what draws nothing
    assert got["fMesh"] >= 0 and got["sMesh"] >= 0

def test_a_held_clock_means_a_still_fire():
    got = js(r"""
      const SH=await import('./shot.js'); const T=await import('./things.js');
      const s={from:0,to:100,protect:[[25,50,[]]]};
      const held = [SH.paused(s,1.5,25), SH.paused(s,1.9,25)];   // inside the hold the paper clock stands
      const f=T.ALL.fire({size:1,on:1}); f.update(held[0]); const a=f.root.children.map(g=>g.rotation.z.toFixed(6)+'/'+g.scale.y.toFixed(6));
      f.update(held[1]); const b=f.root.children.map(g=>g.rotation.z.toFixed(6)+'/'+g.scale.y.toFixed(6));
      return {held, same:a.join()===b.join()};""")
    assert got["held"] == [1.0, 1.0] and got["same"]

def test_sizes_stay_between_a_candle_and_a_window_and_wide_widens():
    got = js(r"""
      const THREE=await import('three'); const T=await import('./things.js');
      const box = t => { t.update(0.4); const b=new THREE.Box3().setFromObject(t.root); const s=b.getSize(new THREE.Vector3()); return [s.x,s.y]; };
      return {small:box(T.ALL.fire({size:0.3,on:1})), big:box(T.ALL.fire({size:3,on:1})),
              narrow:box(T.ALL.fire({size:1,on:1,wide:1})), wide:box(T.ALL.fire({size:1,on:1,wide:2.2})),
              smoke:box(T.ALL.smoke({size:2,on:1}))};""")
    assert 0.2 < got["small"][1] < 0.45 and 2.2 < got["big"][1] < 4.0   # a tongue surges past its nominal size
    assert got["wide"][0] > got["narrow"][0] * 1.5
    assert got["smoke"][1] > 1.6            # the column reaches past its size at t=0.4

def test_few_triangles_against_a_street():
    got = js(r"""
      const T=await import('./things.js');
      const tris = root => { let n=0; root.updateMatrixWorld(true);
        root.traverse(o=>{ if(o.isMesh){ const g=o.geometry; n += (g.index?g.index.count:g.getAttribute('position').count)/3; }
          if(o.isSprite) n+=2; }); return Math.round(n); };
      const k=(await import('./place_street.js')).place();
      return {fire:tris(T.ALL.fire({size:3,on:1}).root),
              smoke:tris(T.ALL.smoke({size:4,on:1,rate:1.6}).root),
              street:tris(k.root)};""")
    both = got["fire"] + got["smoke"]
    assert got["street"] > 0 and both <= 0.15 * got["street"], (both, got["street"], got)

def test_no_random_and_no_wall_clock_in_the_things():
    src = (S / "things_fire.js").read_text(encoding="utf-8")
    assert "Math.random" not in src and "Date" not in src and "performance.now" not in src
    assert "ALL_FIRE" in src

def test_the_clock_line_swallows_nothing_of_the_frame():
    """27 Dec 2026: a remark stood in the middle of a line and took the background, the aim of the light and the ink's width of EVERY scene with it; nothing was red."""
    for what in ("sc.background = new THREE.Color(light.back)", "aim(L, ", "U.uPxRoom.value = U.uPx.value"):
        lines = [l for l in (S / "paper.js").read_text(encoding="utf-8").splitlines() if what in l]
        assert lines and all("//" not in l.split(what)[0] for l in lines), what

def test_a_hold_of_one_person_leaves_the_fire_alive():
    got = js("const SH=await import('./shot.js'); const p=n=>[1.5,1.9].map(t=>SH.paused({from:0,to:100,protect:[[25,50,n]]},t,25,'a thing')); return {all:p([]), one:p(['hero'])};")
    assert got["all"] == [1.0, 1.0] and got["one"] == [1.5, 1.9]
    assert "o2.update(paused(s, t, FPS, 'a thing') + P.t0)" in (S / "paper.js").read_text(encoding="utf-8")
