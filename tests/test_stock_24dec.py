"""24 Dec 2026 (help desk 4: what would a stock of four finished films change?): with STORY_FILMS_AHEAD at 4 a film is made every day until four finished ones wait, and they go public evenly over
the month, so that a refused film leaves no hole. It ships at 0: made and shown one by one, each film after the numbers of those before it."""
import datetime as dt
import pytest, time_machine
from whatifs import core, launch as LA, release as REL, shorts2 as SH2, storyshort as ST
from tests.test_follow2_gap import _clean, _up      # noqa: F401 - fixture
from tests.test_v12_release import H, NOW, _short

T = dt.datetime(2027, 1, 12, 9, tzinfo=dt.timezone.utc)      # half past two in the afternoon, India time

@pytest.fixture
def january(setting):
    for k, v in (("STORY_ON", "TRUE"), ("PAUSED", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_PER_MONTH", "12"), ("SPLIT_ON", "FALSE"), ("PUSH_ON", "FALSE"), ("LAST_MONTH_CAP", "13250")): setting(k, v)
    setting("SHORTS_BESIDE_LONG", "12")      # 26 Dec 2026: the stories' top is 20 now; these tests read the pace of twelve a month, so they plant the count they were written with

def _film(k, hours, status="POSTED", yt="V", **kw):
    t = core.iso(T - hours * H); core.store().append("Specials", [dict({"ts": t, "made": t, "id": f"SH{k}", "kind": "short", "slate": f"{ST.MARK}s{k}", "status": status, "yt_id": yt and yt + str(k)}, **kw)])

def test_it_ships_switched_off(): assert core.DEFAULTS["STORY_FILMS_AHEAD"][0] == "0"

def test_a_film_is_made_every_day_until_four_wait(january, setting):
    _film(1, 26); assert SH2.cadence(T)[0] is False      # twelve a month: the next one in more than a day
    setting("STORY_FILMS_AHEAD", "4"); assert SH2.cadence(T)[0] is True
    for k in (2, 3, 4): _film(k, 26 + 24 * k, "UPLOAD_WAITING (one film a day: it goes out on the next)", "")
    _film(5, 200, "FILE_HELD (film_verdict)", ""); assert SH2.stock(T) == 3 and SH2.cadence(T)[0] is True      # what will never be shown is no stock
    _film(6, 26, "UPLOAD_WAITING (one film a day: it goes out on the next)", ""); assert SH2.stock(T) == 4 and SH2.cadence(T)[0] is False
    core.store().replace("Specials", []); _film(7, 6); assert SH2.cadence(T)[0] is False      # never two in a day

@pytest.mark.parametrize("ahead,hours,waits", [("0", 21, False), ("4", 21, True), ("4", 60, False)])
def test_what_waits_goes_out_evenly_and_not_one_a_day(monkeypatch, setting, ahead, hours, waits):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); _short(monkeypatch, setting, "SHST1"); core.store().update("Specials", "id", "SHST1", {"slate": f"{ST.MARK}shst1"})
    for k, v in (("STORY_FILMS_AHEAD", ahead), ("SHORTS_PER_MONTH", "12"), ("PUSH_ON", "FALSE"), ("STORY_ON", "TRUE"), ("LAST_MONTH_CAP", "13250")): setting(k, v)
    from whatifs import makeup as MU; monkeypatch.setattr(MU, "_paid_for", lambda now: 8)      # money for eight more in the sixteen days left: no count ends a month (board row 5)
    _up("SHX", hours); assert REL._same_day("SHST1", NOW) is waits
    if waits: core.store().update("Specials", "id", "SHST1", {"follow_of": "SHX"}); assert REL._same_day("SHST1", NOW) is False      # the next film of a hit is that day's film
