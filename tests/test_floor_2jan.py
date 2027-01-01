"""2 Jan 2027: UPLOADS GO BACK TO THE PROGRAM ONLY AGAINST A REAL MIDDLE (handback, cells POST_BY_HAND_LEAST and LONG_BY_HAND_LEAST): on a channel nobody was shown a middle of 0 made 0 views "a third or more". Offline, no money."""
import datetime as dt

from whatifs import core, handback as HB
from tests.test_job67_handback import _on, T0 as T1, H, D, life, hands, film as short_row, lines
from tests.test_longbyhand import NOW, film as long_film, state as long_state


def test_a_channel_nobody_was_shown_gives_no_upload_back(setting):
    """RED before: a middle of 0 made 0 views "a third or more", and every film went up by the program from then on."""
    _on(setting); hands(10, two=(1, 0)); now = T1 + D(15)
    assert HB.daily(now) == "" and HB.state().get("mode", "hand") == "hand" and HB.by_hand(short_row("NEW", now), take=True) is True
    HB._keep({"mode": "trial", "film": "SH50", "trials": ["SH50"], "open": core.iso(now), "after": core.iso(T1)})      # a trial opened before the floor was there
    life(50, now, two=(0, 0), program=True)
    assert HB.daily(now + H(73)) == "wait" and HB.by_hand() is True and HB.state()["mode"] == "hand" and "next" not in HB.state() and not lines()      # no yes, no no, no month lost


def test_a_late_upload_of_the_pipeline_is_no_trial_while_the_middle_is_under_the_floor(setting):
    _on(setting); hands(10, two=(20, 10)); life(40, T1 + D(12), two=(200, 200), own=True); now = T1 + D(20)
    assert HB.daily(now) == "" and "SH40" not in (HB.state().get("trials") or [])
    for i in range(60, 65): life(i, T1 + D(i - 47), two=(200, 150))      # a person's films are shown now: a trial opens, and the cold week's late upload is still not it
    assert HB.daily(now) == "trial" and not HB.state()["film"] and HB.by_hand(short_row("NEXT", now), take=True) is False


def test_the_long_films_keep_to_their_own_floor(setting):
    setting("LONG_BY_HAND", "public")
    for i in range(4): long_film(i, 1, ago=40 - i)
    assert HB.long_daily(NOW) == "" and core.S("LONG_BY_HAND") == "public"
    HB._keep_long({"mode": "trial", "open": core.iso(NOW - dt.timedelta(days=30)), "film": "SCf9", "trials": ["SCf9"]}); long_film(9, 1, by="program", ago=20)
    assert HB.long_daily(NOW) == "wait" and core.S("LONG_BY_HAND") == "public" and long_state()["mode"] == "hand"      # RED before: "yes"
    for i in range(10, 14): long_film(i, 60, ago=19 - i % 10)
    assert HB.long_daily(NOW) == "trial"
