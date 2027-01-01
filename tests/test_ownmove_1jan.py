"""OUR OWN MOVEMENT (1 Jan 2027, whatifs/ownmove.py and whatifs/ownmotion/): a painted scene is cut apart and moved by our own program. Everything here is drawn by this file itself: no painting, no story, no name.
The drawing test runs the real program on a picture of two invented people; only the models that cut, fill and sharpen are small stand-ins (this machine has no torch)."""
import hashlib, json, os, subprocess, sys, types

import numpy as np, pytest

from whatifs import builds as BLD, core, movers as MV, ownmove as OM, setfilm as SF


cv2 = pytest.importorskip("cv2")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------ the invented picture: two round-headed people on a hill, and what an eye would measure of it
LINE, SKIN = (30, 26, 34), (150, 190, 232)


def _person(im, x, coat):
    for s in (-1, 1):
        for w, c in ((34, LINE), (26, coat)): cv2.line(im, (x + s * 62, 330), (x + s * 104, 430), c, w, cv2.LINE_AA); cv2.line(im, (x + s * 104, 430), (x + s * 92, 520), c, w, cv2.LINE_AA)
        cv2.circle(im, (x + s * 92, 536), 21, LINE, -1, cv2.LINE_AA); cv2.circle(im, (x + s * 92, 536), 17, SKIN, -1, cv2.LINE_AA)
    body = np.int32([(x - 72, 310), (x + 72, 310), (x + 88, 690), (x - 88, 690)]); cv2.fillPoly(im, [body], coat, cv2.LINE_AA); cv2.polylines(im, [body], True, LINE, 5, cv2.LINE_AA)
    cv2.circle(im, (x, 215), 92, LINE, -1, cv2.LINE_AA); cv2.circle(im, (x, 215), 87, SKIN, -1, cv2.LINE_AA)
    for s in (-1, 1): cv2.ellipse(im, (x + s * 32, 208), (9, 14), 0, 0, 360, LINE, -1, cv2.LINE_AA); cv2.line(im, (x + s * 32 - 17, 172), (x + s * 32 + 17, 172), LINE, 7, cv2.LINE_AA)
    cv2.line(im, (x - 20, 256), (x + 20, 256), LINE, 7, cv2.LINE_AA)


def picture():
    y = np.linspace(0, 1, 720)[:, None, None]; im = (np.float32((214, 168, 120)) * (1 - y) + np.float32((170, 205, 236)) * y) * np.ones((720, 1280, 1)); im = im.astype(np.uint8); R = np.random.RandomState(4)
    for _ in range(60): c = (int(R.randint(1280)), int(R.randint(330))); cv2.ellipse(im, c, (int(R.randint(20, 90)), int(R.randint(4, 14))), 0, 0, 360, tuple(int(v) for v in im[c[1], c[0]] * .93), -1, cv2.LINE_AA)
    cv2.ellipse(im, (640, 900), (1100, 330), 0, 0, 360, (84, 140, 96), -1, cv2.LINE_AA); _person(im, 380, (70, 60, 176)); _person(im, 900, (150, 92, 54)); cv2.rectangle(im, (600, 590), (680, 650), LINE, -1); cv2.rectangle(im, (605, 595), (675, 645), (70, 120, 170), -1); return im


def _seen(x, near):
    return {"who": "an invented person", "near": near, "box": [x - 124, 120, x + 124, 693], "seen": "front", "head": [x - 92, 123, x + 92, 307], "eyes": [[x - 41, 194, x - 23, 222], [x + 23, 194, x + 41, 222]], "brows": [[x - 52, 168, x - 12, 176], [x + 12, 168, x + 52, 176]],
            "mouth": [x - 24, 252, x + 24, 260], "open": False, "hair_over_face": False, "neck": [x, 308], "hip": [x, 560], "low": "feet", "touches": [], "feels": "calm", "becomes": "amazed",
            "arms": [{"shoulder": [x + s * 62, 330], "elbow": [x + s * 104, 430], "wrist": [x + s * 92, 515], "hand": [x + s * 92, 536], "free": True, "holds": ""} for s in (-1, 1)]}


def eye(kind="look", to=(900, 215), arm=None):
    return {"people": [_seen(380, 1), _seen(900, 2)], "crowd": None, "alone": [], "water": None, "lamps": [], "glow": None, "swings": [], "flying": [], "deed": {"who": 0, "kind": kind, "to": list(to), "arm": arm, "why": "it is drawn so"}}


