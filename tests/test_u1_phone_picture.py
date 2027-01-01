"""JOB U1: the upright picture holds everybody who matters. Offline, WI_FAKE=1: every picture painted by PIL, no net, no key.
"Inside" = 6 of 100 free at both sides, nothing under 80 of 100 of the height, nothing in the right 12 of 100."""
import copy, datetime as dt, json, os, tempfile

import numpy as np
import pytest
from PIL import Image, ImageDraw

from whatifs import core, paintcut as PC, paintfilm as PF, paintlive as PL, paintplan as PP
from tests.test_paintcut_28dec import LID, NOW, SKIN, _being, _lids, _row_film, _scene_road, _testsrc, paint_set, painted  # noqa: F401  (painted is a fixture)

W, H = 1080, 1920
LEFT, RIGHT, FOOT = .06 * W, .88 * W, .80 * H
STORM, GIANT, LANTERN = (196, 196, 220), (150, 232, 150), (255, 150, 40)
INK = (20, 16, 24, 255)


def _giant(path):
    """A giant with both arms flung wide: far broader than a man."""
    im = Image.new("RGBA", (1000, 620), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    coat = (150, 40, 60, 255)
    d.polygon([(400, 300), (30, 200), (60, 130), (440, 240)], fill=coat); d.polygon([(600, 300), (970, 200), (940, 130), (560, 240)], fill=coat)
    d.polygon([(330, 600), (390, 250), (610, 250), (670, 600)], fill=coat, outline=INK, width=5)
    d.ellipse([390, 40, 610, 260], fill=GIANT + (255,), outline=INK, width=5)
    for ex in (455, 545): d.ellipse([ex - 12, 128, ex + 12, 152], fill=INK)
    im.save(path)


def _moment(path):
    """One wide painted moment with both of them in it, far apart."""
    im = Image.new("RGB", (1920, 1080), (60, 90, 150)); d = ImageDraw.Draw(im)
    d.rectangle([0, 700, 1920, 1080], fill=(92, 128, 84))
    for x, skin, coat in ((260, SKIN, (22, 110, 128)), (1660, STORM, (112, 78, 168))):
        d.polygon([(x - 110, 800), (x - 70, 480), (x + 70, 480), (x + 110, 800)], fill=coat)
        d.ellipse([x - 90, 300, x + 90, 480], fill=skin)
    im.save(path)


def u1_set(folder):
    fields, pp = paint_set(folder)
    _giant(os.path.join(folder, "giant.png")); _moment(os.path.join(folder, "moment.png"))
    eyes = {"left": {"upper": [.455, .2], "lower": [.455, .25]}, "right": {"upper": [.545, .2], "lower": [.545, .25]}}
    fields["giant_stand"] = {"pic": "giant.png", "points": {"eyes": eyes}}
    pp["giant_stand"] = {"pic": "giant.png", "ground": "none", "eyes": [_lids(.455, .226), _lids(.545, .226)]}
    Image.new("RGB", (1920, 1080), (40, 42, 48)).save(os.path.join(folder, "flat.png"))      # a plain dark place: what differs from it in a drawn frame is a figure
    fields["place_flat"] = {"pic": "flat.png"}; pp["place_flat"] = {"pic": "flat.png", "ground": "none"}
    fields["mom_clash"] = {"pic": "moment.png", "points": {}, "moment": True}
    pp["mom_clash"] = {"pic": "moment.png", "ground": "none"}
    return fields, pp


def _alive(name, size="whole", at="centre"): return {"alive": name, "size": size, "at": at}


def _poses(a, b, size="whole", at="centre"): return {"poses": [a, b], "when": [0, 1.2], "size": size, "at": at}


PLACE = {"place": "place_flat"}
KINDS = {      # name: (layers, the painted colours that must all be whole in the picture)
    "doer_and_giant": ([PLACE, _alive("keeper_stand", "small", "left"), _alive("giant_stand", "large", "right")], (SKIN, GIANT)),
    "throw": ([PLACE, _poses("keeper_stand", "keeper_move", at="left"), {"thing": "lantern", "path": "across"}, _alive("storm_stand", at="right")], (SKIN, STORM)),
    "hit": ([PLACE, _alive("keeper_stand", "large", "left"), _alive("storm_stand", "large", "right"), {"piece": "hit", "t0": 2.4, "at": [.78, .4]}], (SKIN, STORM)),
    "word_that_lands": ([PLACE, {"face": "keeper_speaking", "speaks": True}, _alive("storm_stand", at="right")], (SKIN, STORM)),
    "crowd": ([PLACE, _alive("keeper_stand", at="left"), _alive("storm_stand", at="centre"), _alive("giant_stand", "large", "right")], (SKIN, STORM, GIANT)),
    "pair": ([PLACE, {"face": "keeper_speaking", "speaks": True}, {"face": "storm_speaking", "speaks": False}], (SKIN, STORM)),
    "chase": ([PLACE, _poses("keeper_stand", "keeper_move", "waist", "left"), _poses("storm_stand", "storm_move", "large", "right")], (SKIN, STORM)),
    "wide_moment": ([{"place": "mom_clash"}], (SKIN, STORM)),
}


def shot_of(kind, pp, secs=3.0):
    layers = copy.deepcopy(KINDS[kind][0])
    shot = {"n": 1, "lines": [0], "start": 0.0, "seconds": secs, "secs": secs, "layers": layers, "camera": "still", "words": "keeper", "hits": [{"t": 1.5, "at": [.8, .5]}]}
    return shot, PP.plan(shot, pp)


def frame(plan, folder, at=0.5):
    layers = PL.stage(plan, folder)
    return PL.draw(plan, layers, int(plan["secs"] * plan["fps"] * at))


def blob(img, rgb, tol=40):
    want = np.array(rgb[::-1], float)
    ys, xs = np.where(np.sqrt(((img.astype(float) - want) ** 2).sum(axis=2)) < tol)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), len(xs)) if len(xs) > 400 else None


