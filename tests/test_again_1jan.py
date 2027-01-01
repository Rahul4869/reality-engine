"""1 Jan 2027: the month promises no more films than its clips really carry: a clip that is refused is made once more, and the plan counts as many of those as our own ended films needed. See docs/CURRENT/SYSTEM.md."""
import pytest
from whatifs import comicfilm as CF, core, costguard as CG, governor as G, movers as MV, paintalive as PA
from tests.test_k23_month_money import JAN1, jan, january_cells      # noqa: F401 (jan is a fixture)
from tests.test_k23_second_pass import doors, one_film      # noqa: F401 (doors is a fixture)


def ended(fid, made, more, at="2027-01-05T06:00:00Z", **k): CF._keep({"id": fid, "step": "done", "begun": "2027-01-02T06:00:00Z", "closed": at, "clips_made": [made, more], **k}, JAN1)


@pytest.fixture
def plan(jan, setting, monkeypatch):      # noqa: F811
    january_cells(setting); setting("COMIC_KEEP_INR", ""); setting("COMIC_FILM_MAX_INR", "1900"); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True); monkeypatch.setattr(PA, "month_usd_left", lambda: (30.0, 41.0))


def test_a_film_keeps_how_many_of_its_clips_were_made_once_more(doors, monkeypatch, tmp_path):      # noqa: F811
    seen = {}
    def look(rows, ep, ask=None, good=None):
        out = {}
        for k, _p, *_more in rows:
            seen[k[0]] = seen.get(k[0], 0) + 1; out[k] = not (seen[k[0]] == 1 and len(seen) > 20 and len(seen) % 5 == 0)
            if not out[k]: good.setdefault("why", {})[k] = "somebody comes in who is not in the painting"
        return out
    monkeypatch.setattr(PA, "look", look); p, _s, moved = one_film(doors, tmp_path, "SC20270102000001", 600.0); made, more = p["clips_made"]
    assert moved >= PA.MOVING_LEAST and made == sum(seen.values()) and more == made - len(seen) > 10


def test_no_film_has_ended_then_nobody_knows_and_one_film_says_it(plan):
    assert PA.again_share() is None and PA.again_usd() == 0.0
    ended("SCA", 150, 50); assert PA.again_share() == pytest.approx(.5)
    ended("SCB", 120, 0, "2027-01-06T06:00:00Z"); assert PA.again_share() == pytest.approx(50 / 220)
    ended("SCC", 400, 300, "2027-01-07T06:00:00Z"); ended("SCD", 400, 300, "2027-01-08T06:00:00Z"); ended("SCE", 400, 300, "2027-01-09T06:00:00Z"); assert PA.again_share() == 1.0      # the last three, and one try more a scene at most


def test_a_film_in_the_making_and_a_handful_of_clips_say_nothing(plan):
    ended("SCA", 12, 8); CF._keep({"id": "SCB", "step": "pictures", "clips_made": [150, 50]}, JAN1); assert PA.again_share() is None


def test_the_month_promises_no_more_films_than_its_clips_carry(plan):
    n, one = G.films_carried(JAN1, 15), PA.month_inr(6); ended("SCA", 160, 60); more = PA.again_usd(); assert 1.5 < more < PA.FILM_USD
    assert PA.month_inr(6) > one and 0 < G.films_carried(JAN1, 15) < n and PA.FILM_USD == 4.3      # the film's own share and its stop stay as they are
    assert PA.month_inr(1) == 0.0 and PA.month_inr(6) == pytest.approx((41.0 - 30.0) * core.S("USD_INR", float) + PA.bought_inr(6 * (4.3 + more) - 41.0))


def test_once_three_films_have_said_what_they_took_nothing_is_counted_twice(plan, monkeypatch):
    ended("SCA", 160, 60); monkeypatch.setattr(PA, "_took", lambda name: 5.1 if name == "FILM_USD" else None); assert PA.again_usd() == 0.0


def test_the_months_page_shows_both_sums_and_says_which_is_a_guess(plan):
    line = lambda text, k: next(x for x in text.splitlines() if x.startswith(f"| {k} |")).split("|"); text = CG.month_money_text(); a, b = line(text, "0"), line(text, "35"); assert int(a[2]) > int(b[2]) > 0 and "is a guess" in text
    ended("SCA", 160, 60); text = CG.month_money_text(); assert int(line(text, "60")[2]) <= int(b[2]) and "is a guess" not in text and not PA._SAID
