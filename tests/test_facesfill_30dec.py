"""RULES 68 (30 Dec 2026): a close-up that fills its field is taken; after the second painting one bad field never costs the whole paid sheet. No key, no network, no money."""
import numpy as np
import pytest
from whatifs import paintbuy as PB

FACES = {"id": "faces_hero", "kind": "faces", "of": "hero", "layout": "grid", "ground": "green", "look": "a boy", "fields": [{"name": n, "text": n} for n in ("still", "talk", "fear", "joy")]}


def _field(head=(200, 40, 600, 330), low=300, side=False, half=False):
    """One close-up, 800 by 450 on green: a head, and a coat that fills the lower part from side to side."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (800, 450), (0, 255, 0)); d = ImageDraw.Draw(im)
    d.ellipse(head, fill=(210, 160, 120)); d.rectangle((0, low, 799, 449), fill=(120, 70, 40)); d.rectangle((30, 120, 770, 449), fill=(120, 70, 40))
    if side: d.rectangle((0, 0, 799, 449), fill=(210, 160, 120)); d.rectangle((0, 0, 799, 60), fill=(0, 255, 0))
    if half: d.ellipse((-300, 10, 300, 440), fill=(210, 160, 120))
    return np.array(im)


def _sheet(path, fields):
    from PIL import Image
    im = Image.new("RGB", (1600, 900), (0, 255, 0))
    for i, f in enumerate(fields): im.paste(Image.fromarray(f), ((i % 2) * 800, (i // 2) * 450))
    im.save(path); return str(path)


@pytest.fixture(autouse=True)
def _on(monkeypatch): monkeypatch.setattr(PB, "_faces_fill", lambda: True)


def test_a_face_that_fills_its_field_with_a_coat_from_side_to_side_is_taken():
    faults, info = PB._checks(_field(low=290), "fear", "faces", "green")
    assert faults == [] and info["ground_share"] < PB.GROUND_MIN      # this very share refused the whole sheet before


def test_half_a_head_is_still_no_face():
    assert PB._checks(_field(half=True), "fear", "faces", "green")[0]
    assert PB._checks(_field(head=(100, -200, 700, 330)), "fear", "faces", "green")[0]      # cut through at the top
    assert PB._checks(_field(side=True), "fear", "faces", "green")[0]


def test_a_figure_keeps_its_strict_ground(monkeypatch):
    assert PB._checks(_field(low=290), "run", "figure", "green")[0]
    monkeypatch.setattr(PB, "_faces_fill", lambda: False); assert PB._checks(_field(low=290), "fear", "faces", "green")[0]


def _road(monkeypatch, tmp_path, pictures):
    """sheet_ready with a stand-in seller that gives these pictures one after the other, and a look that says yes."""
    bought = []
    def buy_sheet(fid, trial, folder, **k):
        p = str(tmp_path / f"s{len(bought)}.png"); bought.append(p); return _sheet(p, pictures[min(len(bought), len(pictures)) - 1])
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet); monkeypatch.setattr(PB, "_points_sheet", lambda files, sheet, look, ep: ([{} for _ in files], True, None))
    import copy
    sheet = copy.deepcopy(FACES); return PB.sheet_ready("SCF9", sheet, wd=str(tmp_path / "w"), buy=lambda *a, **k: None), sheet, bought


def test_after_the_second_painting_the_good_fields_are_used(monkeypatch, tmp_path):
    good, bad = _field(low=290), _field(half=True)
    got, sheet, bought = _road(monkeypatch, tmp_path, [[good, bad, good, good]])
    assert got["ready"] and len(bought) == 2 and [f["name"] for f in got["fields"]] == ["still", "fear", "joy"] == [f["name"] for f in sheet["fields"]]


def test_with_one_good_field_the_sheet_is_lost_as_before(monkeypatch, tmp_path):
    good, bad = _field(low=290), _field(half=True)
    got, _s, bought = _road(monkeypatch, tmp_path, [[good, bad, bad, bad]])
    assert not got["ready"] and len(bought) == 2


def test_a_good_first_painting_is_never_bought_twice(monkeypatch, tmp_path):
    got, _s, bought = _road(monkeypatch, tmp_path, [[_field(low=290)] * 4]); assert got["ready"] and len(got["fields"]) == 4 and len(bought) == 1


def test_hair_that_leaves_the_field_ends_in_a_drawn_bow(tmp_path):
    """RULES 69: a straight cut through the hair showed in the upright film; now the crown is round and closed by its ink line."""
    from PIL import Image
    a = np.zeros((500, 800, 4), np.uint8); a[0:300, 250:550] = (230, 200, 60, 255); a[200:, 100:700] = (120, 70, 40, 255); p = str(tmp_path / "f.png"); Image.fromarray(a, "RGBA").save(p)
    cols = np.zeros(800, bool); cols[250:550] = True; PB._crown(p, cols); b = np.array(Image.open(p))
    top = lambda x: int(np.flatnonzero(b[:, x, 3] > 128)[0])
    mid, left, right = (np.mean([top(x) for x in r]) for r in (range(370, 430), range(252, 282), range(518, 548)))
    assert mid <= 16 and left - mid >= 8 and right - mid >= 8      # highest in the middle, falling to both sides
    run = [top(x) for x in range(260, 540)]; assert sum(1 for q, r in zip(run, run[1:]) if r > q) >= 20 and sum(1 for q, r in zip(run, run[1:]) if r < q) >= 20      # RULES 70: soft locks, not one smooth line like a cap
    assert max(abs(r - q) for q, r in zip(run, run[1:])) <= 3      # and no square step where two locks meet
    y = top(330); assert b[y + 1, 330, :3].max() < 110 and tuple(b[y + 30, 330, :3]) == (230, 200, 60) and tuple(b[400, 150, :3]) == (120, 70, 40)


def test_one_thin_lock_at_the_top_does_not_cut_the_head_away(tmp_path):
    """RULES 70: a lock a few points wide touches the field's top; the bow over it is as gentle as over a whole crown and stops where the drawing itself begins."""
    from PIL import Image
    a = np.zeros((500, 800, 4), np.uint8); a[0:60, 395:405] = (230, 200, 60, 255); a[60:, 200:600] = (230, 200, 60, 255); p = str(tmp_path / "f.png"); Image.fromarray(a, "RGBA").save(p)
    cols = np.zeros(800, bool); cols[395:405] = True; PB._crown(p, cols); b = np.array(Image.open(p))
    assert (b[110:, 200:600, 3] > 250).all() and (b[100:, 210:590, :3] == (230, 200, 60)).all()


