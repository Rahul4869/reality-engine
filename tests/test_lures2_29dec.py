"""The three lures fixed on 29 Dec 2026: ffmpeg bait clip from the sets job, all six upright camera moves, and phone-size colour contrast for loud covers."""
import copy, datetime as dt, json, os

import numpy as np
import pytest
from PIL import Image, ImageDraw

from whatifs import core

NOW = dt.datetime(2026, 12, 26, 14, 0, tzinfo=dt.timezone.utc)


def _seed_bait_film(fid="F1"):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(hours=2)), "id": fid, "kind": "setfilm", "format": "comic",
                                      "title": "A film", "yt_id": "vid" + fid, "status": "POSTED", "file": ""}])
    return fid


def test_setjob_runs_the_real_bait_cut_and_store_before_scenecut(tmp_path, monkeypatch):
    from whatifs import baitclip as BC, comicfilm as CF, judgejob as JJ, publicdoor as DOOR, scenecut as SC, setfilm as SF, setplan as SPL, shorts2 as SH
    fid = _seed_bait_film(); core.set_setting("BAIT_CLIP_ON", "TRUE")
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "public"))
    monkeypatch.setattr(JJ, "can_look", lambda: True)
    monkeypatch.setattr(BC, "at_slot", lambda now=None: True)
    monkeypatch.setattr(BC, "pick", lambda *a, **k: {"t0": 0.0, "t1": 1.0, "seconds": 1.0, "peak_at": 1.0})
    monkeypatch.setattr(BC, "_load_paper", lambda f, wd: {"title": "A film", "lines": [{"say": "x"}], "paper": {"title": "A film", "dare": {"claim": "C", "ask": "A?"}}})
    monkeypatch.setattr(BC, "_post", lambda *a, **k: {"instagram": "ig1", "facebook": "fb1"})
    monkeypatch.setattr(SF, "due", lambda now: "scene")
    monkeypatch.setattr(SC, "due", lambda now: fid)
    order = []

    def back(f, wd, what):
        if what == "film":
            os.makedirs(wd, exist_ok=True)
            open(os.path.join(wd, "film.mp4"), "wb").write(b"film")
            order.append("film")
            return True
        return False

    def render(src, out, *a, **k):
        open(out, "wb").write(open(src, "rb").read()[:100])
        order.append("bait")
        return out

    monkeypatch.setattr(BC, "_back", back)
    monkeypatch.setattr(BC, "render", render)
    monkeypatch.setattr(SC, "run", lambda *a, **k: order.append("scene") or {"ok": True})
    monkeypatch.setattr(CF, "due", lambda now: False)
    monkeypatch.setattr(SH, "time_left_min", lambda: 30.0)
    out = SF.run(NOW)
    assert out == {"ok": True} and order == ["film", "bait", "scene"]
    assert "bait" in SF._rows({"id": fid})
    meta = os.path.join(BC.WORK, f"{fid}_bait", "bait.json")
    assert os.path.isfile(meta) and json.load(open(meta, encoding="utf-8"))["chosen"]["seconds"] == 1.0
    assert os.path.isfile(os.path.join(BC.WORK, f"{fid}_bait", "bait.mp4"))


def test_setjob_without_ffmpeg_cuts_no_bait_and_still_runs_scenecut(monkeypatch):
    from whatifs import baitclip as BC, comicfilm as CF, judgejob as JJ, scenecut as SC, setfilm as SF, shorts2 as SH
    fid = _seed_bait_film("F2"); core.set_setting("BAIT_CLIP_ON", "TRUE")
    monkeypatch.setattr(JJ, "can_look", lambda: False)
    monkeypatch.setattr(SF, "due", lambda now: "scene")
    monkeypatch.setattr(SC, "due", lambda now: fid)
    order = []
    monkeypatch.setattr(BC, "render", lambda *a, **k: order.append("bait"))          # never reached without ffmpeg
    monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: order.append("cut"))
    monkeypatch.setattr(SC, "run", lambda *a, **k: order.append("scene") or {"ok": True})
    monkeypatch.setattr(CF, "due", lambda now: False)
    monkeypatch.setattr(SH, "time_left_min", lambda: 30.0)
    SF.run(NOW)
    assert order == ["scene"] and "bait" not in SF._rows({"id": fid})


