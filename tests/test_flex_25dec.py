"""Gemini Flex tier for looks and judgements (25 Dec 2026): half price when FLEX_LOOKS_ON is TRUE, the call is a look or judgement (never a judge's exam),
and the film's slot is more than 2 hours away (or unset). Scripted stand-in for Google (tests/duet_outage_kit.py); no keys, no network."""
import datetime as dt, json, threading, time
import pytest
from whatifs import core, models as M, storyrun as RUN
from whatifs.core import cost_mark
from tests import duet_outage_kit as K


@pytest.fixture
def live(monkeypatch):
    K.real(monkeypatch, M)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known))
    monkeypatch.setattr(M, "discover_models", lambda **k: dict(known))
    monkeypatch.setenv("GEMINI_KEY", "k-test")
    monkeypatch.setenv("ANTHROPIC_KEY", "k-test")
    core.set_setting("BATCH_ON", "FALSE")
    core.set_setting("FLEX_LOOKS_ON", "TRUE")
    M._CUR.task = ""; M._CALL.task = ""; M._CALL.last = {}
    yield known
    M._CUR.task = ""; M._CALL.task = ""      # JOB 68: a look's task never reaches the next test of this thread (a later bare _gemini call would read it as a judgement)


def _ok(tier=None, in_tok=1000, out_tok=200, text='{"ok": 1}', headers=None):
    u = {"promptTokenCount": in_tok, "candidatesTokenCount": out_tok}
    if tier is not None: u["serviceTier"] = tier
    body = {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}], "usageMetadata": u}
    return K.Resp(200, body, headers or {})


def _std_inr(role="gem_flash", in_tok=1000, out_tok=200):
    pin, pout, _ = M._gem_prices(role, "m-" + role)
    return round((in_tok * pin + out_tok * pout) / 1e6 * core.S("USD_INR", float), 2)


def _look(episode="SHFLEX1", role="gem_flash", images=None):
    return M._gemini(role, "You judge pictures.", "Describe.", 200, 0.1, False, True,
                     images=images if images is not None else [("image/png", "AAAA")], episode=episode)


def _plant(monkeypatch, handler):
    seen = []
    def net(method, url, kw):
        seen.append({"method": method, "url": url, "json": dict(kw.get("json") or {}), "timeout": kw.get("timeout")})
        return handler(method, url, kw)
    K.install(monkeypatch, net)
    return seen


# ------------------------------------------------------------------ 1. answered at half price
@pytest.mark.parametrize("tier,headers,mult,basis", [
    ("flex", {}, 0.5, "measured_flex"),
    ("SERVICE_TIER_FLEX", {}, 0.5, "measured_flex"),
    (None, {"x-gemini-service-tier": "flex"}, 0.5, "measured_flex"),
    ("standard", {}, 1.0, "measured"),
    ("SERVICE_TIER_STANDARD", {}, 1.0, "measured"),
    (None, {}, 1.0, "measured"),
])
def test_answered_by_tier_reported(live, monkeypatch, tier, headers, mult, basis):
    seen = _plant(monkeypatch, lambda m, u, kw: _ok(tier=tier, headers=headers))
    out = _look()
    assert json.loads(out) == {"ok": 1}
    assert len(seen) == 1
    assert seen[0]["json"].get("serviceTier") == "flex"
    assert seen[0]["timeout"] == M.FLEX_WAIT_S == 1200
    rows = K.cost_rows("google")
    assert len(rows) == 1
    assert rows[0]["basis"] == basis
    expected = round(_std_inr("gem_flash", 1000, 200) * mult, 2)
    assert float(rows[0]["inr"]) == pytest.approx(expected, abs=0.01)


def test_default_cell_is_true_and_critic_judgement_uses_flex(live, monkeypatch):
    assert core.DEFAULTS["FLEX_LOOKS_ON"][0] == "TRUE"
    seen = _plant(monkeypatch, lambda m, u, kw: _ok(tier="flex"))
    assert M.ask("critic", "You are a critic.", "Judge this.", want_json=True, max_tokens=200, episode="SHFLEXC") == {"ok": 1}
    assert len(seen) == 1 and seen[0]["json"].get("serviceTier") == "flex"
    rows = K.cost_rows("google")
    assert len(rows) == 1 and rows[0]["basis"] == "measured_flex"


