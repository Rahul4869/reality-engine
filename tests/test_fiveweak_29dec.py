"""JOB D1: five weak moments of a painted film (29 Dec 2026): a runner who slid, a sitter in the air, a split like two doors, paper dust, water under a metal hand. Offline: made-up people and things only."""
import math
import cv2, numpy as np
import pytest

from whatifs import paintlive as PL, paintplan as PP, paintseat as SE, paintshot as PS, skyfx as SF

W, H = 640, 360
RED, BLUE = (60, 60, 200), (120, 80, 50)


@pytest.fixture(autouse=True)
def painted(setting):
    setting("PAINTED_ON", "TRUE")


def _save(path, im):
    cv2.imwrite(str(path), im)
    return str(path)


def _person(tmp_path, name, feet=(-70, 70), low=0, up=0):
    """A head, a body, two legs: feet = where they stand left and right of the body; low = clear rows left under them (a field is never cut alike)."""
    im = np.zeros((400 + low, 300, 4), np.uint8)
    for dx in feet:
        cv2.line(im, (150, 240), (150 + dx, 380 - up), (*BLUE, 255), 24)
        cv2.rectangle(im, (150 + dx - 16, 376 - up), (150 + dx + 16, 390 - up), (20, 20, 20, 255), -1)
    cv2.rectangle(im, (120, 120), (180, 250), (*RED, 255), -1)
    cv2.circle(im, (150, 70), 45, (150, 185, 235, 255), -1)
    return _save(tmp_path / f"{name}.png", im)


def _thing(tmp_path, name, w=400, h=160, colour=(150, 140, 132)):
    im = np.zeros((h, w, 4), np.uint8)
    cv2.rectangle(im, (4, 4), (w - 5, h - 5), (*colour, 255), -1)
    return _save(tmp_path / f"{name}.png", im)


def _moon(tmp_path, side):
    im = np.zeros((420, 220, 4), np.uint8)
    c = (210, 210) if side == "left" else (10, 210)
    cv2.ellipse(im, c, (200, 200), 0, 90 if side == "left" else -90, 270 if side == "left" else 90, (196, 204, 210, 255), -1)
    return _save(tmp_path / f"moon_{side}.png", im)


def _flat(tmp_path, name, bgr):
    return _save(tmp_path / f"{name}.png", np.full((H, W, 3), bgr, np.uint8))


def _sheet(sid, kind, of, fields, **kw):
    return dict({"id": sid, "kind": kind, "of": of, "ground": "green", "look": of, "fields": [{"name": n, "text": t} for n, t in fields]}, **kw)


def _world(tmp_path, run=True, leap=True, moment=False):
    files = {}
    for n in ("mira_stand", "mira_sit", "mira_leap", "mira_fall"):
        files[n] = {"pic": _person(tmp_path, n), "ground": "green"}
    files["mira_run_a"] = {"pic": _person(tmp_path, "mira_run_a", feet=(-70, 70)), "ground": "green"}
    files["mira_run_b"] = {"pic": _person(tmp_path, "mira_run_b", feet=(70, -70), low=40, up=0), "ground": "green"}      # cut with more clear rows under its feet
    files["sea"] = {"pic": _flat(tmp_path, "sea", (128, 92, 44)), "ground": "none"}
    files["yard"] = {"pic": _flat(tmp_path, "yard", (110, 130, 150)), "ground": "none"}
    files["hand"] = {"pic": _thing(tmp_path, "hand"), "ground": "green"}
    files["pole"] = {"pic": _thing(tmp_path, "pole", w=40, h=160), "ground": "green"}
    for side in ("left", "right"):
        files[f"moon_{side}"] = {"pic": _moon(tmp_path, side), "ground": "green"}
    for n, f in files.items():
        box = PP.box_of(f["pic"])
        if box:
            f["box"] = box
    fig = [("mira_stand", "mira standing, seen from the side"), ("mira_sit", "mira sitting with her knees bent"), ("mira_fall", "mira falling backwards")]
    if leap:
        fig.append(("mira_leap", "mira leaping forward, legs wide"))
    sheets = [_sheet("fig", "figure", "mira", fig), _sheet("pl_sea", "place", "sea", [("sea", "the sea")]), _sheet("pl_yard", "place", "yard", [("yard", "the yard")]),
              _sheet("th", "things", "the giant hand", [("hand", "a huge metal hand"), ("pole", "a thin pole")]),
              _sheet("tm", "things", "the moon", [("moon_left", "the left half of the moon"), ("moon_right", "the right half of the moon")])]
    if run:
        sheets.append(_sheet("run", "figure", "mira", [("mira_run_a", "mira running stride, left foot forward, facing right"), ("mira_run_b", "mira running stride, right foot forward, facing right")]))
    if moment:
        files["mira_dash"] = {"pic": _flat(tmp_path, "mira_dash", (90, 90, 160)), "ground": "none"}
        sheets.append(_sheet("mo", "place", "dash", [("mira_dash", "mira dashing over the hand, painted whole")], moment=True, beings=["mira"]))
    return files, sheets


