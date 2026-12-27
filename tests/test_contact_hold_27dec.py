"""FAILED CONTACT AND THE PROTECTED HOLD (27 Dec 2026). "stop_short": the hand goes out slower and slower, stands open before the thing, sinks, the head goes last. "miss": a grab that closes on air. A beat or a row
may carry "hold": the camera and the named people stand, everything else goes on, and all goes on from there. Node runs the figures' own sums and paper.js itself with a renderer that draws nothing: no picture, no browser."""
import copy, json, math, pathlib, shutil, subprocess
import pytest
from whatifs import comiccheck as CC, comicstage as CST, comicwrite as CW, stagerows as SR, stagewrite as SW, storylife as LIFE
from tests import test_stagewrite as W
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
NEW = ("stop_short", "miss")
STUB = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:k==='data'?new Uint8ClampedArray(4*480*270):stub(),set:()=>true,apply:()=>stub()});"
        "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}}),fonts:{add(){}}};globalThis.Path2D=function(){return stub()};")


def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = (STUB + f"const A=await import({json.dumps((S / 'actions.js').as_uri())}); const SH=await import({json.dumps((S / 'shot.js').as_uri())});"
            f" const PP=await import({json.dumps((S / 'people.js').as_uri())}); const FF=await import({json.dumps((S / 'figure.js').as_uri())});"
            f" const PA=()=>import({json.dumps((S / 'paper.js').as_uri())}); const D=JSON.parse((await import('node:fs')).readFileSync(0,'utf8'));"
            f" const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], input=json.dumps(data), capture_output=True, text=True, timeout=600, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def dist(a, b): return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def angle(a, b):
    la, lb = math.hypot(*a), math.hypot(*b)
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (la * lb or 1)))))


# ------------------------------------------------------------------ A: failed contact
# (who reaches, who or what is there, where it is, the actor's yaw): beside = both face the camera, before = face to face, table = a thing on a table between
PAIRS = {"equal beside": (1.0, 1.0, (0.95, 0.0), 0.0), "tall on small before": (1.10, 0.62, (0.0, 0.85), 0.0), "small on tall before": (0.62, 1.10, (-0.1, 0.8), 0.0),
         "equal close beside": (1.0, 1.0, (0.78, 0.0), 0.0), "equal across a table": (0.955, 1.0, (0.0, 1.05), 0.0), "tall, a cup across a table": (1.10, None, (0.15, 0.80), 0.0), "small, a cup across a table": (0.80, None, (-0.2, 0.60), 0.0)}

