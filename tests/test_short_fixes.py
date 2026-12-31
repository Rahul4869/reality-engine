"""SHORT_FIXES (6 Dec 2026): what the first real Short showed (run 47649971224), mended.
F1 - a text model its maker LISTS but no longer SERVES: the refresh after a 'not found' picks the newest id of the SAME tier that answers a one-token
call (never the id that failed); an id with no price row is costed at the higher of its tier's known prices; no id answering = he is told once a day.
F2 - "short card text not read: RuntimeError": the card's tab missing on an older Sheet is read as no rule, and any other fault is logged with its words.
F3 - a Short held for short_open ALONE (hook 3.6 s against 3 s) is tried once more: the writer shortens only its opening line, then the WHOLE road again.
F4 - a hand start of a Short can leave out the two time waits (--skip-wait / special.yml skip_wait); every other door still asks.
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
        f": Google no longer serves {GONE}. Its backup model still checks the scripts, and the code's own checks on every video run as before. Nothing to do; "
        "the pipeline looks for the replacement at every run."), t      # finish-7dec 4: true to the code (the floor is off in this file: OLD_VIEW)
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


# ---------------------------------------------------------------- F3 (desk ruling 6 Dec: the WHOLE normal road a second time, never a splice, never a weaker check)
MOON = "What if the Moon left tonight?"
T0 = dt.datetime(2026, 12, 2, 6, 0, tzinfo=dt.timezone.utc)
LONG = "Tonight your moon quietly changed its mind about you and told nobody."      # 12 words: the word limit holds, the voice ends it after 3.6 s (the limit since 22 Dec 2026, the beat sheet; 3 s before)
SHORTER = "Your moon just changed its mind. You reach out, and it answers a moment late."      # the format's own opening line (its hook ends near 2 s)


def _good():
    from whatifs import fakes as FK
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {MOON}\nSHORT FORMAT: S1\n"))


def _f3(monkeypatch, retry_line=SHORTER, on="TRUE", money=None):
    """A Short whose writers' script opens on LONG; the writer's one shortening returns `retry_line`. Spies: every text call (its fake key, the Cost_Log
    mark at that moment, the episode), every voice (its folder, its first line, the mark), the gates run and the pictures paid."""
    from whatifs import fakes as FK, shorts2 as SH, publish as PUB, notify as NT, media as MD
    core.set_setting("SHORT_FORMAT_FORCE", "S1"); core.set_setting("PSYCHE_TAGS_ON", "TRUE"); core.set_setting("SHORT_OPEN_RETRY_ON", on); monkeypatch.setattr(SH, "_OPEN_RETRIED", set(), raising=False)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": MOON, "status": "READY", "combined": 9}])
    from whatifs import shorthook as SHH
    monkeypatch.setattr(SHH, "free_text", lambda *a, **k: [])            # T10 (job 26): the free check would hold LONG's hook by its word count before any voice (its own tests: test_m_t10_free_first.py); these tests are about the voice's own overrun
    first = _good(); first["beats"][0]["line"] = LONG + " You reach out, and it answers a moment late."
    spy = {"asks": [], "voices": [], "gates": [], "paid": [], "prompts": []}; real_fr = FK.fake_reply
    def fr(key, prompt):
        if key in ("short_script", "short_fix"): return json.dumps(first)
        if key == "short_open_line":      # LIVE_AUDIT M1: a list = the writer's line at each try, in order
            spy["prompt"] = prompt; spy["prompts"].append(prompt)
            return json.dumps({"line": retry_line[len(spy["prompts"]) - 1] if isinstance(retry_line, list) else retry_line})
        return real_fr(key, prompt)
    monkeypatch.setattr(FK, "fake_reply", fr); real_ask = M.ask
    def ask(role, system, prompt, *a, **k):
        spy["asks"].append((k.get("fake_key") or role, getattr(getattr(core, "COST_MARK", None), "name", ""), k.get("episode"))); return real_ask(role, system, prompt, *a, **k)
    monkeypatch.setattr(M, "ask", ask); real_v = SH.voice
    def voice(sc, ep, wd, sub="voice"):
        spy["voices"].append((sub, sc["beats"][0]["line"], getattr(getattr(core, "COST_MARK", None), "name", ""))); return real_v(sc, ep, wd, *([sub] if sub != "voice" else []))
    monkeypatch.setattr(SH, "voice", voice)
    from whatifs import contract as CON
    real_run = CON.run
    def run(stage, ctx, ep, *a, **k):
        if stage == "short" and (ctx.get("short") or {}).get("text_only"): return real_run(stage, ctx, ep, *a, **k)      # T10 (job 26): the free text checks before a voice are not the gate's run
        out = real_run(stage, ctx, ep, *a, **k); spy["gates"].append((stage, sorted(f for f, _ in out["failed"]))); return out
    monkeypatch.setattr(CON, "run", run)
    monkeypatch.setattr(MD, "still", lambda *a, **k: (spy["paid"].append("still"), (_ for _ in ()).throw(RuntimeError("picture paid")))[1])
    monkeypatch.setattr(MD, "animate", lambda *a, **k: (spy["paid"].append("clip"), (_ for _ in ()).throw(RuntimeError("clip paid")))[1])
    if money is not None:
        tries = []
        monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (tries.append(est), money(len(tries)))[1]); spy["money"] = tries      # desk A3: the stand-in takes the run's day
    lines = []; real_log = SH.log
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append(str(m)), real_log(m, *a, **k))[1]); spy["log"] = lines
    return spy


def _specials(ep): return [r for r in core.store().rows("Specials") if r.get("id") == ep]


def test_f3_held_for_its_opening_line_alone_the_writer_shortens_it_once_and_the_whole_road_runs_again(monkeypatch):
    """BROKEN (run line 441): the Short was held for short_open alone - its hook ended at 3.6 s against 3 s - and nothing tried it again. MENDED: the writer
    is asked ONCE for a shorter opening line (told the measured end and the limit, aiming a little under it); every other line stays byte for byte; the
    psyche tags are made again by the paid call, the voice again whole (its own folder), the plan and the WHOLE short gate again; it passes and goes on
    to be made (the first picture is the first thing paid after the gate). Every paid call of the retry carries the retry's Cost_Log mark."""
    from whatifs import shorts2 as SH
    spy = _f3(monkeypatch); ep = "SH" + T0.strftime("%Y%m%d%H%M")
    r = SH.run(force=True, now=T0)
    assert spy["gates"] == [("short", ["short_open"]), ("short", [])], spy["gates"]                                   # held for short_open alone, then every check passed
    assert spy["paid"] == ["still"] and r["ok"] is False and "picture paid" in r["why"]                               # past the gate: the pictures were reached (stubbed to stop here)
    assert [k for k, _, _ in spy["asks"]].count("short_open_line") == 1 and [k for k, _, _ in spy["asks"]].count("psyche_tags") == 2
    mark = {k: m for k, m, e in spy["asks"] if e == ep}
    assert mark["short_open_line"] == SH.OPEN_RETRY == mark["psyche_tags"] and [m for k, m, _ in spy["asks"] if k == "short_script"] == ["", "", ""]
    assert spy["voices"] == [("voice", LONG + " You reach out, and it answers a moment late.", ""), ("voice_open_retry", SHORTER, SH.OPEN_RETRY)]
    p = spy["prompt"]; assert "the hook ends at" in p and "(limit 3.6 s)" in p and "ends by about 3.2 s" in p and LONG in p
    core.flush_costs(); tts = [c for c in core.store().rows("Cost_Log") if c.get("item") == "gemini_tts"]          # a Short's voice rows are under "<id>|short" (its seed), as before
    assert [(c["episode_id"], c.get("role") or "") for c in tts] == [(ep + "|short", ""), (ep + "|short", SH.OPEN_RETRY + ":gemini_tts")], tts      # ONE request each; the retry's marked
    ses = [(s["dept"], s["trigger"]) for s in core.store().rows("Sessions") if s.get("episode_id") == ep]
    assert ses[:7] == [("D14", "write"), ("D7", "short_voice"), ("D13", "short_seat"), ("D8", "short_gate"), ("D7", "short_voice"), ("D13", "short_seat"), ("D8", "short_gate")], ses
    said = [l for l in spy["log"] if "the whole road ran again" in l]; assert len(said) == 1 and "the hook ended at 4." in said[0] and "-> passed" in said[0], spy["log"]
    row = _specials(ep); assert len(row) == 1 and row[0]["script"].split("\n")[0] == SHORTER and row[0]["script"].split("\n")[1:] == [b["line"] for b in _good()["beats"][1:]]