def _plan(files, sheets, layers, say="", secs=2.0, camera="still", hits=()):
    P = PP.plan({"n": 1, "secs": secs, "camera": camera, "words": "mira", "say": say, "hits": list(hits), "layers": layers}, files, sheets)
    P["w"], P["h"], P["fps"] = W, H, 30
    for l in P["layers"]:      # keyed already, as paintfilm leaves them
        l.pop("green", None)
        for q in (l.get("poses") or []) + (l.get("split") or []):
            q.pop("green", None)
    return P


RUNS = "Mira runs across the giant hand."
SLIDER = [{"place": "yard"}, {"alive": "mira_stand", "size": 0.6, "from": [0.15, 0.6], "to": [0.8, 0.6]}]


def _runner(files, sheets, secs=2.0, camera="still"):
    P = _plan(files, sheets, [dict(x) for x in SLIDER], say=RUNS, secs=secs, camera=camera)
    lay = next(l for l in P["layers"] if "poses" in l)
    return P, lay


def _shoes(frame):
    """The columns of the two shoes of the lowest line, and that line."""
    m = (frame.max(axis=2) < 35).astype(np.uint8)
    n, _lab, st, cen = cv2.connectedComponentsWithStats(m)
    big = [i for i in range(1, n) if st[i, 4] > 20]
    low = max(st[i, 1] + st[i, 3] for i in big)
    return sorted(float(cen[i, 0]) for i in big if st[i, 1] + st[i, 3] >= low - 6), low


# 1 the runner
def test_a_runner_with_one_picture_gets_the_stride_pictures_of_the_sheet(tmp_path):
    files, sheets = _world(tmp_path)
    P, lay = _runner(files, sheets)
    assert [q["pic"] for q in lay["poses"]][:2] == [files["mira_run_a"]["pic"], files["mira_run_b"]["pic"]] and lay["stride"]["planted"]
    assert not any("path" in l for l in P["layers"])      # no single picture slides


def test_the_feet_stand_on_one_line_and_nothing_slides(tmp_path, setting):
    setting("PAINT_CONTACT_ON", "FALSE")
    files, sheets = _world(tmp_path)
    P, lay = _runner(files, sheets)
    L = PL.stage(P, "")
    frames = [PL.draw(P, L, n) for n in range(24)]
    feet = [_shoes(f) for f in frames]
    assert max(y for _x, y in feet) - min(y for _x, y in feet) <= 2, [y for _x, y in feet]      # one line, whatever each field was cut like
    held = changes = 0
    for (a, _), (b, _) in zip(feet, feet[1:]):
        if np.allclose(a, b, atol=1.0):
            held += 1
        else:      # the picture changed: the body went one step on, so a shoe stands exactly where one stood
            changes += 1
            assert min(abs(x - y) for x in a for y in b) <= 4, (a, b)
    assert changes >= 2 and held >= 2 * changes, (held, changes)


def test_behind_a_followed_runner_the_ground_moves_only_when_the_picture_changes(tmp_path, setting):
    setting("PAINT_CONTACT_ON", "FALSE")
    files, sheets = _world(tmp_path)
    im = cv2.imread(files["yard"]["pic"])
    im[::1, ::40] = (20, 200, 220)      # posts, so that a moving ground shows
    cv2.imwrite(files["yard"]["pic"], im)
    P, lay = _runner(files, sheets, camera="follow")
    L = PL.stage(P, "")
    cadence = next(x.planted[1] for x in L if getattr(x, "planted", None))
    top = [PL.draw(P, L, n)[:40].astype(int) for n in range(40)]      # the sky above the runner: only the camera moves it
    moved = [n for n, (a, b) in enumerate(zip(top, top[1:])) if np.abs(a - b).max() > 20]
    assert len(moved) >= 3 and all(int((n + 1) / 30 * cadence + 1e-6) != int(n / 30 * cadence + 1e-6) for n in moved), (moved, cadence)