DEED = r"""
  const fig = new FF.Figure({...PP.LOOKS.you, k: D.k, name: 'own', headK: D.k < 0.8 ? 1.12 : 1});
  const c = { from: {x: 0, z: 0, yaw: D.yaw}, fig, seed: 2, d: 3, target: D.other ? [D.at[0], 1.5 * D.other, D.at[1]] : [D.at[0], 0.75, D.at[1]], ...(D.other ? { them: {x: D.at[0], z: D.at[1], k: D.other, y: 1.2 * D.other} } : {}) };
  const fn = A.DEEDS[D.name](c), rows = [], v = p => [p.x, p.y, p.z], V3 = new (fig.root.position.constructor)();
  for (let n = 0; n <= Math.ceil(fn.d * 25) + 8; n++) { const P = fn(n / 25); fig.apply(P); const J = fig.joints(P), hand = {};
    for (const s of ['L', 'R']) { hand[s] = []; for (const nm of ['palm' + s, 'f' + s + 0, 'f' + s + 1, 'f' + s + 2, 'f' + s + 3, 'f' + s + 4]) { const a = fig.lofts[nm].pos.array; for (let i = 0; i < a.length; i += 3) { V3.set(a[i], a[i + 1], a[i + 2]).applyMatrix4(fig.root.matrix); hand[s].push([V3.x, V3.y, V3.z]); } } }
    const dir = (a, b) => v(b.clone().sub(a)), seg = {};
    for (const s of ['L', 'R']) { const a = J['arm' + s], g = J['leg' + s]; Object.assign(seg, { ['upper' + s]: dir(a.sh, a.el), ['fore' + s]: dir(a.el, a.wr), ['hand' + s]: v(a.hd), ['thigh' + s]: dir(g.hj, g.kn), ['shin' + s]: dir(g.kn, g.ank) }); }
    const axis = (q, x, y, z) => v(new (J.hip.constructor)(x, y, z).applyQuaternion(q));
    Object.assign(seg, { spine: dir(J.hip, J.nb), chest: axis(J.qC, 0, 0, 1), head: axis(J.qH, 0, 0, 1) });
    rows.push({ n, hand, seg, x: P.x, z: P.z, lean: P.lean, hp: P.hp, eyes: P.eyes || null, eyesK: P.eyesK || 0, curl: { L: P.gL.curl, R: P.gR.curl },
      arm: { L: v(J.armL.wr.clone().sub(J.armL.sh)), R: v(J.armR.wr.clone().sub(J.armR.sh)) }, wr: { L: v(J.armL.wr.clone().multiplyScalar(fig.k)), R: v(J.armR.wr.clone().multiplyScalar(fig.k)) },
      headAt: v(J.headPos.clone().multiplyScalar(fig.k)), chestAt: v(J.nb.clone().multiplyScalar(fig.k)), hipAt: v(J.hip.clone().multiplyScalar(fig.k)) }); }
  return { rows, d: fn.d, aim: fn.aim, lack: fn.lack || 0, full: fig.D.up + fig.D.fore };
"""
_GOT = {}


def deed(name, pair):
    if (name, pair) not in _GOT:
        k, other, at, yaw = PAIRS[pair] if isinstance(pair, str) else pair
        g = js(DEED, name=name, k=k, other=other, at=at, yaw=yaw)
        side = max("LR", key=lambda s: max(dist(r["wr"][s], g["rows"][0]["wr"][s]) for r in g["rows"]))
        for r in g["rows"]: r["gap"] = min(dist(q, g["aim"]) for q in r["hand"][side])
        _GOT[(name, pair)] = dict(g, side=side, k=k, other=other, at=at)
    return _GOT[(name, pair)]


@pytest.mark.parametrize("pair", PAIRS)
@pytest.mark.parametrize("name", NEW)
def test_a_nothing_touches_no_joint_jumps_and_the_arm_keeps_its_reach(name, pair):
    g = deed(name, pair); rows = g["rows"]; k, other, at = g["k"], g["other"], g["at"]
    assert not g["lack"], g["lack"]
    assert min(r["gap"] for r in rows) >= 0.04, (min(r["gap"] for r in rows), [round(r["gap"], 3) for r in rows])
    for r in rows:
        for s in "LR":
            assert math.hypot(*r["arm"][s]) <= g["full"] * 0.986 + 1e-6, (r["n"], s, math.hypot(*r["arm"][s]), g["full"])      # never stretched
            if other:      # nor into the other one: his coat is 0.17 m from his middle at k = 1
                near = min(math.hypot(q[0] - at[0], q[2] - at[1]) for q in r["hand"][s])
                assert near - 0.17 * other >= 0.04, (r["n"], s, near)
        if other:      # no head and no chest into him either
            for part, room in (("headAt", 0.12), ("chestAt", 0.12)):
                assert math.hypot(r[part][0] - at[0], r[part][2] - at[1]) > 0.17 * other + room * k, (r["n"], part, r[part])
    for a, b in zip(rows, rows[1:]):
        for part, v in a["seg"].items():
            assert angle(v, b["seg"][part]) <= 25.0, (name, pair, part, a["n"], angle(v, b["seg"][part]))


