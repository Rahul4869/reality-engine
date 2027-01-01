"""A cover with too many small things is made quieter by our own code (1 Jan 2027), by light and never by blur: every face and every line stays, the shelf chooses between the two; a Short's cover the same way.
Offline: drawn pictures, a fake cutter, a fake look; nothing here is of a real film."""
import os
import cv2, numpy as np, pytest
from PIL import Image
from whatifs import besidehit as BH, clickrules as CK, comicfilm as CF, coverquiet as CQ, loudcover as LC, models as M, scenecut as SC, shorts2 as SH, storymask as MASK

AT = {"hero": [5, 20, 35, 95], "others": [[62, 30, 88, 95]], "faces": [[10, 20, 30, 56], [66, 30, 84, 62]], "thing": None, "word": [40, 4, 70, 26]}


def crowd(path, size=(1280, 720)):
    """A town of small bright and dark things, two people with faces before it, a pole that leaves the hero's hand, a word."""
    W, H = size; rng = np.random.default_rng(4); g = cv2.resize(np.uint8(rng.integers(0, 2, (H // 10, W // 10, 1)) * 190 + 30).repeat(3, 2), (W, H), interpolation=cv2.INTER_NEAREST); g[..., 0] //= 2
    for l, t, r, b in ((5, 20, 35, 95), (62, 30, 88, 95)): cv2.rectangle(g, (l * W // 100, (t + 25) * H // 100), (r * W // 100, b * H // 100), (60, 90, 30), -1)
    for x, y, rad in ((20, 38, 18), (75, 46, 16)):
        c = (x * W // 100, y * H // 100); q = rad * H // 100; cv2.circle(g, c, q, (150, 190, 245), -1); cv2.circle(g, c, q, (0, 0, 0), 5)
        for s in (-1, 1): cv2.circle(g, (c[0] + s * q // 3, c[1]), q // 7, (0, 0, 0), -1)
    cv2.line(g, (int(.33 * W), int(.7 * H)), (int(.60 * W), int(.55 * H)), (20, 200, 240), 16)
    cv2.putText(g, "no.", (int(.42 * W), int(.22 * H)), cv2.FONT_HERSHEY_SIMPLEX, 4, (255, 255, 255), 22); cv2.imwrite(str(path), g, [cv2.IMWRITE_JPEG_QUALITY, 95]); return str(path)


def busy(path):
    with Image.open(path) as im: return CQ.numbers(im)[0]


def town(path): return part(path, [44, 40, 58, 50]).mean()


def part(path, box):
    g = cv2.imread(str(path)).astype(int); H, W = g.shape[:2]; l, t, r, b = box; return g[int(t * H / 100):int(b * H / 100), int(l * W / 100):int(r * W / 100)]


@pytest.fixture
def no_cut(monkeypatch):
    asked = []; monkeypatch.setattr(MASK, "cut", lambda pic, box, out: asked.append(box) or {"file": "", "why": "its edge is a fog"}); return asked


# ------------------------------------------------------------------ 1. the picture
def test_the_light_behind_them_comes_down_and_every_line_every_face_and_the_word_stay(no_cut, tmp_path):
    a = crowd(tmp_path / "a.jpg"); out = CQ.cover(a, CQ.places(AT), str(tmp_path / "q.jpg")); assert out and busy(a) > 21
    for box in ([12, 25, 28, 50], [69, 36, 81, 56], [42, 6, 62, 24]): assert np.abs(part(a, box) - part(out, box)).mean() < 4      # the other one's face as much as the hero's
    town = [44, 40, 58, 50]; x, y = part(a, town), part(out, town); fine = lambda g: np.abs(np.diff(g.mean(2), axis=1)).mean()
    assert y.mean() < .9 * x.mean() and fine(y) > .9 * fine(x)      # darker, and not one line softer


def test_no_box_is_seen_round_a_figure_the_cutter_could_not_take(no_cut, tmp_path, monkeypatch):
    seen = []; real = CQ._lower; monkeypatch.setattr(CQ, "_lower", lambda g, kept: seen.append(np.array(kept, np.float32)) or real(g, kept))
    assert CQ.cover(crowd(tmp_path / "a.jpg"), CQ.places(AT), str(tmp_path / "q.jpg")); k = seen[0]
    assert k[500, 200] == 1 and k[90, 700] == 1 and k[640, 640] < .05      # the figure, the word, the town (a melted edge ends nowhere: 0.02 is left of it there)
    assert np.abs(np.diff(k, axis=1)).max() < .1 and np.abs(np.diff(k, axis=0)).max() < .1      # never a step


def test_a_blurred_ground_is_sent_back(no_cut, tmp_path, monkeypatch):
    def blur(g, kept): return np.where(kept[..., None] > 0, g, cv2.GaussianBlur(g, (0, 0), 7) // 2).astype(np.uint8)
    monkeypatch.setattr(CQ, "_lower", blur); assert CQ.cover(crowd(tmp_path / "a.jpg"), CQ.places(AT), str(tmp_path / "q.jpg")) == ""


def test_where_the_faces_do_not_stand_out_more_or_it_becomes_black_the_cover_stays(no_cut, tmp_path, monkeypatch):
    real = CQ._lower; monkeypatch.setattr(CQ, "_lower", lambda g, kept: g.copy()); assert CQ.cover(crowd(tmp_path / "a.jpg"), CQ.places(AT), str(tmp_path / "q.jpg")) == ""
    monkeypatch.setattr(CQ, "_lower", real); monkeypatch.setattr(CQ, "BLACK", 0.0); monkeypatch.setattr(CQ, "numbers", lambda im: (30.0, 100.0 - np.asarray(im).mean() / 3)); assert CQ.cover(crowd(tmp_path / "a.jpg"), CQ.places(AT), str(tmp_path / "q.jpg")) == ""


def test_a_clean_cut_keeps_only_the_figure_and_the_file_of_the_cut_is_gone(tmp_path, monkeypatch):
    def cut(pic, box, out):
        H, W = 720, 1280; l, t, r, b = box; w, h = int((r - l) * W), int((b - t) * H); a = np.zeros((h, w, 4), np.uint8); a[:, w // 4:3 * w // 4, 3] = 255; cv2.imwrite(out, a); return {"file": out, "why": "", "at": [l, t, r, b]}
    monkeypatch.setattr(MASK, "cut", cut); a = crowd(tmp_path / "a.jpg"); m = CQ._cut(a, (720, 1280, 3), (.5, .2, .9, .9), str(tmp_path / "c.png"))
    assert m[300, 896] == 1 and m[300, 660] == 0 and not os.path.exists(tmp_path / "c.png")
    assert CQ.cover(a, CQ.places(AT), str(tmp_path / "q.jpg"))


@pytest.mark.parametrize("gone", ["hero", "faces", "word"])
def test_where_the_people_or_the_word_are_not_known_the_cover_stays(no_cut, tmp_path, gone):
    at = CQ.places({k: v for k, v in AT.items() if k != gone}); assert CQ.cover(crowd(tmp_path / "a.jpg"), at, str(tmp_path / "q.jpg")) == "" and not (tmp_path / "q.jpg").exists() and not no_cut


def test_a_face_that_went_soft_sends_the_picture_back(no_cut, tmp_path, monkeypatch):
    monkeypatch.setattr(CQ, "_lower", lambda g, kept: np.where(kept[..., None] > 0, cv2.GaussianBlur(g, (0, 0), 3), g // 2).astype(np.uint8)); assert CQ.cover(crowd(tmp_path / "a.jpg"), CQ.places(AT), str(tmp_path / "q.jpg")) == "" and not (tmp_path / "q.jpg").exists()


def test_places_reads_what_it_can():
    got = CQ.places({"hero": [5, 10, 40, 100], "others": [[1, 2], "x", [50, 10, 90, 120]], "faces": "none", "thing": None, "word": [60, 5, 60.5, 30]})
    assert got == {"hero": (.05, .1, .4, 1.0), "others": [(.5, .1, .9, 1.0)]} and CQ.places(None) == {} and CQ.places("no") == {}


# ------------------------------------------------------------------ 2. the two covers of a long film
def made(tmp_path, n, fault="busy", at=True):
    return {"n": n, "fid": "SFQ", "idea": {"moment": f"deed {n}", "thing_giant": f"thing {n}", "word": "no.", "from_line": n}, "path": crowd(tmp_path / f"loud{n}.jpg"), "faults": [(fault, "x")] if fault else [], "facts": {"pull": 9 - n, **({"at": CQ.places(AT)} if at else {})}}


def test_the_look_is_asked_for_the_places_only_where_a_cover_is_crowded(tmp_path, monkeypatch):
    asked = []; monkeypatch.setattr(M, "ask_vision", lambda s, p, images, **k: asked.append(p) or {"covers": [{"n": 1, "at": AT}]})
    c = made(tmp_path, 1, at=False); LC._vision([c], str(tmp_path), {"id": "SFQ"}, "s.jpg", {}); assert '"at"' in asked[-1] and c["facts"]["at"]["others"] == [(.62, .3, .88, .95)]
    c = made(tmp_path, 1, fault="", at=False); LC._vision([c], str(tmp_path), {"id": "SFQ"}, "s.jpg", {}); assert '"at"' not in asked[-1] and "at" not in c["facts"]


@pytest.fixture
def board(no_cut, monkeypatch, setting):
    setting("SHELF_ON", "TRUE"); monkeypatch.setattr(BH, "shelf_others", lambda now=None, kind="", tall=False: [(Image.new("RGB", BH.SHELF_TILE, (120, 120, 120)), "t")] * BH.SHELF_N); monkeypatch.setattr(CF, "_optional", lambda *a, **k: True)
    def eye(likes):
        looked = []
        def look(p, fs, others, ask=None):      # "same": both do as well
            quiet = ["quiet" in os.path.basename(f) for f in fs]; looked.append(["quiet" if q else "plain" for q in quiet]); return [{"place": 0 if q == (likes == "quiet") else None if likes != "same" else 1, "happens": "x", "strong": "x", "shocked": "x"} for q in quiet]
        monkeypatch.setattr(BH, "shelf_look", look); return looked
    return eye


def test_the_quieter_one_goes_up_where_it_does_better_and_the_plain_one_is_kept(board, tmp_path):
    looked = board("quiet"); cv = LC.pick([made(tmp_path, 1), made(tmp_path, 2, fault="")], str(tmp_path), "SFQ"); assert (tmp_path / "quiet_1_no.jpg").exists() and not list(tmp_path.glob("quiet_2*"))      # the file says which word stands on it
    was = open(cv[0], "rb").read(); LC.shelved({"id": "SFQ"}, {}, str(tmp_path), cv)
    assert looked == [["plain", "plain", "quiet"]] and town(cv[0]) < .9 * town(tmp_path / "plain_1_no.jpg") and (tmp_path / "plain_1_no.jpg").read_bytes() == was and CK.row("SFQ")["shelf"]["quiet"] == {"1": "quiet"}
    assert [os.path.basename(f) for f in CF._third(str(tmp_path))] == ["plain_1_no.jpg"]      # stored beside the two


@pytest.mark.parametrize("likes", ["plain", "same"])
def test_the_plain_one_stays_unless_the_other_does_better_and_where_there_is_no_shelf(board, tmp_path, monkeypatch, likes):
    board(likes); cv = LC.pick([made(tmp_path, 1), made(tmp_path, 2, fault="")], str(tmp_path), "SFQ"); was = busy(cv[0]); LC.shelved({"id": "SFQ"}, {}, str(tmp_path), cv)
    assert busy(cv[0]) == was and CK.row("SFQ")["shelf"]["quiet"] == {"1": "plain"} and (tmp_path / "quiet_1_no.jpg").exists()
    monkeypatch.setattr(BH, "shelf_others", lambda now=None, kind="", tall=False: []); LC.shelved({"id": "SFQ"}, {}, str(tmp_path), cv); assert busy(cv[0]) == was


def test_an_older_quiet_one_never_stands_beside_a_new_cover(no_cut, tmp_path):
    (tmp_path / "quiet_1_no.jpg").write_bytes(b"old"); LC.pick([made(tmp_path, 1, fault="")], str(tmp_path), "SFQ"); assert not (tmp_path / "quiet_1_no.jpg").exists() and (tmp_path / "quiet_1_no_before.jpg").exists() and LC.beside(str(tmp_path)) == []


# ------------------------------------------------------------------ 3. a Short's cover
@pytest.mark.parametrize("road", ["scene", "story"])
def test_a_shorts_cover_is_made_quieter_before_its_words(road, tmp_path, monkeypatch):
    def cut(pic, box, out): a = np.zeros((1400, 400, 4), np.uint8); a[..., 3] = 255; cv2.imwrite(out, a); return {"file": out, "why": "", "at": [.05, .2, .42, .93]}
    from whatifs import headseen as HS
    monkeypatch.setattr(HS, "heads", lambda g: [(.20, .38, .09, True)]); monkeypatch.setattr(MASK, "cut", cut); f = crowd(tmp_path / "f.png", (1080, 1920)); before = open(f, "rb").read(); plain = busy(f)
    door = (lambda p: SC.cover(p, "What If You Said No", str(tmp_path / "c.jpg"))) if road == "scene" else (lambda p: SH.cover(p, "", str(tmp_path / "c.jpg")))
    door(f); got = part(tmp_path / "c.jpg", [90, 34, 99, 60]).mean(); monkeypatch.setattr(CQ, "frame", lambda p, most: p); door(f)
    assert plain > 21 and got < .95 * part(tmp_path / "c.jpg", [90, 34, 99, 60]).mean() and open(f, "rb").read() == before      # the film's own frame is not touched


def test_a_calm_frame_or_no_clean_cut_leaves_a_shorts_cover_as_it_is(no_cut, tmp_path):
    Image.new("RGB", (1080, 1920), (90, 120, 160)).save(tmp_path / "calm.png"); assert CQ.frame(str(tmp_path / "calm.png"), 21.0) == str(tmp_path / "calm.png") and not no_cut
    f = crowd(tmp_path / "f.png", (1080, 1920)); assert CQ.frame(f, 21.0) == f and len(no_cut) == 1


def test_a_face_the_cutter_missed_is_kept_sharp_in_a_short_too(tmp_path, monkeypatch):
    from whatifs import headseen as HS
    def cut(pic, box, out): a = np.zeros((1400, 400, 4), np.uint8); a[..., 3] = 255; cv2.imwrite(out, a); return {"file": out, "why": "", "at": [.02, .2, .39, .93]}
    monkeypatch.setattr(MASK, "cut", cut); monkeypatch.setattr(HS, "heads", lambda g: [(.20, .38, .09, True), (.75, .46, .05, True)]); f = crowd(tmp_path / "f.png", (1080, 1920)); q = CQ.frame(f, 21.0)
    assert q != f and np.abs(part(f, [70, 43, 80, 49]) - part(q, [70, 43, 80, 49])).mean() < 4