STAND_IN = '''
import sys, types, runpy
HAS = True
try: import numba
except ImportError: HAS = False; n = types.ModuleType("numba"); n.prange = range; n.njit = lambda *a, **k: a[0] if a and callable(a[0]) else (lambda f: f); sys.modules["numba"] = n
if sys.argv[1].endswith("cut.py"):
    import os, cv2, numpy as np
    class ng:
        def __call__(s, f=None): return f or s
    t = types.ModuleType("torch"); t.no_grad = lambda: (lambda f: f); t.set_num_threads = lambda n: 0; sys.modules["torch"] = t; sys.path.insert(0, os.path.dirname(sys.argv[1])); import cut
    def mask(im, box, pos, neg):
        h, w = im.shape[:2]; k = w / cut.VW; s = .5; g = cv2.resize(im, None, fx=s, fy=s); m = np.zeros(g.shape[:2], np.uint8); b = [int(v * k * s) for v in box]; m[b[1]:b[3], b[0]:b[2]] = 3
        for p in pos: cv2.circle(m, tuple(int(v * k * s) for v in p), 8, 1, -1)
        cv2.grabCut(g, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK); return cv2.resize(np.float32((m == 1) | (m == 3)), (w, h)), .95
    cut.load = lambda: None; cut.mask = mask; cut.fill = lambda im, m: cv2.inpaint(im, m, 4, cv2.INPAINT_TELEA); cut.up4 = lambda im: cv2.resize(im, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    cut.dep = lambda p: {"predicted_depth": np.tile(np.linspace(0, 1, 120)[:, None], (1, 200))}
    for n in sys.argv[3:]: cut.one(sys.argv[2], n)
else:
    p = sys.argv[1]; sys.argv = sys.argv[1:]; sys.path.insert(0, __import__("os").path.dirname(p)); import numpy as np, puppet
    def geo(D, M, it):      # the same distances inside the outline, by whole fields instead of dot by dot: only for a machine without numba
        M = np.pad(M > 0, 1); F = np.pad(D, 1, constant_values=1e9).astype(np.float64); F[~M] = 1e9; I = np.s_[1:-1, 1:-1]
        for _ in range(4000):
            B = F[I]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy or dx: B = np.minimum(B, F[1 + dy:F.shape[0] - 1 + dy, 1 + dx:F.shape[1] - 1 + dx] + (1.41421 if dy and dx else 1.))
            B = np.where(M[I], B, 1e9)
            if np.array_equal(B, F[I]): break
            F[I] = B
        D[:] = np.where(M[I], np.minimum(D, F[I]), D); return D
    if not HAS: puppet._geo = geo
    runpy.run_path(p, run_name="__main__")
'''


@pytest.fixture(scope="module")
def room(tmp_path_factory):
    """The invented scene, cut once."""
    d = str(tmp_path_factory.mktemp("own")); job = {"key": "a", "first": os.path.join(d, "pic.png"), "w": 1280, "h": 720, "secs": 3.0, "words": "One of them looks at the other, amazed."}; cv2.imwrite(job["first"], picture()); core.set_setting("OWN_MOVE_ON", "TRUE")
    n = OM.name_of(job); OM._hand_over(job, n, d); json.dump(eye(), open(os.path.join(d, n + ".eye.json"), "w")); open(os.path.join(d, "stand.py"), "w").write(STAND_IN); _run(d, "cut.py", d, n); return d, n


def _run(d, what, *a, **env):
    e = {**os.environ, "TEXW": "1280", "SIZE": "240x136", "OUT": "240x136", "SRC": os.path.join(d, "layers") + "/", "OWN_WEIGHTS": "", "PYTHONDONTWRITEBYTECODE": "1", **env}
    r = subprocess.run([sys.executable, os.path.join(d, "stand.py"), os.path.join(OM.ENGINE, what), *a], env=e, capture_output=True, text=True, timeout=600); assert r.returncode == 0, (r.stdout + r.stderr)[-1500:]; return r.stdout


