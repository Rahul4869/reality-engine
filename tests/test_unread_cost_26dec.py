"""AN UNREADABLE COST CELL IS NO FREE MONEY (26 Dec 2026): a figure that cannot be read was left out of the sum, so more seemed to be left than there was. Now nothing is bought until it can be read; the count kept outside the
Sheet mends it by itself where it knows it. With it: the long films' public count is the comic films' own, a joined film leaves the films still owed their money, and the evening of 31 December loses no day. Fake mode, no keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G, outbook as OB, publicdoor as DOOR, push as PU, makeup as MU, release as REL, shorts2 as SH, unwatched as UNW, dash as DS

UTC = dt.timezone.utc
def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)

def paid(inr, cid="c1", **more):
    core.store().append("Cost_Log", [dict({"ts": core.iso(), "item": "fal_image", "provider": "fal", "units": 1, "basis": "", "episode_id": "SH1", "cid": cid, "inr": inr}, **more)]); core.refresh_spend()

@pytest.mark.parametrize("bad", ["#REF!", "about 40", "12,5", "nan", "inf"])
def test_nothing_is_bought_while_a_cost_of_this_month_cannot_be_read(setting, bad):
    paid(40.0, "c0"); assert G.remaining_inr() > 1000 and G.fits(10.0)
    paid(bad); before = len(core.store().rows("Run_Log")); assert G.remaining_inr() == 0 and not G.fits(10.0) and G.production_room_inr() <= 0 and G.monthly_cap_reached() and G.monthly_cap_reached(maintenance=True)
    for kind in ("extra", "film", "push", "breakout", "quality"):
        ok, why = G.extras_allowed(5.0, kind=kind); assert not ok and "cannot be read" in why, (kind, why)
    said = [r for r in core.store().rows("Run_Log")[before:] if "cannot be read" in str(r)]; assert len(said) <= 1

def test_an_order_is_refused_and_not_sent(setting):
    paid("#REF!")
    with pytest.raises(G.NoRoom):
        with G.holding(10.0, "fal_image", "fal", "SH1"): raise AssertionError("it was sent")

def test_a_figure_with_thousands_marks_is_read_and_an_old_month_shuts_nothing():
    was = core.month_spend(); paid("1,234.50"); assert core.month_spend() == pytest.approx(was + 1234.5) and G.remaining_inr() > 0
    paid("#REF!", "c2", ts="2020-01-02T00:00:00Z"); assert G.remaining_inr() > 0
    paid("", "c3"); assert G.remaining_inr() > 0

class KV:
    def __init__(self): self.d = {}
    def get(self, k): return self.d.get(k)
    def put(self, k, v): self.d[k] = v; return 200

def test_the_count_outside_the_sheet_mends_the_cell_by_itself(setting, monkeypatch):
    kv = KV(); monkeypatch.setattr(DS, "_kv", lambda: kv); paid(40.0); UNW.keep_spend("produce"); was = core.month_spend(); core.store().update("Cost_Log", "cid", "c1", {"inr": "#REF!"}); core.refresh_spend(); assert G.remaining_inr() == 0
    UNW.check_spend("produce"); assert core.month_spend() == pytest.approx(was) and G.remaining_inr() > 0 and not core.S("SPEND_LOWERED")
    assert not [r for r in core.store().rows("Owner_Actions") if "cost_unread" in str(r.get("dedupe_key"))]

@pytest.mark.parametrize("outside", [True, False])
def test_what_nobody_knows_is_told_once_and_the_card_leaves_when_it_is_mended(setting, monkeypatch, outside):
    kv = KV() if outside else None; monkeypatch.setattr(DS, "_kv", lambda: kv); paid("#REF!"); UNW.check_spend("produce"); UNW.check_spend("produce")
    cards = lambda: [r for r in core.store().rows("Owner_Actions") if "cost_unread" in str(r.get("dedupe_key"))]
    assert len(cards()) == 1 and G.remaining_inr() == 0
    core.store().update("Cost_Log", "cid", "c1", {"inr": 40}); core.refresh_spend(); UNW.check_spend("produce")
    assert G.remaining_inr() > 0 and str(cards()[0].get("state") or cards()[0].get("status")).lower() not in ("open", "")


# ------------------------------------------------------------------ the public count, the joined film, the turn of the year
JAN1 = T("2027-01-01 12:00")
@pytest.fixture
def long(setting, monkeypatch):
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SET_ON", "FALSE")): setting(k, v)
    for m in (G, PU, MU, SH): monkeypatch.setattr(m, "now_utc", lambda: JAN1)

def film(i, fmt): core.store().append("Specials", [{"id": f"SF{i}", "kind": "setfilm", "format": fmt, "ts": "2027-01-02T10:00:00Z", "status": "POSTED", "yt_id": f"yt{i}"}])

def test_a_sets_film_takes_no_public_place_of_the_comic_films(long):
    for i in range(12): film(i, "set")
    core.store().append("Specials", [{"id": "SCnew", "kind": "setfilm", "format": "comic", "ts": "2027-01-03T10:00:00Z", "status": "", "yt_id": ""}])
    assert DOOR.month_full("setfilm", "SCnew", JAN1) == ""
    for i in range(20, 32): film(i, "comic")
    assert "12 of 12" in DOOR.month_full("setfilm", "SCnew", JAN1)
    film(40, "set"); assert DOOR.month_full("setfilm", "SF40", JAN1) == ""      # a set's film has its own count (SET_FILMS_MONTH), as before the long films came first

def test_a_joined_film_leaves_the_films_still_owed_their_money(long, monkeypatch):
    room = [12 * 450.0 + 99]; monkeypatch.setattr(G, "production_room_inr", lambda: room[0]); monkeypatch.setattr(OB, "others_inr", lambda again=False: 0.0); monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 0.0)
    ok, why = G.extras_allowed(100.0, kind="film"); assert not ok and "12 film" in why, why
    room[0] += 1; assert G.extras_allowed(100.0, kind="film")[0]
    room[0] = 100.0; assert G.extras_allowed(100.0, kind="film", ref="SC1")[0]      # one of the films that are owed asks for itself

def test_the_evening_of_31_december_gives_no_second_short_and_takes_none_from_january(setting, monkeypatch):
    """The months turn at 00:00 UTC, his day at 18:30 UTC. A Short made at 19:00 UTC on 31 December is December's in count and money and the film of his 1 January; the next is free on his 2 January, and January still has all ten."""
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31")): setting(k, v)
    monkeypatch.setattr(REL, "no_way_up", lambda now=None: "")
    core.store().append("Specials", [{"kind": "short", "id": "SHT1", "ts": "2026-12-31T19:00:00Z", "made": "2026-12-31T19:00:00Z", "status": "POSTED"}])
    def ask(now):
        for m in (G, PU, MU, SH): monkeypatch.setattr(m, "now_utc", lambda: now)
        return SH.cadence(now)
    assert "made today" in ask(T("2026-12-31 23:00"))[1] and "made today" in ask(T("2027-01-01 06:00"))[1]
    ok, why = ask(T("2027-01-01 18:31")); assert "made today" not in why and "this month" not in why, why
    assert G.shorts_plan(T("2027-01-01 18:31")) == 10 and SH.made_this_month() == 0


@pytest.fixture(autouse=True)
def tops(setting):
    """26 Dec 2026: the month's tops are now 20 and 20 (COMIC_FILMS_MONTH, SHORTS_BESIDE_LONG). These tests read the money left beside a top, so they plant the 12 and 10 they were written with."""
    setting("COMIC_FILMS_MONTH", "12"); setting("SHORTS_BESIDE_LONG", "10")
