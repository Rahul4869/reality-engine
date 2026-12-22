"""G3c, G3d (22 Dec 2026). Google's tier "flex": the same model at half the price, an answer in 1 to 15 minutes, and it may refuse. A look may take it only while the job's own clock can
spare the wait; the estimate and every money door keep the full price; the book holds what the reply names. And a picture's thinking is booked at its own price."""
import json, time
import pytest
import requests
from whatifs import core, models as M, filmjudge as FJ, stranger as ST, shorts2 as SH, beat as BEAT, samplekinds as SK
from tests.test_v12_floor import _R

ANSWER = {k: "yes" for k in ("opening_act", "same_figure", "explaining", "captions_ok", "look_ok", "ends_clean")} | {"design_changes": "no", "score": 8, "why": "w", "shows": True, "clean": True}
def reply(tier=None): return _R(200, {"candidates": [{"content": {"parts": [{"text": json.dumps(ANSWER)}]}, "finishReason": "STOP"}], "usageMetadata": dict({"promptTokenCount": 30000, "candidatesTokenCount": 100, "thoughtsTokenCount": 3000}, **({"serviceTier": tier} if tier else {}))})
NO = lambda code=503: _R(code, {"error": {"message": "at capacity"}})


@pytest.fixture
def google(fresh_store, monkeypatch, tmp_path):
    from whatifs import governor as G
    for m in (M, FJ, ST): monkeypatch.setattr(m, "FAKE", False)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False); monkeypatch.setattr(M, "model", lambda role: {"gem_pro": "g-pro-test", "gem_flash": "g-fl-test"}.get(role))
    monkeypatch.setattr(M.time, "sleep", lambda s: None); core.set_setting("HALF_LOOKS_ON", "TRUE"); clock(monkeypatch, 55)
    sent = []
    def use(*replies):
        it = iter(replies)
        def post(url, headers=None, json=None, timeout=None):
            sent.append((json.get("serviceTier"), timeout)); r = next(it)
            if isinstance(r, Exception): raise r
            return r
        monkeypatch.setattr(M.requests, "post", post); return sent
    return use


def clock(monkeypatch, left):
    monkeypatch.delenv("PRODUCE_T0", raising=False)
    if left is None: monkeypatch.delenv("SHORT_T0", raising=False)
    else: monkeypatch.setenv("SHORT_T0", str(time.time() - (SH.SHORT_JOB_MIN - left) * 60))
def look(tmp_path): f = tmp_path / "a.mp4"; f.write_bytes(b"x" * 50); return FJ.look(f, episode="SH1")
def booked(): core.flush_costs(); return [(float(r["inr"]), r["basis"]) for r in core.store().rows("Cost_Log") if str(r.get("item")).startswith("gemini")]
def full(): p = M._gem_prices("gem_pro", "g-pro-test"); return round((30000 * p[0] + 3100 * p[1]) / 1e6 * core.S("USD_INR", float), 2)


def test_the_switch_is_off_and_then_nothing_is_asked_otherwise(google, tmp_path, monkeypatch):
    assert core.DEFAULTS["HALF_LOOKS_ON"][0] == "FALSE"
    core.set_setting("HALF_LOOKS_ON", "FALSE"); sent = google(reply()); assert look(tmp_path); assert sent == [(None, 600)] and booked() == [(full(), "measured")]


def test_a_look_is_asked_at_half_price_and_booked_as_the_reply_says(google, tmp_path):
    sent = google(reply("flex"), reply("standard"), reply()); assert look(tmp_path)
    assert sent[0][0] == "flex" and 890 <= sent[0][1] <= 900
    assert booked()[0] == (pytest.approx(full() / 2, abs=0.01), "measured_flex") and M.last_call()["usd"] * core.S("USD_INR", float) == pytest.approx(full() / 2, abs=0.02)
    look(tmp_path); look(tmp_path); assert booked()[1:] == [(full(), "measured")] * 2             # served at the usual tier, or a reply that names none: never booked cheaper than it may be


def test_two_refusals_and_it_is_the_same_call_at_the_full_price(google, tmp_path):
    sent = google(NO(503), NO(429), reply()); assert look(tmp_path)
    assert [t for t, _s in sent] == ["flex", "flex", None] and sent[2][1] == 600 and booked() == [(full(), "measured")]


@pytest.mark.parametrize("trouble", [NO(400), requests.exceptions.ReadTimeout("slow"), requests.exceptions.ConnectionError("cut")])
def test_a_model_without_the_tier_or_a_wait_that_ran_out_goes_to_the_full_price_at_once(google, tmp_path, trouble):
    sent = google(trouble, reply()); assert look(tmp_path); assert [t for t, _s in sent] == ["flex", None]
    b = booked(); assert b[-1] == (full(), "measured") and len(b) == (2 if isinstance(trouble, requests.exceptions.ReadTimeout) else 1)      # sent and never read: what it may have cost is on the book


