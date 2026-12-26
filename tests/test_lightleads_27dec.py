"""LIGHT LEADS (27 Dec 2026): the subject keeps its colour and the room steps back a quarter in saturation and a
fifth in brightness (half of that by day), night light falls in large dark shapes with lamp pools standing out,
and the hair is shaded by one smooth direction. Drawn with the stage's own drawer (draw.mjs on a paper, as in
gt/draw.py) at 480x270; the hair and face sums are the figures' own numbers in node, as in test_moves4_26dec.py.
Measures: (a) room pixels outside the hero's head box (from shot.js headBox, ink excluded): saturation, as the
mean colour deviation from luminance per unit luminance, loses 25% and luminance 20% at night/evening, half
by day (at night outside the 0.55 ambient of point 2 multiplies the luminance fall); the face below the
hairline changes by under 2 of 255 (the hair's own light step is point 3, measured in (f)). (b) with pass=0
(no halo), ground under a street/square lamp is at least 1.8x the ground 6 m away. (c) in the night street
wide, the share of pixels at luminance 50 or under (a fifth of full brightness; pools and lit windows stand
well above it) is 45-70%. (d) a day wide is pixel-identical with the switch on or off.
(e) with the switch off (handed by the paper or by the drawer query) the same frames are byte-identical.
(f) on a 96x72 splat of the hair from the front, the mean number of lit/shade changes along scanlines through
the hair is under 3 for every actor; and the uSkin second tone covers 20-35% of the visible face from the front."""
import json, math, pathlib, shutil, subprocess, tempfile
import pytest
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / "whatifs" / "stage"
W, H = 480, 270
VIEWS = {"street": {"p": [-0.4, 1.55, 9.2], "look": [-0.4, 1.6, 0], "fov": 42},
         "square": {"p": [0.0, 1.75, 14.4], "look": [0.0, 1.5, 3.0], "fov": 46},
         "kitchen": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38},
         "office": {"p": [0.3, 1.95, 8.4], "look": [0.3, 1.15, 0], "fov": 50}}
CASES = {  # place: (light, hero spot name, hero x, hero z)
    "street": ("night", "c", 0.9, 1.3),
    "square": ("night", "front", 1.0, 7.8),
    "kitchen": ("evening", "back", -0.1, 1.0),
    "office": ("day", "window", 2.1, 1.3)}
GROUND = {"street": ((-1.95, 0, 2.4), (4.05, 0, 2.4)), "square": ((4.1, 0, 8.6), (-1.9, 0, 8.6))}  # (under the lamp, 6 m away)