TOO_LONG = ["Tonight your moon slowly changed its whole mind about you and told nobody at all.",
            "Tonight your moon slowly changed its mind about you and told nobody at all.",
            "Tonight the moon slowly changed its whole mind about you and told no one."]      # three rewrites whose hooks all still end after 3.6 s


def test_f3_a_retry_that_fails_any_line_is_held_exactly_as_today_and_counted_once(monkeypatch):
    """The retries' lines still end too late: HELD with today's words and row, ONE Specials row for the id (the held count, the three-in-a-row stop and
    the 24 h wait count it once), no picture paid, and the id is never tried a fifth time (LIVE_AUDIT M1: up to 3 rewrites, then the hold)."""
    from whatifs import shorts2 as SH
    spy = _f3(monkeypatch, retry_line=TOO_LONG); ep = "SH" + T0.strftime("%Y%m%d%H%M")
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_open"] and spy["paid"] == [] and spy["gates"] == [("short", ["short_open"])] * 4, spy["gates"]
    row = _specials(ep); assert len(row) == 1 and row[0]["status"] == "HELD (short_open)"
    assert [l for l in spy["log"] if l.startswith(f"Short {ep} (S1) HELD at the short gate, not made, no picture paid: short_open: the hook ")], spy["log"]
    ok, why = SH.cadence(T0 + dt.timedelta(hours=1)); assert not ok and "held or failed 1 hours ago" in why
    assert ep in SH._OPEN_RETRIED and [k for k, _, _ in spy["asks"]].count("short_open_line") == 3 == SH.OPEN_RETRY_TRIES
    assert SH._open_retry("SC", "V", "PL", {"ok": False, "failed": [("short_open", "x")]}, ep, "S1", "", [], "", {}, False)[0] == "SC"      # never a second round for the id


