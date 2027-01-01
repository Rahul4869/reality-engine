"""K30 point H: false letters the painter wrote are filled from the picture around them by the look that is paid anyway. See docs/CURRENT/SYSTEM.md."""
import base64, os

import cv2, numpy as np, pytest

from whatifs import paintbuy as PB, skins as SK

INK = (200, 240, 250)      # BGR: the pale paint of the false letters; nothing else in these drawings is near it


@pytest.fixture
def painted(setting):
    setting("PAINTED_ON", "TRUE")


@pytest.fixture(autouse=True)
def clean_store():
    from whatifs import publish as PUB
    def wipe():
        for n in os.listdir(PUB._fake_drive()):
            if n.startswith("paint"): os.remove(os.path.join(PUB._fake_drive(), n))
    wipe(); yield; wipe()


def _scene(letters=True, w=1360, h=768):
    """A dusk sea with a dark hull, its paint a soft slope; on the bow a small line of false letters about 120 dots wide."""
    im = np.zeros((h, w, 3), np.uint8)
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    im[...] = np.dstack([150 + 40 * y + 30 * x, 90 + 50 * y + 24 * x, 60 + 40 * y + 20 * x])
    hull = np.zeros((h, w), np.uint8); cv2.fillPoly(hull, [np.array([[150, 330], [1250, 300], [1100, 620], [320, 620]])], 1)
    paint = np.dstack([40 + 30 * y + 10 * x, 30 + 26 * y + 10 * x, 26 + 24 * y + 10 * x]).astype(np.uint8)
    im[hull > 0] = paint[hull > 0]
    if letters: cv2.putText(im, "VARNOLDIA", (380, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.7, INK, 2, cv2.LINE_8)
    return im


def _ink(im):
    return np.abs(im[..., :3].astype(np.int16) - np.array(INK, np.int16)).max(axis=2) < 45


def _box(mask, pad=2):
    """The box a look would name: round the letters, in parts of 1."""
    ys, xs = np.where(mask); h, w = mask.shape
    return [(xs.min() - pad) / w, (ys.min() - pad) / h, (xs.max() + 1 + pad) / w, (ys.max() + 1 + pad) / h]


def _decoded(images):
    return [cv2.imdecode(np.frombuffer(base64.b64decode(data), np.uint8), cv2.IMREAD_COLOR) for _mime, data in images]


def _moment(**kw):
    return dict({"id": "s1", "kind": "place", "moment": True, "flow": "wide", "of": "the sea", "layout": "grid", "ground": "none", "beings": ["Ann"], "text": "paint it",
                 "fields": [{"name": f"m{k}", "text": "a ship"} for k in range(4)]}, **kw)


def _whole(letters):
    return np.vstack([np.hstack([_scene(letters), _scene(False)]), np.hstack([_scene(False), _scene(False)])])


def _run(tmp_path, answer, sheet=None, picture=None):
    """One sheet through sheet_ready with a drawn painter and a drawn look. Returns (record, buys, asks)."""
    buys, asks = [], []
    def buy(kind, text, ep, path, refs=()):
        buys.append(text); cv2.imwrite(path, _whole(True) if picture is None else picture)
    def look(system, prompt, images, episode=None):
        asks.append(prompt); return answer(_decoded(images))
    got = PB.sheet_ready("x", sheet or _moment(), str(tmp_path / "wd"), buy=buy, look=look, pays=lambda need: True)
    return got, buys, asks


def _says(seen):
    return {"ok": True, "fault": "", "faces": [], "wrong": [False] * 4, "letters": [[_box(_ink(p))] if _ink(p).any() else [] for p in seen]}


def test_false_letters_on_a_dark_hull_are_gone_from_what_is_stored(painted, tmp_path):
    got, buys, asks = _run(tmp_path, _says)
    assert got["ready"] and len(buys) == 1 and len(asks) == 1 and '"letters"' in asks[0]
    name = os.path.basename(got["fields"][0]["file"]); elsewhere = str(tmp_path / "other_machine.png")
    assert SK._fetch(name, elsewhere)      # another machine takes it from the Drive by its name
    want, had = _scene(False)[4:-4, 4:-4], _scene(True)[4:-4, 4:-4]
    assert _ink(had).sum() > 300
    ys, xs = np.where(_ink(had)); assert 100 < xs.max() - xs.min() < 150
    for path in (elsewhere, got["fields"][0]["file"]):
        now = cv2.imread(path, cv2.IMREAD_UNCHANGED)[..., :3]
        assert now.shape == want.shape and not _ink(now).any()
        assert np.abs(now.astype(np.int16) - want).max() <= 6      # filled from the hull around it: as if nothing had ever been written
        near = np.zeros(had.shape[:2], bool); near[ys.min() - 20:ys.max() + 21, xs.min() - 20:xs.max() + 21] = True
        assert np.array_equal(now[~near], had[~near])


def test_letters_over_a_face_are_left_alone_and_told(painted, tmp_path, capsys):
    face = _scene(False); cv2.circle(face, (680, 300), 110, (150, 190, 235), -1); cv2.putText(face, "ZOLTAK", (625, 312), cv2.FONT_HERSHEY_SIMPLEX, 1.0, INK, 2, cv2.LINE_8)
    picture = np.vstack([np.hstack([face, _scene(True)]), np.hstack([_scene(False), _scene(False)])])
    got, buys, _asks = _run(tmp_path, lambda seen: dict(_says(seen), faces=[[[676 / 1352, 296 / 760]], [], [], []]), picture=picture)
    out = capsys.readouterr().out
    assert got["ready"] and len(buys) == 1
    assert np.array_equal(cv2.imread(got["fields"][0]["file"])[..., :3], face[4:-4, 4:-4])      # over a face: as painted
    assert not _ink(cv2.imread(got["fields"][1]["file"])).any()      # the other picture's letters go all the same
    assert "over a face" in out and "m0" in out


def _figure(letters_on=("shirt",)):
    """A cut figure: clear round it (with a junk colour under the clear part, as keying leaves it), a face with a mouth, a red shirt."""
    im = np.zeros((800, 400, 4), np.uint8); im[..., :3] = (0, 255, 0)
    cv2.rectangle(im, (100, 280), (300, 700), (40, 40, 190, 255), -1)
    cv2.circle(im, (200, 180), 90, (150, 190, 235, 255), -1)
    if "shirt" in letters_on: cv2.putText(im, "QOR", (105, 380), cv2.FONT_HERSHEY_SIMPLEX, 0.9, INK + (255,), 2, cv2.LINE_8)
    if "mouth" in letters_on: cv2.putText(im, "QOR", (172, 222), cv2.FONT_HERSHEY_SIMPLEX, 0.9, INK + (255,), 2, cv2.LINE_8)
    return im


POINTS = {"eyes": {"left": {"upper": [.42, .19], "lower": [.42, .21]}, "right": {"upper": [.58, .19], "lower": [.58, .21]}},
          "mouth": {"x0": .44, "y0": .25, "x1": .56, "y1": .28}, "chest": [.5, .5], "hair": []}


def test_the_look_that_measures_figures_cleans_their_shirts_too(painted, tmp_path):
    files = [str(tmp_path / f"f{k}.png") for k in range(2)]
    cv2.imwrite(files[0], _figure(("shirt",))); cv2.imwrite(files[1], _figure(("mouth",)))
    asked = []
    def look(system, prompt, images, episode=None):
        asked.append(prompt)
        return {"fields": [POINTS, POINTS], "same": True, "letters": [[_box(_ink(_figure(("shirt",))))], [_box(_ink(_figure(("mouth",))))]]}
    points, same, _called = PB._points_sheet(files, {"kind": "figure", "ground": "green"}, look, "x")
    assert same is True and len(points) == 2 and len(asked) == 1 and '"letters"' in asked[0]
    now, want = cv2.imread(files[0], cv2.IMREAD_UNCHANGED), _figure(())
    assert np.array_equal(now[..., 3], want[..., 3])      # the outline of the figure is not touched
    seen = now[..., 3] > 0
    assert not _ink(now)[seen].any() and np.abs(now[seen].astype(np.int16) - want[seen]).max() <= 6      # nothing of the clear part's junk colour came in
    assert np.array_equal(cv2.imread(files[1], cv2.IMREAD_UNCHANGED), _figure(("mouth",)))


@pytest.mark.parametrize("letters", [None, "none", 7, [], [[[0, 0, 1, 1]]] * 4, [[[.1, .1, .9, .5]], [], [], []], [[["a", "b", "c", "d"], [380, 400, 500, 420], None, [.5, .5], [.6, .6, .5, .5], [float("nan")] * 4]] * 4,
                                     [[[.27, .5, .37, .55]]], {"0": [[.27, .5, .37, .55]]}])
def test_a_look_that_says_nothing_usable_about_letters_changes_nothing(painted, tmp_path, letters):
    answer = {"ok": True, "fault": "", "faces": [], "wrong": [False] * 4}
    if letters is not None: answer["letters"] = letters
    got, buys, _asks = _run(tmp_path, lambda seen: answer)
    assert got["ready"] and len(buys) == 1 and np.array_equal(cv2.imread(got["fields"][0]["file"])[..., :3], _scene(True)[4:-4, 4:-4])


def test_many_boxes_never_paint_over_more_than_a_quarter(tmp_path):
    from whatifs import paintletters as PL
    tiles = [[x / 5, y / 5, (x + 1) / 5, (y + 1) / 5] for x in range(5) for y in range(5)]
    assert sum((b[2] - b[0]) * (b[3] - b[1]) for b in PL.boxes(tiles)) <= .25 + 1e-9
    assert PL.boxes([-.02, .1, .2, .2]) == [(0.0, .1, .2, .2)]      # one box said bare, a hair outside: read and clamped


@pytest.mark.parametrize("ok, wrong", [(False, [False] * 4), (False, [True, False, False, False]), (False, [True] * 4)])
def test_letters_alone_never_refuse_drop_or_repaint_a_picture(painted, tmp_path, ok, wrong):
    got, buys, _asks = _run(tmp_path, lambda seen: dict(_says(seen), ok=ok, fault="false lettering on the bow of the ship", wrong=wrong))
    assert got["ready"] and len(buys) == 1 and len(got["fields"]) == 4 and not _ink(cv2.imread(got["fields"][0]["file"])).any()


def test_a_broken_hand_beside_letters_is_still_painted_again(painted, tmp_path):
    got, buys, _asks = _run(tmp_path, lambda seen: dict(_says(seen), ok=False, fault="letters on the bow and a broken hand", wrong=[False] * 4))
    assert not got["ready"] and len(buys) == 2


def test_a_painting_called_by_another_name_is_kept_and_cleaned(painted, tmp_path, monkeypatch):
    """K83 (1 Jan 2027, his item 1931): a figure painting that is sound but for its name is kept, no second one is bought, and its letters are gone."""
    want = _figure(())
    def cut(path, sheet, out_dir, fid="", last=False):
        os.makedirs(out_dir, exist_ok=True); fields = []
        for k in range(4):
            f = os.path.join(out_dir, f"paint_x_a_f{k}.png"); cv2.imwrite(f, _figure(("shirt",))); fields.append({"name": f"f{k}", "file": f, "ok": True, "faults": []})
        return {"ok": True, "faults": [], "fields": fields, "pic": path, "ground_line": None}
    pic = tmp_path / "sheet.png"; pic.write_bytes(b"x"); bought = []
    monkeypatch.setattr(PB, "buy_sheet", lambda *a, **k: bought.append(1) or (str(pic) if len(bought) == 1 else None))
    monkeypatch.setattr(PB, "cut", cut); monkeypatch.setattr(PB, "_first", lambda *a, **k: str(tmp_path / "first.png")); (tmp_path / "first.png").write_bytes(b"x")
    look = lambda system, prompt, images, episode=None: {"fields": [POINTS] * 4, "same": True, "called": "a tall woman", "letters": [[_box(_ink(_figure(("shirt",))))]] * 4}
    sheet = {"id": "a", "kind": "figure", "of": "a great dragon", "expects": ["green scales"], "layout": "row", "ground": "green", "text": "t", "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}
    got = PB.sheet_ready("x", sheet, str(tmp_path), buy=lambda *a, **k: None, look=look)
    assert got["ready"] and len(bought) == 1
    for f in got["fields"]:
        now = cv2.imread(f["file"], cv2.IMREAD_UNCHANGED); seen = now[..., 3] > 0
        assert not _ink(now)[seen].any() and np.array_equal(now[..., 3], want[..., 3])
    assert not [k for k in sheet if str(k).startswith("_")]      # nothing of this is written into the film's paper


@pytest.mark.parametrize("fault", ["a nonsense name is written on the bow of the ship", "gibberish text on the hull", "wrong lettering on the sign"])
def test_a_fault_that_names_only_writing_costs_no_picture_however_it_is_worded(painted, tmp_path, fault):
    got, buys, _asks = _run(tmp_path, lambda seen: dict(_says(seen), ok=False, fault=fault, wrong=[True, False, False, False]))
    assert got["ready"] and len(buys) == 1 and len(got["fields"]) == 4


@pytest.mark.parametrize("fault", ["writing on the bow where Ann should be", "the letters are there but Ann is not", "a written sign hides the face"])
def test_writing_beside_a_real_fault_is_still_painted_again(painted, tmp_path, fault):
    got, buys, _asks = _run(tmp_path, lambda seen: dict(_says(seen), ok=False, fault=fault, wrong=[True, False, False, False]))      # 2 Jan 2027: a page none of whose pictures is wrong is kept, and what is missing goes to the one mending page
    assert not got["ready"] and len(buys) == 2


def test_one_huge_box_is_ignored(tmp_path):
    from whatifs import paintletters as PL
    assert PL.boxes([[.1, .1, .7, .4], [.2, .8, .35, .85]]) == [(.2, .8, .35, .85)]      # 18 of 100 of the picture is no line of letters


def test_the_sheet_of_the_people_is_clean_for_every_painting_made_after_it(painted, tmp_path):
    """The cast sheet itself goes with every later order (scenes, the Short's upright paintings, the early look's repaints), on another machine too.
    K30 M3: the store knows a sheet by its order, so the record carries that name ("kept"), as the film keeps it."""
    from whatifs import flowplan as FP
    first = _scene(True); first[:, :26] = (250, 250, 250)      # a white frame line, cut away from the field: the field does not begin where its quarter of the sheet begins
    clean = _scene(False); clean[:, :26] = (250, 250, 250)
    picture = np.vstack([np.hstack([first, _scene(False)]), np.hstack([_scene(False), _scene(False)])])
    want = np.vstack([np.hstack([clean, _scene(False)]), np.hstack([_scene(False), _scene(False)])])
    sheet = _moment(id="cast_1", flow="cast", of="the people")
    got, buys, asks = _run(tmp_path, _says, sheet=sheet, picture=picture)
    assert got["ready"] and len(buys) == 1 and len(asks) == 1
    (_c, path), = FP.refs("x", str(tmp_path / "other_machine"), {"beings": ["Ann"]}, [dict(sheet, ready=True, kept=got["kept"])], get=lambda name, dest: os.makedirs(os.path.dirname(dest), exist_ok=True) or SK._fetch(name, dest))
    for now in (cv2.imread(path), cv2.imread(got["sheet_file"])):
        assert not _ink(now).any() and np.abs(now.astype(np.int16) - want).max() <= 6
        near = np.zeros(now.shape[:2], bool); ys, xs = np.where(_ink(picture)); near[ys.min() - 20:ys.max() + 21, xs.min() - 20:xs.max() + 21] = True
        assert np.array_equal(now[~near], picture[~near])
