"""While YouTube may be reading the channel for the Partner Program nothing of ours is renamed, given another cover or hidden for a while (1 Jan 2027). Offline; every film here is made up."""
import datetime as dt
import pytest
from whatifs import besidehit as BH, clickrules as CK, core, daytwo as DT, ypp as YPP
from tests.test_daytwo_27dec import _fake_media, _plant_film, _special

NOW = dt.datetime(2027, 6, 10, 12, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)


def _card(key, at, status="OPEN"):
    core.store().append("Owner_Actions", [{"id": f"A{key}", "created": core.iso(at), "kind": "ypp_tier", "dedupe_key": key, "status": status, "text": "t"}])


@pytest.fixture
def film(monkeypatch, setting):
    monkeypatch.setattr(DT, "_lawful", lambda t, words="": True)
    for k in ("DAY_TWO_ON", "CLICK_RULES_ON", "LONG_COLD_ON", "WAKE_ON"): setting(k, "TRUE")
    calls = _fake_media(monkeypatch); _plant_film("AA", NOW - 2 * D, title="What If Old A", reach_days=[(0, 50, 0.05), (1, 40, 0.05)], title_b="What If New A"); return calls


def test_the_card_that_says_apply_opens_the_review_by_itself_and_it_ends_by_itself():
    assert YPP.in_review(NOW) is False
    _card("ypp_bar:1000:4000:10000000", NOW - 3 * D, status="ANSWERED")
    assert YPP.in_review(NOW) and YPP.in_review(NOW + 40 * D) and not YPP.in_review(NOW + 43 * D)


def test_a_card_that_comes_again_every_two_weeks_does_not_hold_for_ever():
    """notify._afresh writes a new day on a card only he can answer: the review is counted from the day the card was made, which its id carries."""
    born = NOW - 2 * D; row = {"id": "A" + born.strftime("%Y%m%d%H%M%S%f") + "07", "created": core.iso(born), "kind": "ypp_tier", "dedupe_key": "ypp_tier_500", "status": "OPEN", "text": "t"}
    core.store().append("Owner_Actions", [row])
    for d in (15, 30, 45): core.store().update("Owner_Actions", "id", row["id"], {"created": core.iso(born + d * D)})
    assert YPP.in_review(born + 10 * D) and not YPP.in_review(born + 16 * D) and not YPP.in_review(born + 46 * D)      # never tapped: two weeks from the day it was made, not from the day it came again


def test_a_card_nobody_answered_holds_two_weeks_and_one_he_answered_as_long_as_youtube_reads():
    """1 Jan 2027: a card he never tapped froze every cover and title for 45 days though nobody had applied."""
    _card("ypp_bar:1000:4000:10000000", NOW - 3 * D); assert YPP.in_review(NOW + 10 * D) and not YPP.in_review(NOW + 12 * D)
    core.store().update("Owner_Actions", "id", "Aypp_bar:1000:4000:10000000", {"status": "ANSWERED", "answered_at": core.iso(NOW + 30 * D), "answer": "OK", "channel": "dash"})      # the day he applied
    assert YPP.in_review(NOW + 31 * D) and YPP.in_review(NOW + 74 * D) and not YPP.in_review(NOW + 76 * D)
    core.store().update("Owner_Actions", "id", "Aypp_bar:1000:4000:10000000", {"channel": "self", "answer": "closed by the pipeline"}); assert not YPP.in_review(NOW + 31 * D)      # the pipeline's own closing is no answer of his


def test_a_refusal_he_told_of_holds_as_before():
    _card("ypp_tier|refused|2027-06-01|first", NOW - 20 * D); assert YPP.in_review(NOW)


def test_his_cell_says_it_better_than_the_card(setting):
    _card("ypp_tier_500", NOW - 3 * D)
    setting("YPP_REVIEW", "NO"); assert not YPP.in_review(NOW)
    setting("YPP_REVIEW", (NOW + 20 * D).date().isoformat()); assert YPP.in_review(NOW + 60 * D) and not YPP.in_review(NOW + 66 * D)
    setting("YPP_REVIEW", "in review"); assert YPP.in_review(NOW + 400 * D)      # words nobody can date hold until they are changed


