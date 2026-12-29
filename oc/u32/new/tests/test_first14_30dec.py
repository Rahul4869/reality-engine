"""Red/green verification tests for the 9 faults found by living the first 14 days
(30 Dec 2026 14:30 UTC to 13 Jan 2027) on commit f9510c53475d1d4881d1e4de9391ac73dd252c9b.
Offline, WI_FAKE=1.
"""
import datetime as dt
import json
import os
import types

import pytest

from whatifs import (
    builds as BLD,
    clickrules as CK,
    comicfilm as CF,
    comicwrite as CW,
    core,
    notify as NT,
    paintbuy as PB,
    publicdoor as DOOR,
    publish as PUB,
    scenecut as SC,
    sellers as SL,
    setfilm as SF,
    shorts2 as SH,
    steward as STW,
    voice as V,
)

UTC = dt.timezone.utc
RESUME = dt.datetime(2026, 12, 30, 14, 30, tzinfo=UTC)


def _switch_resume(setting):
    vals = {
        "COMIC_ON": "TRUE",
        "PAINTED_ON": "TRUE",
        "PICTURE_HALF_PRICE_ON": "TRUE",
        "SHORT_ANSWERS_ON": "TRUE",
        "FLEX_LOOKS_ON": "TRUE",
        "REPAIR_TAKE_BACK": "TRUE",
        "COMIC_WEEK_FIRST": "3",
        "COMIC_WEEK_THEN": "5",
        "COMIC_FILMS_MONTH": "20",
        "SCENE_SHORTS": "2",
        "FIRST_COMMENT_ON": "FALSE",
        "JOINED_ON": "FALSE",
        "LONG_ALONE": "",
        "POST_BY_HAND_ON": "TRUE",
        "PAUSED": "FALSE",
    }
    for k, v in vals.items():
        setting(k, v)


def _seed_idea(title="What If Gravity Paused?", wish="gravity stops for ten seconds"):
    core.store().append("Stories", [{
        "ts": core.iso(RESUME - dt.timedelta(days=14)),
        "id": "IDEA_F1",
        "kind": CF.IDEA,
        "short_id": "",
        "json": json.dumps({
            "state": "waiting", "title": title, "wish": wish,
            "engine": "cascade", "palette": "warm", "opening": "in_action", "ending": "echo",
        }),
    }])


