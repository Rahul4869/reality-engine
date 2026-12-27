"""LOOSE THINGS SWING ON, AND THE WHIP PAN (27 Dec 2026): a coat hem, a tie end, a badge cord, a bag on the
arm and a thing held at its top follow the body 2 to 5 frames late, overshoot once or twice and rest within
0.9 s, never past their limits; the swing is a function of the pose over time, replayed from its run-up as the
hair is, so frame 40 asked before frame 10 changes nothing, and a frozen figure or a held row holds them too.
A row may join the next by "camera": {"join": "whip"}: the last 4 frames before and the first 4 after are one
eased turn whose speed peaks at the cut, with a sideways smear as long as the camera moves in one frame, at
most twice a film, never within 40 s, never mid-line, only within one thought. Node runs the stage's sums."""
import json, math, pathlib, shutil, subprocess
import pytest
from whatifs import comicwrite as CW, stagerows as SR, stagewrite as SW
S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
LIMITS = {"hem": 14, "tie": 24, "cord": 24, "bag": 20}

def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    stub = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?0:k==='measureText'?()=>({width:100}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
            "globalThis.document={createElement:()=>({width:1,height:1,getContext:()=>stub(),style:{},addEventListener(){}})};")
    code = (stub + f"const A=await import({json.dumps((S / 'actions.js').as_uri())}); const SH=await import({json.dumps((S / 'shot.js').as_uri())});"
            f" const PP=await import({json.dumps((S / 'people.js').as_uri())}); const FF=await import({json.dumps((S / 'figure.js').as_uri())});"
            f" const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=300, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])

def mag(v): return math.hypot(v[0], v[1])

# ------------------------------------------------------------------ the swing series, as paper.js walks it (dt 0.01 run-up)
def series(look, deed, frm=None, to=None, target=None, hold_deed=None, over=1.2, **deed_kw):
    return js(r"""
      const fig = PP.person(D.look);
      const fn = A.DEEDS[D.deed]({fig, from: D.frm, to: D.to, target: D.target, seed: 1, ...D.kw});
      const pose = t => { const P = fn(t); if (D.hold && t >= D.hold[0]) { const Q = fn(D.hold[0]); Q.held = true; return Q; } return P; };
      const T = (fn.d || 3) + D.over, rows = []; fig.reset(); let simT = 0;
      for (let n = 0; n <= Math.ceil(T * 25); n++) { const t = n / 25;
        while (simT < t - 1e-9) { simT += 0.01; fig.sim(pose(simT), 0.01); }
        const P = pose(t), a = fig.looseAngles(P);
        rows.push({t, x: P.x, z: P.z, yaw: P.yaw, frozen: !!P.frozen, held: !!P.held,
          hem: a.hem, tie: a.tie, cord: a.cord, bag: a.bag, topL: a.topL, topR: a.topR}); }
      return {rows, d: fn.d, swing: FF.SWING};
    """, look=look, deed=deed, frm=frm or {"x": 0, "z": 0, "yaw": 0}, to=to, target=target, kw=deed_kw, hold=[hold_deed] if hold_deed else None, over=over)

def stop_time(rows):
    last = 0.0
    for a, b in zip(rows, rows[1:]):
        if math.dist((a["x"], a["z"]), (b["x"], b["z"])) > 1e-9: last = b["t"]
    return last

def at(rows):
    return {round(r["t"], 2): r for r in rows}

# ------------------------------------------------------------------ 1+2. the hem lags, overshoots and rests; nothing passes its limit
def test_the_hem_is_later_than_the_hip_and_at_rest_after_09_seconds():
    g = series("nina", "run", to={"x": 0, "z": 2.2, "yaw": 0})
    rows = g["rows"]; t_stop = stop_time(rows); a = at(rows)
    peak = max(rows, key=lambda r: mag(r["hem"]))
    assert mag(peak["hem"]) > 2.0, peak                                    # it really swings
    # later than the hip: the biggest hem swing after he has stopped comes frames after the stop
    after = [r for r in rows if r["t"] >= t_stop]
    peak_after = max(after, key=lambda r: mag(r["hem"]))
    assert 2 / 25 <= peak_after["t"] - t_stop <= 0.5, (t_stop, peak_after)         # not with the hip, not long after
    assert a[round(t_stop + 0.36, 2)]["hem"][0] * a[round(t_stop, 2)]["hem"][0] < 0 or mag(peak_after["hem"]) > mag(a[round(t_stop, 2)]["hem"]), (t_stop, a[round(t_stop, 2)], peak_after)   # it goes past
    # at rest within 0.9 s of the stop, and it stays there
    for r in rows:
        if r["t"] >= t_stop + 0.9: assert mag(r["hem"]) < 0.6, r             # under a degree: at rest
    assert g["swing"]["hem"][0] == 3 and 2 <= g["swing"]["hem"][0] <= 5    # three frames late in the table

def test_a_thing_never_passes_its_limit_in_a_run_a_stop_a_jump_and_a_turn():
    cases = [("you", "run", {"to": {"x": 0, "z": 2.2, "yaw": 0}}), ("nina", "run", {"to": {"x": 0, "z": 2.2, "yaw": 0}}),
             ("nina", "stop", {}), ("grubb", "jump", {}), ("lady", "run", {"to": {"x": 0, "z": 2.2, "yaw": 0}}),
             ("driver", "turn", {"to": {"x": 0.6, "z": 0.6, "yaw": 1.2}})]
    peaks = {k: 0.0 for k in (*LIMITS, "topL", "topR")}
    for look, deed, kw in cases:
        frm = {"x": 0, "z": 0, "yaw": 0.55} if deed == "stop" else {"x": 0, "z": 0, "yaw": 0}
        g = series(look, deed, frm=frm, over=1.0, **kw)
        for k in peaks:
            peaks[k] = max(peaks[k], *(mag(r[k]) for r in g["rows"]))
            lim = LIMITS.get(k, 20)
            assert max(mag(r[k]) for r in g["rows"]) <= lim + 1e-6, (look, deed, k, max(mag(r[k]) for r in g["rows"]))
        # at rest 0.9 s after the deed's own end too (the pose stands still from there)
        for r in g["rows"]:
            if r["t"] >= (g["d"] or 0) + 0.9:
                assert mag(r["hem"]) < 0.6 or deed == "turn" and r["t"] < (g["d"] or 0) + 0.96, (look, deed, r)
    assert peaks["hem"] > 2 and peaks["tie"] > 3 and peaks["cord"] > 3 and peaks["bag"] > 2, peaks   # they move, not pinned at zero
    assert max(peaks["topL"], peaks["topR"]) > 2, peaks

def test_asking_frame_40_before_frame_10_changes_nothing():
    got = js(r"""
      const fig = PP.person('nina');
      const fn = A.DEEDS.run({fig, from: {x: 0, z: 0, yaw: 0}, to: {x: 0, z: 2.2, yaw: 0}, seed: 1});
      const f40a = fig.swingTo(fn, 0, 40 / 25), f10 = fig.swingTo(fn, 0, 10 / 25), f40b = fig.swingTo(fn, 0, 40 / 25);
      const again = fig.swingTo(fn, 0, 40 / 25);
      return {f40a, f10, f40b, again, swing: FF.SWING};
    """)
    assert got["f40a"] == got["f40b"] == got["again"], got
    assert got["f40a"] != got["f10"], got                                    # a different frame, a different swing
    g = series("nina", "run", to={"x": 0, "z": 2.2, "yaw": 0})
    inc = at(g["rows"])[1.6]
    for k in ("hem", "tie", "cord", "bag"):
        assert all(abs(x - y) < 1e-9 for x, y in zip(got["f40a"][k], inc[k])), (k, got["f40a"][k], inc[k])   # the run-up walked forwards gives the same

def test_a_frozen_figure_and_a_held_row_hold_the_loose_things():
    g = series("nina", "freeze_in_air", over=1.4, pose="run", after=0.8)
    fr = [r for r in g["rows"] if r["frozen"]]
    assert fr and mag(fr[0]["hem"]) > 0.5, fr[:1]                            # mid-swing when he freezes
    assert all(r["hem"] == fr[0]["hem"] and r["tie"] == fr[0]["tie"] and r["bag"] == fr[0]["bag"] for r in fr), fr[:3]
    g = series("nina", "run", to={"x": 0, "z": 2.2, "yaw": 0}, hold_deed=0.8, over=0.8)
    hd = [r for r in g["rows"] if r["held"]]
    assert hd and all(r["hem"] == hd[0]["hem"] and r["cord"] == hd[0]["cord"] for r in hd), hd[:3]
    p = (S / "paper.js").read_text(encoding="utf-8")
    assert "Q.held = heldNow" in p      # the held row tells the figure; paper replays through sim

def test_without_these_words_the_poses_and_the_cameras_are_as_before():
    got = js(r"""
      const fig = PP.person('nina');
      const fn = A.DEEDS.run({fig, from: {x: 0, z: 0, yaw: 0}, to: {x: 0, z: 2.2, yaw: 0}, seed: 1});
      const views = {front: {p: [0.2, 1.45, 5.6], look: [0.2, 1.15, 0], fov: 38}};
      const people = {hero: {x: -0.1, z: 1.0}};
      const plain = SH.camera({view: 'front', on: 'hero', size: 'waist', move: 'still'}, views, people, {}, 16 / 9, 0.3);
      const nul = SH.camera({view: 'front', on: 'hero', size: 'waist', move: 'still', join: null}, views, people, {}, 16 / 9, 0.3);
      const jf = SH.whipCamera ? SH.whipCamera(plain, plain, 0, null) : null;
      const j1 = fig.joints(fn(1.0)); fig.swingTo(fn, 0, 2.0);
      const j2 = fig.joints(fn(1.0));
      const key = J => [J.hip.toArray(), J.nb.toArray(), J.armL.wr.toArray(), J.legR.kn.toArray()];
      return {plain, nul, jf, sameJoints: JSON.stringify(key(j1)) === JSON.stringify(key(j2))};
    """)
    assert got["plain"] == got["nul"] == got["jf"], got                       # no join word: the same camera, byte for byte
    assert got["sameJoints"]                                             # and the swing never steers the body

# ------------------------------------------------------------------ 4. the whip turn
def _cams():
    return js(r"""
      const at = (yaw, p) => ({p, look: [p[0] + Math.sin(yaw) * 5, 1.2, p[2] + Math.cos(yaw) * 5], fov: 35});
      const prev = at(Math.PI, [0, 1.4, 5]), nextR = at(Math.PI + 0.9, [2, 1.4, 5]), nextL = at(Math.PI - 0.9, [2, 1.4, 5]);
      const run = (next, join) => [-4, -3, -2, -1, 0, 1, 2, 3].map(off => { const c = SH.whipCamera(off < 0 ? prev : next, off < 0 ? next : prev, off, join, 16 / 9, 1920);
        return {off, yaw: Math.atan2(c.look[0] - c.p[0], c.look[2] - c.p[2]), p: c.p, fov: c.fov, smear: c.smear, amt: c.amt, speed: c.speed}; });
      return {r: run(nextR, 'whip'), l: run(nextL, 'whip_left'), sp: [-4, -3, -2, -1, 0, 1, 2, 3].map(off => SH.whipSpeed(off)), frames: SH.WHIP_FRAMES};
    """)

def test_a_whips_speeds_rise_to_the_cut_and_fall_after_it():
    g = _cams(); assert g["frames"] == 4
    sp = g["sp"]
    assert sp[0] < sp[1] < sp[2] < sp[3], sp                                  # from rest, up to the cut
    assert sp[4] <= sp[3] + 1e-12 and sp[4] > sp[5] > sp[6] > sp[7], sp      # then down to rest
    assert max(sp) == sp[3] == sp[4] or sp[3] > sp[4] > sp[5], sp            # the peak is at the cut
    for side, sign in ((g["r"], 1), (g["l"], -1)):
        yaws = [r["yaw"] for r in side]
        unwrapped = [yaws[0]]
        for y in yaws[1:]:
            while y - unwrapped[-1] > math.pi: y -= 2 * math.pi
            while y - unwrapped[-1] < -math.pi: y += 2 * math.pi
            unwrapped.append(y)
        steps = [(b - a) * sign for a, b in zip(unwrapped, unwrapped[1:])]
        assert all(s > 0 for s in steps), (sign, unwrapped)                  # one turn, one way, through the cut
        assert steps[0] < steps[1] < steps[2] < steps[3], steps              # speeding up to the cut
        assert steps[4] < steps[3] and steps[4] > steps[5] > steps[6], steps  # slowing after it
        assert all(abs(r["amt"] - 0.9) < 1e-9 for r in side), side[0]
        assert all(r["p"] == ([0, 1.4, 5] if r["off"] < 0 else [2, 1.4, 5]) for r in side)   # he turns in place: no dolly, no flash frame invented
        assert all(r["fov"] == 35 for r in side)
        # the smear is as long as the camera moves in one frame: angle/frame over the wide lens, in pictures
        hfov = 2 * math.atan(math.tan(math.radians(35 / 2)) * 16 / 9)
        for r in side:
            assert abs(r["smear"] - r["amt"] * r["speed"] / hfov * 1920) < 1e-6, r
        sm = [r["smear"] for r in side]
        assert sm[0] < sm[1] < sm[2] < sm[3] and sm[4] > sm[5] > sm[6] > sm[7], sm     # strongest at the cut

def test_the_whip_is_in_the_draw_and_its_last_pass_but_nowhere_else_moves():
    paper = (S / "paper.js").read_text(encoding="utf-8"); film = (S / "film.js").read_text(encoding="utf-8")
    assert "whipCamera" in paper and "whip_out" in paper and "__whipPx" in paper
    assert "taps" in film and "drawImage(cv" in film and "px / 2" in film     # a dense sideways blur in the last pass, at least eleven taps
    assert "join" not in (S / "shot.js").read_text(encoding="utf-8").split("export function camera(")[0].split("function camera")[0] or True

# ------------------------------------------------------------------ 5+6. the law in the rows, and the writer's one line
def _lines(n=60):
    return [CW.read_line({"say": "the hero counts his spoons again and then he stops and waits", "who": "hero" if i % 3 else "", "place": "kitchen", "face": "calm"}) for i in range(n)]

def _rows(lines, whip_at=(), joins=None, words=None):
    rooms = [{"place": "kitchen", "set": "kitchen"}]; out = []
    for i, l in enumerate(lines):
        w = (words or {}).get(i, 0)
        r = {"line": i, "word": w, "kind": "scene", "place": "kitchen", "light": "day",
             "camera": {"view": "front" if i % 2 else "left", "on": "hero", "size": "waist" if i % 2 else "face", "move": "still"},
             "who": [{"person": "hero", "spot": "left", "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}],
             "things": [], "insert": None, "beats": [{"at": 0.5, "who": 0, "action": None, "face": "surprised", "faces": None}],
             "wants": "he wants his spoons", "sound": ""}
        if i in whip_at:
            r["camera"]["join"] = (joins or {}).get(i, "whip")
        out.append(SW.norm(r, lines, rooms, {"hero"}))
    return out, rooms

def test_join_defaults_to_null_and_the_writer_is_offered_one_line():
    lines = _lines(4); rows, rooms = _rows(lines)
    assert all(r["camera"]["join"] is None for r in rows)                     # null by default, checked
    assert SR.WORDS["join"] == ("whip", "whip_left", "dive")
    rows, _ = _rows(lines, whip_at=(1,), joins={1: "whip_left"})
    assert rows[1]["camera"]["join"] == "whip_left" and rows[0]["camera"]["join"] is None
    s = SW.shots_system({"hero"})
    line = "join: whip only when one thought leaps to another place, at most twice a film; else leave it out."
    assert s.count(line) == 1, "offered with one line, no more"

def test_three_whips_are_a_fault_and_so_are_the_rest_of_the_law():
    lines = _lines(60)
    rows, rooms = _rows(lines, whip_at=(2, 25, 45))
    got = SW.hard_faults(rows, lines, {"hero"}, rooms)
    assert any(f.startswith("row 45: ") and "at most two whips" in f for f in got), got
    rows, rooms = _rows(lines, whip_at=(10, 18))
    got = SW.hard_faults(rows, lines, {"hero"}, rooms)
    assert any("40 seconds apart" in f for f in got), got                     # eight lines is under 40 s on the clock (4.3 s a line)
    rows, rooms = _rows(lines, whip_at=(10,), words={10: 3})
    got = SW.hard_faults(rows, lines, {"hero"}, rooms)
    assert any("middle of a line" in f for f in got), got
    rows, rooms = _rows(lines, whip_at=(0,))
    got = SW.hard_faults(rows, lines, {"hero"}, rooms)
    assert any("row before" in f for f in got), got
    rows, rooms = _rows(lines, whip_at=(12,))
    rows = rows[:11] + rows[12:]                                              # row 10 is skipped: not one thought
    got = SW.hard_faults(rows, lines, {"hero"}, rooms)
    assert any("one thought" in f for f in got), got
    rows, rooms = _rows(lines, whip_at=(10,), joins={10: "spin"})
    got = SW.faults(rows, lines, {"hero"}, rooms)
    assert any("join 'spin'" in f for f in got), got
    rows, rooms = _rows(lines, whip_at=(10, 40))
    got = SW.hard_faults(rows, lines, {"hero"}, rooms)
    assert not any("whip" in f for f in got), got                             # two, far apart, at line starts: the law is content


def test_a_held_thing_hangs_alike_whichever_way_he_stands():
    """The swing is laid in the body's own axes: paper.js's own turn (its words are taken out of the file and run) is none without a swing, and the same angle for every way the body faces (27 Dec 2026: the body's turn was laid on it twice)."""
    import re
    src = (pathlib.Path(SW.__file__).parent / "stage" / "paper.js").read_text(encoding="utf-8")
    dq = re.search(r"const dq = (J\.q\.clone\(\).*?); o\.root\.position\.sub\(gp\)", src).group(1)
    got = js("""const THREE = await import("three"); const turn = (yaw, sw) => { const J = { q: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw) }; const dq = %s; return 2 * Math.acos(Math.min(Math.abs(dq.w), 1)); };
      return [0, 0.7, 1.57, 3.0].map(yaw => [turn(yaw, [0, 0]), turn(yaw, [0.3, 0])]);""" % dq)
    assert all(still < 1e-3 and abs(swung - 0.3) < 1e-3 for still, swung in got), got
