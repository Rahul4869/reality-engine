"""THE FOUR MENDS OF THE RECORDED DEEDS (26 Dec 2026): comfort is a real hug, nobody in the picture is a statue,
a stop has weight, and who walks up to another stops beside him; and every new deed's name is known to the
writer's list and to actions.js. Node runs the figures' numbers, no browser."""
import json, math, pathlib, shutil, subprocess
import pytest
from whatifs import stagerows as SR, stagewrite as SW
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
NEW = ("pull_resist", "quarrel", "comfort", "stumble_into", "cry", "laugh", "scared", "walk_rec")

def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    stub = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    code = (stub + f"const A=await import({json.dumps((S / 'actions.js').as_uri())}); const SH=await import({json.dumps((S / 'shot.js').as_uri())});"
            f" const PP=await import({json.dumps((S / 'people.js').as_uri())}); const FF=await import({json.dumps((S / 'figure.js').as_uri())});"
            f" const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])

def fig_look(k, name):
    return js("const f = new FF.Figure({...PP.LOOKS.you, k: D.k, name: D.name, headK: D.k < 0.8 ? 1.12 : 1}); return {eyeY: f.eyeY, k: f.k, D: f.D}", k=k, name=name)

# ------------------------------------------------------------------ 1. comfort is a real hug
def _comfort(own_k, partner_k, dist, role="b"):
    """Both figures built by the stage (a real Figure for the joints), partner at (0,2) facing the walker."""
    return js(r"""
      const own = new FF.Figure({...PP.LOOKS.you, k: D.ownK, name: 'own', headK: D.ownK < 0.8 ? 1.12 : 1});
      const partnerEye = new FF.Figure({...PP.LOOKS.you, k: D.partK, name: 'partner', headK: D.partK < 0.8 ? 1.12 : 1}).eyeY;
      const from = {x: -D.dist, z: 2, yaw: Math.PI / 2};
      const fn = A.DEEDS.comfort({from, target: [0, partnerEye, 2], role: D.role, fig: own, seed: 2});
      const v3 = p => [p.x, p.y, p.z], rows = [];
      for (let n = 0; n <= 80; n++) { const t = n / 25, P = fn(t), J = own.joints(P);
        rows.push({t, x: P.x, z: P.z, lean: P.lean, dy: P.dy, hy: P.hy || 0,
          chest: v3(own.at('chest', P)), eyes: v3(own.at('eyes', P)),
          shL: J.armL.sh.toArray().map(v => v * own.k), elL: J.armL.el.toArray().map(v => v * own.k), wrL: J.armL.wr.toArray().map(v => v * own.k),
          shR: J.armR.sh.toArray().map(v => v * own.k), elR: J.armR.el.toArray().map(v => v * own.k), wrR: J.armR.wr.toArray().map(v => v * own.k),
          handL: v3(own.at('handL', P)), handR: v3(own.at('handR', P)), fL: P.fL.p, fR: P.fR.p}); }
      return {rows, d: fn.d, partnerEye, ownK: D.ownK, partK: D.partK};
    """, ownK=own_k, partK=partner_k, dist=dist, role=role)

def _dist(a, b): return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
def _elbow_bend(sh, el, wr):
    u = [el[i] - sh[i] for i in range(3)]; v = [wr[i] - el[i] for i in range(3)]
    lu, lv = math.sqrt(sum(x * x for x in u)), math.sqrt(sum(x * x for x in v))
    return math.degrees(math.acos(max(-1, min(1, sum(x * y for x, y in zip(u, v)) / (lu * lv)))))

def test_comfort_is_a_real_hug_for_equal_tall_and_child_pairs():
    for own_k, part_k in ((1.0, 1.0), (1.10, 0.62), (0.62, 1.05)):
        g = _comfort(own_k, part_k, 1.3)
        rows = {round(r["t"], 2): r for r in g["rows"]}
        for t in (2.0, 2.52, 3.0):
            r = rows[t]
            # chest close to chest: his chest point near the partner's middle, not through it
            dc = _dist(r["chest"][:1] + r["chest"][2:], [0, 2])
            assert 0.10 < dc < 0.45 * (own_k + part_k) / 2 + 0.12, (own_k, part_k, t, dc, r["chest"])
            # both arms wrap: hands on the partner (beside or behind the torso, never inside it), elbows bent
            for side in ("L", "R"):
                hand = r["wr" + side]          # the wrist the deed puts on him (the palm lies flat from there)
                # partner at (0,2) facing -x: his coat's half width and depth at the hand's height (figure.js rows)
                latz = hand[2] - 2
                yl = hand[1] / part_k
                pts = [(0.25, 0.20, 0.19), (0.60, 0.17, 0.14), (0.745, 0.155, 0.13), (1.05, 0.16, 0.125), (1.30, 0.13, 0.11)]
                hw = next((b[1] for a, b in zip(pts, pts[1:]) if a[0] <= yl <= b[0]), pts[-1][1] if yl > pts[-1][0] else pts[0][1])
                hd = next((b[2] for a, b in zip(pts, pts[1:]) if a[0] <= yl <= b[0]), pts[-1][2] if yl > pts[-1][0] else pts[0][2])
                inside = (latz / (hw * part_k)) ** 2 + ((hand[0]) / (hd * part_k)) ** 2
                assert inside > 0.9, (own_k, part_k, side, t, hand, inside)      # outside the coat, on it or round it
                assert 0.55 * part_k < hand[1] < 1.45 * part_k + 0.06, (own_k, part_k, side, t, hand)
                assert _elbow_bend(r["sh" + side], r["el" + side], r["wr" + side]) > 22, (own_k, part_k, side, t, "arm straight")
            # head beside the other's head (same height) or against his chest (a child): never through him
            assert abs(r["eyes"][2] - 2) > 0.07 * own_k, (own_k, part_k, t, r["eyes"])
            if abs(own_k - part_k) < 0.3:
                assert _dist([r["eyes"][0], r["eyes"][2]], [0, 2]) > 0.13 * (own_k + part_k) / 2, (own_k, part_k, t, r["eyes"])
            else:
                assert r["eyes"][0] > -0.17 * part_k, (own_k, part_k, t, r["eyes"])
        # held: still the hug a second later, hands and feet planted, nothing jumping frame to frame
        a, b = rows[2.0], rows[3.0]
        assert _dist(a["handL"], b["handL"]) < 0.03 and _dist(a["handR"], b["handR"]) < 0.03, (own_k, part_k)
        assert a["fL"] == b["fL"] and a["fR"] == b["fR"], (own_k, part_k)      # planted feet do not slide in the hold
        seq = [rows[round(n / 25, 2)] for n in range(50, 76)]
        for x, y in zip(seq, seq[1:]):
            assert _dist(x["handL"], y["handL"]) <= 0.012 and _dist(x["handR"], y["handR"]) <= 0.012, (own_k, part_k, x["t"])

def test_the_comforted_one_leans_in():
    g = _comfort(0.62, 1.05, 1.1, role="a")
    rows = {round(r["t"], 2): r for r in g["rows"]}
    assert rows[2.52]["lean"] > rows[0.2]["lean"] + 0.06, (rows[0.2]["lean"], rows[2.52]["lean"])

# ------------------------------------------------------------------ 2. nobody is a statue
def _reactions(seed):
    return js(r"""
      const plan = [[{person: 'hero', action: 'hit', at: 0, t0: 1.0, d: 1.0, hit: 1.4}],
                    [{person: 'nina', action: 'idle', at: 0, t0: 0, d: 4, hit: 9}],
                    [{person: 'grubb', action: 'listen', at: 0, t0: 0, d: 4, hit: 9}]];
      const o = {seed: D.seed, hitOf: p => p.hit, aimOf: () => [1, 1.3, 0]};
      const scan = w => { const got = []; for (let n = 0; n <= 100; n++) { const t = n / 25, r = SH.reactionFor(plan, w, t, o); if (r) got.push({t, k: r.k, delayF: r.delayF, hand: r.hand}); } return got; };
      return {one: scan(1), two: scan(2), held: SH.reactionFor(plan, 1, 2.0, {...o, held: true}),
              active: SH.reactionFor([plan[0], [{person: 'nina', action: 'talk', at: 0, t0: 0, d: 4, hit: 9}], plan[2]], 1, 2.0, o)};
    """, seed=seed)

def test_nobody_in_the_picture_is_a_statue_and_a_held_shot_stays_still():
    seen = []
    for seed in (1.0, 2.7, 4.4, 6.1, 8.9):
        g = _reactions(seed)
        for who in ("one", "two"):
            got = g[who]; assert got, (seed, who)
            first = got[0]; assert 4 <= first["delayF"] <= 10, (seed, who, first)
            assert abs(first["t"] - (1.4 + first["delayF"] / 25)) < 1e-9, (seed, who, first)
            at = {round(r["t"], 2): r for r in got}
            assert at[round(first["t"] + 6 / 25, 2)]["k"] > 0.99, (seed, who, first)          # there in five frames
            assert at[3.48]["k"] == 1 and at[4.0]["k"] == 1, (seed, who, "did not stay there")  # then he stays, no sway back
            seen.append((first["delayF"], first["hand"]))
        assert g["held"] is None, seed                                                        # a held picture: perfectly still
        assert g["active"] is None, seed                                                      # his own deed goes first
    assert len(set(seen)) >= 3, seen                                                          # different for each person/seed
    paper = (S / "paper.js").read_text(encoding="utf-8")
    assert "reactionFor(PLAN" in paper and "stopBeside(" in paper      # the helper is what paper.js actually calls

# ------------------------------------------------------------------ 3. a stop has weight
def _gait(name, dist=2.2):
    return js(r"""
      const fn = A.DEEDS[D.name]({from: {x: 0, z: 0, yaw: 0}, to: {x: 0, z: D.dist}, seed: 1});
      const rows = []; for (let n = 0; n <= Math.ceil((fn.d + 0.6) * 25); n++) { const t = n / 25, P = fn(t); rows.push({t, x: P.x, z: P.z, lean: P.lean, fL: P.fL.p, fR: P.fR.p}); }
      return {rows, d: fn.d};
    """, name=name, dist=dist)

def _carry(rows):
    """(landing second, metres carried past the stood destination, metres settled back to it) along +z."""
    last = 0
    for a, b in zip(rows, rows[1:]):
        if _dist(a["fL"], b["fL"]) > 1e-9 or _dist(a["fR"], b["fR"]) > 1e-9: last = b["t"]
    at = {round(r["t"], 2): r for r in rows}
    def s(t): return at[round(t, 2)]["z"]
    final = rows[-1]["z"]
    peak_t = max((round(last + n / 25, 2) for n in range(0, 8)), key=lambda t: s(t) if round(t, 2) in at else -9)
    return last, s(peak_t) - final, s(peak_t) - s(round(last + 12 / 25, 2)), at

def test_a_stop_has_weight_stronger_out_of_a_run():
    carry = {}
    for name in ("walk", "run", "walk_rec"):
        g = _gait(name); last, on, back, at = _carry(g["rows"]); carry[name] = on
        assert on >= (0.016 if name == "run" else 0.006), (name, last, on)
        assert back >= 0.5 * on, (name, last, on, back)                 # then he settles back
        foot = "fL" if _dist(at[round(last, 2)]["fL"], at[round(last + 2 / 25, 2)]["fL"]) <= _dist(at[round(last, 2)]["fR"], at[round(last + 2 / 25, 2)]["fR"]) else "fR"
        seq = [r for r in g["rows"] if r["t"] >= last - 1e-9]
        assert all(_dist(a[foot], b[foot]) < 1e-9 for a, b in zip(seq, seq[1:])), (name, "braking foot slides")
        steps = [abs(b["z"] - a["z"]) for a, b in zip(seq, seq[1:]) if b["t"] <= last + 10 / 25 + 1e-9]
        assert max(steps, default=0) <= 0.0135, (name, max(steps, default=0))   # no jump while he settles
    assert carry["run"] > 1.3 * carry["walk"], carry

# ------------------------------------------------------------------ 4. stops beside him
def test_who_walks_up_to_another_stops_beside_him():
    end = js(r"""
      const go = (name, beside) => { const fn = A.DEEDS[name]({from: {x: -1.5, z: 2.6, yaw: Math.atan2(1.5, -0.6)}, to: {x: 0, z: 2}, seed: 1, ...(beside ? {beside: {x: 0, z: 2, k: 1, axis: [1, 0]}} : {})});
        const P = fn(fn.d + 0.5); return {x: P.x, z: P.z}; };
      return {walk: go('walk', true), run: go('run', true), plain: go('walk', false)};
    """)
    for name in ("walk", "run"):
        e = end[name]
        assert abs(e["x"]) >= 0.36, (name, e)                            # never nose to nose: an arm's length apart
        assert 0.7 <= _dist([e["x"], e["z"]], [0, 2]) <= 0.95, (name, e)
        assert abs(e["z"] - 2) <= 0.4, (name, e)                        # beside him, not in front of him
        overlap = max(0.0, 0.36 - abs(e["x"])) / 0.36                   # front camera: share of the other's width covered
        assert overlap <= 0.2, (name, e, overlap)
    assert _dist([end["plain"]["x"], end["plain"]["z"]], [0, 2]) < 0.12, end   # without the rule he ends on top of him

def test_he_stops_on_the_side_he_comes_from_unless_somebody_stands_there():
    got = js(r"""
      const other = {x: 0, z: 2, k: 1}, side = (from, others) => SH.stopBeside({x: 0, z: 2, k: 1}, other, [1, 0], others, from).sign, end = x0 => { const fn = A.DEEDS.run({from: {x: x0, z: 2.1, yaw: x0 < 0 ? Math.PI / 2 : -Math.PI / 2}, to: {x: 0, z: 2}, seed: 1, beside: {x: 0, z: 2, k: 1, axis: [1, 0]}}); return fn(fn.d + 0.5); };
      return {left: side({x: -2, z: 2}, [other]), right: side({x: 2, z: 2}, [other]), taken: side({x: -2, z: 2}, [other, {x: -0.8, z: 2}]), ends: [end(-2.5), end(2.5)].map(P => ({x: P.x, yaw: P.yaw}))};
    """)
    assert (got["left"], got["right"], got["taken"]) == (-1, 1, 1), got      # never through him to the far side
    assert got["ends"][0]["x"] < -0.3 and got["ends"][1]["x"] > 0.3, got
    assert math.sin(got["ends"][0]["yaw"]) > 0.8 and math.sin(got["ends"][1]["yaw"]) < -0.8, got      # and he looks at him, not away

# ------------------------------------------------------------------ 5. the names
def test_every_new_deed_is_known_to_the_writers_list_and_to_actions():
    assert all(n in SR.ACTIONS for n in NEW), [n for n in NEW if n not in SR.ACTIONS]
    assert js(f"return {json.dumps(list(NEW))}.filter(n => !A.DEEDS[n])") == []
    assert "walk_rec" in SR.GOES
    for n in NEW:
        line = SR.DEED_LINES[n]
        assert any(ch.isdigit() for ch in line) and ("one person" in line or "two people" in line), (n, line)
    prompt = SW.shots_system({"hero", "nina"})
    assert all(n in prompt for n in NEW) and all(SR.DEED_LINES[n].split(":")[0] + ":" in prompt for n in NEW)

def test_an_old_word_for_these_deeds_is_read_as_the_new_one():
    lines = [{"say": "one two three four five six", "who": "hero", "place": "street"}]
    rooms = [{"place": "street", "set": "street"}]
    def acted(action, **k):
        row = {"line": 0, "word": 0, "kind": "scene", "place": "street", "light": "day",
               "camera": {"view": "front", "on": "hero", "size": "whole", "move": "still"},
               "who": [{"person": "hero", "spot": "c", "to_spot": k.get("to_spot"), "action": action, "target": k.get("target"), "faces": None, "face": "calm", "holds": None}],
               "things": [], "insert": None, "beats": [], "wants": "x", "sound": ""}
        return SW.norm(row, lines, rooms, {"hero"})["who"][0]
    assert acted("hug", target="nina")["action"] == "comfort"          # comforting -> comfort
    assert acted("pull", target="nina")["action"] == "pull_resist"     # pulling -> pull_resist
    assert acted("cry_c3")["action"] == "cry" and acted("laugh_c3")["action"] == "laugh"
    assert acted("walk_rec", to_spot="e")["to_spot"] == "e"            # walk_rec goes somewhere, like walk
    assert json.loads(json.dumps(SR.DEED_LINES))                          # plain words only, for the writer