def test_setjob_leaves_bait_when_less_than_six_minutes_are_left(monkeypatch):
    from whatifs import baitclip as BC, comicfilm as CF, scenecut as SC, setfilm as SF, shorts2 as SH
    fid = _seed_bait_film("F3")
    called = []
    monkeypatch.setattr(BC, "tick", lambda *a, **k: called.append("tick"))
    monkeypatch.setattr(BC, "due", lambda now: fid)      # a clip waits: only the job's clock holds it back
    monkeypatch.setattr(SF, "due", lambda now: "scene")
    monkeypatch.setattr(SC, "due", lambda now: fid)
    monkeypatch.setattr(SC, "run", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(CF, "due", lambda now: False)
    monkeypatch.setattr(SH, "time_left_min", lambda: 5.0)
    SF.run(NOW)
    assert called == []


def test_sets_tick_dispatches_when_only_a_bait_clip_is_due(monkeypatch):
    from whatifs import baitclip as BC, builds as BLD, manage as MG, setfilm as SF
    sent = []
    monkeypatch.setattr(BLD, "dispatch", lambda w, i: sent.append((w, i)) or True)
    monkeypatch.setattr(MG, "paused", lambda: False)
    monkeypatch.setattr(SF, "due", lambda now: "")
    monkeypatch.setattr(BC, "due", lambda now: "F1")
    for k, v in (("SET_ON", "FALSE"), ("COMIC_ON", "FALSE"), ("SCENE_ON", "FALSE"), ("LONG_ALONE", ""), ("SET_LAST_DISPATCH", "")):
        core.set_setting(k, v)
    assert SF.start(NOW) is True and sent == [("special.yml", {"kind": "set"})]
    core.set_setting("SET_LAST_DISPATCH", core.iso(NOW))
    assert SF.start(NOW + dt.timedelta(hours=1)) is False and len(sent) == 1


def _cam(word, **extra):
    from whatifs import paintplan as PP
    s = {"camera": word, "secs": 3, "layers": [{"alive": "a", "at": "centre"}], **extra}
    return s, PP._make_cam(s, word, 3, 0, s.get("hits"))


def test_upright_keeps_all_six_camera_moves_with_portrait_keys():
    from whatifs import paintcut as PC, paintplan as PP
    cases = {"punch": {"hits": [{"t": 1, "what": "thud"}]},
             "follow": {"layers": [{"poses": ["a", "b"], "when": [0, 2], "at": ["left", "right"]}]},
             "reveal": {"look_at": [.6, .4]}, "dive": {"look_at": [.6, .4]},
             "rise": {"look_at": [.6, .4]}, "lean": {"look_at": [.6, .4]}}
    assert set(cases) == set(PP.NEW_CAMERAS)
    for word, extra in cases.items():
        s, c = _cam(word, **extra)
        got = PC._cam({"cam": c, "secs": 3}, s)
        assert got.get("word") == word and got.get("keys"), word
        zmax = max(k[3] for k in got["keys"])
        if word in ("dive", "reveal"):
            assert zmax >= 1.3, (word, zmax)
        for k in got["keys"]:
            assert k[1] >= 0 and k[1] <= 1 and k[2] >= 0 and k[2] <= 1, (word, k)


def test_upright_follow_pans_vertically_beside_the_held_being():
    from whatifs import paintcut as PC
    s, c = _cam("follow", layers=[{"poses": ["a", "b"], "when": [0, 2], "at": [[0.2, 0.5], [0.8, 0.5]]}])
    got = PC._cam({"cam": c, "secs": 3}, s)
    keys = got.get("keys") or []
    assert got.get("word") == "follow" and len(keys) >= 2
    assert all(abs(k[1] - 0.5) < 1e-6 for k in keys), keys
    assert abs(keys[-1][2] - keys[0][2]) > 0.09, keys
    assert max(k[3] for k in keys) <= 1.2, keys


def test_upright_look_at_actually_moves_between_first_and_last_frame(tmp_path):
    from whatifs import paintcut as PC, paintlive as PL, paintshot as PS
    pic = str(tmp_path / "quad.png")
    im = Image.new("RGB", (1080, 1920), (30, 30, 30)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 540, 960), fill=(255, 40, 40)); d.rectangle((540, 0, 1080, 960), fill=(40, 255, 40))
    d.rectangle((0, 960, 540, 1920), fill=(40, 40, 255)); d.rectangle((540, 960, 1080, 1920), fill=(255, 255, 40))
    im.save(pic)
    for word in ("reveal", "dive"):
        s, c = _cam(word, look_at=[.75, .75])
        got = PC._cam({"cam": c, "secs": 3}, s)
        P = PS.film([PS.place(pic)], secs=3, w=1080, h=1920, fps=30, camera=got)
        layers = PL.stage(P, str(tmp_path))
        first, last = PL.draw(P, layers, 0).astype(float), PL.draw(P, layers, 89).astype(float)
        assert np.abs(first - last).mean() > 10, word
        assert (np.abs(first - last).max(axis=2) > 30).mean() > .3, word