def test_only_a_job_whose_clock_can_spare_the_wait_waits(google, tmp_path, monkeypatch):
    from whatifs import judgejob as JJ
    sent = google(*[reply("flex")] * 9)
    clock(monkeypatch, JJ.LEFT_MIN + 5); look(tmp_path); assert sent[-1][0] == "flex" and 280 <= sent[-1][1] <= 300      # five minutes to spare: it waits five
    clock(monkeypatch, JJ.LEFT_MIN + 0.5); look(tmp_path); assert sent[-1] == (None, 600)                                 # what the looks themselves need is never waited away
    clock(monkeypatch, None); look(tmp_path); assert sent[-1] == (None, 600)                                             # no clock (the tick, a paid proof): never


def test_the_refusals_share_one_wait(google, tmp_path, monkeypatch):
    t = [1000.0]; monkeypatch.setattr(M.time, "time", lambda: t[0]); monkeypatch.setattr(M, "half", lambda keep: {"half": 900}); sent = []
    def post(url, headers=None, json=None, timeout=None): sent.append((json.get("serviceTier"), timeout)); t[0] += 860; return NO() if json.get("serviceTier") else reply()
    monkeypatch.setattr(M.requests, "post", post); assert look(tmp_path); assert sent == [("flex", 900), (None, 600)]         # 40 s are left of the fifteen minutes: no second wait


def test_the_stranger_and_the_looks_at_pictures_take_it_too(google, tmp_path, monkeypatch):
    from PIL import Image
    f = tmp_path / "s.mp4"; f.write_bytes(b"x" * 50); p = tmp_path / "f0.png"; Image.new("RGB", (72, 128)).save(p); sent = google(*[reply("flex")] * 9)
    ST._ask("short", str(f), "p", "t", "SH1"); assert sent[-1][0] == "flex"
    ST._ask("ear_long", str(f), "p", "t", "EP1"); assert sent[-1][0] is None                                              # a long video's pictures come after its ear: hours of work, its clock is not lent out
    SH._picture_eye(str(p), "say", "picture", "SH1"); assert sent[-1][0] == "flex"
    SH._stills_eye([str(p)], "SH1"); assert sent[-1][0] == "flex"
    BEAT.look(str(p), "premise", "SH1"); assert sent[-1][0] == "flex"
    n = len(sent); clock(monkeypatch, SH.PICTURE_EYE_LEFT_MIN + 10); SH._picture_eye(str(p), "say", "picture", "SH1"); assert len(sent) == n + 1 and sent[-1] == (None, 600)      # the clips and the judge still come: their minutes are kept


def test_a_picture_look_is_waited_for_as_long_as_it_may_wait(google, tmp_path, monkeypatch):
    """The eye closes after PICTURE_LOOK_S; a half-price answer comes later than that."""
    import threading
    waited = []; real = threading.Thread.join
    monkeypatch.setattr(threading.Thread, "join", lambda self, timeout=None: (waited.append(timeout), real(self, timeout))[1]); p = tmp_path / "f0.png"
    from PIL import Image
    Image.new("RGB", (72, 128)).save(p); google(*[reply("flex")] * 9); monkeypatch.setattr(M, "half", lambda keep: {"half": 300})
    SH._picture_eye(str(p), "s", "p", "SH1"); SH._stills_eye([str(p)], "SH1"); BEAT.look(str(p), "premise", "SH1")
    assert waited == [SH.PICTURE_LOOK_S + 300] * 3
    monkeypatch.setattr(M, "half", lambda keep: {}); waited.clear(); SH._picture_eye(str(p), "s", "p", "SH1"); assert waited == [SH.PICTURE_LOOK_S]


def test_every_estimate_and_money_door_keeps_the_full_price(google):
    def said(): return (FJ._worst_inr(60), FJ._look_inr(), FJ._pair_inr(), ST.inr(60), SH.est_inr("D"), SH.est_inr("B"))
    on = said(); core.set_setting("HALF_LOOKS_ON", "FALSE"); assert said() == on


def test_a_pictures_thinking_is_booked_at_its_own_price():
    """Google's page, read 22 Dec 2026, Nano Banana 3: "$7.50 (text and thinking) $30.00 (images)", input $1.50. The books held the thinking at the picture's price."""
    u = {"usage": {"total_output_tokens": 1120, "total_input_tokens": 2000, "total_thought_tokens": 400}}
    assert SK._usd("pic_google", "", u) == pytest.approx(1120 * 30e-6 + 400 * 7.5e-6 + 2000 * 1.5e-6)
    assert SK._usd("pic_google", "", {"usage": {"total_output_tokens": 1120}}) == pytest.approx(0.0336) and SK._usd("pic_google", "", {}) is None      # its counts missing: the bound, as before
    assert SK._usd("voice_google", "", {"usage": {"total_output_tokens": 1000, "total_thought_tokens": 10, "total_input_tokens": 100}}) == pytest.approx(1010 * 18e-6 + 100 * 1e-6)      # the voice has one output price
