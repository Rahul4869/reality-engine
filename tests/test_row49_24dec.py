"""Row 49 (24 Dec 2026): a Reel's plays on Instagram are read beside the Short's views on YouTube; a hit on either starts the seven days of follow-ups."""
import datetime as dt, json
import pytest
from whatifs import breakout as BR, core, notify as NT, publish as PUB

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
def ago(h): return core.iso(NOW - dt.timedelta(hours=h))
def orders(): return [q["video_key"] for q in core.store().rows("Breakout_Queue")]
def cell(sid): return json.loads(next(r["plays"] for r in core.store().rows("Release_Sheet") if r["id"] == sid and r["platform"] == "instagram") or "{}")

@pytest.fixture
def reel(setting, monkeypatch):
    sent, got, asked = [], {}, []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a) or {}); setting("JUDGE_FROM", ago(2000)); setting("SCENE_FELT_OK", "TRUE")
    monkeypatch.setattr(BR, "_views", lambda ids: {}); monkeypatch.setattr(PUB, "ig_plays", lambda mid: asked.append(mid) or got.get(mid, (None, "not counted yet")))
    def one(sid, hours, plays, ladder=True):
        st = core.store(); st.append("Specials", [{"ts": ago(hours), "id": sid, "kind": "short", "status": "POSTED", "made": ago(hours), "yt_id": "yt" + sid, "ig": "ig" + sid, "title": sid, "premise": sid}])
        if ladder: st.append("Ladder", [{"id": sid, "yt_id": "yt" + sid, "title": sid, "state": "PUBLIC"}])
        st.append("Release_Sheet", [{"ts": ago(hours), "id": sid, "platform": "instagram", "kind": "short", "native_id": "ig" + sid}, {"ts": ago(hours), "id": sid, "platform": "facebook", "kind": "short", "native_id": "fb" + sid}])
        got["ig" + sid] = plays if isinstance(plays, tuple) else (plays, "")
    one.sent, one.asked, one.got = sent, asked, got; return one

def test_25000_plays_on_instagram_order_the_follow_up_and_19999_do_not(reel):
    reel("SH1", 30, 25000); reel("SH2", 30, 19999); BR.monitor(NOW); assert orders() == ["SH1"] and "on Instagram" in reel.sent[0][1]
    BR.monitor(NOW + dt.timedelta(hours=1)); assert orders() == ["SH1"]

def test_the_plays_at_24_and_48_hours_are_kept_and_an_old_reel_is_asked_once_a_day(reel):
    reel("SH1", 30, 700); reel("SH2", 60, 900); reel("SH3", 200, 1100); reel("SH4", 24 * 31, 5); BR.monitor(NOW)
    assert cell("SH1")["24"] == 700 and "48" not in cell("SH1") and cell("SH2")["48"] == 900 and "24" not in cell("SH2") and cell("SH3")["now"] == 1100 and reel.asked == ["igSH1", "igSH2", "igSH3"]      # a mark that was missed stays empty; past 30 days nothing is asked
    reel.got["igSH1"] = (800, ""); BR.monitor(NOW + dt.timedelta(hours=2)); assert reel.asked[3:] == ["igSH1", "igSH2"] and cell("SH1")["24"] == 700 and cell("SH1")["now"] == 800
    BR.monitor(NOW + dt.timedelta(hours=25)); assert "igSH3" in reel.asked[5:] and cell("SH1")["48"] == 800

def test_a_key_without_the_right_says_so_once_a_day_and_stops_nothing(reel):
    reel("SH1", 30, (None, "(#10) the key has no right to read insights")); BR.monitor(NOW); BR.monitor(NOW + dt.timedelta(hours=2)); assert "no right" in cell("SH1")["why"] and orders() == [] and reel.asked == ["igSH1"]
    reel.got["igSH1"] = (30000, ""); BR.monitor(NOW + dt.timedelta(hours=26)); assert orders() == ["SH1"] and "why" not in cell("SH1")

def test_a_reel_that_is_no_short_of_the_ladder_orders_nothing(reel): reel("E9#r1", 30, 90000, ladder=False); BR.monitor(NOW); assert orders() == []

def test_what_instagram_answers_is_read_as_a_number_or_a_reason(monkeypatch):
    import requests
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "MH", lambda: {}); said = {}
    monkeypatch.setattr(requests, "get", lambda url, **k: said.update(url=url, **k) or type("R", (), {"json": lambda s: said["out"]})())
    said["out"] = {"data": [{"name": "views", "values": [{"value": 1234}]}]}; assert PUB.ig_plays("77") == (1234, "") and said["url"].endswith("/77/insights") and said["params"] == {"metric": "views"}
    said["out"] = {"data": []}; assert PUB.ig_plays("77") == (None, "not counted yet")
    said["out"] = {"error": {"code": 10, "message": "no permission"}}; n, why = PUB.ig_plays("77"); assert n is None and "no permission" in why and "10" in why
    monkeypatch.setattr(requests, "get", lambda *a, **k: 1 / 0); assert PUB.ig_plays("77")[0] is None
