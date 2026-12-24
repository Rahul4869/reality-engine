"""24 Dec 2026: a picture laid together by code (whatifs/storylayer.py): what turns turns about its heel, what stands on one line stands on it, what goes leaves the rest where it was. Made-up pieces only."""
import copy, os
import cv2, numpy as np, pytest
from whatifs import core, costguard as CG, storylayer as LAY, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import eye, first, road      # noqa: F401 - fixture
from tests.test_story_run import spoken

RED, BLUE, GREEN = (0, 0, 220), (220, 0, 0), (0, 200, 0)

@pytest.fixture
def box(monkeypatch, tmp_path):
    """A folder of pieces: a gray floor, a red foot (its lower fifth blue: the heel), a green dot."""
    d = tmp_path / "pieces" / "t"; d.mkdir(parents=True); monkeypatch.setattr(LAY, "file", lambda n: str(tmp_path / "pieces" / n)); LAY._piece.cache_clear()
    cv2.imwrite(str(d / "floor.png"), np.full((640, 360, 3), 150, np.uint8)); foot = np.zeros((200, 60, 4), np.uint8); foot[:, :, 3] = 255; foot[:, :, :3] = RED; foot[160:, :, :3] = BLUE; cv2.imwrite(str(d / "foot.png"), foot)
    dot = np.zeros((40, 40, 4), np.uint8); dot[:, :, :3] = GREEN; dot[:, :, 3] = 255; cv2.imwrite(str(d / "dot.png"), dot); yield d; LAY._piece.cache_clear()

def _lay(pieces, **k): return LAY.read(dict({"ground": "t/floor.png", "pieces": pieces}, **k), "beat 1")
def _at(im, color):
    ys, xs = np.where(np.abs(im.astype(int) - color).sum(axis=2) < 60); return (xs.mean() / LAY.W, ys.mean() / LAY.H, len(xs)) if len(xs) else None
def _see(lay, t): return LAY.frame(lay, LAY.ground(LAY.file("t/floor.png")), t)
FOOT = {"file": "t/foot.png", "pivot": [0.5, 0.9], "shadow": 0}

def test_a_foot_turns_about_its_heel(box):
    lay = _lay([dict(FOOT, keys=[{"t": 0, "at": [0.5, 0.5], "w": 0.1, "turn": 0}, {"t": 1, "turn": 90}])]); a, b, m = _see(lay, 0), _see(lay, 1), _see(lay, 0.5); heel = [_at(x, BLUE) for x in (a, b, m)]; toe = [_at(x, RED) for x in (a, b)]
    assert all(abs(h[0] - 0.5) < 0.012 and abs(h[1] - 0.5) < 0.008 for h in heel), heel                     # the heel never leaves its place
    assert abs(toe[0][0] - 0.5) < 0.01 and toe[0][1] < 0.45 and toe[1][0] > 0.6 and abs(toe[1][1] - 0.5) < 0.01, toe      # up, then to the right: with the clock

def test_what_a_later_key_names_goes_there_softly_from_the_first(box):
    k = _lay([dict(FOOT, keys=[{"t": 0, "at": [0.5, 0.5], "w": 0.1}, {"t": 1, "turn": 60}, {"t": 2, "w": 0.2}])])["pieces"][0]["keys"]; now = lambda t: LAY._now(k, t)
    assert [round(now(t)["turn"]) for t in (0, 0.5, 1, 3)] == [0, 30, 60, 60] and [round(now(t)["w"], 3) for t in (0, 1, 2)] == [0.1, 0.15, 0.2] and now(1.5)["at"] == [0.5, 0.5] and now(3)["show"] is True

