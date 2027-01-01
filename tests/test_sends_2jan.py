"""1 Jan 2027: strangers on Instagram and Facebook count: plays there, how often a Reel is sent on, one judgement, one follow-up inside the month; a film hardly shown gets its scenes sent again. Offline; the Reels are invented."""
import datetime as dt, json
import pytest
from whatifs import breakout as BR, comicidea as CI, core, governor as G, ladder as LAD, longcold as LC, notify as NT, publish as PUB, release as REL, scenecut as SC, telling as TL

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
def ago(h): return core.iso(NOW - dt.timedelta(hours=h))
def orders(): return [q["video_key"] for q in core.store().rows("Breakout_Queue")]
def cell(sid, p="instagram"): return json.loads(next(r["plays"] for r in core.store().rows("Release_Sheet") if r["id"] == sid and r["platform"] == p) or "{}")


@pytest.fixture
def reel(setting, monkeypatch):
    sent, ig, fb, sig = [], {}, {}, {}; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a) or {}); setting("JUDGE_FROM", ago(2000)); setting("SCENE_FELT_OK", "TRUE"); monkeypatch.setattr(BR, "_views", lambda ids: {})
    monkeypatch.setattr(PUB, "ig_signals", lambda mid: (dict(sig.get(mid) or {}, **({"views": ig[mid]} if mid in ig else {})), "" if mid in ig or mid in sig else "not counted yet"), raising=False)
    monkeypatch.setattr(PUB, "ig_plays", lambda mid: (ig[mid], "") if mid in ig else (None, "not counted yet"))
    monkeypatch.setattr(PUB, "fb_plays", lambda mid: fb.get(mid) if isinstance(fb.get(mid), tuple) else (fb[mid], "") if mid in fb else (None, "not counted yet"), raising=False)
    def one(sid, hours, plays=None, face=None, signals=None, at48=None, scene=True, hook=""):
        st = core.store(); turns = f"story_scene_of=SF{sid};story_scene=1" if scene else ""
        st.append("Specials", [{"ts": ago(hours), "id": sid, "kind": "short", "status": "POSTED", "made": ago(hours), "yt_id": "yt" + sid, "ig": "ig" + sid, "title": sid, "premise": sid, "turns": turns}])
        st.append("Ladder", [{"id": sid, "yt_id": "yt" + sid, "title": sid, "state": "PUBLIC", "hook": hook}])
        for p, n in (("instagram", "ig"), ("facebook", "fb")): st.append("Release_Sheet", [{"ts": ago(hours), "id": sid, "platform": p, "kind": "short", "native_id": n + sid, "plays": json.dumps({"48": at48, "now": at48, "at": ago(1)}) if at48 is not None and p == "instagram" else ""}])
        if plays is not None: ig["ig" + sid] = plays
        if face is not None: fb["fb" + sid] = face
        if signals: sig["ig" + sid] = signals
    one.sent, one.ig, one.fb, one.sig = sent, ig, fb, sig; return one


def three(reel):      # our middle Reel has 400 plays
    for n, v in (("SA", 300), ("SB", 400), ("SC", 500)): reel(n, 300, at48=v)


# ------------------------------------------------------------------ our own middle, one judgement
def test_five_times_our_middle_with_the_floor_orders_one_follow_up_and_less_does_not(reel):
    three(reel); reel("SH1", 50, 2500); reel("SH2", 50, 1200); reel("SH3", 50, 1999); BR.monitor(NOW); BR.monitor(NOW + dt.timedelta(hours=1))
    assert orders() == ["SH1"] and "on Instagram" in reel.sent[0][1] and "6." in reel.sent[0][1]


def test_our_middle_needs_three_reels_and_the_floor_can_be_shut(reel, setting):
    reel("SA", 300, at48=300); reel("SB", 300, at48=400); reel("SH1", 50, 2500); BR.monitor(NOW); assert orders() == []
    reel("SC", 300, at48=500); setting("REEL_HIT_FLOOR", "0"); BR.monitor(NOW); assert orders() == []


def test_a_middle_of_long_ago_says_nothing(reel):
    for n in ("SA", "SB", "SC"): reel(n, 61 * 24, at48=400)
    reel("SH1", 50, 2500); BR.monitor(NOW); assert orders() == []


# ------------------------------------------------------------------ Facebook
def test_the_plays_on_facebook_stand_on_its_row_and_an_unread_one_is_not_known_not_0(reel):
    reel("SH1", 50, face=700); reel("SH2", 50, face=(None, "Facebook refused it (code 200): no right")); BR.monitor(NOW)
    assert cell("SH1", "facebook")["48"] == 700 and "why" in cell("SH2", "facebook") and "now" not in cell("SH2", "facebook") and "48" not in cell("SH2", "facebook")