# ------------------------------------------------------------------ 2. refused, then the normal call once
@pytest.mark.parametrize("refusal", [
    K.Resp(503, {"error": {"code": 503, "message": "Flex capacity full", "status": "UNAVAILABLE"}}),
    K.Resp(429, {"error": {"code": 429, "message": "Too many flex requests", "status": "RESOURCE_EXHAUSTED"}}),
    K.Resp(400, {"error": {"code": 400, "message": "Flex API is not supported for model: m-gem_flash", "status": "INVALID_ARGUMENT"}}),
])
def test_refused_then_normal_call_once(live, monkeypatch, refusal):
    seen = _plant(monkeypatch, lambda m, u, kw: refusal if kw["json"].get("serviceTier") == "flex" else _ok(tier="standard"))
    with pytest.raises(M.FlexRefused): _look()      # JOB 68 part 2: the refusal is the look's try (no second request inside _gemini); its next try asks normally
    assert len(seen) == 1 and K.cost_rows("google") == []
    out = _look()
    assert json.loads(out) == {"ok": 1}
    assert len(seen) == 2
    assert seen[0]["json"].get("serviceTier") == "flex"
    assert "serviceTier" not in seen[1]["json"]
    rows = K.cost_rows("google")
    assert len(rows) == 1 and rows[0]["basis"] == "measured"
    assert float(rows[0]["inr"]) == pytest.approx(_std_inr(), abs=0.01)


# ------------------------------------------------------------------ 3. too slow, then normal once and one booking (late answer never doubles)
def test_too_slow_then_normal_once_and_one_booking(live, monkeypatch):
    monkeypatch.setattr(M, "FLEX_WAIT_S", 0.05); monkeypatch.setattr(M, "FLEX_WAIT_MIN_S", 0.01)      # JOB 68 part 4: a wait under FLEX_WAIT_MIN_S asks normally - this one is short only to keep the test fast
    release = threading.Event(); late_done = threading.Event()
    def handler(method, url, kw):
        if kw["json"].get("serviceTier") == "flex":
            release.wait(2.0)
            late_done.set()
            return _ok(tier="flex", text='{"from": "late_flex"}')
        return _ok(tier="standard", text='{"from": "normal"}')
    seen = _plant(monkeypatch, handler)
    with pytest.raises(M.FlexWaited): _look(episode="SHFLEXSLOW")      # JOB 68 part 2: the wait that ran out is the look's try; its next try asks normally
    out = _look(episode="SHFLEXSLOW")
    assert json.loads(out) == {"from": "normal"}
    release.set()
    assert late_done.wait(2.0)
    time.sleep(0.05)
    assert len(seen) == 2
    assert seen[0]["json"].get("serviceTier") == "flex"
    assert "serviceTier" not in seen[1]["json"]
    for t in [t for t in threading.enumerate() if t.name.startswith("gemini-flex-")]: t.join(2)
    rows = K.cost_rows("google")      # JOB 68 part 3: two requests, two rows - the left one was booked at its most and its late answer gave it its true price
    assert len(rows) == 2 and [r["basis"] for r in rows] == ["measured_flex", "measured"]
    assert float(rows[1]["inr"]) == pytest.approx(_std_inr(), abs=0.01) and float(rows[0]["inr"]) == pytest.approx(_std_inr() * 0.5, abs=0.01)


# ------------------------------------------------------------------ 4. an exam never asks flex
@pytest.mark.parametrize("mark,episode,job_name", [
    ("advisor:film_judge", "SH1", "job"),
    ("advisor:topic_gate", "TOPIC-GATE", "job"),
    ("", "JUDGE-stills", "job"),
    ("", "JUDGE-small-gem_pro", "job"),
    ("", "SH1", "calibrate"),
])
def test_an_exam_never_asks_flex(live, monkeypatch, mark, episode, job_name):
    monkeypatch.setitem(core.JOB, "name", job_name)
    seen = _plant(monkeypatch, lambda m, u, kw: _ok(tier="standard"))
    with cost_mark(mark):
        assert json.loads(_look(episode=episode)) == {"ok": 1}
    assert len(seen) == 1
    assert "serviceTier" not in seen[0]["json"]
    assert seen[0]["timeout"] == 600