def test_order_names_colours_and_states_opposite_light_and_colour():
    from whatifs import loudcover as LC
    assert "being_colour" in LC.TEMPLATE and "behind_colour" in LC.TEMPLATE
    idea = {"moment": "a move", "hero_does": "does it", "hero_face": "grins", "thing_giant": "a ball",
            "other": "", "sky_and_colours": "blue water", "being_colour": "cold blue coat",
            "behind_colour": "warm orange wall", "word": "", "in_the_air": ["a", "b", "c", "d"], "from_line": 0}
    script = {"title": "T", "paper": {"people": [{"name": "hero", "looks": "a red coat"}]}}
    text = LC.order(idea, script)
    for must in ("being_colour: cold blue coat", "behind_colour: warm orange wall",
                 "opposite light and colour", "warm against cold", "dark against bright"):
        assert must in text, must


def _boxed_picture(path, bg, fg):
    im = Image.new("RGB", (1280, 720), bg); d = ImageDraw.Draw(im)
    d.rectangle((100, 100, 500, 620), fill=fg); im.save(path); return path


def test_measure_at_phone_size_fails_blue_on_blue_and_passes_orange(tmp_path):
    from whatifs import loudcover as LC
    layout = {"canvas": [1280, 720], "elements": [{"kind": "figure", "id": "hero", "box": [100, 100, 400, 520]}]}
    idea = {"being_colour": "cold blue coat", "behind_colour": "warm orange wall"}
    bad = _boxed_picture(str(tmp_path / "bad.jpg"), (30, 90, 210), (40, 100, 220))
    faults, facts = LC.measure(bad, idea=idea, layout=layout)
    assert any(why.startswith("the background must be the opposite colour:") and "cold blue coat" in why and "warm orange wall" in why for _, why in faults)
    assert facts["contrast"] < 25
    good = _boxed_picture(str(tmp_path / "good.jpg"), (240, 130, 20), (40, 100, 220))
    faults, facts = LC.measure(good, idea=idea, layout=layout)
    assert not any(code == "contrast" for code, _ in faults) and facts["contrast"] >= 25


def test_measure_contrast_compares_mean_colours_of_box_and_ring_at_phone_size(tmp_path):
    from whatifs import loudcover as LC
    path = str(tmp_path / "mix.jpg")
    im = Image.new("RGB", (1280, 720), (30, 90, 210)); d = ImageDraw.Draw(im)
    for x in range(0, 1280, 256): d.rectangle((x, 0, x + 128, 720), fill=(240, 130, 20))
    im.save(path)
    idea = {"being_colour": "cold blue coat", "behind_colour": "warm orange wall"}
    faults, facts = LC.measure(path, idea=idea)
    assert any(c == "contrast" and "cold blue coat" in why and "warm orange wall" in why for c, why in faults), (faults, facts)
    assert facts["contrast"] < 25, facts


