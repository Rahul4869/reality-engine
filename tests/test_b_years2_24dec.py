"""24 Dec 2026, the years without a session, second list (NOTES/HELP_DESK/CODEX_15_24DEC.md 7, 8, 9 and BUILD_LIST A16): the dollar's rate, an empty Claude balance, an upload that did not get through, what is left of the
month's free Google credit. Offline, no keys."""
import datetime as dt, json, re, sys, zipfile
import pytest, time_machine
from tests.test_v12_drift import _FakeKV
from whatifs import core, dash as D, governor as G, manage as MG, models as M, unwatched as UNW
from whatifs.org import finance as FIN

T0 = dt.datetime(2027, 1, 6, 6, 0, tzinfo=dt.timezone.utc)
H, DAY = dt.timedelta(hours=1), dt.timedelta(days=1)
def _z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def _at(t): return time_machine.travel(t, tick=False)
def _next_job():
    """Another job starts: what this one wrote is on the Sheet, and it is read anew."""
    core.flush_costs(); core.refresh_spend(); FIN.forget()


# ------------------------------------------------------------------ A16: what is left of the USD 10 a month draws pictures for films ahead
from tests import test_story_pics as TP      # noqa: E402
from tests.test_story_pics import Maker, eye      # noqa: E402, F401
from whatifs import preprod as PP, storypics as SP, storyshort as ST      # noqa: E402
from whatifs import setfilm      # noqa: E402,F401  RULES 29: its wide maker is built on storypics.StandIn when it is first read: before the fixture puts a function there
pics = TP.road
LATE = dt.datetime(2027, 1, 29, 6, 0, tzinfo=dt.timezone.utc)


@pytest.fixture
def ultra(setting, monkeypatch, pics, eye):
    """29 January 2027, Google AI Pro credit on, claimed and seen on Google's bill: Rs 924, of which Rs 100 are used and no film of the month waits. bought = what the bought picture maker was asked."""
    assert core.S("ULTRA_AHEAD_ON", bool) is False, "it ships off"
    for k, v in (("ULTRA_AHEAD_ON", "TRUE"), ("STORY_ON", "TRUE"), ("GOOGLE_CREDIT_MONTH_INR", "924"), ("GOOGLE_CREDIT_PROVEN_AT", "2027-01-05T06:00:00Z"), ("GOOGLE_CREDIT_PAUSED", ""), ("USD_INR", "117")): setting(k, v)
    core.store().append("Cost_Log", [{"ts": "2027-01-10T08:00:00Z", "episode_id": "SH1", "item": "image", "provider": "google", "inr": 100, "cid": "g1"}]); _next_job()
    monkeypatch.setattr(G, "_shorts_owed", lambda now, made, count=None: owed[0]); monkeypatch.setattr(PP, "_draft", lambda force, check: "no" if check else {"ok": True, "due": False}); monkeypatch.setattr(ST, "ahead_due", lambda now=None: False)
    owed, bought = [0], []
    def stand_in(ep, wd): bought.append(Maker("stand-in", wd)); return bought[-1]
    monkeypatch.setattr(SP, "StandIn", stand_in); return owed, bought


def test_the_hourly_job_draws_a_waiting_story_and_its_film_starts_from_it(ultra, pics, tmp_path, monkeypatch):
    from whatifs import storypics
    with _at(LATE): assert PP.run(check_only=True) == "yes"; n = PP.run()["pictures"]
    st = ST.first_list()[1]; own = ST.pictures(st); assert n > len(own) / 2 and [r["id"] for r in ST.rows("paid")] == [f"{st['id']}|paid"], "the story after the very next one"
    new = tmp_path / "film"; new.mkdir(); storypics.back(st, str(new)); by, _go = pics(st); r = SP.make(st, [2.0] * len(ST.shots(st)), "SHNEW", str(new)); again = [w[0] for m in by for a, want in m.asked if a == "pictures" for w in want]
    assert 1 in again and len(again) == len(own) - n and len(r["pictures"]) == len(ST.shots(st)), "its first picture stays the film's own; not one of the others is made twice"
    with _at(LATE + H): PP.run(); assert len(ST.rows("paid")) == 2, "the next hour, the next story"


@pytest.mark.parametrize("why", ["not the last days", "a film of the month still needs it", "it is used", "no Yes this month", "Google holds it back", "switched off", "paused", "no story lies ready", "the month is full"])
def test_nothing_is_drawn_when(ultra, setting, monkeypatch, why):
    owed, bought = ultra; at = LATE
    if why == "not the last days": at = LATE - 5 * DAY
    if why == "a film of the month still needs it": owed[0] = 99
    if why == "it is used": core.store().append("Cost_Log", [{"ts": "2027-01-11T08:00:00Z", "episode_id": "SH2", "item": "image", "provider": "google", "inr": 3600, "cid": "g2"}]); _next_job()
    if why == "no Yes this month": setting("GOOGLE_CREDIT_PROVEN_AT", "2026-12-05T06:00:00Z")
    if why == "Google holds it back": setting("GOOGLE_CREDIT_PAUSED", "2027-01-20T06:00:00Z")
    if why == "switched off": setting("ULTRA_AHEAD_ON", "FALSE")
    if why == "paused": setting("PAUSED", "TRUE")
    if why == "no story lies ready": monkeypatch.setattr(ST, "first_list", lambda: [])
    if why == "the month is full": monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: True)
    with _at(at): assert PP.run(check_only=True) == "no" and "pictures" not in PP.run() and not bought


def test_a_try_that_brings_nothing_rests_until_tomorrow_and_costs_no_film_its_start(ultra, monkeypatch):
    _owed, bought = ultra; monkeypatch.setattr(SP, "StandIn", lambda ep, wd: bought.append(Maker("stand-in", wd, gone={"pictures"})) or bought[-1])
    from whatifs import publish as PUB; kept, up = [], PUB.drive_upload; monkeypatch.setattr(PUB, "drive_upload", lambda z, *a, **k: kept.append(zipfile.ZipFile(z).namelist()) or up(z, *a, **k))
    with _at(LATE): assert PP.run()["pictures"] == 0 and bought[-1].closed == 1
    with _at(LATE + 2 * H): assert PP.run(check_only=True) == "no"
    with _at(LATE + DAY): assert PP.run(check_only=True) == "yes"
    assert len(ST.rows("paid")) == len(kept) == 1 and [x for x in kept[0] if x.startswith("sheet_")] and all(x.startswith("sheet_") or x.endswith(".json") for x in kept[0]), kept      # the hunt (24 Dec 2026): the figures' sheets were paid before the pictures failed: they wait for the next try, and nothing else


def test_it_may_spend_what_pictures_cost_and_nothing_of_the_clips(setting):
    setting("STORY_ON", "TRUE"); st = ST.first_list()[1]; drawn = SP.rest_inr(st, {"clip": ST.filmed(st)}); assert 0 < drawn < SP.ahead_inr(st) < SP.rest_inr(st), "the pictures and their looks, less than pictures and clips"
