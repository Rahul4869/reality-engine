"""JOB 65 part 7 - A TENTH OF THE MONTH IS KEPT for lost films: the larger of the cell MONTH_RESERVE_INR and one tenth of what the month may still spend
on films, in the count of films (unwatched.month_films) AND at the door that starts a film (governor.film_holds); in the month's last five days it is
let go, so that no money is left over. The default of the cell, and of every cell that holds money, is never changed. Fake mode, no keys."""
import datetime as dt
import time_machine
from whatifs import core, costguard as CG, governor as G, storyrun as STR, unwatched as UNW

MID = dt.datetime(2027, 3, 10, 6, 0, tzinfo=dt.timezone.utc)
LATE = dt.datetime(2027, 3, 27, 6, 0, tzinfo=dt.timezone.utc)      # March has 31 days: the 27th is the first of its last five


def test_the_larger_of_the_cell_and_a_tenth_and_let_go_in_the_last_five_days(setting):
    setting("MONTH_RESERVE_INR", "300")
    with time_machine.travel(MID, tick=False):
        assert G.lost_keep_inr(5000) == 500 and G.lost_keep_inr(1000) == 300           # a tenth when it is more, else the cell
    with time_machine.travel(LATE - dt.timedelta(days=1), tick=False): assert G.lost_keep_inr(5000) == 500
    with time_machine.travel(LATE, tick=False): assert G.lost_keep_inr(5000) == 0      # the last five days: let go
    assert core.DEFAULTS["MONTH_RESERVE_INR"][0] == "300"                              # the cell's default is as it was


def test_the_door_that_starts_a_film_keeps_it(setting, monkeypatch):
    setting("MONTH_RESERVE_INR", "300"); room = [5000.0]
    monkeypatch.setattr(G, "production_room_inr", lambda: room[0])
    with time_machine.travel(MID, tick=False):
        assert G.film_holds("SHK1", 4400) and not G.film_holds("SHK2", 4600)           # 5000 - 4600 = 400 would be left: under the 500 kept
        room[0] = 800.0; assert G.film_holds("SHK3", 500) and not G.film_holds("SHK4", 501)      # the cell's 300 when a tenth is less
    with time_machine.travel(LATE, tick=False):
        room[0] = 800.0; assert G.film_holds("SHK5", 800)                              # the last five days: the money that is left is used


def test_the_count_of_films_keeps_it_too(setting, monkeypatch):
    setting("STORY_ON", "TRUE"); setting("SET_ON", "FALSE"); setting("MONTH_RESERVE_INR", "0")
    with time_machine.travel(MID, tick=False):
        one = CG.total(CG.lines("short", fmt=STR.FORM)); monkeypatch.setattr(G, "month_room_inr", lambda: 20.0 * one)
        assert UNW.month_films() == 18                                                  # 20 films' money, a tenth kept: 18, not 20
        setting("MONTH_RESERVE_INR", str(4.5 * one)); assert UNW.month_films() == 15      # the cell when it is the larger
