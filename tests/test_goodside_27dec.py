"""THE GOOD SIDE OF A SCENE (K12, 27 Dec 2026): a run of rows that keeps one side is filmed from the view of its place with the fewest faults (whatifs/stage/shot.js goodSides, laid by paper.js before the first frame).
Sums only, no browser: node runs them, with the real bus. The last test draws it, where a browser is."""
import copy, json, os, pathlib, shutil, subprocess
import pytest
from whatifs import comicstage as CG, talk as TK
from tests.test_comicstage import ROWS, clock, drawn      # noqa: F401  (drawn is a fixture)

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
BROWSERS = ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
# the bus: two beside each other at the middle door and in the aisle, 1.3 m apart. From "front" the camera stands under them and looks 33 degrees up at the ceiling; "left" has no fault.
AT = {"hero": "mid_door", "nina": "aisle2"}

JS = """
import * as S from %(shot)s;
const D = %(data)s;
const stub = () => new Proxy(function () {}, { get: (t, k) => k === 'width' ? 0 : k === 'measureText' ? () => ({ width: 100 }) : k === Symbol.toPrimitive ? () => 0 : stub(), set: () => true, apply: () => stub() });
globalThis.document = { createElement: () => ({ width: 1, height: 1, getContext: () => stub(), style: {}, addEventListener() {} }) };
const bus = (await import(D.dir + '/place_bus.js')).place(), views = D.views || bus.views, spots = D.spots || bus.spots;
const marks = (s, n) => Object.fromEntries(s.who.map(p => { const a = { ...spots[p.spot], ...n?.[p.person] }, b = p.to_spot && spots[p.to_spot]; return [p.person, { x: a.x, z: a.z, k: 1, eye: 1.49, ...(b ? { to: { x: b.x, z: b.z } } : {}) }]; }));
const look = rows => { const N = S.nearPlan(rows, spots, views, {}); return rows.map((s, i) => s.kind === 'insert' ? null : { row: s, cam: s.camera, people: marks(s, N.at[i]), things: {}, say: [] }); };
const blocks = D.wall === 'all' ? () => true : D.wall === 'nina' ? (c, a, b) => c.p[0] < 0 && b[2] > 2.4 : null;
const run = (shots, b = blocks) => { const got = S.goodSides(shots, spots, views, look, 16 / 9, b); return { got, views: shots.map(s => s.camera?.view ?? null), shots }; };
const cams = (shots, b = blocks) => { const L = look(JSON.parse(JSON.stringify(shots))), P = S.picks(L, views, 16 / 9, b); return L.map((s, i) => s && S.camera(s.cam, views, s.people, {}, 16 / 9, 0, null, P[i])); };
console.log(JSON.stringify(await (async () => { %(body)s })()));
"""


def js(body, **data):
    code = JS % {"shot": json.dumps((S / "shot.js").as_uri()), "data": json.dumps(dict(data, dir=S.as_uri())), "body": body}
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


def row(on="all", view="front", people=AT, size="waist", who=None, **more):
    who = list(people) if who is None else who
    return dict({"kind": "scene", "place": "bus", "set": "bus", "camera": {"view": view, "on": on, "size": size, "move": "still"}, "who": [{"person": n, "spot": people[n]} for n in who]}, **more)


def card(): return {"kind": "insert", "place": "bus", "set": "bus", "insert": {"what": "note", "text": "ONE"}, "camera": {"view": "front", "on": "all", "size": "thing", "move": "still"}, "who": []}


def one(*shots, **data): return js("return run(D.shots);", shots=list(shots), **data)


def test_the_bus_with_two_beside_each_other_is_filmed_from_its_good_view():
    shots = [row()]
    got = js("const before = cams(D.shots), out = run(D.shots); const up = c => Math.atan2(c.look[1] - c.p[1], Math.hypot(c.look[0] - c.p[0], c.look[2] - c.p[2])) * 180 / Math.PI;"
             " return { views: out.views, got: out.got, was: up(before[0]), now: up(cams(out.shots)[0]) };", shots=shots)
    assert abs(got["now"]) < 10, got      # the front no longer looks up under the chin (join54), it has another fault: the side is still the better one
    assert got["views"] == ["left"] and got["got"]["faulty"] == 0 and got["got"]["moved"] == [{"row": 0, "last": 0, "from": "front", "to": "left"}]


def test_the_writers_view_is_kept_when_it_is_good():
    shots = [row(view="left"), row("nina", view="left")]
    got = one(*shots)
    assert got["shots"] == shots and got["got"]["moved"] == [] and got["got"]["faulty"] == 0      # not a word of them is touched


