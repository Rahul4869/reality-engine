"""v12 V5 step 3: every film's line in the brief names its weakest aspect against our own last ten, and what is open for it."""
import datetime as dt, json
import pytest
from whatifs import core, aspects as ASP
from whatifs.org import rnd as RND, strategy as STR

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
BASE = {"idea": 0.6, "packaging": 0.6, "hook": 0.8, "retention": 0.6, "story": 0.6, "visual": 0.6, "share": 0.6, "sound": 0.3}
FILM = "EP202611271000"
LINE = f"{FILM}: weakest against our last ten: the first 3 seconds (hook 0.60 against 0.80). "
NOTHING = "Nothing is open for it yet: it joins the research agenda when it is the weakest part most often."

@pytest.fixture(autouse=True)
def _map_on():
    core.set_setting("ASPECT_MAP_ON", "TRUE")

def _score(ep, hours, weakest="", **parts):
    core.store().append("Breakout_Scores", [{"ts": core.iso(NOW - dt.timedelta(hours=hours)), "episode_id": ep, "format": "F2", "score": 60, "grade": "B",
                                             "weakest": weakest, "components": json.dumps(dict(BASE, **parts)), "missing": ""}])
def _earlier(n):
    for i in range(n): _score(f"EP2026110{i}0000", 48 + 24 * i)
def _agenda(rid, source, ref, status):
    core.store().append("Research_Agenda", [{"id": rid, "ts": core.iso(NOW), "updated": core.iso(NOW), "source": source, "ref": ref,
                                             "signature": RND._sig(source, ref), "question": "planted", "kind": "technique", "status": status, "asked_at": ""}])

def test_the_weakest_is_the_largest_shortfall_against_the_last_ten_not_the_lowest_number():
    _score("EP202610010000", 24 * 40, hook=0.1); _earlier(10); _score(FILM, 1, weakest="sound", hook=0.6)          # the oldest film is the eleventh: not counted
    aid, comp, v, m = ASP.weakest(FILM); assert (aid, comp, v) == ("A04", "hook", 0.6) and m == pytest.approx(0.8)          # sound is its lowest number, but our usual
    assert ASP.release_lines(now=NOW) == [LINE + NOTHING]

def test_fewer_than_three_earlier_films_fall_back_to_the_films_own_weakest_and_say_so():
    _earlier(2); _score(FILM, 1, weakest="sound", hook=0.6)
    assert ASP.weakest(FILM) == ("A11", "sound", 0.3, None)
    assert ASP.release_lines(now=NOW) == [f"{FILM}: weakest against our last ten: sound and music (sound is its own lowest part; fewer than three earlier films to compare). " + NOTHING]

def test_the_line_names_the_open_agenda_row_and_its_state():
    _earlier(3); _score(FILM, 1, hook=0.6); _agenda("RA-ASPECT", "aspect", "A04", "answered")
    assert ASP.release_lines(now=NOW) == [LINE + "Open for it: RA-ASPECT (answered)."]

def test_a_dropped_agenda_row_is_not_called_open():
    _earlier(3); _score(FILM, 1, hook=0.6); _agenda("RA-DROPPED", "breakout", "hook", "dropped")
    assert ASP.release_lines(now=NOW) == [LINE + NOTHING]
    _agenda("RA-BREAKOUT", "breakout", "hook", "asked"); assert ASP.release_lines(now=NOW) == [LINE + "Open for it: RA-BREAKOUT (asked)."]

def test_no_open_item_is_said_plainly():
    _earlier(3); _score(FILM, 1, hook=0.6); _agenda("RA-OTHER", "breakout", "sound", "open")          # open, but for another part
    assert ASP.release_lines(now=NOW) == [LINE + NOTHING]

def test_a_film_older_than_a_day_has_no_line():
    _earlier(3); _score(FILM, 25, hook=0.6); assert ASP.release_lines(now=NOW) == []
    _score("EP202611271100", 23, hook=0.6); assert [x.split(":")[0] for x in ASP.release_lines(now=NOW)] == ["EP202611271100"]

def test_the_line_is_in_the_decisions_part_of_the_brief():
    core.set_setting("STRATEGY_ON", "TRUE"); _earlier(3); _score(FILM, 1, hook=0.6)
    assert LINE + NOTHING in STR.brief(NOW)

def test_the_map_off_writes_no_line():
    core.set_setting("ASPECT_MAP_ON", "FALSE"); core.set_setting("STRATEGY_ON", "TRUE"); _earlier(3); _score(FILM, 1, hook=0.6)
    assert ASP.release_lines(now=NOW) == [] and "weakest against our last ten" not in STR.brief(NOW)

def test_a_late_brief_carries_every_film_scored_since_the_one_that_went():
    """RULINGS_U2b 1: on the older path a brief sent more than a day after a score still carries the film (counted from the brief that went)."""
    core.set_setting("TWO_SCREENS_ON", "FALSE"); _earlier(3); core.set_setting("STRATEGY_BRIEFED_AT", core.iso(NOW - dt.timedelta(hours=30)))
    _score(FILM, 28, hook=0.6); assert ASP.release_lines(now=NOW) == [LINE + NOTHING]

def test_a_film_the_brief_that_went_carried_is_not_said_again():
    core.set_setting("TWO_SCREENS_ON", "FALSE"); core.set_setting("STRATEGY_ON", "TRUE"); _earlier(3); _score(FILM, 1, hook=0.6)
    assert LINE + NOTHING in STR.brief(NOW); assert LINE + NOTHING in STR.brief(NOW)              # built twice before it went: still to say
    STR.briefed(NOW); assert core.S("STRATEGY_BRIEFED_AT") == core.iso(NOW)
    assert "weakest against our last ten" not in STR.brief(NOW + dt.timedelta(minutes=1))
    _score("EP202611271300", -0.5, hook=0.6)                                                       # scored after it went
    b = STR.brief(NOW + dt.timedelta(hours=1))
    assert "EP202611271300: weakest against our last ten" in b and not any(x.startswith(FILM) for x in b.splitlines())

def test_on_two_screens_the_plan_shows_a_days_films_whatever_went():
    core.set_setting("TWO_SCREENS_ON", "TRUE"); _earlier(3); core.set_setting("STRATEGY_BRIEFED_AT", core.iso(NOW - dt.timedelta(hours=30)))
    _score(FILM, 28, hook=0.6); assert ASP.release_lines(now=NOW) == []                           # after the stamp, but older than a day
    _score("EP202611271100", 2, hook=0.6); core.set_setting("STRATEGY_BRIEFED_AT", core.iso(NOW - dt.timedelta(hours=1)))
    assert [x.split(":")[0] for x in ASP.release_lines(now=NOW)] == ["EP202611271100"]           # a message went after its score: it stays on the page
