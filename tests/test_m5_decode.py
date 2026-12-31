"""T3 (job 26): sound asked raw is read raw. A raw 16-bit answer whose first sample is -1 starts with the bytes FF FF - the mark of an MP3 frame -
and was sent to ffmpeg as one and refused. Asked "pcm_*", the bytes are read raw, never sniffed; an answer that cannot be read is fetched again
once (free), never bought again. Offline: fal's answer and the file are stand-ins."""
import subprocess
import numpy as np
import pytest
from whatifs import core, eleven as EL

TIMES = [{"text": "Your", "start": 0.0, "end": 0.3}, {"text": "moon", "start": 0.3, "end": 0.6}, {"text": "is", "start": 0.6, "end": 0.7},
         {"text": "gone.", "start": 0.7, "end": 0.9}]


@pytest.fixture
def money(monkeypatch, setting):
    monkeypatch.setenv("FAL_KEY", "dummy-fal-key-for-tests"); setting("TTS_CACHE_ON", "FALSE")
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")


def raw(n, sr, first=-1):
    x = (np.sin(np.arange(n) * 2 * np.pi * 220 / sr) * 8000).astype("<i2"); x[0] = first
    return x


def answer(monkeypatch, fetches, times=TIMES):
    got = []
    monkeypatch.setattr(EL, "_call", lambda mid, args, usd=0.0: {"audio": {"url": "the-file"}, "timestamps": times})
    monkeypatch.setattr(EL, "_fetch", lambda url: got.append(url) or fetches[min(len(got), len(fetches)) - 1])
    return got


def tts_rows():
    core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("item") == "eleven_tts"]


def test_raw_voice_starting_with_minus_one_is_read_as_raw(monkeypatch, money):
    x = raw(EL.SR, EL.SR); assert x.tobytes()[:2] == b"\xff\xff"
    answer(monkeypatch, [x.tobytes()])
    a, words, cached = EL.speak("Your moon is gone.", "Rachel", EL.TTS["v4"], 1, episode="SHM5A")
    assert a.size == EL.SR and np.allclose(a, x.astype(np.float32) / 32768.0) and len(words) == 4 and not cached


def test_a_bought_music_piece_starting_with_minus_one_is_kept(monkeypatch, money):
    x = raw(48000, 48000); answer(monkeypatch, [x.tobytes()])
    a = EL._buy("music", "A", 60, "SHM5B", 48000)
    assert a is not None and a.size == 48000, "the bought piece was not kept"


def test_an_unreadable_voice_is_fetched_again_once_never_bought_again(monkeypatch, money):
    good = raw(EL.SR, EL.SR); bad = good.tobytes()[:-1]                     # an odd byte count: no whole sample at its end
    got = answer(monkeypatch, [bad, good.tobytes()])
    a, words, _ = EL.speak("Your moon is gone.", "Rachel", EL.TTS["v4"], 1, episode="SHM5C")
    assert a.size == EL.SR and len(got) == 2 and len(tts_rows()) == 1, (len(got), tts_rows())


def test_a_voice_shorter_than_its_own_timings_is_unreadable(monkeypatch, money):
    short = raw(EL.SR // 2, EL.SR).tobytes()                                # 0.5 s of sound under timings that end at 2.0 s
    got = answer(monkeypatch, [short, short], TIMES[:-1] + [{"text": "gone.", "start": 0.7, "end": 2.0}])
    with pytest.raises(EL.ElevenFailed):
        EL.speak("Your moon is gone.", "Rachel", EL.TTS["v4"], 1, episode="SHM5D")
    assert len(got) == 2 and len(tts_rows()) == 1, (len(got), tts_rows())


def test_a_real_mp3_still_decodes(tmp_path):
    p = tmp_path / "s.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=1", "-ar", "44100", "-ac", "1", str(p)], check=True)
    a = EL._decode(p.read_bytes(), EL.SR, "mp3_44100")
    assert abs(a.size - EL.SR) < EL.SR * 0.1 and float(np.abs(a).max()) > 0.1, a.size
