"""THE LAW OF THE STAGE'S PLACES (whatifs/stage/law.js): two tones a material, coloured shade, one hard key light, a calm wall behind a face that stands apart from hair and skin,
a room that is not pale, at most six colours, a thing at the lower edge of a wide picture. The sums are proved by node alone; the drawn check needs three.js and a browser."""
import json, os, pathlib, shutil, subprocess
import pytest

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
THINGS = ("bus", "chair", "officechair", "cake", "passport", "plane", "boardingpass", "doorway",
          "envelope", "lanyard", "toyplane", "passport_open", "photostrip", "stamp", "notebook_cover", "keys", "wristphone_case", "briefcase", "glasses", "umbrella_open",
          "canoe", "foldingchair", "photocamera", "stopsign", "sheetline", "kettle", "fridge", "ticketdesk", "moving_box", "washing_basket", "trolley_caserow", "mayorchair")
BROWSERS = ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")


def ready():
    if not shutil.which("node"): pytest.skip("node is not installed: the law is NOT checked")
    if not (STAGE / "node_modules" / "three").is_dir(): pytest.skip("three.js is not installed (npm ci in whatifs/stage): the law is NOT checked")


def js(code):
    ready()
    head = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    r = subprocess.run(["node", "--input-type=module", "-e", head + code], capture_output=True, text=True, timeout=180, cwd=STAGE)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout.strip().splitlines()[-1])


GOOD = {"chroma": 41, "colours": 5, "black": 0, "darks": 0.2, "darkChroma": 30, "faces": [{"spot": "a", "luma": 100, "calm": 0.95}], "edges": {"front": 0.2}, "key": [-0.4, 0.7, 0.5], "lit": 1.0, "shade": 0.55}


def test_the_law_passes_a_strong_room_and_refuses_each_fault_in_words():
    faults = {"pale": {"chroma": 18}, "colours": {"colours": 9}, "grey": {"darkChroma": 3}, "black": {"black": 0.2}, "key light": {"key": [0, 1, 0]}, "one tone": {"shade": 0.97},
              "hair": {"faces": [{"spot": "a", "luma": 60, "calm": 0.9}]}, "skin": {"faces": [{"spot": "a", "luma": 160, "calm": 0.9}]}, "calm": {"faces": [{"spot": "a", "luma": 100, "calm": 0.3}]},
              "lower edge": {"edges": {"front": 0.0}}}
    got = js(f"const L=await import('./law.js'); const G={json.dumps(GOOD)}; const F={json.dumps(faults)}; console.log(JSON.stringify({{good:L.judge('x',G), bad:Object.fromEntries(Object.entries(F).map(([n,f])=>[n,L.judge('x',{{...G,...f}})]))}}))")
    assert got["good"] == []
    for word, why in got["bad"].items():
        assert why and word in " ".join(why), (word, why)


def test_a_blue_wall_as_bright_as_skin_stands_apart_from_it_a_warm_one_does_not():
    face = lambda luma, warm: {"faces": [{"spot": "a", "luma": luma, "warm": warm, "calm": 0.9}]}; walls = {"teal": face(150, -60), "ochre": face(150, 90), "grey": face(150, 25), "blue like hair": face(60, -80)}
    got = js(f"const L=await import('./law.js'); const G={json.dumps(GOOD)}; const F={json.dumps(walls)}; console.log(JSON.stringify(Object.fromEntries(Object.entries(F).map(([n,f])=>[n,L.judge('x',{{...G,...f}})]))))")
    assert got["teal"] == [] and "skin" in got["ochre"][0] and "skin" in got["grey"][0] and "hair" in got["blue like hair"][0]
    got = js("const L=await import('./law.js'); const px=[]; for (let i=0;i<64;i++) px.push(95,168,184,255); console.log(JSON.stringify(L.behind(new Uint8Array(px),8,0,8,0,8)))")
    assert got["warm"] == 95 - 184 and got["calm"] == 1


def test_the_loader_gives_every_place_coloured_shade_a_near_thing_and_takes_any_state_name():
    got = js("const {load,LAW,luma}=await import('./law.js'); const {U}=await import('./ink.js'); const fs=await import('node:fs'); const out={};"
             "for (const f of fs.readdirSync('.').filter(f=>/^place_[a-z_]+\\.js$/.test(f))) { const n=f.slice(6,-3), K=load((await import('./'+f)).place), r=[];"
             " for (const s of [...K.states,'morning','dusk','midnight','packed']) { const l=K.light(s), k=U.uKeyRoom.value, h=U.uShRoom.value; r.push([s, Array.isArray(l.key) && !!l.back, luma(h.r,h.g,h.b) <= LAW.shade*luma(k.r,k.g,k.b)]); }"
             " K.see('front',true); const a=K.fg.front.visible; K.see('front'); out[n]={r, near:a && !K.fg.front.visible}; } console.log(JSON.stringify(out))")
    assert len(got) >= 13
    for n, e in got.items():
        assert e["near"], n
        assert all(ok and shade for _, ok, shade in e["r"]), (n, e["r"])


def test_the_things_any_film_can_ask_for_by_name():
    got = js(f"const T=await import('./things.js'); console.log(JSON.stringify(Object.fromEntries({json.dumps(THINGS)}.map(n=>{{const t=T.ALL[n]?.({{text:'ABC'}}); return [n, t ? {{kids:t.root.children.length, grip:t.grip.length, named:T[n]===T.ALL[n], open:typeof t.open}} : null]}}))))")
    for n in THINGS:
        assert got[n] and got[n]["kids"] and got[n]["grip"] == 3 and got[n]["named"], (n, got[n])
    assert got["bus"]["open"] == "function" and got["doorway"]["open"] == "function"


def test_every_place_keeps_the_law_drawn(tmp_path):
    ready()
    exe = os.environ.get("CHROME") or next((p for p in BROWSERS if os.path.exists(p)), None)
    if not exe: pytest.skip("no browser: the drawn law is NOT checked")
    r = subprocess.run(["node", "run.mjs", "scene=lawcheck", "w=480", "h=270", f"out={tmp_path}", "limit=1500"], capture_output=True, text=True, timeout=1600, cwd=STAGE)
    assert r.returncode == 0, r.stdout[-3000:]