def test_a_hit_on_both_platforms_orders_once(reel): reel("SH1", 50, 25000, 30000); BR.monitor(NOW); assert orders() == ["SH1"]
def test_a_hit_on_facebook_alone_orders_one(reel): reel("SH1", 50, 100, 30000); BR.monitor(NOW); assert orders() == ["SH1"] and "on Facebook" in reel.sent[0][1]


# ------------------------------------------------------------------ sent on
@pytest.mark.parametrize("reach,shares,reposts,hot", [(600, 5, 2, 1), (600, 4, 0, 0), (40, 5, 0, 0), (5000, 20, 10, 0), (600, None, None, 0)])
def test_a_reel_people_send_on_is_a_hit_at_few_plays(reel, reach, shares, reposts, hot):
    reel("SH1", 50, 700, signals={k: v for k, v in (("reach", reach), ("shares", shares), ("reposts", reposts)) if v is not None}); BR.monitor(NOW); BR.monitor(NOW + dt.timedelta(hours=1)); assert orders() == ["SH1"] * hot
    assert cell("SH1")["sig"]["reach"] == reach and (not hot or "600 people reached and 7 of them sent it on" in reel.sent[0][1] and "no history" not in reel.sent[0][1])


def test_the_switch_and_an_empty_answer_change_nothing(reel, setting):
    setting("SEND_HOT_ON", "FALSE"); reel("SH1", 50, 700, signals={"reach": 600, "shares": 9}); reel("SH2", 50); BR.monitor(NOW); assert orders() == [] and cell("SH2") == {}


# ------------------------------------------------------------------ inside the month, never on top
def test_no_order_in_a_pause_past_the_money_in_a_full_month_or_for_a_short_that_would_come_on_top(reel, setting, monkeypatch):
    three(reel); reel("SH1", 50, 2500); reel("SH2", 50, 2600, scene=False)
    setting("PAUSED", "TRUE"); BR.reels(NOW); assert orders() == []
    setting("PAUSED", "FALSE"); monkeypatch.setattr(G, "own_spend_inr", lambda now=None: G.cap_inr()); BR.reels(NOW); assert orders() == []
    monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 0.0); setting("SCENE_SHORTS_MONTH", "0"); BR.reels(NOW); assert orders() == []
    setting("SCENE_SHORTS_MONTH", "20"); BR.reels(NOW); assert orders() == ["SH1"]
    assert core.store().rows("Cost_Log") == []


# ------------------------------------------------------------------ Meta's answers
def test_what_meta_answers_is_read_and_one_refused_metric_does_not_lose_the_others(monkeypatch):
    import requests
    asked = []; monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "MH", lambda: {})
    class R:
        def __init__(s, d): s.d = d
        def json(s): return s.d
    row = lambda k, v: {"name": k, "values": [{"value": v}]}
    def get(url, params=None, **k):
        asked.append((url.split("/")[-1], params["metric"])); names = params["metric"].split(",")
        if "reels_skip_rate" in names: return R({"error": {"code": 100, "message": "metric not there"}})
        return R({"data": [row(n, 7) for n in names if n != "reposts"]})
    monkeypatch.setattr(requests, "get", get); got, why = PUB.ig_signals("77"); assert got["views"] == 7 and got["shares"] == 7 and "reposts" not in got and why == "" and len(asked) == 2
    assert PUB.fb_plays("88") == (7, "") and asked[-1] == ("video_insights", "fb_reels_total_plays")
    monkeypatch.setattr(requests, "get", lambda *a, **k: asked.append(0) or R({"error": {"code": 10, "message": "no permission"}})); n = len(asked); got, why = PUB.ig_signals("77"); assert got == {} and "no permission" in why and len(asked) == n + 1
    assert PUB.fb_plays("88")[0] is None
    monkeypatch.setattr(requests, "get", lambda *a, **k: R({"data": []})); assert PUB.fb_plays("88") == (None, "not counted yet") and PUB.ig_signals("77") == ({}, "not counted yet")


# ------------------------------------------------------------------ a Reel a person posted
def test_a_reel_posted_by_hand_gives_a_wish_and_one_mail_and_no_order(reel, setting, monkeypatch):
    setting("META_ON", "TRUE"); reel("SH1", 50, 10); new = [{"id": "igSH1", "ts": ago(50), "caption": "ours"}, {"id": "900", "ts": ago(70), "caption": "To hold the tide back with one hand. #sea @someone https://x.example"}, {"id": "901", "ts": ago(70), "caption": "x"}]
    monkeypatch.setattr(PUB, "ig_newest", lambda n=10: new, raising=False); reel.ig["900"] = 700; reel.sig["900"] = {"reach": 600, "shares": 7}; reel.ig["901"] = 40
    BR.monitor(NOW); BR.monitor(NOW + dt.timedelta(hours=1)); BR.monitor(NOW + dt.timedelta(days=1))
    wishes = [d for _r, d in CI.newest(CI.WISH)]; assert [w["wish"] for w in wishes] == ["To hold the tide back with one hand."] and orders() == [] and len([a for a in reel.sent if "posted by hand" in a[1]]) == 1
    assert CI.round_wishes([{"wish": "to be seen by nobody at all", "hit": "abc"}] * 1 + wishes, NOW)[0]["own_reel"]