@pytest.mark.parametrize("pair", PAIRS)
def test_a_stop_short_stands_open_before_it_then_sinks_and_the_head_goes_last(pair):
    g = deed("stop_short", pair); rows = g["rows"]; s = g["side"]
    assert abs(g["d"] - 2.2) < 0.15, g["d"]
    stop = [r for r in rows if 0.06 <= r["gap"] <= 0.12]
    still, run = [], []
    for a, b in zip(rows, rows[1:]):
        if 0.06 <= b["gap"] <= 0.12 and dist(a["wr"][s], b["wr"][s]) < 0.008: run.append(b)
        else: still, run = max(still, run, key=len), []
    still = max(still, run, key=len)
    assert stop and len(still) >= 13, (len(still), [round(r["gap"], 3) for r in rows])      # the stop holds at least half a second
    closed = lambda r: sum(r["curl"][s])
    assert closed(still[-1]) > closed(rows[20]) + 0.5, (closed(rows[20]), closed(still[-1]))      # the fingers close a little ...
    assert closed(still[-1]) < 3.0, closed(still[-1])                                                # ... a little: no fist
    far = lambda r: dist(r["wr"][s], g["aim"])
    speed = [far(a) - far(b) for a, b in zip(rows, rows[1:])][:still[0]["n"]]; peak = speed.index(max(speed))
    assert peak < len(speed) // 2 and all(b <= a + 0.004 for a, b in zip(speed[peak:], speed[peak + 1:])), speed      # slower and slower
    end = rows[-1]
    assert far(end) > far(still[-1]) + 0.15 and end["hp"] > still[-1]["hp"] + 0.2, (far(end), end["hp"], still[-1]["hp"])      # the hand sank, the head went down
    sinks = next(r["n"] for r in rows if r["n"] > still[0]["n"] and far(r) > far(still[0]) + 0.03)
    bows = next(r["n"] for r in rows if r["n"] > still[0]["n"] and r["hp"] > still[0]["hp"] + 0.05)
    assert bows > sinks, (sinks, bows)
    for r in rows[6:still[-1]["n"]]:
        assert r["eyes"] == pytest.approx(g["aim"]) and r["eyesK"] == 1, (r["n"], r["eyes"], r["eyesK"])      # eyes on it until the stop


@pytest.mark.parametrize("pair", PAIRS)
def test_a_miss_closes_on_air_and_the_body_follows_half_a_step(pair):
    g = deed("miss", pair); rows = g["rows"]; s = g["side"]
    assert abs(g["d"] - 1.1) < 0.1, g["d"]
    near = min(rows, key=lambda r: r["gap"])
    assert near["gap"] <= 0.14 and near["n"] <= 14, (near["n"], near["gap"])      # a real grab, and a quick one
    assert sum(rows[min(near["n"] + 3, len(rows) - 1)]["curl"][s]) > 4.0, "the hand does not close"
    ahead = lambda r: ((r["hipAt"][0]) * g["at"][0] + (r["hipAt"][2]) * g["at"][1]) / math.hypot(*g["at"])
    assert 0.08 <= max(ahead(r) for r in rows) - ahead(rows[0]) <= 0.35, [round(ahead(r), 3) for r in rows]
    assert ahead(rows[-1]) - ahead(rows[0]) > 0.05 and abs(ahead(rows[-1]) - ahead(rows[-4])) < 0.01      # he has caught himself and stands
    for r in rows[4:near["n"]]:
        assert r["eyes"] == pytest.approx(g["aim"]) and r["eyesK"] == 1, (r["n"], r["eyes"])


def test_a_the_nearer_hand_goes_a_far_thing_is_leant_to_and_one_much_further_is_said():
    for x, want in ((0.7, "L"), (-0.7, "R")):
        assert deed("stop_short", (1.0, None, (x, 0.3), 0.0))["side"] == want, x
    near, far = deed("stop_short", (1.0, None, (0.1, 0.55), 0.0)), deed("stop_short", (1.0, None, (0.1, 0.9), 0.0))
    stop = lambda g: g["rows"][32]
    assert not near["lack"] and not far["lack"] and stop(far)["lean"] > stop(near)["lean"] + 0.15, (stop(near)["lean"], stop(far)["lean"])
    assert 0.06 <= stop(far)["gap"] <= 0.12
    gone = deed("stop_short", (1.0, None, (0.0, 2.2), 0.0))
    assert gone["lack"] > 50 and stop(gone)["gap"] > 0.5, (gone["lack"], stop(gone)["gap"])      # said, in centimetres; and no arm grew
    assert max(math.hypot(*r["arm"][gone["side"]]) for r in gone["rows"]) <= gone["full"] * 0.986 + 1e-6


