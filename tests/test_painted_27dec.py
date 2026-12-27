"""A ROW DRAWN FROM A PAINTED PICTURE (27 Dec 2026): whatifs/stage/painted.js lays one to four files over each other and moves them hard; the stage row stays under it. Sums only: node runs the drawing on a counting canvas. See docs/CURRENT/SYSTEM.md."""
import json, pathlib, subprocess
import pytest
from whatifs import stagerows as SR, stagewrite as SW

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
CANVAS = """
let M = [1,0,0,1,0,0], st = [], ops = []; const mul = (a, b) => [a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[2]+a[2]*b[3], a[1]*b[2]+a[3]*b[3], a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5]];
const o = { font: '10px x', globalAlpha: 1, save() { st.push([M, o.globalAlpha]); }, restore() { [M, o.globalAlpha] = st.pop(); }, setTransform(...a) { M = a; }, translate(x, y) { M = mul(M, [1,0,0,1,x,y]); }, scale(x, y) { M = mul(M, [x,0,0,y,0,0]); },
  rotate(r) { M = mul(M, [Math.cos(r),Math.sin(r),-Math.sin(r),Math.cos(r),0,0]); }, measureText: s => ({ width: String(s).length * +String(o.font).match(/(\\d+)px/)[1] * 0.46 }),
  drawImage(im, x, y, w, h) { ops.push({ im: im.n, a: o.globalAlpha, box: [[x,y],[x+w,y],[x,y+h],[x+w,y+h]].map(([i, j]) => [M[0]*i+M[2]*j+M[4], M[1]*i+M[3]*j+M[5]]) }); },
  fillText(s, x, y) { ops.push({ text: String(s), at: [M[0]*x+M[2]*y+M[4], M[1]*x+M[3]*y+M[5]] }); }, stroke() { ops.push({ line: 1 }); }, fill() { ops.push({ line: 1 }); } };
const g = new Proxy(o, { get: (t, k) => k in t ? t[k] : () => {}, set: (t, k, v) => { t[k] = v; return true; } }), im = n => ({ n, width: 1672, height: 941 });
"""


def frames(p, d=2.0, n=1, size=(1920, 1080)):
    """What each frame of a row of d seconds lays on the canvas."""
    code = CANVAS + f"const P = await import({json.dumps((S / 'painted.js').as_uri())}), p = {json.dumps(p)}, L = Array.from({{ length: {n} }}, (_, i) => im(i)), all = []; for (let f = 0; f < {round(d * 25)}; f++) {{ ops = []; P.draw(g, {size[0]}, {size[1]}, p, L, f / 25, {d}, 3); all.push(ops); }} console.log(JSON.stringify(all));"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


mid = lambda op: sum(x for x, _y in op["box"]) / 4
wide = lambda op: op["box"][1][0] - op["box"][0][0]
pics = lambda f: [x for x in f if "box" in x]


@pytest.mark.parametrize("move", ["hold", "push", "pull", "parallax", "shake", "whip"])
@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920)])
def test_no_edge_of_a_painting_is_ever_seen(move, size):
    for p in ({"file": "a.png", "move": move, "hit": 0.4}, {"layers": ["a.png", "b.png", "c.png"], "move": move, "hit": 0.0, "from": [0.1, 0.1, 1.0], "to": [0.9, 0.9, 1.5]}):
        for k, f in enumerate(frames(p, n=len(p.get("layers", [1])), size=size)):
            assert pics(f), k
            for x in pics(f):
                X, Y = zip(*x["box"]); assert min(X) <= 0.5 and max(X) >= size[0] - 0.5 and min(Y) <= 0.5 and max(Y) >= size[1] - 0.5, (move, k, x)


def test_what_is_near_moves_more_than_what_is_far():
    a = frames({"layers": ["a.png", "b.png", "c.png"], "move": "parallax"}, n=3); go = [abs(mid(pics(a[-1])[i]) - mid(pics(a[0])[i])) for i in range(3)]
    assert go[0] < go[1] < go[2] and go[2] - go[0] > 40, go
    a = frames({"layers": ["a.png", "b.png", "c.png"], "move": "push"}, n=3); grow = [wide(pics(a[-1])[i]) / wide(pics(a[0])[i]) for i in range(3)]; assert grow[0] < grow[1] < grow[2] and grow[2] > 1.2, grow


def test_a_push_is_hard_most_of_its_way_in_the_first_third_and_it_never_stands():
    w = [wide(pics(f)[0]) for f in frames({"file": "a.png", "move": "push"}, d=3.0)]; assert (w[25] - w[0]) / (w[-1] - w[0]) > 0.6 and all(b > a for a, b in zip(w, w[1:]))
    w = [wide(pics(f)[0]) for f in frames({"file": "a.png", "move": "hold"}, d=3.0)]; assert all(b > a for a, b in zip(w, w[1:])) and w[-1] / w[0] < 1.06