def test_a_channel_that_earns_is_accepted_and_only_a_refusal_or_a_stop_holds_it_again(setting):
    setting("YPP_REVIEW", "IN"); _card("ypp_bar:1000:4000:10000000", NOW - 3 * D); assert not YPP.in_review(NOW)
    _card("ypp_tier|income|2027-06-09|stopped", NOW - D); assert YPP.in_review(NOW)


def test_the_first_income_writes_accepted_into_the_cell(monkeypatch, setting):
    setting("YPP_REVIEW", ""); _card("ypp_tier_500", NOW - 20 * D, status="ANSWERED"); assert YPP.in_review(NOW)
    monkeypatch.setattr(YPP, "_query", lambda *a, **k: {"rows": [["yt1", 500, 0.0]]} if k.get("dims") == "video" else {"rows": [["video", 0.0]]}); YPP.claim_watch(NOW); assert YPP.in_review(NOW)
    monkeypatch.setattr(YPP, "_query", lambda *a, **k: {"rows": [["yt1", 500, 1.25]]}); YPP.claim_watch(NOW)
    assert core.S("YPP_REVIEW") == "IN" and not YPP.in_review(NOW)
    setting("YPP_REVIEW", (NOW - 2 * D).date().isoformat()); YPP.claim_watch(NOW); assert YPP.in_review(NOW)      # applied anew two days ago: the income is from before


def test_cards_that_cannot_be_read_hold(monkeypatch):
    class Broken:
        def rows(self, tab): raise RuntimeError("away")
    monkeypatch.setattr(YPP, "store", lambda: Broken()); assert YPP.in_review(NOW)


def test_day_two_waits_out_the_review_and_goes_on_by_itself(film, setting):
    setting("YPP_REVIEW", NOW.date().isoformat())
    assert DT.read(NOW) == [] and film["titles"] == [] and film["thumbs"] == [] and _special("AA")["title"] == "What If Old A" and not DT.row("AA")
    setting("YPP_REVIEW", "IN"); assert DT.read(NOW) == [("AA", "a")] and film["titles"] == [("yt_AA", "What If New A")]


def test_a_change_made_before_is_not_put_back_during_the_review_but_after_it(film, setting):
    _plant_film("BB", NOW - 2 * D, title="What If Old B", reach_days=[(0, 900, 0.02), (1, 900, 0.02), (3, 900, 0.001), (4, 900, 0.001)]); DT.read(NOW); film["thumbs"].clear()
    setting("YPP_REVIEW", NOW.date().isoformat()); assert DT.read(NOW + 3 * D) == [] and film["thumbs"] == []
    setting("YPP_REVIEW", "IN"); assert ("BB", "worse") in DT.read(NOW + 4 * D) and film["thumbs"] == [("yt_BB", "cover1.jpg")]


def test_the_wake_list_waits_too(film, monkeypatch, setting):
    asked = []; monkeypatch.setattr(BH, "waves", lambda now=None: asked.append(1) or [])
    setting("YPP_REVIEW", NOW.date().isoformat()); assert DT.wake(NOW) == [] and asked == []
    setting("YPP_REVIEW", "IN"); DT.wake(NOW); assert asked == [1]


def test_the_daily_cover_rule_waits_too(monkeypatch, setting):
    from whatifs import publish as PUB
    put = []; monkeypatch.setattr(PUB, "yt_status", lambda v: "public"); monkeypatch.setattr(CK, "_set_cover", lambda fid, vid, n: put.append(n) or True)
    CK.note("CC", vid="yt_CC", posted=core.iso(NOW - 4 * D)); monkeypatch.setattr(CK, "decide", lambda *a: ("B", {}))
    setting("YPP_REVIEW", NOW.date().isoformat()); assert CK.after_posting(NOW) == [] and put == []
    setting("YPP_REVIEW", "IN"); assert CK.after_posting(NOW) == [("CC", "B")] and put == [2]


def test_every_other_road_that_renames_or_hides_asks_first():
    import inspect
    from whatifs import manage as MG, packaging as PK, reachhelps as RH, storycold as SC
    for f in (RH.wake, SC.new_title, PK.rotate_tick, MG._judge_swaps, MG.pkg_rescue): assert "in_review(" in inspect.getsource(f), f
