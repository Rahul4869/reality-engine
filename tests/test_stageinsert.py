"""THE STAGE'S FLAT PICTURES AND WHAT THE DRAWER NOTES (26 Dec 2026): whatifs/stage/insert.js draws a number, a note, a dial; the film's check (comiccheck.insert_faults) refuses words in the lowest fifth, which is the captions'. Sums only: node runs them on a canvas that only takes notes."""
import json, pathlib, subprocess
import pytest
from whatifs import comiccheck as CC

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
CANVAS = """
let M = [1, 0, 0, 1, 0, 0], st = [], out = []; const mul = (a, b) => [a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[2]+a[2]*b[3], a[1]*b[2]+a[3]*b[3], a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5]];
const px = () => +String(o.font).match(/(\\d+)px/)[1], o = { font: '10px x', save() { st.push(M); }, restore() { M = st.pop(); }, setTransform(...a) { M = a; }, translate(x, y) { M = mul(M, [1, 0, 0, 1, x, y]); }, scale(x, y) { M = mul(M, [x, 0, 0, y, 0, 0]); }, rotate(r) { M = mul(M, [Math.cos(r), Math.sin(r), -Math.sin(r), Math.cos(r), 0, 0]); },
  measureText: s => ({ width: String(s).length * px() * 0.46 }), fillText(s, x, y) { const w = String(s).length * px() * 0.23, h = px() * 0.45; for (const [i, j] of [[-w, -h], [w, -h], [-w, h], [w, h]]) out.push([M[0]*(x+i)+M[2]*(y+j)+M[4], M[1]*(x+i)+M[3]*(y+j)+M[5]]); } };
const g = new Proxy(o, { get: (t, k) => k in t ? t[k] : () => {}, set: (t, k, v) => { t[k] = v; return true; } });
"""


def node(code):
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


@pytest.mark.parametrize("what,text", [("note", "NOBODY MOVES"), ("note", "THE ONE WITH THE LAST WORD WINS THE WHOLE KITCHEN TONIGHT"), ("number", "11 minutes"), ("number", "3 days"), ("number", "$400 a month"), ("number", "87 %"), ("number", "310 km/h"), ("number", "7"), ("dial", "87 %"), ("clock", "0:45 last flight"), ("clock", "23:59"),
                                       ("phone", "I am outside"), ("sign", "AIRPORT"), ("map", "London to Oslo"), ("list", "one; two; three; four; five"), ("photo", "ONE PHOTO LEFT")])
def test_no_words_of_a_flat_picture_stand_where_the_captions_do(what, text):
    got = node(CANVAS + f"const I = await import({json.dumps((S / 'insert.js').as_uri())}); for (const n of [0, 1]) I.draw(g, 1920, 1080, {{ what: {json.dumps(what)}, text: {json.dumps(text)} }}, 9, 10, n); console.log(JSON.stringify(out));")
    assert (got or (what, text) == ("clock", "23:59")) and all(y <= CC.TEXT_FLOOR * 1080 and y >= 20 and 20 <= x <= 1900 for x, y in got), (max(y for _x, y in got), min(y for _x, y in got))


@pytest.mark.parametrize("p,yes", [({"action": "idle"}, False), ({"action": "talk"}, False), ({"action": "idle", "holds": "note"}, True), ({"action": "point"}, True), ({"action": "stick_note"}, True), ({"action": "write"}, True), ({"action": "walk"}, False)])
def test_whose_hand_is_at_work_is_looked_for_in_the_picture_too(p, yes):
    assert node(f"import {{ works }} from {json.dumps((S / 'shot.js').as_uri())}; console.log(works({json.dumps(p)}))") is yes


def test_a_scene_with_rain_is_built_wet_and_no_list_is_called():
    """street and square keep their streaks of rain in a LIST named K.rain: calling it stopped the drawing of the whole scene."""
    code = (S / "paper.js").read_text(encoding="utf-8")
    assert "K.rain(" not in code and "weather: P.shots.some(s => s.light === 'rain') ? 'wet' : 'dry'" in code
    cat = json.loads((S / "places.json").read_text(encoding="utf-8"))
    assert {n for n, e in cat.items() if "rain" in e["lights"]} == {f.stem[6:] for f in S.glob("place_*.js") if "weather(o)" in f.read_text(encoding="utf-8")} == {"car", "coffee", "kitchen", "rooftop", "runway", "square", "street"}
