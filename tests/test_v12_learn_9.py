"""v12 B8 step 9 - misses 310 and 215: the first hours and the stake. `breakout.monitor` stores a video's TRUE age in minutes and its public
views at every tick under 48 h (tab Snapshots); `learning.early` compares a video with the channel's earlier videos of the same kind at the same
age and writes ONE memo, never a verdict; the stake is a question of the docket, read from the Short's spoken first line, never a seat rule.
Point 3 (miss 284, the psyche family) waits for V4b's merge (DESIGN_B8 3.V step 9 (c))."""
import inspect, datetime as dt
import pytest
from whatifs import core, breakout as BRK
from whatifs.core import store, iso
from whatifs.org import learning as LRN, memos as MEM

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _snap(y, pub, age, views, kind="long"):
    store().append("Snapshots", [{"ts": iso(pub + dt.timedelta(minutes=age)), "yt_id": y, "video_key": f"K{y}", "kind": kind, "age_min": age, "views": views}])


def _channel(earlier, start=NOW - 10 * DAY, views=100):
    for k in range(earlier): _snap(f"e{k}", start + k * DAY, 60 + k, views)
    _snap("now1", NOW - dt.timedelta(minutes=60), 60, 1000)


def _early_memos(): return [m for m in MEM.rows(store()) if (m.get("links") or {}).get("key") == "perf|now1|early"]


def test_a_snapshot_stores_the_true_age(monkeypatch):
    core.set_setting("BREAKOUT_MONITOR_ON", "TRUE")
    store().append("Episodes", [{"episode_id": "E1", "yt_id": "y1", "slot_et": iso(NOW - dt.timedelta(minutes=90))}])
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: 500 for y in ids})
    BRK.monitor(NOW)
    rows = [r for r in store().rows("Snapshots") if r["yt_id"] == "y1"]
    assert len(rows) == 1 and int(rows[0]["age_min"]) == 90 and int(rows[0]["views"]) == 500 and rows[0]["ts"] == iso(NOW)


def test_an_early_memo_needs_five_earlier_videos():
    _channel(4)
    assert LRN.early(now=NOW) == 0 and _early_memos() == []
    _snap("e9", NOW - 2 * DAY, 62, 100)
    assert LRN.early(now=NOW) == 1 and len(_early_memos()) == 1


def test_an_early_memo_is_written_once_and_is_no_verdict():
    _channel(5)
    assert LRN.early(now=NOW) == 1 and LRN.early(now=NOW + DAY) == 0
    (m,) = _early_memos()
    assert m["body"]["window"] == "breakout" and m["body"]["metrics"]["metric"] == "public views"
    assert set(m["to_depts"]) <= {"D1", "D9", "D14"} and store().rows("Docket") == []


def test_snapshots_before_16_nov_are_not_compared():
    _channel(5, start=dt.datetime(2026, 11, 1, 9, 0, tzinfo=dt.timezone.utc))
    assert LRN.early(now=NOW) == 0 and _early_memos() == []


def test_the_stake_question_has_a_case_and_no_seat_rule():
    LRN.file_seed(now=NOW)
    c = next(r for r in store().rows("Docket") if r["ref"] == "Q-STAKE")
    assert c["kind"] == "question" and c["reading"] == "stake" and int(c["min_n"]) == 8 and c["due"] == iso(NOW + 45 * DAY)
    store().append("Ladder", [{"id": "L1", "hook_line": "Would you notice if the moon went out?", "engaged": 8, "views": 10},
                              {"id": "L2", "hook_line": "What if you could never sleep again?", "engaged": 6, "views": 10},
                              {"id": "L3", "hook_line": "The moon went out at noon.", "engaged": 4, "views": 10},
                              {"id": "L4", "hook_line": "Gravity stopped for one hour.", "engaged": 2, "views": 10},
                              {"id": "L5", "hook_line": "", "engaged": 9, "views": 10},
                              {"id": "L6", "hook_line": "Would you run?", "engaged": 1, "views": 0}])
    r = LRN.READINGS["stake"](c, store(), NOW)
    assert r["n"] == 2 and r["value"] == pytest.approx(0.7) and r["base"] == pytest.approx(0.3)
    from whatifs.org import shortseat as SEAT
    assert "stake" not in inspect.getsource(SEAT)      # item 124: no rule from belief - the Short's seat asks for no stake


def test_a_video_youtube_gave_no_reading_for_gets_no_snapshot(monkeypatch):
    """RUL-MU2fix 12: no public reading is no snapshot (a false 0-view row would feed a false early memo)."""
    core.set_setting("BREAKOUT_MONITOR_ON", "TRUE")
    store().append("Episodes", [{"episode_id": "E1", "yt_id": "y1", "slot_et": iso(NOW - dt.timedelta(minutes=90))}])
    monkeypatch.setattr(BRK, "_views", lambda ids: {})
    BRK.monitor(NOW)
    assert [r for r in store().rows("Snapshots") if r["yt_id"] == "y1"] == []


def test_a_zero_base_is_no_breakout():
    """RUL-MU2fix 13: five earlier videos at 0 public views and a new one at 0 is no breakout memo."""
    for k in range(5): _snap(f"e{k}", NOW - 10 * DAY + k * DAY, 60 + k, 0)
    _snap("now1", NOW - dt.timedelta(minutes=60), 60, 0)
    assert LRN.early(now=NOW) == 0 and _early_memos() == []


def test_the_psyche_tag_is_a_family_of_the_library():
    """RUL-MU2fix 24 (RUL-B8 3): the lead drive of V4b's psyche tags (Video_Features.drives) is a family of the brain's library, with a real level."""
    import json
    from whatifs import brain as BR
    from whatifs.org import psyche as PSY
    d = next(iter(PSY.DRIVES))
    for k in range(4):
        store().append("Video_Features", [{"video_key": f"vk{k}", "yt_id": f"y{k}", "format": "short", "drives": json.dumps({"lead": d})}])
        store().append("Analytics", [{"episode_id": f"E{k}", "yt_id": f"y{k}", "views": 100, "engaged_views": 60, "avg_view_pct": 50}])
    res = BR.update_library(now=NOW, fmt="short")
    assert f"short:psyche:{d}" in res, res



def test_a_bad_drives_cell_is_no_psyche_family_and_the_video_is_still_counted():
    """CR-MU2fix (reader TG 7): drives that is not JSON -> psyche "" (no short:psyche:* level); the video stays in the other families."""
    from whatifs import brain as BR
    for k in range(4):
        store().append("Video_Features", [{"video_key": f"vk{k}", "yt_id": f"y{k}", "format": "short", "drives": "not json"}])
        store().append("Analytics", [{"episode_id": f"E{k}", "yt_id": f"y{k}", "views": 100, "engaged_views": 60, "avg_view_pct": 50}])
    obs = BR._obs("short")
    assert len(obs) == 4 and all(r["psyche"] == "" for r in obs)
    assert not [x for x in BR.update_library(now=NOW, fmt="short") if x.startswith("short:psyche:")]
