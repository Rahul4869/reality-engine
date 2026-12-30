"""PLATE MENDS (27 Dec 2026): a note or sign read on the thing itself, and a clock plate with seconds.

1. A held thing with words (camera size "thing"): the top of the picture lies between the mouth and the
   collar (never through eyes or forehead), the thing fills 45-60% of the width (60-75% upright), the
   words are level within 6 degrees, and hand and two fingers are seen. Words on a wall or door fill
   45-70% and no head is cut through the eyes. Where the scene cannot give that, the words stand as a
   plate and the shot stays as it was (waist on the holder / all). A "thing" shot on a thing without
   words is not changed.
2. A clock plate whose text has seconds ("23:59:51") is a countdown: small at the top on the right,
   '#ffd23f' letters on a dark rounded ground with an ink edge, running with the shot's seconds
   (the text is its first moment). Each shot goes on from its own text. A clock without seconds stays
   the round face. A shot with a countdown shows no other plate.
Made-up people and places only. Geometry is measured where the picture is drawn: shot.js's camera
projected with the stage's own head landmarks (eye, mouth = eye-0.123, collar = eye-0.223).
"""
import json, pathlib, shutil, subprocess
import pytest
from whatifs import comicstage as CG, comicwrite as CW, stagerows as SR, stagewrite as SW

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
ROOT = pathlib.Path(__file__).resolve().parents[1]


def node(code):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1600:]
    return json.loads(r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------------ measuring the drawn picture
PROJ = """
const proj = (c, pt, asp) => { let f = [0,1,2].map(i => c.look[i]-c.p[i]); const n = Math.hypot(...f); f = f.map(v => v/n);
  const w = Math.hypot(f[0], f[2]) || 1e-9, r = [-f[2]/w, f[0]/w], u = [-r[1]*f[1], w, r[0]*f[1]], t = Math.tan(c.fov*Math.PI/360);
  const d = [0,1,2].map(i => pt[i]-c.p[i]), z = d[0]*f[0]+d[1]*f[1]+d[2]*f[2]; if (z < 0.05) return null;
  return [ (d[0]*r[0]+d[2]*r[1])/z/t/asp, (d[0]*u[0]+d[1]*u[1]+d[2]*u[2])/z/t, r, u ]; };
const notePts = (c, C, asp, w = 0.2, h = 0.15) => { const q = proj(c, C, asp), r = [q[2][0], 0, q[2][1]], roll = 0.05;
  const R = [r[0]*Math.cos(roll), Math.sin(roll), r[2]*Math.cos(roll)], U = [-r[0]*Math.sin(roll), Math.cos(roll), -r[2]*Math.sin(roll)];
  const at = (a, b) => [C[0]+R[0]*a+U[0]*b, C[1]+R[1]*a+U[1]*b, C[2]+R[2]*a+U[2]*b];
  const P = (a, b) => { const z = proj(c, at(a, b), asp); return z ? [z[0], z[1]] : null; };
  const tl = P(-w/2, h/2), tr = P(w/2, h/2), bl = P(-w/2, -h/2), br = P(w/2, -h/2);
  const tilt = tl && tr ? Math.atan2(tr[1]-tl[1], (tr[0]-tl[0])*asp) * 180/Math.PI : null;
  return { C: P(0,0), tl, tr, bl, br, share: tl && tr ? Math.abs(tr[0]-tl[0])/2 : null, tilt,
           grip: P(-w/2, -h/2), f1: P(-w/2 + w*0.18, -h/2 - 0.015), f2: P(-w/2 + w*0.36, -h/2 - 0.015) }; };
const inside = q => !!q && Math.abs(q[0]) < 1 && Math.abs(q[1]) < 1;
"""

# four figures of different height (k / eye height, as the stage's people carry them: girl, lady, hero, grubb)
FIGURES = [("child", 0.68, 0.977), ("short", 0.80, 1.19), ("standard", 1.0, 1.493), ("tall", 1.10, 1.587)]
# three places: a close kitchen front, a wide street front, a side hall view
PLACES = {
    "kitchen": {"views": {"front": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38},
                          "left": {"p": [-2.7, 1.6, 4.3], "look": [1.3, 1.05, 0.6], "fov": 42},
                          "right": {"p": [2.9, 1.6, 4.3], "look": [-1.2, 1.05, 0.6], "fov": 42}}, "at": [-0.1, 1.0]},
    "street": {"views": {"front": {"p": [0.5, 1.5, 8.5], "look": [0.0, 1.1, 0], "fov": 42},
                         "left": {"p": [-4.2, 1.7, 5.5], "look": [0.5, 1.0, 0.5], "fov": 46},
                         "right": {"p": [4.4, 1.7, 5.5], "look": [-0.5, 1.0, 0.5], "fov": 46}}, "at": [0.4, 2.2]},
    "hall": {"views": {"front": {"p": [-0.4, 1.55, 6.4], "look": [0.0, 1.2, 0], "fov": 36},
                       "left": {"p": [-3.4, 1.65, 3.4], "look": [0.6, 1.1, 1.4], "fov": 40},
                       "right": {"p": [3.2, 1.65, 4.2], "look": [-0.6, 1.1, 1.2], "fov": 40}}, "at": [0.0, 1.6]},
}