def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    stub = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    code = (stub + f"const THREE=await import({json.dumps((S / 'node_modules/three/build/three.module.js').as_uri())});"
            f" const SH=await import({json.dumps((S / 'shot.js').as_uri())}); const PP=await import({json.dumps((S / 'people.js').as_uri())});"
            f" const ACT=await import({json.dumps((S / 'actions.js').as_uri())}); const INK=await import({json.dumps((S / 'ink.js').as_uri())});"
            f" const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=300, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def head_box(place):
    light, spot, x, z = CASES[place]
    return js("const v={front:D.view}; const c=SH.camera({view:'front',on:'hero',size:'face',move:'still'}, v, {hero:{x:D.x,z:D.z}}, {}, 16/9);"
              " return SH.headBox(c, {x:D.x,z:D.z}, 16/9);", view=VIEWS[place], x=x, z=z)


def _shot(row, frm, to, place, light, cam, who):
    return {"row": row, "from": frm, "to": to, "kind": "scene", "place": place, "set": place, "light": light,
            "camera": cam, "who": who, "things": [], "insert": None, "beats": [], "wants": "x", "sound": ""}


def _person(p, spot):
    return {"person": p, "spot": spot, "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}


def paper(place, light=None):
    light = light or CASES[place][0]
    return {"fps": 25, "place": place, "frames": 50, "t0": 0, "said": [],
            "shots": [_shot(0, 0, 25, place, light, {"view": "front", "on": "hero", "size": "face", "move": "still"}, [_person("hero", CASES[place][1])]),
                      _shot(1, 25, 50, place, light, {"view": "front", "on": "all", "size": "room", "move": "still"}, [])]}


def draw(tmp, name, sheet, leads=None, query_leads=None, plain=False):
    """Frames 12 (the face) and 37 (the wide) of a paper, drawn by draw.mjs; leads=None leaves the paper without the field."""
    folder = tmp / name; folder.mkdir(parents=True, exist_ok=True)
    jsfile = folder / "paper.json"; out = folder / "frames"
    body = dict(sheet)
    if leads is not None: body["leads"] = leads
    else: body.pop("leads", None)
    jsfile.write_text(json.dumps(body), encoding="utf-8")
    cmd = ["node", str(S / "draw.mjs"), f"paper={jsfile}", f"out={out}", "from=0", f"to={sheet['frames']}",
           "procs=1", "limit=600", f"w={W}", f"h={H}", "at=12,37"]
    if query_leads is not None: cmd.append(f"leads={query_leads}")
    if plain: cmd.append("pass=0")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=700, cwd=str(ROOT))
    assert r.returncode == 0, (r.stdout + r.stderr)[-1800:]
    return {n: out / f"f{n:05d}.jpg" for n in (12, 37)}


@pytest.fixture(scope="module")
def drawn():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="leads_"))
    got = {}
    for place in CASES:
        sheet = paper(place)
        got[(place, "on")] = draw(tmp, f"{place}_on", sheet, leads=1)
        got[(place, "off")] = draw(tmp, f"{place}_off", sheet, leads=0)
    for place in GROUND:  # (b): the halo off, the pools must stand by themselves
        got[(place, "plain")] = draw(tmp, f"{place}_plain", paper(place), leads=1, plain=True)
    got[("street", "day_on")] = draw(tmp, "street_day_on", paper("street", "day"), leads=1)
    got[("street", "day_off")] = draw(tmp, "street_day_off", paper("street", "day"), leads=0)
    got[("street", "off_query")] = draw(tmp, "street_off_query", paper("street"), query_leads=0)
    return got


def pixels(path):
    return Image.open(path).convert("RGB")


def lum_sat(im):
    lum, sat = [], []
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y]
            lum.append(0.299 * r + 0.587 * g + 0.114 * b)
            mx, mn = max(r, g, b), min(r, g, b)
            sat.append((mx - mn) / mx if mx else 0.0)
    return lum, sat


def head_px(place):
    """The hero's head box in pixels (x0, x1, y0, y1 from the top), from shot.js."""
    x0, x1, y0, y1 = head_box(place)
    return x0 * W, x1 * W, (1 - y1) * H, (1 - y0) * H


