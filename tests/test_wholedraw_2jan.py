"""The program that draws our own movement (whatifs/wholedraw.py, wholemove.draw) and the files it needs (ownmove.weights). Paintings drawn here; no network."""
import ast, concurrent.futures as cf, hashlib, json, os

import cv2, numpy as np, pytest

from whatifs import core, ownmove as OM, publish as PUB, recipes as R, wholedraw as WD, wholemove as WM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = {"who": "a", "at": [.35, .4], "r": .08, "mouth": None}


def painting(d, name, w, h):
    im = np.zeros((h, w, 3), np.uint8); im[:] = (120, 90, 60); rs = np.random.RandomState(1)
    for _ in range(80): cv2.circle(im, (int(rs.randint(0, w)), int(rs.randint(0, h))), int(rs.randint(8, 40)), tuple(int(v) for v in rs.randint(40, 230, 3)), -1, cv2.LINE_AA)
    x, y, r = int(HEAD["at"][0] * w), int(HEAD["at"][1] * h), int(HEAD["r"] * w); cv2.circle(im, (x, y), r, (170, 200, 240), -1, cv2.LINE_AA)
    for s in (-1, 1): cv2.ellipse(im, (x + int(s * r * .35), y), (max(2, int(r * .12)), max(3, int(r * .22))), 0, 0, 360, (5, 5, 5), -1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(d, name), im)


def film(path):
    c = cv2.VideoCapture(path); out = []
    while True:
        ok, f = c.read()
        if not ok: return out
        out.append(f.astype(int))


def made(d, key, tall, recipe="stare", secs=3.0):
    painting(d, key + ".jpg", *((360, 640) if tall else (640, 360))); p = R.plan({"scene": key, "pic": key + ".jpg", "secs": secs, "tall": tall}, {"id": key, "ok": True, "heads": [HEAD], "hands": [[.6, .6, .04]], "lights": [[.8, .2, .05]], "water": [[.5, .85, .4, .08]], "recipe": recipe, "does": [{"who": "a", "how": "raise", "hand": [.6, .6, .04]}]})
    return {**p, "pic": key + ".jpg"}


def test_a_wide_and_an_upright_scene_are_drawn_side_by_side_and_each_is_the_same_as_alone(tmp_path):
    d = str(tmp_path); P = [(made(d, "w", False), 320, 180), (made(d, "u", True), 180, 320)]; draw = lambda p, w, h, to: (WM.draw(p, d, os.path.join(d, to), w, h, 8), film(os.path.join(d, to)))[1]
    with cf.ThreadPoolExecutor(2) as ex: both = [f.result() for f in [ex.submit(draw, p, w, h, f"both{w}.mp4") for p, w, h in P]]
    for (p, w, h), F in zip(P, both):
        alone = draw(p, w, h, f"alone{w}.mp4"); assert len(F) == round(p["secs"] * 8) and F[0].shape[:2] == (h, w) and all((a == b).all() for a, b in zip(F, alone)) and not OM.check(os.path.join(d, f"alone{w}.mp4"), {**p, "secs": p["secs"]})


@pytest.mark.parametrize("recipe", ["storm", "blow", "magic_out", "power_grows", "loneliness", "time_passes", "fear_dark", "thing_found"])
def test_every_light_and_weather_is_drawn(tmp_path, recipe):
    d = str(tmp_path); p = made(d, "s", False, recipe, 2.4); WM.draw(p, d, os.path.join(d, "s.mp4"), 320, 180, 8); assert len(film(os.path.join(d, "s.mp4"))) == round(p["secs"] * 8)


