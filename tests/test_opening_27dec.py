"""OWN_STOP OPENING CUTS (27 Dec 2026): real pushing cuts for 16:9 and 9:16, no neighbours alike, dur < 6 unchanged, heads and working hands inside each cut's start, middle and end."""
import json, math, pathlib, shutil, subprocess
import pytest

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
STUB = (
    "const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
    "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};"
)
CUTS = [
    (0.00, 1.90), (1.90, 2.90), (2.90, 3.90),
    (3.90, 5.00), (5.00, 6.15), (6.15, 7.30),
    (7.30, 8.32), (8.32, 9.32), (9.32, 10.00),
]


def sample(times, dur=10, upright=False):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    code = (
        STUB
        + f"const M=await import({json.dumps((S / 'own_stop.js').as_uri())});"
        + f"const O=await import({json.dumps((S / 'own.js').as_uri())});"
        + "const base={hero:{x:0,y:0,z:0,yaw:0},nina:{x:0,y:0,z:0,yaw:0},driver:{x:0,y:0,z:0,yaw:0}};"
        + f"const out={json.dumps(times)}.map(t=>{{const r=M.scene({{t,dur:{dur},base,carry:O.carry,upright:{'true' if upright else 'false'}}});"
        + "return {t,camera:r.camera,upright:r.upright,hero:r.people.hero,nina:r.people.nina,"
        + "cup:r.things.china.at,ball:r.things.fetch.at,page:r.things.page.at,detail:!!r.things.detail.show};});"
        + "console.log(JSON.stringify(out));"
    )
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1200:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def basis(c):
    f = [b - a for a, b in zip(c["p"], c["look"])]
    n = math.sqrt(sum(v * v for v in f))
    f = [v / n for v in f]
    w = math.hypot(f[0], f[2]) or 1e-9
    r = [-f[2] / w, f[0] / w]
    u = [-r[1] * f[1], w, r[0] * f[1]]
    return f, r, u, math.tan(math.radians(c["fov"] / 2))


def proj(c, asp, pt):
    f, r, u, t = basis(c)
    d = [a - b for a, b in zip(pt, c["p"])]
    z = sum(a * b for a, b in zip(d, f))
    if z <= 0.05:
        return None
    x = 0.5 + (d[0] * r[0] + d[2] * r[1]) / z / t / asp / 2
    y = 0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / t / 2
    return x, y


def head_pt(p, is_nina=False):
    # World head centre matching brace() and sister() body offsets
    if is_nina:
        return [p["x"] - 0.08, p.get("y", 0.0) + 1.26, p["z"] - 0.08]
    return [p["x"] + 0.09, p.get("y", 0.0) + 1.35, p["z"] - 0.11]


def cam_angle_deg(a, b):
    fa, _, _, _ = basis(a)
    fb, _, _, _ = basis(b)
    dot = max(-1.0, min(1.0, sum(x * y for x, y in zip(fa, fb))))
    return math.degrees(math.acos(dot))


def cam_scale(c):
    d = math.dist(c["p"], c["look"])
    return d * math.tan(math.radians(c["fov"] / 2))


def test_long_opening_has_nine_pushing_cuts_and_no_static_camera():
    for upright in (False, True):
        key = "upright" if upright else "camera"
        pts = []
        for a, b in CUTS:
            pts.extend([a + 0.02, (a + b) / 2, b - 0.02])
        rows = sample(pts, dur=10, upright=upright)
        for i in range(len(CUTS)):
            c0, c1, c2 = rows[3 * i][key], rows[3 * i + 1][key], rows[3 * i + 2][key]
            move = math.dist(c0["p"], c2["p"]) + abs(c0["fov"] - c2["fov"])
            assert move > 0.05, f"cut {i} ({key}) stands still: {c0} -> {c2}"
            assert math.dist(c0["p"], c1["p"]) > 0.01 and math.dist(c1["p"], c2["p"]) > 0.01
        for i in range(len(CUTS) - 1):
            ce = rows[3 * i + 2][key]
            cn = rows[3 * (i + 1)][key]
            jump = math.dist(ce["p"], cn["p"]) + abs(ce["fov"] - cn["fov"])
            assert jump > 0.25, f"no real cut between C{i} and C{i + 1} ({key}): jump={jump:.3f}"
        tail = sample([9.40, 10.20, 10.90], dur=11, upright=upright)
        assert math.dist(tail[1][key]["p"], tail[2][key]["p"]) > 0.02


def test_no_two_neighbouring_cuts_are_alike():
    for upright in (False, True):
        key = "upright" if upright else "camera"
        pts = []
        for i in range(len(CUTS) - 1):
            pts.extend([CUTS[i][1] - 0.02, CUTS[i + 1][0] + 0.02])
        rows = sample(pts, dur=10, upright=upright)
        for i in range(len(CUTS) - 1):
            ca, cb = rows[2 * i][key], rows[2 * i + 1][key]
            deg = cam_angle_deg(ca, cb)
            sa, sb = cam_scale(ca), cam_scale(cb)
            ratio = max(sa / sb, sb / sa)
            assert deg >= 30.0 or ratio >= 4.0 / 3.0, (
                f"{key} C{i}->C{i + 1} too alike: deg={deg:.1f}, ratio={ratio:.2f}"
            )