def _stills(d, n, name, *t):
    """These moments of the scene as the program draws them."""
    f = os.path.join(d, name + ".png.jpg"); _run(d, "auto.py", d, n, f, *map(str, t)); im = cv2.imread(f).astype(np.float32); return [im[k // 3 * 360:k // 3 * 360 + 360, k % 3 * 640:k % 3 * 640 + 640] for k in range(len(t))]


# ------------------------------------------------------------------ the picture moves
def test_an_invented_picture_moves_by_itself_and_begins_as_the_painting(room):
    d, n = room; rep = json.load(open(os.path.join(d, "layers", n + ".json"))); assert rep["act"] == "look" and [len(p["feat"]) for p in rep["eye"]["people"]] == [5, 5], rep["why"]      # two eyes, two brows and a mouth of each, found by their ink
    a, b, c = _stills(d, n, "one", 0.0, 1.6, 2.6); own = cv2.resize(cv2.resize(picture(), (240, 136), interpolation=cv2.INTER_AREA), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32)
    assert np.abs(cv2.GaussianBlur(a, (0, 0), 4) - cv2.GaussianBlur(own, (0, 0), 4)).mean() < 2.5      # the first picture is the painting
    face = lambda im: im[60:156, 142:238]; assert np.abs(face(b) - face(a)).mean() > 4      # the one who acts has another face now
    assert np.abs(b[60:156, 402:498] - a[60:156, 402:498]).mean() > .8      # the other one answers
    again = _stills(d, n, "two", 0.0, 1.6, 2.6); assert all(np.array_equal(x, y) for x, y in zip((a, b, c), again))      # the same scene and seed: the same pictures


def _again(d, n, m, words, e):
    """The same picture under another name, with other words and another answer of the eye: what the cutting says of it."""
    for x in (".png", ".json"): open(os.path.join(d, m + x), "wb").write(open(os.path.join(d, n + x), "rb").read())
    w = json.load(open(os.path.join(d, m + ".json"))); w["words"] = words; json.dump(w, open(os.path.join(d, m + ".json"), "w")); json.dump(e, open(os.path.join(d, m + ".eye.json"), "w")); _run(d, "cut.py", d, m); return json.load(open(os.path.join(d, "layers", m + ".json")))


def test_a_solid_thing_glides_as_one_whole_and_leaves_clean_ground(room):
    d, n = room; e = eye("glide", (700, 620)); e["deed"].update(who=None, thing={"box": [598, 588, 682, 652], "on": "ground", "rolls": False, "size": 1}); rep = _again(d, n, "own_glide", "The box slides slowly over the grass.", e); assert rep["act"] == "glide", rep["why"]
    a, b = _stills(d, "own_glide", "glide", 0.0, 2.9)[:2]; box = lambda im: im[300:322, :, 2] - im[300:322, :, 1]; at = lambda im: float(np.average(np.arange(250, 385), weights=np.maximum(box(im).mean(0)[250:385], 0))); assert at(b) - at(a) > 18      # it went; and the grass where it stood is grass
    gone = b[298:320, 300:312].reshape(-1, 3).mean(0); grass = b[298:320, 270:290].reshape(-1, 3).mean(0); assert np.abs(gone - grass).max() < 22
    e["deed"]["to"] = [900, 620]; OM._engine(); import find; assert find.check(json.loads(json.dumps(e)), "The box slides.") == ("", "somebody stands in the way of the thing that should glide")


def test_the_view_in_a_round_glass_slides_and_the_glass_stays(room):
    d, n = room; im = picture(); y, x = np.mgrid[0:720, 0:1280]; r = np.hypot(x - 640, y - 360); im[r > 330] = (24, 20, 22); im[(r > 322) & (r <= 338)] = (90, 96, 110); im[358:362, 318:962] = (20, 20, 24); im[38:682, 638:642] = (20, 20, 24); m = "own_aim"; cv2.imwrite(os.path.join(d, m + ".png"), im)
    e = {**eye("aim", (745, 300)), "people": []}; e["deed"].update(who=None, thing={"box": [318, 38, 962, 682]}); json.dump(e, open(os.path.join(d, m + ".eye.json"), "w")); json.dump({"name": m, "words": "The aim in the glass slides slowly to the other one.", "seconds": 4.0, "seed": 3}, open(os.path.join(d, m + ".json"), "w")); _run(d, "cut.py", d, m)
    a, b = _stills(d, m, "aim", 0.0, 3.6)[:2]; own = cv2.resize(cv2.resize(im, (240, 136), interpolation=cv2.INTER_AREA), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32); assert np.abs(cv2.GaussianBlur(a, (0, 0), 4) - cv2.GaussianBlur(own, (0, 0), 4)).mean() < 3
    Y, X = np.mgrid[0:360, 0:640]; q = np.hypot(X - 320, Y - 180); assert np.abs(b - a)[q > 172].mean() < 1 < 8 < np.abs(b - a)[q < 150].mean()      # the glass stands, the view in it went
    dark = lambda v: v[100:140, 312:329].mean((0, 2)); mid = lambda v: float(np.average(np.arange(17), weights=np.maximum(0, (dark(v).max() + dark(v).min()) / 2 - dark(v)))); assert abs(mid(a) - mid(b)) < 1 and dark(b).min() < dark(b).max() - 20      # and so do its lines


def _turned(im, x, far):
    """The face drawn anew, half turned away: one eye in the middle, the other one at far, grown together with a slanting brow."""
    cv2.circle(im, (x, 215), 84, SKIN, -1, cv2.LINE_AA)
    for c, s in ((x + 4, -1), (x + far, 1)): cv2.ellipse(im, (c, 212), (8, 16), 0, 0, 360, LINE, -1, cv2.LINE_AA); cv2.line(im, (c - 4 * s, 196), (c + 9 * s, 176), LINE, 8, cv2.LINE_AA)
    cv2.line(im, (x + 24, 262), (x + 44, 262), LINE, 6, cv2.LINE_AA)


def test_a_scene_in_which_no_face_can_be_moved_whole_is_refused_by_the_program(room):
    """1 Jan 2027: of a face turned away the far eye was taken in two pieces and slid off the face. Such a face stays as it is painted, and a scene without one face that can change is not ours."""
    d, n = room; im = picture(); e = eye()
    for p, x in zip(e["people"], (380, 900)): _turned(im, x, 75); p.update(eyes=[[x - 4, 196, x + 12, 228], [x + 67, 196, x + 83, 228]], brows=[[x - 9, 172, x + 12, 200], [x + 67, 172, x + 88, 200]], mouth=[x + 21, 259, x + 47, 265])
    OM._engine(); import find; at = lambda im_, p: [f["kind"] for f in find.features(im_, {**p, "size": 92.0}, 1.0)]; assert at(im, e["people"][0]) in ([], ["mouth"]) and at(picture(), _seen(380, 1)).count("eye") == 2
    m = "own_face"; assert _again(d, n, m, "One of them looks at the other, amazed.", eye())["act"] == "look"; json.dump(e, open(os.path.join(d, m + ".eye.json"), "w"))      # with its whole faces the same scene is ours
    cv2.imwrite(os.path.join(d, m + ".png"), im); _run(d, "cut.py", d, m); rep = json.load(open(os.path.join(d, "layers", m + ".json"))); assert rep["act"] == "" and "no face" in rep["why"]


def test_acting_in_name_only_is_refused_and_every_report_says_how_far_they_acted(room):
    """1 Jan 2027: a clip in which only the camera, a blink or the breath moves is no acting: it goes to the next maker."""
    d, n = room; _run(d, "auto.py", d, n, os.path.join(d, "act.mp4")); rep = json.load(open(os.path.join(d, "act.report.json"))); a = next(q for q in rep["acted"] if q["does"]); assert not rep["refused"] and a["face"] > .15 and a["turn"] > .1 and os.path.getsize(os.path.join(d, "act.mp4")) > 1000
    e = eye("still")
    for p in e["people"]: p.update(brows=[], mouth=None, feels="calm", becomes="calm")      # eyes alone: they look about and blink, and no face changes
    rep = _again(d, n, "own_dull", "The wind is quiet.", e); assert rep["act"] == "still", rep["why"]
    _run(d, "auto.py", d, "own_dull", os.path.join(d, "dull.mp4")); rep = json.load(open(os.path.join(d, "dull.report.json"))); assert "nobody would act" in rep["refused"] and not rep["movement"] and not os.path.exists(os.path.join(d, "dull.mp4")), rep["acted"]


def test_a_body_that_cannot_do_the_deed_says_it_with_the_head_and_is_not_folded(room):
    """1 Jan 2027: one who kneels with both hands on the ground cannot rise: the head goes up, the face opens. And every body does the largest deed it bears (Person.fit)."""
    d, n = room; e = eye("rise", (380, 60)); p = e["people"][0]; p["low"] = "kneels"
    for a in p["arms"]: a.update(free=False, holds="the ground")
    rep = _again(d, n, "own_kneel", "One of them slowly rises.", e); assert rep["act"] == "rise", rep["why"]
    _run(d, "auto.py", d, "own_kneel", os.path.join(d, "kneel.mp4")); rep = json.load(open(os.path.join(d, "kneel.report.json"))); b = rep["bears"][0]; a = next(q for q in rep["acted"] if q["does"])
    assert b["head_says_it"] and not rep["refused"] and a["face"] >= .05 and max(t["stretch"] for t in rep["tries"]) < .05 and os.path.getsize(os.path.join(d, "kneel.mp4")) > 1000, json.dumps([rep["refused"], rep["bears"], rep["acted"], rep["tries"]])


def test_a_joint_outside_the_outline_is_a_no(room):
    d, n = room; m = "own_bad"; e = eye("raise_hand", (300, 200), 0); e["people"][0]["arms"][0].update(elbow=[268, 560], hand=[262, 640], wrist=[264, 610])
    rep = _again(d, n, m, "One of them raises a hand.", e); assert rep["act"] == "" and "arm" in rep["why"]


def test_only_a_deed_that_knocks_has_a_second_for_a_thud():
    _a, F = OM._engine(); assert F.blow("lower_hand", "He slams his palm on the table.") and not any(F.blow(k, w) for k, w in (("lower_hand", "He lowers his hand."), ("draw_close", "She draws them closer."), ("look", "He looks up as the door slams."), ("sink", "He sinks down softly.")))


def test_every_piece_begins_and_ends_with_its_own_picture():
    OM._engine(); import clock
    for a, b in ((0, 2.48), (2.48, 5.3), (5.3, 9.17), (1 / 3, 2 / 3)):
        i, j = clock.span(a, b); assert i / 24 >= a - 1e-6 and (j - 1) / 24 < b - 1e-9


# ------------------------------------------------------------------ what it takes and what it refuses
def _job(words, **k): return {"key": "k", "first": "", "w": 1280, "h": 720, "secs": 4.0, "words": words, **k}


def test_any_doubt_is_a_no(setting):
    setting("OWN_MOVE_ON", "TRUE"); yes = {"A woman laughs.": "laugh", "He nods.": "nod", "She shouts to the far shore.": "talk", "The boy raises his hand.": "raise_hand", "He stares at the light, amazed.": "look", "The boat drifts over the lake.": "glide", "His glass slides to the far window.": "aim", "Her mouth falls open, huge eyes on the light.": "still", "He watches as the breath climbs, like a runner who falls behind.": "look", "The men fall silent and stare.": "look", "She trembles and holds on.": "hold"}
    for w, k in yes.items(): assert OM.can(_job(w)) == k, w
    for w in ("He throws the stone.", "She falls.", "He runs to the door.", "He hugs her.", "They wrestle.", "She grabs the rope.", "He turns around and walks away.", "He hits the wall.", ""): assert OM.can(_job(w)) == "", w
    assert OM.can(_job("She laughs.", secs=1.5)) == OM.can(_job("She laughs.", secs=11)) == OM.can(_job("She laughs.", w=720, h=1280)) == ""
    assert OM.can(_job("She laughs.", seen={"deed": "She jumps down", "people": [{}]})) == ""      # what was seen in the finished painting goes before the order's words
    assert OM.can(_job("He looks up.", eye=eye())) == "look"
    for change in (lambda e: e["people"][0].update(touches=["the other"]), lambda e: e.update(crowd=[0, 0, 1280, 600]), lambda e: e["deed"].update(kind="none"), lambda e: e["people"][0].update(eyes=[])):
        e = eye(); change(e); assert OM.can(_job("He looks up.", eye=e)) == ""


# ------------------------------------------------------------------ the switch
def test_the_switch_ships_shut_and_shut_nothing_is_asked(setting, monkeypatch, tmp_path):
    assert core.DEFAULTS["OWN_MOVE_ON"][0] == "FALSE"; setting("OWN_MOVE_ON", "FALSE"); setting("MOVERS", "own,modal"); monkeypatch.setattr(SF, "_rows", lambda p: 1 / 0)
    assert MV._own() is None and not MV.own_stands() and OM.can(_job("She laughs.")) == "" and OM.make([_job("She laughs.")], {"id": "F"}, str(tmp_path)) == {}
    setting("OWN_MOVE_ON", "TRUE"); assert MV._own() is OM and MV.own_stands()


# ------------------------------------------------------------------ the film's side and the machines'
@pytest.fixture
def store(monkeypatch, tmp_path, setting):
    """The film's store as a dict, the machines as a call: what one side keeps, the other one finds."""
    kept = {}; setting("OWN_MOVE_ON", "TRUE"); setting("OWN_MOVE_WAIT_MIN", "1")
    def put(p, what, wd, names, note=None): kept[what] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, json.dumps(note or {}))
    def back(p, wd, only=""):
        if only not in kept: return {}
        for n, b in kept[only][0].items(): f = os.path.join(wd, n); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "wb").write(b)
        return {only: json.loads(kept[only][1])}
    monkeypatch.setattr(SF, "_store", put); monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": v[1], "short_id": k} for k, v in kept.items()}); monkeypatch.setattr(OM, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(__import__("whatifs.stagejob", fromlist=["x"]), "_film", lambda film, now: ({"id": film}, "")); return kept


