"""Red/green tests for the five last-dot findings (29 Dec 2026) on try/last86-29dec (69602b3a + Update 82)."""
from __future__ import annotations

import datetime as dt
import json
import re
import tempfile

import pytest

from whatifs import core


NOW = dt.datetime(2027, 1, 2, 14, 30, tzinfo=dt.timezone.utc)


def _resume(setting):
    for k, v in {
        "COMIC_ON": "TRUE",
        "PAINTED_ON": "TRUE",
        "COMIC_DRAWER": "stage",
        "LOUD_COVER_ON": "TRUE",
        "RETELL_ON": "TRUE",
        "ENDING_GUESS_ON": "TRUE",
        "PROMISE_ON": "TRUE",
        "NO_DEAD_SECOND_ON": "TRUE",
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
    }.items():
        setting(k, v)


# ------------------------------------------------------------------ 1. Money checked BEFORE writing + honest badrule + no repeat burn on same budget
def test_1a_rest_inr_after_script_reserves_both_loud_thumbnails(setting, monkeypatch):
    _resume(setting)
    from whatifs import comicfilm as CF, costguard as CG
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
    p = {"id": "LD1A", "flags": {}, "step": "script", "ahead": True}
    sec = float(CF.ORDER_S[1])
    sheets = next(float(x["inr"]) for x in CG.paid_steps("long", pictures=CF.pictures_most(p), half=True) if x["key"] == "painted_sheets")
    loud_two = CF._loud_left_inr(p, least=True)      # the one count (M1): only the two pictures come at half price, never their ideas call or their look
    assert loud_two > 0
    expected = CF.voice_inr(sec, most=True) + sheets + CF.look_inr(sec) + CF.door_inr(sec) + loud_two
    assert CF.rest_inr(p, "script") == pytest.approx(expected, abs=0.05)


def test_1b_make_refuses_before_writing_when_realistic_cost_cannot_fit(setting, monkeypatch):
    _resume(setting)
    from whatifs import comicfilm as CF, comicwrite as CW, setfilm as SF
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
    monkeypatch.setattr(SF, "_back", lambda p, wd: set())
    monkeypatch.setattr(SF, "_clock", lambda *a, **k: None)
    setting("COMIC_FILM_MAX_INR", "375")
    p = {"id": "LD1B", "title": "What If You Held Rain", "flags": {}, "step": "script", "ahead": True}
    # Simulate the gap where rest('') (Rs 370) passes the Rs 375 stop even though
    # realistic writing (Rs 85.88 half) + necessary rest('script') (Rs 294.27) = Rs 380.15 > Rs 375
    monkeypatch.setattr(CF, "rest_inr", lambda p, a: 294.27 if a == "script" else 370.0)
    wrote = []
    monkeypatch.setattr(CF, "_write", lambda *a, **k: wrote.append(1))
    monkeypatch.setattr(CW, "run", lambda *a, **k: wrote.append(1))
    with tempfile.TemporaryDirectory() as td:
        with pytest.raises(CF.Held, match="money"):
            CF.make(p, td, NOW)
    assert wrote == [], "money was spent on writing even though realistic writing + necessary rest exceeded COMIC_FILM_MAX_INR"


def test_1c_badrule_does_not_call_inner_budget_stop_external(setting):
    _resume(setting)
    from whatifs import badrule as BR, notify as NT
    msg = "money: Rs 180 spent + Rs 40 at most for words + Rs 294 kept is over Rs 450"
    for i in range(4):
        BR.counted("paper", f"C{i}", {"money": msg})
    cards = [r for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith(BR.KEY + "paper|money")]
    assert cards, "expected a card after 4 money refusals"
    txt = cards[0]["text"].lower()
    assert "outside the code" not in txt, cards[0]["text"]
    assert "repairing" not in txt, cards[0]["text"]


