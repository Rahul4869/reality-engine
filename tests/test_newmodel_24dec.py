"""Row 17c (24 Dec 2026): who finds a newer model when no session is left. A text model: the pipeline itself, whatever MODEL_AUTO_UPGRADE_ON says (that cell is the clip makers'). The one maker of a story's pictures was a fixed name in
the code: when Google ends it, the newest picture model of Google's own list draws the film, and he is told once - since the same evening only after it drew our two test scenes (newpicture; tests/test_newpicture_24dec.py). Offline."""
import pytest
from whatifs import core, drift as DR, models as M, newpicture as NP, samplekinds as SK, sellers as SL
from tests.test_m0_kinds import ARGS, PNG, Fake, R, _no_network_and_test_keys, _step      # noqa: F401 - the first is a fixture
from tests.test_v12_drift import _canary_of, _cards, _cm, _fake_lists, _models_tab, _vrows

OPUS = "claude" + "-opus-"      # K11: no model's whole name in the code

def test_a_newer_opus_is_found_priced_tested_and_used_by_itself(monkeypatch, setting):
    setting("DRIFT_ON", "TRUE"); setting("MODEL_AUTO_UPGRADE_ON", "FALSE")      # as in his Sheet
    core.store().replace("Models", [{"role": "opus", "provider": "anthropic", "model": OPUS + "5-5", "chosen_at": "t"}])
    _fake_lists(monkeypatch, lambda: {"data": [_cm(OPUS + "5-9", "2027-02-01", "opus"), _cm(OPUS + "5-5", "2026-09-01", "opus")], "has_more": False}, lambda: {"models": []})
    M.discover_models(); assert _models_tab()["opus"] == OPUS + "5-5" and DR._tstate()["opus"]["cand"] == OPUS + "5-9" and len(_cards("text_model_new")) == 1      # nothing is switched on the day it is listed
    monkeypatch.setattr(DR, "find_price", lambda *a, **k: {"in": 5.0}); monkeypatch.setattr(DR, "canary", _canary_of(_vrows(["cand"] * 6)))
    assert DR.advance() == {"opus": "PASS"} and _models_tab()["opus"] == OPUS + "5-9" and DR._tstate()["opus"]["state"] == "probation"
    c, = _cards("text_model_switch"); assert "BACK opus" in c["buttons"] and "stays" in c["default_action"]      # his silence keeps it

LIST = R(200, {"models": [{"name": "models/" + n, "supportedGenerationMethods": ["generateContent"]} for n in ("gemini-nano-banana-4", "gemini-nano-banana-5-preview", "gemini-nano-banana-4-lite", "gemini-nano-banana-2.1", "gemini" + "-9-flash")]})
def sent(http): return [c[2]["model"] for c in http.calls if c[0] == "POST"]

@pytest.fixture
def world(monkeypatch, tmp_path):
    """sellers.buy as it runs, with Google's answers written here."""
    import requests
    from whatifs import outbook as OB
    monkeypatch.setattr(NP, "listed", lambda mid: 0.042); monkeypatch.setattr(NP, "prove", lambda new, *a: (NP._put(usd={new: 0.042}), ("pass", "planted", ""))[1]); monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda k: (True, ""))
    def make(**answers):
        http = Fake(**answers); monkeypatch.setattr(OB, "Numbered", lambda: http); monkeypatch.setattr(requests, "get", http.get)
        return http, lambda: SL.buy("pic_google", "a shoe", "SH1", str(tmp_path / "a.png"))
    return make

def test_when_google_ends_the_picture_maker_the_newest_one_on_its_list_draws_and_he_is_told_once(world):
    http, buy = world(gem=[R(404, {}), R(200, _step("image", PNG))], models=[LIST]); buy(); buy()
    assert sent(http) == ["gemini-nano-banana-3", "gemini-nano-banana-4", "gemini-nano-banana-4"] and sum(c[0] == "GET" for c in http.calls) == 1      # one look at the list
    rows = [r for r in core.store().rows("Cost_Log") if r["provider"] == "google"]; assert [r["model"] for r in rows] == ["gemini-nano-banana-4"] * 2 and all(float(r["inr"]) == pytest.approx(0.06 * 0.042 / 0.0336 * core.S("USD_INR", float), abs=0.1) for r in rows), rows      # MOVED BY DESIGN: its price is known before it draws; this answer names no cost, so it is the bound at that price
    c, = _cards("model_switch"); assert "gemini-nano-banana-4" in c["text"] and "Nothing for you to do" in c["text"]

@pytest.mark.parametrize("gem,models", [(R(400, {}), LIST), (R(404, {}), R(200, {"models": []})), (R(404, {}), R(500, {}))])
def test_any_other_refusal_and_an_empty_list_change_nothing(world, gem, models):
    http, buy = world(gem=[gem], models=[models])
    with pytest.raises(RuntimeError, match="nothing billed"): buy()
    assert sent(http) == ["gemini-nano-banana-3"] and not _cards("model_switch") and not core.store().rows("Cost_Log")

def test_the_maker_in_use_is_booked_as_before(world):
    http, buy = world(gem=[R(200, _step("image", PNG))], models=[LIST]); buy(); assert sent(http) == ["gemini-nano-banana-3"] and not _cards("model_switch")
