"""FOREVER 6 (22 Dec 2026, the audit's B1, B2, B3): the weekly paid model test runs only where the Shorts would use its winner; the prices of the Shorts'
makers are read weekly from fal's price list and a move of 10% or more goes into the plan, told once; the cheap maker of the pictures without the figure
stays after January. Fake mode, no key, no network."""
import datetime as dt, json
import pytest
from whatifs import bakeoff as BK, core, costguard as CG, eleven as EL, governor as G, looks as LK, makers as MK, samplekinds as SK, scout as SC, sellers as SL, steward as ST

UTC = dt.timezone.utc
T0 = dt.datetime(2027, 3, 7, 6, 0, tzinfo=UTC); WEEK = dt.timedelta(days=7)
CLIP = SK.KINDS["clip_heygen_768_5s"]["model"]; PLAIN = SK.KINDS["pic_plain"]["model"]; VOICE = EL.TTS["v4"]
ONLY_D = {"SHORT_SHARE_S1": "0", "SHORT_SHARE_S2": "0", "SHORT_SHARE_S3": "0", "SHORT_SHARE_D": "100"}


# ---------------------------------------------------------------- B1: the paid test
@pytest.fixture
def queue(monkeypatch, setting):
    calls = []; setting("MODEL_AUTO_UPGRADE_ON", "TRUE"); setting("MODEL_CANDIDATES", json.dumps([{"id": "x/v9", "usd": 0.3}]))
    monkeypatch.setattr(BK, "judge_pair", lambda *a: calls.append(a) or {"ok": True, "cur_score": 5.0, "new_score": 9.0}); return calls

def test_no_paid_test_while_every_short_buys_its_clips_from_its_own_cell(queue, setting):
    """Its winner would only change FAL_HERO_MODEL: no form-D Short is made with that."""
    for k, v in ONLY_D.items(): setting(k, v)
    assert ST.test_candidates(T0) is None and queue == [] and not json.loads(core.S("MODEL_PLANNED") or "{}")
    assert not ST.tests_on()

def test_the_test_runs_when_a_short_format_uses_the_hero_model(queue, setting):
    for k, v in dict(ONLY_D, SHORT_SHARE_S1="30").items(): setting(k, v)
    assert ST.tests_on() and ST.test_candidates(T0)["new_score"] == 9.0 and len(queue) == 1

def test_the_test_switch_off_is_as_before(queue, setting):
    for k, v in ONLY_D.items(): setting(k, v)
    setting("MODEL_TEST_SHORTS_ONLY", "FALSE"); assert ST.tests_on() and ST.test_candidates(T0) and len(queue) == 1
    setting("MODEL_AUTO_UPGRADE_ON", "FALSE"); assert not ST.tests_on()

def test_no_model_is_queued_with_a_promise_of_a_test_that_does_not_run():
    import inspect
    src = inspect.getsource(ST); assert src.count("tests_on()") >= 4, "every reader asks tests_on()"


# ---------------------------------------------------------------- B2: the prices
@pytest.fixture
def lists(monkeypatch, setting):
    """fal's price list: `bed` = {model: (price, unit)}."""
    bed = {CLIP: (0.035, "second"), PLAIN: (0.003, "megapixel"), VOICE: (0.08, "1000 characters")}
    for k, v in ONLY_D.items(): setting(k, v)
    setting("SHORT_PLAIN_KIND", "pic_plain"); setting("SHORT_VOICE_D", "voice_el_v4|George")
    monkeypatch.setattr(SC, "fal_prices", lambda ids: {i: {"unit_price": bed[i][0], "unit": bed[i][1]} for i in ids if i in bed}); return bed

def _told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("price|")]
def _clip_line(): return next(l for l in CG.lines("short", fmt="D") if l["key"] == "hero_clips")

def test_the_first_read_is_the_base_and_says_nothing(lists):
    a = LK.clip_usd(); assert MK.prices(T0) == [] and _told() == [] and LK.clip_usd() == a == SK.KINDS["clip_heygen_768_5s"]["bound"]

def test_a_dearer_clip_goes_into_the_plan_the_door_and_the_books_and_he_is_told_once(lists):
    MK.prices(T0); a, est, share = LK.clip_usd(), CG.total(CG.lines("short", fmt="D")), _clip_line()["unit_inr"]
    lists[CLIP] = (0.042, "second"); assert MK.prices(T0 + WEEK) == [CLIP]
    assert LK.clip_usd() == pytest.approx(a * 1.2) and MK.bound("clip_heygen_768_5s") == pytest.approx(a * 1.2) and _clip_line()["unit_inr"] == pytest.approx(share * 1.2, rel=1e-3)
    assert CG.total(CG.lines("short", fmt="D")) > est
    assert MK.prices(T0 + 2 * WEEK) == [] and len(_told()) == 1
    t = _told()[0]["text"]; assert "20% more" in t and "Nothing for you to do" in t and "month's money limit stays" in t, t

def test_what_is_booked_follows_a_dearer_price_so_the_cap_counts_what_is_paid(lists, monkeypatch, tmp_path):
    MK.prices(T0); lists[PLAIN] = (0.0045, "megapixel"); MK.prices(T0 + WEEK)
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda k: (True, "")); booked = []
    monkeypatch.setattr(SL, "cost", lambda item, prov, units, usd, ep, **k: booked.append((usd, k.get("basis"))))
    monkeypatch.setattr(SK, "call", lambda kind, *a, **k: {"state": "paid", "usd": 0.003, "data": b"x", "why": "", "model": PLAIN})
    SL.buy("pic_plain", "a road", "SHP1", str(tmp_path / "a.png")); assert booked == [(pytest.approx(0.0045), None)]
    monkeypatch.setattr(SK, "call", lambda kind, *a, **k: {"state": "unsettled", "usd": 0.003, "data": None, "why": "no answer", "model": PLAIN})
    with pytest.raises(SL.Unsettled): SL.buy("pic_plain", "a road", "SHP1", str(tmp_path / "b.png"))
    assert booked[1] == (pytest.approx(0.0045), "unsettled")

