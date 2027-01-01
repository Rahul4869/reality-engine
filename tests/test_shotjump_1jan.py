"""1 January 2027, from film one: a flash back to an earlier shot at a join and a face that changes colour for one shot. Every cut is measured, the fault is mended once and for Rs 0, what is meant stays. Made-up clips, no seller, no network."""
import copy, glob, inspect, json, os, subprocess
import cv2
import numpy as np
import pytest

from whatifs import comicfilm as CF, comicstage as CG, core, eyemend as EYE, paintfilm as PF, scenecut as SC, shotjump as SJ, worse as WS

FPS, SHOTS, LONG = 30, 5, 45      # five shots of a second and a half
BAD = 2                           # the shot with the fault


@pytest.fixture(autouse=True)
def _on(setting): setting("SHOT_JUMPS_ON", "TRUE")


def painting(k, tint=(1.0, 1.0, 1.0)):
    """Picture k, blue green red: its own blocks of light and dark under one light."""
    g = np.random.RandomState(40 + k).rand(9, 16, 1).astype(np.float32) * 110 + 70
    return np.clip(cv2.resize(np.repeat(g, 3, 2), (320, 180), interpolation=cv2.INTER_CUBIC) * np.float32(tint), 0, 255).astype(np.uint8)


def moving(im, n): out = im.copy(); cv2.circle(out, (40 + 3 * n, 90), 12, (30, 30, 30), -1); return out


def write(path, pics, fps=FPS):
    h, w = pics[0].shape[:2]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", *CG.code_words(fps), str(path)], input=b"".join(p.tobytes() for p in pics), check=True)


def read(path):
    cap = cv2.VideoCapture(str(path)); out = []
    while True:
        ok, f = cap.read()
        if not ok: cap.release(); return out
        out.append(f)


DARK = (.72, .64, .55)      # the light a clip fell into: less of everything, of red the most


class Film:
    def __init__(self, tmp, monkeypatch, fps=FPS, long=LONG):
        self.wd, self.fps, self.long = str(tmp), fps, long; self.p = {"id": "SCJUMP", "title": "x"}; self.kept = []; self.v = {"clock": {"words": [], "lines": []}, "seconds": SHOTS * long / fps}
        self.pics = [[moving(painting(k), n) for n in range(long)] for k in range(SHOTS)]; self.paint = [painting(k) for k in range(SHOTS)]
        lines = [{"say": f"Line {k}.", "place": "the yard"} for k in range(SHOTS)]
        self.script = {"out_fps": fps, "lines": lines, "rows": [dict(x) for x in lines], "painted": {"fields": {}, "sheets": [], "shots": [{"n": k + 1, "lines": [k + 1], "t0": k * long / fps, "t1": (k + 1) * long / fps, "flow": {"place": "the yard", "goes": [{"does": "He runs on."}]}} for k in range(SHOTS)],
                       "plans": [{"secs": long / fps, "w": 1920, "h": 1080, "fps": fps, "cam": {"push": [1, 1]}, "layers": [{"pic": f"paint{k}.png", "near": 0, "film": {"pic": f"clip{k}.mp4", "t0": 0, "skip": 0, "speed": 1}}]} for k in range(SHOTS)]}}
        monkeypatch.setattr(CF, "_keep", lambda p, now=None: self.kept.append(copy.deepcopy(p))); monkeypatch.setattr(PF, "upright_count", lambda *a: None)
        monkeypatch.setattr(PF, "_draw_with_fallback", lambda seg, dest, *a: write(dest, self.pics[seg["shot"]], self.fps) or "")
        with open(os.path.join(self.wd, "voice.wav"), "wb") as f: f.write(b"the voice")

    def join(self):
        for k in range(SHOTS):
            cv2.imwrite(os.path.join(self.wd, f"paint{k}.png"), self.paint[k])
            if not os.path.exists(f := os.path.join(self.wd, f"clip{k}.mp4")): write(f, self.pics[k], self.fps)
        return PF.film(self.p, self.script, self.v, self.wd, store=False)

    def hits(self): return self.p["shot_jumps"]["hits"]
    def shot(self, out, k): return read(out)[k * self.long:(k + 1) * self.long]


@pytest.fixture
def film(tmp_path, monkeypatch): return Film(tmp_path, monkeypatch)


def falls_dark(film, painted=False):
    film.pics[BAD] = [moving(painting(BAD, DARK), n) for n in range(LONG)]
    if painted: film.paint[BAD] = painting(BAD, DARK)