def test_short_replay_under_6s_is_unchanged():
    rows = sample([0.0, 0.5, 0.9, 1.5, 3.0, 4.0], dur=4, upright=False)
    wide = {"p": [-2.129, 1.073, 0.188], "look": [-1.859, 1.033, 3.06], "fov": 39.8}
    rev = {"p": [-2.001, 0.966, 0.31], "look": [-1.923, 1.037, 3.13], "fov": 39.6}
    assert rows[0]["camera"] == wide and rows[1]["camera"] == wide
    assert rows[0]["upright"] == {**wide, "fov": 78, "look": [-1.939, 1.05, 3]}
    assert rows[2]["camera"]["fov"] == 40 and rows[2]["upright"]["fov"] == 58
    for r in rows[3:]:
        assert r["camera"] == rev
        assert r["upright"] == {**rev, "fov": 78, "look": [-1.939, 1.05, 3]}
    assert all(not r["detail"] for r in rows)


def test_heads_and_named_hands_inside_frame_at_cut_start_mid_end():
    def inside(pt, cam, asp, pad=0.02):
        q = proj(cam, asp, pt)
        return q is not None and pad <= q[0] <= 1.0 - pad and pad <= q[1] <= 1.0 - pad

    for upright, asp in ((False, 16.0 / 9.0), (True, 9.0 / 16.0)):
        key = "upright" if upright else "camera"
        pts = []
        for a, b in CUTS:
            f0 = math.ceil(a * 25)
            f2 = max(f0, math.floor(b * 25) - 1)
            f1 = round((f0 + f2) / 2)
            pts.extend([f0 / 25.0, f1 / 25.0, f2 / 25.0])
        rows = sample(pts, dur=10, upright=upright)
        for ci in range(len(CUTS)):
            for sub in range(3):
                r = rows[3 * ci + sub]
                cam = r[key]
                h_head = head_pt(r["hero"], False)
                n_head = head_pt(r["nina"], True)
                h_l = r["hero"]["hL"][0]["p"]
                n_r = r["nina"]["hR"][0]["p"]
                tag = f"{key} C{ci}[{sub}] t={r['t']:.2f}"
                if ci in (0, 6, 8):
                    assert inside(h_head, cam, asp), f"{tag}: hero head out"
                    assert inside(h_l, cam, asp), f"{tag}: hero hL out"
                    assert inside(n_head, cam, asp), f"{tag}: nina head out"
                    assert inside(n_r, cam, asp), f"{tag}: nina hR out"
                elif ci == 1:
                    knee = [r["hero"]["x"], 0.45, r["hero"]["z"]]
                    assert inside(knee, cam, asp), f"{tag}: hero knee out"
                    assert inside([h_head[0], h_head[1] + 0.2, h_head[2]], cam, asp), f"{tag}: hero head or hair out"      # seen 27 Dec: a man cut off at the neck reads as a fault
                elif ci == 2:
                    assert inside(r["cup"], cam, asp), f"{tag}: cup out"
                    assert inside(r["ball"], cam, asp), f"{tag}: ball out"
                elif ci == 3:
                    assert inside(h_head, cam, asp), f"{tag}: hero face out"
                    if upright:
                        top = proj(cam, asp, [h_head[0], h_head[1] + 0.16, h_head[2]])
                        bot = proj(cam, asp, [h_head[0], h_head[1] - 0.16, h_head[2]])
                        assert top and bot and abs(top[1] - bot[1]) >= 0.25, f"{tag}: upright hero face < 1/4 height"
                elif ci == 4:
                    assert inside(h_head, cam, asp), f"{tag}: hero head out"
                    assert inside(h_l, cam, asp), f"{tag}: hero hL out"
                    assert inside(r["hero"]["fL"]["p"], cam, asp), f"{tag}: walking shoe out"
                elif ci == 5:
                    assert inside(n_head, cam, asp), f"{tag}: nina face out"
                    if upright:
                        top = proj(cam, asp, [n_head[0], n_head[1] + 0.16, n_head[2]])
                        bot = proj(cam, asp, [n_head[0], n_head[1] - 0.16, n_head[2]])
                        assert top and bot and abs(top[1] - bot[1]) >= 0.25, f"{tag}: upright nina face < 1/4 height"
                elif ci == 7:
                    assert r["detail"], f"{tag}: insert missing"
                    assert inside(h_head, cam, asp), f"{tag}: hero head out"
                    assert inside(h_l, cam, asp), f"{tag}: hero hL out"
                    assert inside(n_head, cam, asp), f"{tag}: nina head out"