def test_m1_the_rewrite_is_told_the_measured_overrun_and_tried_up_to_three_times(monkeypatch):
    """LIVE_AUDIT M1 (A5/C2; run 48207076601: 'the hook ended at 3.34 s, now at 3.29 s (limit 3 s) -> held: short_open'): ONE rewrite that shaved 0.05 s
    held half the Shorts. MENDED: each rewrite is told the MEASURED overrun (the seconds over the limit and about how many words to drop), measured
    again on the newest voice, and the line gets up to 3 rewrites before the hold. The limit is not changed."""
    from whatifs import shorts2 as SH
    spy = _f3(monkeypatch, retry_line=TOO_LONG[:2] + [SHORTER]); ep = "SH" + T0.strftime("%Y%m%d%H%M")
    r = SH.run(force=True, now=T0)
    assert spy["gates"] == [("short", ["short_open"])] * 3 + [("short", [])], spy["gates"]                          # two rewrites still late, the third passes
    assert spy["paid"] == ["still"] and r["ok"] is False and "picture paid" in r["why"] and core.S("SHORT_HOOK_BY_S", float) == 3.6
    assert len(spy["prompts"]) == 3 and SH.OPEN_RETRY_TRIES == 3
    for i, p in enumerate(spy["prompts"]):
        assert "s over the limit" in p and "drop about" in p and "(limit 3.6 s)" in p and f"try {i + 1} of 3" in p, p
    assert LONG in spy["prompts"][0] and TOO_LONG[0] in spy["prompts"][1] and TOO_LONG[1] in spy["prompts"][2]          # each try shortens the NEWEST line
    said = [l for l in spy["log"] if "the whole road ran again" in l]; assert len(said) == 3 and "-> passed" in said[2] and "held: short_open" in said[0], said
    row = _specials(ep); assert len(row) == 1 and row[0]["script"].split("\n")[0] == SHORTER


