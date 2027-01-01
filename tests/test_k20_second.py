"""PICTURE AND MOVEMENT, second pass of job K20: what the first pass missed or left half done, one test each."""
import json, os, re
import numpy as np
from whatifs import flowplan as FP, paintalive as PA, paintfilm as PF
from tests.test_flowplan_30dec import LINES, Purse, answer, clock_of, film, paper, times_of


def _rows(prompt): return [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]


# 1 ------------------------------------------------------------------ a borrowed painting rewinds the action
def test_a_borrowed_painting_is_never_shown_twice_in_a_row_the_same_way(tmp_path, monkeypatch, setting):
    import cv2
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt))
    real = FP.painted_ones; monkeypatch.setattr(FP, "painted_ones", lambda s, most, *rows: real(s, len(s) - 3)); PF.prepare(p, script, v, wd)      # too few painter sheets: routine in a long film
    painted = script["painted"]; shots, plans = painted["shots"], painted["plans"]; lent = [k for k, s in enumerate(shots) if s["flow"].get("lent") == s["n"] - 1]; assert len(lent) == 3
    def first(plan):
        out = str(tmp_path / "f.mp4"); PF._draw_segment({"plan": plan, "from": 0, "shot_from": 0, "frames": 2, "fps": 30, "shot": 0}, out, wd); ok, f = cv2.VideoCapture(out).read(); assert ok; return cv2.resize(f, (320, 180)).astype(float)
    names = [PA.name_of(x) for x in plans]; assert PA.lay(plans, {}) == 0      # no clip at all
    for k in lent:
        assert np.abs(first(plans[k]) - first(plans[k - 1])).mean() > 8, f"scene {k + 1} starts on the very picture scene {k} started on"
    assert [PA.name_of(x) for x in plans] == names and all(x["cam"] == PA.HELD_CAM for k, x in enumerate(plans) if k not in lent)      # its clip is found again; no other scene is framed anew
    views = {}
    for k in {j for k in lent for j in (k - 1, k)}:      # their clips: the painting itself, as a machine that moved nothing would send it
        pic = plans[k]["layers"][0]["pic"]; wr = cv2.VideoWriter(os.path.join(wd, f"c{k}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (1376, 768))
        for _i in range(3): wr.write(cv2.resize(cv2.imread(os.path.join(wd, pic)), (1376, 768)))
        wr.release(); views[names[k]] = {"pic": f"c{k}.mp4", "still": pic, "secs": 6.0, "head": 0}
    assert PA.lay(plans, {"views": views}) == len(views)
    for k in lent: assert np.abs(first(plans[k]) - first(plans[k - 1])).mean() > 8 and plans[k]["cam"]["at"] == [.5, .4]      # closer in, on the face the look found
    k = lent[0]; plans[k]["layers"][0]["pic"] = "not_here.png"; held = PA.there(plans[k], wd)["cam"]
    assert held["at"] == [.5, .4] and held["push"][1] > held["push"][0] > 1.5      # on a machine its clip did not come down to


def test_two_borrowers_in_a_row_and_two_faces_far_apart():
    flow = {"people": [], "scenes": [{"n": n, "lines": [n], "t0": n * 5.0, "t1": n * 5.0 + 5, "secs": 5.0, "place": "farm" if n == 4 else "hill", "view": "v", "who": [], "first": "f", "goes": [{"at": 0, "does": f"He runs {n}."}], "hits": []} for n in (1, 2, 3, 4)]}
    got = FP.shots(flow, {FP.field(1): {"pic": "a.png", "face": [.1, .3], "face2": [.9, .4]}, FP.field(4): {"pic": "d.png"}})
    assert [bool(s["flow"].get("closer")) for s in got] == [False, True, False, False]
    x, y, k = got[1]["flow"]["closer"]; assert (x, y) == (.5, .35) and 1.15 <= k < 1.3 and all(x - x / k < f < x - x / k + 1 / k for f in (.1, .9))      # both faces stay in the picture


# 2 ------------------------------------------------------------------ "calm" is the writer's form, not a feeling
def test_the_forms_calm_is_never_told_to_the_director_as_a_feeling(tmp_path, monkeypatch, setting):
    seen = []
    def ask(role, prompt, step="", **k): seen.append(prompt); return answer(prompt)
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask)
    for x in script["lines"]: x["face"] = "calm"      # what comicwrite.read_line puts on every line that names none
    script["lines"][0]["felt"] = "suspense"; script["lines"][4]["face"] = "laugh"; PF.prepare(p, script, v, wd)
    said = [r["face"] for r in _rows(seen[0]) if "face" in r]; flat = json.dumps(said)
    assert "calm" not in flat and "scared" in flat and "laugh" in flat


# 3 ------------------------------------------------------------------ the phone cuts the top of the painting away
def test_the_phone_picture_keeps_the_top_of_its_painting(tmp_path, monkeypatch, setting):
    import cv2
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt)); PF.prepare(p, script, v, wd); S_ = script["painted"]["shots"]
    def buy(kind, text, ep, path, refs=(), **k):
        a = cv2.resize(np.random.default_rng(5).integers(60, 160, (27, 48, 3), np.uint8), (1376, 768)); a[46:69] = (0, 0, 255); cv2.imwrite(path, a); return path      # a red band where a head stands: 6 to 9 % down
    ups = [{"w": 1080, "h": 1920, "fps": 30, "secs": S_[k]["secs"], "at": k, "layers": [{"pic": "wide.png"}]} for k in (1, 2)]
    got, _lost = FP.short("FLOWFILM", script, {"ep": "SHTOP"}, ups, wd, [], lambda: None, lambda inr: True, buy=buy); assert FP.flows(got[0])
    im = cv2.imread(PA.picture(got[0], wd, str(tmp_path / "first.png"))).astype(int); red = (im[:, :, 2] > 180) & (im[:, :, 1] < 80) & (im[:, :, 0] < 80)
    assert red[:200].mean(axis=1).max() > .9, "the band near the top of the painting is cut off on the phone"
    assert im.shape[:2] == (1920, 1080)


