"""2 Jan 2027: THE NEXT MONTH'S FIRST FILMS, made ahead on the last days of the free credit: only once every film of this month stands directed, only finished papers, their voices only from what this month has over, and neither month counts them wrongly."""
import datetime as dt
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, governor as G
from whatifs.org import finance as FIN
from tests.test_ahead_1jan import D, DIRECT, H, VOICE, books, line, month, paper, quick, step      # month and quick are fixtures
from tests.test_longmoney_26dec import T, pay

NOW, FEB = T("2027-01-06 06:00"), T("2027-02-01 06:00")


@pytest.fixture
def credit(quick, setting, monkeypatch):
    """6 January: the credit is open until the 10th, this month carries two films more, and six finished papers wait."""
    quick[0] = NOW; setting("COMIC_LINE_CREDIT", "16"); setting("COMIC_LINE_NEXT", "2"); setting("COMIC_PAINT_AHEAD_ON", "FALSE"); w = type("W", (), {"films": 2, "over": 1e4, "now": quick, "asked": []})
    monkeypatch.setattr(FIN, "wide_open", lambda *a: True); monkeypatch.setattr(FIN, "credit", lambda now=None: {"until": "2027-01-10", "left_inr": 9000.0}); monkeypatch.setattr(G, "films_now", lambda now=None: w.films); monkeypatch.setattr(G, "purse_films", lambda now=None: None); monkeypatch.setattr(G, "long_kept", lambda now=None, *a, **k: w.films)
    monkeypatch.setattr(G, "next_month_holds", lambda inr, now=None: (w.asked.append(inr) or inr <= w.over, "x"))
    for k in range(6): paper(f"P{k}", when=NOW - 5 * D + k * H)
    return w

def marks(): return {d["id"]: d.get("month") for d in CF._line()}


def test_once_this_months_films_stand_directed_the_next_months_first_follow_and_no_more_than_the_cell_says(credit):
    assert line(NOW) == ["P0", "P1", "P2", "P3"] and marks() == {"P0": None, "P1": None, "P2": "2027-02", "P3": "2027-02"} and all(step(f"P{k}") == "directed" and books(f"P{k}") == VOICE + DIRECT for k in range(4)) and step("P4") == "ready"
    assert G._line_ids() == ["P0", "P1"]; credit.now[0] = FEB; assert G._line_ids() == ["P0", "P1", "P2", "P3"]      # from the 1st on they are that month's films, with what they have paid

def test_a_film_of_this_month_that_is_not_there_yet_goes_first(credit):
    credit.films = 9; assert line(NOW) == [f"P{k}" for k in range(6)] and not any(marks().values())

@pytest.mark.parametrize("why", ["cell", "credit closed", "its last evening", "purse", "no money over", "a new lesson"])
def test_nothing_of_the_next_month_is_begun(credit, setting, monkeypatch, why):
    assert line(NOW, 2) == ["P0", "P1"] and CF._line_next(NOW)["id"] == "P2"; now = NOW
    if why == "cell": setting("COMIC_LINE_NEXT", "0")
    if why == "credit closed": monkeypatch.setattr(FIN, "wide_open", lambda *a: False)
    if why == "its last evening": now = T("2027-01-09 14:30"); assert CF._line_next(now - dt.timedelta(minutes=1))
    if why == "purse": monkeypatch.setattr(G, "purse_films", lambda now=None: 2)
    if why == "no money over": credit.over = CF.voice_inr(CF.ORDER_S[1], most=True) - 1
    if why == "a new lesson": monkeypatch.setattr(CW, "new_points", lambda marks: ["what our first films taught"])
    assert CF._line_next(now) is None and books("P2") == 0

def test_one_that_has_its_voice_is_directed_though_nothing_is_over_any_more(credit):
    line(NOW, 2); paper("P9", "voiced", lined=core.iso(NOW), month="2027-02"); paper("P8", "lined", lined=core.iso(NOW), month="2027-02"); credit.over = 0.0
    assert CF._line_next(NOW)["id"] == "P9"; CF.line_ahead(NOW); assert step("P9") == "directed" and CF._line_next(NOW) is None

def test_its_voice_asks_this_month_for_the_voice_alone(credit, monkeypatch):
    monkeypatch.setattr(CF, "_fits", lambda *a: True); monkeypatch.setattr(CF, "rest_inr", lambda p, after: 900.0); whole = []; monkeypatch.setattr(G, "extras_allowed", lambda inr, **k: whole.append(inr) or (True, ""))
    CF._pays({"id": "P2", "month": "2027-02"}, "the voices", 70.0, "voice"); assert credit.asked == [70.0] and not whole
    CF._pays({"id": "P0"}, "the voices", 70.0, "voice"); credit.now[0] = FEB; CF._pays({"id": "P2", "month": "2027-02"}, "the voices", 70.0, "voice"); assert whole == [970.0, 970.0]

def test_a_month_with_room_for_one_film_more_begins_it_as_its_own(credit):
    line(NOW, 3)
    for fid in ("P0", "P1"): CF._close(next(d for d in CF._line() if d["id"] == fid), f"made: {fid}", NOW)
    p = CF.begin(NOW + H); assert p["id"] == "P2" and "month" not in p


def test_what_is_over_is_counted_after_the_films_the_reserve_and_the_free_shorts(quick, setting, monkeypatch):
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(G, "long_kept", lambda now=None, *a, **k: 3); monkeypatch.setattr(G, "long_keep_inr", lambda n: 1000.0 * n); monkeypatch.setattr(G, "reserve_left_inr", lambda now: 250.0); monkeypatch.setattr(G, "free_shorts", lambda n, now=None: 2 * n)
    monkeypatch.setattr(G, "film_room_inr", lambda *a, **k: 3250.0 + 6 * G.SHORT_ASKS_INR + 75.0); assert G.next_month_holds(75.0, NOW)[0] and not G.next_month_holds(76.0, NOW)[0]
    monkeypatch.setattr(G, "film_room_inr", lambda *a, **k: 1 / 0); assert not G.next_month_holds(1.0, NOW)[0]      # unread = no

def test_the_next_months_page_takes_off_the_voice_this_month_paid(quick, setting, monkeypatch):
    setting("CLAUDE_CREDIT_LINES", '[{"usd": 200, "from": "2026-12-13", "until": "2027-01-10"}]'); monkeypatch.setattr(G, "_line_ids", lambda: ["SCF1"]); monkeypatch.setattr(G, "_begun_fid", lambda: "")
    pay("SCF1", 90, NOW, provider="anthropic"); pay("SCF1", 75, NOW, provider="fal"); pay("SCF1", 30, FEB, provider="fal"); FIN.forget(); assert G.line_free_inr(NOW) == 90.0 and G.line_free_inr(FEB) == 165.0

def test_a_film_of_this_month_that_only_waits_holds_the_next_month_back(credit):
    line(NOW, 2); d = next(d for d in CF._line() if d["id"] == "P1"); CF._keep(dict(d, step="voiced", after=core.iso(NOW + 5 * H)), NOW); assert CF._line_next(NOW) is None
    CF._keep(dict(d, step="directed"), NOW); assert CF._line_next(NOW)["id"] == "P2"