def flashes(film, n=3, side="head", of=0):
    film.pics[BAD][slice(0, n) if side == "head" else slice(len(film.pics[BAD]) - n, None)] = film.pics[of][:n]


def far(a, b): return float(np.abs(a.astype(float) - b).mean())


def test_a_shot_that_left_its_painting_is_found_and_pulled_back(film):
    falls_dark(film); out = film.join(); (h,) = film.hits(); assert h["shot"] == BAD + 1 and h["did"] == "colour" and h["what"] in SJ.NAMES and h["at"] == BAD * LONG / FPS
    got = film.shot(out, BAD)[20]; assert far(got, painting(BAD)) < 10 < 35 < far(film.pics[BAD][20], painting(BAD)); assert len(read(out)) == SHOTS * LONG
    for k in (1, 3): assert far(film.shot(out, k)[20], film.pics[k][20]) < 6      # the neighbours are as they were
    json.dumps(film.p["shot_jumps"]); assert film.kept[-1]["shot_jumps"] == film.p["shot_jumps"]


def test_the_same_jump_with_that_light_in_its_painting_is_meant(film):
    falls_dark(film, painted=True); out = film.join(); assert film.hits() == [] and film.p["shot_jumps"]["wanted"] == 1 and far(film.shot(out, BAD)[20], painting(BAD, DARK)) < 6


def _struck(s): s["painted"]["shots"][BAD]["layers"] = [{"piece": "hit", "t0": .5}]
def _great(s): s["painted"]["shots"][BAD]["flow"]["power"] = "great"
def _height(s): s["lines"][BAD]["climax"] = True
def _elsewhere(s): s["painted"]["shots"][BAD]["flow"]["place"] = "the cellar"
def _later(s): s["painted"]["shots"][BAD]["flow"]["place"] = "the yard Now: the evening has come"
def _unsaid(s): [x.pop("flow") for x in s["painted"]["shots"]]; [x.pop("place") for x in s["lines"] + s["rows"]]
def _fire(s): s["painted"]["shots"][BAD]["flow"]["goes"] = [{"does": "The lamp goes out."}]


@pytest.mark.parametrize("meant", [_struck, _great, _height, _elsewhere, _later, _unsaid, _fire])
def test_what_the_paper_wants_is_no_hit(film, meant):
    falls_dark(film); meant(film.script); segs = PF.segments(film.script, film.v); struck = {k for k, (a, b) in enumerate(PF.shot_times(film.script, film.v)) if any(a <= t < b for t in PF.strikes(film.script, film.v))}
    assert SJ.wanted(film.script, segs, BAD, struck); assert SJ.wanted(film.script, segs, 1, struck) == ("" if meant in (_struck, _great, _height, _fire) else "another place or hour")


def test_a_strike_keeps_its_dark_shot(film):
    falls_dark(film); _struck(film.script); film.join(); assert film.hits() == [] and film.p["shot_jumps"]["wanted"] == 1


@pytest.mark.parametrize("side", ["head", "tail"])
def test_a_flash_back_at_a_join_is_found_and_gone(film, side):
    flashes(film, 3, side); before = open(os.path.join(film.wd, "voice.wav"), "rb").read(); out = film.join(); (h,) = film.hits(); assert (h["what"], h["side"], h["count"], h["did"]) == ("flash back", side, 3, "cut")
    got = read(out); assert len(got) == SHOTS * LONG; mine = got[BAD * LONG:(BAD + 1) * LONG]; assert max(far(x, painting(BAD)) for x in mine) < 8 < far(film.pics[0][0], painting(BAD))
    for k in (0, 1, 3, 4): assert all(far(a, b) < 6 for a, b in zip(got[k * LONG:(k + 1) * LONG:11], film.pics[k][::11]))      # every other shot begins where it began
    assert all(far(a, b) < 3 for a, b in (zip(mine[14:], film.pics[BAD][14:]) if side == "head" else zip(mine[:31], film.pics[BAD][:31])))      # and the rest of this one stands at its second
    assert max(sum(far(a, b) < .2 for a, b in zip(mine[k:], mine[k + 1:k + 4])) for k in range(40)) <= 2; assert open(os.path.join(film.wd, "voice.wav"), "rb").read() == before


def test_a_flash_too_long_to_cut_away_is_only_noted(tmp_path, monkeypatch):
    film = Film(tmp_path, monkeypatch, long=60); film.script["painted"]["shots"][BAD]["flow"]["place"] = "the roof"; flashes(film, 13); before = copy.deepcopy(film.pics); out = film.join(); (h,) = film.hits(); assert h["did"] == "noted" and h["count"] == 13 and "mends" not in film.p["shot_jumps"]
    assert far(film.shot(out, BAD)[3], before[0][3]) < 6; assert WS.lines(film.p, film.script) and any("second 4" in x for x in WS.lines(film.p, film.script))


