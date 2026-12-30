"""JOB M8: a whole year, and the year 2028. What a life of many months does that a week never shows. Offline; every film and title here is invented."""
import datetime as dt
import json
import re

import pytest

from whatifs import core
from whatifs import caretaker as CT, comicidea as CI, drift as DR

UTC = dt.timezone.utc
NOW = dt.datetime(2027, 6, 1, 6, 0, tzinfo=UTC)


def _idea_row(n, state, wish):
    d = {"title": f"What If You Kept Odd Thing {n}", "wish": wish, "state": state}
    core.store().append("Stories", [{"ts": core.iso(NOW - dt.timedelta(days=100 - n)), "kind": CI.IDEA, "id": f"CI{n:03d}", "json": json.dumps(d)}])


def _new(wish):
    return {"title": "What If You Waved At Every Bus For Ten Years", "wish": wish, "engine": "grows", "palette": "warm", "opening": "thing", "ending": "gift",
            "rule": "every wave is answered", "catch": "one wave a day is lost", "stakes": "your home"}


# ------------------------------------------------------------------ 1. the long films' ideas do not run out
def test_the_wish_of_a_film_made_long_ago_may_be_told_again():
    """A wish is one of a few things people want. Held against every idea ever taken, each could be used once in the channel's life."""
    _idea_row(0, "taken", "to get one lost day back")
    for n in range(1, CI.WISH_AGAIN + 1): _idea_row(n, "taken", f"to own thing{n} forever")      # RULES 31: a wish is free after WISH_AGAIN (30) later ideas (M8 said PAST_FILMS)
    stand, out = CI.screen([_new("to get one lost day back")])
    assert [i["wish"] for i in stand] == ["to get one lost day back"], out


def test_the_wish_of_a_recent_film_or_a_waiting_idea_is_still_refused():
    for n in range(1, CI.PAST_FILMS + 1): _idea_row(n, "taken", f"to own thing{n} forever")
    _idea_row(0, "waiting", "to get one lost day back")      # the oldest row of all: it waits, so it still counts
    for wish in ("to get one lost day back", f"to own thing{CI.PAST_FILMS} forever"):
        stand, out = CI.screen([_new(wish)])
        assert stand == [] and "wish" in out[0][1], (wish, stand, out)


def test_the_title_of_an_idea_taken_long_ago_is_still_refused():
    for n in range(0, CI.PAST_FILMS + 5): _idea_row(n, "taken", f"to own thing{n} forever")
    stand, out = CI.screen([dict(_new("to be seen"), title="What If You Kept Odd Thing 0")])
    assert stand == [] and "too like" in out[0][1], (stand, out)


def test_sixty_films_later_the_offline_writer_still_fills_the_shelf(monkeypatch):
    """The real round, day after day, one waiting idea taken for a film each day; no outside hit and no viewer: the pipeline's own wishes alone."""
    from whatifs import governor as G, demand as DM, setplan as SPL
    core.set_setting("COMIC_IDEAS_ON", "TRUE")
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "room")); monkeypatch.setattr(DM, "_views_for", lambda q: [])
    from whatifs import fakes as FK
    real = FK._fake_comic_ideas

    def copies(prompt):      # RULES 18: this test's own writer, one that copies the wishes it is given, so that it is red without M8's mend
        body = prompt.split("THE WISHES:", 1)[-1].split("WHAT PEOPLE TYPE INTO YOUTUBE THIS WEEK", 1)[0].split("THE WORDS ALLOWED NOW:", 1)[0]
        given = [m.group(1).strip() for line in body.splitlines() if (m := re.match(r"\s*(?:-|\d+\.)\s+(.*\S)\s*$", line))] or list(CI.OWN_WISHES)
        d = json.loads(real(prompt))
        for one in d["ideas"]: one["wish"] = given[(one["from"] - 1) % len(given)]
        return json.dumps(d)
    monkeypatch.setattr(FK, "_fake_comic_ideas", copies)
    films = 0
    for day in range(90):
        now = NOW + dt.timedelta(days=day)
        CI.weekly([], now)
        waiting = [(r, d) for r, d in CI.newest(CI.IDEA) if d.get("state") == "waiting"]
        if not waiting: continue
        r, d = waiting[-1]; films += 1
        SPL._row(CI.IDEA, r["id"], now, json=SPL._js(dict(d, state="taken")))
        SPL._row(CI.REC, f"SC{films:03d}", now, json=SPL._js({k: d.get(k) for k in ("title", "engine", "palette", "opening", "ending")}))
        if films >= 60: break
    assert films >= 60, f"the shelf ran dry after {films} films"