def test_a_paper_js_aims_at_the_other_one_says_what_is_too_far_and_shows_the_hand():
    assert js("return ['stop_short', 'miss'].map(a => SH.works({ action: a }))") == [True, True]
    paper = (S / "paper.js").read_text(encoding="utf-8")
    assert "them" in paper and "fn.lack" in paper and "lack('reach'" in paper


# ------------------------------------------------------------------ B: the words
def _row(who=None, beats=None, **kw):
    lines = [{"say": "one two three four five six", "who": "hero", "place": "street"}]
    rooms = [{"place": "street", "set": "street"}]
    one = lambda n, spot, **k: dict({"person": n, "spot": spot, "to_spot": None, "action": "idle", "target": None, "faces": None, "face": "calm", "holds": None}, **k)
    row = {"line": 0, "word": 0, "kind": "scene", "place": "street", "light": "day", "camera": {"view": "front", "on": "hero", "size": "whole", "move": "still"},
           "who": who or [one("hero", "a"), one("nina", "b")], "things": [], "insert": None, "beats": beats or [], "wants": "x", "sound": "", **kw}
    r = SW.norm(row, lines, rooms, {"hero", "nina"})
    return r, SW.row_faults(r, lines, {"hero", "nina"}, rooms)


def test_b_the_new_words_are_checked_and_a_wrong_value_is_a_fault_with_a_plain_sentence():
    assert SR.FAILED == NEW and all(n in SR.ACTIONS and n in SR.DEED_LINES for n in NEW) and SR.HOLD_S == (0.4, 2.5)
    assert js(f"return {json.dumps(list(NEW))}.filter(n => !A.DEEDS[n])") == []
    who = lambda action, target: [{"person": "hero", "spot": "a", "action": action, "target": target, "face": "calm"}]
    for n in NEW:
        assert _row(who(n, "cup"), things=[{"what": "cup", "at": "c"}])[1] == [], n
        assert any(n in f and "target" in f for f in _row(who(n, None))[1]), n
        assert any(n in f and "target" in f for f in _row(who(n, "b"))[1]), n      # a spot is nothing to want
        assert any(n in f and "target" in f for f in _row(who(n, "hero"))[1]), n      # nor is he himself
        assert any(n in f and "target" in f for f in _row(who("idle", None), beats=[{"at": 0.5, "who": 0, "action": n}])[1]), n
    r, F = _row(beats=[{"at": 0.5, "who": 0, "hold": 1.2, "freeze": ["Nina"]}], hold=0.4, freeze=[])
    assert F == [] and r["hold"] == 0.4 and r["freeze"] == [] and r["beats"][0]["hold"] == 1.2 and r["beats"][0]["freeze"] == ["nina"], (r, F)
    plain = _row(beats=[{"at": 0.5, "who": 0, "face": "sad"}])[0]
    assert "hold" not in plain and "freeze" not in plain and set(plain["beats"][0]) == {"at", "who", "action", "face", "faces"}      # without the word, the row as before
    for bad in (0.3, 2.6, "long", True, [1]):
        for F in (_row(hold=bad)[1], _row(beats=[{"at": 0.5, "who": 0, "hold": bad}])[1]):
            assert any(f.startswith("hold ") and "0.4 to 2.5 seconds" in f for f in F), (bad, F)
    for bad in (["boss"], "nina", [3]):
        assert any(f.startswith("freeze ") for f in _row(hold=1.0, freeze=bad)[1]), bad
    assert any(f.startswith("freeze ") and "without a hold" in f for f in _row(freeze=["nina"])[1])


