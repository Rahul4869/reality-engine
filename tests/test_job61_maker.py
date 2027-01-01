"""JOB 61, THE MAKER (24 Dec 2026): the long film of a set is made as a Short's shots are made, wide: takes, near, flip, light, layers and cut files (storytake, storylayer, storycut), every maker's money counted
(storypics._counted), the month's hold (governor.film_holds), the Shorts' own colours, sound and voice check. Offline only, nothing is paid (WI_FAKE=1)."""
import json, os, subprocess
import pytest
from whatifs import governor as G, setfilm as SF, setplan as SPL, storylayer as LAY, storypics as PICS, storyrun as STR, storyshort as ST


def _png(path, left=(0, 0, 255), right=(255, 0, 0), w=1360, h=768):
    import cv2, numpy as np
    im = np.zeros((h, w, 3), np.uint8); im[:, : w // 2] = left; im[:, w // 2:] = right; cv2.imwrite(path, im); return path

def _clip(path, colour, secs=1.0):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={colour}:s=1280x720:d={secs}:r=30", "-c:v", "libx264", "-pix_fmt", "yuv420p", path], check=True, timeout=60); return path

def _frame(path, at=0.2):
    import cv2
    c = cv2.VideoCapture(path); c.set(cv2.CAP_PROP_POS_MSEC, at * 1000); ok, im = c.read(); c.release(); assert ok, path; return im

def _shot(**kw): return {"seconds": 1.0, "start": "a picture", "end": "", "act": "", "camera": "wide, still", "hero": False, "figures": [], "place": "P", "from": "", "back": False, "clip": False, "beside": "", "view": ["whole", "whole"], **kw}

@pytest.fixture
def wd(tmp_path):
    _png(str(tmp_path / "p001.png")); _clip(str(tmp_path / "c004.mp4"), "green"); return str(tmp_path)

def _film(shots):
    fs = {"id": "set-test", "beats": [{"shots": shots, "lines": [], "sound": {}}]}; t, clock = 0.0, []
    for x in shots: clock.append({"beat": 1, "start": t, "end": t + x["seconds"]}); t += x["seconds"]
    return {"id": "set-test", "film": {"script": fs, "title": "What If A Test Film Ran?"}}, clock


def test_a_shot_that_stands_on_an_earlier_picture_is_mirrored_or_at_night_and_wide(wd):
    p, clock = _film([_shot(), _shot(same=1, take="picture", flip=True), _shot(same=1, take="picture", light="night")])
    one, flip, night = (_frame(SF._cut(p, k, clock, [], wd, {}, "SF1")) for k in (1, 2, 3))
    assert one.shape[:2] == flip.shape[:2] == (1080, 1920) and (LAY.W, LAY.H) == (1080, 1920)      # wide inside, and a Short's size again after it
    assert one[540, 200][2] > 200 and one[540, 1700][0] > 200 and flip[540, 200][0] > 200 and flip[540, 1700][2] > 200      # red on the left of the picture, blue on its right: the mirror turns them round
    assert night.mean() < one.mean() - 10

def test_a_clip_held_shows_its_last_frame_and_a_clip_again_starts_it_anew(wd):
    _clip(os.path.join(wd, "c004.mp4"), "green", 1.0)
    p, clock = _film([_shot(), _shot(same=1), _shot(same=1), _shot(clip=True, hero=True, figures=["YOU"]), _shot(same=4, take="held"), _shot(same=4, take="again")])
    ends = {}; files = [SF._cut(p, k, clock, [], wd, ends, "SF1") for k in range(1, 7)]
    held, again = _frame(files[4], 0.5), _frame(files[5], 0.1)
    assert held[540, 960][1] > 100 and again[540, 960][1] > 100 and ends[5] == pytest.approx(ends[4]) and held.shape[:2] == (1080, 1920)
    assert abs(int(held[540, 960][1]) - int(_frame(files[3], 0.5)[540, 960][1])) <= 6      # 1 Jan 2027: in the clip's own colour, not a darker one

def test_a_shot_laid_together_by_code_is_laid_wide(wd, monkeypatch):
    seen = {}
    def film(lay, base, secs, planned, out, fps=30): seen.update(size=(LAY.W, LAY.H), base=base); return _clip(out, "white", secs)
    monkeypatch.setattr(LAY, "film", film)
    p, clock = _film([_shot(), _shot(same=1, layers={"ground": "", "view": [{"t": 0, "at": [0.5, 0.5], "zoom": 1.0}], "pieces": []})])
    got = _frame(SF._cut(p, 2, clock, [], wd, {}, "SF1")); assert seen["size"] == (1920, 1080) and seen["base"].endswith("p001.png") and got.mean() > 200

def test_its_bought_makers_count_every_picture_and_clip_against_its_own_price(monkeypatch):
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: p = SPL.read(json.load(f))
    fs = p["film"]["script"]; sec = SPL.planned(fs)[-1]["end"]; ep = "SFMONEY"; PICS._FILM.pop(ep, None); by = [SF.WideStandIn(ep, ".")]
    SF.counted(p, ep, by, SPL.drawn(fs)[:3], SPL.clips(fs)[:1], sec); c = PICS._count(ep); most = c["most"]
    m = by[0]; r = SF.price(3, 1, sec, SF._shown(p, sec), writing=False, spoken=True, ep=ep)["lines"]; assert c["st"] is fs and c["asked"] and abs(most - (4 * m._price(m.PICTURE) + 2 * m._price(m.CLIPS[0]))) < 0.01 and most >= r["pictures"] + r["clips"]      # the seller's own prices: never below the price lines
    assert set(c["picture"]) == set(SPL.drawn(fs)[3:]) and set(c["clip"]) == set(range(1, len(ST.shots(fs)) + 1)) - set(SPL.clips(fs)[:1])      # what earlier jobs made costs nothing more, and no other shot is a clip still to come (26 Dec 2026)
    paid = [m._may(m.PICTURE, k) for k in range(1, 40)]; assert None in paid and sum(x for x in paid if x) <= most + 0.01      # the film's own stop holds
    c["gone"].add(("png", m.PICTURE, 77)); assert m._buy(m.PICTURE, 77, "a picture", "png", p=1.0) is None      # an answer that was lost is never bought twice
    PICS._FILM.pop(ep, None)

def test_the_month_holds_the_films_money_before_anything_is_bought_and_lets_it_go_after(monkeypatch, setting):
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: p = SPL.read(json.load(f))
    asked, over = [], []
    monkeypatch.setattr(G, "film_holds", lambda ep, inr: asked.append((ep, inr)) or False); monkeypatch.setattr(G, "film_over", lambda: over.append(1))
    monkeypatch.setattr(SF, "make", lambda *a, **k: pytest.fail("nothing is made while another job holds the money"))
    import whatifs.publicdoor as DOOR; monkeypatch.setattr(DOOR, "may_start", lambda kind, now: (True, ""))
    monkeypatch.setattr(SPL, "keep", lambda *a, **k: None); monkeypatch.setattr(SPL, "current", lambda: dict(p, film=dict(p["film"])))
    got = SF._film(dict(p, film=dict(p["film"])), SF.now_utc()); fs = p["film"]["script"]; sec = SPL.planned(fs)[-1]["end"]
    assert got["waits"].startswith("money") and asked and asked[0][1] == pytest.approx(SF.price(len(SPL.drawn(fs)), len(SPL.clips(fs)), sec, SF._shown(p, sec), writing=False, ep=asked[0][0], **SF.extra(p))["inr"]) and over == [1]

def test_the_voices_are_checked_in_the_finished_file_mixed_once_more_then_held(monkeypatch):
    said = iter([("2 of its 90 lines are missing from the finished file", ""), ("", "ok")]); made = {"path": "x"}; calls = []
    monkeypatch.setattr(STR, "heard", lambda m, units: next(said)); monkeypatch.setattr(SF, "film", lambda p, v, ep, wd, under=0.0: calls.append(under) or {"path": "y"})
    assert SF.heard({}, made, {"units": []}, "SF1", ".") == "ok" and calls == [3.0] and made["path"] == "y"
    monkeypatch.setattr(STR, "heard", lambda m, units: ("its music bed is missing from the finished file", ""))
    with pytest.raises(SF.Held): SF.heard({}, {"path": "x"}, {"units": []}, "SF1", ".")

def test_its_thumbnail_is_the_planners_shot_and_words(monkeypatch):
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: raw = json.load(f)
    p = SPL.read(raw); assert raw["film"]["thumb"] == {"shot": 1, "words": "DON'T BREATHE"}
    assert SF.thumb(dict(p, film=dict(p["film"], thumb=raw["film"]["thumb"]))) == (1, "DON'T BREATHE") and SF.thumb(dict(p, film={k: v for k, v in p["film"].items() if k != "thumb"}))[0] == STR.cover_of(p["film"]["script"])[0]

def test_the_film_is_coloured_and_sounded_by_the_shorts_own_functions(monkeypatch, tmp_path):
    from whatifs import art as ART, render as RN, shortab as AB, storygrade as GRADE, storysound as SS
    calls = {}; rec = lambda name, ret=None: (lambda *a, **k: calls.setdefault(name, []).append((a, k)) or (ret(*a, **k) if callable(ret) else ret))
    monkeypatch.setattr(SS, "track", rec("track", {"path": "bed.wav", "score": {"pulses": []}, "left_out": []})); monkeypatch.setattr(AB, "mix", rec("mix", "mix.wav")); monkeypatch.setattr(SS, "softer", rec("softer", (None, [], "")))
    for mod, n in ((SS, "loud"), (AB, "master"), (SS, "tracks"), (RN, "srt")): monkeypatch.setattr(mod, n, rec(n))
    monkeypatch.setattr(GRADE, "film", rec("grade", 1.3)); monkeypatch.setattr(SF, "_cut", rec("cut", lambda p, k, *a: f"s{k}.mp4")); monkeypatch.setattr(SF.subprocess, "run", rec("run")); monkeypatch.setattr(ART, "compose_thumbnail", rec("thumb", ["cover.jpg"]))
    p, clock = _film([_shot(), _shot(clip=True, hero=True, figures=["YOU"]), _shot(same=1, take="picture", near="his face")])
    for n in ("c002.mp4", "p001.png", "p002.png"): (tmp_path / n).write_bytes(b"x")
    got = SF.film(p, {"clock": clock, "seconds": 3.0, "units": []}, "SF1", str(tmp_path))
    assert calls["track"][0][1]["music"] and calls["softer"] and calls["tracks"] and len(calls["cut"]) == 3 and all(a[5] is calls["cut"][0][0][5] and isinstance(a[5], dict) for a, _k in calls["cut"])      # one dict of ends through all shots (a take held knows where its clip stopped)
    (clips, pics, _wd), _k = calls["grade"][0]; assert [os.path.basename(x) for x in clips] == ["c002.mp4"] and [os.path.basename(x) for x in pics] == ["p001.png", "p002.png"] and got["stems"] and "score" in got
