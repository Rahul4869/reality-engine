"""NO SHORT ABOUT A KIND OF DISASTER ON THE DAY OF A REAL ONE (the last rows, order 4 c, 23 Dec 2026). The pipeline already reads Google's trending feed; a headline there that tells of a real
disaster (people dead, missing, evacuated) holds a finished Short about the SAME kind for 72 hours. It waits with its place kept and goes out by itself; nothing asks the owner. Offline."""
import datetime as dt
import inspect

import pytest

from whatifs import core, manage as MG, newsday as NEWS, publicdoor as DOOR, release as REL

NOW = dt.datetime(2027, 1, 12, 9, 0, tzinfo=dt.timezone.utc)
ITEM = "<item><title>{}</title><pubDate>{}</pubDate>{}</item>"


def feed(*items):
    rows = "".join(ITEM.format(t, at.strftime("%a, %d %b %Y %H:%M:%S +0000"), "".join(f"<ht:news_item><ht:news_item_title>{n}</ht:news_item_title></ht:news_item>" for n in news)) for t, at, *news in items)
    return f'<?xml version="1.0"?><rss xmlns:ht="https://trends.google.com/trending/rss" version="2.0"><channel><title>x</title>{rows}</channel></rss>'


@pytest.fixture
def news(monkeypatch):
    def put(*items): monkeypatch.setattr(NEWS, "_feed", lambda: feed(*items))
    put(); return put


def short(premise): return {"id": "SHN1", "kind": "short", "premise": premise, "title": ""}


def test_a_real_quake_holds_a_quake_short_for_72_hours_and_no_other(news):
    news(("earthquake", NOW - dt.timedelta(hours=2), "Magnitude 7.1 earthquake leaves at least 40 dead, dozens missing")); NEWS.read(NOW)
    why = NEWS.wait(short("What if every earthquake hit at once?"), NOW); assert "earthquake" in why and "waits" in why
    assert NEWS.wait(short("What if the Moon vanished?"), NOW) == "" and NEWS.wait(short("What if a flood covered Paris?"), NOW) == ""
    assert NEWS.wait(short("What if every earthquake hit at once?"), NOW + dt.timedelta(hours=69)) and NEWS.wait(short("What if every earthquake hit at once?"), NOW + dt.timedelta(hours=71)) == ""


@pytest.mark.parametrize("title,line", [("flash flood warning", "Coastal flood watch for Westchester County for Thursday"), ("avalanche vs flames", "Avalanche vs. Flames: missing forward out for the game"),
                                        ("volcano", "How volcanoes shaped the Moon"), ("hurricanes", "Carolina Hurricanes win again")])
def test_a_warning_a_team_or_a_lesson_is_no_disaster(news, title, line):
    news((title, NOW, line)); NEWS.read(NOW); assert not [r for r in core.store().rows("Feature_Ledger") if r.get("status") == "real"]


def test_the_same_event_does_not_hold_for_ever_and_the_feed_is_read_every_six_hours(news, monkeypatch):
    ev = ("texas floods", NOW - dt.timedelta(hours=1), "Texas floods: 12 dead, rescuers search for the missing"); news(ev); NEWS.read(NOW); n = []
    monkeypatch.setattr(NEWS, "_feed", lambda: n.append(1) or feed((ev[0], NOW + dt.timedelta(hours=60), ev[2]))); NEWS.read(NOW + dt.timedelta(hours=1)); assert n == []
    NEWS.read(NOW + dt.timedelta(hours=61)); assert n == [1] and NEWS.wait(short("What if a flood never stopped?"), NOW + dt.timedelta(hours=75)) == ""      # told once: the same event, still in the news


def test_a_feed_that_fails_holds_nothing_and_stops_nothing(monkeypatch):
    monkeypatch.setattr(NEWS, "_feed", lambda: 1 / 0); NEWS.read(NOW); assert NEWS.wait(short("What if a flood never stopped?"), NOW) == ""


def test_the_door_keeps_it_queued_and_lets_it_out_afterwards(news, monkeypatch, tmp_path):
    news(("texas floods", NOW - dt.timedelta(hours=1), "Texas floods: 12 dead")); row = dict(short("What if a flood never stopped?"), status="MADE", made=core.iso(NOW)); core.store().append("Specials", [row]); REL.queue("SHN1", NOW); NEWS.read(NOW)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass")); have = {r["platform"]: r for r in REL.records("SHN1")}
    why = REL._door("SHN1", row, None, have, NOW); r = core.store().rows("Specials")[-1]; assert "flood" in why and r["status"].startswith("UPLOAD_WAITING (") and [x["state"] for x in REL.records("SHN1")] == [REL.QUEUED]
    assert REL._door("SHN1", row, None, have, NOW + dt.timedelta(hours=72)) == "" and not core.store().rows("Owner_Actions")


def test_the_switch_and_the_live_callers(news, setting):
    news(("earthquake", NOW, "Earthquake: 40 dead")); NEWS.read(NOW); setting("NEWS_WAIT_H", "0"); assert NEWS.wait(short("What if every earthquake hit at once?"), NOW) == ""
    assert "NEWS.read(" in inspect.getsource(MG.tick) and "NEWS.wait(" in inspect.getsource(REL._door)