def test_every_step_throws_dust_and_the_standing_foot_has_its_shadow(tmp_path):
    files, sheets = _world(tmp_path)
    P, lay = _runner(files, sheets)
    L = PL.stage(P, "")
    runner = L[-1]
    assert runner._seat and runner._seat["kind"] == "ground"
    cadence = runner.planted[1]
    base = np.full((H, W, 3), 200, np.float32)
    seen = []
    for t in (2 / cadence + .03, 2 / cadence + .5 / cadence + .001 if .5 / cadence > .2 else 2 / cadence + .08):
        out = SE.after(base.copy(), runner, P, t, W, H, 1.0, [.5, .5], np.zeros(2))
        seen.append(int((np.abs(out - 200).max(axis=2) > 12).sum()))
    assert seen[0] > 60, seen      # dust at the step
    before = SE.before(base.copy(), runner, P, 2 / cadence + .01, W, H, 1.0, [.5, .5], np.zeros(2))
    assert float(200 - before.min()) > 150      # a hard shadow where the foot stands


def test_without_stride_pictures_the_shot_is_a_moment_or_a_leap(tmp_path):
    files, sheets = _world(tmp_path, run=False, moment=True)
    P = _plan(files, sheets, [dict(x) for x in SLIDER], say=RUNS)
    assert [l.get("pic") for l in P["layers"]] == [files["mira_dash"]["pic"]]
    files, sheets = _world(tmp_path, run=False)
    P = _plan(files, sheets, [dict(x) for x in SLIDER], say=RUNS)
    lay = next(l for l in P["layers"] if "poses" in l)
    assert lay["poses"][-1]["pic"] == files["mira_leap"]["pic"] and lay["poses"][-1]["hop"] > .05
    files, sheets = _world(tmp_path, run=False, leap=False)
    P = _plan(files, sheets, [dict(x) for x in SLIDER], say=RUNS)
    lay = next(l for l in P["layers"] if "poses" in l)
    assert lay["poses"][-1]["hop"] > .05 and not any("path" in l for l in P["layers"])      # a leap, never a slid picture


# 2 nobody stands in the air
def _faults(files, sheets, layers, say=""):
    shot = {"n": 1, "secs": 2.0, "camera": "still", "words": "mira", "hits": [], "layers": layers}
    return [f for f in PP.shot_faults([shot], [{"n": 1, "who": "mira", "say": say, "place": "yard"}], sheets) if "(pose)" in f]


def test_a_sitting_or_falling_pose_on_nothing_is_asked_again_and_then_picked_by_code(tmp_path):
    files, sheets = _world(tmp_path)
    sit = [{"place": "yard"}, {"alive": "mira_sit", "size": "whole", "at": "centre"}]
    assert _faults(files, sheets, sit) and PP.taste(_faults(files, sheets, sit)[0])      # asked once, then a note: never a safe shot
    P = _plan(files, sheets, [dict(x) for x in sit])
    assert files["mira_sit"]["pic"] not in [l.get("pic") for l in P["layers"]] and files["mira_stand"]["pic"] in [l.get("pic") for l in P["layers"]]
    assert not _faults(files, sheets, sit + [{"thing": "hand", "path": "still"}])      # it sits on something seen
    fly = [{"place": "yard"}, {"alive": "mira_fall", "size": 0.4, "from": [0.3, 0.2], "to": [0.5, 0.5]}]
    assert _faults(files, sheets, fly) and not _faults(files, sheets, fly + [{"piece": "hit", "at": [0.3, 0.2]}])      # thrown by a seen blow
    leap = [{"place": "yard"}, {"alive": "mira_leap", "size": 0.4, "from": [0.3, 0.3], "to": [0.6, 0.3]}]
    assert not _faults(files, sheets, leap)
    stand = [{"place": "yard"}, {"alive": "mira_stand", "size": 0.4, "from": [0.3, 0.2], "to": [0.6, 0.3]}]
    assert _faults(files, sheets, stand)
    P = _plan(files, sheets, stand)
    assert files["mira_leap"]["pic"] in [l.get("pic") for l in P["layers"]]      # in the air: the flying picture


