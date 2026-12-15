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