def test_a_close_up_with_a_thing_stands_on_the_lower_edge_of_the_phone(tmp_path):
    """RULES 70: laid into the upper half beside a thing, a bust hung in the air; it stands on the picture's lower edge and the thing is above it, whether it lies still or falls in."""
    from PIL import Image
    from whatifs import paintcut as PC
    bust = np.zeros((500, 760, 4), np.uint8); bust[10:, 180:580] = (200, 150, 110, 255); Image.fromarray(bust, "RGBA").save(tmp_path / "cry.png")
    crate = np.zeros((500, 760, 4), np.uint8); crate[60:440, 100:660] = (90, 90, 100, 255); Image.fromarray(crate, "RGBA").save(tmp_path / "crate.png"); Image.new("RGB", (1600, 900), (40, 60, 90)).save(tmp_path / "yard.png")
    fields = {n: {"pic": str(tmp_path / f"{n}.png")} for n in ("cry", "crate", "yard")}
    for fall in (False, True):
        thing = {"pic": fields["crate"]["pic"], "near": .6, "size": .5, "shift": [0, 0]}
        if fall: thing = {"pic": fields["crate"]["pic"], "near": .6, "path": [[0.0, .5, -.4, .11, 0.0], [.5, .5, .6, .11, 0.0]], "pin": [.5, .5]}
        P0 = {"w": 1080, "h": 1920, "fps": 30, "secs": 1.6, "cam": {"push": [1.0, 1.0]}, "layers": [{"pic": fields["yard"]["pic"], "near": 0, "size": 1.0, "shift": [0, 0]}, thing, {"pic": fields["cry"]["pic"], "near": .8, "size": .4, "shift": [0, 0], "is_face": 1}]}
        shot = {"n": 1, "t0": 0.0, "secs": 1.6, "camera": "push", "layers": [{"place": "yard"}, {"thing": "crate", "path": "fall" if fall else "still", "from": [.5, .3], "to": [.5, .6]}, {"face": "cry"}]}
        P = PC._apart(P0, shot, fields, str(tmp_path), {}); face = next(L for L in P["layers"] if L["pic"] == fields["cry"]["pic"]); f = max(1080 / 760, 1920 / 500) * face["size"]
        mid = 960 + face["shift"][1] * 1080; assert mid + 250 * f >= 1.05 * 1920 and 800 <= mid + (10 - 250) * f <= 960      # its cut edge below the picture, its hair whole
        what = next(L for L in P["layers"] if L["pic"] == fields["crate"]["pic"])
        if fall: e = what["path"][-1]; assert what["path"][0][2] < 0 and e[2] * 1920 + 190 * e[3] * 1920 / 500 <= .46 * 1920 and 560 * e[3] * 1920 / 500 >= 600      # it falls in from above, lands over the face, and is large
        else: g = max(1080 / 760, 1920 / 500) * what["size"]; assert 960 + what["shift"][1] * 1080 + 190 * g <= .46 * 1920


