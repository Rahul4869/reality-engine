"""DUET 20 finding 1: a clip's sound is never paid twice. Any failure AFTER its Cost_Log row is written - the download of the reply, the decode of its
sound, the write of the kept file, or the money door shutting before the second part of a long clip - leaves the paid mark (Billed), so the next
sound_of for the same clip buys nothing. A failure before any row (fal refused the request) leaves no mark: it may be asked again. Fake replies only."""
import os
import pytest
import soundfile as sf
from whatifs import clipsound as CS, media as MD, governor as G
from tests.test_tools_clip_sound import _on, _clip, _live_fal, _rows


@pytest.fixture(autouse=True)
def own_cache(monkeypatch, tmp_path):
    d = str(tmp_path / "_clip_sound"); os.makedirs(d, exist_ok=True); monkeypatch.setattr(CS, "_cache_dir", lambda: d)


def _twice(clip, sent):
    assert CS.sound_of(clip, "rain on a tin roof", "SHD1") is None and len(sent) == 1 and len(_rows()) == 1      # billed once, nothing kept
    assert CS.sound_of(clip, "rain on a tin roof", "SHD1") is None and len(sent) == 1 and len(_rows()) == 1      # never bought again


def test_a_download_that_fails_after_the_row_is_never_bought_again(monkeypatch, setting, tmp_path):
    _on(setting); clip = _clip(str(tmp_path / "c0.mp4"), 2.0); sent = _live_fal(monkeypatch, clip)
    def gone(url, path): raise OSError("the reply could not be fetched")
    monkeypatch.setattr(MD, "_paid_dl", gone)
    _twice(clip, sent)


def test_a_sound_that_cannot_be_decoded_after_the_row_is_never_bought_again(monkeypatch, setting, tmp_path):
    _on(setting); clip = _clip(str(tmp_path / "c1.mp4"), 2.0); sent = _live_fal(monkeypatch, clip)
    def bad(*a, **k): raise RuntimeError("Error opening the wav: Format not recognised")
    monkeypatch.setattr(sf, "read", bad)
    _twice(clip, sent)


def test_a_long_clips_second_part_refused_by_the_money_door_keeps_the_first_parts_mark(monkeypatch, setting, tmp_path):
    _on(setting); clip = _clip(str(tmp_path / "long.mp4"), 31.0, w=64, h=48); sent = _live_fal(monkeypatch, clip)
    door = iter([True, False] + [True] * 6)                                 # open for the first part, shut for the second; open again later
    monkeypatch.setattr(G, "fal_allowed", lambda: next(door))
    _twice(clip, sent)


def test_a_refusal_before_any_row_leaves_no_mark(monkeypatch, setting, tmp_path):
    _on(setting); clip = _clip(str(tmp_path / "c2.mp4"), 2.0); sent = _live_fal(monkeypatch, clip)
    def busy(model, args, timeout=900): sent.append(1); raise RuntimeError("fal submit 503: busy")
    monkeypatch.setattr(MD, "fal_run", busy)
    assert CS.sound_of(clip, "rain", "SHD2") is None and _rows() == [] and not CS._paid_before(clip, CS.key(clip))
    sent2 = _live_fal(monkeypatch, clip)
    assert CS.sound_of(clip, "rain", "SHD2") and len(sent2) == 1 and len(_rows()) == 1      # asked again, and kept
