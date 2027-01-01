"""K49 (order 1738): before a NEW film is begun fal, Google and Anthropic are asked what they charge today, once a day; a changed price counts at once. A price page that is dead, slow or unreadable never stops
or delays a film: the last known price counts and one log line says so. Offline: made-up keys, every page planted."""
import datetime as dt, json, time
import pytest
from whatifs import comicfilm as CF, core, drift as DR, googleprices as GP, models as M, preflight as PRE, scout as SC, sellerprices as SP
from tests.test_sellerprices_29dec import REAL_PRICING

NOW = dt.datetime(2027, 1, 20, 6, tzinfo=dt.timezone.utc); D = dt.timedelta(days=1)
ALL = ("fal", "Google", "Anthropic")


@pytest.fixture
def road(monkeypatch, setting):
    """The road before a new film with every key there; what was asked stands in road.asked, what was logged in road.lines."""
    class Road: asked, lines = [], []
    Road.asked, Road.lines = [], []
    for k in ("FAL_KEY", "GEMINI_KEY", "ANTHROPIC_KEY"): monkeypatch.setenv(k, "made-up")
    setting("PRICES_LISTED", ""); setting("PREFLIGHT_ON", "TRUE")
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PRE, "check", lambda need_voice=True: (True, ""))
    monkeypatch.setattr(SC, "_bought", lambda: {"maker/a": "the clips", "maker/b": "the voice"})
    monkeypatch.setattr(GP, "used", lambda: [("gem_flash", "g-flash", "text", "the looks")]); monkeypatch.setattr(SP, "used_anthropic", lambda: [("opus", "m-opus", "the Opus model")])
    Road.fal, Road.google, Road.anth = (lambda i: {i[0]: {"unit_price": 0.10, "unit": "second", "currency": "USD"}}), (lambda u: "google page"), (lambda u: "anthropic page")
    monkeypatch.setattr(SC, "fal_prices", lambda i: Road.asked.append("fal") or Road.fal(i)); monkeypatch.setattr(DR, "_fetch_page", lambda u: Road.asked.append("Google") or Road.google(u))
    monkeypatch.setattr(SP, "_fetch", lambda u: Road.asked.append("Anthropic") or Road.anth(u))
    Road.g, Road.a = {"in": 1.5, "out": 7.5, "next": None}, {"in": 5.0, "out": 25.0, "read": 0.1, "w5": 1.25, "w1h": 2.0}
    monkeypatch.setattr(GP, "listed", lambda text, mid, kind, day: dict(Road.g) if text == "google page" else None)
    monkeypatch.setattr(SP, "anthropic_page", lambda text, mid: dict(Road.a) if text == "anthropic page" else None)
    for m in (SC, GP, SP, CF): monkeypatch.setattr(m, "log", lambda msg, *a: Road.lines.append(msg))
    return Road


def _rows(): return {m: {k: v for k, v in r.items() if k != "at"} for m, r in json.loads(core.S("MODEL_PRICES") or "{}").items()}      # without the day it was read


def test_all_three_are_asked_before_a_new_film_and_once_a_day(road):
    assert CF._unsound(NOW) == "" and set(road.asked) == set(ALL)
    n = len(road.asked); assert CF._unsound(NOW + dt.timedelta(hours=5)) == "" and len(road.asked) == n
    assert CF._unsound(NOW + D) == "" and len(road.asked) == 2 * n      # the weekly look of the tick does not hold it back


def test_a_price_read_today_is_not_read_again(road):
    SC.prices(NOW); GP.read(NOW); SP.read(NOW); n = len(road.asked)
    assert CF._unsound(NOW + dt.timedelta(hours=1)) == "" and len(road.asked) == n


def test_a_changed_price_counts_at_once(road):
    assert CF._unsound(NOW) == "" and SC.moved("maker/a") == SC.moved("maker/b") == 1.0
    road.fal = lambda i: {i[0]: {"unit_price": 0.12, "unit": "second", "currency": "USD"}}; road.g = {"in": 2.0, "out": 9.0, "next": None}; road.a = dict(road.a, **{"in": 6.0, "out": 30.0})
    assert CF._unsound(NOW + D) == ""
    assert SC.moved("maker/a") == SC.moved("maker/b") == pytest.approx(1.2)      # every model of the list, not the first alone
    assert (_rows()["g-flash"]["in"], _rows()["g-flash"]["out"]) == (2.0, 9.0) and (_rows()["m-opus"]["in"], _rows()["m-opus"]["out"]) == (6.0, 30.0)
    assert M.prices("opus", "m-opus")["out"] == 30.0


def _dead(*a): raise OSError("no answer")


@pytest.mark.parametrize("how", ["dead", "unreadable", "slow"])
@pytest.mark.parametrize("who", ALL)
def test_a_page_that_fails_never_stops_a_film_the_last_price_counts_and_one_line_says_so(road, monkeypatch, who, how):
    assert CF._unsound(NOW) == ""; rows, moved = _rows(), SC.moved("maker/a"); road.lines.clear(); monkeypatch.setattr(SC, "PAGE_WAIT_S", 0.3)
    bad = {"dead": _dead, "unreadable": lambda *a: {} if who == "fal" else "<html>sorry</html>", "slow": lambda *a: time.sleep(3)}[how]
    setattr(road, {"fal": "fal", "Google": "google", "Anthropic": "anth"}[who], bad)
    t0 = time.monotonic(); assert CF._unsound(NOW + D) == ""; assert time.monotonic() - t0 < 2.0
    assert _rows() == rows and SC.moved("maker/a") == moved
    said = [x for x in road.lines if "last known price" in x]; assert len(said) == 1 and who in said[0] and not any(o in said[0] for o in ALL if o != who), road.lines
    n = len(road.asked); assert CF._unsound(NOW + D + dt.timedelta(hours=1)) == "" and len(road.asked) == n      # not asked again and again: once a day


def test_all_three_slow_cost_one_wait_together_of_ten_seconds_at_most(road, monkeypatch):
    assert SC.PAGE_WAIT_S == 10.0
    monkeypatch.setattr(SC, "PAGE_WAIT_S", 0.3); road.fal = road.google = road.anth = lambda *a: time.sleep(3)
    t0 = time.monotonic(); assert CF._unsound(NOW) == "" and time.monotonic() - t0 < 2.0
    said = [x for x in road.lines if "last known price" in x]; assert len(said) == 1 and all(w in said[0] for w in ALL)


def test_even_a_fault_of_the_reading_itself_lets_the_film_begin(road, monkeypatch):
    monkeypatch.setattr(SC, "_bought", _dead); assert CF._unsound(NOW) == ""
    monkeypatch.setattr(SC, "before_film", _dead); assert CF._unsound(NOW + D) == ""


def test_a_film_that_may_not_begin_asks_no_price(road, monkeypatch):
    monkeypatch.setattr(PRE, "check", lambda need_voice=True: (False, "key fal: missing")); monkeypatch.setattr("whatifs.notify.mail", lambda *a, **k: None)
    assert CF._unsound(NOW) and road.asked == []


def test_the_real_page_of_anthropic_is_one_the_look_can_read():
    """A guard: what the look calls unreadable is not the page as it stands."""
    assert SP.anthropic_page(REAL_PRICING, "claude" + "-opus-5-5")["out"] == 20.0