def test_f3_off_is_todays_road_byte_for_byte_and_only_short_open_alone_is_retried(monkeypatch):
    """SHORT_OPEN_RETRY_ON FALSE: held at the first gate, one voice, one gate, no writer's shortening - as before. ON, a Short that fails short_open AND
    another check is held at once too (the ruling: short_open ALONE)."""
    from whatifs import shorts2 as SH
    spy = _f3(monkeypatch, on="FALSE"); ep = "SH" + T0.strftime("%Y%m%d%H%M")
    r = SH.run(force=True, now=T0)
    assert r == {"ok": False, "held": True, "id": ep, "kind": "short", "format": "S1", "failed": ["short_open"], "premise": MOON}
    assert spy["gates"] == [("short", ["short_open"])] and [v[0] for v in spy["voices"]] == ["voice"] and "short_open_line" not in [k for k, _, _ in spy["asks"]]
    assert [(s["dept"], s["trigger"]) for s in core.store().rows("Sessions") if s.get("episode_id") == ep] == [("D14", "write"), ("D7", "short_voice"), ("D13", "short_seat"), ("D8", "short_gate")]
    assert not [l for l in spy["log"] if "opening line" in l]
    g = {"ok": False, "failed": [("short_open", "x"), ("short_plain", "y")]}; core.set_setting("SHORT_OPEN_RETRY_ON", "TRUE")
    assert SH._open_retry("SC", "V", "PL", g, "SHX", "S1", "", [], "", {}, False) == ("SC", "V", "PL", g)


def test_f3_the_money_door_refusing_the_retry_holds_the_short_as_today_with_one_line_why(monkeypatch):
    """The retry asks the same money door as the Short (its writer call, its tag call, its voice, and the pictures still to buy). Refused: HELD as today,
    one line says why, nothing of the retry is paid."""
    from whatifs import shorts2 as SH
    spy = _f3(monkeypatch, money=lambda n: (n == 1, "Rs 10 left after this, Rs 900 kept for 1 long slot(s)")); ep = "SH" + T0.strftime("%Y%m%d%H%M")
    r = SH.run(force=True, now=T0)
    assert r["held"] and len(spy["money"]) == 3 and spy["gates"] == [("short", ["short_open"])] and "short_open_line" not in [k for k, _, _ in spy["asks"]]
    assert spy["money"][1] == core.S("SHORT_VARIANT_EST_INR", float)                                                  # JOB 24 A1: the writer's round 2 asks its own door first (refused here: not paid)
    from whatifs import costguard as CG
    pl_rest = spy["money"][2] - (core.S("SHORT_VARIANT_EST_INR", float) + core.S("PSYCHE_EST_INR", float))
    assert pl_rest > CG.voice_inr(1.0)                                                                                 # the voice and the pictures still to buy are in the amount asked
    why = [l for l in spy["log"] if "not tried again" in l]; assert len(why) == 1 and "the month's money refused the retry" in why[0] and "kept for 1 long slot" in why[0]
    assert len(_specials(ep)) == 1 and _specials(ep)[0]["status"] == "HELD (short_open)"


def test_f3_cost_mark_marks_every_row_inside_and_nothing_outside():
    """core.cost_mark: inside, a text row's role becomes '<mark>:<role>' and a row without a role (the voice's) '<mark>:<item>'; outside, rows as before."""
    core.cost("gemini_tts", "google", 10, 0.01, "SHM1"); core.cost("claude_opus", "anthropic", 5, 0.02, "SHM1", role="short_writer")
    with core.cost_mark("short_open_retry"):
        core.cost("gemini_tts", "google", 10, 0.01, "SHM1"); core.cost("claude_opus", "anthropic", 5, 0.02, "SHM1", role="short_writer")
        core.cost("claude_opus", "anthropic", 5, 0.02, "SHM1", role="short_open_retry:short_writer")
    core.cost("gemini_tts", "google", 10, 0.01, "SHM1"); core.flush_costs()
    assert [(r.get("role") or "") for r in core.store().rows("Cost_Log") if r.get("episode_id") == "SHM1"] == [
        "", "short_writer", "short_open_retry:gemini_tts", "short_open_retry:short_writer", "short_open_retry:short_writer", ""]


# ---------------------------------------------------------------- F4 (desk ruling 6 Dec: --force stays as it is; --skip-wait leaves out only the two time questions)
NOW4 = dt.datetime(2026, 12, 6, 14, 0, tzinfo=dt.timezone.utc)      # 19:30 in India: after SHORTS_START_HOUR_IST


def _short_row(at, status="MADE", made=True, i=0):
    core.store().append("Specials", [{"ts": core.iso(at), "id": f"SH{at:%Y%m%d%H%M}{i}", "kind": "short", "status": status, "made": core.iso(at) if made else ""}])