def test_1d_inner_budget_refusal_does_not_buy_next_paper_on_same_budget(setting, monkeypatch):
    _resume(setting); setting("TELLING_ON", "TRUE")      # K37: a painted film is begun only where its story is told
    from whatifs import comicfilm as CF, comicidea as CI, governor as G, setplan as SPL
    monkeypatch.setattr(CF, "room", lambda now: True)
    monkeypatch.setattr(G, "film_holds", lambda *a, **k: True)
    monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: False)
    monkeypatch.setattr(CF, "_had", lambda fid: 10.0)      # some writing spent -> closes as none: money:
    monkeypatch.setattr(CF, "make", lambda *a, **k: (_ for _ in ()).throw(CF.Held("money: Rs 10 are spent or out, the script costs Rs 86 at most and Rs 403 are still to come; Rs 450 is the most")))
    for i in range(2):
        SPL._row(CI.IDEA, f"IDEA{i}", NOW, json=json.dumps({"id": f"IDEA{i}", "title": f"What If You Counted Door {i}", "wish": f"wish {i}", "state": "waiting", "ts": core.iso(NOW)}))
    res1 = CF._film(NOW, False)
    assert res1["ok"] is False and "why" in res1
    # K22-12: a film with money paid is not given up for money; it stays the one film and goes on, so no second paper is bought on the refused budget
    for h in (1, 2): assert CF._film(NOW + dt.timedelta(hours=h), False)["id"] == res1["id"]
    assert CF.current()["id"] == res1["id"] and len(list(CF.papers())) == 1, "a second paper must not be started on the exact same refused budget"
    assert CF._due(NOW + dt.timedelta(hours=3)) == ""      # and it rests: it is tried again a day later, not at once


# ------------------------------------------------------------------ 2. Confirmed YouTube 401 alerts within a day even with no film waiting
def test_2_youtube_401_alerts_without_waiting_film_and_closes_when_good(setting, monkeypatch):
    from whatifs import notify as NT, publish as PUB, release as REL
    monkeypatch.setenv("G_REFRESH_YT", "fake-rt")
    setting("YT_CHANNEL_MARK", "mark123")
    monkeypatch.setattr(REL, "shut_out", lambda: False)
    PUB._REFUSED[0] = True
    monkeypatch.setattr(PUB, "channel_print", lambda old=False: None)
    PUB.channel_check()
    rows = [r for r in NT.open_rows() if r.get("dedupe_key") == "pipeline_stop|yt_signin"]
    assert len(rows) == 1, f"expected 1 yt_signin card even with no waiting film, got {rows}"
    PUB._REFUSED[0] = False
    PUB._key_is_good()
    assert not [r for r in NT.open_rows() if r.get("dedupe_key") == "pipeline_stop|yt_signin"]


# ------------------------------------------------------------------ 3. Honest Claude fallback & keep idea on transient seller refusal
def test_3a_steward_effect_does_not_claim_google_writes_when_standin_cannot_run(setting):
    _resume(setting)
    setting("STORY_ON", "FALSE")
    setting("STORY_STANDIN", "gem_pro")
    from whatifs import steward as STW
    msg = STW.effect("claude")
    assert "Google's model writes the stories" not in msg, msg


def test_3b_comicwrite_keeps_idea_when_seller_refuses_for_a_while():
    from whatifs import comicwrite as CW, steward as STW
    msg = "all models failed for story_writer: claude refused earlier in this job: its balance or quota ran out"
    assert STW.account_fault(msg) == "money"
    purse = CW.Purse("C3B")
    def fail(*a, **k):
        raise RuntimeError(msg)
    with pytest.raises(CW.Away):
        CW.ask_read(purse, fail, "spine", "sys", "prompt", lambda x: x)