def _jobs(tmp_path, n):
    out = []
    for k in range(n): f = str(tmp_path / f"p{k}.png"); im = picture(); im[:4, :9 * (k + 1)] = 0; cv2.imwrite(f, im); out.append({**_job("She laughs."), "key": f"s{k}", "first": f})
    return out


def _eyes(one, asked=None):
    """The eye as the film asks it: several paintings in one question, an answer for each; asked = where every painting is noted."""
    def ask(system, prompt, images, ep):
        assert f"These are {len(images)} finished paintings" in prompt and len(images) <= OM.SHEET
        out = []
        for k in range(len(images)):
            if asked is not None: asked.append(1)
            e = one()
            if e is not None: out.append({"picture": k + 1, **e})
        return {"pictures": out}
    return ask


def _draws(log_, die=()):
    def draw(d, names, w):
        for n in names:
            if n in die: raise RuntimeError("the machine died")
            log_.append(n); open(os.path.join(d, n + ".mp4"), "wb").write(b"clip " + n.encode()); yield n, {"movement": "laugh", "draw_s": 1, "lands": 1.1}
    return draw


def test_the_scenes_go_out_come_home_and_are_never_asked_or_drawn_twice(store, tmp_path):
    jobs = _jobs(tmp_path, 6); asked, drew = [], []; p = {"id": "F"}; wd = str(tmp_path / "film"); ask = _eyes(lambda: eye("laugh"), asked)
    go = lambda: [OM.part("F", k, _draws(drew)) for k in range(OM.MACHINES)] or True
    got = OM.make(jobs, p, wd, ask, go, sleep=lambda s: None); assert sorted(got) == [f"s{k}" for k in range(6)] and all(os.path.isfile(v[0]) for v in got.values()) and len(asked) == 6 == len(set(drew)) == len(drew)
    assert OM.lands(p) == {f"s{k}": 1.1 for k in range(6)} and OM.lands({}) == {}      # for the step that lays the sound
    assert OM.make(jobs, p, str(tmp_path / "later"), ask, lambda: 1 / 0, sleep=lambda s: None).keys() == got.keys() and len(asked) == 6 == len(drew)      # a later visit finds them