def test_without_its_files_a_scene_still_acts_cuts_and_lights_and_says_what_was_missing(tmp_path, monkeypatch):      # seven seconds: since 2 Jan 2027 a shot stands up to 4.5 s, and three seconds hold no cut
    monkeypatch.setattr(WD, "_SAID", set()); monkeypatch.setattr(WD, "_NET", {}); d = str(tmp_path); p = made(d, "a", False, secs=7.0); still = {**p, "shots": [{**s, "acts": [], "fx": [], "blink": []} for s in p["shots"]]}; none = str(tmp_path / "nothing")
    rep = WM.draw(p, d, os.path.join(d, "a.mp4"), 640, 360, 8, none); WM.draw(still, d, os.path.join(d, "b.mp4"), 640, 360, 8, none); A, B = film(os.path.join(d, "a.mp4")), film(os.path.join(d, "b.mp4"))
    assert rep["without"] == ["no depth", "not sharpened"] and len(p["shots"]) > 1 and max(np.abs(a - b).mean() for a, b in zip(A, B)) > 1


def test_the_drawing_needs_only_what_its_machine_installs_and_nothing_of_one_computer():
    """ownmove.yml installs these and no more: an import of another package would break every scene there and nowhere else."""
    has = {"requests", "numpy", "PIL", "cv2", "onnxruntime", "torch"}; import sys; seen, todo = set(), ["whatifs/ownmove.py", "whatifs/wholemove.py", "whatifs/wholedraw.py", "whatifs/recipes.py", "whatifs/paintmove.py", "whatifs/truecolour.py"]
    for f in todo:
        text = open(os.path.join(ROOT, f), encoding="utf-8").read()
        for n in ast.walk(ast.parse(text)): seen |= {a.name.split(".")[0] for a in n.names} if isinstance(n, ast.Import) else {n.module.split(".")[0]} if isinstance(n, ast.ImportFrom) and n.module else set()
        if "whole" in f: assert not any(x in text for x in ("exec(", "sys.path", "OWN_ENGINE", "C:/", "__main__", "import shots", "urlretrieve"))
    assert not {m for m in seen if m not in has and m != "whatifs" and m not in sys.stdlib_module_names}
    wf = open(os.path.join(ROOT, ".github", "workflows", "ownmove.yml"), encoding="utf-8").read(); assert all(x in wf for x in ("onnxruntime", "torch==", "opencv-python-headless", "numpy", "pillow", "requests"))


# ------------------------------------------------------------------ the two files
@pytest.fixture
def web(tmp_path, monkeypatch):
    """Two small files stand for the two nets; web.gone = the names their maker's page does not give."""
    import types
    w = types.SimpleNamespace(asked=[], gone=set(), slept=[]); files = {"one.pth": b"net one", "two.onnx": b"net two"}; store = tmp_path / "store"; store.mkdir()
    monkeypatch.setattr(core, "WORK", str(tmp_path / "w")); monkeypatch.setattr(PUB, "_fake_drive", lambda: str(store)); monkeypatch.setattr(OM, "WEIGHTS", [{"name": "s_" + n, "as": n, "from": "https://x/" + n, "sha256": hashlib.sha256(b).hexdigest()} for n, b in files.items()]); monkeypatch.setattr(OM, "WORK", str(tmp_path / "w"))
    def fetch(x, to):
        w.asked.append(x["as"])
        if x["as"] in w.gone: raise OSError("no answer")
        with open(to, "wb") as f: f.write(files[x["as"]])
    w.get = lambda: OM.weights(fetch, w.slept.append); w.store = store; return w


def test_a_file_that_does_not_come_is_asked_for_three_times_and_one_that_came_is_kept_in_our_store(web, tmp_path, monkeypatch):
    web.gone = {"two.onnx"}; home = web.get(); assert web.asked == ["one.pth"] + ["two.onnx"] * 3 and len(web.slept) == 2 and os.listdir(home) == ["one.pth"] and os.listdir(web.store) == ["s_one.pth"]
    web.gone = set(); web.asked.clear(); web.get(); assert web.asked == ["two.onnx"] and sorted(os.listdir(web.store)) == ["s_one.pth", "s_two.onnx"]
    monkeypatch.setattr(OM, "WORK", str(tmp_path / "other")); web.asked.clear(); assert sorted(os.listdir(web.get())) == ["one.pth", "two.onnx"] and not web.asked      # another machine: out of our own store