def test_b_the_writer_is_told_all_three():
    s = SW.shots_system({"hero", "nina"})
    line = {n: SR.DEED_LINES[n] for n in NEW}
    assert all(x in s for x in line.values()) and all("one person" in x and any(c.isdigit() for c in x) for x in line.values())
    assert "once a film at most" in line["stop_short"] and "may not" in line["stop_short"] and "lost for good" in line["miss"]
    hold = [x for x in s.splitlines() if '"hold"' in x]
    assert hold and all(w in " ".join(hold) for w in ('"freeze"', "0.4 to 2.5", "right before or right after the strongest moment", "at most 3", "4 s"))


def _ten(*holds):
    lines = [CW.read_line({"say": "one two three four five six seven eight", "who": "hero", "place": "street"}) for _ in range(10)]
    rows = [W.a_row(i, 0, lines[i]) for i in range(10)]
    rows = [SW.norm(r, lines, [{"place": "street", "set": "street"}], {"hero"}) for r in rows]
    for i, h in enumerate(holds): rows[2 * i + 1]["hold"] = h
    return rows, lines


def test_b_three_holds_and_4_s_are_wanted_more_are_faults():
    assert (LIFE.HOLDS_MOST, LIFE.HOLDS_ALL_S) == (3, 4.0)
    for holds in ((1.0,), (1.0, 1.0, 2.0)):
        rows, lines = _ten(*holds)
        assert len(rows) == 10 and LIFE.hold_faults(rows) == [] and not [f for f in SW.hard_faults(rows, lines, {"hero"}, [{"place": "street", "set": "street"}]) if "hold" in f]
    for holds, at in (((0.5, 0.5, 0.5, 0.5), 7), ((1.5, 1.5, 1.5), 5)):
        rows, lines = _ten(*holds)
        got = LIFE.hold_faults(rows)
        assert [i for i, _f in got] == [at] and "hold" in got[0][1], got
        assert f"row {at}: {got[0][1]}" in SW.hard_faults(rows, lines, {"hero"}, [{"place": "street", "set": "street"}])
    rows, lines = _ten(1.0, 1.0, 1.0, 1.0); clock = CW.estimate(lines)
    wanted = LIFE.wanted_stills(rows, clock)
    assert len(wanted) == 3 and all(b - a == pytest.approx(1.0) for a, b in wanted), wanted      # the fourth is not wanted
    assert wanted[0][0] == pytest.approx(CW._start(rows[1], clock), abs=0.05)
    left = CC.unheld([(wanted[0][0], 1.0)], {"held": wanted})
    assert left[0][1] == pytest.approx(0.0, abs=1e-6)
    assert "wanted_stills" in pathlib.Path(CC.__file__).read_text(encoding="utf-8")


def test_b_the_writer_gets_the_fourth_hold_back_and_what_stays_loses_it(tmp_path):
    def shots(prompt):
        got = w.shots(prompt)
        for x in got["rows"]:
            if x["word"] == 0 and x["line"] % 4 == 1: x["hold"] = 1.0      # ten holds
        return got
    w = W.Planted(); purse, book = W.box(tmp_path); lines = W.paper()
    w.say = {"shots": shots}
    rows = SW.shots_step(lines, W.SPINE, [{"place": p, "set": p} for p in W.PLACES], purse, w, book)
    asked = [p for _r, step, p, *_ in w.log if step == "reshoot"]
    assert len(asked) == 1 and "at most 3 holds" in asked[0], w.steps()
    assert LIFE.hold_faults(rows) == [] and sum("hold" in r for r in rows) == 3      # asked once; the answer kept them: code takes the word off, the shots stay


# ------------------------------------------------------------------ B: never cut inside it
def _long(beats=(), **kw):
    lines = [CW.read_line({"say": "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty", "who": "hero", "place": "street", "shown": "ONE RULE"})]
    rooms = [{"place": "street", "set": "street"}]
    r = SW.norm(dict(W.a_row(0, 0, lines[0]), beats=list(beats), **kw), lines, rooms, {"hero"})
    return [r], lines, rooms