def test_the_whole_run_changes_together_never_one_row_of_it():
    """The second row has no fault from the front by itself; it goes with the first."""
    lone = row("nina", who=["nina"])      # nina alone: with the hero 1.3 m in front of her face the front view is faulty since the face law (L292, the new face law of join step 23; do not turn this back)
    assert one(lone)["views"] == ["front"]
    got = one(row(), row("nina", who=["nina"]))
    assert got["views"] == ["left", "left"] and got["got"]["moved"] == [{"row": 0, "last": 1, "from": "front", "to": "left"}] and got["got"]["runs"] == 1


def test_a_card_or_a_picture_of_nobody_neither_ends_a_run_nor_is_changed():
    empty = row(who=[])
    assert one(row(), card(), empty, row("nina"))["views"] == ["left", "front", "front", "left"]


def test_rows_with_nobody_in_common_are_runs_of_their_own_and_the_near_pair_holds_one_together():
    other = row("max", people={"max": "back"})
    got = one(row(), other)
    assert got["views"] == ["left", "front"] and got["got"]["runs"] == 2
    near = {"nina": "hero"}
    a, b = row("hero", who=["hero"], near=near), row("nina", who=["nina"], near=near)
    assert js("return run(D.shots).got.runs;", shots=[a, b]) == 1
    assert one(row(), dict(row(), place="street"))["got"]["runs"] == 2 and one(row(), dict(row(), set="hall"))["got"]["runs"] == 2


def test_a_row_that_keeps_its_view_on_purpose_is_left_as_it_is():
    kept = row("nina"); kept["camera"]["keep"] = True
    assert one(row(), kept)["views"] == ["left", "front"]
    all_kept = row(); all_kept["camera"]["keep"] = True
    got = one(all_kept)
    assert got["views"] == ["front"] and got["got"]["moved"] == [] and got["got"]["faulty"] == 0      # nothing was searched: nothing is said


def test_a_moment_typed_by_hand_and_a_view_for_one_purpose_are_left_as_they_are():
    assert one(row(), row("nina", own="feet"))["views"] == ["left", "front"]
    assert one(row(), row("nina", view="mirror"))["views"] == ["left", "mirror"]      # only front, left and right are a row's words (stagerows.WORDS): every other view of a place is for one purpose


def test_a_run_with_a_walk_through_a_door_is_left_alone():
    """The middle door is on one side only: who goes there is not turned about."""
    walk = row("hero", people={"hero": "aisle1", "nina": "aisle2"}); walk["who"][0]["to_spot"] = "mid_door"
    got = one(row(), walk)
    assert got["views"] == ["front", "front"] and got["got"]["moved"] == []
    walk["who"][0]["to_spot"] = "back"      # the same walk to the back row, where no door is
    assert one(row(), walk)["views"] != ["front", "front"]


def test_the_pairs_near_places_are_laid_by_the_view_that_is_tried():
    """nearPlan sets her beside him across the view: tried from "left", her place is the one "left" gives."""
    shots = [row(near={"nina": "hero"})]
    got = js("const seen = []; S.goodSides(D.shots, spots, views, rows => { const L = look(rows); seen.push([rows[0].camera.view, L[0].people.nina.x, L[0].people.nina.z]); return L; }, 16 / 9, () => true);"
             " return { seen, want: Object.fromEntries(['front', 'left', 'right'].map(v => { const s = D.shots.map(r => ({ ...r, camera: { ...r.camera, view: v } })), p = look(s)[0].people.nina; return [v, [p.x, p.z]]; })) };", shots=shots)
    assert [v for v, _, _ in got["seen"]] == ["front", "left", "right"] and all([x, z] == got["want"][v] for v, x, z in got["seen"]), got
    assert got["want"]["front"] != got["want"]["left"]


def test_the_law_of_the_sides_stays_above_all():
    """Two along z, seen from the side. A post hides her head from every camera on the writer's side: the other side has less fault (1.5 for the crossing against 2 for the hidden head) and is still not taken."""
    views = {"left": {"p": [-5, 1.5, 2.1], "look": [0, 1.2, 2.1], "fov": 40}, "right": {"p": [5, 1.5, 2.1], "look": [0, 1.2, 2.1], "fov": 40}, "top": {"p": [0, 3, 7], "look": [0, 1, 2], "fov": 40}}      # "top" is for one purpose: never tried
    spots = {"a": {"x": 0, "z": 1.5}, "b": {"x": 0, "z": 2.7}}
    people = {"hero": "a", "nina": "b"}
    first = row("hero", view="left", people=people); first["camera"]["keep"] = True
    got = js("const out = run(D.shots), c = cams(out.shots); return { views: out.views, got: out.got, sides: c.map(k => k.p[0] > 0) };",
             shots=[first, row(view="left", people=people)], views=views, spots=spots, wall="nina")
    assert got["views"] == ["left", "left"] and got["sides"] == [False, False] and got["got"]["moved"] == [] and got["got"]["faulty"] == 1, got