def test_a_part_that_was_killed_draws_only_what_is_missing(store, tmp_path):
    jobs = _jobs(tmp_path, 9); drew = []; p = {"id": "F"}; wd = str(tmp_path / "film"); ask = _eyes(lambda: eye("laugh")); t = iter(range(0, 10 ** 6, 50)); asked = []
    mine = []
    def go(): mine.extend(OM.shares([n for n in json.loads(store["own_ask"][1])["names"]], 0)); assert OM.part("F", 0, _draws(drew, die=mine[1:]))["ok"] is False; return True
    got = OM.make(jobs, p, wd, ask, go, sleep=lambda s: None, clock=lambda: next(t)); assert len(got) == 1 and len(mine) == 3 and drew == mine[:1]      # what is home is used, the rest goes to the next maker
    got = OM.make(jobs, p, str(tmp_path / "later"), _eyes(lambda: eye("laugh"), asked), lambda: [OM.part("F", k, _draws(drew)) for k in range(4)] or True, sleep=lambda s: None, clock=lambda: next(t))
    assert len(got) == 9 and sorted(drew) == sorted(set(drew)) and len(drew) == 9 and not asked      # nothing twice: no drawing, and no question


def test_a_refused_scene_says_why_and_is_not_asked_again(store, tmp_path, capsys):
    jobs = _jobs(tmp_path, 2); asked = []; ask = _eyes(lambda: eye("none") if len(asked) == 1 else eye("laugh"), asked); drew = []
    def draw(d, names, w):
        for n in names: drew.append(n); yield n, {"movement": "", "refused": "the moved picture does not stay as beautiful as the painting"}
    go = lambda: [OM.part("F", k, draw) for k in range(4)] or True
    assert OM.make(jobs, {"id": "F"}, str(tmp_path / "a"), ask, go, sleep=lambda s: None) == {} and len(drew) == 1 and "2 refused" in capsys.readouterr().out
    assert OM.make(jobs[1:], {"id": "F"}, str(tmp_path / "b"), ask, go, sleep=lambda s: None) == {} and len(asked) == 2 and len(drew) == 1