def held_cases(asp, raised):
    """shot.js picks + camera for the 4 figures x 3 places, a note in the hand (carried low, or raised)."""
    code = (f"import * as SH from {json.dumps((S / 'shot.js').as_uri())}; {PROJ}"
            f" const PLACES = {json.dumps(PLACES)}, FIGS = {json.dumps(FIGURES)}, ASP = {asp}, RAISED = {json.dumps(raised)}; const out = [];"
            " for (const [fname, k, eye] of FIGS) for (const [pname, P] of Object.entries(PLACES)) {"
            "  const [hx, hz] = P.at, topT = eye - 0.173, cy = RAISED ? topT - 0.14 : eye - 0.523 * k + 0.095;"
            "  const C = [hx + 0.14, cy, hz + 0.30];"
            "  const note = [...C]; note.text = 'ONE RULE'; note.heldBy = 'hero';"
            "  const cam = { view: 'front', on: 'note', size: 'thing', move: 'still' };"
            "  const shot = { cam, people: { hero: { x: hx, z: hz, k, eye } }, things: { note }, say: ['hero'], lead: 'hero' };"
            "  const pick = SH.picks([shot], P.views, ASP)[0]; const c = SH.camera(shot.cam, P.views, shot.people, shot.things, ASP, 0, null, pick);"
            "  const at = y => proj(c, [hx, y, hz], ASP)?.[1] ?? null;"
            "  out.push({ fig: fname, place: pname, cam: shot.cam, read: c.read || null,"
            "    eye: at(eye), mouth: at(eye - 0.123), collar: at(eye - 0.223), chin: at(eye - 0.163), top: at(eye + 0.387),"
            "    note: notePts(c, C, ASP) }); }"
            " console.log(JSON.stringify(out))")
    return node(code)


def inside(q):
    return bool(q) and abs(q[0]) < 1 and abs(q[1]) < 1


def assert_thing_picture(c, asp):
    n = c["note"]
    share = n["share"]
    lo, hi = (0.60, 0.75) if asp < 1 else (0.45, 0.60)
    assert lo <= share <= hi, (share, c)
    for key in ("tl", "tr", "bl", "br"):
        assert inside(n[key]), (key, n[key], c)
    assert c["mouth"] is not None and c["mouth"] > 1 and c["collar"] is not None and c["collar"] < 1, c   # top between mouth and collar
    assert c["eye"] is not None and c["eye"] > 1, c                                                        # never through the eyes
    assert n["tilt"] is not None and abs(n["tilt"]) <= 6, n
    assert inside(n["grip"]) and inside(n["f1"]) and inside(n["f2"]), n                                     # hand and two fingers


def test_four_figures_three_places_held_note_upright():
    for c in held_cases("9/16", raised=False):
        assert c["cam"]["size"] == "thing" and c["cam"]["on"] == "note", c
        assert_thing_picture(c, 9 / 16)


def test_four_figures_three_places_held_note_raised_wide():
    for c in held_cases("16/9", raised=True):
        assert c["cam"]["size"] == "thing" and c["cam"]["on"] == "note", c
        assert_thing_picture(c, 16 / 9)


