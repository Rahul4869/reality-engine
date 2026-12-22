"""Row 5 of the open rows (23 Dec 2026): the first line, the topic judge and the package think at their full level. Offline."""
from whatifs import costguard as CG, models as M


def test_the_first_line_the_topic_judge_and_the_package_think_at_their_full_level(setting):
    setting("AI_SAVER_ON", "TRUE")
    assert {t: M.effort_for(t, M.route(t)[1]) for t in ("hooks", "premise_judge", "packager")} == {"hooks": "high", "premise_judge": "high", "packager": "high"}
    assert M.effort_for("scout", "creative") == "medium" and M.effort_for("director", "edit") == "medium"      # the other planning roles stay saved
    room = {e: M.think_cap("hooks", e) for e in ("medium", "high")}; assert room["medium"] == room["high"], room      # the most one call can cost is the same: the thinking cap, not the level, bounds it


def test_the_price_of_one_short_is_the_same_before_and_after(monkeypatch):
    after = CG.total(CG.lines("short", fmt="D")); monkeypatch.setattr(M, "SAVER_MEDIUM", M.SAVER_MEDIUM + ("hooks", "premise_judge", "packager"))
    assert after == CG.total(CG.lines("short", fmt="D"))      # a Short asks none of the three before its film (SHORT_HOOK_TRIES 0): what changes is thinking inside the same cap, on the bench and the long video
