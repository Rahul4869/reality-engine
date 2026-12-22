"""The hit path (the desk's ruling C5 of 22 Dec 2026, live on the day of the first public Short): 20,000 public views order the follow-up by themselves,
the follow-up's subject is a judged premise of the bench, one hit has one owner, and no share of a Short form can stop all Shorts."""
import datetime as dt, json
import pytest
from tests.test_v12_ladder import NOW, _monitored, _quiet, _short
from whatifs import core, breakout as BRK, ladder as LAD, notify as NT, publish as PUB, push as PU, shorts2 as SH

def H(h): return NOW + dt.timedelta(hours=h)
def queue(): return core.store().rows("Breakout_Queue")

@pytest.fixture
def ours(monkeypatch, setting):
    """The shipped winner's bars and our own channel's numbers: 44% engaged, 60% watched (the ruling's 61 of 140) - under both bars."""
    _quiet(monkeypatch)
    for k in ("WINNER_FLOOR_VIEWS", "WINNER_ENGAGED_MIN", "WINNER_APV_MIN"): setting(k, core.DEFAULTS[k][0])
    asked = []
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: asked.append(vid) or (0.44, 60.0)); monkeypatch.setattr(PUB, "yt_engaged", lambda vid, s: 100)
    return asked

# ------------------------------------------------------------------ 1. a hit counts by public views alone
def test_20000_views_at_hour_9_are_ordered_at_44_percent_engaged_and_19999_are_not(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHN", "p near", 0, now=H(-9))
    _monitored(monkeypatch, {"yt_SHH": 20000, "yt_SHN": 19999}); BRK.monitor(NOW)
    assert [(q["video_key"], q["status"], int(q["left"])) for q in queue()] == [("SHH", "ORDERED", 1)] and SH.order_due(NOW)["video_key"] == "SHH"
    assert ours == []                                                                              # YouTube Analytics is not waited for, nor asked
    card = [a for a in core.store().rows("Owner_Actions") if a.get("kind") == "breakout"]; assert len(card) == 1 and "20000 views" in card[0]["text"] and "after 9 hours" in card[0]["text"]
    from whatifs.org import memos as MEM
    pm = [m for m in MEM.rows(core.store()) if m["type"] == "performance_memo"]; assert [m["evidence"][0]["source"] for m in pm] == ["Snapshots:yt_SHH"]      # hour 9 stands on tab Snapshots; Monitor48 holds the two marks only
    assert [(x["yt_id"], int(x["views"])) for x in core.store().rows("Snapshots")] == [("yt_SHH", 20000), ("yt_SHN", 19999)]
    BRK.monitor(H(1)); assert len(queue()) == 1 and LAD.row("SHH")["note"].count("winner at") == 1      # one order, one note, however often it is read

def test_the_marks_never_say_not_followed_of_a_hit_and_the_old_bars_stay_under_it(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHN", "p near", 0, now=H(-9))
    _monitored(monkeypatch, {"yt_SHH": 20000, "yt_SHN": 19999}); BRK.monitor(NOW); BRK.monitor(H(16))      # hour 25: the 24-hour mark
    assert "not followed" not in LAD.row("SHH")["note"] and "yt_SHH" not in ours
    assert "not followed: only 44%" in LAD.row("SHN")["note"] and [q["video_key"] for q in queue()] == ["SHH"]

def test_with_a_history_a_hit_is_three_times_our_usual_48_hours_too(monkeypatch, ours):
    for i, v in enumerate((9000, 10000, 11000)): _short(f"SHO{i}", f"po{i}", 9, now=NOW, v48=v)      # the usual: 10,000 at 48 hours
    core.store().append("Monitor48", [{"yt_id": "reelx", "video_key": "E9#r1", "kind": "short", "v48": 10}])      # another product: never in the median
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHN", "p near", 0, now=H(-9))
    _monitored(monkeypatch, {"yt_SHH": 30000, "yt_SHN": 29999}); BRK.monitor(NOW)
    assert [q["video_key"] for q in queue()] == ["SHH"]

def test_his_stop_on_that_short_wins_before_and_after_the_order(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHS", "p stopped", 0, now=H(-9)); BRK._answer({}, "BREAKOUT NO SHS")
    _monitored(monkeypatch, {"yt_SHH": 20000, "yt_SHS": 25000}); BRK.monitor(NOW)
    assert {q["video_key"]: q["status"] for q in queue()} == {"SHS": "DECLINED", "SHH": "ORDERED"}
    card = next(a for a in core.store().rows("Owner_Actions") if a.get("kind") == "breakout"); assert NT.answer(card["id"], "BREAKOUT NO SHH").startswith("stopped")
    _monitored(monkeypatch, {"yt_SHH": 90000, "yt_SHS": 90000}); BRK.monitor(H(2)); BRK.monitor(H(16))
    assert [q["status"] for q in queue()] == ["DECLINED", "DECLINED"] and SH.order_due(H(16)) is None

def test_a_hit_needs_a_read_count_a_topic_of_its_own_and_its_cell(monkeypatch, ours, setting):
    st = core.store(); st.append("Episodes", [{"episode_id": "E1", "slot_et": core.iso(H(-9)), "yt_id": "long1", "reel1_yt": "reel1", "premise": "p"}])
    _short("SHU", "p unread", 0, now=H(-9)); monkeypatch.setattr(BRK, "_views", lambda ids: {"reel1": 500000, "long1": 500000}); BRK.monitor(NOW); assert queue() == []
    setting("HIT_VIEWS", "0"); _monitored(monkeypatch, {"yt_SHU": 90000}); BRK.monitor(NOW); assert queue() == []      # 0 = off: the marks and their bars decide, as before
    setting("HIT_VIEWS", core.DEFAULTS["HIT_VIEWS"][0]); BRK.monitor(NOW); assert [q["video_key"] for q in queue()] == ["SHU"]

# ------------------------------------------------------------------ one hit, one owner: the ladder's order; the push follows the same order and counts the same Shorts
@pytest.fixture
def pushing(setting):
    setting("PUSH_ON", "TRUE")

def _followed(key, hours):
    """What the live path starts, tick by tick (shorts2.run asks the ladder's order first, the push's after it), each one made: the ids."""
    out = []
    for h in range(hours):
        now = H(h); q = SH.order_due(now); push = not q
        q = q or PU.order_due(now)
        if not q: continue
        sid = f"{'PSH' if push else 'BRK'}{now:%Y%m%d%H%M}"; assert q["video_key"] == key
        core.store().append("Specials", [{"ts": core.iso(now), "id": sid, "kind": "short", "format": "D", "premise": f"new {h}", "status": "POSTED", "made": core.iso(now)}])
        LAD.order_done(key, sid, now); out.append((h, sid[:3]))
    return out

def test_a_hit_with_the_push_on_gets_seven_follow_ups_in_all_one_a_day(monkeypatch, ours, pushing):
    _short("SHH", "p hit", 0, now=H(-9)); _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW)
    assert _followed("SHH", 24 * 10) == [(0, "BRK")] + [(24 * d, "PSH") for d in range(1, 7)] and len(queue()) == 1      # his item 640: seven days, seven Shorts, the ladder's own one among them

def test_a_hit_with_the_push_off_gets_the_ladders_one(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW)
    assert _followed("SHH", 24 * 10) == [(0, "BRK")]

def test_his_stop_ends_the_pushs_follow_ups_of_that_short_too(monkeypatch, ours, pushing):
    _short("SHH", "p hit", 0, now=H(-9)); _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW)
    assert PU.order_due(NOW)["video_key"] == "SHH"
    BRK._answer({}, "BREAKOUT NO SHH"); assert _followed("SHH", 24 * 10) == []
