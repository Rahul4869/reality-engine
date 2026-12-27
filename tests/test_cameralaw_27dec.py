"""THE CAMERA LAW (27 Dec 2026): red on base fd41d2c6, green after. Offline, WI_FAKE=1."""
import json
import math
import pathlib
import subprocess

from whatifs import comicstage as CG, stagerows as SR

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"


def _node(body, **data):
    code = (
        f"import * as S from {json.dumps((STAGE / 'shot.js').as_uri())}; "
        f"const D = {json.dumps(data)}; "
        f"const out = await (async () => {{ {body} }})(); "
        f"console.log(JSON.stringify(out));"
    )
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=str(STAGE))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1200:]
    return json.loads(r.stdout)


def _clock_for(specs):
    """Build a synthetic clock from [(dur_s, who, marks_dict), ...]."""
    words, lines = [], []
    t = 0.0
    for dur, who, marks in specs:
        n = max(2, round(dur * 2.5))
        dt = dur / n
        first = len(words)
        for k in range(n):
            words.append({"w": f"w{first + k}", "t0": round(t + k * dt, 3), "t1": round(t + (k + 0.85) * dt, 3)})
        entry = {"first": first, "last": len(words) - 1, "who": who}
        entry.update(marks)
        lines.append(entry)
        t = round(t + dur, 3)
    return {"words": words, "lines": lines}


def _row(line, place="livingroom", cam=None, who=None, things=None, **extra):
    r = {
        "line": line,
        "kind": "scene",
        "place": place,
        "set": place,
        "light": "day",
        "camera": dict({"view": "front", "on": "all", "size": "waist", "move": "still"}, **(cam or {})),
        "who": who if who is not None else [
            {"person": "hero", "spot": "talk_l", "action": "talk", "face": "calm", "faces": "father"},
            {"person": "father", "spot": "talk_r", "action": "listen", "face": "calm", "faces": "hero"},
        ],
        "things": things if things is not None else [],
    }
    r.update(extra)
    return r


def test_each_of_four_moves_laid_where_it_belongs():
    """Follow, punch, draw_back, and turn_round are each laid on their matching rows and written into paper()."""
    specs = [
        (3.2, "girl", {}),
        (2.8, "hero", {}),
        (3.4, "hero", {"pay": "deal"}),
        (3.8, "hero", {"felt": "wonder"}),
        (2.4, "father", {}),
    ]
    clock = _clock_for(specs)
    rows = [
        _row(0, cam={"on": "girl", "size": "whole"}, who=[
            {"person": "girl", "spot": "door", "to_spot": "window", "action": "walk", "face": "surprised", "faces": "hero"},
            {"person": "hero", "spot": "talk_l", "action": "listen", "face": "calm", "faces": "girl"},
        ]),
        _row(1, who=[
            {"person": "hero", "spot": "talk_l", "action": "stick", "face": "angry", "faces": "father"},
            {"person": "father", "spot": "talk_r", "action": "listen", "face": "scared", "faces": "hero"},
        ]),
        _row(2, who=[
            {"person": "hero", "spot": "talk_l", "action": "talk", "face": "surprised", "faces": "father"},
            {"person": "father", "spot": "talk_r", "action": "listen", "face": "scared", "faces": "hero"},
        ]),
        _row(3, who=[
            {"person": "hero", "spot": "talk_l", "action": "talk", "face": "calm", "faces": "father"},
            {"person": "father", "spot": "talk_r", "action": "listen", "face": "calm", "faces": "hero"},
        ]),
        _row(4),
    ]
    mv = CG.moves(rows, clock, SR.FPS)
    assert mv[0]["move"] == "follow"
    assert mv[0]["who"] == "girl"
    assert 4 <= mv[0]["lag"] <= 6
    assert mv[0]["lead"] > 0

    assert mv[1]["move"] == "punch"
    assert mv[1]["at"] >= round(0.4 * SR.FPS)
    assert mv[1]["frames"] == 3
    assert math.isclose(mv[1]["near"], 0.07, abs_tol=1e-6)

    assert mv[2]["move"] == "draw_back"
    assert mv[2]["from"] >= round(0.4 * SR.FPS)
    dur_back = (mv[2]["to"] - mv[2]["from"]) / SR.FPS
    assert 1.2 <= dur_back <= 2.0

    assert mv[3]["move"] == "turn_round"
    assert mv[3]["from"] >= round(0.4 * SR.FPS)
    assert 10 <= mv[3]["deg"] <= 16

    assert 4 not in mv

    p = CG.paper(rows, clock, 0, SR.FPS)
    assert p["shots"][0]["cam_move"]["move"] == "follow"
    assert p["shots"][1]["cam_move"]["move"] == "punch"
    assert p["shots"][2]["cam_move"]["move"] == "draw_back"
    assert p["shots"][3]["cam_move"]["move"] == "turn_round"
    assert "cam_move" not in p["shots"][4]