def test_a_place_is_kept_to_a_tenth_of_a_dot_and_a_heel_may_stand_outside_its_piece(box):
    """24 Dec 2026: read to a hundredth, a leg stood up to five dots beside the man it was cut from."""
    p = _lay([{"file": "t/dot.png", "pivot": [0.5004, -0.0209], "shadow": 0.3456, "keys": [{"t": 0.0333, "at": [0.4747, 0.4699], "w": 0.3708, "turn": 12.3456}]}], view=[{"t": 0, "at": [0.5, 0.4583], "zoom": 2.2222}])
    q, k = p["pieces"][0], p["pieces"][0]["keys"][0]; assert q["pivot"] == [0.5004, -0.0209] and k["at"] == [0.4747, 0.4699] and k["w"] == 0.3708 and k["turn"] == 12.3456 and k["t"] == 0.0333 and p["view"][0]["at"] == [0.5, 0.4583] and p["view"][0]["zoom"] == 2.2222

def test_three_things_stand_on_one_line_and_one_leaves_without_the_others_moving(box):
    on = lambda y, w, **k: {"file": "t/dot.png", "shadow": 0, "keys": [{"t": 0, "at": [0.5, y], "w": w}, *k.get("then", [])]}
    lay = _lay([on(0.9, 0.2), on(0.5, 0.1, then=[{"t": 1, "at": [0.5, 0.5]}, {"t": 2, "at": [1.4, 0.5]}]), on(0.1, 0.05)]); a, b = _see(lay, 0.9), _see(lay, 2.5)
    rows = [slice(0, 500), slice(700, 1250), slice(1500, 1920)]; mids = [_at(a[r], GREEN)[0] for r in rows]; assert max(abs(m - 0.5) for m in mids) < 0.002, mids      # near, middle and far on one upright line
    same = [np.array_equal(a[r], b[r]) for r in rows]; assert same == [True, False, True] and _at(b[rows[1]], GREEN) is None

def test_one_state_gives_way_to_the_other_on_its_frame(box):
    lay = _lay([dict(FOOT, keys=[{"t": 0, "at": [0.5, 0.5], "w": 0.1}, {"t": 1.0, "show": False}]), {"file": "t/dot.png", "keys": [{"t": 0, "at": [0.5, 0.5], "w": 0.1, "show": False}, {"t": 1.0, "show": True}]}])
    assert _at(_see(lay, 0.97), RED) and not _at(_see(lay, 0.97), GREEN) and _at(_see(lay, 1.0), GREEN) and not _at(_see(lay, 1.0), RED)

def test_the_view_glides_from_the_feet_to_the_face(box):
    lay = _lay([{"file": "t/dot.png", "shadow": 0, "keys": [{"t": 0, "at": [0.5, 0.1], "w": 0.1}]}, dict(FOOT, keys=[{"t": 0, "at": [0.5, 0.95], "w": 0.1}])], view=[{"t": 1, "at": [0.5, 0.75], "zoom": 2}, {"t": 2, "at": [0.5, 0.25], "zoom": 2}])
    a, b = _see(lay, 0.5), _see(lay, 2.0); assert _at(a, RED) and not _at(a, GREEN) and _at(b, GREEN) and not _at(b, RED) and _at(b, GREEN)[2] > 3.5 * (0.1 * LAY.W) ** 2      # twice as near = four times the area

def test_a_shadow_lies_beside_its_thing_and_never_comes_back_at_the_other_edge(box):
    lay = _lay([dict(FOOT, shadow=0.5, keys=[{"t": 0, "at": [0.5, 1.0], "w": 0.3}])]); im = _see(lay, 0); assert im[:200].min() >= 149 and im[1500, 330:375].min() < 140, (im[:200].min(), im[1500, 330:375].min())

def test_the_moment_moves_with_the_real_length_as_the_sound_does(box, tmp_path):
    lay = _lay([dict(FOOT, keys=[{"t": 0, "at": [0.5, 0.5], "w": 0.3}, {"t": 1.0, "show": False}])]); p = LAY.film(lay, LAY.file("t/floor.png"), 3.0, 2.0, str(tmp_path / "a.mp4"), fps=10)
    cap = cv2.VideoCapture(p); fr = []
    while (r := cap.read())[0]: fr.append(r[1])
    cap.release(); red = [bool(_at(f, RED)) for f in fr]; assert len(fr) == 30 and red[:15] == [True] * 15 and red[15:] == [False] * 15      # second 1 of 2 = second 1.5 of 3

