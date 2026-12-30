"""A painted head without a measured mouth is refused at the hand-in (28 Dec 2026): tools/art_in.py
takes head_<person>_<view>_<feeling>.png beside its heads_<person>_<view>.json list (whatifs/skins.py);
a face whose own mouth box in that list is missing, the template default, outside its face, over a
third of its face, or standing on bare skin (no painted mouth inside it, measured by the picture
itself) is refused with its file named, and the others go in. Faces the pipeline buys itself
(whatifs/paintbuy.py, its measured points) are used without a speaking mouth when the same check
fails. Faces painted by PIL, no net, no key, no model."""
import io, json, os, shutil
import pytest
from PIL import Image, ImageDraw
from tools import art_in as AI
from whatifs import paintbuy as PB, skins as SK

SKIN, INK, MOUTH_COL, HAIR, COAT = (240, 200, 160), (50, 30, 25), (130, 25, 30), (70, 45, 30), (180, 40, 40)
GREEN = (0, 255, 0)
DEFAULT = (0.36, 0.58, 0.64, 0.75)          # the template box an unmeasured list carries for every face
RIGHT = (0.42, 0.62, 0.58, 0.72)            # a measured box round the mouth painted below
CHEEK = (0.18, 0.48, 0.30, 0.56)            # bare skin on the left cheek, inside the face, no mouth there
EYES = [0.32, 0.34, 0.68, 0.44]


def _face_png(mouth=RIGHT, size=200):
    """A painted head: hair, two eyes and a dark mouth at `mouth` (shares of the picture), on skin."""
    im = Image.new("RGB", (size, size), SKIN); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, size, int(size * 0.22)], fill=HAIR)
    for cx in (0.37, 0.63):
        d.rectangle([int(size * (cx - 0.05)), int(size * 0.34), int(size * (cx + 0.05)), int(size * 0.40)], fill=INK)
    x0, y0, x1, y1 = (int(size * v) for v in mouth)
    d.rectangle([x0, y0, x1, y1], fill=MOUTH_COL)
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def _entry(mouth=RIGHT, **extra):
    e = {"eyes": list(EYES), "chin": 0.86, "neck": [0.5, 0.92], "mouth": list(mouth)}
    e.update(extra); return e


def _hand_in(capsys, assets):
    """assets: [(name, bytes)] handed in through art_in.main with faked release/download/store."""
    store, got = {}, []
    metas = [{"name": n, "url": f"u{i}", "size": len(data)} for i, (n, data) in enumerate(assets)]
    by_url = {m["url"]: data for m, (_n, data) in zip(metas, assets)}
    def put(name, blob):
        was = name in store; store[name] = blob; return was
    assert AI.main([], fetch_release=lambda repo, tok: metas,
                   download=lambda m: by_url[m["url"]], put=put) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1, out
    return store, out


LIST = "heads_hero_front.json"
SLY = "head_hero_front_sly.png"
JOY = "head_hero_front_joy.png"


def _list_bytes(**feelings):
    return json.dumps({f: _entry(m) for f, m in feelings.items()}).encode()


# ------------------------------------------------------------------ the hand-in
def test_the_template_default_box_is_named_in_the_skins():
    assert tuple(SK.MOUTH_DEFAULT) == DEFAULT


def test_a_head_with_its_measured_mouth_box_goes_in(capsys):
    store, out = _hand_in(capsys, [(LIST, _list_bytes(sly=RIGHT)), (SLY, _face_png())])
    assert set(store) == {LIST, SLY} and out.startswith("2 new, 0 replaced, 0 refused"), out


def test_a_head_whose_mouth_box_is_the_default_is_refused(capsys):
    store, out = _hand_in(capsys, [(LIST, _list_bytes(sly=DEFAULT)), (SLY, _face_png())])
    assert set(store) == {LIST} and SLY not in store, out
    assert f"{SLY}:" in out and "mouth" in out and "default" in out, out


def test_a_head_whose_mouth_box_stands_on_bare_cheek_is_refused(capsys):
    store, out = _hand_in(capsys, [(LIST, _list_bytes(sly=CHEEK)), (SLY, _face_png())])
    assert SLY not in store and f"{SLY}:" in out and "mouth" in out, out


def test_a_head_with_no_mouth_box_in_its_list_is_refused(capsys):
    lst = json.dumps({"sly": {"eyes": list(EYES), "chin": 0.86}}).encode()
    store, out = _hand_in(capsys, [(LIST, lst), (SLY, _face_png())])
    assert SLY not in store and f"{SLY}:" in out and "mouth" in out, out


def test_a_head_handled_in_without_its_list_at_all_is_refused(capsys):
    store, out = _hand_in(capsys, [(SLY, _face_png())])
    assert store == {} and f"{SLY}:" in out and "mouth" in out, out


def test_a_mouth_box_outside_the_face_is_refused(capsys):
    outside = (0.80, 0.60, 0.92, 0.70)                    # painted there, but outside the face the list names
    lst = json.dumps({"sly": _entry(outside, face=[0.25, 0.15, 0.75, 0.85])}).encode()
    store, out = _hand_in(capsys, [(LIST, lst), (SLY, _face_png(mouth=outside))])
    assert SLY not in store and f"{SLY}:" in out and "mouth" in out and "outside" in out, out


