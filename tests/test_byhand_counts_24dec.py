"""Row B2 (24 Dec 2026): a story film that was posted by hand BEFORE his Resume is this channel's all the same: its numbers count from the minute it went public. Offline."""
import pytest
from whatifs import core, lifetime as LIFE, shorts2 as SH
from tests import test_story_run as TR
from tests.test_byhand_24dec import LATER, UP, VID, film      # noqa: F401 - fixture
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

@pytest.mark.parametrize("was, then", [("", UP), (core.iso(UP + TR.H(1)), UP), (core.iso(UP - TR.H(1)), UP - TR.H(1))])
def test_a_film_posted_by_hand_before_his_resume_is_counted(film, setting, was, then):      # noqa: F811
    sid, says, _sent = film; setting("JUDGE_FROM", was); core.store().update("Specials", "id", sid, {"yt_id": VID}); says("private"); assert SH.posted_by_hand(LATER) == 0 and str(core.S("JUDGE_FROM")) == was
    says("public"); assert SH.posted_by_hand(LATER) == 1 and core.parse_iso(core.S("JUDGE_FROM")) == then and not LIFE.old(UP)