def test_machines_that_do_not_start_and_an_eye_that_is_blind_cost_the_film_nothing(store, tmp_path):
    jobs = _jobs(tmp_path, 2); assert OM.make(jobs, {"id": "F"}, str(tmp_path / "a"), _eyes(lambda: eye("laugh")), lambda: False, sleep=lambda s: 1 / 0) == {}
    store.clear(); assert OM.make(jobs, {"id": "F"}, str(tmp_path / "b"), lambda *a: None, lambda: 1 / 0) == {} and not store


def test_one_film_asks_for_no_more_than_its_rupees_and_its_number(store, tmp_path, setting, monkeypatch):
    asked = []; jobs = _jobs(tmp_path, 5); setting("OWN_MOVE_ASK_INR", "2"); OM.make(jobs, {"id": "F"}, str(tmp_path / "a"), _eyes(lambda: None, asked), lambda: True); assert len(asked) == 2
    setting("OWN_MOVE_SCENES", "1"); asked.clear(); OM.make(jobs, {"id": "F"}, str(tmp_path / "b"), _eyes(lambda: None, asked), lambda: True); assert len(asked) == 1


# ------------------------------------------------------------------ the phone's upright paintings
def test_an_upright_picture_moves_by_the_same_program(tmp_path):
    im = np.zeros((1280, 720, 3), np.uint8); im[:] = (196, 160, 118); cv2.ellipse(im, (360, 1420), (760, 560), 0, 0, 360, (84, 140, 96), -1, cv2.LINE_AA); big = im.copy(); _person(big[300:1020], 360, (70, 60, 176)); d = str(tmp_path); f = os.path.join(d, "up.png"); cv2.imwrite(f, big)
    p = _seen(360, 1); low = lambda q: [v + 300 * (i % 2) for i, v in enumerate(q)]
    for k in ("box", "head", "mouth", "neck", "hip"): p[k] = low(p[k])
    for k in ("eyes", "brows"): p[k] = [low(q) for q in p[k]]
    for a in p["arms"]: a.update({k: low(a[k]) for k in ("shoulder", "elbow", "wrist", "hand")})
    e = {**eye("look", (600, 400)), "people": [p]}; job = {"key": "a", "first": f, "w": 720, "h": 1280, "secs": 3.0, "words": "He looks at the light, amazed."}; n = OM.name_of(job); assert OM._hand_over(job, n, d).shape[:2] == (1280, 720)
    json.dump(e, open(os.path.join(d, n + ".eye.json"), "w")); open(os.path.join(d, "stand.py"), "w").write(STAND_IN); up = dict(VIEW="720x1280", TEXW="720", SIZE="136x240", OUT="136x240"); _run(d, "cut.py", d, n, **up); rep = json.load(open(os.path.join(d, "layers", n + ".json"))); assert rep["act"] == "look", rep["why"]
    g = os.path.join(d, "s.jpg"); _run(d, "auto.py", d, n, g, "0.0", "1.6", "2.6", **up); v = cv2.imread(g).astype(np.float32); assert v.shape[:2] == (640, 1080); a, b = v[:, :360], v[:, 360:720]; own = cv2.resize(cv2.resize(big, (136, 240), interpolation=cv2.INTER_AREA), (360, 640), interpolation=cv2.INTER_AREA).astype(np.float32)
    assert np.abs(cv2.GaussianBlur(a, (0, 0), 4) - cv2.GaussianBlur(own, (0, 0), 4)).mean() < 2.5 and np.abs(b[205:310, 132:228] - a[205:310, 132:228]).mean() > 3      # it begins as the painting, and the face changes