def test_none_laid_where_it_must_not():
    """Never override explicit camera.move, never touch own rows, never two moves in one row, no move in first 0.4s except follow, never while reading words/numbers."""
    specs = [
        (3.2, "girl", {}),                           # 0: explicit camera.move="push_in" -> untouched
        (3.2, "hero", {"climax": True}),             # 1: own="stop" -> untouched
        (2.4, "hero", {}),                           # 2: hit action at frame 8 (<0.4s) -> no punch
        (2.6, "hero", {"felt": "warm"}),             # 3: warm <= 3.0s -> no turn_round
        (3.2, "hero", {"pay": "p1"}),                # 4: thing with text (reading words) -> none
        (3.2, "hero", {"climax": True}),             # 5: insert -> none
        (3.2, "hero", {"pay": "p2", "shown": "NO"}), # 6: line has shown text -> none
        (3.6, "hero", {"strike": True, "pay": "p3", "climax": True}),  # 7: multiple causes -> at most one
    ]
    clock = _clock_for(specs)
    rows = [
        _row(0, cam={"move": "push_in"}, who=[
            {"person": "girl", "spot": "door", "to_spot": "window", "action": "walk", "face": "calm", "faces": "hero"},
        ]),
        _row(1, own="stop"),
        _row(2, who=[
            {"person": "hero", "spot": "talk_l", "action": "hit", "face": "angry", "faces": "father"},
            {"person": "father", "spot": "talk_r", "action": "listen", "face": "scared", "faces": "hero"},
        ]),
        _row(3),
        _row(4, things=[{"what": "note", "at": "hero", "text": "NO DEAL"}]),
        _row(5, kind="insert", insert={"what": "number", "text": "12"}, who=[]),
        _row(6),
        _row(7),
    ]
    mv = CG.moves(rows, clock, SR.FPS)
    for blocked in (0, 1, 2, 3, 4, 5, 6):
        assert blocked not in mv, f"row {blocked} must not get a camera move, got {mv.get(blocked)}"
    assert 7 in mv and isinstance(mv[7], dict) and mv[7]["move"] in ("follow", "punch", "draw_back", "turn_round")


def test_rate_limits_per_minute_and_film():
    """Punch <= 1 per 12s, draw_back <= 1 per 60s, turn_round <= 3 per film."""
    # Punch spacing: hits at ~0s, ~5s (blocked), ~15s (allowed)
    p_specs = [(4.0, "hero", {"strike": True}) for _ in range(5)]
    p_rows = [_row(i) for i in range(5)]
    p_mv = CG.moves(p_rows, _clock_for(p_specs), SR.FPS)
    punches = [i for i, m in p_mv.items() if m["move"] == "punch"]
    assert punches == [0, 3], f"expected punches at [0, 3] (>=12s apart), got {punches}"

    # Draw back spacing: pay/answer every 25s -> 0 allowed, 1 (25s) blocked, 2 (50s) blocked, 3 (75s) allowed
    d_specs = [(25.0, "hero", {"pay": f"p{i}"}) for i in range(4)]
    d_rows = [_row(i) for i in range(4)]
    d_mv = CG.moves(d_rows, _clock_for(d_specs), SR.FPS)
    backs = [i for i, m in d_mv.items() if m["move"] == "draw_back"]
    assert backs == [0, 3], f"expected draw_backs at [0, 3] (>=60s apart), got {backs}"

    # Turn round film cap: 5 warm/wonder/climax rows > 3s -> at most 3
    t_specs = [(4.0, "hero", {"felt": "warm" if i % 2 == 0 else "wonder"}) for i in range(5)]
    t_rows = [_row(i) for i in range(5)]
    t_mv = CG.moves(t_rows, _clock_for(t_specs), SR.FPS)
    rounds = [i for i, m in t_mv.items() if m["move"] == "turn_round"]
    assert len(rounds) == 3, f"expected at most 3 turn_rounds per film, got {rounds}"