def _mask(a, b): return np.abs(a.astype(int) - b.astype(int)).max(axis=2) > 45      # shadows and rims stay under this


def drawn(plan, folder, at=0.5):
    """Every being and thing of a drawn upright frame, by the pixels it alone makes: [(picture, its whole extent drawn on the place alone, how much of it is still seen)]."""
    movers = [i for i, L in enumerate(plan["layers"]) if "piece" not in L and not (L.get("near", 1) == 0 and "pic" in L)]
    def of(keep): return frame(dict(plan, layers=[L for i, L in enumerate(plan["layers"]) if i not in movers or i in keep]), folder, at)
    empty, full, out = of(()), of(movers), []
    for i in movers:
        alone = _mask(of((i,)), empty)
        seen = _mask(full, of([j for j in movers if j != i])) & alone
        ys, xs = np.where(alone)
        L = plan["layers"][i]; pic = os.path.basename(str(L.get("pic") or L["poses"][0]["pic"]))
        out.append((pic, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())), seen.sum() / max(1, alone.sum())))
    return out


@pytest.fixture(scope="module")
def u1():
    folder = tempfile.mkdtemp(prefix="u1set")
    fields, pp = u1_set(folder)
    return folder, fields, pp


def _composed(u1, kind):
    folder, fields, pp = u1
    shot, plan = shot_of(kind, pp)
    got = PC.upright([plan], [shot], fields, 0, 1, folder=folder)
    return got, shot, fields, folder


# ------------------------------------------------------------------ everybody who matters is in the picture (pixels)
@pytest.mark.parametrize("kind", [k for k in KINDS if k != "wide_moment"])
def test_everybody_who_matters_is_whole_in_the_drawn_picture(u1, kind):
    got, shot, fields, folder = _composed(u1, kind)
    found = drawn(got[0], folder)
    wanted = [fields[x]["pic"] for L in shot["layers"] for x in [L.get("alive") or L.get("face") or L.get("thing") or (L.get("poses") or [None])[0]] if x]
    assert len(found) >= len(wanted), (kind, found, wanted)
    towers = {os.path.basename(str(L.get("pic") or L["poses"][0]["pic"])) for L in got[0]["layers"] if L.get("towers")}
    for pic, (x0, y0, x1, y1), seen in found:
        if pic in towers:      # U1b: the mighty one stands behind: its face is held (measured by its own test), its feet and an idle arm may leave
            assert y0 >= 0 and seen >= .4, (kind, pic, (x0, y0, x1, y1), seen)
            continue
        if "face" in pic: y1 = min(y1, y0 + (x1 - x0))                               # a close face: its head; the bust may run out below
        assert x0 >= LEFT - 2 and x1 <= RIGHT + 2 and y0 >= 0 and y1 <= FOOT + 2, (kind, pic, (x0, y0, x1, y1))
        assert seen >= .55, (kind, pic, "hidden", seen)
    assert PC.report(got, [shot], fields, folder) == [], PC.report(got, [shot], fields, folder)