# 3 a huge thing splits
SPLIT = [{"place": "yard"}, {"thing": "moon_left", "path": "across", "size": 0.6, "from": [0.42, 0.45], "to": [0.2, 0.45]},
         {"thing": "moon_right", "path": "across", "size": 0.6, "from": [0.58, 0.45], "to": [0.8, 0.45]}, {"piece": "seam", "path": [[0.5, 0.1], [0.5, 0.9]], "k": [[0, 0], [1, 1]]}]


def _split(tmp_path):
    files, sheets = _world(tmp_path)
    P = _plan(files, sheets, [dict(x) for x in SPLIT], say="The moon splits in two.", hits=[{"t": 0.3, "what": "crack"}])
    return P, PL.stage(P, "")


def test_a_split_is_drawn_as_one_thing_that_breaks(tmp_path):
    P, L = _split(tmp_path)
    assert [x for x in P["layers"] if "split" in x] and not any(x.get("piece") == "seam" for x in P["layers"])
    ground = np.array((110, 130, 150))
    moon = lambda f: (np.abs(f.astype(int) - ground).max(axis=2) > 30)
    before = PL.draw(P, L, 6)
    m = moon(before)
    row = np.nonzero(m[H * 45 // 100])[0]
    assert m[H * 45 // 100, row.min():row.max() + 1].all()      # one whole thing, no line through it
    crack = PL.draw(P, L, 15)      # 0.2 s after the blow
    mid = crack[H * 30 // 100:H * 60 // 100, W // 2 - 40:W // 2 + 40]
    hot = (mid.min(axis=2) > 235)      # brighter than the pale moon itself
    assert hot.any(axis=1).mean() > .7 and hot.sum(axis=1).max() < 45, hot.sum(axis=1).max()      # light through a thin crack
    xs = [float(np.nonzero(hot[r])[0].mean()) for r in range(hot.shape[0]) if hot[r].any()]
    assert np.ptp(xs) > 5      # jagged
    late = PL.draw(P, L, 50)
    m = moon(late) & (late.min(axis=2) < 225)
    n, _lab, st, _c = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    halves = sorted(range(1, n), key=lambda i: -st[i, 4])[:2]
    assert abs(st[halves[0], 0] - st[halves[1], 0]) > W * .2      # they parted
    assert n - 1 >= 6      # and pieces fly
    for i in halves:      # each turned a little: its inner face is no longer upright
        lab = _lab == i
        x0, y0, bw, bh = st[i, :4]
        left = x0 < W / 2
        edge = lambda y: (np.nonzero(lab[y])[0].max() if left else np.nonzero(lab[y])[0].min())
        assert abs(edge(y0 + bh // 4) - edge(y0 + 3 * bh // 4)) > 5


# 4 dust
def _dust(t, half=None):
    q = {"piece": "dust", "at": [.5, .85], "t0": .1, "h": 1, "free": .1, **({"half": half} if half else {})}
    pic = lambda do: SF.draw({"w": 480, "h": 270, "fps": 60, "secs": 3, "base": [60, 40, 30], "do": do}, round(t * 60)).astype(int)
    return pic([q]), pic([])


def test_dust_is_soft_clouds_that_swell_and_slow_with_hard_bits_before_them():
    areas = []
    for t in (.14, .24, .34, .44):
        a, b = _dust(t)
        areas.append(int((np.abs(a - b).max(axis=2) > 25).sum()))
    grow = [y - x for x, y in zip(areas, areas[1:])]
    assert grow[0] > 0 and grow[0] > grow[1] > grow[2], areas      # swells fast, then slows
    a, b = _dust(.5, half="far")
    d = np.abs(a - b).max(axis=2)
    soft = ((d > 8) & (d < .5 * np.percentile(d[d > 8], 90))).sum() / max(1, (d > 8).sum())
    assert soft > .25, soft      # a cloud fades out at its rim, it is no cut paper
    a, b = _dust(.13)
    d = (np.abs(a - b).max(axis=2) > 25).astype(np.uint8)
    n, _lab, st, c = cv2.connectedComponentsWithStats(d)
    far = sorted(range(1, n), key=lambda i: -abs(c[i, 0] - 240))[:2]
    assert n > 3 and all(st[i, 4] < 260 for i in far), [int(st[i, 4]) for i in far]      # the farthest things are small hard bits
    a, b = _dust(.4, half="near")
    d = np.abs(a - b).max(axis=2) > 40
    red = a[..., 2]
    outer = np.r_[red[:, 150:200][d[:, 150:200]], red[:, 280:330][d[:, 280:330]]]
    assert red[:, 200:280][d[:, 200:280]].mean() > outer.mean() + 8      # the warm light of the blow (at x 240), strongest close to it


# 5 what lies under the feet
def test_the_thing_under_the_feet_decides_the_seat(tmp_path):
    files, sheets = _world(tmp_path)
    stand = {"alive": "mira_stand", "size": 0.3, "at": [0.0, 0.0]}
    for under, want in (([{"thing": "hand", "path": "still", "size": 1.0, "at": [0.0, 0.1]}], "ground"),
                        ([], "water"), ([{"thing": "pole", "path": "still", "size": 0.1, "at": [0.0, 0.1]}], "water")):
        P = _plan(files, sheets, [{"place": "sea"}, *[dict(x) for x in under], dict(stand)])
        L = PL.stage(P, "")
        assert L[-1]._seat and L[-1]._seat["kind"] == want, (under, L[-1]._seat and L[-1]._seat["kind"])
    P = _plan(files, sheets, [{"place": "sea"}, {"alive": "mira_leap", "size": 0.3, "at": [0.0, 0.0]}])
    assert PL.stage(P, "")[-1]._seat is None      # in the air: no foam ring, no contact line


# 6 the upright film keeps both
def test_upright_the_runner_keeps_its_surface_and_the_split_stays_one_thing(tmp_path):
    from whatifs import paintcut as PC
    files, sheets = _world(tmp_path)
    fields = {n: {"pic": f["pic"], "ground": f["ground"], "points": {}} for n, f in files.items()}
    def tall(say, layers, hits=()):
        shot = {"n": 1, "secs": 2.0, "camera": "still", "words": "mira", "say": say, "hits": list(hits), "layers": layers}
        wide = PP.plan(dict(shot, layers=[dict(x) for x in layers]), files, sheets)
        return PC.upright([wide], [shot], fields, 0, 1, str(tmp_path))[0]
    P = tall(RUNS, [{"place": "sea"}, {"thing": "hand", "path": "still", "size": 1.0, "at": [0.0, 0.1]}, {"alive": "mira_stand", "size": 0.3, "from": [0.15, 0.55], "to": [0.8, 0.55]}])
    meta = next(l for l in P["layers"] if "stride" in l)["stride"]
    assert meta["planted"] and meta["treadmill"] and meta["end"] == meta["start"]      # D2: it would cross the narrow picture before the shot ends, so it runs on the spot to the end
    for l in P["layers"]:
        l.pop("green", None)
        for q in l.get("poses") or []: q.pop("green", None)
    L = PL.stage(P, str(tmp_path))
    assert L[-1]._seat and L[-1]._seat["kind"] == "ground"      # the hand is still under its feet: no sea, no foam
    P = tall("The moon splits in two.", [dict(x) for x in SPLIT], hits=[{"t": 0.3, "what": "crack"}])
    assert [l["at"] for l in P["layers"] if "split" in l] == [[0.5, 0.42]]


# 7 an ordinary shot stays as it was
def test_a_jump_off_the_ground_keeps_its_standing_picture(tmp_path):
    files, sheets = _world(tmp_path)
    jump = [{"place": "yard"}, {"poses": ["mira_stand", "mira_leap"], "when": [0, 1.0], "at": [[0.4, 0.8], [0.6, 0.4]], "size": "whole"}]
    assert not _faults(files, sheets, jump)      # each picture is judged where it is shown
    lay = next(l for l in _plan(files, sheets, [dict(x) for x in jump])["layers"] if "poses" in l)
    assert [q["pic"] for q in lay["poses"]] == [files["mira_stand"]["pic"], files["mira_leap"]["pic"]]


def test_halves_that_only_lie_there_are_not_broken_again(tmp_path):
    files, sheets = _world(tmp_path)
    lying = [{"place": "yard"}, {"thing": "moon_left", "path": "still", "size": 0.4, "at": "left"}, {"thing": "moon_right", "path": "still", "size": 0.4, "at": "right"}]
    P = _plan(files, sheets, [dict(x) for x in lying], say="Two halves of the split moon hang there.")
    assert not any("split" in l for l in P["layers"]) and sum("pic" in l for l in P["layers"]) == 3


def test_a_walk_has_planted_feet_too(tmp_path):
    files, sheets = _world(tmp_path)
    sheets.append(_sheet("mv", "move", "mira", [(n, "mira walking, seen from the side") for n in ("mira_run_a", "mira_run_b", "mira_stand", "mira_sit")]))
    P = _plan(files, sheets, [{"place": "yard"}, {"stride": "mv", "from": [0.2, 0.8], "to": [0.8, 0.8], "size": "whole", "pace": "walk"}], say="Mira walks home.")
    meta = next(l for l in P["layers"] if "stride" in l)["stride"]
    assert meta["planted"] == 1      # D2: walking no longer glides either


def test_a_followed_runner_runs_until_the_shot_ends_and_never_freezes_mid_stride(tmp_path):
    files, sheets = _world(tmp_path)
    P, lay = _runner(files, sheets, secs=3.0, camera="follow")
    runner = next(x for x in PL.stage(P, "") if getattr(x, "planted", None))
    assert [c for c in P["cam"]["keys"] if c[0] > 2.2 and c[1] != P["cam"]["keys"][0][1]]
    spots = [float(runner.where(t).pos[0]) for t in (1.2, 1.8, 2.4)]
    assert spots[0] < spots[1] < spots[2], spots


def test_a_runner_who_has_arrived_stands_in_its_standing_picture(tmp_path):
    files, sheets = _world(tmp_path)
    P, lay = _runner(files, sheets)
    assert [q["pic"] for q in lay["poses"]][2:] == [files["mira_stand"]["pic"]]
    runner = next(x for x in PL.stage(P, "") if getattr(x, "planted", None))
    step, cadence, steps = runner.planted
    assert {runner.where(j / cadence + .001).pose for j in range(steps)} == {0, 1}      # running: the stride pictures only
    assert runner.where((steps + 1) / cadence + .001).pose == 2      # arrived: no figure is left frozen in the middle of a stride


def test_upright_the_step_is_the_one_the_feet_are_drawn_with(tmp_path):
    from whatifs import paintcut as PC
    files, sheets = _world(tmp_path)
    fields = {n: {"pic": f["pic"], "ground": f["ground"], "points": {}} for n, f in files.items()}
    shot = {"n": 1, "secs": 4.0, "camera": "still", "words": "mira", "say": RUNS, "hits": [], "layers": [dict(x) for x in SLIDER]}
    P = PC.upright([PP.plan(dict(shot, layers=[dict(x) for x in SLIDER]), files, sheets)], [shot], fields, 0, 1, str(tmp_path))[0]
    for l in P["layers"]:
        for q in l.get("poses") or []: q.pop("green", None)
    runner = next(x for x in PL.stage(P, str(tmp_path)) if getattr(x, "planted", None))
    q = runner.P[0]      # the two shoes of the first picture, as drawn on the screen
    from whatifs.poses import feet_and_body
    _foot, spread, _tall = feet_and_body(q["layer"].a)
    assert float(runner.planted[0][0]) == pytest.approx(spread * q["size"] * P["h"] / q["layer"].h, rel=.05)


def test_a_being_that_bends_while_it_stands_is_not_in_the_air(tmp_path):
    files, sheets = _world(tmp_path)
    for text, caught in (("mira leaning down over the shore", False), ("mira leaning forward, hands out", False), ("mira leaning back against a wall", True), ("mira leaning forward on nothing", True)):
        files["mira_pose"] = files["mira_sit"]
        sheets[0]["fields"][1] = {"name": "mira_pose", "text": text}      # a name that says nothing of the pose
        assert bool(_faults(files, sheets, [{"place": "yard"}, {"alive": "mira_pose", "size": "whole", "at": "centre"}])) is caught, text