# ------------------------------------------------------------------ F1: painted film Rs 468 > Rs 450 stop -> silent ahead=True -> _write resets ahead=False
def test_f1_painted_film_ahead_is_not_dropped_by_write(setting, monkeypatch, tmp_path):
    _switch_resume(setting)
    _seed_idea()
    p = {"id": "SC20261230143000", "title": "What If Gravity Paused?", "step": "script", "jobs": 0, "rounds": 0, "ahead": True, "flags": {},
         "plan": {"title": "What If Gravity Paused?", "wish": "gravity stops"}}
    CF._keep(p, RESUME)
    seen_how = []

    def fake_half(paper, urgent=False, may_spend=True, wait_min=None):
        import contextlib
        seen_how.append(urgent)
        return contextlib.nullcontext()

    monkeypatch.setattr(CW, "half_price", fake_half)
    monkeypatch.setattr(CW, "half_on", lambda: True)
    monkeypatch.setattr(CW, "run", lambda *a, **k: (_ for _ in ()).throw(CW.Held("stop test")))
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(SF, "_clock", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_two_plots", lambda _p: (1, 1))
    with pytest.raises(CF.Held):
        CF._write(p, str(tmp_path), {}, now=RESUME)
    assert p["ahead"] is True and seen_how == [False], (p.get("ahead"), seen_how)


def test_f1b_too_dear_when_due_at_once_goes_on_at_half_price_without_losing_a_day_and_says_so_when_even_that_is_too_dear(setting, monkeypatch, tmp_path):
    _switch_resume(setting)
    p = {"id": "SC_F1B", "title": "Too Dear At Once", "step": "script", "jobs": 0, "rounds": 0, "flags": {}, "plan": {"title": "Too Dear At Once"}}
    said = []
    monkeypatch.setattr(CF, "current", lambda *a, **k: p)
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_had", lambda *a, **k: 0.0)
    monkeypatch.setattr(CF, "_away", lambda *a, **k: said.append(a[1]))
    monkeypatch.setattr(CF, "make", lambda *a, **k: (_ for _ in ()).throw(CF.Held("money: Rs 0 are spent, writing costs too much")))
    assert not CF._film(RESUME, False)["ok"]
    assert p["ahead"] is True and not p.get("after") and p["jobs"] == 0 and not said
    assert not CF._film(RESUME, False)["ok"]
    assert p["ahead"] is True and core.parse_iso(p["after"]) > RESUME + dt.timedelta(hours=20) and p["jobs"] == 0 and said == ["money_stop"]


# ------------------------------------------------------------------ F2: empty voice balance sends NO recharge card and NO _away
def test_f2_comicfilm_voice_balance_empty_sends_recharge_card(setting, monkeypatch, tmp_path):
    _switch_resume(setting)
    setting("ACCOUNT_FAULT_ON", "TRUE")
    from whatifs import storyvoice as SV
    p = {"id": "SC_F2", "title": "Voice Empty Film", "step": "voice", "jobs": 1, "rounds": 0, "flags": {}, "plan": {}}
    CF._keep(p, RESUME)
    lines = [{"say": "One short line spoken here.", "who": "hero", "place": "kitchen"}]
    monkeypatch.setattr(SF, "_clock", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(SV, "speak", lambda *a, **k: (_ for _ in ()).throw(V.NewVoiceOnce("402 insufficient balance on fal")))
    with pytest.raises(CF.Waits):
        CF.speak(p, lines, str(tmp_path), (), now=RESUME)
    cards = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("recharge|")]
    assert cards, "no recharge card was sent when voice seller returned 402 insufficient balance"


# ------------------------------------------------------------------ F3: sellers.buy() sends NO recharge card on Google/fal empty balance
def test_f3_sellers_buy_empty_balance_sends_recharge_card(setting, monkeypatch, tmp_path):
    _switch_resume(setting)
    setting("ACCOUNT_FAULT_ON", "TRUE")
    monkeypatch.setattr(SL, "FAKE", False)
    monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    monkeypatch.setattr(SL.SK, "call", lambda *a, **k: {"state": "failed", "why": "HTTP 402 insufficient credit balance", "model": "gemini-test"})
    with pytest.raises(RuntimeError):
        SL.buy("pic_google_wide2k", "a kitchen", "SC_F3", str(tmp_path / "sheet.png"))
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "recharge|google"]
    assert cards, "sellers.buy did not send recharge|google when seller returned 402 insufficient credit balance"


# ------------------------------------------------------------------ F5: POST_BY_HAND_ON=TRUE sends scene Short card on Day 0, bypassing post_wait (+1d/+3d)
def test_f5_hand_cards_respects_scenecut_post_wait(setting, monkeypatch):
    _switch_resume(setting)
    setting("SCENE_ON", "TRUE")
    lid = "SC_LONG_F5"
    sid = "SH_SCENE_F5"
    pub = RESUME
    core.store().append("Specials", [
        {"ts": core.iso(pub), "id": lid, "kind": CF.KIND, "format": CF.FORMAT, "title": "Long Film Five", "status": "POSTED", "yt_id": "ytlong55555"},
        {"ts": core.iso(pub), "id": sid, "kind": "short", "format": "story", "title": "Scene One Five", "status": SH.HAND_WAITS, "made": core.iso(pub),
         "file": "drive:f5", "sec": 40, "yt_id": "", "turns": f"story_scene_of={lid};story_scene=1"},
    ])
    monkeypatch.setattr(DOOR, "verdict", lambda _id: ("pass", {}))
    monkeypatch.setattr(PUB, "drive_rename", lambda *a, **k: True)
    from whatifs import shown as SHOWN
    monkeypatch.setattr(SHOWN, "public_hour", lambda row, now=None: pub)
    # 2 hours after long film went public: post_wait requires +1 day (24 h)
    assert SC.post_wait(core.store().rows("Specials")[1], pub + dt.timedelta(hours=2))
    assert SH.hand_cards(pub + dt.timedelta(hours=2)) == 0
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"special|{sid}"]
    # After 25 hours: card is sent
    assert SH.hand_cards(pub + dt.timedelta(hours=25)) == 1