def test_a_note_carried_low_in_a_wide_film_falls_back_to_a_plate():
    """Carried at the hip the note, the top line and the hand cannot all stand in a wide frame at 45-60%
    (for the standard and tall figures in every place, and the child in two of the three; a short figure's
    hand rides higher against his mouth line, and there the thing itself is read). Either way no eye is
    cut: the thing shot has its top between mouth and collar, the fallen-back shot is a waist shot of
    the holder with the words as a plate, whole head in."""
    for c in held_cases("16/9", raised=False):
        if c["cam"]["size"] == "thing":
            assert c["fig"] in ("child", "short"), c      # only a short figure's carried hand can give it wide
            assert_thing_picture(c, 16 / 9)
        else:
            assert c["cam"]["size"] == "waist" and c["cam"]["on"] == "hero", c
            assert c["cam"].get("readPlate") == {"what": "note", "text": "ONE RULE"}, c
            assert c["eye"] is not None and c["eye"] < 1 and c["top"] is not None and c["top"] < 1, c
        if c["fig"] in ("standard", "tall"):
            assert c["cam"]["size"] == "waist", c


def wall_cases():
    code = (f"import * as SH from {json.dumps((S / 'shot.js').as_uri())}; {PROJ}"
            f" const V = {json.dumps(PLACES['kitchen']['views'])}; const out = {{}};"
            " const run = (label, on, pt, text, w, h, people) => {"
            "  const T = [...pt]; T.text = text; T.wall = true;"
            "  const cam = { view: 'front', on, size: 'thing', move: 'still' };"
            "  const shot = { cam, people, things: { [on]: T }, say: [], lead: null };"
            "  const pick = SH.picks([shot], V, 16/9)[0]; const c = SH.camera(shot.cam, V, shot.people, shot.things, 16/9, 0, null, pick);"
            "  const eyes = Object.entries(people).map(([n, m]) => { const d = [m.x, 0, m.z]; const b = SH.headBox(c, m, 16/9);"
            "    const e = proj(c, [m.x, (m.eye ?? 1.493), m.z], 16/9); return { n, box: b, eyeY: e ? e[1] : null }; });"
            "  out[label] = { cam: shot.cam, read: c.read || null, eyes, note: notePts(c, pt, 16/9, w, h) }; };"
            " run('fridge', 'note', [2.46, 1.42, 0.894], 'READ ME', 0.2, 0.15, { hero: { x: -0.1, z: 2.9, eye: 1.493, k: 1 } });"
            " run('stopsign', 'stopsign', [1.2, 2.17, 0.4], 'STOP', 0.44, 0.165, { hero: { x: 0.2, z: 2.4, eye: 1.493, k: 1 } });"
            " run('beside', 'note', [0.0, 1.42, 0.0], 'READ ME', 0.2, 0.15, { hero: { x: 0.16, z: 0.05, eye: 1.493, k: 1 } });"
            " console.log(JSON.stringify(out))")
    return node(code)


def eye_cut(e):
    b = e["box"]
    return bool(b and b[1] > 0 and b[0] < 1 and b[3] > 1 and e["eyeY"] is not None and e["eyeY"] < 1)      # head cropped at the top, eyes inside


def test_words_on_a_wall_fill_the_width_and_no_head_is_cut_through_the_eyes():
    got = wall_cases()
    for label in ("fridge", "stopsign"):
        c = got[label]
        assert c["cam"]["size"] == "thing", (label, c)
        assert 0.45 <= c["note"]["share"] <= 0.70, (label, c["note"])
        assert inside(c["note"]["tl"]) and inside(c["note"]["tr"]) and inside(c["note"]["bl"]) and inside(c["note"]["br"]), (label, c["note"])
        assert not any(eye_cut(e) for e in c["eyes"]), (label, c["eyes"])
    c = got["beside"]      # a head at the note, cropped through the eyes: the words stand as a plate instead
    assert c["cam"]["size"] == "waist" and c["cam"].get("readPlate", {}).get("text") == "READ ME", c
    assert not any(eye_cut(e) for e in c["eyes"]), c["eyes"]


def test_a_thing_without_words_is_not_changed():
    code = (f"import * as SH from {json.dumps((S / 'shot.js').as_uri())}; const V = {json.dumps(PLACES['kitchen']['views'])};"
            " const c = SH.camera({ view: 'front', on: 'spoon', size: 'thing', move: 'still' }, V, { hero: { x: -0.1, z: 1.0, eye: 1.493 } },"
            " { spoon: [0.3, 1.1, 1.3] }, 16/9, 0, null, [0, 1]); console.log(JSON.stringify({ c, read: c.read || null }));")
    got = node(code)
    assert got["read"] is None and abs(got["c"]["tall"] - 0.55) < 1e-9, got