def test_a_wide_painted_moment_goes_from_one_to_the_other(u1):
    got, shot, fields, folder = _composed(u1, "wide_moment")
    first, last = frame(got[0], folder, 0.0), frame(got[0], folder, 0.99)
    a, b = blob(first, SKIN), blob(last, STORM)
    assert a and b, "a narrow window lost one of them"                                   # the doer at the start, the one who is hit at the end
    assert a[0] >= LEFT and b[2] <= RIGHT, (a, b)
    path = next(L for L in got[0]["layers"] if L.get("pan"))["path"]
    moving = [(p, q) for p, q in zip(path, path[1:]) if abs(q[1] - p[1]) > 1e-6]
    assert len(moving) == 1 and moving[0][1][0] - moving[0][0][0] <= 0.6 + 1e-6, path
    assert PC.report(got, [shot], fields, folder) == []


# ------------------------------------------------------------------ the report says it
def test_the_report_says_when_a_second_face_is_cut(u1):
    got, shot, fields, folder = _composed(u1, "pair")
    bad = copy.deepcopy(got[0]); bad.pop("seen", None)
    second = [L for L in bad["layers"] if "pic" in L and "storm" in str(L["pic"])][0]
    second["shift"] = [second["shift"][0] + 0.45, second["shift"][1]]                 # half of him leaves the picture
    said = PC.report([bad], [shot], fields, folder)
    assert any("storm_speaking" in s for s in said), said


def test_the_report_says_when_the_other_one_is_not_there_at_all(u1):
    got, shot, fields, folder = _composed(u1, "hit")
    bad = copy.deepcopy(got[0]); bad.pop("seen", None)
    bad["layers"] = [L for L in bad["layers"] if "storm" not in str(L.get("pic"))]
    said = PC.report([bad], [shot], fields, folder)
    assert any("storm_stand" in s and "not in the picture" in s for s in said), said


def test_a_shot_that_cannot_be_composed_never_loses_the_other_one_in_silence(u1, monkeypatch):
    folder, fields, pp = u1
    shot, plan = shot_of("hit", pp)
    real, said = PC._transform, []
    def broken(P0, *a, **k):
        if len([L for L in P0.get("layers") or [] if "pic" in L]) > 2: raise ValueError("cannot be composed")
        return real(P0, *a, **k)
    monkeypatch.setattr(PC, "_transform", broken)
    monkeypatch.setattr(core, "log", lambda m, lv="INFO", *a, **k: said.append((lv, m)))
    got = PC.upright([plan], [shot], fields, 0, 1, folder=folder)
    img = frame(got[0], folder)
    assert blob(img, SKIN) and blob(img, STORM), "the being alone was drawn"
    assert any(lv == "WARN" and "upright" in m for lv, m in said), said


def test_a_close_look_at_one_face_stays(u1):
    folder, fields, pp = u1
    shot = {"n": 1, "seconds": 3, "secs": 3, "layers": [PLACE, {"face": "keeper_speaking", "speaks": True}], "camera": "still", "words": "keeper"}
    got = PC.upright([PP.plan(shot, pp)], [shot], fields, 0, 1, folder=folder)
    face = PC.boxes(got[0], shot, fields, folder)[0]
    assert face["head_w"] >= .40 * W and face["bbox"][3] > FOOT                       # near enough that the bust leaves the frame
    assert PC.report(got, [shot], fields, folder) == [] and not got[0].get("apart")