# ------------------------------------------------------------------ F6: comicfilm._went ignores False/None from yt_thumbnail and yt_captions
def test_f6_comicfilm_went_reports_failed_thumbnail_and_captions(setting, monkeypatch, tmp_path):
    _switch_resume(setting)
    fid = "SC_F6"
    row = {"id": fid, "kind": CF.KIND, "format": CF.FORMAT, "title": "Thumb Cap Film", "status": "NO_VERDICT", "cover": "drive:cov6", "ts": core.iso(RESUME)}
    core.store().append("Specials", [row])
    rec = {"lines": [{"say": "Hello world.", "who": "hero"}], "clock": {"words": [{"w": "Hello", "t0": 0.0, "t1": 0.5}, {"w": "world.", "t0": 0.5, "t1": 1.0}], "lines": [{"first": 0, "last": 1, "who": "hero"}]}}
    (tmp_path / "comic.json").write_text(json.dumps(rec), encoding="utf-8")
    cov = tmp_path / "cover.jpg"; cov.write_bytes(b"jpg")
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda vid, path: False)
    monkeypatch.setattr(PUB, "yt_captions", lambda vid, srt: False)
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: str(cov))
    monkeypatch.setattr(SF, "_back", lambda *a, **k: {"rec": {}})
    monkeypatch.setattr(SF, "clean", lambda *a, **k: None)
    monkeypatch.setattr(CK, "on", lambda: False)
    CF._went(row, {"yt_id": "ytf6", "status": "POSTED"}, str(tmp_path), True, str(cov))
    sp = next(r for r in core.store().rows("Specials") if r.get("id") == fid)
    checks = str(sp.get("checks") or "").lower()
    assert "cover" in checks or "thumbnail" in checks, sp
    assert "caption" in checks, sp
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == fid]
    assert cards, "no card sent when both thumbnail and captions failed to upload"


# ------------------------------------------------------------------ F7: Claude credit empty on Jan 11 -> CW.Away -> Waits("writing waits:") has no after -> 2h dispatch loop
def test_f7_comicfilm_claude_balance_empty_rests_24h_not_2h(setting, monkeypatch):
    _switch_resume(setting)
    setting("ACCOUNT_FAULT_ON", "TRUE")
    jan11 = dt.datetime(2027, 1, 11, 10, 0, tzinfo=UTC)
    p = {"id": "SC_F7", "title": "Credit Ended Film", "step": "script", "jobs": 0, "rounds": 0, "flags": {}, "plan": {}}
    CF._keep(p, jan11)
    monkeypatch.setattr(CF, "current", lambda: p)
    monkeypatch.setattr(CF, "rest_inr", lambda _p, _a: 100.0)
    monkeypatch.setattr(CF, "make", lambda *a, **k: (_ for _ in ()).throw(CF.Waits("writing waits: Anthropic HTTP 400 credit balance is too low")))
    from whatifs import governor as G
    monkeypatch.setattr(G, "film_holds", lambda *a, **k: True)
    monkeypatch.setattr(G, "film_over", lambda: None)
    CF._film(jan11, private=False)
    after = core.parse_iso(p.get("after"))
    assert after is not None and (after - jan11).total_seconds() >= 23 * 3600, p.get("after")


# ------------------------------------------------------------------ F8: comicfilm.due() returns "" silently on youtube_refuses() with no card
def test_f8_setfilm_start_tells_owner_when_youtube_refuses_comic_film(setting, monkeypatch):
    _switch_resume(setting)
    setting("SCENE_ON", "TRUE")
    _seed_idea()
    monkeypatch.setattr(DOOR, "youtube_refuses", lambda: "uploadLimitExceeded")
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: False)
    assert CF.due(RESUME) == ""
    assert SF.start(RESUME) is False
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == DOOR.YOUTUBE_KEY]
    assert len(cards) == 1, f"expected youtube_refuses card when comic film is blocked, got {cards}"


# ------------------------------------------------------------------ F9: clickrules.chapters_fix leaves short chapters after index 1
def test_f9_chapters_fix_removes_short_chapters_anywhere():
    ch = [[0.0, "Open"], [30.0, "First turn"], [65.0, "Too short"], [70.0, "Next act"], [120.0, "End"]]
    fixed = CK.chapters_fix(ch)
    gaps = [b[0] - a[0] for a, b in zip(fixed, fixed[1:])]
    assert all(g >= 10.0 for g in gaps), (fixed, gaps)
