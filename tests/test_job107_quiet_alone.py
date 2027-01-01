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


# ------------------------------------------------------------------ 1: THE FLOOD: away three days = one plain message a day; alarms keep their road
def _ask(aid, created, kind="replan", status="OPEN", **k):
    return {"id": aid, "created": core.iso(created), "tier": "week", "kind": kind, "episode_id": "", "text": "Pick one. More words.", "buttons": json.dumps([["A", "A"], ["B", "B"]]),
            "default_action": "A", "expires_at": "", "status": status, "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": f"{kind}|{aid}", "urgent": "", **k} if "channel" not in k else \
        dict(_ask(aid, created, kind, status, **{x: y for x, y in k.items() if x != "channel"}), channel=k["channel"])


def test_three_days_without_an_answer_hold_every_card_but_the_alarms(monkeypatch):
    from whatifs import notify as NT, publish as PUB
    mails = []
    monkeypatch.setattr(PUB, "email", lambda subject, body, *a, **k: mails.append(subject) or True)
    monkeypatch.setattr(NT, "now_utc", lambda: NOW); monkeypatch.setattr(core, "now_utc", lambda: NOW); monkeypatch.setattr(NT, "in_quiet_hours", lambda *a, **k: False)
    core.store().append("Owner_Actions", [_ask("OLD1", NOW - dt.timedelta(days=4))])
    assert NT.away(NOW)
    aid = NT.send("replan", "Another question.", buttons=(("Yes", "Y"), ("No", "N")), tier="now")
    row, = [r for r in core.store().rows("Owner_Actions") if r["id"] == aid]
    assert row["status"] == "OPEN" and row["channel"] == NT.AWAY_ROAD and mails == []                                 # written, its default runs; no mail, no push
    NT.send("pipeline_stop", "A part stands still.", tier="now")                                                      # an alarm keeps its road
    assert [r["channel"] for r in core.store().rows("Owner_Actions") if r["kind"] == "pipeline_stop"] != [NT.AWAY_ROAD] and len(mails) == 1


def test_one_plain_message_a_day_and_the_first_answer_brings_the_old_way_back(monkeypatch, setting):
    import time_machine
    from whatifs import digests as DG, notify as NT, publish as PUB, wa as WA
    mails = []
    monkeypatch.setattr(PUB, "email", lambda subject, body, *a, **k: mails.append((subject, body)) or True); monkeypatch.setattr(WA, "push", lambda *a, **k: "")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda *a, **k: False); setting("NEEDS_HOUR_IST", "0"); setting("NEEDS_SENT", "")
    core.store().append("Owner_Actions", [_ask("OLD1", NOW - dt.timedelta(days=4)), _ask("H1", NOW - dt.timedelta(hours=5), kind="short_posted", channel=NT.AWAY_ROAD, buttons="[]")])
    monkeypatch.setattr(NT, "group", lambda kind: "posted" if kind == "short_posted" else "needs")
    with time_machine.travel(NOW, tick=False):
        assert DG.needs_tick(NOW) is False and mails == []                                                              # no second message: "N decisions need you" waits
        DG._send_new("daily", NOW)
    (subject, body), = mails
    assert "one message of the day" in body and "Went up: Pick one." in body and "Waiting for you: 1 question" in body
    with time_machine.travel(NOW + dt.timedelta(minutes=30), tick=False): NT.answer("OLD1", "A")
    assert not NT.away(NOW + dt.timedelta(hours=1)) and NT.away_text(NOW + dt.timedelta(hours=1)) == ""                  # his first answer: the old way back


def test_three_days_without_an_answer_end_the_24_hours_of_post_by_hand(monkeypatch, setting):
    from whatifs import notify as NT, publicdoor as DOOR, shorts2 as SH
    setting("POST_BY_HAND_ON", "TRUE"); setting("POST_BY_HAND_H", "24"); setting("PAUSED", "FALSE")      # only while a person is asked at all (handback.asked)
    film = {"id": "SH9", "status": SH.HAND_WAITS, "made": core.iso(NOW - dt.timedelta(hours=3))}
    monkeypatch.setattr(SH, "_rows", lambda: [film]); monkeypatch.setattr(SH, "on_way", lambda rows, now: []); monkeypatch.setattr(SH, "_past", lambda r, now: False)
    monkeypatch.setattr(DOOR, "verdict", lambda sid: ("pass", "")); monkeypatch.setattr(SH, "nobody_row", lambda most=2: 0)
    core.store().append("Owner_Actions", [dict(_ask("C9", NOW - dt.timedelta(hours=2)), dedupe_key="special|SH9")])
    from whatifs import release as REL
    monkeypatch.setattr(REL, "_near", lambda sid, now: False); monkeypatch.setattr(REL, "_same_day", lambda sid, now: False)
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: False)
    assert SH._too_late({"SH9"}, NOW) is None                                                                          # he answers: the 24 hours hold
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: True)
    assert SH._too_late({"SH9"}, NOW) == film                                                                          # away: it goes up at its own hour, without the 24 hours
    monkeypatch.setattr(REL, "_near", lambda sid, now: True)
    assert SH._too_late({"SH9"}, NOW) is None                                                                          # never beside another film of ours


def test_what_waits_for_a_refused_platform_is_kept_until_it_answers_again(monkeypatch):
    from whatifs import meta_keys as MK, release as REL
    MK.mark_dead(MK.PAGE, platform="instagram")
    for n, sid in enumerate(("SA", "SB", "SC")):
        core.store().append("Specials", [{"id": sid, "kind": "short", "made": core.iso(NOW - dt.timedelta(hours=10 - n))}])
        for p in ("instagram", "facebook"): REL._wait_for_meta(sid, p, None, NOW)
    REL._trim_meta_backlog(NOW)
    states = {(r["id"], r["platform"]): r["state"] for r in REL.records()}
    assert all(states[(s, "instagram")] == REL.RETRY for s in ("SA", "SB", "SC"))                                         # Instagram still refuses: all three wait for it
    assert states[("SA", "facebook")] == REL.SKIPPED and states[("SC", "facebook")] == REL.RETRY                              # Facebook answers: only its two newest go, nothing twice

def test_what_a_film_has_paid_ahead_is_not_counted_twice_either():
    """Joined 1 Jan 2027: a doubled row made the part that is NOT held back any more too large (paintfilm.shots_ordered_inr)."""
    from whatifs import models as M, paintfilm as PF, paintplan as PP
    st = core.store(); st.append("Text_Batches", [{"ts": core.iso(), "key": f"{M.LATER}SCA|flow|1"}])
    row = {"ts": core.iso(), "episode_id": "SCA", "role": f"{PP.SHOTS_STEP}:1", "provider": "anthropic", "inr": 40.0, "basis": "measured", "cid": "c1"}
    st.append("Cost_Log", [row, dict(row), dict(row, cid="c2")]); assert PF.shots_ordered_inr("SCA") == 80.0
