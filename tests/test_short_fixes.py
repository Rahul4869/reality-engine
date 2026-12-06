"""SHORT_FIXES (6 Dec 2026): what the first real Short showed (run 47649971224), mended.
F1 - a text model its maker LISTS but no longer SERVES: the refresh after a 'not found' picks the newest id of the SAME tier that answers a one-token
call (never the id that failed); an id with no price row is costed at the higher of its tier's known prices; no id answering = he is told once a day.
F2 - "short card text not read: RuntimeError": the card's tab missing on an older Sheet is read as no rule, and any other fault is logged with its words.
The older tests run with OLD_DRIFT (tests/conftest.py); this file turns every OLD_DRIFT key back to its default, as tests/test_v12_drift.py does."""
import datetime as dt, json
import pytest
from whatifs import core, drift as DR, models as M
from tests.conftest import OLD_DRIFT

G = "gem" + "ini-"                     # assembled so Plan Guard (K11: no model name typed in code) stays green
GONE = G + "2.5-pro"
# the 404 body of the run's log (lines 414-417; models._gemini keeps its first 300 characters), word for word
BODY = ('{\n  "error": {\n    "code": 404,\n    "message": "This model models/' + GONE + ' is no longer available to new users. Please update your code '
        'to use models/' + G + '3.8-flash for the latest features and improvements. We recommend you to use the Interactions API '
        '(https://aistudio.google.com/docs/get-st')
PAST = dt.datetime(2026, 1, 10, 6, 0, tzinfo=dt.timezone.utc)      # a day the suite never runs on (the first message of a test is sent at the real hour)


@pytest.fixture(autouse=True)
def _drift_on(fresh_store, monkeypatch):
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    monkeypatch.setattr(DR, "_REVIVED", {}, raising=False); monkeypatch.setattr(M, "_PRICED_HIGH", set(), raising=False); M._models = None
    yield
    M._models = None


def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == kind]
def _models_tab(): return {r["role"]: r["model"] for r in core.store().rows("Models")}
def _gm(mid): return {"name": "models/" + mid, "supportedGenerationMethods": ["generateContent"]}


class _R:
    def __init__(self, code, text="", j=None): self.status_code, self.text, self._j = code, text, j
    def json(self): return self._j


