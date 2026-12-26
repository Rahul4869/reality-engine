"""GAZE ON A BEAT (27 Dec 2026): a change of "faces" by a beat plays over time the way actions.js look() does --
the eyes go first (2 frames), the head follows from frame 2 to frame 8 with a soft start and end and no overshoot
over 4 per cent, the chest last; a near place moves the eyes only; "shut" closes in 3 frames, holds, and opens
in 4; "away"/"down"/"up" name places no person stands on; the first frame of a shot is at rest unless the same
deed goes on over the cut. A paper without the new words gives the same poses as before. Node runs the stage's
own sums, no browser (tests/test_moves4_26dec.py's way)."""
import json, math, pathlib, shutil, subprocess
import pytest
from whatifs import stagerows as SR, stagewrite as SW
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
LINE = ("A look comes before the deed: give a beat with only faces 0.2 to 0.6 seconds before a hand moves; "
        "the one who hides something looks away or down; shut only for a feeling held at least 0.6 seconds.")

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

def wrap(a): return math.remainder(a, 2 * math.pi)

# the two turned() states of tests/test_stageshot.py's sample: looking at the viewer, then at Nina beside him
TURN = r"""
  const st = (s, faces, target, c, size, speaks=false, pitch=0, word=null) => { const t = SH.turned(s, faces, target, c, size, speaks);
    return { body: t.body, head: t.head, eyes: t.eyes, pitch, word: word || faces }; };
  const CAM = { p: [-0.1, 1.5, 3] }, ME = { x: -0.1, z: 1, yaw: Math.PI };
  const prevYou = st(ME, 'you', null, CAM, 'waist'), curNina = st(ME, 'nina', [2.4, 1.5, 1.0], CAM, 'waist');
  const series = (prev, cur, n = 16) => Array.from({ length: n }, (_, k) => { const o = A.gazeTurn(prev, cur, k / 25);
    return { n: k, ...o, headAbs: o.body + o.head, eyesAbs: o.body + o.head + o.eyes }; });
"""

def test_the_eyes_go_before_the_head_and_the_head_is_there_by_frame_8():
    g = js(TURN + "return { prevYou, curNina, rows: series(prevYou, curNina) };")
    rows = g["rows"]; prev_head = g["prevYou"]["body"] + g["prevYou"]["head"]; cur_head = g["curNina"]["body"] + g["curNina"]["head"]
    prev_gaze = prev_head + g["prevYou"]["eyes"]; cur_gaze = cur_head + g["curNina"]["eyes"]; delta = wrap(cur_head - prev_head)
    assert delta > 0.9, (prev_head, cur_head)      # a real turn, over a radian in the sample
    frac = lambda v, a, b: wrap(v - a) / wrap(b - a)
    assert frac(rows[0]["eyesAbs"], prev_gaze, cur_gaze) == 0 and frac(rows[0]["headAbs"], prev_head, cur_head) == 0
    assert frac(rows[1]["eyesAbs"], prev_gaze, cur_gaze) > 0.5 and frac(rows[1]["headAbs"], prev_head, cur_head) == 0      # eyes first
    assert frac(rows[2]["eyesAbs"], prev_gaze, cur_gaze) == 1 and frac(rows[2]["headAbs"], prev_head, cur_head) == 0       # eyes there in 2, head not yet
    assert abs(frac(rows[8]["headAbs"], prev_head, cur_head) - 1) <= 0.04, rows[8]                                          # head there by frame 8
    for r in rows:      # no overshoot over 4 per cent of the turn, on the way
        assert -0.04 <= frac(r["headAbs"], prev_head, cur_head) - 0 <= 1.04 + 1e-9, r
        assert -0.04 <= frac(r["eyesAbs"], prev_gaze, cur_gaze) <= 1.04 + 1e-9, r
    for a, b in zip(rows, rows[1:]):      # and the head itself never jumps: soft start and end (look's own curves)
        assert abs(wrap(b["headAbs"] - a["headAbs"])) <= 0.35, (a["n"], a, b)
        assert abs(wrap(b["body"] - a["body"])) <= 0.35, (a["n"], a, b)
    k = js("return [0,1,2,3,7,8,9,13].map(n => A.lookK(n / 25))")
    assert k[2]["ke"] == 1 and k[2]["kh"] == 0 and k[5]["kh"] == 1 and k[7]["kb"] == 1, k      # the curves look() itself uses