# ------------------------------------------------------------------ the Short: a faulty shot is never drawn
def _road(tmp_path, painted, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    SC, DOOR, SH = _scene_road(tmp_path, painted, setting, monkeypatch)
    drawn = []
    def fake_paint(plans_up, folder_, wd, out):
        drawn.append(plans_up); _testsrc(int(sum(p["secs"] for p in plans_up) * 30), 30, out); return out
    monkeypatch.setattr(PC, "draw", fake_paint)
    return SC, drawn


def test_a_scene_with_a_faulty_shot_gives_way_to_another(painted, setting, monkeypatch, tmp_path):
    SC, drawn = _road(tmp_path, painted, setting, monkeypatch)
    script, voice = _row_film(); one = SC.choose(script, voice, [])      # this small film holds one scene: a second is stood beside it
    monkeypatch.setattr(SC, "choose", lambda s, v, taken=(), **k: dict(one, scene=one["scene"] + len(taken)) if len(taken) < 2 else None)
    asked = []
    def report(plans, *a, **k):
        asked.append(plans); return ["shot 1: storm_stand is outside the phone picture"] if len(asked) == 1 else []
    monkeypatch.setattr(PC, "report", report)
    got = SC.run(LID, NOW)
    assert got["ok"], got
    assert len(asked) == 2 and len(drawn) == 1 and [p["secs"] for p in drawn[0]] == [p["secs"] for p in asked[1]]      # the same views, with their faces known and their first seconds readable in daylight (facewhole, finish)
    made = SC._state(LID)["made"]
    assert len(made) == 2 and made[0]["failed"].startswith("upright") and not made[1].get("failed") and made[0]["scene"] != made[1]["scene"], made
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"upright|{LID}"]


def test_no_scene_that_holds_everybody_means_no_short_and_he_is_told(painted, setting, monkeypatch, tmp_path):
    SC, drawn = _road(tmp_path, painted, setting, monkeypatch)
    monkeypatch.setattr(PC, "report", lambda plans, *a, **k: ["shot 1: storm_stand is outside the phone picture"])
    said = []; real = SC.log
    monkeypatch.setattr(SC, "log", lambda m, lv="INFO", *a, **k: said.append(m) or real(m, lv, *a, **k))
    words = []; monkeypatch.setattr(SC, "hook_words", lambda *a, **k: words.append(a) or {"hook": "h", "title": "t"})
    got = SC.run(LID, NOW)
    assert not got["ok"] and not drawn and not words, (got, len(words))             # nothing drawn, no word paid for
    assert not [r for r in core.store().rows("Specials") if r.get("kind") == "short"]
    (card,) = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"upright|{LID}"]
    assert "phone" in card["text"] and "shot 1" not in card["text"] and "storm_stand" not in card["text"], card["text"]
    assert any("phone picture" in m for m in said), said
    before = len(SC._state(LID)["made"])
    SC.run(LID, NOW + dt.timedelta(hours=2))
    assert len(SC._state(LID)["made"]) == before and SC.due(NOW + dt.timedelta(hours=2)) != LID


# ------------------------------------------------------------------ every painted film shows its number
def test_every_painted_film_shows_how_many_upright_shots_are_faulty(u1, monkeypatch, tmp_path, setting):
    folder, fields, pp = u1
    shot, plan = shot_of("hit", pp)
    gone = copy.deepcopy(shot); gone["layers"] = [PLACE, _alive("keeper_stand", at="left"), _alive("nobody_painted", at="right")]
    script = {"painted": {"fields": fields, "shots": [shot, gone], "plans": [plan, None]}}
    for name in os.listdir(folder):
        import shutil; shutil.copy(os.path.join(folder, name), tmp_path / name)
    fields2 = dict(fields, nobody_painted={"pic": "no_such.png"}); script["painted"]["fields"] = fields2
    said = []; monkeypatch.setattr(PF, "log", lambda m, lv="INFO", *a, **k: said.append(m))
    monkeypatch.setattr(PF, "segments", lambda s, v: [{"shot": 0}])
    monkeypatch.setattr(PF, "files", lambda s, v: ["a.mp4"])
    monkeypatch.setattr(PF, "_voice_data", lambda wd, v: {})
    monkeypatch.setattr(PF, "_draw_with_fallback", lambda seg, dest, *a: _testsrc(3, 30, dest) and "")
    PF.film(None, script, {"seconds": 6.0}, str(tmp_path))
    assert script["painted"]["upright_faulty"] == 1
    assert any("1 of 2 upright shots" in m for m in said), said


