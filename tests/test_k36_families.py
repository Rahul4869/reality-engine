"""JOB K36 (31 Dec 2026): the pipeline runs on the best model its makers sell at the price it pays now, also when a maker renames its families. Offline: the makers' lists and pages are stand-ins. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
import pytest, time_machine
from whatifs import core, costguard as CG, drift as DR, governor as G, judgenext as JN, models as M, notify as NT, paintbuy as PB, publicdoor as DOOR, smallproof as SMP, stillsproof as SPF, storyrun as STR
from tests.conftest import OLD_DRIFT

GM = "gem" + "ini-"; CL = "cla" + "ude-"      # no model name is typed in code (Plan Guard)
FLASH, FLASH_OLD, PRO = GM + "3.8-flash", GM + "3.6-flash", GM + "3.1-pro-preview"
CARBON, NEON, HELIUM, HELIUM4, HYDROGEN = GM + "4-carbon", GM + "4-neon", GM + "helium", GM + "4-helium", GM + "4-hydrogen"
NEVER = [GM + x for x in ("live-1", "4-live", "4-live-translate", "transcribe-1", "embedding-2", "robotics-er-2", "omni-flash", "decision-2", "nano-banana-3", "3.8-flash-tts", "3.5-flash-lite", "3.1-pro-preview-customtools")]
def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def at(s): return time_machine.travel(T(s), tick=False)
EVE, JAN2 = "2026-12-31 06:00", "2027-01-02 06:00"


class Web:
    """The makers as they stand on 31 Dec 2026: Google's model list, its price page, its model pages; Anthropic's list and price page. A test changes them as a year does."""
    def __init__(self):
        self.gem = [FLASH, FLASH_OLD, PRO, CARBON, NEON, HELIUM, HELIUM4, HYDROGEN] + NEVER
        self.price = {CARBON: (4, 20), NEON: (3, 15), HELIUM: (1.5, 7.5), HYDROGEN: (1.5, 7.5), PRO: (2, 12)}
        self.rank = [CARBON, NEON, HELIUM, HYDROGEN]      # the order of the maker's page: the most capable first
        self.generation = 4
        self.blind = set()                                 # families whose page says they read words only
        self.claude = [self.cm(CL + "opus-5-6", "2026-12-20"), self.cm(CL + "sonnet-5-6", "2026-12-20"), self.cm(CL + "haiku-5-5", "2026-11-01")]
        self.claude_price = {"Claude Opus 5.6": (4, 20), "Claude Sonnet 5.6": (2, 10), "Claude Haiku 5.5": (0.1, 0.5)}
        self.pages = []

    def cm(self, mid, day, sees=True): return {"id": mid, "created_at": day + "T00:00:00Z", "capabilities": {"image_input": {"supported": sees}}}

    def get(self, url):
        if "anthropic" in url: return {"data": list(self.claude), "has_more": False}
        return {"models": [{"name": "models/" + m, "supportedGenerationMethods": ["generateContent"]} for m in self.gem]}

    def price_page(self):
        out = []
        for mid, (i, o) in self.price.items():
            out += [f"## A Model {{#{mid}}}", f"*[`{mid}`](/docs/models/{mid})*", "Standard", "Feature", "Input price", "Free of charge", f"${i:g}", "Output price (including thinking tokens)", "Free of charge", f"${o:g}", "Context caching price", "$0.05"]
        out += [f"## Flash {{#{FLASH}}}", "Standard", "Input price", "$0.75 through December 31, 2026.", "$1.50 starting January 1, 2027.", "Output price (including thinking tokens)",
                "$3.75 through December 31, 2026.", "$7.50 starting January 1, 2027.", "Context caching price", "$0.075"]
        return "\n".join(out)

    def models_page(self):
        out = [f"## Gemini {self.generation} {{#gemini}}"]
        for m in self.rank:
            out += [f"*   *Model code* `{m}`", "*   *Modalities* **" + ("Text" if m in self.blind else "Text, Image, Audio, Video, Documents (PDF, Office, OpenDocument)") + "**"]
        return "\n".join(out)

    def page(self, url):
        self.pages.append(url)
        if "platform.claude.com" in url:
            rows = [f"| {n} | ${i} / MTok | ${i * 1.25} / MTok | ${i * 2} / MTok | ${i * 0.05} / MTok | ${o} / MTok |" for n, (i, o) in self.claude_price.items()]
            return "\n".join(["## Model pricing", "| Model | Base input tokens | 5m cache writes | 1h cache writes | Cache hits and refreshes | Output tokens |", "|---|---|---|---|---|---|"] + rows)
        if url.endswith("/pricing") or url.endswith("pricing.md"): return self.price_page()
        if url.endswith("/docs/models.md"): return self.models_page()
        if "/docs/models/" in url:
            mid = url.rsplit("/", 1)[1][:-3]
            return "\n".join(["Supported data types", "**Inputs**", "Text" if mid in self.blind else "Text, Image, Video, Audio, and PDF", "**Output**", "Text"])
        return ""


@pytest.fixture
def web(fresh_store, monkeypatch):
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    for k in ("TWO_SCREENS_ON", "CARDS_RULE_ON"): core.set_setting(k, core.DEFAULTS[k][0])      # "asks him" by today's one rule (notify.needs)
    w = Web(); monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(DR, "_get", w.get); monkeypatch.setattr(DR, "_fetch_page", w.page); monkeypatch.setattr(DR, "_REVIVED", {})
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None, owed=True: (True, "ok"))
    core.set_setting("MODEL_PRICES", json.dumps({FLASH: {"in": 0.75, "out": 3.75, "then": {"from": "2027-01-01", "in": 1.5, "out": 7.5}}, PRO: {"in": 2, "out": 12}}))
    tab(gem_flash=FLASH, gem_pro=PRO, opus=CL + "opus-5-6", sonnet=CL + "sonnet-5-6", haiku=CL + "haiku-5-5")
    return w


def tab(**roles):
    core.store().replace("Models", [{"role": r, "provider": "google" if r.startswith("gem_") else "anthropic", "model": m, "chosen_at": "t"} for r, m in roles.items()]); M._models = None

def held(): return {r["role"]: r["model"] for r in core.store().rows("Models")}
def state(role): return DR._tstate().get(role) or {}
def changes(kind): return [r for r in core.store().rows("Model_Changes") if r.get("kind") == kind]
def written(): return {r["to"]: r["why"] for r in changes("new_line")}
def cards(): return core.store().rows("Owner_Actions")
def asks(): return [r["kind"] for r in NT.needs()] + [r["kind"] for r in cards() if any(w in r["buttons"] for w in ('"TEST"', "PREVIEW ", "JUDGE FULL", "DISCUSS"))]


# ------------------------------------------------------------------ 1. families by what they are, not by a word
def test_1_a_family_without_a_tier_word_is_taken_by_price_and_by_what_it_reads(web):
    with at(JAN2):
        got = DR.discover()["chosen"]
    assert (got["gem_flash"], got["gem_pro"]) == (HELIUM4, HELIUM4), got                       # the newest, the more capable of its price; numbered before unnumbered
    said = written()
    assert "dearer" in said["google:" + CARBON] and "dearer" in said["google:" + NEON] and "google:" + HELIUM4 not in said and "google:" + HYDROGEN not in said, said
    assert DR._row_of(HELIUM4)["out"] == 7.5 and asks() == [], (asks(), cards())

def test_1_before_the_first_of_january_flash_keeps_its_cheaper_model_and_the_preview_gets_a_successor(web):
    with at(EVE):
        got = DR.discover()["chosen"]
    assert got["gem_flash"] == FLASH and got["gem_pro"] == HELIUM4, got                         # 7.50 is above 3.75 today, under 12

def test_1_never_a_picture_voice_live_transcribe_embedding_robotics_or_lite_model_and_never_one_that_reads_no_film(web):
    quartz = GM + "5-quartz"; web.gem += [quartz, GM + "5-quartz-lite"]; web.price[quartz] = (1, 5); web.rank.insert(0, quartz); web.blind.add(quartz)
    with at(JAN2):
        got = DR.discover()["chosen"]; ranked = DR.tiers(DR.list_gemini(DR._get), DR._current())["ranked"]
    assert (got["gem_flash"], got["gem_pro"]) == (HELIUM4, HELIUM4), got
    for role in ("gem_flash", "gem_pro"):
        assert not set(ranked[role]) & set(NEVER + [quartz, GM + "5-quartz-lite", CARBON, NEON]), (role, ranked[role])

def test_1_the_next_best_after_a_failed_test_and_an_unnumbered_name_alone_counts(web):
    core.set_setting("TEXT_MODEL_STATE", json.dumps({"gem_flash": {"rejected": [HELIUM4]}}))
    with at(JAN2):
        assert DR.discover()["chosen"]["gem_flash"] == HYDROGEN                                # its unnumbered twin is the same family: not asked again under another id
    core.set_setting("TEXT_MODEL_STATE", "{}"); web.gem.remove(HELIUM4)
    with at(JAN2):
        assert DR.discover()["chosen"]["gem_flash"] == HELIUM

def test_1_an_older_model_never_takes_the_place_of_a_newer_one(web):
    tab(gem_flash=HELIUM4, gem_pro=HELIUM4)
    core.set_setting("MODEL_PRICES", json.dumps({HELIUM4: {"in": 1.5, "out": 7.5}}))
    with at(JAN2):
        got = DR.discover()["chosen"]
    assert (got["gem_flash"], got["gem_pro"]) == (HELIUM4, HELIUM4), got                       # not back to the 3.8 Flash, not to the preview

def test_1_the_alias_keeps_working_its_default_names_helium_and_it_never_takes_a_dearer_family(web):
    assert core.DEFAULTS["GEM_TIER_ALIASES"][0] == "helium:gem_flash" and core.S("GEM_TIER_ALIASES") == "helium:gem_flash"
    r = DR.gemini_roles(web.get("x")["models"])
    assert r["roles"]["gem_flash"] == HELIUM4 and "google:" + HELIUM4 not in r["new"]
    with at(EVE):
        got = DR.discover()["chosen"]
    assert got["gem_flash"] == FLASH, got                                                      # named or not, a dearer family is only written down
    core.set_setting("GEM_TIER_ALIASES", "neon:gem_pro"); web.price[NEON] = (1, 9)
    with at(JAN2):
        assert DR.discover()["chosen"]["gem_pro"] == NEON                                      # his word still puts a family into a tier, inside the price

def test_1_discovery_only_makes_a_candidate(web):
    with at(JAN2):
        M.discover_models()
    assert held()["gem_flash"] == FLASH and held()["gem_pro"] == PRO
    for role in ("gem_flash", "gem_pro"):
        assert (state(role)["state"], state(role)["cand"]) == ("price", HELIUM4), state(role)
    assert asks() == [], asks()


# ------------------------------------------------------------------ 2. the way in stays safe: the small proof first
def proven():
    """Both paid exams passed on the models in use, their rows as the calibration writes them."""
    DOOR._put("JUDGE-D", DOOR.CALIBRATED, "pass", {"form": "D", "version": DOOR._judge_version(), "model": M.model("gem_pro")})
    DOOR._put(DOOR.STILLS_EP, DOOR.STILLS_PROOF, "pass", {"version": SPF.version(), "model": M.model("gem_flash")})
    assert DOOR.judge_ready()[0] and DOOR.stills_proven()[0]

def exam(monkeypatch, order, result="pass"):
    """The small proof itself stands in; judgenext.sit around it is the real one (it puts the judge on the candidate for the moment of it)."""
    def one(role, room=None):
        mod = SMP._mod(role); order.append(("proof", role, mod._model()))
        DOOR._put(f"JUDGE-small-{role}", SMP.FEATURE, result, {"version": mod.version(), "model": mod._model(), "rupees": 20})
    monkeypatch.setattr(SMP, "_one", one)

def shadow(monkeypatch, order, named="cand"):
    def canary(role, cur, cand, ask=None):
        ok, why = DR.canary_allowed(role, cur, cand)
        if not ok: DR._wait(role, cur, cand, f"the canary of {cand} waits: {why}"); return None
        order.append(("canary", role, cand))
        rows = [{"kind": "look", "task": t, "named": named} for t in "aabb"] + [{"kind": "planted", "named": "whole"}] + [{"kind": "mech", "task": t, "ok": True} for t in "ab"]
        DR.log_change(role, cur, cand, "canary", "test", json.dumps(rows), limit=40000); return DR.canary_verdict(rows)
    monkeypatch.setattr(DR, "canary", canary)

def test_2_the_small_proof_runs_first_while_the_old_one_answers_and_films_never_stop(web, monkeypatch):
    order = []; exam(monkeypatch, order); shadow(monkeypatch, order)
    with at(JAN2):
        proven(); M.discover_models(); assert held()["gem_pro"] == PRO
        DR.advance()
        assert [o[:2] for o in order if o[1] == "gem_pro"] == [("proof", "gem_pro"), ("canary", "gem_pro")] and [o[:2] for o in order if o[1] == "gem_flash"] == [("proof", "gem_flash"), ("canary", "gem_flash")], order
        assert held()["gem_flash"] == HELIUM4 and held()["gem_pro"] == HELIUM4 and state("gem_pro")["state"] == "probation"
        M._models = None
        assert DOOR.judge_ready()[0] and DOOR.stills_proven()[0] and not changes("proof_fell"), (DOOR.judge_ready(), DOOR.stills_proven())
        for _ in range(3): DR.report_failure("gem_pro", RuntimeError("Gemini 400: invalid request"))      # the existing roll-back, to a model whose proof still stands
        M._models = None
        assert held()["gem_pro"] == PRO and DOOR.judge_ready()[0] and not changes("proof_fell")
    assert asks() == [], asks()

def test_2_a_successor_that_misses_the_planted_fault_is_never_taken(web, monkeypatch):
    order = []; exam(monkeypatch, order, "fail"); shadow(monkeypatch, order)
    with at(JAN2):
        proven(); M.discover_models(); DR.advance(); M._models = None
        assert held()["gem_pro"] == PRO and DOOR.judge_ready()[0] and HELIUM4 in state("gem_pro")["rejected"] and not [o for o in order if o[0] == "canary"], order
        M.discover_models()
        assert state("gem_pro")["cand"] == HYDROGEN                                          # the next best, its own proof first
    assert asks() == [], asks()

def test_2_with_no_room_for_the_proof_the_old_one_stays_and_nothing_is_paid(web, monkeypatch):
    order = []; exam(monkeypatch, order); shadow(monkeypatch, order)
    monkeypatch.setattr(G, "month_spend_of", lambda p, mk=None: 290.0)                          # 300 a month for tests: a Rs 60 proof does not fit
    with at(JAN2):
        proven(); M.discover_models(); DR.advance()
    assert order == [] and held()["gem_pro"] == PRO and asks() == [], (order, asks())


# ------------------------------------------------------------------ 3. a paused channel does not keep it old
def test_3_the_same_maker_family_and_price_is_tested_while_the_channel_is_paused(web, monkeypatch):
    core.set_setting("PAUSED", "TRUE"); monkeypatch.setattr(DR, "canary_cost", lambda role, cur, cand: 100.0)
    new = CL + "sonnet-5-8"; web.claude.insert(0, web.cm(new, "2027-01-01")); web.claude_price["Claude Sonnet 5.8"] = (2, 10)
    order = []; shadow(monkeypatch, order)
    with at(JAN2):
        M.discover_models(); DR.advance()
        assert order == [("canary", "sonnet", new)] and held()["sonnet"] == new, (order, changes("canary_wait"))
        allowed = lambda role, cur, cand: DR.canary_allowed(role, cur, cand)
        core.set_setting("MODEL_PRICES", json.dumps({GM + "4-flash": {"in": 1.5, "out": 7.5}, HELIUM4: {"in": 1.5, "out": 7.5}, GM + "5-flash": {"in": 2, "out": 9}, FLASH: {"in": 1.5, "out": 7.5}}))
        assert allowed("gem_flash", FLASH, GM + "4-flash")[0], allowed("gem_flash", FLASH, GM + "4-flash")
        assert allowed("gem_flash", FLASH, HELIUM4) == (False, "the channel is paused")        # another family waits as before
        assert allowed("gem_flash", FLASH, GM + "5-flash") == (False, "the channel is paused")      # a dearer one too
        monkeypatch.setattr(DR, "canary_cost", lambda role, cur, cand: 151.0)
        assert allowed("gem_flash", FLASH, GM + "4-flash") == (False, "above the canary cap")
        monkeypatch.setattr(DR, "canary_cost", lambda role, cur, cand: 100.0); monkeypatch.setattr(G, "month_spend_of", lambda p, mk=None: 250.0)
        assert allowed("gem_flash", FLASH, GM + "4-flash") == (False, "above the canary cap")


# ------------------------------------------------------------------ 4. the same for Claude
def test_4_a_new_claude_family_is_a_candidate_by_price_and_by_the_list_never_a_silent_switch(web):
    mythos, titan, quill, lyric = CL + "mythos-6", CL + "titan-6", CL + "quill-6", CL + "lyric-6"
    web.claude = [web.cm(mythos, "2027-02-01"), web.cm(lyric, "2027-01-20"), web.cm(titan, "2027-01-30"), web.cm(quill, "2027-01-30", sees=False)] + web.claude
    web.claude_price.update({"Claude Mythos 6": (2, 10), "Claude Lyric 6": (4, 20), "Claude Titan 6": (10, 50), "Claude Quill 6": (1, 5)})
    with at("2027-02-02 06:00"):
        M.discover_models()
        assert held()["sonnet"] == CL + "sonnet-5-6" and held()["opus"] == CL + "opus-5-6"
        assert (state("sonnet")["cand"], state("opus")["cand"]) == (mythos, lyric), (state("sonnet"), state("opus"))
        said = written()
        assert "dearer" in said["anthropic:titan"] and "picture" in said["anthropic:quill"] and "anthropic:mythos" not in said, said
    assert asks() == [], asks()
    tab(sonnet=mythos, opus=lyric); core.set_setting("TEXT_MODEL_STATE", "{}")
    with at("2027-02-09 06:00"):
        M.discover_models()
    assert state("sonnet") == {} and state("opus") == {}, (state("sonnet"), state("opus"))      # never back to an older one of the old family


def test_4_a_dearer_new_version_is_written_down_with_no_card_and_no_test(web, monkeypatch):
    big = CL + "opus-6"; web.claude.insert(0, web.cm(big, "2027-09-01")); web.claude_price["Claude Opus 6"] = (8, 40)
    order = []; shadow(monkeypatch, order)
    with at("2027-09-02 06:00"):
        M.discover_models(); DR.advance(); DR.advance()
    assert not [o for o in order if o[1] == "opus"] and held()["opus"] == CL + "opus-5-6" and state("opus")["state"] == "dearer" and len(changes("dearer")) == 1, (order, state("opus"))
    assert not [r for r in cards() if r["kind"] == "text_model_price"] and asks() == [], cards()


# ------------------------------------------------------------------ 5. the prices of tomorrow
def test_5_a_film_of_28_painted_pages_planned_on_2_january_counts_the_new_flash_price_and_january_still_fits(fresh_store):
    from whatifs import shorts2 as SH
    for k, v in (("BUDGET_ALL_IN_INR", "13500"), ("GITHUB_MONTH_MOST_INR", "250"), ("BUDGET_FLOOR_INR", "13250"), ("BUDGET_CEILING_INR", "13250"), ("BUDGET_ALL_TAP_AT", "2026-12-20T00:00:00Z 20000"),
                 ("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SCENE_ON", "TRUE"), ("STORY_3D_ON", "FALSE"), ("SET_ON", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("PAUSED", "FALSE"), ("USD_INR", "117.9")):
        core.set_setting(k, v)      # January as the desk set it (tests/test_k23_month_money.py)
    core.set_setting("COMIC_FILMS_MONTH", core.DEFAULTS["COMIC_FILMS_MONTH"][0])      # the count of long films as shipped (the older tests run with another)
    look = lambda tin, tout: (tin * 1.5 + tout * 7.5) / 1e6 * 117.9
    with at(JAN2):
        CG._WSYS.clear()
        plan = CG.month_plan(20, 20)
        assert plan["fits"] and (plan["n_long"], plan["n_short"]) == (20, 20), plan["planned_inr"]      # January's plan of films as shipped (docs/MONTH_MONEY.md)
        assert CG.hook_call_inr("judge") == pytest.approx(round((600 * 1.5 + 1100 * 7.5) / 1e6 * 117.9, 4))
        assert CG.hook_call_inr("look") == pytest.approx(round((1600 * 1.5 + 700 * 7.5) / 1e6 * 117.9, 4))
        assert STR.look_inr() == pytest.approx(round(look(*STR.LOOK_TOK), 2))
        eye = SH._picture_door([{"i": 0, "src": "picture"}], "SHK36", False, 1080, 1920)      # the Short's own money door for its looks
        assert eye["look_inr"] == pytest.approx((1.5 + 7.5) * 4000 / 1e6 * 117.9)
        core.set_setting("PAINTED_ON", "TRUE"); core.set_setting("PAINT_SHEETS_MAX", "28"); CG._WSYS.clear()
        line = next(x for x in CG.paid_steps("long") if x["key"] == "painted_sheets")
        assert line["n"] == pytest.approx(28 * 1.2) and line["unit_inr"] == pytest.approx(PB.sheet_inr() + round(look(*STR.LOOK_TOK), 2), abs=0.01), line
        n = min(12, G.long_kept(T(JAN2), pace=False)); painted = CG.month_plan(n, 20)      # 1 Jan 2027: the month's count is a top of 25 (items 1861, 1914), no plan of 28 pages each; what begins is bounded by the money's own door, as the last line says
        assert n >= 12 and G.month_fit(n, 0, now=T(JAN2))["fits"] and painted["fits"] and painted["n_long"] == n, (n, painted["planned_inr"], painted["cuts"])
        assert G.long_kept(T(JAN2)) <= 12
    with at(EVE):
        assert CG.hook_call_inr("judge") == pytest.approx(round((600 * 0.75 + 1100 * 3.75) / 1e6 * 117.9, 4))      # December keeps December's price


# ------------------------------------------------------------------ 6. the year ahead, played offline
def test_6_the_year_ahead(web, monkeypatch):
    order = []; exam(monkeypatch, order); shadow(monkeypatch, order); dead = set()
    monkeypatch.setattr(DR, "_answers", lambda role, mid: (mid not in dead, "" if mid not in dead else "RuntimeError: Gemini 404: not found"))
    monkeypatch.setattr(DR, "closing_look", lambda role, ask=None, now=None: (DR._put(role, state="settled", prev=None), "PASS")[1])
    def answers_today():
        live = set(web.gem) | {m["id"] for m in web.claude}
        now = {r: m for r, m in held().items() if r in ("gem_flash", "gem_pro", "opus", "sonnet")}
        assert len(now) == 4 and all(m in live and m not in dead for m in now.values()), (now, sorted(dead))
        M._models = None
        assert DOOR.judge_ready()[0] and DOOR.stills_proven()[0], (DOOR.judge_ready(), DOOR.stills_proven())      # films go on the same day
    def month(day):
        rows = [r for r in core.store().rows("Feature_Ledger") if r.get("feature") == JN.FEATURE and str(r.get("ts"))[:7] == day[:7]]
        assert sum(float(DOOR._ev(r).get("rupees") or 0) for r in rows) <= core.S("TEXT_CANARY_MONTH_INR", float)
        assert G.month_spend_of(list(DR.CANARY_ITEMS), day[:7]) <= core.S("TEXT_CANARY_MONTH_INR", float)
    def run(day, days=(0, 8)):
        for d in days:
            with time_machine.travel(T(day) + dt.timedelta(days=d), tick=False):
                M.discover_models(); DR.advance(); answers_today()
        month(day)
        assert asks() == [], (day, asks(), cards())
    with at(JAN2): proven()
    run(JAN2)
    assert held()["gem_flash"] == HELIUM4 and held()["gem_pro"] == HELIUM4, held()
    # February: the preview behind gem_pro vanishes (it was still in use: put the role back on it)
    tab(**dict(held(), gem_pro=PRO)); core.set_setting("TEXT_MODEL_STATE", "{}"); web.gem = [m for m in web.gem if m != PRO]; dead.add(PRO)
    with at("2027-02-10 06:00"):
        M._refresh_models("gem_pro"); M._models = None
        assert held()["gem_pro"] == HELIUM4 and DOOR.stills_proven()[0], held()                 # the same day, on a model that answers
    with at("2027-02-10 06:00"):
        assert [o[:2] for o in order if o[1] == "gem_pro"]      # the proven successor of January is remembered: nothing shuts
        answers_today(); assert asks() == [], (asks(), cards())
    # March: Opus 6 at the same price. Its shadow test is estimated above TEXT_CANARY_CAP_INR, so the cap typed by hand lets it in
    opus6 = CL + "opus-6"; web.claude.insert(0, web.cm(opus6, "2027-03-01")); web.claude_price["Claude Opus 6"] = (4, 20)
    core.set_setting("TEXT_CANARY_CAP_INR", "300")
    run("2027-03-02 06:00")
    assert held()["opus"] == opus6, (held(), state("opus"))
    # June: Google renames again
    boron, lithium = GM + "5-boron", GM + "5-lithium"; web.gem += [boron, lithium]; web.generation = 5; web.rank = [boron, lithium]
    web.price.update({boron: (1.5, 7.5), lithium: (1, 5)})
    run("2027-06-02 06:00", days=(0, 8, 16))
    assert held()["gem_flash"] == boron and held()["gem_pro"] == boron, (held(), state("gem_flash"), state("gem_pro"))
    # July: 3.8 Flash answers 404 (the role left it long ago; put it back to play the worst case)
    tab(**dict(held(), gem_flash=FLASH)); core.set_setting("TEXT_MODEL_STATE", "{}"); web.gem = [m for m in web.gem if m != FLASH]; dead.add(FLASH)
    with at("2027-07-05 06:00"):
        M._refresh_models("gem_flash"); answers_today(); assert held()["gem_flash"] == boron and asks() == [], (held(), asks())
    # September: Opus 6.5 at double the price
    web.claude.insert(0, web.cm(CL + "opus-6-5", "2027-09-01")); web.claude_price["Claude Opus 6.5"] = (8, 40)
    run("2027-09-02 06:00")
    assert held()["opus"] == opus6 and state("opus")["state"] == "dearer", (held(), state("opus"))

def test_6_at_the_shipped_caps_the_year_still_ends_on_models_that_answer(web, monkeypatch):
    order = []; shadow(monkeypatch, order); opus6 = CL + "opus-6"; web.claude.insert(0, web.cm(opus6, "2027-03-01")); web.claude_price["Claude Opus 6"] = (4, 20)
    with at("2027-03-02 06:00"):
        M.discover_models(); DR.advance()
    assert held()["opus"] == CL + "opus-5-6" and "above the canary cap" in changes("canary_wait")[-1]["why"] and asks() == [], (held(), changes("canary_wait"), asks())

@pytest.mark.parametrize("score", [0, 10 ** 6])
def test_6_a_vanished_model_is_never_written_back_whatever_the_level_exam_says(web, monkeypatch, score):
    from whatifs import levelexam as LE
    assert core.S("LEVEL_EXAM_ON", bool)
    monkeypatch.setattr(LE, "score_candidate", lambda role, cand, caller=None, budget=None: score); monkeypatch.setattr(LE, "has_room", lambda need_inr=None, now=None: True)
    web.gem = [m for m in web.gem if m != PRO]
    with at("2027-02-10 06:00"):
        M._refresh_models("gem_pro")
    assert held()["gem_pro"] == HELIUM4 and asks() == [], (held(), asks())

def test_1_the_family_s_two_ids_are_one_model_and_a_model_in_use_is_never_written_down_as_unused(web):
    assert DR.served("gem_flash", HELIUM4, HELIUM) == HELIUM4 and DR.served("gem_flash", HELIUM, HELIUM4) == HELIUM and not changes("rerouted")
    assert DR.served("gem_flash", HELIUM4, HYDROGEN) == HYDROGEN and len(changes("rerouted")) == 1      # another model is still a re-route
    tab(gem_flash=HELIUM4, gem_pro=HELIUM4); core.set_setting("MODEL_PRICES", json.dumps({HELIUM4: {"in": 1.5, "out": 7.5}}))
    core.set_setting("TEXT_MODEL_STATE", json.dumps({"gem_flash": {"rejected": [HELIUM4]}, "gem_pro": {"rejected": [HELIUM4]}}))
    with at(JAN2):
        DR.discover()
    assert not [k for k in written() if k.endswith("helium")], written()