def _windows(rows, lines):
    """[(row, the second the hold begins, the second it ends)] on the estimated clock."""
    clock = CW.estimate(lines); d = CW.lengths(rows, lines, clock); out = []
    for i, r in enumerate(rows):
        for at, secs, _f in SR.holds(r): out.append((i, CW._start(r, clock) + at * d[i], CW._start(r, clock) + min(d[i], at * d[i] + secs)))
    return out


@pytest.mark.parametrize("rows_of", [lambda: _long(hold=2.5), lambda: _long(beats=[{"at": 0.4, "who": 0, "hold": 2.0, "freeze": []}]), lambda: _long(beats=[{"at": 0.7, "who": 0, "hold": 1.5}])])
def test_b_no_cut_falls_inside_a_hold_and_none_is_lost(rows_of):
    rows, lines, rooms = rows_of(); clock = CW.estimate(lines)
    (_i, a, b), = _windows(rows, lines)
    for new in (SW.fill(rows, lines, rooms), SW.inserts(rows, lines)):
        starts = [CW._start(r, clock) for r in new]
        assert not [s for s in starts if a + 1e-3 < s < b - 1e-3], (a, b, starts)
        got = _windows(new, lines)
        assert len(got) == 1 and got[0][1] == pytest.approx(a, abs=0.02) and got[0][2] - got[0][1] == pytest.approx(b - a, abs=0.02), (a, b, got, new)
    assert len(SW.fill(rows, lines, rooms)) > 1      # a long shot is still cut, beside the hold


def test_b_a_line_that_would_cut_into_a_hold_waits():
    lines = [CW.read_line({"say": "one two three", "who": "hero", "place": "street"}), CW.read_line({"say": "four five six seven eight", "who": "boss", "place": "street"})]
    rooms = [{"place": "street", "set": "street"}]
    r = SW.norm(W.a_row(0, 0, lines[0]), lines, rooms, {"hero", "boss"})
    assert len(SW._order([dict(r)], lines, rooms)) == 2      # as before: the speaker is put into the picture
    assert len(SW._order([dict(r, hold=2.0)], lines, rooms)) == 1


def test_b_a_hold_does_not_end_the_shot_on_a_new_face_of_codes_own():
    rows, lines, _rooms = _long(beats=[{"at": 0.3, "who": 0, "face": "sad"}, {"at": 0.8, "who": 0, "hold": 1.0}])
    assert SW._ends_changed(rows[0]) and [b["at"] for b in SW.close(rows, lines)[0]["beats"]] == [0.3, 0.8]


# ------------------------------------------------------------------ B: the paper and the picture's sums
def _film(freeze):
    lines = [CW.read_line({"say": " ".join(["so"] * 10), "who": "hero", "place": "street"}), CW.read_line({"say": "and then it rains", "who": "hero", "place": "street"})]
    who = [{"person": "hero", "spot": "b", "to_spot": None, "action": "talk", "target": None, "faces": "nina", "face": "calm", "holds": None},
           {"person": "nina", "spot": "d", "to_spot": "c", "action": "walk", "target": None, "faces": "hero", "face": "calm", "holds": None}]
    row = lambda i, **kw: dict({"line": i, "word": 0, "kind": "scene", "place": "street", "set": "street", "light": "rain", "camera": {"view": "front", "on": "all", "size": "whole", "move": "still"},
                                "who": copy.deepcopy(who), "things": [], "insert": None, "beats": [], "wants": "x", "sound": "", "crowd": [{"n": 4, "deed": "walk_by"}]}, **kw)
    rows = [row(0, camera={"view": "front", "on": "all", "size": "whole", "move": "push_in"}, beats=[{"at": 0.25, "who": 0, "action": None, "face": None, "faces": None, "hold": 1.2, "freeze": freeze}]), row(1)]
    return rows, CW.estimate(lines)