@pytest.mark.parametrize("kind", ["hit", "doer_and_giant", "crowd", "pair", "word_that_lands", "chase", "throw"])
def test_no_eye_of_anybody_is_behind_somebody_else(u1, kind):
    got, shot, fields, folder = _composed(u1, kind)
    P = got[0]; movers = [i for i, L in enumerate(P["layers"]) if "piece" not in L and not (L.get("near", 1) == 0 and "pic" in L)]
    def of(keep): return frame(dict(P, layers=[L for i, L in enumerate(P["layers"]) if i not in movers or i in keep]), folder)
    empty, full = of(()), of(movers)
    eyes_ink = lambda img: (img.astype(int).max(axis=2) < 40) & _mask(img, empty)      # the pupils: near black
    for i in movers:
        pic = str(P["layers"][i].get("pic") or P["layers"][i]["poses"][0]["pic"])
        if "lantern" in pic: continue
        alone = of((i,)); ys, xs = np.where(_mask(alone, empty))
        head = np.zeros(alone.shape[:2], bool); head[ys.min():ys.min() + int((xs.max() - xs.min()) * .9), xs.min():xs.max() + 1] = True
        if P["layers"][i].get("towers"):      # its arms are wide: its head is where its face's colour is
            gy, gx = np.where(np.abs(alone.astype(int) - np.array(GIANT[::-1])).sum(axis=2) < 60)
            head[:] = False; head[gy.min():gy.max() + 1, gx.min():gx.max() + 1] = True
        ink = (alone.astype(int).max(axis=2) < 25) & head
        if ink.sum() < 50: continue
        kept = (ink & (full.astype(int).max(axis=2) < 40)).sum() / ink.sum()
        assert kept >= .97, (kind, os.path.basename(pic), "eyes hidden", kept)


def test_a_painting_that_was_not_fetched_refuses_no_scene(painted, setting, monkeypatch, tmp_path):
    from whatifs import setfilm as SF
    SC, drawn = _road(tmp_path, painted, setting, monkeypatch)
    kept = str(tmp_path / "long")
    SF._store({"id": LID}, "film", kept, ["film.mp4", "place_wide.png"])      # the Drive gave no painting of anybody back this time
    got = SC.run(LID, NOW)
    st = SC._state(LID)
    assert not got["ok"] and not drawn and not st["no"] and not st["made"] and st["now"]["tries"] == 1, (got, st)
    assert "shot " in got["why"] and "keeper_stand" in got["why"], got["why"]
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"upright|{LID}"]


def test_two_scenes_put_aside_do_not_hide_the_film_from_the_next_visit(painted, setting, monkeypatch, tmp_path):
    SC, _drawn = _road(tmp_path, painted, setting, monkeypatch)
    SC._keep(LID, {"made": [{"ep": "SHx", "scene": k, "failed": "upright: somebody would be outside the phone picture"} for k in (7, 8)], "now": None, "plan": [], "no": ""}, NOW)
    assert SC.due(NOW) == LID


# ------------------------------------------------------------------ U1b: staged, not stacked
def _staged(u1, kind):
    """The kind over the painted place with a ground: (plans, shot, fields, folder, frame, the empty place, its horizon)."""
    folder, fields, pp = u1
    shot, _plan = shot_of(kind, pp)
    shot["layers"] = [{"place": "place_wide"} if L == PLACE else L for L in shot["layers"]]
    got = PC.upright([PP.plan(shot, pp)], [shot], fields, 0, 1, folder=folder)
    empty = frame(dict(got[0], layers=[L for L in got[0]["layers"] if "pic" in L and L.get("near", 1) == 0]), folder)
    column = empty[:, 30].astype(int)
    horizon = next(y for y in range(700, 1900) if column[y][1] > column[y][0] + 15)      # where the ground's green begins
    return got, shot, fields, folder, frame(got[0], folder), empty, horizon


def _extent(got, folder, empty, name):
    """One being's own pixels on the place alone: (x0, y0, x1, y1)."""
    P = got[0]
    L = next(L for L in P["layers"] if name in str(L.get("pic") or (L.get("poses") or [{}])[0].get("pic")))
    ys, xs = np.where(_mask(frame(dict(P, layers=[P["layers"][0], L]), folder), empty))
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