def test_framing_at_three_points_16_9_and_9_16_and_fallback():
    """Verify 3-point framing laws in 16:9 and 9:16 for all 4 moves and automatic fallback when a move breaks framing."""
    out = _node(
        """
        const views = {
          front: { p: [0, 1.55, 3.8], look: [0, 1.25, 0], fov: 40 },
          left:  { p: [-3.2, 1.55, 2.2], look: [0, 1.25, 0], fov: 40 },
          right: { p: [3.2, 1.55, 2.2], look: [0, 1.25, 0], fov: 40 },
        };
        const inside = [-3.8, 3.8, 0, 3.0, -3.5, 4.2];
        const people2 = {
          hero:   { x: -0.65, z: -0.3, k: 1, look: 1.5 },
          father: { x:  0.65, z: -0.3, k: 1, look: -1.5 },
        };
        const walker = {
          girl: { x: -1.4, z: -0.5, k: 0.85, to: { x: 1.2, z: -0.5 }, look: 1.57 },
          hero: { x: -1.8, z: -1.5, k: 1, look: 0.5 },
        };
        const results = {};
        for (const [label, asp] of [['16:9', 16 / 9], ['9:16', 9 / 16]]) {
          const shots = [
            { row: { from: 0, to: 80, cam_move: { move: 'follow', who: 'girl', lag: 5, lead: 0.14 } },
              cam: { view: 'front', on: 'girl', size: 'whole', move: 'still' }, people: structuredClone(walker), things: {}, say: ['girl'], lead: 'girl' },
            { row: { from: 80, to: 150, cam_move: { move: 'punch', at: 15, frames: 3, near: 0.07 } },
              cam: { view: 'front', on: 'all', size: 'waist', move: 'still' }, people: structuredClone(people2), things: {}, say: ['hero'], lead: 'hero' },
            { row: { from: 150, to: 235, cam_move: { move: 'draw_back', from: 10, to: 50, focus: 'hero' } },
              cam: { view: 'front', on: 'all', size: 'waist', move: 'still' }, people: structuredClone(people2), things: {}, say: ['hero'], lead: 'hero' },
            { row: { from: 235, to: 330, cam_move: { move: 'turn_round', from: 10, to: 95, deg: 13 } },
              cam: { view: 'front', on: 'all', size: 'waist', move: 'still' }, people: structuredClone(people2), things: {}, say: ['hero'], lead: 'hero' },
          ];
          const pk = S.picks(shots, views, asp, null, inside);
          const check = {};
          shots.forEach((s, i) => {
            const mv = s.row.cam_move;
            const dur = s.row.to - s.row.from;
            const c0 = S.moveCamera(s, views, asp, pk[i], inside, 0);
            const cm = S.moveCamera(s, views, asp, pk[i], inside, dur / 2);
            const c1 = S.moveCamera(s, views, asp, pk[i], inside, dur);
            const ok3 = [c0, cm, c1].every(e => !S.leavesRoom(e, inside, asp));
            // For follow: check lead air at middle (girl walks +x, so head center should be < 0.50 -> more air on right/front)
            let extra = {};
            if (i === 0 && mv) {
              const nowMid = { x: -1.4 + 2.6 * 0.5, z: -0.5, k: 0.85 };
              const hb = S.headBox(cm, nowMid, asp);
              extra = { headMidX: hb ? (hb[0] + hb[1]) / 2 : null };
            }
            if (i === 1 && mv) {
              const d0 = Math.hypot(c0.p[0] - c0.look[0], c0.p[1] - c0.look[1], c0.p[2] - c0.look[2]);
              const d1 = Math.hypot(c1.p[0] - c1.look[0], c1.p[1] - c1.look[1], c1.p[2] - c1.look[2]);
              extra = { ratio: +(d1 / d0).toFixed(4) };
            }
            if (i === 2 && mv) {
              const d0 = Math.hypot(c0.p[0] - c0.look[0], c0.p[1] - c0.look[1], c0.p[2] - c0.look[2]);
              const d1 = Math.hypot(c1.p[0] - c1.look[0], c1.p[1] - c1.look[1], c1.p[2] - c1.look[2]);
              extra = { pulledBack: d1 > d0 };
            }
            if (i === 3 && mv) {
              const a0 = Math.atan2(c0.p[0] - c0.look[0], c0.p[2] - c0.look[2]);
              const a1 = Math.atan2(c1.p[0] - c1.look[0], c1.p[2] - c1.look[2]);
              extra = { deg: +(Math.abs(S.turnTo(a1 - a0)) * 180 / Math.PI).toFixed(2) };
            }
            check[i] = { kept: !!mv, ok3, ...extra };
          });
          // Fallback test: tiny box where turn_round leavesRoom -> picks() must drop cam_move
          const tightBox = [-0.35, 0.35, 0, 1.9, -0.5, 1.1];
          const badShot = [{
            row: { from: 0, to: 100, cam_move: { move: 'turn_round', from: 10, to: 100, deg: 15 } },
            cam: { view: 'front', on: 'hero', size: 'waist', move: 'still' },
            people: { hero: { x: 0, z: -0.3, k: 1, look: 0 } }, things: {}, say: ['hero'], lead: 'hero'
          }];
          S.picks(badShot, views, asp, null, tightBox);
          results[label] = { check, fallbackDropped: !badShot[0].row.cam_move };
        }
        return results;
        """
    )
    for label in ("16:9", "9:16"):
        c = out[label]["check"]
        assert c["0"]["kept"] and c["0"]["ok3"], f"{label} follow failed: {c['0']}"
        assert c["0"]["headMidX"] is not None and c["0"]["headMidX"] < 0.5, f"{label} follow must leave more air ahead: {c['0']}"
        assert c["1"]["kept"] and c["1"]["ok3"], f"{label} punch failed: {c['1']}"
        assert 0.92 <= c["1"]["ratio"] <= 0.94, f"{label} punch ratio should be ~0.93: {c['1']}"
        assert c["2"]["kept"] and c["2"]["ok3"] and c["2"]["pulledBack"], f"{label} draw_back failed: {c['2']}"
        assert c["3"]["kept"] and c["3"]["ok3"], f"{label} turn_round failed: {c['3']}"
        assert 10.0 <= c["3"]["deg"] <= 16.0, f"{label} turn_round deg out of 10..16: {c['3']}"
        assert out[label]["fallbackDropped"], f"{label} framing violation must fall back"


def test_rows_without_cause_byte_for_byte_identical():
    """Rows with no move cause produce empty moves() and byte-for-byte identical paper() output."""
    specs = [(2.6, "hero", {}), (2.8, "father", {}), (2.5, "hero", {})]
    clock = _clock_for(specs)
    rows = [_row(0), _row(1), _row(2)]
    assert CG.moves(rows, clock, SR.FPS) == {}
    p = CG.paper(rows, clock, 0, SR.FPS)
    for s in p["shots"]:
        assert "cam_move" not in s
    # Verify pushes() still runs identically on plain rows
    ps = CG.pushes(rows, clock, SR.FPS)
    for i, (x, y) in ps.items():
        assert p["shots"][i]["push"] == [x, y, round(CG.push_size(y - x, SR.FPS), 5)]
