"""Job 67 part 2 (25 Dec 2026): NO WORD THOUGH THREE DAYS HAD PASSED. A practice life went 79 hours without a public film and no card came, though the plan
made one film a day. While stories run and the plan and the month's money still want films, more than 72 hours without a public film give the one card;
never later only because the count of the month was changed on the way (a new month, SHORTS_PER_MONTH, the push); no card where the money really pays
few films. The real tick of silence.py is run, the clock moved by the hour. Offline, no key, nothing is bought."""
import datetime as dt
import pytest
from whatifs import core, governor as G, shorts2 as SH, silence as SIL
from tests.test_monthcount_24dec import life      # noqa: F401 (life: the story road on, the month's money planted)
from tests.test_p1_share import month             # noqa: F401 (month: his cells, a clock)

H = dt.timedelta(hours=1)


def _public(month, n, t):
    """Film n went public at t: made six hours before, its ladder row says when it went out."""
    sid = f"SHJ67{n:03d}"
    core.store().append("Specials", [{"ts": core.iso(t - 6 * H), "id": sid, "kind": "short", "format": "D", "slate": "story:x", "yt_id": f"VJ67{n}", "status": "POSTED", "made": core.iso(t - 6 * H)}])
    core.store().append("Ladder", [{"ts": core.iso(t), "id": sid, "yt_id": f"VJ67{n}", "posted": core.iso(t), "state": "POSTED"}])


def _cards(status=None): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == SIL.KEY and status in (None, r.get("status"))]


@pytest.mark.parametrize("t0, first, change", [("2026-12-31 06:00", {}, {}),                                                  # the month turns on the way: January is read afresh
                                               ("2026-12-31 06:00", {"SHORT_MOTION_ON": "FALSE", "PUSH_ON": "FALSE"}, {}),    # ... and the money is not read: the plan's count is no stand-in for it
                                               ("2027-01-12 06:00", {}, {"SHORTS_PER_MONTH": "4"}),                          # the plan's count cell is lowered on the way
                                               ("2027-01-12 06:00", {"SHORT_MOTION_ON": "FALSE", "PUSH_ON": "FALSE"}, {"SHORTS_PER_MONTH": "4"}),
                                               ("2027-01-12 06:00", {}, {"PUSH_ON": "FALSE"})])                              # the push ends on the way
def test_79_hours_without_a_public_film_give_the_card_after_72(life, month, setting, t0, first, change):
    """Film 1 out at hour 0, film 2 at hour 79, money for a film every day: nothing up to hour 72, the one card at the first tick after it, closed by film 2."""
    start = month.at(t0); month.room(80 * SH.est_inr("D") + core.S("MONTH_RESERVE_INR", float))
    for k, v in first.items(): setting(k, v)
    _public(month, 1, start)
    sent = None
    for h in range(-2, 80):
        now = month.at(f"{start + h * H:%Y-%m-%d %H:%M}")
        if h == 30:
            for k, v in change.items(): setting(k, v)
        if h == 79: _public(month, 2, now)
        got = SIL.tick(now)
        if got == "sent" and sent is None: sent = h
        if h < 72: assert _cards() == [], (h, got, SIL.limit_days(now))
    assert sent in (72, 73), (sent, SIL.limit_days(now))      # the first tick at or after hour 72
    card, = _cards(); assert card["status"] == "ANSWERED" and "went public" in str(card.get("answer")), card      # one card, closed by the film of hour 79
    assert card["text"].startswith("Nothing has gone public since ") and "The pipeline is running" in card["text"], card["text"]


def test_a_month_whose_money_pays_one_film_in_five_days_gives_no_card_on_day_four(life, month):
    """Money for one film every five days: the plan itself is slower; day four is no silence, day seven is."""
    start = month.at("2027-01-10 06:00"); left = (dt.datetime(2027, 2, 1, tzinfo=dt.timezone.utc) - start).total_seconds() / 86400
    month.room(int(left // 5) * SH.est_inr("D") + core.S("MONTH_RESERVE_INR", float)); month.fresh()
    pays = G.motion_share(start, 31)["pays"]; assert 0 < pays <= left / 5 + 1, pays      # the life's money: four or five films for 22 days
    _public(month, 1, start)
    for h in range(-2, 4 * 24 + 7):
        now = month.at(f"{start + h * H:%Y-%m-%d %H:%M}"); SIL.tick(now)
    assert _cards() == [], SIL.limit_days(now)
    now = month.at(f"{start + 7 * 24 * H:%Y-%m-%d %H:%M}"); assert SIL.tick(now) == "sent" and len(_cards("OPEN")) == 1      # a week: the plan's own distance is passed, he hears it


@pytest.mark.parametrize("why", ["paused", "rests"])
def test_no_card_in_a_pause_or_while_posting_rests_by_its_own_card(life, month, monkeypatch, why):
    from whatifs import storycold as COLD
    start = month.at("2027-01-12 06:00"); month.room(80 * SH.est_inr("D") + core.S("MONTH_RESERVE_INR", float)); _public(month, 1, start)
    if why == "rests": monkeypatch.setattr(COLD, "resting", lambda now=None: "posting rests by its own card")
    for h in range(0, 100, 3):
        now = month.at(f"{start + h * H:%Y-%m-%d %H:%M}"); assert SIL.tick(now, paused=why == "paused") == "quiet"
    assert _cards() == []