@pytest.mark.parametrize("raw, says", [({"pieces": [{"file": "../x.png", "keys": [{"t": 0}]}]}, "no file"), ({"pieces": [{"file": "t/foot.png", "keys": [{"t": 0, "w": 0.1}]}]}, "does not say at"), ({"pieces": []}, "neither"),
                                       ({"pieces": [{"file": "t/foot.png", "keys": [{"t": 1, "at": [0.5, 0.5], "w": 0.1}, {"t": 0.5, "turn": 3}]}]}, "comes before"), ({"pieces": [{"file": "t/foot.png", "keys": [{"t": 0, "at": [0.5], "w": 0.1}]}]}, "entries")])
def test_a_wrong_word_is_refused(box, raw, says):
    with pytest.raises(ST.Unread, match=says): LAY.read(raw, "beat 1")

def _story(box, k=1, **more):
    """The first story with shot k laid by code."""
    raw = first(); x = ST.shots(raw)[k - 1]; x["layers"] = dict({"ground": "t/floor.png", "pieces": [dict(FOOT, keys=[{"t": 0, "at": [0.5, 0.5], "w": 0.3}, {"t": 0.5, "turn": 60}])]}, **more); return ST.read(raw)

def test_a_shot_without_its_files_is_drawn_and_filmed_as_its_words_say(box):
    st = _story(box, ground="t/gone.png"); assert "layers" not in ST.shots(st)[0] and 1 in ST.pictures(st); st = _story(box); assert ST.shots(st)[0]["layers"]["ground"] and ST.read(copy.deepcopy(st))["beats"] == st["beats"]

def test_a_laid_shot_is_neither_drawn_nor_filmed_nor_paid(box, road, monkeypatch, tmp_path, setting):
    setting("STORY_ON", "TRUE"); plain, st = ST.read(first()), _story(box); assert 1 in ST.pictures(plain) and 1 not in ST.pictures(st) and 1 not in ST.filmed(st) and len(ST.pictures(st)) == len(ST.pictures(plain)) - 1
    price = lambda s: sum(x["inr"] for x in CG.lines("short", fmt="D", shots=STR.plan(s, spoken(s))["shots"], seconds=48) if x["stage"] == "visuals"); assert price(st) < price(plain)
    by, go = road(st); made = []; real = LAY.film; monkeypatch.setattr(LAY, "film", lambda lay, base, secs, planned, out, fps=30: made.append((secs, planned)) or real(lay, base, 0.2, 0.2, out, fps)); r = go()
    asked = {w[0] for m in by for a, want in m.asked if a in ("pictures", "clips") for w in want}; assert 1 not in asked and len(made) == 1 and made[0] == pytest.approx((2.1, ST.shots(st)[0]["seconds"] * 2.1 / 2.0)) and 1 in r["by_code"]
    im = cv2.imread(r["pictures"][0]); assert im.shape[:2] == (LAY.H, LAY.W) and _at(im, RED) and os.path.getsize(r["clips"][0]) > 500

def test_the_stranger_is_shown_the_laid_picture_and_nothing_is_drawn_for_it(box, road, monkeypatch, tmp_path):
    from whatifs import stranger as STRG
    seen = []; monkeypatch.setattr(STRG, "first", lambda p, st, ep: seen.append(_at(cv2.imread(p), RED)) or {"status": "pass", "why": ""}); st = _story(box); by, _go = road(st); wd = str(tmp_path / "wd"); same, said = SP.frame_zero(st, "SHST", wd)
    assert seen and seen[0] and same is st and by[0].asked == [] and said["status"] == "pass"