def test_a_writer_at_double_the_price_still_fills_the_shelf_inside_the_same_rs_20(monkeypatch):
    from whatifs import comicwrite as CW, governor as G, demand as DM
    core.set_setting("COMIC_IDEAS_ON", "TRUE")
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "room")); monkeypatch.setattr(DM, "_views_for", lambda q: [])
    real = CW.price; monkeypatch.setattr(CW, "price", lambda role, tokens=None: 2 * real(role, tokens))
    out = CI.weekly([], NOW)
    assert out and out["ideas"] >= 1, out
    row = json.loads(next(r for r in core.store().rows("Stories") if r.get("kind") == CI.ROUND)["json"])
    assert row["priced_inr"] <= CI.ROUND_INR == 20.0, row


# ------------------------------------------------------------------ 2. the Graph version that ends on 18 Feb 2028
FB = "Meta Graph v24.0 (Facebook / Instagram)"


def _cards():
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "expiry" and "Graph" in str(r.get("text"))]


def _old_row():
    """The row as a Sheet set up in 2026 holds it."""
    core.store().append("Expiry_Calendar", [{"item": FB, "expires": "2028-02-18", "reminded": "",
                                             "renew": "move the cell META_GRAPH_VERSION to a newer Graph version (a build reads Meta's changelog)"}])


def test_the_graph_card_says_what_to_type_and_what_happens_without_him():
    core.set_setting("META_GRAPH_VERSION", "v24.0"); _old_row()
    CT.expiry_check(dt.datetime(2028, 2, 5, 6, 0, tzinfo=UTC))
    text = _cards()[0]["text"]
    assert "Settings" in text and "META_GRAPH_VERSION" in text and "type v27.0" in text and "type v24.0 back" in text, text
    assert "If you do nothing, posts should go on" in text, text
    assert "a build" not in text, text
    assert _cards()[0]["default_action"] != "it stays broken until renewed"


def test_no_graph_card_once_the_cell_holds_another_version():
    core.set_setting("META_GRAPH_VERSION", "v27.0"); _old_row()
    for day in (5, 16, 20): CT.expiry_check(dt.datetime(2028, 2, day, 6, 0, tzinfo=UTC))
    assert _cards() == [], _cards()


def test_the_month_card_does_not_send_him_to_a_page_that_does_not_exist(monkeypatch):
    from whatifs import dash as DS
    from whatifs.org import finance as FIN
    core.set_setting("META_GRAPH_VERSION", "v24.0"); _old_row()
    monkeypatch.setattr(DS, "_balance_rows", lambda: [])
    said = " ".join(s for _n, s in FIN._month_needs(dt.datetime(2028, 2, 1, 6, 0, tzinfo=UTC)))
    assert "type v27.0" in said and "its own page" not in said, said


def test_the_graph_version_he_is_told_to_type_has_no_announced_end():
    assert DR.GRAPH_VERSION_ENDS[DR.GRAPH_VERSION_NEXT] == ""


# ------------------------------------------------------------------ 3. the plan that ends on 13 Mar 2028
JIO = "Google AI Pro (Jio)"


def _jio(renew):
    core.store().append("Expiry_Calendar", [{"item": JIO, "expires": "2028-03-13", "reminded": "", "renew": renew}])
    CT.expiry_check(dt.datetime(2028, 3, 1, 6, 0, tzinfo=UTC))
    return next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "expiry" and JIO in str(r.get("text")))["text"]


def test_the_plan_card_says_that_a_full_drive_stops_new_shorts_also_on_an_older_sheet():
    text = _jio("Keep the Jio plan active; renew AI Pro or remove GEMINI_CREDIT_USD_MONTH")
    assert "Drive" in text and "no new Short" in text, text


def test_words_he_typed_himself_stay():
    assert "ask my brother" in _jio("ask my brother")
