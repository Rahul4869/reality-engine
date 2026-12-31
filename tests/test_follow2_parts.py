"""FOLLOW2 rows 2 and 3 (23 Dec 2026): a Short in which nobody speaks has no caption file and is no worse for it; a Short that YouTube still shows in SD after its settling time is told once and counts as done
(SD films of the older channels were pushed on too). Fake mode, no keys, no network."""
import pytest
from whatifs import core, publish as PUB, release as REL, seo as SEO
from tests.test_short_parts_23dec import _clean, _extras
from tests.test_v12_release import H, NOW, _recs, _short


# ------------------------------------------------------------------ row 2: nobody speaks in it
@pytest.mark.parametrize("script", ["", "  \n ", None])
def test_a_short_without_spoken_words_needs_no_caption_file(monkeypatch, script):
    monkeypatch.setattr(SEO, "captions", lambda *a: pytest.fail("a caption file was asked for")); monkeypatch.setattr(PUB, "yt_captions", lambda *a: pytest.fail("a caption file was sent"))
    rc = _extras({"cover": "", "script": script}); assert rc["captions"] == [REL.OFF, "nobody speaks in it"] and REL.state_of({"captions": rc["captions"]}) == REL.DONE


def test_a_short_with_words_and_no_caption_file_is_still_told(monkeypatch):
    monkeypatch.setattr(SEO, "captions", lambda *a: None); assert _extras({"cover": ""})["captions"][0] == REL.REFUSED


# ------------------------------------------------------------------ row 3: SD is told, not a fault
def _size(monkeypatch, size, hd, late, processed=True):
    monkeypatch.setattr(PUB, "yt_size", lambda vid: size); return REL._size_receipt("ytA", {"processed": processed, "hd": hd}, late)


def test_a_full_size_file_shown_in_sd_waits_its_time_and_is_never_bad(monkeypatch):
    full = (1080, 1920); assert _size(monkeypatch, full, True, False) == [REL.KEPT, "1080 x 1920"] == _size(monkeypatch, full, True, True)
    assert _size(monkeypatch, full, False, False)[0] == REL.WAITING
    st, why = _size(monkeypatch, full, False, True); assert st in REL.GOOD and st not in REL.BAD and "1080 x 1920" in why and REL.IN_SD in why and "24 hours" in why and REL.state_of({"size": [st, why]}) == REL.DONE
    st, why = _size(monkeypatch, None, False, True); assert st == REL.SKIPPED and REL.IN_SD in why                       # the size was never said, SD was
    assert REL.IN_SD not in _size(monkeypatch, None, True, True)[1] and _size(monkeypatch, None, False, False)[0] == REL.WAITING


def test_a_small_file_is_still_a_fault_and_said_at_once(monkeypatch):
    st, why = _size(monkeypatch, (720, 1280), False, False); assert st == REL.DRIFT and "720 x 1280" in why


def _lines(sid): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "short_part" and sid in str(r.get("dedupe_key"))]


def test_a_short_still_in_sd_after_its_day_is_done_and_told_in_one_line_once(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"sd": True}; _short(monkeypatch, setting, "SHSD1")
    y = _recs("SHSD1")["youtube"]; assert y["receipts"]["size"][0] == REL.WAITING and y["state"] == REL.OPEN
    REL.settle(NOW + 5 * H); assert _recs("SHSD1")["youtube"]["state"] == REL.OPEN and not _lines("SHSD1")
    for h in (25, 26): REL.settle(NOW + h * H)
    y = _recs("SHSD1")["youtube"]; assert y["state"] == REL.DONE and y["receipts"]["size"][0] == REL.KEPT and REL.report("SHSD1")[0] is True
    t = _lines("SHSD1"); assert len(t) == 1 and "SD" in t[0]["text"] and "without" not in t[0]["text"] and "\n" not in t[0]["text"] and t[0]["buttons"] == "[]", t


def test_a_short_that_turns_hd_within_its_day_is_good_and_nothing_is_told(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"sd": True}; _short(monkeypatch, setting, "SHSD2"); PUB.FAKE_FAULTS.clear()
    REL.settle(NOW + 3 * H); y = _recs("SHSD2")["youtube"]; assert y["receipts"]["size"] == [REL.KEPT, "1080 x 1920"] and y["state"] == REL.DONE and not _lines("SHSD2")
