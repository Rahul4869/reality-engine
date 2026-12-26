"""HOUR 6 ACTS AND A HIT GETS FIVE FOLLOW-UPS (row L43, 25 Dec 2026). Of 464 new Shorts of 111 channels read every four hours, 45 of the 47 over 3,000 views at hour 6 passed 10,000, 3 of the 36 with 1,000 to 3,000 did
(NOTES A5, one maker's own count). So 3,000 public views in the first six hours order the follow-ups at that tick, and two weak follow-ups end no hit before five were made. Offline, no money."""
import datetime as dt, json

import pytest

from tests.test_row20_24dec import hit, nxt
from tests.test_story_write import asked      # noqa: F401 - fixture
from tests.test_v12_ladder import NOW, _monitored, _quiet, _short
from whatifs import breakout as BRK, core, ladder as LAD, makeup as MU, notify as NT, publish as PUB, shorts2 as SH, storyshort as ST

H = lambda h: NOW + dt.timedelta(hours=h)
def ordered(): return [q["video_key"] for q in core.store().rows("Breakout_Queue")]
def up(key, age_h): _short(key, "p " + key, 0, now=H(-age_h))
def snap(key, age_min, views, ts=None): core.store().append("Snapshots", [{"ts": core.iso(ts or H(-72)), "yt_id": "yt_" + key, "video_key": key, "kind": "short", "age_min": age_min, "views": views}])


@pytest.fixture
def live(monkeypatch, setting):
    """The cells as they ship; YouTube Analytics is not to be asked."""
    _quiet(monkeypatch)
    for k in ("HIT_VIEWS_6H", "HIT_VIEWS", "WINNER_FLOOR_VIEWS", "WINNER_ENGAGED_MIN", "WINNER_APV_MIN"): setting(k, core.DEFAULTS[k][0])
    monkeypatch.setattr(PUB, "yt_retention", lambda *a: pytest.fail("Analytics runs 48 to 72 hours late: hour 6 never waits for it")); return setting


# ------------------------------------------------------------------ the reading that acts
@pytest.mark.parametrize("age, views, yes", [
    (2, 3000, True), (6, 3000, True), (6, 2999, False),              # by hour 6
    (6.9, 3450, True), (6.9, 3449, False), (9, 4500, True), (9, 4499, False),      # the tick comes when it comes: a later reading asks for the same pace, 500 an hour
    (12, 6000, True), (12.1, 19999, False), (12.1, 20000, True)])    # then the hit line and the two marks decide, as before
def test_three_thousand_by_hour_six_orders_at_that_tick(monkeypatch, live, age, views, yes):
    up("SHH", age); _monitored(monkeypatch, {"yt_SHH": views}); BRK.monitor(NOW); assert ordered() == (["SHH"] if yes else [])


def test_the_order_is_due_at_once_and_once_and_says_its_own_line(monkeypatch, live):
    up("SHH", 6); _monitored(monkeypatch, {"yt_SHH": 3400}); BRK.monitor(NOW); assert SH.order_due(NOW)["video_key"] == "SHH"
    card, = [a["text"] for a in core.store().rows("Owner_Actions") if a.get("kind") == "breakout"]; assert "3400 views" in card and "after 6 hours" in card and "the line is 3000" in card
    assert float(LAD.row("SHH")["multiple"]) == 1.13; BRK.monitor(H(1)); assert ordered() == ["SHH"]


def test_with_three_films_read_at_hour_six_it_is_three_times_our_own_middle_and_never_under_the_line(monkeypatch, live):
    for i, v in enumerate((1900, 2000, 2100)): _short(f"SHO{i}", f"po{i}", 9, now=NOW); snap(f"SHO{i}", 280, 5); snap(f"SHO{i}", 365, v); snap(f"SHO{i}", 1400, 90000)
    snap("E9r1", 360, 9)                                             # a reel cut from a long video is another product
    up("SHA", 6); up("SHB", 6); _monitored(monkeypatch, {"yt_SHA": 6000, "yt_SHB": 5999}); BRK.monitor(NOW); assert ordered() == ["SHA"]


def test_a_small_middle_never_lowers_the_line_and_the_old_channel_is_in_no_middle(monkeypatch, live):
    for i in range(3): _short(f"SHO{i}", f"po{i}", 9, now=NOW); snap(f"SHO{i}", 360, 100)
    up("SHA", 6); up("SHB", 6); _monitored(monkeypatch, {"yt_SHA": 3000, "yt_SHB": 2999}); BRK.monitor(NOW); assert ordered() == ["SHA"]
    for r in core.store().rows("Snapshots"): core.store().update("Snapshots", "yt_id", r["yt_id"], {"views": 9000})
    live("JUDGE_FROM", core.iso(H(-48))); up("SHC", 6); _monitored(monkeypatch, {"yt_SHC": 3000}); BRK.monitor(NOW); assert ordered() == ["SHA", "SHC"]


