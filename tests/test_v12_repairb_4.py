"""v12 B7b step 4 - the paid repair buys one picture a scene, only where it is seen (DESIGN_B7b step 4, issue 207); the last sentence of a place
scene's request is never cut (issue 208). A picture under a clip that exists is bought only together with that clip, once; a missing picture is
bought as before. A request that ends with anim.NOBODY is cut BEFORE it, never through it; every other request is cut as today."""
import os
import pytest
from whatifs import core, episode as EP, media as MD, anim as AN, atmosphere as AT
from whatifs.core import S

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

@pytest.fixture
def paid(monkeypatch):
    out = []
    monkeypatch.setattr(MD, "still", lambda *a, **k: (out.append("still"), ("x.jpg", ""))[1])
    monkeypatch.setattr(MD, "animate", lambda *a, **k: (out.append("clip"), "x.mp4")[1])
    return out

def _shots(): return [{"type": "kling", "prompt": "a hall at night"}, {"type": "still", "prompt": "a door"}, {"type": "still", "prompt": "a window"}]
def _units(): return [{"text": "The hall is dark."}, {"text": "A door opens."}, {"text": "The window is open."}]

def _job(files, shots=None):
    job = EP.Job(ep="EPB7B4", out=core.WORK, files=files, shots=shots or _shots(), units=_units(), fps=30); job.render_all = lambda: None
    return job

def _files(img=(0, 1, 2), clips=(0,), missing=()):
    return {"img": {i: f"img{i:03d}.jpg" for i in img}, "clips": {i: f"clip{i:03d}.mp4" for i in clips}, "anchors": sorted(set(img) | set(missing)),
            "missing": list(missing), "urls": {}}

def _budget():
    lock = str(S("STYLE_LOCK") or "").strip(); sw = AN.style_words()
    return S("IMAGE_PROMPT_MAX_CHARS", int) - (len(lock) + 2) - (len(sw) + 2), lock, sw        # tests/test_v12_floor.py 128: what media.still gives the cut

def test_an_artifact_on_a_clip_buys_one_picture_and_one_clip(paid):
    _job(_files()).repair_assets({"vision_artifact"}, [0], 999)
    assert paid == ["still", "clip"], paid                                                       # HEAD: still, still, clip - two pictures for one repair

def test_a_mismatch_on_a_clip_that_stays_buys_nothing(paid):
    _job(_files()).repair_assets({"vision_mismatch"}, [0], 999)
    assert paid == [], paid                                                                      # HEAD: one still under a clip that still shows the old one

def test_a_mismatch_on_a_still_is_bought_as_before(paid):
    _job(_files()).repair_assets({"vision_mismatch"}, [1], 999)
    assert paid == ["still"], paid

def test_a_missing_picture_under_a_clip_is_still_bought(paid):
    _job(_files(img=(1, 2), missing=(0,))).repair_assets(set(), [], 999)
    assert paid == ["still"], paid                                                               # its clip stays; the missing picture is bought

def test_a_scene_under_a_clip_goes_the_same_road(monkeypatch, paid):
    asked = []
    monkeypatch.setattr(AN, "start_frame", lambda shot, path, ep, out, seed=None, **k: (asked.append(path), (path, "google"))[1])
    monkeypatch.setattr(AN, "clip_request", lambda shot, line: "move")
    shots = _shots(); shots[0]["anim"] = {"slot": 1, "world": "place"}
    _job(_files(), shots).repair_assets({"vision_artifact"}, [0], 999)
    assert len(asked) == 1 and paid == ["clip"], (asked, paid)                                   # ANIM.start_frame asked once (HEAD: twice)

def test_a_scene_that_borrows_a_clips_picture_is_repaired_as_before(paid):
    _job(_files(img=(0, 2))).repair_assets({"vision_mismatch"}, [1], 999)
    assert paid == ["still"], paid                                                               # scene 1 shows scene 0's picture: that picture is re-made, as today

def test_a_long_place_request_keeps_its_last_sentence():
    mx = _budget()[0]
    p = ("w " * 900)[:1600 - len(AN.NOBODY) - 2].rstrip() + ". " + AN.NOBODY; p = ("w" * (1600 - len(p))) + p
    assert len(p) == 1600 and len(p) > mx, (len(p), mx)
    out = AT.with_directive(p, mx, keep=AN.NOBODY)
    assert out.endswith(AN.NOBODY) and out.count(AN.NOBODY) == 1 and len(out) <= mx, (len(out), mx)     # HEAD: p[:mx] - the sentence cut through

def test_a_long_request_without_it_is_cut_as_before():
    mx = _budget()[0]; p = "a place " * 300
    assert AT.with_directive(p, mx, keep=AN.NOBODY) == p.rstrip()[:mx] == AT.with_directive(p, mx)

def test_a_request_that_fits_is_not_touched():
    p = "A meteor over a city. " + AN.NOBODY
    assert AT.with_directive(p, 1800, keep=AN.NOBODY) == AT.with_directive(p, 1800) and AT.with_directive(p, 1800).startswith(p)

def test_media_still_sends_the_last_sentence_of_a_long_scene(monkeypatch, tmp_path):
    sent = []
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True); monkeypatch.setattr(MD, "cost", lambda *a, **k: None)
    monkeypatch.setattr(MD, "fal_run", lambda model, args: (sent.append(args["prompt"]), {"images": [{"url": "https://x.invalid/i.jpg"}]})[1])
    monkeypatch.setattr(MD, "_dl", lambda url, path: None)
    shot = {"prompt": "A long empty corridor of an old school with lockers " * 40, "anim": {"world": "place"}}
    text = AN.picture_request(shot, "line")                                                      # anim's own function (anim.py 155-161), never a typed string
    mx, lock, sw = _budget()
    assert AN.place_scene(shot) and text.endswith(AN.NOBODY) and len(text) > mx
    MD.still(text, str(tmp_path / "i.jpg"), "EPB7B4")
    assert len(sent) == 1 and sent[0].count(AN.NOBODY) == 1 and len(sent[0]) <= S("IMAGE_PROMPT_MAX_CHARS", int), (len(sent[0]),)
    assert not lock or sent[0].count(lock) == 1                                                  # media.still 109-113 put the lock and the look words back behind it
    assert not sw or sent[0].count(sw) == 1

# ---------------- FIX-B7b-2: CODEREVIEW_B7b_1 5 (a)
def test_a_request_that_fits_with_no_room_for_the_directive_is_not_touched():
    mx = _budget()[0]; p = "w" * (mx - 10 - len(AN.NOBODY) - 2) + ". " + AN.NOBODY      # mx - 40 < len(p) <= mx: no room for the directive, nothing to cut
    assert mx - 40 < len(p) <= mx, (len(p), mx)
    assert AT.with_directive(p, mx, keep=AN.NOBODY) == p