# 4 ------------------------------------------------------------------ the effect without its cause
def test_a_deed_is_never_dropped_because_the_next_one_comes_early():
    shot = {"n": 1, "secs": 4.6, "flow": {"goes": [{"at": 0.0, "does": "The huge man swings both fists down."}, {"at": 0.46, "does": "The young man springs aside."}], "who": []}}
    for w in (FP.words(shot), FP.words(shot, 0.0, 4.6, 8.0)):
        assert "swings both fists" in w and "springs aside" in w and w.index("swings") < w.index("springs") and "At second zero" not in w
    assert [g["does"] for g in FP.steps(shot, 3.0, 1.6)] == ["The young man springs aside."]      # a Short that begins later still starts with the deed under way


# 5 ------------------------------------------------------------------ the places a part really comes back to
def test_the_opening_place_stays_known_to_the_end_and_no_other_place_is_listed(monkeypatch):
    monkeypatch.setattr(FP, "PART", 10); lines = LINES * 3; rows = paper(lines, place=lambda i: "yard" if i in (0, 14, len(lines) - 1) else f"road{i}"); clock = clock_of(lines); seen = []
    def ask(role, prompt, **k):
        seen.append(prompt); d = answer(prompt)
        for s, r in zip(d["scenes"], _rows(prompt)): s["place"] = f"director's {r['place'] if isinstance(r['place'], str) else r['place'][0]}, light {s['n']}"
        return d
    FP.direct(rows, times_of(clock), clock, Purse(), ask); block = seen[-1].split("PLACES SO FAR")[1].split("THE LAST SCENE BEFORE")[0]
    assert len(seen) >= 3 and "director's yard, light 1\"" in block and "director's road1," not in block and len(block) < 200      # as it was first seen