def test_subject_keeps_its_colour_and_the_room_steps_back(drawn):
    for place, (light, spot, x, z) in CASES.items():
        on, off = pixels(drawn[(place, "on")][12]), pixels(drawn[(place, "off")][12])
        x0, x1, y0, y1 = head_px(place)
        # the subject: the face below the hairline (the top 55% of the head box is hair, whose light step point 3 moves on purpose)
        mx0, mx1 = x0 + 0.35 * (x1 - x0), x1 - 0.35 * (x1 - x0)
        my0, my1 = y0 + 0.55 * (y1 - y0), y1 - 0.20 * (y1 - y0)
        worst = 0
        po, pf = off.load(), on.load()
        for yy in range(int(my0), int(my1)):
            for xx in range(int(mx0), int(mx1)):
                worst = max(worst, *(abs(int(a) - int(b)) for a, b in zip(po[xx, yy], pf[xx, yy])))
        assert worst < 2, (place, "subject moved by", worst)
        # the room: outside the head box grown by a quarter, ink lines (luminance under 25 in the off picture) left out
        ex0, ex1 = x0 - 0.25 * (x1 - x0), x1 + 0.25 * (x1 - x0)
        ey0, ey1 = y0 - 0.25 * (y1 - y0), y1 + 0.25 * (y1 - y0)
        po2, pf2 = off.load(), on.load()
        agg = {"off": [0.0, 0.0, 0], "on": [0.0, 0.0, 0]}
        for y in range(H):
            for xx in range(W):
                if ex0 <= xx <= ex1 and ey0 <= y <= ey1: continue
                ro, go, bo = po2[xx, y]
                if 0.299 * ro + 0.587 * go + 0.114 * bo < 25: continue
                for tag, px in (("off", po2), ("on", pf2)):
                    r, g, b = px[xx, y]
                    agg[tag][0] += 0.299 * r + 0.587 * g + 0.114 * b
                    agg[tag][1] += max(r, g, b) - min(r, g, b)
                    agg[tag][2] += 1
        (lo_, do_, _), (ln_, dn_, _) = agg["off"], agg["on"]
        lr = ln_ / lo_
        sr = (dn_ / ln_) / (do_ / lo_)   # saturation: colour deviation per unit luminance
        if light == "day":      # inside by day: half of point 1, no night point
            assert 0.84 <= lr <= 0.96 and 0.81 <= sr <= 0.94, (place, round(lr, 3), round(sr, 3))
        elif place == "kitchen":   # inside in the evening: point 1 in full, no night point
            assert 0.74 <= lr <= 0.88 and 0.68 <= sr <= 0.82, (place, round(lr, 3), round(sr, 3))
        else:                   # night outside: point 2's 0.55 ambient on top of point 1 (pools, lit windows and sky unchanged lift the mean)
            assert 0.40 <= lr <= 0.58 and 0.68 <= sr <= 0.82, (place, round(lr, 3), round(sr, 3))


def _norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v]


def project(p, view):
    c, look = view["p"], view["look"]
    f = _norm([look[i] - c[i] for i in range(3)])
    r = _norm([f[1] * 0 - f[2] * 1, f[2] * 0 - f[0] * 0, f[0] * 1 - f[1] * 0])  # f x up, up = (0,1,0)
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    d = [p[i] - c[i] for i in range(3)]
    z = sum(d[i] * f[i] for i in range(3))
    t = math.tan(math.radians(view["fov"] / 2))
    xn = sum(d[i] * r[i] for i in range(3)) / (z * t * 16 / 9)
    yn = sum(d[i] * u[i] for i in range(3)) / (z * t)
    return (xn * 0.5 + 0.5) * (W - 1), (1 - (yn * 0.5 + 0.5)) * (H - 1)