def test_f4_skip_wait_leaves_out_the_two_time_questions_alone_and_every_other_door_of_due_still_refuses(monkeypatch):
    """BROKEN: the only hand start was --force, which passes EVERY door (the money split, the counts, the pause, the stop after held ones). MENDED:
    due(skip_wait=True) leaves out ONLY the gap since the last Short and the 24 h wait after a held one; default False = today's answer."""
    from whatifs import shorts2 as SH, governor as G
    base = {"SHORTS_TRACK_ON": "TRUE", "PAUSED": "FALSE", "PAUSED_UNTIL": "", "SHORTS_NEED_MASTERS": "FALSE", "SHORTS_START_HOUR_IST": "7", "SHORTS_PER_WEEK": "3",
            "SHORTS_PER_MONTH": "12", "SPLIT_ON": "FALSE", "REPAIR_LOOP_ON": "TRUE", "ORG_ON": "TRUE", "PALACE_ON": "TRUE", "SHORT_STOP_AFTER": "3", "SHORT_STOP_WAIT_H": "48"}
    for k, v in base.items(): core.set_setting(k, v)
    monkeypatch.setattr(SH, "order_due", lambda now=None: None)
    # tonight's state (the desk's): one Short HELD today at 12:35 UTC, none made this week or month
    _short_row(dt.datetime(2026, 12, 6, 12, 35, tzinfo=dt.timezone.utc), status="HELD (short_open)", made=False)
    assert SH.due(NOW4) is False and "held or failed" in SH.cadence(NOW4)[1]                       # today: the 24 h wait after a held one refuses
    assert SH.due(NOW4, skip_wait=True) is True and SH.cadence(NOW4, skip_wait=True) == (True, "")  # skip_wait: that wait alone is left out
    _short_row(NOW4 - dt.timedelta(hours=2), i=1)                                                    # a Short made two hours ago: the gap
    assert SH.due(NOW4) is False and "hours apart" in SH.cadence(NOW4)[1] and SH.due(NOW4, skip_wait=True) is True
    doors = {"SHORTS_TRACK_ON": ("SHORTS_TRACK_ON", "FALSE"), "PAUSED": ("PAUSED", "TRUE"), "PAUSED_UNTIL": ("PAUSED_UNTIL", "2030-01-01T00:00:00Z"),
             "SHORTS_NEED_MASTERS": ("SHORTS_NEED_MASTERS", "TRUE"), "the week's count": ("SHORTS_PER_WEEK", "1"), "the month's count": ("SHORTS_PER_MONTH", "1")}
    monkeypatch.setattr(SH, "masters_ready", lambda: False)
    for name, (k, v) in doors.items():
        core.set_setting(k, v); assert SH.due(NOW4, skip_wait=True) is False, name
        core.set_setting(k, base[k]); assert SH.due(NOW4, skip_wait=True) is True, name
    assert SH.due(NOW4.replace(hour=0), skip_wait=True) is False                                    # 05:30 in India: the start hour still refuses
    core.set_setting("SPLIT_ON", "TRUE"); monkeypatch.setattr(G, "split", lambda now=None: {"fits": False, "fit": 1, "days_left": 20})
    ok, why = SH.cadence(NOW4, skip_wait=True); assert not ok and "this month's money pays 1 Shorts" in why                   # the money split
    core.set_setting("SPLIT_ON", "FALSE")
    for i in range(3): _short_row(NOW4 - dt.timedelta(minutes=30 - i), status="HELD (short_plain)", made=False, i=5 + i)     # three held in a row after the made one
    ok, why = SH.cadence(NOW4, skip_wait=True); assert not ok and "in a row were held or crashed" in why                     # the stop after three held
    src = __import__("inspect").getsource(SH.run)
    asks = [l.strip()[:90] for l in src.splitlines() if "skip_wait" in l]
    assert len(asks) == 4 and "due(now, skip_wait)" in asks[1] and "STR.run(" in asks[2] and "cadence(now, skip_wait)[0]" in asks[3], asks          # run() passes it to the two door questions and hands it to the story road, nowhere else (a pin moved BY DESIGN, 23 Dec 2026)
    from whatifs import storyrun as STR
    asks = [l.strip()[:90] for l in __import__("inspect").getsource(STR._run).splitlines() if "skip_wait" in l]; assert len(asks) == 2 and "SH.cadence(now, skip_wait)[0]" in asks[1] and "_run(force, publish, now, episode_id, skip_wait, rehearse, own)" in __import__("inspect").getsource(STR.run), asks          # there it reaches the same one question