def test_pick_keeps_a_contrast_only_cover_after_its_one_more_try(tmp_path):
    from whatifs import loudcover as LC
    path = _boxed_picture(str(tmp_path / "contrast.jpg"), (240, 130, 20), (40, 100, 220))
    c = {"n": 1, "path": path, "faults": [("contrast", "the background must be the opposite colour: cold blue coat against warm orange wall")],
         "facts": {"brightness": 150.0, "saturation": 0.8},
         "idea": {"moment": "a move", "thing_giant": "a ball", "from_line": 0, "word": ""}}
    out = LC.pick([c], str(tmp_path / "out"))
    assert [os.path.basename(x) for x in out] == ["cover1.jpg"] and os.path.isfile(out[0])
    other = dict(c, n=2, faults=[("shape", "the loud cover is 720 x 1280, not 16:9")])
    assert LC.pick([other], str(tmp_path / "other")) == []


def test_opposite_colour_repeat_asks_once_only_with_room(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, loudcover as LC, sellers as SL, setfilm as SF
    p = {"id": "EP1"}; orders, pays = [], []
    monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: False)
    monkeypatch.setattr(CF, "_sent", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_back_in", lambda *a, **k: None)
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: pays.append(a))
    idea = {"moment": "a move", "hero_does": "does it", "hero_face": "grins", "thing_giant": "a ball",
            "other": "", "sky_and_colours": "orange", "being_colour": "cold blue coat", "behind_colour": "warm orange wall",
            "word": "", "in_the_air": ["a", "b", "c", "d"], "from_line": 0, "box": [0.1, 0.1, 0.5, 0.85]}
    script = {"title": "T", "lines": [], "paper": {"people": [{"name": "hero", "looks": "a red coat"}]}}

    def buy(kind, text, ep, path, refs=None):
        orders.append(text)
        bg = (240, 130, 20) if "the background must be the opposite colour:" in text else (30, 90, 210)
        _boxed_picture(path, bg, (40, 100, 220))

    monkeypatch.setattr(SL, "buy", buy)
    first, stop = LC._buy_one(p, script, str(tmp_path), None, 1, idea, "loudcover1", "loud1.jpg")
    assert not stop and len(orders) == 1 and any(code == "contrast" for code, _ in first["faults"])
    why = "; ".join(w for _, w in first["faults"])
    again, stop = LC._buy_one(p, script, str(tmp_path), None, 1, idea, "loudcover1b", "loud1b.jpg", why)
    assert not stop and len(orders) == 2 and any(code == "contrast" for code, _ in again["faults"]) is False
    assert "the background must be the opposite colour:" in orders[-1]
    assert "cold blue coat" in orders[-1] and "warm orange wall" in orders[-1]
    assert len(pays) == 2

    monkeypatch.setattr(CF, "_pays", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no room")))
    before = len(orders)
    none, stopped = LC._buy_one(p, script, str(tmp_path), None, 2, idea, "loudcover2", "loud2.jpg", why)
    assert none is None and stopped and len(orders) == before


def test_a_colour_fault_alone_buys_no_extra_idea_and_fills_the_second_cover(tmp_path):
    from whatifs import loudcover as LC
    clean = _boxed_picture(str(tmp_path / "clean.jpg"), (240, 130, 20), (40, 100, 220))
    soft = _boxed_picture(str(tmp_path / "soft.jpg"), (40, 100, 220), (240, 130, 20))
    a = {"n": 1, "path": clean, "faults": [], "facts": {}, "idea": {"from_line": 1, "moment": "a", "thing_giant": "gate"}}
    b = {"n": 2, "path": soft, "faults": [("contrast", "the background must be the opposite colour: blue against blue")], "facts": {}, "idea": {"from_line": 4, "moment": "b", "thing_giant": "wave"}}
    assert not LC._two([a, b]) and LC._two([a, b], noted=True)      # the second try is still asked; no fourth idea is bought for it
    assert not LC._two([a, dict(b, faults=[("brightness", "dark")])], noted=True)
    assert len(LC.pick([a, b], str(tmp_path / "out"), "F1")) == 2