def test_no_jump_over_a_third_of_a_radian_in_two_frames_on_a_turn_of_0_4():
    g = js(TURN + """
      const prev = { body: 0, head: 0, eyes: 0, pitch: 0, word: 'you' }, cur = { body: 0.15, head: 0.25, eyes: 0, pitch: 0, word: 'nina' };
      return { rows: series(prev, cur) };""")
    rows = g["rows"]
    for a, b in zip(rows, rows[1:]):
        assert abs(wrap(b["headAbs"] - a["headAbs"])) <= 0.35 and abs(wrap(b["eyesAbs"] - a["eyesAbs"])) <= 0.35 and abs(wrap(b["body"] - a["body"])) <= 0.35, (a, b)
    assert rows[2]["eyesAbs"] == rows[-1]["eyesAbs"]      # the eyes are there in two frames even here

def test_look_itself_uses_the_same_curves():
    g = js(r"""
      const fig = new FF.Figure({...PP.LOOKS.you, k: 1, name: 'own', headK: 1});
      const rows = []; for (let n = 0; n <= 10; n++) { const P = { x: 0, z: 0, yaw: 0, hy: 0, tw: 0, hp: 0 };
        A.look(P, fig, [1.2, 1.49, 0.8], n / 25, { from: [0, 1.49, 1.5] }); rows.push({ n, hy: P.hy, eyes: P.eyes, eyesK: P.eyesK }); }
      return { rows, k: [0,2,3,8,10].map(n => A.lookK(n / 25)) };""")
    rows = g["rows"]
    assert rows[0]["eyes"] == [0, 1.49, 1.5] and rows[2]["eyes"] == [1.2, 1.49, 0.8]      # eyes from the old place to the new in 2 frames
    assert rows[2]["hy"] == 0 and rows[8]["hy"] != 0 and abs(rows[8]["hy"] - rows[10]["hy"]) < 0.05, rows   # head still, then there

def test_shut_closes_in_3_frames_holds_and_opens_in_4():
    g = js(TURN + """
      const shutState = { ...prevYou, word: 'shut' };
      return { closing: series(prevYou, shutState, 8), opening: series(shutState, curNina, 8), held: series(shutState, shutState, 4) };""")
    assert [r["shut"] for r in g["closing"]] == pytest.approx([0, 1 / 3, 2 / 3, 1, 1, 1, 1, 1]), g["closing"]
    assert all(wrap(r["headAbs"] - (g["closing"][0]["headAbs"])) == 0 and wrap(r["body"] - g["closing"][0]["body"]) == 0 for r in g["closing"])      # head as it was
    assert [r["shut"] for r in g["opening"]] == pytest.approx([1, 0.75, 0.5, 0.25, 0, 0, 0, 0]), g["opening"]
    assert all(r["shut"] == 1 for r in g["held"])      # shut held shut, in a piece of its own

def test_away_down_and_up_are_places_nobody_stands_on():
    g = js(r"""
      const me = { x: 0, z: 0, yaw: 0 }, eye = [0, 1.49, 0];
      const others = [{ x: 1, z: 1 }, { x: 1.5, z: 0.5 }, { x: -0.5, z: 2 }];
      const away = SH.gazePoint('away', me, others, 1.49), down = SH.gazePoint('down', { x: 0, z: 0, yaw: 0.7 }, others, 1.49),
        up = SH.gazePoint('up', { x: 0, z: 0, yaw: 0.7 }, others, 1.49);
      const lim = w => { const t = SH.turned({ x: 0.2, z: 2.9, yaw: Math.PI }, null, SH.gazePoint(w, { x: 0.2, z: 2.9, yaw: Math.PI }, others, 1.49), { p: [2.2, 1.4, 4.6] }, 'face', true);
        return { body: t.body, head: t.head, eyes: t.eyes }; };
      return { away, down, up, shut: SH.gazePoint('shut', me, others, 1.49), other: SH.gazePoint('sideways', me, others, 1.49),
        words: SH.GAZE_WORDS, pitch: { down: A.hpTo(down, eye), up: A.hpTo(up, eye), away: A.hpTo(away, eye) }, lim: { away: lim('away'), down: lim('down'), up: lim('up') } };""")
    assert g["words"] == ["away", "down", "up", "shut"]
    yaw_of = lambda p: math.atan2(p[0], p[2])
    for o in ((1, 1), (1.5, 0.5), (-0.5, 2)):
        assert abs(wrap(yaw_of(g["away"]) - math.atan2(o[0], o[1]))) > 0.35, (o, g["away"])      # away looks at nobody
    assert g["away"][1] < 1.49 and g["away"][1] > 1.49 - 0.5      # a little down
    assert g["down"][1] == 0 and abs(math.hypot(g["down"][0], g["down"][2]) - 0.5) < 1e-9      # the floor half a metre before his feet
    assert abs(wrap(yaw_of(g["down"]) - 0.7)) < 1e-9 and abs(wrap(yaw_of(g["up"]) - 0.7)) < 1e-9
    assert g["up"][1] > 1.49 and abs(math.hypot(g["up"][0], g["up"][2]) - 1.0) < 1e-9      # over the heads, a metre on
    assert g["shut"] is None and g["other"] is None
    assert g["pitch"]["down"] > 0.5 and g["pitch"]["up"] < -0.2 and 0.03 < g["pitch"]["away"] < 0.45, g["pitch"]
    you = math.atan2(2.2 - 0.2, 4.6 - 2.9)      # whoever speaks to the viewer keeps his mouth seen (turned's own limits)
    for w, t in g["lim"].items():
        assert abs(wrap(t["body"] - you)) <= 0.66 and abs(wrap(t["body"] + t["head"] - you)) <= 0.66, (w, t)