# ------------------------------------------------------------------ 4. Confusing / untrue messages in plain words, once a week
def test_4a_unwatched_spend_lowered_truthful_and_weekly(setting, monkeypatch):
    from whatifs import unwatched as UNW
    class FakeKV:
        def __init__(self, d): self.d = d
        def get(self, k): return self.d.get(k)
        def put(self, k, v): self.d[k] = v; return 200
    kv = FakeKV({"spend:mark": json.dumps({"month": "2027-01", "rows": {"c1": ["2027-01-01T10:00:00Z", "E1", "x", "fal", 100.0, 1.0]}})})
    monkeypatch.setattr("whatifs.dash._kv", lambda: kv)
    core.store().append("Cost_Log", [{"ts": "2027-01-01T10:00:00Z", "episode_id": "E1", "item": "x", "provider": "fal", "inr": 50.0, "usd": 0.5, "cid": "c1"}])
    UNW.check_spend("produce", now=NOW)
    sl_rows = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("spend_lowered|")]
    assert len(sl_rows) == 1
    assert "Your figures stay as you typed them" not in sl_rows[0]["text"], sl_rows[0]["text"]
    assert re.search(r"2026-W53|2027-W\d\d", sl_rows[0]["dedupe_key"]), sl_rows[0]["dedupe_key"]


def test_4b_facts_reports_dropped_starts_and_no_code_name(setting, monkeypatch):
    _resume(setting)
    setting("STORY_ON", "TRUE")
    from whatifs import comicfilm as CF, facts as FCT, setplan as SPL
    SPL._row(CF.PAPER, "C_DROP1", NOW, short_id="none: test", json=json.dumps({"id": "C_DROP1", "begun": core.iso(NOW), "closed": core.iso(NOW), "step": "script"}))
    monkeypatch.setattr(CF, "begun", lambda now: 0)
    monkeypatch.setattr(FCT, "held", lambda now: False)
    FCT._films(NOW + dt.timedelta(days=6))
    film_cards = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("facts|films|")]
    assert film_cards and "dropped" in film_cards[0]["text"].lower(), film_cards
    monkeypatch.setattr("whatifs.setfilm.start", lambda now: False)
    assert "setfilm.start" not in FCT._ask_door(NOW, "a film")


def test_4c_silence_and_publish_and_caretaker_and_strategy_plain_words(setting):
    from whatifs import caretaker as CT, notify as NT, publish as PUB, silence as SIL
    from whatifs.org import strategy as STRAT
    assert "no single cause was found" not in SIL.reason(NOW, NOW - dt.timedelta(days=5))[0]
    assert "no single cause was found" not in SIL.long_reason(NOW)
    assert "tap Build it" in SIL.MEND      # the one count: without that tap nothing is built - tests/test_watched_24dec.py's rule stands
    assert "write this id into the cell" not in PUB.ITS_ID
    CT._undated_card(core.store(), ["FAL_KEY"], NT, NOW)
    und = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(CT.UNDATED_KEY)]
    assert und and re.search(r"W\d\d$", und[0]["dedupe_key"]), und[0]["dedupe_key"]
    assert "These keys have no end date on record" not in und[0]["text"]
    said = STRAT.plain("DOCTOR_SHARE_PCT", "100", "0")
    assert "DOCTOR_SHARE_PCT" not in said, said


# ------------------------------------------------------------------ 5. Practice world: power pulse & distinct wishes
def test_5a_livesim_long_strangers_gives_power_pulse():
    from tools import livesim_long as LL
    ans = LL._answers()({"title": "What If You Held Rain", "power": True})
    prompt = "SCENES:\n" + "\n".join(f"{i}. scene {i}" for i in range(1, 13))
    r = ans("gem_pro", prompt, step="strangers")
    assert isinstance(r.get("pulse"), list) and len(r["pulse"]) >= 12 and min(r["pulse"]) >= 8, r


def test_5b_fake_comic_ideas_produce_distinct_wishes_across_batches():
    from whatifs import comicidea as CI, fakes as FK, storyshort as SS
    seen_wishes = []
    for batch in range(6):
        prompt = f"BATCH {batch}\nTHE WISHES:\n- to be seen\n- to win back what was taken\nTHE WORDS ALLOWED NOW:\nengine: deal\npalette: warm\nopening: voice\nending: turn"
        got = json.loads(FK._fake_comic_ideas(prompt))["ideas"]
        assert got
        for d in got:
            w = d["wish"]
            assert not any(SS._share(w, old) >= CI.ALIKE for old in seen_wishes), f"repeated wish on batch {batch}: {w!r}"
            seen_wishes.append(w)
