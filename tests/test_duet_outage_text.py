"""JOB 15 (every outside service fails in every way): THE WRITER'S MODEL and Google's text models - `models.ask`, the one door of every text call,
on its REAL path (models.FAKE off) against a planted network. Each failure kind of the job, one at a time: the key missing, the key refused, the
balance used up, the model gone, a time-out, a reply of the wrong shape. What is proven: the calls are counted (no storm), the waits are counted,
what is paid is on record once, and what the owner is told."""
import json, pytest, requests
from whatifs import core, models as M
from tests import duet_outage_kit as K

ANTH, GEM = "api.anthropic.com", "generativelanguage.googleapis.com"
CHAIN_MODELS = 4          # CHAINS["opus"]: opus, sonnet, gem_pro, gem_flash - every one is tried at most twice (models.py ask, `for attempt in range(2)`)

OK_CLAUDE = {"content": [{"type": "text", "text": json.dumps({"ok": 1})}], "stop_reason": "end_turn", "usage": {"input_tokens": 10, "output_tokens": 5}, "model": "m-opus"}
OK_GEM = {"candidates": [{"content": {"parts": [{"text": json.dumps({"ok": 1})}]}, "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5}}


@pytest.fixture
def live(monkeypatch):
    """models.ask on its real path; every model known; the keys set (a test that wants one missing removes it)."""
    K.real(monkeypatch, M)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash", "gem_image", "gem_tts")}
    monkeypatch.setattr(M, "_models", dict(known))
    refreshed = []
    def disc(write=True, dead=()):
        refreshed.append(dead); M._models = dict(known); return dict(known)
    monkeypatch.setattr(M, "discover_models", disc)
    monkeypatch.setenv("ANTHROPIC_KEY", "k-test"); monkeypatch.setenv("GEMINI_KEY", "k-test")
    core.set_setting("BATCH_ON", "FALSE")
    return refreshed


def _both(claude, gemini):
    """The network: Anthropic answers `claude`, Google answers `gemini` (a Resp, or a function that raises)."""
    def answer(method, url, kw):
        r = claude if ANTH in url else gemini if GEM in url else None
        if r is None: raise AssertionError(f"JOB 15: a request to an unplanted address: {url}")
        return r() if callable(r) else r
    return answer


def _ask():
    return M.ask("bench", "You are a test.", "Say ok.", want_json=True, max_tokens=200)


REFUSED_KEY = K.Resp(401, {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}})
GEM_REFUSED = K.Resp(400, {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}})
NO_CREDIT = K.Resp(400, {"type": "error", "error": {"type": "invalid_request_error", "message": "Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to upgrade or purchase credits."}})
GEM_QUOTA = K.Resp(429, {"error": {"code": 429, "message": "You exceeded your current quota, please check your plan and billing details.", "status": "RESOURCE_EXHAUSTED"}})
GONE = K.Resp(404, {"type": "error", "error": {"type": "not_found_error", "message": "model: m-opus"}})
GEM_GONE = K.Resp(404, {"error": {"code": 404, "message": "models/m-gem_pro is not found for API version v1beta", "status": "NOT_FOUND"}})


@pytest.mark.parametrize("case,claude,gemini", [
    ("key missing", REFUSED_KEY, GEM_REFUSED),            # an empty key is sent and refused like a wrong one (the pre-flight stops a production first: test_preflight_* below)
    ("key refused", REFUSED_KEY, GEM_REFUSED),
    ("balance used up", NO_CREDIT, GEM_QUOTA),
    ("model gone", GONE, GEM_GONE),
    ("time-out", K.timeout, K.timeout),
    ("wrong shape, not JSON", K.Resp(200, "<html>bad gateway</html>"), K.Resp(200, "<html>bad gateway</html>")),
    ("wrong shape, no text", K.Resp(200, {"content": [], "stop_reason": "end_turn", "usage": {}}), K.Resp(200, {"candidates": []})),
])
def test_one_ask_is_bounded_when_every_model_fails(live, monkeypatch, case, claude, gemini):
    """Every model of the chain fails the same way: ONE ask sends at most two requests a model (8), waits a bounded time, then raises - never a storm."""
    if case == "key missing": monkeypatch.delenv("ANTHROPIC_KEY"); monkeypatch.delenv("GEMINI_KEY")
    net = K.install(monkeypatch, _both(claude, gemini)); slept = K.waits(monkeypatch)
    with pytest.raises(RuntimeError):
        _ask()
    n = len(net.calls)
    print(f"JOB15 text {case}: {n} requests ({net.count(ANTH)} Anthropic, {net.count(GEM)} Google), {sum(slept):.0f} s of waits")
    assert n <= 2 * CHAIN_MODELS, f"{case}: {n} requests for one ask"
    assert sum(slept) <= 2 * CHAIN_MODELS * 11, f"{case}: {sum(slept):.0f} s of waits for one ask"
    if case == "model gone": assert len(live) == 1, "a 'not found' refreshes the model list ONCE per ask"


def test_the_paid_wrong_shape_is_paid_at_most_three_times(live, monkeypatch):
    """A 200 whose text is not JSON is PAID (usage on the reply): at most three such answers per ask across the whole chain (models.py ask, parse_fails)."""
    bad = K.Resp(200, {"content": [{"type": "text", "text": "not json at all"}], "stop_reason": "end_turn", "usage": {"input_tokens": 1000, "output_tokens": 500}, "model": "m-opus"})
    net = K.install(monkeypatch, _both(bad, K.Resp(200, {"candidates": [{"content": {"parts": [{"text": "still not json"}]}}], "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 500}})))
    K.waits(monkeypatch); monkeypatch.setattr(M, "haiku_repair", lambda *a, **k: None)
    with pytest.raises(RuntimeError):
        _ask()
    paid = [r for r in K.cost_rows() if r.get("basis") == "measured"]
    assert len(net.calls) == 3 and len(paid) == 3, (len(net.calls), len(paid))


def test_a_timeout_is_on_record_once_per_request(live, monkeypatch):
    """A request that was sent and never answered may be billed: each one leaves ONE row for its input side (basis timeout_unread) - none is lost, none doubled."""
    net = K.install(monkeypatch, _both(K.timeout, K.timeout)); K.waits(monkeypatch)
    with pytest.raises(RuntimeError):
        _ask()
    unread = [r for r in K.cost_rows() if r.get("basis") == "timeout_unread"]
    assert len(unread) == len(net.calls), (len(unread), len(net.calls))


def test_one_model_out_of_credit_the_next_answers(live, monkeypatch):
    """Claude's balance used up: the chain moves on and Google answers - the call succeeds, the video goes on."""
    net = K.install(monkeypatch, _both(NO_CREDIT, K.Resp(200, OK_GEM))); K.waits(monkeypatch)
    assert _ask() == {"ok": 1}
    assert net.count(GEM) == 1


def test_claude_out_of_credit_is_asked_again_by_every_call_of_the_job(live, monkeypatch):
    """FAULT (a storm of refused requests and of waits): once Anthropic has said the balance is too low, every later call of the same job asks
    both Claude models again, twice each, with a wait after each refusal (models.py ask: no memory of a refused balance; claude_allowed reads only
    our own estimate of the balance, governor.py:563). A production makes dozens of text calls: dozens of refused requests and many minutes of waits."""
    net = K.install(monkeypatch, _both(NO_CREDIT, K.Resp(200, OK_GEM))); slept = K.waits(monkeypatch)
    for _ in range(10): assert _ask() == {"ok": 1}
    print(f"JOB15 text: 10 asks after the balance ran out: {net.count(ANTH)} refused Anthropic requests, {sum(slept):.0f} s of waits")
    assert net.count(ANTH) <= 4, f"{net.count(ANTH)} refused Anthropic requests for 10 calls ({sum(slept):.0f} s of waits)"


def test_claude_out_of_credit_tells_him_once_with_a_recharge_link(live, monkeypatch):
    """FAULT (no Recharge): Anthropic said the balance is too low. He should get ONE plain note with the Recharge link (dash.RECHARGE['claude']) -
    today nothing reaches him: the refusal is a WARN line (models.py ask, `except Exception`) and `note_degraded` at most."""
    K.install(monkeypatch, _both(NO_CREDIT, K.Resp(200, OK_GEM))); K.waits(monkeypatch)
    for _ in range(3): _ask()
    told = [r for r in K.owner_rows() if "recharge" in (str(r.get("text")) + str(r.get("buttons"))).lower()]
    assert len(told) == 1, f"{len(told)} notes with a Recharge link after Anthropic refused for want of credit"


def test_google_quota_used_up_is_asked_again_by_every_call(live, monkeypatch):
    """FAULT (the same storm on Google's side): a critic call (Gemini first) whose quota is used up for the day asks both Gemini models twice on every call."""
    net = K.install(monkeypatch, _both(K.Resp(200, OK_CLAUDE), GEM_QUOTA)); slept = K.waits(monkeypatch)
    for _ in range(10): assert M.ask("critic", "You are a test.", "Say ok.", want_json=True, max_tokens=200) == {"ok": 1}
    print(f"JOB15 text: 10 critic asks with Google's quota used up: {net.count(GEM)} refused Google requests, {sum(slept):.0f} s of waits")
    assert net.count(GEM) <= 4, f"{net.count(GEM)} refused Google requests for 10 calls ({sum(slept):.0f} s of waits)"


def test_the_service_back_the_next_call_answers(live, monkeypatch):
    """Recovery: the next call after an outage goes to the first model again and is answered - nothing is left switched off."""
    state = {"down": True}
    def claude(): return REFUSED_KEY if state["down"] else K.Resp(200, OK_CLAUDE)
    net = K.install(monkeypatch, _both(claude, GEM_REFUSED)); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _ask()
    state["down"] = False; n0 = len(net.calls)
    assert _ask() == {"ok": 1} and len(net.calls) == n0 + 1


def test_preflight_stops_a_production_for_a_missing_key_and_tells_once_a_day(monkeypatch):
    """The key missing: the free pre-flight (preflight.py:40) stops the production before any paid call; the note goes once a day
    (episode._preflight_mail, PREFLIGHT_MAIL_DAY), not on every tick."""
    from whatifs import preflight as PF, episode as EP, notify as NT
    monkeypatch.setattr(PF, "FAKE", False)
    for k in ("SHEET_ID", "G_REFRESH", "G_CLIENT_ID", "G_CLIENT_KEY", "FAL_KEY", "GEMINI_KEY"): monkeypatch.setenv(k, "x")
    monkeypatch.delenv("ANTHROPIC_KEY", raising=False)
    monkeypatch.setattr(PF, "_google_signin", lambda add: add("google sign-in", True, "stand-in"))
    K.install(monkeypatch, lambda m, u, kw: (_ for _ in ()).throw(requests.ConnectionError("no network in this test")))
    import whatifs.models as MM; monkeypatch.setattr(MM, "model", lambda r: "m-" + r)
    ok, why = PF.check(need_voice=False)
    assert not ok and "ANTHROPIC_KEY" in why
    mails = []; monkeypatch.setattr(EP.NT, "mail", lambda *a, **k: mails.append(k.get("dedupe_key")))
    for _ in range(5): EP._preflight_mail(why)
    assert len(mails) == 1, mails