def test_a_near_place_moves_the_eyes_only():
    g = js(TURN + """
      const prev = { body: 0, head: 0, eyes: 0, pitch: 0, word: 'you' };
      const near = { body: 0.1, head: 0.25, eyes: 0, pitch: 0, word: 'nina' }, far = { body: 0.4, head: 0.5, eyes: 0, pitch: 0, word: 'nina' };
      return { near: series(prev, near), far: series(prev, far) };""")
    near, far = g["near"], g["far"]
    assert abs(near[13]["headAbs"]) <= 0.2 * 0.35 * 1.04 + 1e-9, near[13]      # within 25 degrees: head at most a fifth of the way
    assert near[13]["body"] == 0 and near[2]["eyesAbs"] == 0.35               # the chest stays, the eyes are there in 2 frames
    assert abs(wrap(far[13]["headAbs"] - 0.9)) < 0.04 * 0.9 and far[13]["body"] == 0.4      # a far place turns head and chest

def _shots(second_action="idle", beat_at=0.5):
    who = lambda faces, action="idle": {"person": "hero", "spot": "back", "to_spot": None, "action": action, "target": None, "faces": faces, "face": "calm", "holds": None}
    return [{"from": 0, "to": 50, "who": [who("nina")], "beats": [{"at": beat_at, "who": 0, "action": None, "face": None, "faces": "you"}]},
            {"from": 50, "to": 100, "who": [who("grubb", second_action)], "beats": []}]

def test_the_first_frame_of_a_shot_is_at_rest_unless_the_same_deed_goes_on():
    for beat_at, mid in ((0.5, False), (0.95, True)):
        got = js("return SH.deeds(D.shots, 25).map(s => s[0].map(p => ({ action: p.action, faces: p.faces, gazeFrom: p.gazeFrom, gazeAt: p.gazeAt, at: p.at })))", shots=_shots(beat_at=beat_at))
        assert got[0][0]["gazeFrom"] is None and got[0][1]["gazeFrom"] == "nina", got      # the beat's turn starts at the beat
        first = got[1][0]
        assert first["gazeFrom"] == "you" and abs(first["gazeAt"] - beat_at * 2) < 1e-9, first      # the same deed goes on: the turn that began in the shot before goes on
        elapsed = 2.0 - first["gazeAt"]
        assert (elapsed < 8 / 25) == mid, (beat_at, elapsed)      # 0.5: long done at the cut (at rest); 0.95: still turning (the one exception)
    changed = js("return SH.deeds(D.shots, 25)[1][0][0]", shots=_shots(second_action="talk"))
    assert changed["gazeFrom"] is None, changed      # a new deed in a new shot: no turn is in the middle of anything