def test_b_the_paper_says_where_it_stands_and_no_push_crosses_it():
    rows, clock = _film(["hero"]); p = CST.paper(rows, clock, 0); s = p["shots"][0]; n = s["to"] - s["from"]
    assert s["protect"] == [[round(0.25 * n), round(0.25 * n) + 30, ["hero"]]] and "protect" not in p["shots"][1], s["protect"]
    for i, (x, y) in CST.pushes(rows, clock).items():
        if i == 0: assert y <= s["protect"][0][0] or x >= s["protect"][0][1], (x, y, s["protect"])
    got = js("""const s = { protect: [[20, 50, []], [70, 80, ['a']]] }, at = (n, w) => Math.round(SH.paused(s, n / 25, 25, w) * 25 * 1e6) / 1e6;
      return [null, 'a', 'b'].map(w => [0, 19, 20, 35, 50, 51, 75, 90].map(n => at(n, w)));""")
    assert got == [[0, 19, 20, 20, 20, 21, 40, 50], [0, 19, 20, 20, 20, 21, 40, 50], [0, 19, 20, 20, 20, 21, 45, 60]], got      # who = none named: the camera; an unnamed one is not in the second


def test_b_a_beat_that_only_holds_is_no_new_piece_of_acting():
    who = [{"person": "hero", "spot": "b", "action": "idle", "faces": "nina", "face": "calm"}]
    turn = {"at": 0.4, "who": 0, "action": None, "face": "sad", "faces": "you"}
    shots = lambda beats: [{"from": 0, "to": 50, "who": who, "beats": beats}]
    pieces = lambda beats: js("return SH.deeds(D.shots, 25)", shots=shots(beats))
    assert pieces([turn, {"at": 0.45, "who": 0, "action": None, "face": None, "faces": None, "hold": 1.0}]) == pieces([turn])      # a turn of the head still going is not snapped


def test_a_paper_js_reaches_for_the_other_one_and_stops_before_him_and_says_what_is_too_far():
    who = [{"person": "hero", "spot": "b", "action": "stop_short", "target": "nina", "faces": "nina", "face": "calm"}, {"person": "nina", "spot": "d", "action": "idle", "faces": "hero", "face": "calm"}]
    paper = lambda near: {"fps": 25, "place": "street", "frames": 55, "t0": 0, "said": [], "shots": [{"from": 0, "to": 55, "row": 0, "kind": "scene", "place": "street", "set": "street", "light": "day",
                          "camera": {"view": "front", "on": "all", "size": "whole", "move": "still"}, "who": who, "things": [], "beats": [], "sound": "", **({"near": {"hero": "nina"}} if near else {})}]}
    body = r"""
      globalThis.fetch = async () => ({ json: async () => D.paper });
      const now = {}, lacks = [], apply = FF.Figure.prototype.apply;
      FF.Figure.prototype.apply = function (P) { apply.call(this, P); now[this.name] = { hip: this.J.hip.toArray(), hands: ['armL', 'armR'].map(a => this.J[a].wr.clone().addScaledVector(this.J[a].hd, 0.17).toArray()) }; };
      const R = { render() {}, info: { render: { calls: 0, triangles: 0 } }, domElement: {} }, rows = [];
      await (await PA()).film(R, 192, 108, async () => rows.push({ ...now }), { pass: '0', at: D.at }, () => {}, n => lacks.push(...Object.keys(n.lacks || {})));
      return { rows, lacks };
    """
    for near in (True, False):
        got = js(body, paper=paper(near), at=",".join(map(str, range(55))))
        reach = [min(math.hypot(h[0] - r["nina"]["hip"][0], h[2] - r["nina"]["hip"][2]) for h in r["you"]["hands"]) for r in got["rows"]]
        said = [x for x in got["lacks"] if x.startswith("reach hero to nina")]
        if near: assert not said and 0.2 < min(reach) < 0.4, (min(reach), got["lacks"])      # 1.15 m apart: to 8 cm before his side, 0.19 m from his middle
        else: assert said and min(reach) > 0.4, (min(reach), got["lacks"])