# ------------------------------------------------------------------ best and worst, for who makes the idea and the first seconds
def test_the_best_and_the_worst_reel_stand_in_one_line_with_hook_film_and_platform(reel, monkeypatch):
    for n, v in (("SA", 300), ("SB", 400)): reel(n, 50, v, hook=f"hook {n}")
    assert BR.reels_line() == ""; reel("SH1", 50, 2500, hook="She pulls the moon down"); SC._keep("SFSH1", {"made": [{"ep": "SH1", "about": {"kind": "power"}}]}, NOW)
    monkeypatch.setattr(BR, "now_utc", lambda: NOW); BR.reels(NOW); line = BR.reels_line()
    assert cell("SH1")["hook"] == "She pulls the moon down" and cell("SH1")["film"] == "power"
    assert "began 'She pulls the moon down', from a film of the kind power (2,500 plays on Instagram)" in line and "began 'hook SA' (300 plays on Instagram)" in line and line in CI._ends() and line in TL._our_ends("") and TL._reels_said() == line


# ------------------------------------------------------------------ the first door: one film is enough
def cold(monkeypatch, imp=60):
    from whatifs import lifetime as LIFE
    pub = NOW - dt.timedelta(days=6); st = core.store()
    st.append("Specials", [{"ts": core.iso(pub), "id": "SF1", "kind": "setfilm", "status": "POSTED", "yt_id": "ytSF1", "title": "What If You Could Hold The Tide", "format": "comic"}])
    st.append(LIFE.TAB, [{"yt_id": "ytSF1", "video_key": "SF1", "kind": "long", "published": core.iso(pub), "marks": json.dumps({"3": [3.0, 9]}), "days": "[]", "covered": 3}])
    st.append("Reach", [{"date": (pub + dt.timedelta(days=d)).strftime("%Y-%m-%d"), "video_id": "ytSF1", "impressions": imp // 4, "ctr": 0.05} for d in range(4)])
    st.append("Specials", [{"ts": core.iso(pub), "id": "SH1", "kind": "short", "status": "POSTED", "made": core.iso(pub), "yt_id": "ytSH1", "title": "a scene", "turns": "story_scene_of=SF1;story_scene=1"}])
    for p, s, n in (("youtube", "DONE", "ytSH1"), ("instagram", "OFF", ""), ("facebook", "FAILED", "")): st.append("Release_Sheet", [{"ts": core.iso(pub), "id": "SH1", "platform": p, "kind": "short", "native_id": n, "state": s, "checked": core.iso(pub)}])
    swaps = []; monkeypatch.setattr(PUB, "yt_set_title", lambda *a, **k: swaps.append(a) or True); monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: swaps.append(a) or True); return swaps
def states(): return {r["platform"]: r["state"] for r in core.store().rows("Release_Sheet") if r["id"] == "SH1"}


def test_one_film_hardly_shown_has_its_scenes_sent_again_once_and_its_title_is_not_touched_here(setting, monkeypatch):
    setting("LONG_COLD_ON", "TRUE"); setting("JUDGE_FROM", ago(2000)); setting("META_ON", "TRUE"); swaps = cold(monkeypatch); setting("PAUSED", "TRUE"); LC.read(NOW); assert states()["instagram"] == "OFF"
    setting("PAUSED", "FALSE"); LC.read(NOW); assert states() == {"youtube": "DONE", "instagram": "RETRY", "facebook": "RETRY"} and "scenes:SF1" in LC.state()["fired"]
    for p in ("instagram", "facebook"): core.store().update_where("Release_Sheet", {"id": "SH1", "platform": p}, {"state": "FAILED"})
    LC.read(NOW + dt.timedelta(days=1)); assert states()["instagram"] == "FAILED" and swaps == [] and LC.state()["change"] == ""      # never a second time; one film sets no change in force


@pytest.mark.parametrize("meta,imp", [("FALSE", 60), ("TRUE", 800)])
def test_a_platform_that_is_not_connected_or_a_film_that_was_shown_moves_nothing(setting, monkeypatch, meta, imp):
    setting("LONG_COLD_ON", "TRUE"); setting("JUDGE_FROM", ago(2000)); setting("META_ON", meta); cold(monkeypatch, imp); LC.read(NOW); assert states()["instagram"] == "OFF" and "scenes:SF1" not in LC.state()["fired"]