def test_a_hit_shakes_the_picture_and_draws_its_ring_only_from_its_own_second():
    p = {"file": "a.png", "move": "hold", "hit": 0.8, "at": [0.6, 0.4]}; a = frames(p); m = [mid(pics(f)[0]) for f in a]; step = [abs(y - x) for x, y in zip(m, m[1:])]
    lines = [sum("line" in x for x in f) for f in a]; assert max(step[:18]) < 1 and max(step[19:26]) > 12 and max(step[-8:]) < 1, step
    assert not any(lines[:20]) and lines[21] > 8 and lines[-1] == 0
    calm = frames(dict(p, effects=False)); assert not any("line" in x for f in calm for x in f), "a serious moment has no drawn burst"


def test_the_words_of_the_note_lie_on_the_picture_and_go_with_it():
    p = {"file": "a.png", "move": "push", "note": {"text": "NOBODY MOVES", "at": [0.64, 0.35, 0.12, 0.16], "tilt": -8}}; a = frames(p)
    for f in a: assert "".join(x["text"] for x in f if "text" in x).replace(" ", "") == "NOBODYMOVES"
    q = lambda f: [x for x in f if "text" in x][0]["at"]; b = lambda f: pics(f)[0]["box"][0]
    share = lambda f: (q(f)[0] - b(f)[0]) / wide(pics(f)[0]); assert abs(share(a[0]) - share(a[-1])) < 0.002 and abs(q(a[0])[0] - q(a[-1])[0]) > 5


def test_the_same_second_is_the_same_picture_whoever_draws_it():
    p = {"file": "a.png", "move": "shake", "hit": 0.2}; assert frames(p) == frames(p)


def test_a_whip_comes_in_smeared_and_is_clear_after_five_frames():
    n = [len(pics(f)) for f in frames({"file": "a.png", "move": "whip"})]; assert n[0] > 3 and set(n[6:]) == {1}


ROW = {"line": 0, "word": 0, "kind": "scene", "place": "street", "set": "street", "light": "day", "camera": {"view": "front", "size": "whole", "on": "hero", "move": "still"}, "who": [], "things": [], "insert": None, "beats": [], "wants": "", "sound": ""}


def test_a_row_keeps_a_painting_the_drawer_can_read_and_loses_every_other():
    good = {"layers": ["o1_back.png", "o1_front.webp"], "move": ["push", "shake"], "from": [0.5, 0.5, 1.0], "to": [0.6, 0.4, 1.3], "hit": 0.0, "at": [0.6, 0.4], "note": {"text": "NOBODY MOVES", "at": [0.6, 0.35, 0.12, 0.16], "tilt": -8}, "effects": False}
    assert SR.clean(dict(ROW, painted=good))["painted"] == good and SR.clean(dict(ROW, painted={"file": "a.jpg"}))["painted"] == {"file": "a.jpg", "move": "push"}
    for bad in (None, "a.png", {}, {"file": "../x.png"}, {"file": "a.exe"}, {"layers": []}, {"layers": ["a.png"] * 5}, {"file": "a.png", "layers": ["b.png"]}): assert "painted" not in SR.clean(dict(ROW, painted=bad)), bad
    got = SR.clean(dict(ROW, painted={"file": "a.png", "move": "fly", "from": [1, 2], "hit": -1, "at": ["x", 1], "note": {"text": "", "at": [0, 0, 0, 0]}, "more": 1}))["painted"]; assert got == {"file": "a.png", "move": "push"}
    r = SW.norm(dict(ROW, painted=good), [{"say": "a b", "who": "", "place": "street"}], [{"place": "street", "set": "street"}], set()); assert r["painted"] == good


def test_the_stage_row_stands_in_when_a_file_is_missing_and_a_painted_row_is_never_held_or_dived():
    code = f"const P = await import({json.dumps((S / 'painted.js').as_uri())}); const s = [{{ painted: {{ file: 'a.png' }}, held: [[0, 5]], protect: [[1, 2, []]] }}, {{ painted: {{ layers: ['a.png', 'b.png'] }}, held: [[7, 9]] }}, {{ held: [[1, 2]] }}], lost = []; const got = await P.load(s, async n => n === 'a.png' ? {{ n }} : null, x => lost.push(x)); console.log(JSON.stringify({{ s, got: got.map(x => x && x.map(y => y.n)), lost }}));"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]; r = json.loads(r.stdout)
    assert r["got"] == [["a.png"], None, None] and r["lost"] == ["row 1: b.png"] and "held" not in r["s"][0] and "protect" not in r["s"][0] and r["s"][1]["held"] == [[7, 9]] and "painted" not in r["s"][1]
    page = (S / "paper.js").read_text(encoding="utf-8"); assert "PAINT.load(" in page and page.index("PAINT.draw(") < page.index("const c0 = hold || lens(s, i, t)") and "s.kind === 'insert' || PIX[i] ? null : diving" in page
    assert "'/painted/'" in (S / "draw.mjs").read_text(encoding="utf-8")
