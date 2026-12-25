"""JOB 74: the comic film's own road (whatifs/comicfilm.py): an idea on tab Stories becomes a comic story film over several jobs, at most Rs 450 a film. Offline, WI_FAKE=1, every other job's part stood in."""
from whatifs import core


# ------------------------------------------------------------------ part 1: the cells
def test_the_four_cells_ship_off_and_no_money_cell_changes():
    D = core.DEFAULTS
    assert (D["COMIC_ON"][0], D["COMIC_FILM_MAX_INR"][0], D["COMIC_PICTURES_MOST"][0], D["COMIC_FILMS_MONTH"][0]) == ("FALSE", "450", "14", "12")
    assert core.S("COMIC_ON", bool) is False and core.S("COMIC_FILM_MAX_INR", float) == 450.0
    assert (D["SET_COST_MAX_INR"][0], D["SET_FILM_USD"][0], D["SET_FILMS_MONTH"][0], D["SET_ON"][0], D["LONG_ALONE"][0]) == ("976", "3.6", "2", "FALSE", "")
    keys = list(D); assert keys.index("COMIC_ON") == keys.index("SET_LAST_DISPATCH") + 1      # beside the sets' cells