def test_a_paper_without_the_new_words_gives_the_same_poses_as_before():
    # the numbers turned() gave on the sample shot of tests/test_stageshot.py before this change, kept word for word
    cases = [
        (("face", "note"), {"body": 0.7, "head": 0.20000000000000004, "eyes": 0}),
        (("room", "note"), {"body": 3.141592653589793, "head": 0, "eyes": 0}),
        (("waist", "you"), {"body": 0.35, "head": -0.35, "eyes": 0}),
        (("waist", "nina"), {"body": 1.15, "head": 0.10000000000000009, "eyes": 0}),
    ]
    targets = {"note": [-0.1, 1.4, 0], "you": None, "nina": [2.4, 1.5, 1.0]}
    for (size, faces), want in cases:
        got = js("const t = SH.turned({x: -0.1, z: 1, yaw: Math.PI}, D.f, D.t, {p: [-0.1, 1.5, 3]}, D.s);"
                 "const g = A.gazeTurn({body: t.body, head: t.head, eyes: t.eyes, pitch: 0, word: D.f}, {body: t.body, head: t.head, eyes: t.eyes, pitch: 0, word: D.f}, 1.0);"
                 "return {t, g: {body: g.body, head: g.head, eyes: g.eyes}, px: t.eyes * 0.9}", f=faces, t=targets[faces], s=size)
        for k, v in want.items(): assert got["t"][k] == pytest.approx(v, abs=1e-12) and got["g"][k] == pytest.approx(v, abs=1e-12), (size, faces, got)
        assert got["px"] == pytest.approx(want["eyes"] * 0.9, abs=1e-12)
    # and the pieces of that sample keep every old field as they were
    shots = [{"from": 0, "to": 50, "who": [{"person": "hero", "spot": "back", "to_spot": "left", "action": "walk", "face": "calm"}], "beats": []},
             {"from": 50, "to": 100, "who": [{"person": "hero", "spot": "back", "to_spot": "left", "action": "walk", "face": "sly"}],
              "beats": [{"at": 0.5, "who": 0, "action": "point", "face": "surprised", "faces": "you"}]}]
    got = js("return SH.deeds(D.shots, 25).map(s => s[0])", shots=shots); walk = got[0][0]
    assert (walk["t0"], walk["d"]) == (0, 3.0) and got[1][0]["t0"] == 0 and [p["action"] for p in got[1]] == ["walk", "point"]
    assert got[1][1]["t0"] == 3.0 and got[1][1]["face"] == "surprised" and got[1][1]["faces"] == "you" and got[1][1]["spot"] == "left"
    paper = (S / "paper.js").read_text(encoding="utf-8")
    assert "ACT.gazeTurn(" in paper and "gazePoint(" in paper and "GAZE_WORDS" in paper and "Q.shut" in paper      # paper.js really plays it

# ------------------------------------------------------------------ the words, in Python
def _row(faces, beat_faces):
    lines = [{"say": "one two three four five six", "who": "hero", "place": "street"}]
    rooms = [{"place": "street", "set": "street"}]
    row = {"line": 0, "word": 0, "kind": "scene", "place": "street", "light": "day",
           "camera": {"view": "front", "on": "hero", "size": "whole", "move": "still"},
           "who": [{"person": "hero", "spot": "front_left", "to_spot": None, "action": "idle", "target": None, "faces": faces, "face": "calm", "holds": None}],
           "things": [], "insert": None, "beats": [{"at": 0.5, "who": 0, "action": None, "face": None, "faces": beat_faces}],
           "wants": "x", "sound": ""}
    return SW.norm(row, lines, rooms, {"hero"}), lines, rooms

def test_the_new_words_are_checked_and_offered_to_the_writer():
    assert SR.GAZE_WORDS == ("away", "down", "up", "shut")
    for w in SR.GAZE_WORDS:
        r, lines, rooms = _row(w, w)
        assert r["who"][0]["faces"] == w and r["beats"][0]["faces"] == w, w      # kept as written, in who and in a beat
        assert not [f for f in SW.row_faults(r, lines, {"hero"}, rooms) if f.startswith("faces")], (w, SW.row_faults(r, lines, {"hero"}, rooms))
    for w in ("sideways", "aside", "closed"):
        r, lines, rooms = _row(w, w)
        faults = SW.row_faults(r, lines, {"hero"}, rooms)
        assert any(f"faces '{w}'" in f for f in faults), (w, faults)      # a wrong word is a fault that names it
    prompt = SW.shots_system({"hero", "nina"})
    assert prompt.count(LINE) == 1, "the one line on when to use the new looks"
    assert '"faces": "you, a name, away, down, up, shut or null"' in prompt
    assert "away, down, up, shut" in prompt
