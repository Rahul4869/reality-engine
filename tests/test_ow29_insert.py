"""The open rows, row 20 (23 Dec 2026): THE DRAWN MOMENT - one distance of a form-D Short painted by code on its own bought picture ("1 MILE"). It ships OFF
(SHORT_INSERT_ON); one a Short, never in the first 9 seconds, never the first, last or a surprise scene; any failure is the plain view. Fake mode, no keys, no network."""
import copy, datetime as dt, json, os, subprocess

import cv2, numpy as np, pytest
import time_machine

from tests import test_s1d_look as LT
from tests.test_s1d_look import SC
from tests.test_s1d_plan import _plan
from whatifs import core, costguard as CG, filmjudge as FJ, formats as FMT, inserts as INS, models as M, motion as MOT, remake as RMK, shortab as AB, shorts2 as SH, specials as REEL, stillsproof as SP

QUAD = [[60, 960], [940, 960], [585, 470], [415, 470]]      # a road, near to far, as the look answers (0 to 1000)
ASK = {"kind": "measure", "words": "1 MILE"}


@pytest.fixture(autouse=True)
def lettering(monkeypatch):
    """The unit tests' machines do not fetch the captions' lettering (checks.yml: the rehearsal's part alone does): where it is missing, Pillow's own stands in."""
    if os.path.isfile(AB.ANTON): return
    from PIL import ImageFont
    real = ImageFont.truetype; monkeypatch.setattr(ImageFont, "truetype", lambda font=None, size=10, *a, **k: ImageFont.load_default(size) if str(font) == AB.ANTON else real(font, size, *a, **k))

def _sc(k=None, line="It is just about one mile from your door to the wall of wind.", ins=ASK, **more):
    """The hand-written form-D script with a distance in its scene k (the middle one unless named)."""
    sc = copy.deepcopy(SC); k = len(sc["beats"]) // 2 if k is None else k; b = sc["beats"][k]; b.pop("surprise", None)
    b.update(line=line, picture="an empty road running away to a far wall of wind", figure=False, insert=ins, label=b.get("label") or "MILE 1", **more); return sc, k