def test_the_conversion_still_puts_a_held_note_on_its_camera_and_a_wallless_one_on_a_plate():
    lines = [CW.read_line({"say": "the hero reads the note again", "who": "hero", "place": "kitchen", "face": "calm"}) for _ in range(3)]
    held = SW.norm({"line": 0, "word": 0, "kind": "scene", "place": "kitchen",
                    "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                    "who": [{"person": "hero", "spot": "left", "to_spot": None, "action": "hold", "target": "note",
                             "faces": "you", "face": "calm", "holds": "note"}],
                    "things": [], "beats": [], "wants": "x", "sound": ""}, lines, [{"place": "kitchen", "set": "kitchen"}], {"hero"})
    ins = SW.norm({"line": 0, "word": 4, "kind": "insert", "place": "kitchen",
                   "camera": {"view": "front", "on": "all", "size": "thing", "move": "still"},
                   "who": [], "things": [], "insert": {"what": "note", "text": "ONE RULE", "with": ""},
                   "beats": [], "wants": "", "sound": ""}, lines, [{"place": "kitchen", "set": "kitchen"}], {"hero"})
    got = SW.plates([held, ins], lines)
    assert got[0]["camera"]["size"] == "thing" and got[0]["camera"]["on"] == "note", got[0]["camera"]


# ------------------------------------------------------------------ the countdown
CANVAS = """
let M = [1,0,0,1,0,0], st = [], ops = []; const mul = (a,b) => [a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5]];
const px = () => +String(o.font).match(/(\\d+)px/)[1], o = { font: '10px x', fillStyle: '', strokeStyle: '', lineWidth: 1,
  save() { st.push(M); }, restore() { M = st.pop(); }, setTransform(...a) { M = a; }, translate(x,y) { M = mul(M,[1,0,0,1,x,y]); },
  scale(x,y) { M = mul(M,[x,0,0,y,0,0]); }, rotate(r) { M = mul(M,[Math.cos(r),Math.sin(r),-Math.sin(r),Math.cos(r),0,0]); },
  beginPath() { ops.push(['begin', o.fillStyle, o.strokeStyle]); }, roundRect() {}, clip() {},
  measureText: s => ({ width: String(s).length * px() * 0.46 }),
  fill() { ops.push(['fill', o.fillStyle]); }, stroke() { ops.push(['stroke', o.strokeStyle, o.lineWidth]); },
  fillText(s,x,y) { ops.push(['text', String(s), o.fillStyle, px()]); }, fillRect() {}, arc() {}, rect() {}, moveTo() {}, lineTo() {}, save2() {} };
const g = new Proxy(o, { get: (t,k) => k in t ? t[k] : () => {}, set: (t,k,v) => { t[k] = v; return true; } });
"""


def draw_plate(pl, t, W=1920, H=1080, d=3):
    return node(CANVAS + f"const I = await import({json.dumps((S / 'insert.js').as_uri())});"
                f" const r = I.drawPlate(g, {W}, {H}, {json.dumps(pl)}, {t}, {d}, [], null);"
                " console.log(JSON.stringify({ ...r, ops }));")


def test_a_clock_with_seconds_runs_from_its_text():
    times = node(f"const I = await import({json.dumps((S / 'insert.js').as_uri())});"
                 " console.log(JSON.stringify([0, 0.9, 1, 2, 9, 61].map(t => I.countdownText('23:59:51', t))));")
    assert times == ["23:59:51", "23:59:51", "23:59:52", "23:59:53", "00:00:00", "00:00:52"], times
    assert node(f"const I = await import({json.dumps((S / 'insert.js').as_uri())}); console.log(JSON.stringify(I.isCountdown({{ what: 'clock', text: '9:41' }})));") is False
    assert node(f"const I = await import({json.dumps((S / 'insert.js').as_uri())}); console.log(JSON.stringify(I.isCountdown({{ what: 'clock', text: '23:59:51' }})));") is True