def ground_lum(im, view, point):
    cx, cy = project(point, view)
    px = im.load(); vals = []
    for yy in range(int(cy) - 5, int(cy) + 6):
        for xx in range(int(cx) - 5, int(cx) + 6):
            if 0 <= xx < W and 0 <= yy < H and math.hypot(xx - cx, yy - cy) <= 5:
                r, g, b = px[xx, yy]
                vals.append(0.299 * r + 0.587 * g + 0.114 * b)
    vals.sort()
    return vals[len(vals) // 2] if vals else 0.0


def test_lamp_pools_stand_out_with_the_glow_off(drawn):
    for place, (under, away) in GROUND.items():
        im = pixels(drawn[(place, "plain")][37])
        a, b = ground_lum(im, VIEWS[place], under), ground_lum(im, VIEWS[place], away)
        assert b > 0 and a / b >= 1.8, (place, round(a, 1), round(b, 1), round(a / max(b, 1e-9), 2))


def test_a_night_wide_is_mostly_unlit(drawn):
    for tag, lo, hi in (("on", 0.45, 0.70), ("off", 0.0, 0.45)):
        lum, _ = lum_sat(pixels(drawn[("street", tag)][37]))
        share = sum(1 for v in lum if v <= 50) / len(lum)
        assert lo <= share <= hi, (tag, round(share, 3))


def test_a_day_wide_is_unchanged_by_the_night_point(drawn):
    for place in ("office", "street"):
        on = pixels(drawn[(place, "on" if place == "office" else "day_on")][37])
        off = pixels(drawn[(place, "off" if place == "office" else "day_off")][37])
        assert list(on.getdata()) == list(off.getdata()), place


def test_the_switch_off_is_the_same_bytes(drawn):
    a = drawn[("street", "off")][12].read_bytes()
    b = drawn[("street", "off_query")][12].read_bytes()
    assert a == b
    assert drawn[("street", "on")][12].read_bytes() != a  # and the switch on really does something


def test_hair_runs_in_one_curve_and_the_face_shade_is_a_fifth_to_a_third():
    got = js(r"""
      INK.U.uLeadOn.value = 1;   // as a film's paper with the switch on sets it (paper.js)
      const cam = new THREE.PerspectiveCamera(35, 16/9, 0.05, 200);
      const out = {};
      for (const name of Object.keys(PP.LOOKS)) {
        const f = PP.person(name); f.seed = 0.4; const L = f.look;
        const Q = ACT.DEEDS.idle({fig: f, from: {x: 0, z: 0, yaw: 0}, seed: 0})(0.5);
        f.apply(Q); f.root.updateMatrixWorld(true);
        const eye = f.at('eyes', Q);
        cam.position.set(eye.x, eye.y, eye.z + 3.2); cam.lookAt(eye.x, eye.y - 0.05, eye.z); cam.updateMatrixWorld(true);
        // the face: uSkin's second tone over the visible front of the skull (the shader's own sums, figure.js before())
        const main = f.skull.obj.main; if (main.onBeforeRender) main.onBeforeRender(null, null, cam, null, null);
        const B = main.material.uniforms.uB.value, SKv = main.material.uniforms.uSk.value;
        const st = (a, x) => { const w = Math.max(0.01, 0.002); const t = Math.min(1, Math.max(0, (x - a + w) / (2 * w))); return t * t * (3 - 2 * t); };
        let tot = 0, shaded = 0;
        { const g = f.skull.geo, P = g.getAttribute('position'), N = g.getAttribute('normal');
          const nm = new THREE.Matrix3().getNormalMatrix(f.head.matrixWorld);
          for (let i = 0; i < P.count; i++) { const vL = new THREE.Vector3().fromBufferAttribute(P, i);
            if (vL.z <= 0.01 || vL.y > (f.F.hairline || 0.3)) continue;
            const n = new THREE.Vector3().fromBufferAttribute(N, i).applyMatrix3(nm).normalize();
            const wp = vL.clone().applyMatrix4(f.head.matrixWorld);
            if (n.dot(cam.position.clone().sub(wp).normalize()) < 0.25) continue;
            const q = Math.min(6.999, Math.max(0, (vL.y + 0.02) / 0.06)), fr = q - Math.floor(q), ii = Math.floor(q);
            const p0 = B[Math.max(ii - 1, 0)], p1 = B[ii], p2 = B[Math.min(ii + 1, 7)], p3 = B[Math.min(ii + 2, 7)];
            const b = 0.5 * (2 * p1 + (p2 - p0) * fr + (2 * p0 - 5 * p1 + 4 * p2 - p3) * fr * fr + (3 * p1 - p0 - 3 * p2 + p3) * fr * fr * fr);
            let m = st(b, vL.x * SKv.x + Math.max(0.02 - vL.z, 0) * 1.5);
            const zb = 0.055 - 0.34 * vL.y + 0.45 * Math.max(0.09 - vL.y, 0);
            m = Math.max(m, st(0.03, vL.x * SKv.w) * st(vL.z, zb - (1 - SKv.y) * 0.22) * (SKv.y > 0.01 ? 1 : 0));
            m = Math.max(m, st(0.50, -vL.clone().normalize().y));
            tot++; if (m > 0.5) shaded++; } }
        // the hair: splat its lit step from the front (the shader's sum: dot of the smoothed normal with the key over uTh)
        const cam2 = new THREE.PerspectiveCamera(30, 1, 0.05, 50);
        cam2.position.set(eye.x, eye.y + 0.05, eye.z + 1.1); cam2.lookAt(eye.x, eye.y, eye.z); cam2.updateMatrixWorld(true);
        const key = INK.U.uKeyDir.value.clone().normalize(), hairC = new THREE.Color(L.hair);
        const hcam = new THREE.PerspectiveCamera(30, 1, 0.05, 50);
        hcam.position.copy(cam2.position); hcam.lookAt(eye.x, eye.y, eye.z); hcam.updateMatrixWorld(true);
        const cells = new Map(); let tris = 0;
        const invHead = f.head.matrixWorld.clone().invert();
        f.head.traverse(o => { if (!o.isMesh || o.material?.side === THREE.BackSide) return;
          const g = o.geometry, P = g.getAttribute('position'), N = g.getAttribute('normal'), C = g.getAttribute('aCol'), I = g.index;
          if (!P || !N) return;
          const mw = o.matrixWorld, nm = new THREE.Matrix3().getNormalMatrix(mw);
          const uHair = o.material?.uniforms?.uHair?.value || 0, uLeadOn = INK.U.uLeadOn?.value ?? 1, th = o.material?.uniforms?.uTh?.value ?? 0;
          const centre = new THREE.Vector3(0, 0.2, 0).applyMatrix4(mw);
          const nI = I ? I.count : P.count;
          for (let t = 0; t < nI; t += 3) { const ids = [I ? I.getX(t) : t, I ? I.getX(t + 1) : t + 1, I ? I.getX(t + 2) : t + 2];
            if (C) { const c = new THREE.Color().fromBufferAttribute(C, ids[0]); if (c.getHex() !== hairC.getHex()) continue; }
            else if (!o.userData.hair) continue;
            const cenL = new THREE.Vector3(); ids.forEach(i => cenL.add(new THREE.Vector3().fromBufferAttribute(P, i))); cenL.multiplyScalar(1 / 3);
            const cenH = cenL.clone().applyMatrix4(mw).applyMatrix4(invHead); if (cenH.y < 0.17) continue;
            const cen = cenL.clone().applyMatrix4(mw);
            const nr = new THREE.Vector3().fromBufferAttribute(N, ids[0]).applyMatrix3(nm).normalize();
            const vd = hcam.position.clone().sub(cen).normalize(); if (nr.dot(vd) < 0.2) continue;
            const pr = cen.clone().project(hcam); if (pr.z > 1) continue;
            let nn = nr; if (uHair > 0.5 && uLeadOn > 0.5) nn = nr.clone().lerp(cen.clone().sub(centre).normalize(), 0.8).normalize();
            const lit = nn.dot(key) > th ? 1 : 0;
            const gx = Math.round((pr.x * 0.5 + 0.5) * 95), gy = Math.round((1 - (pr.y * 0.5 + 0.5)) * 71);
            const k = gx + ',' + gy, depth = vd.dot(cen.clone().sub(hcam.position));
            const old = cells.get(k); if (!old || depth < old.depth) cells.set(k, {lit, depth});
            tris++; } });
        const rows = {}; for (const [k, v] of cells) { const [x, y] = k.split(',').map(Number); (rows[y] ||= []).push([x, v.lit]); }
        let trans = [], nrows = 0;
        for (const y in rows) { const a = rows[y].sort((p, q) => p[0] - q[0]); if (a.length < 12) continue; nrows++;
          let tr = 0, prev = null, prevx = -9; for (const [x, lit] of a) { if (prev !== null && x === prevx + 1 && lit !== prev) tr++; prev = lit; prevx = x; } trans.push(tr); }
        out[name] = {faceShare: tot ? +(shaded / tot).toFixed(3) : 0, hairTris: tris, hairRows: nrows,
                     hairTrans: trans.length ? +(trans.reduce((s, v) => s + v, 0) / trans.length).toFixed(2) : 0};
      }
      return out;
    """)
    for name, g in got.items():
        assert 0.20 <= g["faceShare"] <= 0.35, (name, g)
        assert g["hairTrans"] < 3, (name, g)