def test_a_cheaper_price_lowers_the_plan_but_never_the_door_or_the_books(lists):
    MK.prices(T0); a = LK.plan_usd(False); lists[PLAIN] = (0.0024, "megapixel"); MK.prices(T0 + WEEK)
    assert LK.plan_usd(False) == pytest.approx(a * 0.8) and LK.usd(False) == MK.bound("pic_plain") == SK.KINDS["pic_plain"]["bound"] and "20% less" in _told()[0]["text"]

def test_the_voice_goes_into_its_own_price_cell(lists):
    MK.prices(T0); lists[VOICE] = (0.10, "1000 characters"); assert MK.prices(T0 + WEEK) == [VOICE]
    assert core.S("PRICE_ELEVEN_V4_USD_1K", float) == pytest.approx(0.10); assert MK.prices(T0 + 2 * WEEK) == [] and core.S("PRICE_ELEVEN_V4_USD_1K", float) == pytest.approx(0.10) and len(_told()) == 1

@pytest.mark.parametrize("new", [(0.0375, "second"), None, (0, "second"), ("dear", "second")])
def test_a_small_move_or_an_unread_price_changes_nothing(lists, new):
    MK.prices(T0); a = LK.clip_usd()
    if new is None: lists.pop(CLIP)
    else: lists[CLIP] = new
    assert MK.prices(T0 + WEEK) == [] and LK.clip_usd() == a and _told() == []

def test_small_moves_add_up(lists):
    MK.prices(T0)
    for i, p in enumerate((0.037, 0.0385, 0.040)): lists[CLIP] = (p, "second"); MK.prices(T0 + (i + 1) * WEEK)
    assert LK.clip_usd() == pytest.approx(SK.KINDS["clip_heygen_768_5s"]["bound"] * 0.0385 / 0.035) and len(_told()) == 1

@pytest.mark.parametrize("new", [(0.21, "video"), (0.35, "second")])
def test_a_figure_that_cannot_be_compared_is_never_followed_and_said_once(lists, new):
    """Another unit, or a price ten times as high: the list is a base figure (PLATFORM_FACTS), never read into the plan on a guess."""
    MK.prices(T0); a = LK.clip_usd(); lists[CLIP] = new
    MK.prices(T0 + WEEK); MK.prices(T0 + 2 * WEEK); assert LK.clip_usd() == a and len(_told()) == 1 and "Claude" in _told()[0]["text"]

def test_an_unread_list_never_stops_the_week_and_the_switch_off_reads_nothing(lists, monkeypatch, setting):
    def boom(ids): raise RuntimeError("no answer")
    monkeypatch.setattr(SC, "fal_prices", boom); assert MK.prices(T0) == []
    setting("MAKER_PRICES_ON", "FALSE"); monkeypatch.setattr(SC, "fal_prices", lambda ids: pytest.fail("switched off")); assert MK.prices(T0) == []

def test_the_weekly_look_of_the_steward_reads_the_prices(lists, monkeypatch):
    got = []; monkeypatch.setattr(MK, "prices", lambda now=None: got.append(now) or []); MK.weekly({}, T0); assert got == [T0]
    import inspect; assert "MK.weekly(seen, now)" in inspect.getsource(ST.watch)

def test_a_moved_price_is_read_again_by_the_months_share(): assert "MAKER_PRICES" in G.SHARE_CELLS


# ---------------------------------------------------------------- B3: the cheap maker stays
def test_the_entry_of_january_stands_until_another_one(setting):
    at = lambda *a: dt.datetime(*a, tzinfo=UTC)
    for t, want in ((at(2026, 12, 31, 23), "pic_google"), (at(2027, 1, 1), "pic_plain"), (at(2027, 2, 1), "pic_plain"), (at(2027, 7, 1), "pic_plain"), (at(2028, 5, 1), "pic_plain")):
        assert LK.plain_kind(t) == want, t
    setting("SHORT_PLAIN_BY_MONTH", '{"2027-01": "pic_plain", "2027-06": "pic_google"}')
    assert [LK.plain_kind(at(2027, m, 5)) for m in (5, 6, 9)] == ["pic_plain", "pic_google", "pic_google"]
    setting("SHORT_PLAIN_BY_MONTH", '{"2027-01": "pic_plain", "2027-06": "pic_nobody"}'); assert LK.plain_kind(at(2027, 8, 1)) == "pic_plain"      # an entry that names no maker is passed over


def test_a_newer_model_the_shorts_do_not_use_asks_him_nothing(monkeypatch, setting):
    """Before: 'its price or inputs could not be read safely. Want it tested?' - not true, and a question about a clip no Short is made with."""
    from tests.test_v101_steward import _quiet
    for k, v in ONLY_D.items(): setting(k, v)
    _quiet(monkeypatch); newer = "fal-ai/kling-video/v3.5/pro/image-to-video"
    fetch = lambda url: (f'<a href="/models/{newer}">x</a>' if "explore" in url else "For 5s video your request will cost $0.35")
    monkeypatch.setattr(SC, "fal_licence", lambda ids: {i: "commercial" for i in ids})
    assert ST.watch(fetch=fetch, now=T0)["new"] == [newer] and not json.loads(core.S("MODEL_CANDIDATES") or "[]")
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "model_new"]
