"""Job 107: alone for months without a flood of cards, and no door shut for good. Each point red on duet/job104-mends-b, green here. Offline, WI_FAKE=1."""
import datetime as dt, json

import pytest
from whatifs import core

NOW = dt.datetime(2027, 1, 10, 9, tzinfo=dt.timezone.utc)


# ------------------------------------------------------------------ 3: the judge's model is gone (404, no successor)
def _gone_world(monkeypatch, successor):
    from whatifs import governor as G, models as M
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "learn_paused", lambda: False); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False)
    monkeypatch.setattr(M, "_models", {"gem_pro": "old-pro", "gem_flash": "old-flash"})
    walked = []
    def refresh(role=None):
        walked.append(role)
        if successor: M._models = dict(M._models, **{role: f"new-{role}"})
    monkeypatch.setattr(M, "_refresh_models", refresh)
    def gemini(role, *a, **k):
        if str(M.model(role)).startswith("old-"): raise RuntimeError(f"404 models/{M.model(role)} is not found for API version v1beta")
        return '{"ok": true, "by": "%s"}' % M.model(role)
    monkeypatch.setattr(M, "_gemini", gemini)
    return M, walked


def test_a_look_whose_model_is_gone_asks_the_roles_next_model_once(monkeypatch):
    M, walked = _gone_world(monkeypatch, successor=True)
    assert M.ask_video("s", "p", "https://www.youtube.com/watch?v=x", role="gem_pro") == {"ok": True, "by": "new-gem_pro"} and walked == ["gem_pro"]
    walked.clear()
    assert M.ask_vision("s", "p", [("image/jpeg", "AA")], roles=("gem_flash",)) == {"ok": True, "by": "new-gem_flash"} and walked == ["gem_flash"]


def test_with_no_successor_the_look_walks_the_road_that_tells_him_once_and_passes_nothing(monkeypatch):
    M, walked = _gone_world(monkeypatch, successor=False)
    assert M.ask_video("s", "p", "https://www.youtube.com/watch?v=x", role="gem_pro") is None and walked == ["gem_pro"]      # no film passed unjudged
    walked.clear()
    assert M.ask_vision("s", "p", [("image/jpeg", "AA")], roles=("gem_flash", "gem_pro")) is None and walked == ["gem_flash", "gem_pro"]


def test_the_road_a_gone_model_walks_ends_in_one_card_the_same_day():
    from whatifs import drift as DR
    DR.gone("gem_pro", "old-pro", NOW); DR.gone("gem_pro", "old-pro", NOW + dt.timedelta(hours=3))
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("kind") in ("model_dead", "model_preview_only")]
    assert len(cards) == 1


# ------------------------------------------------------------------ 4: a cost row written twice counts once for every stop (one helper, core.cost_rows)
def test_a_row_written_twice_counts_once_in_every_stop_and_a_second_purchase_still_counts(monkeypatch):
    from whatifs import governor as G, push as PU, specials as SP
    mk = core.now_utc().strftime("%Y-%m"); ts = core.now_utc().isoformat()
    row = lambda ep, cid, inr, role="": {"ts": ts, "episode_id": ep, "item": "clip", "role": role, "provider": "fal", "inr": str(inr), "basis": "measured", "cid": cid}
    core.store().append("Cost_Log", [row("SP1", "c1", 100), row("SP1", "c1", 100), row("SP1", "c2", 40),                  # c1 written twice, c2 a second purchase
                                     row("PSH1", "p1", 70), row("PSH1", "p1", 70), row("X1", "b1", 30, "breakout_clip"), row("X1", "b1", 30, "breakout_clip")])
    assert SP.spent_this_month() == pytest.approx(140.0)                                                                    # a month's line
    assert PU.winner_spend() == pytest.approx(70.0)
    assert G.month_spend_of(["breakout"], mk) == pytest.approx(30.0)
    assert [r["inr"] for r in core.cost_rows(core.store().rows("Cost_Log")) if r["episode_id"] == "SP1"] == ["100", "40"]


# ------------------------------------------------------------------ 2: Meta, code 190 on ONE call
def test_a_190_on_instagram_stops_instagram_alone_and_facebook_goes_on(monkeypatch):
    from whatifs import meta_keys as MK, release as REL
    for name, v in {"connected": lambda p: "", "fit": lambda p, pr: [], "_ask_reel": lambda p, sid, rec, now: rec, "_file_out": lambda *a: "", "_waits": lambda rec: (None, None)}.items():
        monkeypatch.setattr(REL, name, v)
    monkeypatch.setattr(REL.REACH, "released", lambda *a, **k: None)
    sent = []
    def refused(*a): raise RuntimeError('Meta said {"error": {"message": "Error validating access token", "code": 190}}')
    def posted(row, *a): sent.append(row["id"]); return "fb1", core.iso(NOW), core.iso(NOW), {"reel": [REL.DONE if hasattr(REL, "DONE") else "done", "out"]}
    monkeypatch.setitem(REL._SEND, "instagram", refused); monkeypatch.setitem(REL._SEND, "facebook", posted)
    row = {"id": "SH1", "title": "t"}
    assert REL._one("instagram", row, "f.mp4", "d", "c.jpg", {}, "text", None, NOW) == REL.RETRY
    assert MK.dead(MK.PAGE, NOW, "instagram") and not MK.dead(MK.PAGE, NOW, "facebook") and not MK.dead(MK.PAGE, NOW)
    REL._one("facebook", row, "f.mp4", "d", "c.jpg", {}, "text", None, NOW)
    assert sent == ["SH1"]                                                                                                   # Facebook does not wait


def _page_key(monkeypatch, setting, answers):
    from whatifs import meta_keys as MK
    setting("IG_USER_ID", "17840000000000000"); setting("FB_PAGE_ID", "100000000000000")
    monkeypatch.setattr(MK, "env", lambda k, *a: "a-key" if k == MK.PAGE else "")
    asked = []
    class R:
        def __init__(self, ok, what): self.status_code = 200 if ok else 400; self._b = {"id": what} if ok else {"error": {"code": 190}}
        def json(self): return self._b
    def get(url, token):
        what = url.rsplit("/", 1)[1]; asked.append(what); return R(answers(what), what)
    monkeypatch.setattr(MK, "_get", get)
    return MK, asked


def test_the_test_asks_the_kind_of_call_that_failed_and_one_alarm_stands_while_it_fails(monkeypatch, setting):
    from whatifs import caretaker as CT, notify as NT
    ok = {"now": False}
    MK, asked = _page_key(monkeypatch, setting, lambda what: what == "me" or ok["now"])      # /me answers all along, Instagram's own account does not
    MK.mark_dead(MK.PAGE, platform="instagram")
    for d in range(3):      # three days of it
        day = NOW + dt.timedelta(days=d); row = MK.row_for(MK.PAGE)
        assert not MK.ask_again(MK.PAGE, row, day)
        MK.remind(MK.PAGE, MK.row_for(MK.PAGE), day)
    assert "me" not in asked and set(asked) == {"17840000000000000"}                                                     # never /me, never a post
    cards = [r for r in NT.open_rows() if r.get("kind") == MK.KIND]
    assert len(cards) == 1 and "Instagram" in cards[0]["text"]                                                              # ONE open alarm
    ok["now"] = True
    assert MK.ask_again(MK.PAGE, MK.row_for(MK.PAGE), NOW + dt.timedelta(days=4))
    assert not MK.dead(MK.PAGE, NOW + dt.timedelta(days=4), "instagram") and not [r for r in NT.open_rows() if r.get("kind") == MK.KIND]
