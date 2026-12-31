"""JOB 19 item 4 (job 15 F2): A JOB FAL ALREADY TOOK IS ASKED AGAIN BEFORE ANYTHING IS BOUGHT ANEW. A picture or clip whose job fal took and may
bill (FalUnsettled) is read again from the same job (media.fal_settle: its status, then its result - no new submit); when it still holds nothing
the asset step gives it up (the final checks judge the film) - never a second purchase. The red cases of job 15 are in
tests/test_duet_outage_fal.py. Real media path against a planted network; fake mode otherwise."""
import os
import pytest
from whatifs import core, media as MD
from tests import duet_outage_kit as K
from tests.test_duet_outage_fal import live, _fal, _paid, QUEUED, DONE_IMG, DONE_CLIP, FAL      # noqa: F401 (the fixture)


def test_a_picture_whose_answer_was_late_is_read_again_and_never_bought_again(live, monkeypatch, tmp_path):
    state = {"done": False}
    def status(): return K.Resp(200, {"status": "COMPLETED" if state["done"] else "IN_QUEUE"})
    net = K.install(monkeypatch, _fal(K.Resp(200, QUEUED), status=status)); K.waits(monkeypatch, clock=True)
    with pytest.raises(MD.FalUnsettled) as ex:
        MD.still("a quiet harbour at dawn", str(tmp_path / "a.jpg"), "EPOUT1", seed="s")
    state["done"] = True
    got = MD.settled(ex.value)
    assert got and os.path.getsize(got[0]) > 0 and got[1] == DONE_IMG["images"][0]["url"], got
    assert net.count(FAL, "POST") == 1 and [r.get("basis") for r in _paid()] == ["unsettled"], (net.calls, _paid())


def test_a_hero_clip_whose_answer_was_late_is_read_again(live, monkeypatch, tmp_path):
    state = {"done": False}
    def status(): return K.Resp(200, {"status": "COMPLETED" if state["done"] else "IN_QUEUE"})
    net = K.install(monkeypatch, _fal(K.Resp(200, QUEUED), status=status, result=K.Resp(200, DONE_CLIP))); K.waits(monkeypatch, clock=True)
    pic = tmp_path / "start.jpg"; MD.fake_image(str(pic), 64, 36, "s")
    from whatifs import clips as CL; monkeypatch.setattr(CL, "shape_ok", lambda out, p: (True, ""))
    with pytest.raises(MD.FalUnsettled) as ex:
        MD.animate("https://v3.fal.media/files/start.jpg", str(pic), "the camera moves", str(tmp_path / "c.mp4"), "EPOUT1", hero=True)
    state["done"] = True
    assert MD.settled(ex.value) == str(tmp_path / "c.mp4") and net.count(FAL, "POST") == 1


def test_a_job_that_cannot_be_read_again_is_never_bought_again(live, monkeypatch, tmp_path):
    """The submit's answer was lost (no address to ask): nothing to read again - None, and no request at all."""
    net = K.install(monkeypatch, _fal(K.timeout)); K.waits(monkeypatch, clock=True)
    with pytest.raises(MD.FalUnsettled) as ex:
        MD.still("a quiet harbour at dawn", str(tmp_path / "b.jpg"), "EPOUT1", seed="s")
    n = len(net.calls)
    assert MD.settled(ex.value) is None and len(net.calls) == n and net.count(FAL, "POST") == 1


def test_the_asset_step_uses_the_job_read_again(monkeypatch, tmp_path):
    """episode._assets: a picture that raised FalUnsettled and settles is used; nothing else is bought."""
    from whatifs import episode as EP
    bought = []
    def still(prompt, path, ep, **k):
        bought.append(prompt); u = MD.FalUnsettled("fal timeout"); MD.fake_image(path, 64, 36, "x"); u.settle = lambda: (path, "https://v3.fal.media/files/p.jpg"); raise u
    monkeypatch.setattr(EP.M, "still", still); K.waits(monkeypatch)
    out = tmp_path / "EPOUT1"; out.mkdir()
    units = [{"text": "one two three four", "start": 0.0, "speaker": "NARRATOR"}]
    files = EP._assets([{"type": "still", "prompt": "a"}], units, str(out), "EPOUT1")
    assert len(bought) == 1 and 0 in files["img"] and not files.get("missing"), files