DRAW = r"""
  const paper = D.paper; globalThis.fetch = async () => ({ json: async () => paper });
  const now = {}, apply = FF.Figure.prototype.apply;
  FF.Figure.prototype.apply = function (P) { apply.call(this, P); const J = this.J, v = p => p.toArray();
    now[this.name] = [J.headPos, J.nb, J.hip, ...['armL', 'armR'].flatMap(a => [J[a].sh, J[a].el, J[a].wr, J[a].hd]), ...['legL', 'legR'].flatMap(a => [J[a].kn, J[a].ank])].flatMap(v);
    const mesh = []; this.root.traverse(o => { const g = o.isMesh && o.geometry, a = g && g.getAttribute('position'); if (!a) return; const n = g.drawRange.count; if (n === Infinity) { for (const x of a.array) mesh.push(x); return; } for (let i = 0; i < n; i++) { const k = g.index.array[i] * 3; mesh.push(a.array[k], a.array[k + 1], a.array[k + 2]); } }); now[this.name + ':mesh'] = mesh; };      // the ink lines: only as far as they are drawn
  let scene, cam; const R = { render: (sc, c) => { scene = sc; cam = c; }, info: { render: { calls: 0, triangles: 0 } }, domElement: {} }, frames = {};
  const film = await (await PA()).film(R, 192, 108, async name => { const n = +name.slice(1, 6), crowd = [];
    scene.children.filter(o => o.name === 'crowd' && o.visible).forEach(o => o.traverse(m => { const a = m.isMesh && m.geometry.getAttribute('position'); if (a) for (let i = 0; i < a.array.length; i += 7) crowd.push(a.array[i]); }));
    frames[n] = { cam: [...cam.position.toArray(), ...cam.quaternion.toArray(), cam.fov], crowd, ...now }; }, { pass: '0', at: D.at }, () => {});
  const far = (a, b) => a.length !== b.length ? 1e9 : a.reduce((m, v, i) => Math.max(m, Math.abs(v - b[i])), 0), F = Object.keys(frames).map(Number).sort((a, b) => a - b), step = {};
  for (const k of Object.keys(frames[F[0]])) step[k] = F.slice(1).map(n => far(frames[n][k], frames[n - 1][k]));
  return { step, first: Object.fromEntries(Object.keys(frames[F[0]]).map(k => [k, F.map(n => far(frames[n][k], frames[D.from][k]))])) };
"""


@pytest.mark.parametrize("freeze", [["hero"], []])
def test_b_paper_js_keeps_the_named_and_the_camera_while_all_else_goes_on_and_then_nothing_jumps(freeze):
    rows, clock = _film(freeze); p = CST.paper(rows, clock, 0); s = p["shots"][0]; a, b, _who = s["protect"][0]; end = s["to"]
    draw = lambda paper: js(DRAW, paper=paper, at=",".join(map(str, range(end))), **{"from": a})
    got = draw(dict(p, said=[])); spoken = draw(p); held = range(a + 1, b)      # said = the voice's words, for the lips
    assert max(spoken["first"]["you"][n] for n in held) < 1e-6 and max(spoken["first"]["you:mesh"][n] for n in held) > 1e-4, "a held speaker's lips keep the voice"
    step, first = got["step"], got["first"]      # step[k][n - 1] = how much k changed from frame n - 1 to n
    for k in ["cam", "you", "you:mesh"] + ([] if freeze else ["nina", "nina:mesh"]):      # the figure of "hero" is drawn as "you"
        assert max(first[k][n] for n in held) < 1e-6, (k, max(first[k][n] for n in held))
    assert min(step["crowd"][n - 1] for n in held) > 1e-4, "the crowd stands"
    if freeze: assert min(step["nina"][n - 1] for n in held) > 1e-4, "who is not named stands"
    for k in ["cam", "you"] + ([] if freeze else ["nina"]):
        others = [x for n, x in enumerate(step[k], 1) if n < a or n > b + 1]
        assert step[k][b - 1] <= 1e-6 and step[k][b] <= max(others) + 1e-6, (k, step[k][b - 1], step[k][b], max(others))      # the frame after it
    assert max(step["cam"][n - 1] for n in range(1, a)) > 1e-4 and max(step["cam"][n - 1] for n in range(b + 1, end)) > 1e-4      # the writer's push in moved before and goes on after
    assert max(step["you"][n - 1] for n in range(b + 1, end)) > 1e-4
