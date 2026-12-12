"""rev8b money probes (a stranger's review of ec6203f...bed808b). Each test FAILS while the fault it names stands."""
import json
from whatifs import core
from tests.test_review1_b import _looks, _no_network  # noqa: F401 - the real call path with a stand-in service; no network


def test_rev8b_eye_retries_fit_the_line(monkeypatch, tmp_path):
    """REVIEW1 B2 (ii) adds up to 2 more paid looks; costguard.lines still counts ONE call for the stranger's eye."""
    from whatifs import stranger as STRG, costguard as CG
    calls, _ = _looks(monkeypatch, [RuntimeError("Gemini 503: unavailable")])
    STRG.look("made.mp4", "P", "T", "EP209912119901", str(tmp_path), kind="long")
    n = sum(l["n"] for l in CG.lines("long") if l["key"] == "stranger")
    assert len(calls) <= n, f"paid looks {len(calls)}, the cost line counts {n}"


def test_rev8b_inr_is_the_most_one_call_can_be_billed():
    """stranger._door calls inr() 'the most it can cost', but the request allows ANSWER + THINK output tokens and inr() prices ANSWER + 1500."""
    from whatifs import stranger as STRG
    s = core.S
    ceiling = round(((90 * s("STRANGER_VIDEO_TOK_S", float) + STRG.IN_TOK) * s("PRICE_GEM_PRO_IN", float)
                     + (STRG.ANSWER + STRG.THINK) * s("PRICE_GEM_PRO_OUT", float)) / 1e6 * s("USD_INR", float), 2)
    assert STRG.inr(90) >= ceiling, f"inr {STRG.inr(90)} < the request's ceiling {ceiling}"


def test_rev8b_self_review_is_paid_once_a_film(monkeypatch):
    """REVIEW1 B3: critique() of a film with no stored verdict pays a critic call; a second _finish of the same film pays it again (no record)."""
    from whatifs import contract as CON, models as M
    asked = []; real = M.ask
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(role) or real(role, system, prompt, **k))
    for _ in range(2): CON.critique({"room": {}, "title": "T"}, "EP209912119902")
    assert asked.count("critic") == 1, asked


def test_rev8b_no_retry_look_during_a_pause(monkeypatch, tmp_path):
    """A pause set while the eye waits 30 s / 90 s: _door asks only the month's room, never manage.paused()."""
    from whatifs import stranger as STRG, models as M
    calls, _ = _looks(monkeypatch, [RuntimeError("Gemini 503: unavailable")])
    gem = M._gemini
    def paused_after_first(*a, **k):
        core.set_setting("PAUSED", "TRUE"); return gem(*a, **k)
    monkeypatch.setattr(M, "_gemini", paused_after_first)
    STRG.look("made.mp4", "P", "T", "EP209912119903", str(tmp_path), kind="long")
    assert len(calls) == 1, f"{len(calls)} paid looks, the engine paused after the first"