def _road(path, w=720, h=1280):
    """A picture with a road that runs away from the camera: sky, a rough verge, grey asphalt with grain."""
    rng = np.random.default_rng(5); im = np.zeros((h, w, 3), np.float32); hz = int(0.45 * h)
    im[:hz] = np.linspace((210, 170, 120), (225, 205, 180), hz)[:, None]; im[hz:] = (60, 105, 80)
    for x in range(0, w, 60): cv2.rectangle(im, (x, hz - int(rng.integers(40, 260))), (x + 44, hz), tuple(float(v) for v in rng.integers(40, 200, 3)), -1)
    cv2.fillPoly(im, [np.array([[p[0] * w // 1000, p[1] * h // 1000] for p in ([0, 1000], [1000, 1000], [600, 450], [400, 450])], np.int32)], (95, 95, 98))
    im += cv2.resize(rng.normal(0, 16, (h // 3, w // 3, 3)).astype(np.float32), (w, h)); cv2.imwrite(str(path), np.clip(im, 0, 255).astype(np.uint8)); return str(path)


def _frames(path, w=360, h=640):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.int16)


def test_insert_off_by_default(tmp_path, setting):
    assert core.DEFAULTS["SHORT_INSERT_ON"][0] == "FALSE" and INS.words("D") == ""
    pl, _u = _plan(_sc()[0], "SHOFF", tmp_path, setting); assert not [s for s in pl["shots"] if s.get("insert")]


def test_the_writer_is_asked_only_in_form_d_and_the_live_brief_carries_it(setting, monkeypatch):
    setting("SHORT_INSERT_ON", "TRUE"); assert '"insert"' in INS.words("D") and "at most three words" in INS.words("D") and not [f for f in "ABC" if INS.words(f)]
    seen = []
    def stop(calls): seen.extend(calls); raise KeyboardInterrupt
    monkeypatch.setattr(M, "ask_many", stop); topic = {"premise": "What if a tornado crossed your road?", "follow_of": "", "family": "F01"}
    for on in ("TRUE", "FALSE"):
        setting("SHORT_INSERT_ON", on)
        with pytest.raises(KeyboardInterrupt), FMT.short_using("D"): SH.write(topic, "D", "", f"SHINS{on}", [])
    a, b = seen[0]["system"], seen[-1]["system"]; assert INS.WORDS in str(a) and INS.WORDS not in str(b) and str(a).replace("\n" + INS.WORDS, "") == str(b)      # off = the brief as it was, to the letter


def test_asked_refuses(setting):
    setting("SHORT_INSERT_ON", "TRUE"); sc, k = _sc(); b = sc["beats"][k]; n = len(sc["beats"])
    ok = lambda x, i=k, at=20.0, fmt="D": INS.asked(x, i, n, at, fmt)[0]
    assert ok(b) == {"kind": "measure", "words": "1 MILE"} and ok(dict(b, line="It is far.", label="1 mile left"))      # the sentence or the label says it
    bad = {"another form": ok(b, fmt="A"), "the first scene": ok(b, 0), "the last scene": ok(b, n - 1), "the first nine seconds": ok(b, at=8.9), "a surprise scene": ok(dict(b, surprise=1)),
           "a picture with a person": ok(dict(b, figure=True)), "its words name one": ok(dict(b, picture="a man on a road")), "another kind": ok(dict(b, insert={"kind": "heat", "words": "1 MILE"})),
           "words nobody says": ok(dict(b, insert=dict(ASK, words="2 MILES"))), "four words": ok(dict(b, line="just about one mile away", insert=dict(ASK, words="JUST ABOUT ONE MILE"))),
           "no number": ok(dict(b, line="a mile away", insert=dict(ASK, words="A MILE"))), "no distance": ok(dict(b, line="one minute left", insert=dict(ASK, words="ONE MINUTE"))), "no dict": ok(dict(b, insert="1 MILE"))}
    assert not {w: x for w, x in bad.items() if x}
    setting("SHORT_INSERT_ON", "FALSE"); assert not ok(b)


def test_no_insert_in_the_first_9_s_nor_twice(tmp_path, setting):
    setting("SHORT_INSERT_ON", "TRUE")
    pl, _u = _plan(_sc(1)[0], "SHEARLY", tmp_path, setting); assert not [s for s in pl["shots"] if s.get("insert")]
    sc, k = _sc(); far = len(sc["beats"]) - 2; sc["beats"][far].update({x: sc["beats"][k][x] for x in ("line", "picture", "figure", "insert")}); sc["beats"][far].pop("surprise", None)
    pl, _u = _plan(sc, "SHTWICE", tmp_path, setting); got = [s for s in pl["shots"] if s.get("insert") and s.get("src") == "same"]
    assert len(got) == 1 and got[0]["beat"] == k and got[0]["start"] >= 9.0                     # one a Short: the one nearest to the middle of the film


def test_a_drawn_scene_is_cut_in_two_and_nothing_more_is_bought(tmp_path, setting):
    sc, k = _sc(); was, _u = _plan(sc, "SHPLAN1", tmp_path, setting); setting("SHORT_INSERT_ON", "TRUE"); pl, _u = _plan(sc, "SHPLAN1", tmp_path, setting)
    mine = [s for s in pl["shots"] if s["beat"] == k and s.get("src") != "loop"]; a, b = mine
    assert a["src"] == "picture" and a["type"] == b["type"] == "still" and b["src"] == "same" and b["of"] == a["i"] and b["insert"]["words"] == "1 MILE" and b["end"] - b["start"] >= INS.LEAST_S - 0.011 and a["end"] == b["start"]
    r = AB.pace_report(pl, "D"); assert not r["problems"], r
    paid = lambda p: sum(1 for s in p["shots"] if s.get("src") == "picture" and s["type"] == "kling"); assert paid(pl) == paid(was)
    bill = lambda p: [(x["key"], round(x["n"], 2), round(x["inr"], 2)) for x in CG.lines("short", fmt="D", shots=p["shots"], seconds=p["seconds"])]; assert bill(pl) == bill(was)
    tight, _k = _sc(line="One mile away."); p2, _u = _plan(tight, "SHPLAN2", tmp_path, setting); t = [s for s in p2["shots"] if s["beat"] == k and s.get("src") == "picture"][0]
    assert bool(t.get("insert")) == (float(t.get("scene_s") or t["end"] - t["start"]) >= INS.SCENE_LEAST_S)      # a scene too short for both keeps its cut of today


@time_machine.travel(dt.datetime(2026, 12, 31, 12, tzinfo=dt.timezone.utc), tick=True)      # its rupees are December's: one look costs Rs 4.21 at Google's doubled prices of January 2027
def test_the_money_door_counts_one_look_more(setting, tmp_path, monkeypatch):
    from whatifs import governor as G
    est = []; monkeypatch.setattr(SH, "_budget_ok", lambda x: est.append(x) or (True, "")); setting("SHORT_INSERT_ON", "TRUE"); pl, _u = _plan(_sc()[0], "SHDOOR", tmp_path, setting)
    plain = [{k: v for k, v in s.items() if k != "insert"} for s in pl["shots"]]; a = SH._picture_door(pl["shots"], "SHDOOR", False, 720, 1280); SH._picture_door(plain, "SHDOOR", False, 720, 1280)
    assert est[0] - est[1] == pytest.approx(a["look_inr"]) and 1 < a["look_inr"] < 3


def test_a_bad_ground_is_never_painted(tmp_path, monkeypatch):
    img = _road(tmp_path / "f1.png"); s = {"i": 3, "start": 10.0, "end": 12.4, "insert": dict(ASK)}; out = str(tmp_path / "c.mp4")
    bad = {"none": None, "crossed": [[60, 960], [940, 960], [415, 470], [585, 470]], "tiny": [[450, 700], [550, 700], [540, 650], [460, 650]], "outside": [[-90, 960], [940, 960], [585, 470], [415, 470]],
           "far edge wider": [[415, 960], [585, 960], [940, 470], [60, 470]], "upside down": [[415, 470], [585, 470], [940, 960], [60, 960]]}
    assert INS.quad_ok(QUAD) and not [n for n, q in bad.items() if INS.quad_ok(q)] and not [n for n, q in bad.items() if INS.clip(img, out, s, q, (0.64, 0.72))] and not os.path.exists(out)
    for ans in (None, {"ground": "none"}, {"ground": [[1, 2]]}, {"ground": [["a", 1]] * 4}, "x"):
        monkeypatch.setattr(M, "ask_vision", lambda *a, _r=ans, **k: _r); assert INS.eye(img, "SHBAD") is None
    monkeypatch.setattr(INS, "LOOK_S", 0.05); monkeypatch.setattr(M, "ask_vision", lambda *a, **k: __import__("time").sleep(0.4) or {"ground": QUAD}); assert INS.eye(img, "SHBAD") is None      # too slow: no wait, no paint


def _drawn_make(tmp_path, monkeypatch, setting, ep, looks, pics=True, **cells):
    """The form-D Short with a distance, made to the end of its pictures: the look at the ground answers QUAD and is counted."""
    setting("SHORT_INSERT_ON", "TRUE"); sc, k = _sc(); monkeypatch.setattr(LT, "SC", sc); real = M.ask_vision
    for c, v in cells.items(): setting(c, v)
    def eye(system, prompt, images, **kw):
        if INS.ASK not in prompt: return real(system, prompt, images, **kw)
        looks.append(kw.get("episode")); return {"ground": QUAD}
    still = []; plain = SH._sight_still; monkeypatch.setattr(SH, "_sight_still", lambda img, out, s, e: still.append(s["i"]) or plain(img, out, s, e))
    _b, shots, _s, err = LT._make(tmp_path, monkeypatch, setting, ep, eye=eye); assert err is None, err
    return next(s for s in shots if s.get("insert") and s.get("src") == "same"), still, shots


def test_the_live_make_paints_it_with_one_look(tmp_path, monkeypatch, setting):
    looks = []; s, still, _shots = _drawn_make(tmp_path, monkeypatch, setting, "SHLIVE", looks)
    assert looks == ["SHLIVE"] and s["insert"]["on"] is True and s["i"] not in still and s["of"] in still and os.path.getsize(tmp_path / "SHLIVE" / f"c{s['i']}.mp4") > 5000
    q, asked = INS.ground(str(tmp_path / "SHLIVE" / f"f{s['of']}.png"), "SHLIVE", False), len(looks); assert q == QUAD and asked == 1      # a second making of the file reads the answer it has: no second look


def test_door_shut_or_no_time_no_look(tmp_path, monkeypatch, setting):
    looks = []; s, still, _shots = _drawn_make(tmp_path, monkeypatch, setting, "SHSHUT", looks, SHORT_PICTURE_MEND_ON="FALSE"); assert looks == [] and s["insert"]["on"] is False and s["i"] in still      # no door asked = no look, the plain view
    img = _road(tmp_path / "f1.png"); pl = {"captions": {"margin": 0.30}}; mk = lambda eye: SH._drawn_moment(img, str(tmp_path / "o.mp4"), {"i": 3, "start": 10.0, "end": 12.4, "insert": dict(ASK)}, "SHSHUT", pl, eye)
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: pytest.fail("no look may be paid")); assert not mk({"open": False}) and not mk(None)
    monkeypatch.setattr(SH, "time_left_min", lambda: 3); assert not mk({"open": True})
    monkeypatch.setattr(SH, "time_left_min", lambda: None); monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"ground": QUAD}); assert mk({"open": True})


def _painted(tmp_path, sec=2.4):
    """The painted clip and the same clip without paint, with the captions' band of a real form-D Short."""
    img = _road(tmp_path / "f1.png"); pl = {"format": "D", "captions": {"on": True, "margin": 0.30, "words": 3}}; band = AB.cap_band(pl, *REEL._vsize()); s = {"i": 3, "start": 10.0, "end": 10.0 + sec, "insert": dict(ASK)}
    a, b = str(tmp_path / "paint.mp4"), str(tmp_path / "bare.mp4"); box = INS.clip(img, a, s, QUAD, band); assert box and INS.clip(img, b, s, QUAD, band, paint=False) == box; return a, b, band, pl, box


def test_paint_clear_of_captions(tmp_path):
    a, b, band, pl, (y0, y1) = _painted(tmp_path); W, H = REEL._vsize(); fa, fb = _frames(a), _frames(b)
    assert 0.55 < band[0] < band[1] < 0.75 and (y0 >= band[1] + INS.CLEAR - 0.004 or y1 <= band[0] - INS.CLEAR + 1e-6) and y1 <= AB.BADGE_LOW + 1e-6      # 0.004: the hair inserts._lay itself allows
    k0, k1 = int((band[0] - INS.CLEAR) * 640), int(np.ceil((band[1] + INS.CLEAR) * 640)); diff = np.abs(fa - fb).max(3) > 60; late = diff[len(diff) * 2 // 3:]
    assert late.any(axis=(0, 2))[int(y0 * 640):int(y1 * 640)].mean() > 0.6 and not late[:, k0 + 2:k1 - 2].any()      # the words are there, and nothing painted stands in the captions' band
    tl = {"units": [{"start": 0.1, "end": 2.2, "text": "Your own street is gone", "words": [{"w": w, "s": 0.1 + i * 0.4, "e": 0.5 + i * 0.4} for i, w in enumerate("Your own street is gone".split())]}]}
    ass = AB.ass(tl, str(tmp_path / "c.ass"), dict(pl, scenes=[], loop_at=2.4, seconds=2.4), W, H); burned = str(tmp_path / "burned.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", b, "-vf", f"ass={ass}:fontsdir=fonts", burned], check=True); cap = (np.abs(_frames(burned) - fb).max(3) > 60).any(axis=(0, 2)); rows = np.nonzero(cap)[0] / 640.0
    assert len(rows) and band[0] - 0.004 <= rows[0] and rows[-1] <= band[1] + 0.006, (band, rows[0], rows[-1])      # the captions really stand inside the band the paint keeps clear of


def test_paint_is_yellow_and_is_no_caption(tmp_path):
    a, b, _band, _pl, _box = _painted(tmp_path); fa, fb = _frames(a, 720, 1280), _frames(b, 720, 1280); im = fa[-3].astype(np.uint8); hit = np.abs(fa[-3] - fb[-3]).max(1).max(1) > 60
    px = fa[-3][np.abs(fa[-3] - fb[-3]).max(2) > 90]; assert hit.any() and px[:, 0].max() <= 200 and px[:, 1].mean() > px[:, 0].mean() + 60 and px[:, 2].mean() > px[:, 0].mean() + 60
    assert AB.text_height(im, int(1280 * AB.TYPE_CAP[0]), int(1280 * AB.TYPE_CAP[1])) == 0


def test_it_opens_as_a_cut_and_every_second_moves(tmp_path, monkeypatch):
    """On our own storm picture (whatifs/data/stills_bases): 1.25 closer is no cut on the film judge's ruler, so the paint goes closer until it is one."""
    img = str(tmp_path / "f1.png"); cv2.imwrite(img, cv2.imread("whatifs/data/stills_bases/own1_storm.jpg")); quad = [[60, 950], [730, 950], [610, 565], [470, 565]]; plain, out = str(tmp_path / "plain.mp4"), str(tmp_path / "o.mp4")
    SH._sight_still(img, plain, {"i": 2, "start": 0.0, "end": 1.6, "move": "push_in", "figure": False, "picture": "a road"}, "SHCUT"); monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"ground": quad}); s = {"i": 3, "start": 10.0, "end": 12.4, "insert": dict(ASK)}
    tried = []; real = INS.clip; monkeypatch.setattr(INS, "clip", lambda *a, **k: tried.append(k.get("punch")) or real(*a, **k)); assert SH._drawn_moment(img, out, s, "SHCUT", {"captions": {"margin": 0.30}}, {"open": True}, (plain, 1.55))
    assert len(tried) >= 2 and SH._joint(plain, 1.55, out) >= FJ.SCENE_T; r = MOT.short_report(out); assert r["moving"] == r["cells"], r


def test_the_caption_does_not_say_the_painted_words_again():
    words = [("It", 10.0), ("is", 10.3), ("one", 10.6), ("mile", 11.0), ("to", 11.4), ("one", 11.7), ("wall", 12.0)]; gs = [(10.0, 10.6, "IT IS", (10.0, 10.3)), (10.6, 11.4, "ONE MILE", (10.6, 11.0)), (11.4, 12.5, "TO ONE WALL", (11.4, 11.7, 12.0))]
    pl = {"shots": [{"src": "same", "start": 10.2, "end": 12.6, "insert": dict(ASK, on=True)}]}; got = INS.quiet(gs, pl); assert [g[2] for g in got] == ["IT IS", "TO ONE WALL"] and len(words) == 7
    early = INS.quiet([(9.0, 11.4, "JUST ONE MILE", (9.0, 9.4, 11.0))], pl); assert early == [(9.0, 10.2, "JUST ONE MILE", (9.0, 9.4, 11.0)), (10.2, 11.4, "JUST", (9.0,))]
    for x in ({}, {"shots": [{"src": "same", "start": 10.2, "end": 12.6, "insert": dict(ASK)}]}): assert INS.quiet(gs, x) == gs      # not painted: every word stays


def test_the_knock_lands_with_the_line_and_the_bed_is_read_beside_it():
    pl = {"scenes": [{"start": 0.0}, {"start": 9.0}], "shots": [{"src": "same", "start": 11.0, "end": 13.0, "insert": dict(ASK, on=True)}]}
    assert INS.knocks(pl) == [11.0] and INS.knocks({"shots": [dict(pl["shots"][0], insert=dict(ASK))]}) == []
    u = [{"start": 0.5, "end": 10.5}, {"start": 11.6, "end": 13.0}]; a = AB.bed_spans(u, pl); b = AB.bed_spans(u, dict(pl, shots=[])); assert b[-1] == (10.53, 11.57) and not [x for x in a if x[0] < 11.0 < x[1]] and a != b


def test_a_paint_that_stands_still_falls_back_to_the_plain_view(tmp_path):
    s = {"i": 4, "src": "same", "of": 3, "type": "still", "move": "push_in", "insert": dict(ASK, on=True)}; RMK.turn({"shots": [s]}, [s], str(tmp_path), "SHTURN"); assert "insert" not in s


def test_pins_stand(setting, tmp_path):
    a = SP.version(), FJ.version(); setting("SHORT_INSERT_ON", "TRUE"); assert (SP.version(), FJ.version()) == a
    pl, _u = _plan(_sc()[0], "SHPINS", tmp_path, setting); assert not [s for s in pl["shots"] if s.get("insert") and s.get("src") not in ("same", "picture")]      # the look over all pictures reads no 'same' view: it never sees the paint
