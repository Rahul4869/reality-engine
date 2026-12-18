"""JOB 26 T23 (plan of 18 Dec, F75, ruling DF): a film he refused (HELD_BY_OWNER, or KILLED after its upload) and an approval left open
(AWAITING_APPROVAL) are not counted as made toward the month's long videos; a refused one is a lost place, told once; an open approval is neither
made nor lost - it keeps its row for the sweep (T12, which waits). Fake mode, no keys."""
from tests.test_roles_b3 import T, SUN, plan      # noqa: F401 - plan is the make-up's fixture
from whatifs import core, makeup as MU, governor as G


def _eps(*rows):
    core.store().append("Episodes", [{"episode_id": f"EPT{i}", "slot_et": s, "status": st, "yt_id": y, "title": f"Film {i}"} for i, (s, st, y) in enumerate(rows)])


def test_held_by_owner_and_an_open_approval_do_not_fill_the_month(plan):
    _eps(("2026-12-05T15:00:00Z", "LIVE", "abcDEF12341"), ("2026-12-12T15:00:00Z", "LIVE", "abcDEF12342"),
         ("2026-12-19T15:00:00Z", "HELD_BY_OWNER", "abcDEF12343"), ("2026-12-26T15:00:00Z", "AWAITING_APPROVAL", "abcDEF12344"))
    assert G.long_videos_this_month(SUN) == 2


def test_a_refused_long_video_is_lost_and_its_place_owed_once_with_one_line(plan, monkeypatch):
    monkeypatch.setattr(G, "now_utc", lambda: SUN); monkeypatch.setattr(MU, "now_utc", lambda: SUN)
    _eps(("2026-12-05T15:00:00Z", "LIVE", "abcDEF12341"), ("2026-12-12T15:00:00Z", "HELD_BY_OWNER", "abcDEF12342"), ("2026-12-19T15:00:00Z", "LIVE", "abcDEF12343"))
    assert MU.long_lost("2026-12", now=SUN) == 1
    assert MU.long_slots(now=SUN) == [T("2026-12-21 15:00")]
    MU.long_slots(now=SUN)                                                             # the next tick
    told = [a for a in core.store().rows("Owner_Actions") if "stays refused" in str(a.get("text") or "")]
    assert len(told) == 1 and told[0]["text"] == "Film 1 stays refused; one more long video is made this month if the money holds.", told
    assert next(e for e in core.store().rows("Episodes") if e["episode_id"] == "EPT1")["status"] == "HELD_BY_OWNER"      # his refusal stands


def test_an_open_approval_is_not_lost_and_keeps_its_row_for_the_sweep(plan):
    _eps(("2026-12-12T15:00:00Z", "AWAITING_APPROVAL", "abcDEF12342"), ("2026-12-19T15:00:00Z", "LIVE", "abcDEF12343"))
    assert MU.long_lost("2026-12", now=SUN) == 0
    assert [e["episode_id"] for e in core.store().rows("Episodes") if e["status"] == "AWAITING_APPROVAL"] == ["EPT0"]
