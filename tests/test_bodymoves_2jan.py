"""2 January 2027: A BODY MOVES WITHIN FOUR SECONDS, and a camera that drifts over a held pose does not count (ownmove.check). Pictures drawn here; no network."""
import json, os

import cv2, numpy as np, pytest

from tests.test_wholedraw_2jan import HEAD, made, painting
from whatifs import ownmove as OM, wholemove as WM

RATE = 12


def clip(d, secs=8.0, arm=(), cam=.14, light=False):
    """A painted scene with a camera that nears and slides, and an arm that is swung at the seconds `arm` -> its small grey pictures, as check() reads them."""
    painting(d, "p.jpg", 960, 540); im = cv2.imread(os.path.join(d, "p.jpg")); out = []; n = round(secs * RATE)
    for i in range(n):
        t = i / RATE; u = i / n; f = im.copy(); a = sum(np.clip((t - x) / .5, 0, 1) for x in arm) * 60
        x, y = int(HEAD["at"][0] * 960), int(HEAD["at"][1] * 540) + 90; cv2.line(f, (x, y), (int(x + 170 * np.cos(np.radians(a))), int(y + 170 * np.sin(np.radians(a)))), (20, 30, 200), 34, cv2.LINE_AA)
        z = 1.02 + cam * u; M = np.float32([[z, 0, -480 * (z - 1) - 30 * cam * u * 7], [0, z, -270 * (z - 1)]]); f = cv2.warpAffine(f, M, (960, 540), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        out.append(cv2.cvtColor(cv2.resize(f, (160, 90), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype("float32"))
    return out


def test_a_drift_over_a_held_pose_is_no_movement_and_an_arm_that_swings_is(tmp_path):
    d = str(tmp_path); held, late, acts = clip(d), clip(d, arm=(6.5,)), clip(d, arm=(1.0, 4.0, 6.5)); got = [OM.body_still(P, RATE) for P in (held, late, acts)]; print("still for", got)
    assert got[0] >= 7.5 and 5.0 < got[1] <= 7.5 and got[2] <= OM.BODY_MOST_S
    n = round(OM.STAND_MOST_S * RATE); assert all(np.percentile(np.abs(held[k + n] - held[k]), 99) > OM.STOOD for k in range(0, len(held) - n, 9)), "the older look alone is satisfied by the camera"


def test_a_cut_is_something_new(tmp_path):
    d = str(tmp_path); a = clip(d, 3.5); b = [cv2.flip(p, 1)[::-1].copy() for p in clip(d, 3.5)]; assert OM.body_still(a + b, RATE) <= OM.BODY_MOST_S


def test_only_a_scene_with_somebody_is_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(OM, "_little", lambda path: (clip(str(tmp_path)), RATE)); f = str(tmp_path / "x.mp4"); open(f, "w").close()
    assert OM.check(f, {"secs": 8.0, "heads": [HEAD]}) == OM.NOBODY and OM.check(f, {"secs": 8.0, "heads": []}) == ""


@pytest.mark.parametrize("second", ["good", "same", "breaks"])
def test_it_is_told_once_more_and_never_in_the_barest_way(tmp_path, monkeypatch, second):
    d = str(tmp_path); p = made(d, "a", False); json.dump(p, open(os.path.join(d, "a.json"), "w")); calls = []; bare = []
    def draw(plan, d_, out, w, h, fps, *a):
        calls.append(1)
        if len(calls) > 1 and second == "breaks": raise RuntimeError("no")
        v = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 180)); [v.write(np.full((180, 320, 3), 40 * len(calls), np.uint8)) for _ in range(72)]; v.release(); return {"marks": [len(calls)]}
    monkeypatch.setattr(OM, "check", lambda raw, plan, got=None: "" if len(calls) > 1 and second == "good" else OM.NOBODY); monkeypatch.setattr(OM, "_bare", lambda *a: bare.append(1))
    rep = OM.one(d, "a", draw=draw); assert not bare and len(calls) == 2 and os.path.isfile(os.path.join(d, "a.mp4")) and rep["plain"] == OM.NOBODY and not [x for x in os.listdir(d) if ".kept" in x or ".raw" in x]
    assert rep["marks"] == ([1] if second == "breaks" else [2])


def test_the_drawn_scene_of_our_own_program_passes(tmp_path):
    d = str(tmp_path); p = made(d, "a", False, secs=9.0); WM.draw(p, d, os.path.join(d, "a.mp4"), 640, 360, 8, str(tmp_path / "nothing")); P, rate = OM._little(os.path.join(d, "a.mp4")); print("our own scene is still for", OM.body_still(P, rate), "its acts", [(s["at"], s.get("event")) for s in p["shots"]]); assert OM.check(os.path.join(d, "a.mp4"), p) == ""