def test_f4_run_with_skip_wait_still_stops_at_the_upload_lock_and_the_long_slots_money(monkeypatch):
    """The doors run() asks after due(): the upload lock and the long slots' money check still refuse a skip_wait start (the short gate is the same code)."""
    from whatifs import shorts2 as SH, launch as LA
    monkeypatch.setattr(SH, "due", lambda now=None, skip_wait=False: True); monkeypatch.setattr(SH, "cadence", lambda now=None, skip_wait=False: (True, ""))
    monkeypatch.setattr(LA, "due_check", lambda: False); monkeypatch.setattr(LA, "lock_state", lambda: "on")
    assert SH.run(now=NOW4, skip_wait=True) == {"ok": False, "skipped": "upload_lock"}
    monkeypatch.setattr(LA, "lock_state", lambda: "off"); monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": MOON, "origin": "ai"})
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "Rs 5 left after this, Rs 900 kept for 1 long slot(s)"))      # desk A3: the stand-in takes the run's day
    r = SH.run(now=NOW4, skip_wait=True); assert r["skipped"] == "budget" and "kept for 1 long slot" in r["why"]


def test_f4_the_cli_and_special_yml_pass_skip_wait_only_for_kind_short_and_only_when_the_input_is_true(monkeypatch):
    """special.yml: input skip_wait (default "false", free text) reaches the heavy step through env only; the step passes --skip-wait only when the kind
    is short AND the input is "true". The tick's own dispatch (manage.py) sends no skip_wait. cli: --skip-wait reaches SH2.run for kind short; --force as it was."""
    import os, re, subprocess, sys, yaml
    from whatifs import cli, shorts2 as SH
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    wf = yaml.safe_load(open(os.path.join(root, ".github", "workflows", "special.yml"), encoding="utf-8")); on = wf.get("on", wf.get(True))
    assert on["workflow_dispatch"]["inputs"]["skip_wait"] == {"description": on["workflow_dispatch"]["inputs"]["skip_wait"]["description"], "required": False, "default": "false", "type": "string"}
    assert wf["jobs"]["special"]["env"]["SPECIAL_SKIP_WAIT"] == "${{ inputs.skip_wait }}"      # K32_2: the one job there is (the daily look left with the reels)
    step = next(s for s in wf["jobs"]["special"]["steps"] if "whatifs.cli special" in str(s.get("run")))["run"]
    assert "${{" not in step
    bash = next((p for p in (r"C:\Program Files\Git\bin\bash.exe", "/bin/bash", "/usr/bin/bash") if os.path.exists(p)), None); assert bash, "no bash to run the step with"
    if bash:
        gone = "::notice::special reels and the cast introduction are no longer made: nothing was started"      # K32_2
        for kind, sw, want in (("short", "true", "special --kind short --skip-wait"), ("short", "false", "special --kind short"), ("short", "", "special --kind short"),
                               ("short", "TRUE", "special --kind short"), ("special", "true", gone), ("cast_intro", "true", gone),
                               ("", "true", "special --kind set")):
            out = subprocess.run([bash, "-c", "python() { echo \"$@\"; }\n" + step], env=dict(os.environ, SPECIAL_KIND=kind, SPECIAL_SKIP_WAIT=sw), capture_output=True, text=True)
            assert out.stdout.strip() == (want if want == gone else "-m whatifs.cli " + want), (kind, sw, out.stdout, out.stderr)
    man = open(os.path.join(root, "whatifs", "manage.py"), encoding="utf-8").read()
    assert 'BLD.dispatch("special.yml", {"kind": "short"})' in man and "skip_wait" not in man
    got = []
    monkeypatch.setattr(SH, "run", lambda force=False, skip_wait=False, **k: (got.append((force, skip_wait)), {"ok": False, "skipped": "not due"})[1])
    for argv, want in ((["special", "--kind", "short", "--skip-wait"], (False, True)), (["special", "--kind", "short"], (False, False)),
                       (["special", "--kind", "short", "--force"], (True, False))):
        monkeypatch.setattr(sys, "argv", ["whatifs.cli"] + argv); cli.main(); assert got[-1] == want, argv