def test_his_stop_an_unread_count_and_the_two_cells_hold_it(monkeypatch, live):
    up("SHS", 6); BRK._answer({}, "BREAKOUT NO SHS"); up("SHU", 6); monkeypatch.setattr(BRK, "_views", lambda ids: {"yt_SHS": 5000}); BRK.monitor(NOW); assert [q["status"] for q in core.store().rows("Breakout_Queue")] == ["DECLINED"]
    _monitored(monkeypatch, {"yt_SHU": 5000}); live("HIT_VIEWS_6H", "0"); BRK.monitor(NOW); assert ordered() == ["SHS"]
    live("HIT_VIEWS_6H", "3000"); live("HIT_VIEWS", "0"); BRK.monitor(NOW); assert ordered() == ["SHS"]


# ------------------------------------------------------------------ five follow-ups
def follow(*v48, status="POSTED"):
    """The follow-ups of SHH, a day apart; the 48-hour count of each, None = not read yet."""
    n = len([r for r in core.store().rows("Specials") if r.get("follow_of")])
    for i, v in enumerate(v48, n + 1):
        core.store().append("Specials", [{"ts": core.iso(H(24 * i)), "id": f"SHF{i}", "kind": "short", "made": core.iso(H(24 * i)) if status == "POSTED" else "", "status": status, "yt_id": f"ySHF{i}", "follow_of": "SHH", "premise": f"p{i}"}])
        if v is not None: core.store().append("Monitor48", [{"yt_id": f"ySHF{i}", "kind": "short", "video_key": f"SHF{i}", "published": core.iso(H(24 * i)), "v48": v}])
def open_(d): return (SH.open_hit(H(24 * d)) or {}).get("video_key")


@pytest.fixture
def won(monkeypatch, live): up("SHH", 6); _monitored(monkeypatch, {"yt_SHH": 3400}); BRK.monitor(NOW)


def test_weak_follow_ups_end_nothing_before_five_were_made_and_everything_after(won):
    follow(10, 10, 10, None); assert open_(4.5) == "SHH" and LAD.hits_over(H(108)) == 0
    follow(None, status=SH.MAKING); assert open_(5.1) == "SHH"                                       # the fifth is only being made: it may still fail
    core.store().update("Specials", "id", "SHF5", {"status": "POSTED", "made": core.iso(H(121))}); assert open_(5.5) is None and LAD.hits_over(H(132)) == 1
    card = next(a for a in core.store().rows("Owner_Actions") if a.get("kind") == "breakout"); assert card["status"] == "ANSWERED" and "five" in card["answer"]


def test_a_try_that_was_held_or_failed_is_none_of_the_five(won): follow(10, 10, 10, 10); follow(None, status="HELD (short_open)"); follow(None, status="FAILED (x)"); assert open_(7) == "SHH"


def test_a_hit_that_still_pulls_goes_on_after_five(won): follow(*[5000] * 6); assert open_(7) == "SHH"


def test_two_held_tries_still_end_the_series(won):
    """The money stop of before stands: nothing is paid for a third held try."""
    LAD.order_tried("SHH", "held: x", NOW); LAD.order_tried("SHH", "held: y", H(7)); assert open_(1) is None and SH.order_due(H(24)) is None


# ------------------------------------------------------------------ each its own story; hours apart
def test_a_storys_follow_up_is_a_story_and_the_writer_of_the_fifth_sees_the_hit_and_the_four_before_it(asked):      # noqa: F811
    st = hit(); order = {"after": "SH1", "title": st["title"]}
    for n in range(2, 6):
        x = json.loads(json.dumps(ST.read(nxt()))); x["title"] = f"twist number {n}"; ST.keep(x, f"SH{n}")
    w = ST.ask_words(order); assert "WHAT HAPPENED IN IT" in w and all(f"- twist number {n}: " in w.split("never again either")[1] for n in range(2, 6)) and "BRING a new event" in w
    assert ST.again(ST.read(nxt()), ST._kin(ST.past(), order)).startswith("twist number")      # and one of them told once more in the same words is held


def test_two_films_of_the_channel_are_five_hours_apart(): assert MU.OWED_GAP_MIN_H == 5