@pytest.mark.parametrize("kind", ["doer_and_giant", "crowd"])
def test_the_mighty_one_stands_on_the_ground_behind_the_small_one(u1, kind):
    got, shot, fields, folder, img, empty, horizon = _staged(u1, kind)
    g, k = _extent(got, folder, empty, "giant"), _extent(got, folder, empty, "keeper")
    assert g[3] >= horizon, ("the giant floats", g, horizon)
    head = blob(img, GIANT)
    assert head[2] - head[0] >= 2 * 190, ("small as a doll: U1 drew this head 190 wide", head)
    assert head[0] >= LEFT and head[2] <= RIGHT and head[1] >= 0 and head[1] < H / 3, head
    assert k[3] - k[1] >= .2 * H and k[0] >= LEFT - 2 and k[2] <= RIGHT + 2 and horizon <= k[3] <= FOOT + 12, ("the small one", k)
    assert k[1] >= head[3], ("the small one covers the mighty face", k, head)
    at = [i for i, L in enumerate(got[0]["layers"]) if "giant" in str(L.get("pic"))][0]
    assert all(i > at for i, L in enumerate(got[0]["layers"]) if "keeper" in str(L.get("pic"))), "the giant stands behind"
    assert (k[0] + k[2]) / 2 < W / 3, ("the small one stands at the side the giant looks to", k)      # in the wide picture he stands at the left
    assert PC.report(got, [shot], fields, folder) == []


@pytest.mark.parametrize("kind", ["throw", "chase"])
def test_two_alike_both_stand_on_the_ground_near_and_far(u1, kind):
    got, shot, fields, folder, img, empty, horizon = _staged(u1, kind)
    near, far = _extent(got, folder, empty, "keeper"), _extent(got, folder, empty, "storm")
    assert near[3] >= horizon and far[3] >= horizon, ("one of them floats", near, far, horizon)
    assert near[3] - near[1] >= 1.4 * (far[3] - far[1]) and near[3] > far[3], ("no depth", near, far)
    assert (near[0] + near[2]) / 2 < W / 2 < (far[0] + far[2]) / 2, ("not at two sides", near, far)
    assert min(near[1], far[1]) <= H / 3, "more than a third of the screen is empty sky"
    for x0, y0, x1, y1 in (near, far): assert x0 >= LEFT - 2 and x1 <= RIGHT + 2 and y1 <= FOOT + 12, (near, far)
    if kind == "throw":
        lantern = next(L for L in got[0]["layers"] if "lantern" in str(L.get("pic")))
        xs = [k[1] * W for k in lantern["path"]]
        assert (near[0] + near[2]) / 2 - 8 <= min(xs) and max(xs) <= (far[0] + far[2]) / 2 + 8, (xs, near, far)
    assert PC.report(got, [shot], fields, folder) == []


@pytest.mark.parametrize("kind", list(KINDS))
def test_nobody_is_lost_in_any_of_the_pictures(u1, kind):
    got, shot, fields, folder, *_rest = _staged(u1, kind)
    assert PC.report(got, [shot], fields, folder) == [], PC.report(got, [shot], fields, folder)


def test_a_mighty_one_that_acts_keeps_the_hand_that_acts(u1):
    folder, fields, pp = u1
    layers = [{"place": "place_wide"}, _alive("keeper_stand", "small", "left"), _poses("giant_stand", "giant_stand", "large", "right")]
    shot = {"n": 1, "seconds": 3, "secs": 3, "layers": layers, "camera": "still", "words": "keeper"}
    got = PC.upright([PP.plan(shot, pp)], [shot], fields, 0, 1, folder=folder)
    empty = frame(dict(got[0], layers=got[0]["layers"][:1]), folder)
    g, k = _extent(got, folder, empty, "giant"), _extent(got, folder, empty, "keeper")
    assert [L.get("towers") for L in got[0]["layers"] if "poses" in L] == [-1], got[0]["layers"]
    assert g[0] >= LEFT - 4 and g[3] > k[1] and PC.report(got, [shot], fields, folder) == [], (g, k)      # its left hand, toward the small one, is inside


def test_where_depth_cannot_hold_everybody_they_are_laid_above_and_below_as_before(u1, monkeypatch):
    monkeypatch.setattr(PC, "_behind", lambda *a, **k: False)
    got, shot, fields, folder, img, *_rest = _staged(u1, "doer_and_giant")
    assert got[0].get("apart") and not any(L.get("towers") for L in got[0]["layers"]) and PC.report(got, [shot], fields, folder) == []
    assert blob(img, GIANT) and blob(img, SKIN)