def test_breath_painted_over_the_ground_is_white_again():
    rgba = np.zeros((300, 400, 4), np.uint8); rgba[..., 3] = 255; bgr = np.zeros((300, 400, 3), np.uint8); bgr[:] = (60, 90, 200); bgr[50:120, 200:300] = (132, 251, 145); bgr[150:200, 50:100] = (70, 160, 60)
    rgba[..., :3] = bgr[..., ::-1]; out = PB._breath(rgba.copy(), bgr, "green"); q = out[80, 250]
    assert q[:3].min() > 230 and 100 < q[3] < 180 and (out[175, 75] == rgba[175, 75]).all() and (out[10, 10] == rgba[10, 10]).all()      # a green coat stays green


def test_a_close_up_never_flies_through_the_picture(tmp_path, setting):
    from PIL import Image
    from whatifs import paintplan as PP
    setting("PAINTED_ON", "TRUE"); im = Image.fromarray(np.dstack([_field(low=290), np.where((_field(low=290) == (0, 255, 0)).all(axis=2), 0, 255).astype(np.uint8)]), "RGBA"); f = str(tmp_path / "f.png"); im.save(f)
    place = str(tmp_path / "p.png"); Image.new("RGB", (1600, 900), (40, 60, 90)).save(place); sheets = [dict(FACES), {"id": "p", "kind": "place", "of": "deck", "layout": "grid", "ground": "none", "look": "a deck", "fields": [{"name": "deck", "text": "a deck"}]}]
    files = {"fear": {"pic": f, "eyes": [], "box": [.03, .1, .97, 1.0], "wh": [800, 450]}, "deck": {"pic": place}}
    P = PP.plan({"n": 1, "secs": 2.0, "t0": 0.0, "camera": "push", "layers": [{"place": "deck"}, {"face": "fear", "from": [.5, .6], "to": [.5, .4], "size": .8, "to_size": .3}]}, files, sheets)
    face = [L for L in P["layers"] if L.get("is_face")]; assert len(face) == 1 and "path" not in face[0]
    size, shift = face[0]["size"], face[0]["shift"]; assert .5 + .5 * size + shift[1] * 16 / 9 >= 1.0      # its cut lower edge is below the frame


def test_the_camera_stays_with_a_close_up_that_was_said_to_fall(setting):
    """RULES 71: the close-up stands still and fills the picture, so a camera ordered to follow it comes closer to its eyes; along the old way it ran off the head in the film's second second."""
    from whatifs import paintplan as PP
    setting("PAINTED_ON", "TRUE"); v = {"layers": [{"place": "deck"}, {"face": "fear", "from": [.5, .4], "to": [.5, .7], "size": .95, "to_size": .4, "t0": 0, "t1": 1.1}], "camera": "follow"}
    keys = PP._make_cam(v, "follow", 1.2)["keys"]
    assert all(abs(k[1] - .5) < .02 and .4 <= k[2] <= .5 for k in keys) and keys[0][3] < keys[-1][3] <= 1.25
    v["layers"][1] = {"alive": "boy", "from": [.2, .5], "to": [.7, .5], "size": .4, "t0": 0, "t1": 1.1}; keys = PP._make_cam(v, "follow", 1.2)["keys"]; assert keys[-1][1] - keys[0][1] > .02      # who really crosses the picture is still followed
