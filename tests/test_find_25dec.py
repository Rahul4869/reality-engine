"""Row L98 (25 Dec 2026): in a story film the lost orange sock lies hidden once, on one picture the camera moves over, and the channel's own first comment asks for it only when the finished film really shows it. No key, no network, no money."""
import copy, json, os
import cv2, numpy as np, pytest
from whatifs import core, ladder as LAD, shorts2 as SH, storyfind as FIND, storylayer as LAY, storypics as SP, storyshort as ST
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_write import raw

SHOT = 5
def story(**x):
    """raw() with shot SHOT as a picture that the camera moves over, and the sock hidden there."""
    st = ST.read(raw()); s = ST.shots(st)[SHOT - 1]; [s.pop(k, None) for k in ("same", "near", "flip", "layers", "lifted", "reverse", "effect", "light")]; s.update(take="picture", hero=False, seconds=2.0, start="He stands on the wooden floor of the room.", **x); st["find"] = {"shot": SHOT, "where": "floor left", "size": "small"}; return st

@pytest.fixture
def room(tmp_path):
    """A quiet room as a picture: a wall and a floor, a little uneven."""
    y, x = np.mgrid[:1376, :768]; g = np.where(y[..., None] < 850, (150, 175, 190), (70, 100, 140)) + 6 * np.sin(x / 40)[..., None] + np.random.default_rng(1).normal(0, 2, (1376, 768, 1)); p = str(tmp_path / "room.png"); cv2.imwrite(p, np.uint8(np.clip(g, 0, 255))); return p

def test_the_field_is_read_and_the_first_the_last_a_clip_and_a_story_of_socks_have_none(capsys):
    st = story(); f = dict(st["find"]); n = len(ST.shots(st)); assert FIND.read(f, st) == f and FIND.read(None, st) is None and FIND.read({"shot": SHOT, "where": "FLOOR LEFT"}, st) == f
    for bad in (dict(f, shot=1), dict(f, shot=n), dict(f, shot=99), dict(f, where="on his nose"), dict(f, size="huge"), {"where": "floor left"}, "a sock"): assert FIND.read(bad, st) is None, bad
    for how in ({"near": "his hand"}, {"flip": True}, {"take": "on", "same": SHOT - 1}, {"seconds": 0.8}, {"start": "His face, very near.", "act": "He blinks.", "end": "He smiles."}, {"start": "one sock lies on the floor"}): assert FIND.read(f, _with(how)) is None, how
    said = story(); said["beats"][2]["lines"][0]["say"] = "Where is my sock?"; assert FIND.read(f, said) is None
    turns = dict(story(), power="everybody becomes invisible but for one sock"); assert FIND.read(f, turns) is None
    again = story(); ST.shots(again)[SHOT].update(same=SHOT, take="held"); assert FIND.read(f, again) is None

def _with(how): st = story(); ST.shots(st)[SHOT - 1].update(how); return st

def test_it_lies_on_the_named_shot_and_every_other_dot_stays(room, tmp_path):
    st = story(); got = {}; out = FIND.paste(st, SHOT, room, str(tmp_path), "SH1", got); assert out != room and got["shot"] == SHOT and got["picture"] == out
    bare = LAY.still({"view": [], "pieces": []}, room, str(tmp_path / "bare.png")); d = np.abs(cv2.imread(out).astype(int) - cv2.imread(bare)).max(2) > 0; ys, xs = np.nonzero(d); assert d.sum() > 2000
    x0, y0, x1, y1 = (v * m for v, m in zip(got["box"], (LAY.W, LAY.H) * 2)); assert xs.min() > x0 - 70 and xs.max() < x1 + 70 and ys.min() > y0 - 70 and ys.max() < y1 + 90      # it and its shadow, nowhere else
    assert abs((x0 + x1) / 2 / LAY.W - 0.24) <= FIND.NEAR + 0.01 and FIND.FLOOR[0] - 0.01 < (y0 + y1) / 2 / LAY.H < FIND.FLOOR[1] + 0.01
    b, g, r = cv2.imread(out)[int((y0 + y1) / 2), int((x0 + x1) / 2)]; assert r > 150 and r > int(b) + 80      # it is orange there

