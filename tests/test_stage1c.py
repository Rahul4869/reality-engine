"""DUET JOB 38 - STAGE 1C (20 Dec 2026): five gaps found on 20 Dec. Each item's tests are RED on the code before its commit and GREEN after.
Fake mode only (WI_FAKE=1): no key, no network, nothing bought."""
import datetime as dt
from whatifs import core, ypp

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)


# ---------------- 1 (G1): Shorts views read in any case. Google's dimension docs list creatorContentType's value as SHORTS; rows typed either way
# count their views as Shorts views and leave their minutes out of the long-form hours.
def _reply(kind):
    def q(start, end, metrics, dims="creatorContentType"):
        if "Minutes" in metrics: return {"rows": [["videoOnDemand", 600.0, 3, 1], [kind, 6000.0, 2, 0]]}
        return {"rows": [[kind, 900], ["videoOnDemand", 40]]}
    return q


def test_1_shorts_rows_in_upper_case_count_as_shorts(monkeypatch):
    monkeypatch.setattr(ypp, "_query", _reply("SHORTS"))
    p = ypp.progress(NOW)
    assert p["shorts_views_90d"] == 900 and p["hours"] == 10.0 and p["subs"] == 4, p      # 600 long-form minutes = 10 h; the 6000 Shorts minutes stay out


def test_1_shorts_rows_in_lower_case_still_count_as_shorts(monkeypatch):
    monkeypatch.setattr(ypp, "_query", _reply("shorts"))
    p = ypp.progress(NOW)
    assert p["shorts_views_90d"] == 900 and p["hours"] == 10.0 and p["subs"] == 4, p


# ---------------- 2 (G2): no winner before its numbers exist. A Short over the public-views line waits for YouTube Analytics (48 to 72 hours late)
# and is read again on each run up to 72 hours; it is followed only when its average percentage viewed meets WINNER_APV_MIN and its Analytics
# engagedViews (loops and replays left out) clear the winner line - never on public viewCount alone.
def _winner_setup(monkeypatch, setting, ret, engaged):
    from tests.test_v12_ladder import _quiet, _short, _monitored, NOW as LNOW
    from whatifs import publish as PUB
    for k in ("WINNER_FLOOR_VIEWS", "WINNER_ENGAGED_MIN", "WINNER_APV_MIN", "WINNER_APV_MIN_C"): setting(k, core.DEFAULTS[k][0])
    _quiet(monkeypatch)
    for i in range(3): _short(f"SHO{i}", f"po{i}", 9, now=LNOW, v24=100 * (i + 1), v48=300 * (i + 1))      # the usual at 24 hours: 200 public views
    _short("SHW", "pSHW", 0, now=LNOW - dt.timedelta(hours=25))
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: ret.get(vid, (None, None)))
    monkeypatch.setattr(PUB, "yt_engaged", lambda vid, s: engaged.get(vid), raising=False)
    _monitored(monkeypatch, {"yt_SHW": 5000})
    return LNOW


def _orders():
    return [q["video_key"] for q in core.store().rows("Breakout_Queue")]


def _mon(y):
    return next(r for r in core.store().rows("Monitor48") if r["yt_id"] == y)


def test_2_no_apv_yet_means_no_follow_up_and_a_waiting_state_then_one_order_once_analytics_reads_it(monkeypatch, setting):
    from whatifs import breakout as BK, ladder as LAD
    ret, engaged = {}, {}
    now = _winner_setup(monkeypatch, setting, ret, engaged)
    assert BK.monitor(now) == [] and _orders() == []                                       # 5,000 public views, 25 times the usual - but no APV yet
    assert "waiting for Analytics" in LAD.row("SHW")["note"] and _mon("yt_SHW")["wait"] == "v24", (LAD.row("SHW")["note"], _mon("yt_SHW"))
    assert BK.monitor(now + dt.timedelta(hours=2)) == [] and _orders() == []                # still unread two hours later: still waiting, nothing paid
    ret["yt_SHW"] = (0.8, 80.0); engaged["yt_SHW"] = 4000                                    # Analytics has read it: APV 80 >= 70, 4,000 engaged views
    found = BK.monitor(now + dt.timedelta(hours=4))
    assert [f["key"] for f in found] == ["SHW"] and _orders() == ["SHW"] and _mon("yt_SHW")["wait"] == "", (found, _mon("yt_SHW"))
    assert BK.monitor(now + dt.timedelta(hours=6)) == [] and _orders() == ["SHW"]           # read once: never a second order


def test_2_high_public_views_with_low_engaged_views_order_nothing(monkeypatch, setting):
    from whatifs import breakout as BK, ladder as LAD
    now = _winner_setup(monkeypatch, setting, {"yt_SHW": (0.8, 80.0)}, {"yt_SHW": 300})      # the public count is loops and replays: 300 engaged views
    assert BK.monitor(now) == [] and _orders() == []
    assert "engaged views" in LAD.row("SHW")["note"] and _mon("yt_SHW")["wait"] == "", LAD.row("SHW")["note"]


def test_2_apv_under_the_bar_orders_nothing(monkeypatch, setting):
    from whatifs import breakout as BK
    now = _winner_setup(monkeypatch, setting, {"yt_SHW": (0.8, 65.0)}, {"yt_SHW": 4000})      # WINNER_APV_MIN is 70 (core.py)
    assert BK.monitor(now) == [] and _orders() == []


def test_2_analytics_still_unread_after_72_hours_ends_the_wait_with_no_follow_up(monkeypatch, setting):
    from whatifs import breakout as BK, ladder as LAD
    now = _winner_setup(monkeypatch, setting, {}, {})
    BK.monitor(now); BK.monitor(now + dt.timedelta(hours=25))                               # the 24-hour mark, then the 48-hour mark: both wait
    assert _mon("yt_SHW")["wait"] == "v48" and _orders() == []
    BK.monitor(now + dt.timedelta(hours=48))                                                # 73 hours after it went up
    assert _orders() == [] and _mon("yt_SHW")["wait"] == "" and "72 hours" in LAD.row("SHW")["note"], LAD.row("SHW")["note"]
