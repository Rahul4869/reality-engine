"""THE CHANNEL PAGE (FOLLOW1 row 5, 23 Dec 2026): the strongest film of ours that passed its first test is what a visitor who is no subscriber sees first (brandingSettings.channel.unsubscribedTrailer). Fake mode, no keys."""
import datetime as dt, itertools, json
import pytest
from whatifs import core, publish as PUB, seo as SEO

class R:
    def __init__(self, j, code=200): self.j, self.status_code, self.text = j, code, "said no"
    def json(self): return self.j

@pytest.fixture
def page(monkeypatch, setting):
    """The channel as YouTube keeps it: what is written stays, unless it is told not to take it."""
    setting("CHANNEL_PAGE_ON", "TRUE"); setting("PAUSED", "FALSE"); p = type("P", (), {})(); p.ch = {"title": "T", "country": "US", "description": "his words", "keywords": "a b"}; p.put = []; p.takes = True; p.code = 200; p.gets = 0; p.status = {}; p.views = {}
    def get(*a, **k): p.gets += 1; return R({"items": [{"id": "UCx", "brandingSettings": {"channel": dict(p.ch), "image": {"bannerExternalUrl": "b"}}}]})
    def put(url, **k):
        p.put.append(k["json"])
        if p.code == 200 and p.takes: p.ch = dict(k["json"]["brandingSettings"]["channel"])
        return R({}, p.code)
    monkeypatch.setattr(SEO, "FAKE", False, raising=False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(SEO.requests, "get", get); monkeypatch.setattr(SEO.requests, "put", put)
    monkeypatch.setattr(PUB, "yt_status", lambda v: p.status.get(v, "public")); monkeypatch.setattr(PUB, "yt_views", lambda v: p.views.get(v)); p.said = []; monkeypatch.setattr(SEO, "log", lambda t, *a, **k: p.said.append(t)); return p

DAY = itertools.count()
def look(): return SEO.channel_film(dt.datetime(2027, 1, 20, tzinfo=dt.timezone.utc) + dt.timedelta(days=next(DAY)))      # a day later each time

def film(yt, views, kind="short"): core.store().append("Lifetime", [{"yt_id": yt, "video_key": "K" + yt, "kind": kind, "published": "2027-01-01T10:00:00Z", "marks": json.dumps({"2": [2.1, views]}), "days": "[]"}])

def test_under_the_line_nothing_is_read_and_from_it_on_the_film_stands_there_and_all_else_as_it_was(page):
    film("a", 1499); assert look() is False and page.gets == 0 and page.put == []
    film("b", 1500); assert look() is True and page.ch["unsubscribedTrailer"] == "b"; sent = page.put[0]
    assert sent["id"] == "UCx" and sent["brandingSettings"]["image"] == {"bannerExternalUrl": "b"} and {k: v for k, v in sent["brandingSettings"]["channel"].items() if k != "unsubscribedTrailer"} == {"title": "T", "country": "US", "description": "his words", "keywords": "a b"}
    n = page.gets; assert look() is False and len(page.put) == 1 and page.gets == n                       # it stands: nothing is asked again

def test_a_stronger_film_takes_its_place_a_weaker_one_never(page):
    film("b", 9000); look(); film("c", 3000); assert look() is False and page.ch["unsubscribedTrailer"] == "b"; film("d", 9500); assert look() is True and page.ch["unsubscribedTrailer"] == "d" and len(page.put) == 2

def test_what_he_put_there_by_hand_goes_only_when_ours_is_known_to_be_stronger(page):
    page.ch["unsubscribedTrailer"] = "his"; film("b", 5000); page.views["his"] = 8000; assert look() is False and page.put == []
    page.views["his"] = None; film("c", 6000); assert look() is False and page.put == []                  # its views are not known: it stays
    page.views["his"] = 400; film("d", 7000); assert look() is True and page.ch["unsubscribedTrailer"] == "d" and "his" in json.loads(core.S("CHANNEL_PAGE_FILMS"))["was"]

def test_only_a_public_film(page):
    film("b", 5000); film("c", 2000); page.status["b"] = "private"; assert look() is True and page.ch["unsubscribedTrailer"] == "c"
    page.status["b"] = "public"; assert look() is True and page.ch["unsubscribedTrailer"] == "b"

@pytest.mark.parametrize("code, takes", [(200, False), (400, True)])
def test_when_youtube_does_not_take_it_there_is_one_line_and_no_second_try(page, code, takes):
    page.code, page.takes = code, takes; film("b", 5000); assert look() is False and len(page.put) == 1 and len(page.said) == 1 and "did not take" in page.said[0]
    n = page.gets; assert look() is False and look() is False and len(page.put) == 1 and page.gets == n and len(page.said) == 1

def test_one_look_a_day(page):
    film("b", 5000); d = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc); assert SEO.channel_film(d) is True; film("c", 6000); n = page.gets; assert SEO.channel_film(d + dt.timedelta(hours=20)) is False and page.gets == n and SEO.channel_film(d + dt.timedelta(hours=25)) is True

def test_off_or_in_a_pause_or_offline_nothing_is_touched(page, setting, monkeypatch):
    film("b", 5000)
    for k, v, back in (("CHANNEL_PAGE_ON", "FALSE", "TRUE"), ("PAUSED", "TRUE", "FALSE")): setting(k, v); assert look() is False and page.gets == 0; setting(k, back)
    monkeypatch.setattr(SEO, "FAKE", True); assert look() is False and page.gets == 0; assert core.DEFAULTS["CHANNEL_PAGE_ON"][0] == "TRUE"

def test_the_tick_asks_after_the_numbers_were_read():
    src = open("whatifs/manage.py", encoding="utf-8").read(); assert src.index("channel_film()") > src.rindex("LIFE.tick()")
