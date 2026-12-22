"""List 2, row 10, the small part (23 Dec 2026): the month's first long video asks no Short hit; the second to fourth ask one as before. Offline."""
import datetime as dt

from whatifs import core, ladder as LAD

NOW = dt.datetime(2027, 2, 3, 6, 0, tzinfo=dt.timezone.utc)


def _on(setting): setting("LADDER_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE"); setting("SALVO_ON", "FALSE"); setting("OWNER_NEXT_PREMISE", ""); setting("LONG_FIRST_FREE", core.DEFAULTS["LONG_FIRST_FREE"][0])
def episode(i, day, status="PUBLISHED"): core.store().append("Episodes", [{"episode_id": i, "created": f"2027-{day}T06:00:00Z", "slot_et": f"2027-{day}T20:00:00Z", "status": status, "premise": "p"}])


def test_the_first_of_the_month_starts_on_its_own_topic_once_and_the_second_waits_for_a_short(setting):
    _on(setting); episode("EP1", "01-28"); assert not LAD.gate(NOW)[0]                                       # a script preview or a draft never takes the month's one
    ok, why, row = LAD.gate(NOW, salvo=True); assert ok and row["by"] == "month_first" and "first long video of the month" in why
    assert LAD.gate(NOW, salvo=True)[2]["id"] == row["id"]                                                     # asked again before it is made: the same ground, no second row
    core.store().update("Ladder", "id", row["id"], {"state": "OVERRIDE_USED"}); assert not LAD.gate(NOW, salvo=True)[0]
    assert LAD.gate(dt.datetime(2027, 3, 1, 6, 0, tzinfo=dt.timezone.utc), salvo=True)[0]                      # a new month, a new first one


def test_a_long_video_already_made_this_month_was_the_first(setting):
    _on(setting); episode("EP2", "02-01"); assert not LAD.gate(NOW, salvo=True)[0]


def test_a_slot_that_gave_no_film_takes_nothing_and_the_cell_brings_the_old_rule_back(setting):
    _on(setting); episode("EP2", "02-01", "SKIPPED"); setting("LONG_FIRST_FREE", "FALSE"); assert not LAD.gate(NOW, salvo=True)[0]; setting("LONG_FIRST_FREE", "TRUE"); assert LAD.gate(NOW, salvo=True)[0]