# ------------------------------------------------------------------ 5. slot proximity rules
def test_slot_in_one_hour_never_asks_flex_and_over_two_hours_does(live, monkeypatch):
    soon = core.iso(core.now_utc() + dt.timedelta(hours=1))
    later = core.iso(core.now_utc() + dt.timedelta(hours=3))
    core.store().append("Episodes", [
        {"episode_id": "EPSOON", "slot_et": soon, "status": "PLANNING"},
        {"episode_id": "EPLATER", "slot_et": later, "status": "PLANNING"},
    ])
    seen = _plant(monkeypatch, lambda m, u, kw: _ok(tier="flex" if kw["json"].get("serviceTier") == "flex" else "standard"))
    _look(episode="EPSOON")
    _look(episode="EPLATER")
    _look(episode="EPNOSLOT")
    assert "serviceTier" not in seen[0]["json"]
    assert seen[1]["json"].get("serviceTier") == "flex"
    assert seen[2]["json"].get("serviceTier") == "flex"


# ------------------------------------------------------------------ 6. FLEX_LOOKS_ON FALSE = byte for byte unchanged
def test_cell_false_is_byte_for_byte_what_it_is_today(live, monkeypatch):
    core.set_setting("FLEX_LOOKS_ON", "FALSE")
    seen = _plant(monkeypatch, lambda m, u, kw: _ok())
    assert json.loads(_look(episode="SHOFF")) == {"ok": 1}
    assert len(seen) == 1
    body = seen[0]["json"]
    expected = {
        "systemInstruction": {"parts": [{"text": "You judge pictures."}]},
        "contents": [{"role": "user", "parts": [{"text": "Describe."}, {"inlineData": {"mimeType": "image/png", "data": "AAAA"}}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 200 + M.THINK_ROOM, "responseMimeType": "application/json"},
    }
    assert json.dumps(body, sort_keys=False) == json.dumps(expected, sort_keys=False)
    assert body == expected
    assert "serviceTier" not in body
    assert seen[0]["timeout"] == 600


# ------------------------------------------------------------------ 7. non-look calls never ask flex
def test_non_look_calls_never_ask_flex(live, monkeypatch):
    seen = _plant(monkeypatch, lambda m, u, kw: _ok(tier="standard"))
    M._gemini("gem_flash", "Reply ok", "ping", 200, 0, False, True)
    M._gemini("gem_pro", "Search", "q", 200, 0.2, True, False, images=[("image/png", "AAAA")], episode="SHS")
    M._gemini("gem_flash", "sys", "ok", 1, 0.0, False, False, episode="drift", think=0)
    assert len(seen) == 3
    assert all("serviceTier" not in c["json"] for c in seen)


# ------------------------------------------------------------------ 8. parallel looks wait side by side
def test_storyrun_judged_waits_for_independent_looks_side_by_side(monkeypatch):
    from whatifs import contract as CON, storymarks as MK, storyview as VIEW, stranger as STRG
    started = []; lock = threading.Lock(); barrier = threading.Barrier(3, timeout=1.0)
    def slow(name, ret):
        def fn(*a, **k):
            with lock: started.append(name)
            barrier.wait()
            return ret
        return fn
    monkeypatch.setattr(RUN, "seen", lambda *a, **k: ("", "ok"))
    monkeypatch.setattr(RUN, "heard", lambda *a, **k: ("", "ok"))
    monkeypatch.setattr(RUN, "gate", lambda *a, **k: {"ok": True, "failed": [], "rows": []})
    monkeypatch.setattr(STRG, "look", slow("look", {"status": "pass", "why": "", "line": "", "answer": None}))
    monkeypatch.setattr(VIEW, "seen", lambda st, path, sg, ep, wd: sg)
    monkeypatch.setattr(STRG, "frames", slow("frames", json.dumps({"frames": {"status": "pass", "why": "", "answer": {"about": "ok"}}})))
    monkeypatch.setattr(MK, "film", slow("marks", json.dumps({"marks": {"status": "marked", "why": "", "answer": {"fit": 8.0}}})))
    monkeypatch.setattr(CON, "run", lambda *a, **k: {"ok": True, "failed": [], "rows": []})
    rec = {"script": "hi", "stranger": ""}
    st = {"title": "T", "topic_words": ["t"]}
    v = {"timeline": {"units": []}}
    res = RUN.judged({"path": "f.mp4", "sound": {}}, st, v, {}, rec, "SHPAR1", ".")
    assert res["ok"] is True
    assert set(started) == {"look", "frames", "marks"}
    got = json.loads(rec["stranger"])
    assert got["eye"]["status"] == "pass" and got["frames"]["status"] == "pass" and got["marks"]["status"] == "marked"