def test_a_view_alone_glides_over_the_shots_own_picture(box, road, monkeypatch):
    k = next(i for i in ST.pictures(first()) if i > 2); st = _story(box, k, ground="", pieces=[], view=[{"t": 0, "at": [0.5, 0.75], "zoom": 2}, {"t": 1, "at": [0.5, 0.25], "zoom": 2}]); by, go = road(st); real = LAY.film
    monkeypatch.setattr(LAY, "film", lambda lay, base, secs, planned, out, fps=30: real(lay, base, 0.2, 0.2, out, fps)); r = go(); asked = lambda what: {w[0] for m in by for a, want in m.asked if a == what for w in want}
    assert k in ST.pictures(st) and k in asked("pictures") and k not in asked("clips") and k in r["by_code"]

def test_a_first_film_has_all_its_pieces_or_none():
    """Half a set of pieces would lay some shots and draw others."""
    import glob, json
    for p in glob.glob(os.path.join(ST.DATA, "first", "*.json")):
        with open(p, encoding="utf-8") as f: lays = [x["layers"] for b in json.load(f)["beats"] for x in b["shots"] if x.get("layers")]
        there = [os.path.isfile(LAY.file(n)) for y in lays for n in [y.get("ground")] * bool(y.get("ground")) + [q["file"] for q in y.get("pieces") or []]]; assert len(set(there)) <= 1, p

def test_a_film_with_all_its_moves_fits_into_its_cells():
    """A cell of the Sheet is cut at 49,000 characters and a waiting draft at shorts2.DRAFT_MAX: half a story can be read by nobody."""
    import glob, inspect, json
    from whatifs import shorts2 as SH
    for p in glob.glob(os.path.join(ST.DATA, "first", "*.json")):
        with open(p, encoding="utf-8") as f: st = ST.read(json.load(f))
        assert len(json.dumps(st, separators=(",", ":"))) < 45000 and len(json.dumps({"sc": ST.script(st)}, separators=(",", ":"))) < SH.DRAFT_MAX - 4000 and 'default=str, separators=(",", ":"))\n        if len(draft) > DRAFT_MAX' in inspect.getsource(SH._voice_wait), p

def test_a_thing_on_a_plain_ground_is_cut_out_whole_without_the_grounds_shine(tmp_path):
    from tools import cutout
    im = np.full((400, 300, 3), (60, 200, 70), np.uint8); cv2.ellipse(im, (150, 200), (60, 120), 0, 0, 360, (30, 60, 120), -1); im = cv2.GaussianBlur(im, (0, 0), 1.2); got, share, parts = cutout.cut(im)
    assert parts == 1 and abs(share - np.pi * 60 * 120 / 120000) < 0.01 and abs(got.shape[0] - 241) <= 6 and abs(got.shape[1] - 121) <= 6 and got[0, 0, 3] == 0 and got[120, 60, 3] == 255
    rim = got[(got[:, :, 3] > 120) & (got[:, :, 3] < 250)][:, :3].astype(int); assert len(rim) and np.abs(rim - (30, 60, 120)).max(axis=1).mean() < 25      # brown to the edge, no green

def test_a_laid_first_shot_that_moves_is_shown_as_it_stands_a_second_later_when_its_first_picture_says_nothing(box, road, monkeypatch, tmp_path):
    """SHOES, 24 Dec 2026: the feet had not turned yet in the picture the stranger was shown, and the film opened with its second, bought, weaker opening."""
    from whatifs import stranger as STRG
    seen = []; say = ["missed", "named"]; monkeypatch.setattr(STRG, "first", lambda p, st, ep: seen.append(cv2.imread(p).tobytes()) or {"status": say[len(seen) - 1], "why": ""}); st = _story(box); by, _go = road(st)
    same, said = SP.frame_zero(st, "SHST", str(tmp_path / "wd")); assert len(seen) == 2 and seen[0] != seen[1] and same is st and said["status"] == "named" and by[0].asked == []
    seen.clear(); say[:] = ["missed"] * 9; plain = ST.read(first()); by, _go = road(plain); SP.frame_zero(dict(plain, openings=[]), "SHST", str(tmp_path / "wd2")); assert len(seen) == 1      # a picture that was drawn is one picture