def test_without_the_field_on_another_shot_or_on_a_face_nothing_changes(room, tmp_path, monkeypatch):
    got = {}; st = story(); assert FIND.paste(st, SHOT + 1, room, str(tmp_path), "SH1", got) == room and got == {}
    monkeypatch.setattr("whatifs.storyplace.faces", lambda ims: [(0, 0, 1, 1)]); assert FIND.paste(st, SHOT, room, str(tmp_path), "SH1", got) == room and got == {}
    st.pop("find"); assert FIND.paste(st, SHOT, room, str(tmp_path), "SH1", got) == room and got == {} and FIND.paste(dict(st, find={"shot": 1, "where": "floor left", "size": "small"}), 1, room, str(tmp_path), "SH1", got) == room

def test_only_the_camera_over_that_one_picture_gets_it(road, monkeypatch):      # noqa: F811
    seen = []; monkeypatch.setattr("whatifs.storytake.taken", lambda x, src, pic, out, secs, **k: seen.append((k["k"], os.path.basename(pic))) or open(out, "wb").write(b"code"))
    def paste(st, k, pic, wd, ep, got):
        if (st.get("find") or {}).get("shot") != k: return pic
        got.update(shot=k); return "with_sock.png"
    monkeypatch.setattr(FIND, "paste", paste); st = story(); _by, go = road(st); r = go(); assert r["find"] == {"shot": SHOT} and (SHOT, "with_sock.png") in seen and sum(p == "with_sock.png" for _k, p in seen) == 1 and all("sock" not in p for p in r["pictures"])
    bare = story(); bare.pop("find"); _by, go = road(bare); assert go()["find"] == {}

def test_the_finished_film_says_whether_it_is_seen_and_when(room, tmp_path):
    st = story(); got = {}; out = FIND.paste(st, SHOT, room, str(tmp_path), "SH1", got); shots = [{"start": 0.0, "end": 0.0}] * (SHOT - 1) + [{"start": 0.0, "end": 2.0}]
    film = SP.moved(out, str(tmp_path / "a.mp4"), 2.1, 4); f = FIND.seen(film, got, shots); assert f["shot"] == SHOT and f["to"] - f["from"] >= FIND.LEAST_S
    bare = SP.moved(room, str(tmp_path / "b.mp4"), 2.1, 4); assert FIND.seen(bare, got, shots) == {} and FIND.seen(film, {}, shots) == {} and FIND.seen("no_film.mp4", got, shots) == {}
    assert FIND.seen(film, got, shots[:-1] + [{"start": 0.0, "end": 0.9}]) == {}      # seen, but too short

def test_the_comment_asks_for_it_only_when_the_cut_wrote_it_down(monkeypatch):
    monkeypatch.setattr(ST, "question_of", lambda i: "Which lie would she taste first?"); r = {"id": "SH1", "hook": "story", "title": "x"}; plain = LAD.own_text(r); assert "sock" not in plain
    core.store().append("Specials", [{"id": "SH1", "kind": "short", "status": "MADE", "steps": ""}]); st = story(); ST.keep(st, "SH1"); assert LAD.own_text(r) == plain      # the table names it, the film does not hold it
    monkeypatch.setattr(SH, "_STEPS_SEEN", {}); SH._note_find("SH1", {}, st); SH._put({"id": "SH1"}); assert LAD.own_text(r) == plain
    SH._note_find("SH1", {"shot": 5, "from": 12.0, "to": 13.6}, st); SH._put({"id": "SH1"}); kept = json.loads(core.store().rows("Specials")[0]["steps"])["find"]; assert kept == {"shot": 5, "from": 12.0, "to": 13.6, "other": "sock" in json.dumps(st["figures"]).lower()}
    line = FIND.ASK[kept["other"]]; assert LAD.own_text(r) == plain.replace("first?", "first?\n" + line, 1) and line.endswith("Which second?")
    assert FIND.ask("SH2") == "" and "sock" not in LAD.own_text(dict(r, id="SH2"))