def test_a_mouth_box_over_a_third_of_the_face_is_refused(capsys):
    big = (0.35, 0.30, 0.65, 0.75)                        # over a third of the named face, mouth painted inside it
    lst = json.dumps({"sly": _entry(big, face=[0.30, 0.20, 0.70, 0.90])}).encode()
    store, out = _hand_in(capsys, [(LIST, lst), (SLY, _face_png(mouth=RIGHT))])
    assert SLY not in store and f"{SLY}:" in out and "mouth" in out and "third" in out, out


def test_two_faces_one_good_one_bad_only_the_good_goes_in(capsys):
    store, out = _hand_in(capsys, [(LIST, _list_bytes(sly=RIGHT, joy=CHEEK)),
                                   (SLY, _face_png()), (JOY, _face_png())])
    assert SLY in store and JOY not in store and LIST in store, out
    assert out.startswith("2 new, 0 replaced, 1 refused: "), out
    assert f"{JOY}:" in out and "mouth" in out, out


def test_the_switch_off_takes_a_bad_head_as_before(capsys, setting):
    setting("ART_MOUTH_ON", "FALSE")
    store, out = _hand_in(capsys, [(LIST, _list_bytes(sly=CHEEK)), (SLY, _face_png())])
    assert SLY in store, out


# ------------------------------------------------------------------ bought faces (paintbuy)
def _field_png(tmp_path, mouth=(0.44, 0.62, 0.56, 0.70)):
    """One field (400x225): a head and shoulders on green ground, a mouth painted at `mouth` shares."""
    im = Image.new("RGB", (400, 225), GREEN); d = ImageDraw.Draw(im)
    d.rectangle([140, 25, 260, 165], fill=SKIN, outline=INK, width=3)
    d.rectangle([110, 155, 290, 210], fill=COAT, outline=INK, width=3)
    for cx in (180, 220):
        d.rectangle([cx - 8, 80, cx + 8, 92], fill=INK)
    x0, y0, x1, y1 = (round(400 * mouth[0]), round(225 * mouth[1]), round(400 * mouth[2]), round(225 * mouth[3]))
    d.rectangle([x0, y0, x1, y1], fill=MOUTH_COL)
    p = str(tmp_path / "field.png"); im.save(p); return p


def _points_look(mouth):
    def look(system, prompt, images, episode=None, **kw):
        return {"eyes": {"left": {"upper": [0.45, 0.38], "lower": [0.45, 0.42]},
                         "right": {"upper": [0.55, 0.38], "lower": [0.55, 0.42]}},
                "mouth": mouth, "chest": [0.5, 0.85]}
    return look


RIGHT_PB = {"x0": 0.44, "y0": 0.62, "x1": 0.56, "y1": 0.70}
CHEEK_PB = {"x0": 0.375, "y0": 0.42, "x1": 0.44, "y1": 0.50}        # skin only, left of the painted mouth


def test_a_bought_face_with_a_measured_mouth_speaks(tmp_path):
    got = PB.points(_field_png(tmp_path), kind="faces", ground="green",
                    look=_points_look(RIGHT_PB), episode="SCM1")
    assert got.get("mouth") == RIGHT_PB, got


def test_a_bought_face_whose_box_is_on_bare_cheek_is_used_but_never_speaks(tmp_path):
    p = _field_png(tmp_path)
    got = PB.points(p, kind="faces", ground="green", look=_points_look(CHEEK_PB), episode="SCM2")
    assert "mouth" not in got and got.get("eyes") and os.path.exists(p), got


def test_a_bought_face_whose_box_is_the_default_never_speaks(tmp_path):
    mouth = {"x0": DEFAULT[0], "y0": DEFAULT[1], "x1": DEFAULT[2], "y1": DEFAULT[3]}
    got = PB.points(_field_png(tmp_path), kind="faces", ground="green",
                    look=_points_look(mouth), episode="SCM3")
    assert "mouth" not in got and got.get("eyes"), got


def test_a_bought_faces_sheet_is_used_without_a_speaking_mouth(tmp_path):
    src = str(tmp_path / "sheet.png")
    im = Image.new("RGB", (800, 450), GREEN); d = ImageDraw.Draw(im)
    for fx, fy in ((0, 0), (400, 0), (0, 225), (400, 225)):
        d.rectangle([fx + 140, fy + 25, fx + 260, fy + 165], fill=SKIN, outline=INK, width=3)
        d.rectangle([fx + 110, fy + 155, fx + 290, fy + 210], fill=COAT, outline=INK, width=3)
        d.rectangle([fx + 176, fy + 140, fx + 224, fy + 157], fill=MOUTH_COL)
    im.save(src)
    sheet = {"id": "faces1", "kind": "faces", "ground": "green",
             "fields": [{"name": n} for n in ("front", "three", "side", "back")],
             "text": "One head and shoulders in four fields on a flat green ground."}
    def buy(kind, text, ep, path, refs=(), **kw):
        shutil.copy(src, path); return path
    def look(system, prompt, images, episode=None, **kw):
        one = {"eyes": {"left": {"upper": [0.45, 0.38], "lower": [0.45, 0.42]},
                        "right": {"upper": [0.55, 0.38], "lower": [0.55, 0.42]}},
               "mouth": CHEEK_PB, "chest": [0.5, 0.85]}
        return {"fields": [dict(one) for _ in images], "same": True}
    rec = PB.sheet_ready("SCM4", sheet, str(tmp_path / "w"), buy=buy, pays=lambda need: True, look=look)
    assert rec["ready"], rec
    assert len(rec["used"]) == 4 and all(os.path.exists(os.path.join(tmp_path, "w", "fields", n)) for n in rec["used"]), rec
    assert rec["points"] and all("mouth" not in p for p in rec["points"]), rec["points"]