def test_a_short_moves_for_nothing_only_when_nearly_all_of_it_is_ours(setting, monkeypatch):
    from whatifs import flowplan as FP, paintalive as PA
    monkeypatch.setattr(FP, "words", lambda s, *a, **k: s["says"]); mine, other = {"flow": {"deed": "x"}, "secs": 4.0, "says": "She laughs."}, {"flow": {"deed": "x"}, "secs": 4.0, "says": "She falls."}; setting("OWN_MOVE_ON", "TRUE"); setting("MOVERS", "own,modal")
    monkeypatch.setattr(OM, "UPRIGHT", False); assert PA.free_up("F", [mine] * 7) is False and not MV.takes(MV.OWN, _job("She laughs.", w=480, h=832))      # before the blind look no upright painting is ours
    monkeypatch.setattr(OM, "UPRIGHT", True); assert PA.free_up("F", [mine] * 7) is True is PA.free_up("F", [mine] * 6 + [other]) and PA.free_up("F", [mine] * 5 + [other]) is PA.free_up("F", [mine] * 7 + [None, None]) is PA.free_up("F", []) is PA.free_up("F") is False
    setting("OWN_MOVE_ON", "FALSE"); assert PA.free_up("F", [mine] * 7) is False; setting("OWN_MOVE_ON", "TRUE"); monkeypatch.setattr(FP, "words", lambda *a, **k: 1 / 0); assert PA.free_up("F", [mine]) is False


def test_a_short_without_the_machines_dollars_moves_by_us_alone_and_with_them_our_share_comes_first(tmp_path, monkeypatch, setting):
    from tests.test_flowplan_30dec import _bought
    from whatifs import paintalive as PA
    p, script, wd, buys, jobs, take, look = _bought(tmp_path, monkeypatch, setting, 1e4); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_back", lambda *a, **k: None); pt = script["painted"]; setting("OWN_MOVE_ON", "TRUE"); setting("MOVERS", "own,modal"); monkeypatch.setattr(OM, "UPRIGHT", True)
    ups = [{**json.loads(json.dumps(pt["plans"][k])), "w": 1080, "h": 1920, "at": k} for k in (4, 5, 6)]; got = []
    def make(todo, p_, wd_):
        out = {}
        for j in todo:
            assert j["h"] > j["w"]; got.append(j["key"]); f = os.path.join(wd_, j["key"] + "_own.mp4"); w = cv2.VideoWriter(f, cv2.VideoWriter_fourcc(*"mp4v"), 24, (480, 832)); im = cv2.resize(np.random.default_rng(3).integers(0, 255, (52, 30, 3), np.uint8), (480, 832)); [w.write(np.roll(im, 3 * k, axis=1)) for k in range(120)]; w.release(); out[j["key"]] = [f]
        p_["own_lands"] = {j["key"]: 1.0 for j in todo}; return out
    monkeypatch.setattr(OM, "make", make); go = lambda sp: PA.phone(sp, json.loads(json.dumps(ups)), script, wd, lambda: None, lambda inr: True, take, look, film="FLOWFILM")
    monkeypatch.setattr(PA, "short_usd", lambda *a: 0.0); monkeypatch.setattr(OM, "can", lambda j: "look"); sp = {"ep": "SH1"}; assert go(sp) == 1.0 and len(got) == 3 and not buys and not jobs and len(sp["own_lands"]) == 3      # no dollar, no purchase
    monkeypatch.setattr(OM, "can", lambda j: ""); got.clear(); sp = {"ep": "SH2"}; assert go(sp) == 0.0 and not got and not buys and not jobs and "alive_asked" not in sp      # not ours: it waits, and nothing is marked as asked
    monkeypatch.setattr(PA, "short_usd", lambda *a: 9.0); keys = []; monkeypatch.setattr(OM, "can", lambda j: "look" if j.get("first") and (j["key"] in keys or len(keys) < 1 and not keys.append(j["key"])) else ""); assert go({"ep": "SH3"}) == 1.0 and len(got) == 1 and len(jobs) + len(buys) == 2      # with the dollars: one scene is ours, two are paid


