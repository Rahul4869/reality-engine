"""JOB 24 C (the desk, 15 Dec 2026): no offline stand-in accepts what the real service refuses - each limit the repo records is kept by the code
where it is sent AND refused by the stand-in as the service refuses it. No keys, no network: fake mode."""
import os
import pytest
from whatifs import core, publish as PUB


@pytest.fixture(autouse=True)
def _clean():
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()


def _file(tmp_path, name="c.mp4"):
    p = tmp_path / name; p.write_bytes(b"not a video, only bytes to hash"); return str(p)


def test_c_youtube_stand_in_refuses_a_title_or_description_youtube_refuses_and_the_code_never_sends_one(monkeypatch, tmp_path):
    """GAP (65c8fc7): YouTube answers 400 to a title over 100 characters or holding '<' / '>', and to a description over 5,000 bytes (hours.py
    DESC_MAX_BYTES, growth.py, clean_meta); the offline upload, title change and description change took anything. MENDED: the stand-in reads the
    snippet as sent and refuses as YouTube does; clean_meta keeps every real call inside the limits (proven here through the same doors)."""
    core.set_setting("ANTI_MYTH_ON", "FALSE")
    long_t, big_d = "T" * 130, "word " * 1500                                 # 130 characters; 7,500 bytes
    vid = PUB.yt_upload(_file(tmp_path), long_t, big_d + "<b>", ["what if"], short=True)      # the code's own cut keeps it inside: taken
    sent = PUB._fake_get("youtube", vid)["sent"]["snippet"]
    assert len(sent["title"]) <= 100 and len(sent["description"].encode()) <= 5000 and "<" not in sent["description"]
    assert PUB.yt_set_title(vid, long_t + "<x>") is True and PUB.yt_set_description(vid, big_d) is True
    monkeypatch.setattr(PUB, "clean_meta", lambda t, d, g: (t, d, list(g or [])))      # a caller that skipped the cut: the stand-in must refuse it
    with pytest.raises(RuntimeError, match="YouTube start 400: invalidTitle"):
        PUB.yt_upload(_file(tmp_path, "d.mp4"), long_t, "d", [], short=True)
    with pytest.raises(RuntimeError, match="invalidDescription"):
        PUB.yt_upload(_file(tmp_path, "e.mp4"), "fine", big_d, [], short=True)
    with pytest.raises(RuntimeError, match="'<' or '>'"):
        PUB.yt_upload(_file(tmp_path, "f.mp4"), "a <b> title", "d", [], short=True)
    assert PUB._fake_get("youtube", "FAKE_d.mp4") == {} and PUB._fake_get("youtube", "FAKE_f.mp4") == {}      # a refused upload left no video behind
    assert PUB.yt_set_title(vid, long_t) is False and PUB.yt_set_description(vid, big_d) is False
    assert (PUB._fake_get("youtube", vid).get("fixed") or {}).get("description") != big_d                 # a refused change recorded nothing
    assert PUB._yt_refusal({"title": "T" * 100, "description": "x" * 5000}) == ""                         # the limits themselves are taken


def test_c_fal_stand_in_refuses_a_clip_length_or_size_outside_the_models_row_and_the_code_never_sends_one(monkeypatch, tmp_path):
    """GAP (65c8fc7): a clip model on fal refuses (422) a length outside its shortest and longest clip and a size its page does not list (the row's
    min_s, max_s and usd_s, read on the model's own page; PLATFORM_FACTS: 3 to 15 s); the offline clip took any length. MENDED: the stand-in reads
    the body the real call sends (clips.args of the row) and refuses as fal does, before any row; clips.secs keeps every real call inside."""
    from whatifs import media as MD, clips as CL
    core.set_setting("CLIP_VALUE_ON", "TRUE")
    r = CL.hero(); assert r is not None
    hi = int(r["max_s"])
    out = MD.animate(None, None, "a slow sunrise", str(tmp_path / "a.mp4"), "EPC1", hero=True, seconds=hi + 25)      # the code's own rounding: taken
    core.flush_costs(); assert any(x.get("episode_id") == "EPC1" for x in core.store().rows("Cost_Log"))      # the row is written for a clip that was taken
    assert os.path.isfile(out) and CL.args(r, "u", "p", hi + 25)["duration"] in (hi, str(hi))
    rows = lambda: [x for x in core.store().rows("Cost_Log") if x.get("episode_id") == "EPC2"]
    monkeypatch.setattr(CL, "secs", lambda row, want: int(want))                       # a caller that skipped the rounding: the stand-in must refuse it
    with pytest.raises(RuntimeError, match=r'fal result 422: .*"less_than_equal".*"duration"'):
        MD.animate(None, None, "a slow sunrise", str(tmp_path / "b.mp4"), "EPC2", hero=True, seconds=hi + 25)
    with pytest.raises(RuntimeError, match=r'"greater_than_equal"'):
        MD.animate(None, None, "a slow sunrise", str(tmp_path / "c.mp4"), "EPC2", hero=True, seconds=0)
    core.flush_costs(); assert rows() == [] and not os.path.exists(str(tmp_path / "b.mp4"))               # fal bills no refused request: no row, no clip
    assert CL.refused(dict(r), {"duration": hi}) == "" and "enum" in CL.refused(dict(r, res_field="resolution", usd_s={"768p": 0.02}), {"resolution": "9999p", "duration": hi})