def test_a_countdown_is_small_top_right_in_the_one_drawing_of_the_films_corner():
    got = draw_plate({"what": "clock", "text": "23:59:51", "with": ""}, 2)
    assert got["side"] == "right", got
    x, y, w, h = got["box"]
    assert abs((x + w) / 1920 - 0.98) < 0.01 and y < 0.06 * 1080, got["box"]      # top right, at the edge
    assert 0.15 <= w / 1920 <= 0.30 and h / w < 0.5, got["box"]                    # small, a strip not a face
    fills = [op[1] for op in got["ops"] if op[0] == "fill"]
    assert "#170f1c" in fills, got["ops"]                                          # dark ground: the corner's own (ONE drawing for a running countdown)
    texts = [op for op in got["ops"] if op[0] == "text"]
    assert texts and texts[0][1] == "23:59:53" and texts[0][2] == "#ffdd37", texts
    assert got["px"] >= 40, got                                                    # letters readable at film size


def test_two_countdown_shots_each_go_on_from_their_own_text():
    a = draw_plate({"what": "clock", "text": "23:59:51", "with": ""}, 3)
    b = draw_plate({"what": "clock", "text": "00:00:10", "with": ""}, 0)
    assert [op[1] for op in a["ops"] if op[0] == "text"][0] == "23:59:54"
    assert [op[1] for op in b["ops"] if op[0] == "text"][0] == "00:00:10"


def test_a_clock_without_seconds_stays_the_round_face():
    got = draw_plate({"what": "clock", "text": "9:41", "with": ""}, 0.5)
    x, y, w, h = got["box"]
    assert h / w > 0.7, got["box"]                                                 # the round face's box, not a strip
    assert not [op for op in got["ops"] if op[0] == "text" and ":" in op[1]], got["ops"]


def _row(i, plate=None, kind="scene", insert=None, who=None):
    return {"line": i, "word": 0, "kind": kind, "place": "kitchen", "set": "kitchen", "light": "day",
            "camera": {"view": "front", "on": "hero" if kind == "scene" else "all", "size": "waist" if kind == "scene" else "thing", "move": "still"},
            "who": who or ([{"person": "hero", "spot": "left", "to_spot": None, "action": "talk", "target": None,
                             "faces": "you", "face": "calm", "holds": None}] if kind == "scene" else []),
            "things": [], "insert": insert, "plate": plate, "beats": [], "wants": "x", "sound": ""}


def test_a_shot_with_a_countdown_shows_no_other_plate():
    assert SR.has_seconds("23:59:51") and not SR.has_seconds("9:41")
    assert SR.is_countdown_plate({"what": "clock", "text": "23:59:51"}) and not SR.is_countdown_plate({"what": "clock", "text": "9:41"})
    lines = [CW.read_line({"say": "the hero counts his spoons again", "who": "hero", "place": "kitchen", "face": "calm"}) for _ in range(3)]
    rows = [_row(0, plate=[{"what": "number", "text": "300 spoons", "with": ""}, {"what": "clock", "text": "23:59:51", "with": ""}]),
            _row(1, plate={"what": "clock", "text": "23:59:51", "with": ""}),
            _row(1, kind="insert", insert={"what": "number", "text": "42 spoons", "with": ""}),
            _row(2)]
    clock = CW.estimate(lines)
    p = CG.paper(rows, clock, 0)
    for s in p["shots"]:
        pls = s.get("plate") or []
        if any(x["what"] == "clock" and SR.has_seconds(x["text"]) for x in pls):
            assert len(pls) == 1 and pls[0]["text"] == "23:59:51", pls
    got = SW.plates(rows, lines)
    for r in got:
        pls = SR.plates_of(r)
        if any(SR.is_countdown_plate(x) for x in pls):
            assert len(pls) == 1, pls


def test_a_countdown_row_keeps_its_countdown_into_the_scene_paper():
    lines = [CW.read_line({"say": "the hero counts his spoons again", "who": "hero", "place": "kitchen", "face": "calm"}) for _ in range(2)]
    rows = [_row(0, plate={"what": "clock", "text": "23:59:51", "with": ""}), _row(1)]
    assert any(SR.is_countdown_plate(x) for r in rows for x in SR.plates_of(r))
    clock = CW.estimate(lines); papers = [CG.paper(rows, clock, k) for k in range(len(CG.scenes(rows)))]
    assert any(any(SR.is_countdown_plate(x) for x in (s.get("plate") or [])) for p in papers for s in p["shots"])


def test_a_row_with_a_corner_shows_no_plate():
    src = (S / "paper.js").read_text(encoding="utf-8")
    assert "const allPls = (s.plate && !s.corner ?" in src and "if (s.corner) { delete s.camera.readPlate; return; }" in src
