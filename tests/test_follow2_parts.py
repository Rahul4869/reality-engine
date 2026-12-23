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
