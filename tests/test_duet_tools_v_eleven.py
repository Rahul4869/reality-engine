"""JOB 10 PART 1 (duet/tools-check): faults found by a stranger's review of branch week-10dec-tools-v (head ee5d948). These tests target
THAT branch's code (whatifs/eleven.py): run them on its head, e.g. copy this file into a worktree of ee5d948. On a tree without
whatifs/eleven.py they fail at their first line, by construction. Each test FAILS on ee5d948 and shows one fault; the docstring says when it passes.
Offline only: FAL_KEY is a dummy, nothing is bought (WI_FAKE)."""
import json
import pytest
from whatifs import core, formats as FMT, shortab as AB, costguard as CG, voice as VO

import importlib


def _eleven():
    """The branch's module, imported inside each test: off the branch each test fails on its own (never a collection error, never a skip)."""
    return importlib.import_module("whatifs.eleven")

DUMMY = "dummy-fal-key-for-tests"
SOUNDS = {"textures": [], "rise": [26.0, 28.0], "hits": [{"at": 28.3, "why": "verdict"}], "skip": [[26.0, 28.3], [28.05, 29.7]]}      # as tests/test_tools_v_eleven.py


@pytest.fixture
def fal(monkeypatch, setting):
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("TTS_CACHE_ON", "FALSE"); setting("ELEVEN_SOUND_ON", "TRUE")


def _paid(prefix, episode):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if str(r.get("item") or "").startswith(prefix) and r.get("episode_id") == episode]


def test_duet_tools_v_a_shorts_sound_line_covers_what_that_short_pays_for_its_sound(tmp_path, fal):
    """Finding V-1 (h, likely): eleven.sound_inr caps a Short's sound line at ELEVEN_SOUND_USD_MONTH / SHORTS_PER_MONTH (USD 1.5 / 8 = 0.19), but the
    first Short of a format with an empty library buys a whole minute of music (USD 0.6) plus a rise and a hit in one go (eleven._need,
    eleven._buy). The one cost model then shows about Rs 19 for a Short that pays about Rs 60. Passes when the line is at least what the Short
    pays: e.g. once the library is full (line 0, nothing bought), or if the line priced the pieces it would buy."""
    EL = _eleven()
    with FMT.short_using("A"):
        line_inr = EL.sound_inr("A", 31.0)
        AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHDUETV1", str(tmp_path / "bed.wav"), sounds=SOUNDS)
    paid_inr = sum(float(r["inr"]) for r in _paid("eleven_sound", "SHDUETV1"))
    assert paid_inr > 0, "the bed bought nothing: the case is not present"
    assert line_inr + 0.01 >= paid_inr, f"the Short's sound line is Rs {line_inr:.2f}; the Short paid Rs {paid_inr:.2f} for its sound"


def test_duet_tools_v_the_sound_line_names_the_cost_log_item_that_pays_it(tmp_path, fal):
    """Finding V-2 (h, sure, small): CLAUDE.md - a line's `item` is its Cost_Log item. The Short's sound line (costguard._sound_line) says
    item 'eleven_sound', but the rows its purchases write are 'eleven_sound_music' and 'eleven_sound_sfx' (eleven._buy). Passes when every item the
    purchase writes is the line's item."""
    EL = _eleven()
    with FMT.short_using("A"):
        L = [l for l in CG.lines("short", fmt="A") if l["key"] == "sound"]
        AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHDUETV2", str(tmp_path / "bed.wav"), sounds=SOUNDS)
    assert L, "no sound line: the case is not present"
    items = {r["item"] for r in _paid("eleven_sound", "SHDUETV2")}
    assert items and items <= {L[0]["item"]}, f"the line says {L[0]['item']!r}; Cost_Log says {sorted(items)}"


LONG = ("[DIRECTOR] Imagine the Moon is gone tonight. The tides fall quiet along every coast, and the sea simply waits.\n"
        "[SKEPTIC] Wait. Would anyone even notice by morning?\n"
        "[DIRECTOR] Fishermen would notice first. The water in the harbour would not rise at dawn. The boats would sit in the same mud, hour after hour, "
        "and the old men would stare at the posts and say nothing. Then the birds that feed on the tide line would circle and land and circle again.\n\n"
        "[DIRECTOR] By the second night the sky is darker than any of us has ever seen it. The Milky Way pours across it like spilled milk, and people "
        "go outside just to look up. Some of them are frightened. Some of them are amazed. Most of them are both at once, standing in the cold.\n"
        "[SKEPTIC] That sounds beautiful. What is the catch?\n"
        "[DIRECTOR] The catch is the spin. Without the Moon the Earth begins to wobble on its axis, slowly, over thousands of years.")      # as tests/test_tools_v_eleven.py


def test_duet_tools_v_once_a_paid_request_fails_no_more_of_that_narration_is_bought(tmp_path, fal, monkeypatch, setting):
    """Finding V-3 (a + b, sure): ElevenBackend.prime submits EVERY request of a narration to a thread pool and then reads the results in order.
    When one request fails (here: fal answered - billed, a Cost_Log row - but with no audio), f.result() raises, and leaving the `with` block runs
    ThreadPoolExecutor.shutdown(wait=True) without cancel_futures: every request still queued is sent and PAID, then the whole narration is thrown
    away for Google's voice (voice.narrate). A long two-voice video is one request per speaker's run (eleven.chunks): dozens of paid requests
    after the failure is known, and the video waits for all of them. Offline the pool has one worker (FAKE), so nothing at all should be asked
    after the failed one. Passes when the queued requests are cancelled on the first failure (at most the requests already in flight are paid)."""
    EL = _eleven()
    setting("ELEVEN_CHUNK_CHARS", "500")
    d = VO.Blend("director", {"am_puck": 1.0}, gvoice="Charon", gstyle="warm host"); s = VO.Blend("skeptic", {"am_puck": 1.0}, gvoice="Kore", gstyle="dry skeptic")
    asked, real = [], EL._fake
    def first_empty(mid, args):
        asked.append(mid)
        return {"audio": {}, "timestamps": None} if len(asked) == 1 else real(mid, args)      # the first answer carries no audio
    monkeypatch.setattr(EL, "_fake", first_empty)
    r = VO.narrate(LONG, d, str(tmp_path / "voice"), seed="EPDUETV3", speaker_blends={"DIRECTOR": d, "SKEPTIC": s})
    assert json.load(open(r.timeline_path, encoding="utf-8"))["engine"] == "gemini"          # the whole narration is Google's (the law holds)
    paid = _paid("eleven_tts", "EPDUETV3")
    assert len(asked) == 1 and len(paid) == 1, f"after the failed request {len(asked) - 1} more were sent and {len(paid)} were paid, all thrown away"
