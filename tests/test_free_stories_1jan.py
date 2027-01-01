"""1 Jan 2027: a long film whose story is written already, or is written on a free credit, keeps no money for that story: the month's films are counted without it. See docs/CURRENT/SYSTEM.md."""
import json
import pytest
from whatifs import comicfilm as CF, core, costguard as CG, governor as G, paintalive as PA
from whatifs.org import finance as FIN
from tests.test_k23_month_money import JAN1, jan, january_cells, pay      # jan is a fixture


@pytest.fixture
def month(jan, setting, monkeypatch):
    """January at the code's own price of a painted, moving film; the machine costs no rupee here, so the count follows the rupees alone."""
    january_cells(setting); setting("COMIC_KEEP_INR", ""); setting("COMIC_FILM_MAX_INR", "1500"); setting("SHORTS_TRACK_ON", "FALSE")
    monkeypatch.setattr(PA, "month_inr", lambda n, shorts=0: 0.0); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True); monkeypatch.setattr(CF, "week_most", lambda now: 7)
    return jan


def waiting(n, step="ready"):
    for k in range(n): core.store().append(CF.ST.TAB, [{"ts": f"2026-12-2{k}T06:00:00Z", "kind": CF.PAPER, "id": f"{step}{k}", "short_id": "", "json": json.dumps({"id": f"{step}{k}", "step": step})}])


def credit(setting, usd, until="2027-01-12"):
    for k, v in (("STRATEGY_ON", "TRUE"), ("CREDIT_WIDE_ON", "TRUE"), ("CREDIT_TRUE_ZERO_OK", "TRUE"), ("CLAUDE_CREDIT_LINES", json.dumps([{"usd": usd, "from": "2026-12-01", "until": until}]))): setting(k, v)
    FIN.forget()


def room(films, stories=0.0):
    """The month's rupees are spent down to what `films` films at their whole price need, less so much for stories."""
    reserve = core.S("MONTH_RESERVE_INR", float); pay("", G.production_room_inr() - reserve - films * G.long_price() + stories - 1.0, JAN1)


def test_the_price_of_a_story_is_a_part_of_the_films_price(month):
    assert 50 < G.story_inr() < G.long_price() / 3


def test_written_papers_that_wait_keep_no_money_for_their_stories(month):
    room(6, stories=4 * G.story_inr()); assert G.long_kept(JAN1) == 5      # the room of six films less four stories
    waiting(4); assert G.stories_free(6, JAN1) == 4 and G.long_kept(JAN1) == 6


def test_an_open_free_credit_writes_as_many_as_its_rest_pays(month, setting):
    assert G.stories_free(14, JAN1) == 0
    credit(setting, 100.0); assert G.stories_free(14, JAN1) == 14
    rate = core.S("USD_INR", float); credit(setting, (core.S("CREDIT_FLOOR_INR", float) + 3.5 * G.story_inr()) / rate); assert G.stories_free(14, JAN1) == 3
    credit(setting, 100.0, until="2026-12-31"); assert G.stories_free(14, JAN1) == 0      # an ended line writes nothing more


def test_the_film_in_the_making_is_counted_with_its_own_books(month, monkeypatch):
    waiting(3); monkeypatch.setattr(G, "_begun_fid", lambda: "SC9"); assert G.stories_free(3, JAN1) == 2 and G.stories_free(1, JAN1) == 0


def test_every_sum_that_keeps_films_leaves_the_same_stories_out(month):
    whole = G.long_keep_inr(5); waiting(2); assert whole - G.long_keep_inr(5) == pytest.approx(2 * G.story_inr(), abs=0.05)
    plan = CG.month_counted(now=JAN1); line = next(x for x in plan["lines"] if x["key"] == "stories_written"); assert line["usual_inr"] == pytest.approx(-2 * G.story_inr(), abs=0.05)
    assert plan["planned_inr"] == pytest.approx(sum(x["usual_inr"] for x in plan["lines"]), abs=0.05)


def test_what_cannot_be_read_keeps_the_whole_price(month, monkeypatch):
    waiting(3); monkeypatch.setattr(CF, "_ready", lambda: 1 / 0); assert G.stories_free(3, JAN1) == 0 and G.long_keep_inr(3) == pytest.approx(3 * G.long_price(), abs=0.05)