def test_a_fault_is_said_only_when_no_view_is_without_one():
    assert one(row())["got"]["faulty"] == 0
    got = one(row(), wall="all")
    assert got["got"]["faulty"] == 1


def test_the_same_rows_give_the_same_picture_every_time():
    shots = [row(near={"nina": "hero"}), row("hero"), card(), row("nina", size="face")]
    got = js("return [run(JSON.parse(JSON.stringify(D.shots))), run(JSON.parse(JSON.stringify(D.shots)))];", shots=shots)
    assert got[0] == got[1]


def test_trying_a_view_leaves_the_rows_as_written():
    """choose() turns a shoulder shot that cannot stand into the two together, upright() a picture into a closer one: a view that is only tried writes none of that into the rows."""
    shots = [row("hero")]; shots[0]["camera"]["over"] = "nina"
    got = js("return S.goodSides(D.shots, spots, views, look, 9 / 16, () => true) && D.shots;", shots=shots)
    assert {k: v for k, v in got[0]["camera"].items() if k != "view"} == {k: v for k, v in shots[0]["camera"].items() if k != "view"} and got[0]["who"] == shots[0]["who"]


def test_paper_picks_the_side_before_the_near_places_and_the_cameras():
    src = (S / "paper.js").read_text(encoding="utf-8")
    assert "goodSides(P.shots" in src and src.index("goodSides(P.shots") < src.index("const PICK = picks(") and "lack('side'" in src and "good side:" in src


def test_talk_leaves_a_view_that_is_kept_on_purpose():
    def r(line, view, **cam):
        who = [{"person": n, "spot": s, "to_spot": None, "action": "talk", "target": None, "faces": None, "face": "calm", "holds": None} for n, s in (("hero", "back"), ("nina", "left"))]
        return {"line": line, "word": 0, "kind": "scene", "place": "kitchen", "set": "kitchen", "camera": dict({"view": view, "on": "all", "size": "waist", "move": "still"}, **cam), "who": who, "beats": []}
    lines = [{"who": "hero", "say": "Stop."}, {"who": "nina", "say": "No."}]
    got = TK.stage([r(0, "left"), r(1, "right", keep=True)], lines)
    assert [x["camera"]["view"] for x in got] == ["left", "right"]
    assert [x["camera"]["view"] for x in TK.stage([r(0, "left"), r(1, "right")], lines)] == ["left", "left"]      # without the word, as before


def test_the_films_notes_say_which_run_got_which_view(tmp_path, drawn, monkeypatch):
    good = CG.run_draw
    def run(paper, out, a, b, **k):
        got = good(paper, out, a, b, **k); json.dump({"0": {"life": 0.01, "side": "rows 0-1: left instead of front"}}, open(os.path.join(out, "notes.json"), "w")); return got
    monkeypatch.setattr(CG, "run_draw", run); out = str(tmp_path / "silent.mp4")
    for _ in range(2):      # also when the scene was kept
        notes = []; CG.film(ROWS[:2], {}, clock(2), out, notes=notes); assert notes == ["the stage's side, rows 0-1: left instead of front"]


def test_the_drawer_does_it_and_a_row_drawn_alone_gives_the_frame_of_the_run(tmp_path):
    exe = os.environ.get("CHROME") or next((p for p in BROWSERS if os.path.exists(p)), None)
    if not shutil.which("node") or not (S / "node_modules" / "three").is_dir() or not exe: pytest.skip("no browser: the drawer's own search is NOT checked")
    def shot(i, on, view):
        r = row(on, view=view, light="day"); r["who"] = [dict(p, to_spot=None, action="talk", target=None, faces=None, face="calm", holds=None) for p in r["who"]]
        return dict(r, row=i, things=[], beats=[], **{"from": i * 10, "to": i * 10 + 10})
    sheet = tmp_path / "paper.json"
    sheet.write_text(json.dumps({"fps": 25, "place": "bus", "frames": 20, "t0": 0, "said": [], "shots": [shot(0, "all", "front"), shot(1, "hero", "front")]}), encoding="utf-8")
    def draw(name, *args):
        r = subprocess.run(["node", "draw.mjs", f"paper={sheet}", f"out={tmp_path / name}", "procs=1", "gl=swift", "limit=600", *args], capture_output=True, text=True, timeout=700, cwd=S, env=dict(os.environ, CHROME=exe))
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-600:]
        return r.stdout, json.loads((tmp_path / name / "notes.json").read_text())
    said, notes = draw("all", "from=0", "to=20")
    draw("alone", "from=10", "to=20")
    # right, not left, since the new face law of join step 23 (left puts one head before the other's face)
    assert notes["0"]["side"] == "rows 0-1: right instead of front" and "good side:" in said, (notes, said)
    assert (tmp_path / "all" / "f00015.jpg").read_bytes() == (tmp_path / "alone" / "f00015.jpg").read_bytes()
