"""1 January 2027, from film one: a king lost his head and crown in the cut, a flame was cut off, one view stood 2.3 times nearer. A nearer view keeps who and what it is about whole, or the whole painting stays; and a deed is heard where it lands."""
import copy
import cv2, numpy as np, pytest
from whatifs import facewhole as FW, flowplan as FP, paintalive as PA, paintfilm as PF, paintlive as PL, paintshot as PS, stagesound as SO
from tests.test_facewhole_1jan import _paint, W, H

ASP = 16 / 9; ALL = [0.0, 0.0, 1.0, 1.0]
def frame(x, y, near): return [x - .5 / near, y - .5 / near, x + .5 / near, y + .5 / near]
def holds(f, q): return f[0] <= q[0] + 1e-4 and f[1] <= q[1] + 1e-4 and f[2] >= q[2] - 1e-4 and f[3] >= q[3] - 1e-4
def near(f): return 1 / max(f[2] - f[0], f[3] - f[1])


# ------------------------------------------------------------------ every cutter goes through it
def _shown(plan, folder):
    L = PL.stage(plan, str(folder))[0]; t = np.linspace(0, plan["secs"], 9); return FW._views(plan, L, t, W, H)[0]

def _near_plan(z=1.3, secs=4.0, **kw): v = round(1 + (z - 1) / .45, 4); return {**PS.film([PS.place("a.png")], secs=secs, camera={"push": [v, v], "at": [.5, .62]}, w=W, h=H, fps=30), **kw}

def test_a_borrowed_painting_seen_nearer_keeps_the_crown_and_ends_on_the_whole(tmp_path):
    _paint(tmp_path, [(.5, .36, .07)]); P = _near_plan(who=True, high=True, alone=True); king = FW.head_box((.5, .36, .07), W / H, high=True); assert not all(holds(f, king) for f in _shown(P, tmp_path))
    FW.settle(P, PL.stage(P, str(tmp_path))); F = _shown(P, tmp_path); assert all(holds(f, [king[0] + .01, king[1] + .01, king[2] - .01, king[3] - .01]) for f in F) and near(F[0]) > 1.1 and all(near(f) < 1.04 for f in F[-4:])      # two seconds of the whole

def test_a_nearer_view_about_a_thing_or_with_nobody_found_is_the_whole_painting_and_still_moves(tmp_path):
    for kw, heads in (({"who": True, "thing": "?"}, [(.5, .4, .07)]), ({"who": True}, [])):
        _paint(tmp_path, heads); P = _near_plan(**kw); FW.settle(P, PL.stage(P, str(tmp_path))); F = _shown(P, tmp_path); assert near(F[0]) < 1.02 and 1.02 < near(F[-1]) < 1.08

def test_a_slow_push_and_a_plan_of_before_stay_as_they_were(tmp_path):
    _paint(tmp_path, [(.5, .4, .07)])
    for P in (_near_plan(1.05, who=True, thing="?"), _near_plan(1.3)): was = copy.deepcopy(P); FW.settle(P, PL.stage(P, str(tmp_path))); assert P == was

def _script(does="He strikes the gate.", look="a tall man with a crown", **shot):
    return {"painted": {"fields": {"f": {"pic": "a.png", "eyes": [[.5, .4, .12]]}}, "shots": [{"flow": {"who": [{"name": "X", "look": look}], "goes": [{"does": does}]}, **shot}]}}

def test_what_is_worn_and_what_the_scene_is_about_is_read_from_the_papers_own_words():
    L = {"pic": "a.png", "closer": [.5, .4, 1.3]}; one = FW.known([{"layers": [L]}], [0], _script())[0]; assert one["who"] and one["high"] and one["alone"] and "thing" not in one and "beard" not in one
    assert FW.known([{"layers": [L]}], [0], _script("She holds the letter up.", "a bearded man"))[0]["thing"] == "?" and FW.known([{"layers": [L]}] * 2, [0, 0], _script())[0].get("alone") is None
    lived = FW.known([{"layers": [{"pic": "alive_x.png", "film": {"pic": "alive_x.mp4"}}], "was": [L]}], [0], _script())[0]; assert lived["faces"] == [[.5, .4, .12]] and lived["high"]      # under its clip too
    plain = {"layers": [{"pic": "a.png"}]}; assert set(FW.known([plain], [0], _script())[0]) == {"layers", "faces"}      # a view that is not nearer knows nothing new

def test_a_deed_is_shown_again_nearer_only_where_every_head_and_thing_has_a_place():
    x = {"layers": [{"pic": "a.png"}]}; assert FW.may_near(x, 0, _script()) and not FW.may_near(x, 0, _script("He throws the torch.")); s = _script(); s["painted"]["fields"]["f"].pop("eyes"); assert not FW.may_near(x, 0, s)

# ------------------------------------------------------------------ a deed is heard where it lands
def _film(by="own", speed=.5, skip=.4):
    clip = {"pic": "fields/alive_vab.mp4", "secs": 5, **({"by": by} if by else {})}
    return {"lines": [{"say": "a"}, {"say": "b"}], "painted": {"alive": {"views": {"n": clip}}, "shots": [{"lines": [1]}, {"lines": [2]}], "plans": [{"secs": 3.0, "layers": [{"pic": "p.png"}]}, {"secs": 5.0, "layers": [{"pic": "s.png", "film": {"pic": clip["pic"], "t0": 0.0, "skip": skip, "speed": speed}}]}]}}

def test_the_landing_is_counted_through_the_clips_place_and_speed(monkeypatch):
    monkeypatch.setattr(PF, "shot_times", lambda s, v=None: [(0.0, 3.0), (3.0, 8.0)]); assert PF.landings(_film(), None, {"vab": 1.4}) == [5.0]      # 3 + (1.4 - .4) / .5
    assert PF.landings(_film(by=""), None, {"vab": 1.4}) == [] == PF.landings(_film(), None, {"other": 1.4}) == PF.landings(_film(), None, {"vab": 4.4})      # another maker's clip, another scene, after the cut

def test_the_ordered_blow_moves_onto_the_landing_and_where_none_was_ordered_one_is_laid_that_a_phone_can_sound():
    heard = SO.on_landings([{"t": 4.3, "name": "thud", "gain": 1.0}, {"t": 4.9, "name": "birds", "gain": 1.0}, {"t": 9.0, "name": "crash", "gain": 1.0}], [5.0]); assert [h["t"] for h in heard] == [5.0, 4.9, 9.0]
    blows = [{"t": 5.0, "name": "thud", "deep": False, "under": SO.LIFT_ROW_DB, "gain": 1.0}]; SO.great_blows([5.0, 20.0], blows); assert len(blows) == 2 and all(b["great"] for b in blows) and blows[1]["t"] == 20.0