def test_a_machine_finds_a_shorts_scenes_only_where_they_were_handed_over(store, monkeypatch):
    from whatifs import manage as MG
    monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(__import__("whatifs.stagejob", fromlist=["x"]), "_film", lambda film, now: (None, "this film is not in the making"))
    assert OM.part("SH1", 0)["ok"] is False; store["own_ask"] = ({}, json.dumps({"names": []})); assert OM.part("SH1", 0)["ok"] is True; monkeypatch.setattr(MG, "paused", lambda: True); assert OM.part("SH1", 0)["ok"] is False


# ------------------------------------------------------------------ the models' files
def test_the_models_come_from_our_own_store_first_and_a_wrong_sum_is_never_used(monkeypatch, tmp_path):
    from whatifs import publish as PUB, storymask as SM
    good = b"m" * 99; W = [{"name": "own_x.pt", "as": "x.pt", "from": "https://example.invalid/x", "sha256": hashlib.sha256(good).hexdigest()}]; monkeypatch.setattr(OM, "WEIGHTS", W); monkeypatch.setattr(OM, "WORK", str(tmp_path)); there, sent, page = {"own_x.pt": good}, [], []
    monkeypatch.setattr(SM, "_in_store", lambda name: [name] if name in there else []); monkeypatch.setattr(PUB, "drive_download", lambda i, f: open(f, "wb").write(there[i])); monkeypatch.setattr(PUB, "drive_upload", lambda f, n: sent.append(n))
    gone = lambda w, f: 1 / 0; p = os.path.join(OM.weights(gone), "x.pt"); assert open(p, "rb").read() == good and not sent      # the maker's page is away: our own store has it
    os.remove(p); there.clear(); OM.weights(lambda w, f: page.append(1) or open(f, "wb").write(good)); assert sent == ["own_x.pt"] and page == [1]
    os.remove(p); there["own_x.pt"] = b"other"
    with pytest.raises(RuntimeError): OM.weights(lambda w, f: open(f, "wb").write(b"also another"))
    assert not os.path.exists(p)
    assert all(len(w["sha256"]) == 64 for w in OM.__dict__["WEIGHTS"])


# ------------------------------------------------------------------ the workflow
def test_the_machines_hold_no_key_of_a_seller_and_as_many_as_the_shares():
    import yaml
    t = open(os.path.join(ROOT, ".github", "workflows", "ownmove.yml"), encoding="utf-8").read(); j = yaml.safe_load(t)["jobs"]["move"]
    assert j["strategy"]["matrix"]["part"] == list(range(OM.MACHINES)) and j["timeout-minutes"] <= 60 and "schedule" not in t and not any(k in t for k in ("WA_TOKEN", "GH_MERGE_TOKEN", "API_KEY", "MODAL", "GEMINI"))


def test_a_camera_that_goes_in_never_shows_where_the_painting_ends():
    """1 Jan 2027: the far wall came in by half the push and its corners were filled with a mirrored piece."""
    code = '''
import sys, types
try: import numba
except ImportError: n = types.ModuleType("numba"); n.prange = range; n.njit = lambda *a, **k: a[0] if a and callable(a[0]) else (lambda f: f); sys.modules["numba"] = n
sys.path.insert(0, sys.argv[1]); import numpy as np, puppet
S = puppet.Stage(960, 540); W, H = puppet.VW, puppet.VH
for push in (0., .08, .10, .14):
    for z in (1., 1.03, 1.5):
        for x in (0., W / 2, W):
            S.begin(puppet.Cam(x, x / W * H, z, 0, 0, 0, push)); P = S.to(np.float64([(0, 0), (W, H)]), np.zeros(2)); assert P[0].max() < .01 and P[1][0] > 959.99 and P[1][1] > 539.99, (push, z, x, P)
'''
    r = subprocess.run([sys.executable, "-c", code, OM.ENGINE], capture_output=True, text=True); assert not r.returncode, r.stderr[-900:]