@pytest.mark.parametrize("n, did", [(13, "cut"), (14, "noted")])
def test_between_two_shots_of_one_place_a_longer_flash_is_cut_away_too(tmp_path, monkeypatch, n, did):
    film = Film(tmp_path, monkeypatch, long=60); flashes(film, n); out = film.join(); (h,) = film.hits(); assert (h["count"], h["did"]) == (n, did)
    got = film.shot(out, BAD); assert len(got) == 60 and (max(far(x, painting(BAD)) for x in got) < 8) == (did == "cut")


@pytest.mark.parametrize("why", ["bridge", "strike", "light", "late cut"])
def test_what_looks_like_a_flash_back_and_is_none(film, why):
    flashes(film, 3)
    if why == "bridge": film.script["painted"]["plans"][BAD]["bridge"] = {"kind": "dust", "secs": .2}
    if why == "strike": film.script["painted"]["shots"][BAD]["layers"] = [{"piece": "hit", "t0": .1}]
    if why == "light": film.pics[BAD][:3] = [np.clip(x.astype(int) + 70, 0, 255).astype(np.uint8) for x in [moving(painting(BAD), n) for n in range(3)]]
    if why == "late cut": film.pics[BAD][:3] = [film.pics[BAD - 1][-1]] * 3      # the shot before goes on three pictures longer: one jump
    film.join(); assert film.hits() == []


def test_sixty_pictures_a_second_are_read_by_half_and_counted_whole(tmp_path, monkeypatch):
    film = Film(tmp_path, monkeypatch, fps=60, long=90); flashes(film, 7); out = film.join(); (h,) = film.hits(); assert (h["count"], h["did"]) == (7, "cut"); got = film.shot(out, BAD); assert len(got) == 90 and max(far(x, painting(BAD)) for x in got) < 8


def test_a_film_without_a_hit_is_joined_as_before(film, monkeypatch, setting):
    setting("SHOT_JUMPS_ON", "FALSE"); first = open(film.join(), "rb").read(); setting("SHOT_JUMPS_ON", "TRUE"); film.p.pop("shot_jumps", None)
    monkeypatch.setattr(SJ, "recut", lambda *a: pytest.fail("nothing is made anew")); assert open(film.join(), "rb").read() == first and film.p["shot_jumps"] == {"shots": SHOTS, "wanted": 0, "hits": []} and not glob.glob(os.path.join(film.wd, "*.jump*"))


def test_switched_off_nothing_is_called(film, monkeypatch, setting):
    setting("SHOT_JUMPS_ON", "FALSE"); monkeypatch.setattr(SJ, "measure", lambda *a, **k: pytest.fail("measured")); falls_dark(film); film.join(); assert "shot_jumps" not in film.p and film.kept == []
    SJ.short("F", {}, [{"secs": 1, "fps": 30}], film.script, film.v, film.wd, "x.mp4"); film.p["shot_jumps"] = {"hits": [{"did": "named", "at": 3}]}; assert SJ.named(film.p, []) == []


def test_it_ships_switched_on(): assert core.DEFAULTS["SHOT_JUMPS_ON"][0] == "TRUE"


def test_a_broken_measure_stops_no_film(film, monkeypatch):
    said = []; monkeypatch.setattr(SJ, "log", lambda words, level="INFO", ep="": said.append((level, words))); monkeypatch.setattr(SJ, "measure", lambda *a, **k: 1 / 0); falls_dark(film)
    out = film.join(); assert len(read(out)) == SHOTS * LONG and [x[0] for x in said] == ["WARN"] and film.p["shot_jumps"]["failed"] == "ZeroDivisionError"


def test_a_second_visit_mends_nothing_again(film, monkeypatch):
    falls_dark(film); first = open(film.join(), "rb").read(); rec = copy.deepcopy(film.p["shot_jumps"]); monkeypatch.setattr(SJ, "measure", lambda *a, **k: pytest.fail("measured twice"))
    assert open(film.join(), "rb").read() == first and film.p["shot_jumps"] == rec      # the same machine
    for f in glob.glob(os.path.join(film.wd, "silent.mp4.scenes", "*.j*.mp4")): os.remove(f)
    assert open(film.join(), "rb").read() == first and film.p["shot_jumps"] == rec      # a fresh one: only the first pieces are kept


