"""2 January 2027: PROGRAM_UPLOADS_ON FALSE and a finished Short of ANY kind that was about to be sent (his Good, his silence, the queue): it comes to rest on the person's card, nothing is uploaded, nothing waits for an upload nobody makes."""
import pytest

from tests import test_story_run as TR
from tests.test_ownhand_24dec import LATER, cards, film, judge, row      # noqa: F401 - fixtures
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from whatifs import core, launch as LA, publicdoor as PD, release as REL, shorts2 as SH, storyshort as ST


@pytest.mark.parametrize("kind", ["story", "older"])
@pytest.mark.parametrize("by", ["his Good", "the queue", "the queue, uploads not seen open"])
def test_whoever_would_upload_and_may_not_hands_over(film, setting, monkeypatch, kind, by):
    sid, _c, sent = film; setting("PROGRAM_UPLOADS_ON", "FALSE"); setting("PAUSED", "FALSE"); monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: "not seen" not in by)
    core.store().update("Specials", "id", sid, {"status": "AWAITING_APPROVAL", "checks": "pass", **({"slate": ""} if kind == "older" else {})}); assert ST.told(row(sid)) is (kind == "story")
    if by == "his Good": assert "a person puts it up" in REL.approved(sid)
    else: REL.queue(sid, TR.NOW); REL.settle(TR.NOW + TR.H(1))
    assert row(sid)["status"] == SH.HAND_WAITS and sent == []
    PD.sweep(TR.NOW, only=sid); assert SH.hand_cards(LATER) == 1 and len(cards(sid)) == 1
    REL.settle(LATER); SH.hand_cards(LATER); assert row(sid)["status"] == SH.HAND_WAITS and sent == [] and len(cards(sid)) == 1
