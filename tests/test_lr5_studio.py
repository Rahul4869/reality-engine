"""THE STUDIO CARD (the last rows, order 5, 23 Dec 2026). What no program can read or do in YouTube Studio reaches him on ONE card, at most once a week and only when something is due: claims after ten
new public films, the channel's limits and "Get notified" once, applying on the day the numbers are there. Each with its exact clicks; never the same card twice without a change. Offline."""
import datetime as dt
import inspect

import pytest

from whatifs import caretaker as CT, core, manage as MG, notify as NT, scoreboard as SB

D = dt.timedelta(days=1); T0 = dt.datetime(2027, 1, 12, 5, 0, tzinfo=dt.timezone.utc)


@pytest.fixture
def desk(setting, monkeypatch):
    for k in ("STUDIO_LOOK",): setting(k, "")
    for k in ("YPP_FIRST_BARS", "YPP_BARS"): setting(k, core.DEFAULTS[k][0])          # as they ship: the older tests keep one bar
    setting("PAUSED", "FALSE"); row = {"date": "2027-01-12", "subs": "120", "hours": "0", "shorts_90": "4000"}; monkeypatch.setattr(SB, "_rows", lambda *a, **k: [row]); return row


def films(a, b): core.store().append("Specials", [{"id": f"SHS{i}", "kind": "short", "yt_id": f"v{i}", "status": "POSTED", "made": core.iso(T0)} for i in range(a, b)])
def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "studio_look"]


def test_nothing_public_means_no_card_and_neither_does_a_pause(desk, setting):
    CT.studio_card(T0); assert not cards()
    films(0, 3); setting("PAUSED", "TRUE"); CT.studio_card(T0); assert not cards()


def test_the_first_film_brings_the_two_things_to_do_once_with_their_clicks(desk):
    films(0, 1); CT.studio_card(T0); (c,) = cards(); t = c["text"]
    assert "Settings" in t and "Feature eligibility" in t and "Get notified" in t and "Earn" in t and "studio.youtube.com" in t and "Restrictions" not in t and "Apply" not in t
    for k in range(1, 30): CT.studio_card(T0 + k * D)
    assert len(cards()) == 1                                         # four weeks, nothing new: never the same card again


def test_ten_new_films_bring_the_claims_and_only_once_a_week(desk):
    films(0, 1); CT.studio_card(T0); films(1, 12); CT.studio_card(T0 + D); assert len(cards()) == 1      # the same week: it waits
    CT.studio_card(T0 + 7 * D); c = cards()[-1]; assert len(cards()) == 2 and "Restrictions" in c["text"] and "Get notified" not in c["text"]
    CT.studio_card(T0 + 14 * D); assert len(cards()) == 2; films(12, 21); CT.studio_card(T0 + 21 * D); assert len(cards()) == 2; films(21, 22); CT.studio_card(T0 + 28 * D); assert len(cards()) == 3


def test_the_day_the_numbers_are_there_it_says_apply_once_for_each_bar(desk):
    films(0, 1); desk.update(subs="620", shorts_90="3100000"); CT.studio_card(T0); (c,) = cards(); assert "Apply" in c["text"] and "Get notified" not in c["text"]
    CT.studio_card(T0 + 7 * D); assert len(cards()) == 1; desk.update(subs="1200", shorts_90="21000000"); CT.studio_card(T0 + 40 * D); assert len(cards()) == 2 and "Apply" in cards()[-1]["text"]


def test_a_reading_that_fails_sends_no_apply_and_the_live_caller(desk, monkeypatch):
    films(0, 1); monkeypatch.setattr(SB, "_rows", lambda *a, **k: 1 / 0); CT.studio_card(T0); (c,) = cards(); assert "Apply" not in c["text"] and "Feature eligibility" in c["text"]
    assert "CTK.studio_card()" in inspect.getsource(MG) and "studio_look" in NT.KINDS