def test_a_job_killed_before_it_was_kept_begins_again_from_the_first_pieces(film, monkeypatch):
    falls_dark(film); first = open(film.join(), "rb").read(); film.p.pop("shot_jumps"); assert open(film.join(), "rb").read() == first


def test_a_film_that_had_its_sound_before_is_not_touched(film, monkeypatch):
    monkeypatch.setattr(SJ, "measure", lambda *a, **k: pytest.fail("measured")); film.p["filmed"] = 0; falls_dark(film); film.join(); assert "shot_jumps" not in film.p


@pytest.mark.parametrize("room", [True, False])
def test_what_no_pull_helps_is_named_to_the_one_mend_where_the_money_holds_it(film, monkeypatch, setting, room):
    setting("STRANGER_MENDS_ON", "TRUE"); asked = []; monkeypatch.setattr(CF, "_fits", lambda p, need, after: asked.append(need) or room); monkeypatch.setattr(SJ, "pull", lambda d: None); falls_dark(film); film.join(); (h,) = film.hits(); assert len(asked) == 1 and asked[0] > 0
    assert h["did"] == ("named" if room else "noted") and ("money" in h.get("why", "")) is not room; got = SJ.named(film.p, [{"second": 1.0}]); assert len(got) == 1 + room
    took = []; film.p["eye"] = {"seen": {}, "first": {"moments": []}, "first_sha": "x", "state": "kept"}      # eyemend's own round takes it up
    with open(os.path.join(film.wd, "film.mp4"), "wb") as f: f.write(b"x")
    monkeypatch.setattr(EYE, "_mend", lambda p, s, v, wd, faults: took.extend(faults)); monkeypatch.setattr(EYE, "_held", lambda *a: None); monkeypatch.setattr(EYE, "_done", lambda *a: None); EYE._step(film.p, film.script, film.v, film.wd)
    assert [x["wrong"] for x in took] == [SJ.WRONG] * room and all(BAD * 1.5 < x["second"] < BAD * 1.5 + 1 for x in took); film.p["eye"]["grave_days"] = 1; assert SJ.named(film.p, []) == []      # once


def test_a_mend_that_was_spent_is_not_asked_for(film, monkeypatch, setting):
    setting("STRANGER_MENDS_ON", "TRUE"); film.p["eye"] = {"done": True}; monkeypatch.setattr(CF, "_fits", lambda *a: pytest.fail("no money is asked")); monkeypatch.setattr(SJ, "pull", lambda d: None); falls_dark(film); film.join(); assert film.hits()[0]["did"] == "noted"


def test_a_pull_that_does_not_help_is_taken_back(film, monkeypatch, setting):
    setting("STRANGER_MENDS_ON", "FALSE"); monkeypatch.setattr(SJ, "pull", lambda d: [1.0, 1.0, 1.0]); falls_dark(film); out = film.join(); (h,) = film.hits(); assert h["did"] == "noted" and "mends" not in film.p["shot_jumps"] and far(film.shot(out, BAD)[20], film.pics[BAD][20]) < 6


def test_the_short_goes_the_same_road(film, monkeypatch):
    flashes(film, 3); film.pics = [[cv2.resize(x, (180, 320)) for x in q] for q in film.pics]; out = os.path.join(film.wd, "short.mp4"); write(out, [x for q in film.pics for x in q]); p = {"ep": "SH1"}
    ups = [dict(P, w=1080, h=1920, at=k) for k, P in enumerate(copy.deepcopy(film.script["painted"]["plans"]))]; SJ.short("SCJUMP", p, ups, film.script, film.v, film.wd, out)
    (h,) = p["shot_jumps"]["hits"]; assert (h["did"], h["count"]) == ("cut", 3); got = read(out); assert len(got) == SHOTS * LONG and max(far(x, cv2.resize(painting(BAD), (180, 320))) for x in got[BAD * LONG:(BAD + 1) * LONG]) < 9


def test_the_short_and_the_record_are_joined_to_it():
    run = inspect.getsource(SC._run); assert run.index("PC.draw(") < run.index("SJ.short(lid, p, ups, script, voice, src, silent)") < run.index('SF._store(one, "silent"'); assert 'more["shot_jumps"] = p["shot_jumps"]' in inspect.getsource(CF.record)


def test_a_file_without_a_plan_is_looked_at_with_guessed_cuts(film, tmp_path):
    falls_dark(film); f = tmp_path / "all.mp4"; write(f, [x for q in film.pics for x in q]); got = SJ.found(f); assert [round(x[0], 1) for x in got] == [BAD * LONG / FPS]