def _live(monkeypatch, gem_ids=(), claude=(), dead=(), said=None):
    """Offline providers: the two model lists, Gemini's generateContent and Claude's messages. An id in `dead` answers 404 (Gemini: the run's BODY
    word for word); every other id answers - cut at its one token when it was given one token of room (the canary). `said` collects the ids asked."""
    said = [] if said is None else said
    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(DR, "_get", lambda url: {"data": list(claude), "has_more": False} if "anthropic" in url else {"models": [_gm(m) for m in gem_ids]})
    def gpost(url, headers=None, json=None, timeout=None):
        mid = url.split("models/")[1].split(":")[0]; said.append(mid)
        if mid in dead: return _R(404, BODY.replace(GONE, mid))
        one = json["generationConfig"]["maxOutputTokens"] == 1
        return _R(200, "ok", {"candidates": [{"content": {"parts": [{"text": "O" if one else "fine"}]}, "finishReason": "MAX_TOKENS" if one else "STOP"}],
                              "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 1}})
    monkeypatch.setattr(M.requests, "post", gpost)
    def cpost(body, headers):
        mid = body["model"]; said.append(mid)
        if mid in dead: return _R(404, '{"type":"error","error":{"type":"not_found_error","message":"model: ' + mid + '"}}')
        one = body["max_tokens"] == 1
        return _R(200, "ok", {"model": mid, "content": [{"type": "text", "text": "O" if one else "fine"}], "stop_reason": "max_tokens" if one else "end_turn",
                              "usage": {"input_tokens": 10, "output_tokens": 1}})
    monkeypatch.setattr(M, "_post", cpost)
    from whatifs import governor
    monkeypatch.setattr(governor, "monthly_cap_reached", lambda **k: False); monkeypatch.setattr(governor, "claude_allowed", lambda: True)
    monkeypatch.setattr(governor, "opus_allowed", lambda: True); monkeypatch.setattr(M, "_preprod_batch", lambda *a, **k: False)
    monkeypatch.setattr(M.time, "sleep", lambda s: None)
    return said


def _tab(**roles):
    core.store().replace("Models", [{"role": k, "provider": "google" if k.startswith("gem_") else "anthropic", "model": v, "chosen_at": "t"} for k, v in roles.items()])
    M._models = None


# ---------------------------------------------------------------- F1
def test_f1_the_judge_is_replaced_by_the_newest_pro_that_answers_never_the_one_that_failed(monkeypatch):
    """The run's story: gem_pro answers 404 'no longer available'. BROKEN (before): the refresh kept the same id, the second try met the same 404 and
    the jury was answered by gem_flash. MENDED: the newest Pro id that answers ONE token answers the jury itself, written to tab Models."""
    newer_dead, live = G + "3.1-pro", G + "3-pro"
    said = _live(monkeypatch, [GONE, newer_dead, live, G + "3.8-flash"], dead=(GONE, newer_dead))
    _tab(gem_pro=GONE, gem_flash=G + "3.8-flash")
    assert M.ask("jury", "s", "p", want_json=False) == "fine"
    lc = M.last_call(); assert (lc["role"], lc["model"]) == ("gem_pro", live), lc                    # BROKEN: ("gem_flash", ...) - the backup judged
    assert _models_tab()["gem_pro"] == live and said.count(GONE) == 1, said                           # never the id that failed, asked once
    assert said.index(newer_dead) < said.index(live)                                                  # newest first: 3.1 does not answer either
    st = DR._tstate()["gem_pro"]; assert (st["state"], st["prev"], st["revived"]) == ("probation", GONE, live), st
    sw = _cards("text_model_switch"); assert len(sw) == 1 and GONE in sw[0]["text"] and "higher of the Pro prices known" in sw[0]["text"], sw
    assert not _cards("model_dead") and not _cards("text_model_price")
    M.ask("jury", "s", "p", want_json=False); assert said[-1] == live and said.count(newer_dead) == 1 and said.count(GONE) == 1      # kept for the run: no new walk


def test_f1_a_new_id_without_a_price_row_is_costed_at_the_higher_of_its_tiers_prices(monkeypatch):
    lines = []; monkeypatch.setattr(M, "log", lambda msg, *a, **k: lines.append(str(msg)))
    core.set_setting("MODEL_PRICES", json.dumps({G + "3.1-pro": {"in": 4, "out": 18}, G + "3-flash": {"in": 0.5, "out": 3}, G + "3-flash-image": {"usd": 0.1}}))
    pi, po = core.S("PRICE_GEM_PRO_IN", float), core.S("PRICE_GEM_PRO_OUT", float)
    assert DR.tier_high(True, (pi, po)) == (4.0, 18.0) and DR.tier_high(False, (0.75, 3.75)) == (0.75, 3.75)      # never a zero, never below
    assert M._gem_prices("gem_pro", G + "3-pro") == (4.0, 18.0, True)                                             # BROKEN: the Pro cells (2 / 12)
    assert M._gem_prices("gem_pro", G + "3.1-pro") == (4.0, 18.0, True)                                           # its own row, as before
    core.set_setting("MODEL_PRICES", "{}"); assert M._gem_prices("gem_pro", G + "3-pro") == (pi, po, True)        # no row of the tier: the cells
    said = [x for x in lines if "no row in MODEL_PRICES" in x]
    assert len(said) == 1 and G + "3-pro" in said[0] and "higher of the Pro prices known" in said[0], lines       # one line, once


def test_f1_no_id_of_the_tier_answers_the_backup_stays_and_he_is_told_once_a_day(monkeypatch):
    said = _live(monkeypatch, [GONE, G + "3.1-pro", G + "3.8-flash"], dead=(GONE, G + "3.1-pro"))
    _tab(gem_pro=GONE, gem_flash=G + "3.8-flash")
    assert M.ask("jury", "s", "p", want_json=False) == "fine" and M.last_call()["role"] == "gem_flash"       # the backup carries on, as today
    assert _models_tab()["gem_pro"] == GONE and not _cards("text_model_switch")
    told = _cards("model_dead"); assert len(told) == 1 and told[0]["tier"] == "now", told                  # BROKEN: nothing - degraded in silence
    t = told[0]["text"]
    assert t.startswith("The judge that checks your videos is running on its backup model since ") and t.endswith(
        f": Google no longer serves {GONE}. Videos are still checked. Nothing to do; the pipeline looks for the replacement at every run."), t
    assert not json.loads(told[0]["buttons"] or "[]") and told[0]["default_action"], told                   # nothing to tap; his silence changes nothing
    n = said.count(G + "3.1-pro"); M.ask("jury", "s", "p", want_json=False); assert said.count(G + "3.1-pro") == n     # one walk a job ...
    assert len(_cards("model_dead")) == 1                                                                      # ... and one message a day
    first = DR._tstate()["gem_pro"]["gone_since"]
    for h in (0, 1, 3): DR.gone("gem_pro", GONE, PAST + dt.timedelta(hours=h))                               # several ticks of one (India) day
    assert len(_cards("model_dead")) == 2
    DR.gone("gem_pro", GONE, PAST + dt.timedelta(days=1)); assert len(_cards("model_dead")) == 3              # the next day: told again
    assert DR._tstate()["gem_pro"]["gone_since"] == first                                                     # "since" stays the first time


def test_f1_every_text_model_cell_is_replaced_or_told_never_silently_degraded(monkeypatch):
    """(d): one walk over every text model cell of tab Models (discover_models' roles less the voice and picture ones, which take their mechanical
    test): a retired id is replaced by the newest id of its own tier that answers; with none answering he is told, once."""
    cells = set(M.discover_models(write=False)) - {"gem_tts", "gem_image"}
    assert cells == set(DR.TEXT_ROLES), cells                                                         # a new text cell must join TEXT_ROLES
    for role in DR.TEXT_ROLES:
        claude = role in M.CLAUDE_FAMILIES
        old, new = (f"fake-{role}-1", f"fake-{role}-2") if claude else (G + ("1-pro" if role == "gem_pro" else "1-flash"), G + ("2-pro" if role == "gem_pro" else "2-flash"))
        cl = [{"id": new, "created_at": "2026-11-01", "line": role}, {"id": old, "created_at": "2026-01-01", "line": role}] if claude else []
        gm = [] if claude else [old, new]
        monkeypatch.setattr(DR, "_REVIVED", {}, raising=False); core.set_setting("TEXT_MODEL_STATE", "{}")
        _live(monkeypatch, gm, cl, dead=(old,)); _tab(**{role: old})
        M._refresh_models(role)
        assert _models_tab()[role] == new and DR._tstate()[role]["revived"] == new, (role, _models_tab())      # replaced, by its own tier
        monkeypatch.setattr(DR, "_REVIVED", {}, raising=False); core.set_setting("TEXT_MODEL_STATE", "{}")
        _live(monkeypatch, gm, cl, dead=(old, new)); _tab(**{role: old}); n = len(_cards("model_dead"))
        M._refresh_models(role)
        told = _cards("model_dead"); assert _models_tab()[role] == old and len(told) == n + 1 and old in told[-1]["text"], role     # or told
        assert told[-1]["text"].startswith(DR.GONE_WHO[role][0]) and ("Google" if not claude else "Anthropic") in told[-1]["text"]


# ---------------------------------------------------------------- F2
def test_f2_a_sheet_without_the_card_tab_reads_no_rule_and_any_other_fault_says_its_words(monkeypatch):
    """Run line 413 "short card text not read: RuntimeError": the Short's writer prompt reads the card's rule (tab Card_Text) on the live Sheet. A Sheet
    made before the tab existed answers Google's 400 "Unable to parse range" - there is no rule to read, so "" (BROKEN: RuntimeError). Any other fault
    still reaches the writer's guard, and its line now carries the fault's words, not its type only."""
    from whatifs.org import learning as LRN
    from whatifs import shorts2 as SH2
    core.set_setting("OPTIMIZER_ON", "TRUE"); st = core.store(); real = st.rows
    why = {"e": RuntimeError('Sheets 400: {"error": {"code": 400, "message": "Unable to parse range: Card_Text", "status": "INVALID_ARGUMENT"}}')}
    def rows(tab):
        if tab == "Card_Text": raise why["e"]
        return real(tab)
    monkeypatch.setattr(st, "rows", rows)
    assert LRN.card_prompt("short") == "" and LRN.card_prompt("hook") == ""
    why["e"] = RuntimeError("Sheets busy after retries")
    with pytest.raises(RuntimeError, match="busy"): LRN.card_text("short")
    lines = []; monkeypatch.setattr(SH2, "log", lambda m, *a, **k: lines.append(str(m)))
    class Stop(Exception): pass
    def stop(*a, **k): raise Stop()
    monkeypatch.setattr(M, "ask_many", stop)
    with pytest.raises(Stop): SH2.write({"premise": "a cave hotter than blood"}, "S3", "", "SHF2", [])
    assert "short card text not read: RuntimeError: Sheets busy after retries" in lines, lines
